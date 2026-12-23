import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, PlainTextResponse
from starlette.routing import Route


def export(slug, source):
    with TemporaryDirectory(dir="/data") as work:
        notebook = Path(work, "app.py")
        notebook.write_bytes(source)
        page = Path(work, "index.html")
        try:
            subprocess.run(
                [
                    "marimo",
                    "export",
                    "html-wasm",
                    str(notebook),
                    "--single-file",
                    "--mode",
                    "run",
                    "--no-show-code",
                    "--no-execute",
                    "-o",
                    str(page),
                ],
                check=True,
                timeout=60,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            raise HTTPException(422, "Marimo could not export this notebook.") from None
        target = Path("/data/public", slug)
        target.mkdir(exist_ok=True)
        page.replace(target / "index.html")


async def deploy(request):
    if request.headers.get("x-authentik-email") != "io@0xbf.ch":
        raise HTTPException(403)
    if request.method in ("GET", "HEAD"):
        return FileResponse("deploy.html", headers={"X-Frame-Options": "DENY"})
    if request.headers.get("origin") != "https://marimohub.internal":
        raise HTTPException(403)
    slug = request.query_params.get("slug", "")
    if not re.fullmatch(r"[a-z]([a-z0-9-]{0,61}[a-z0-9])?", slug):
        raise HTTPException(400, "Invalid page name.")
    source = bytearray()
    async for chunk in request.stream():
        if len(source) + len(chunk) > 8 * 1024 * 1024:
            raise HTTPException(413, "Notebook exceeds 8 MiB.")
        source.extend(chunk)
    if not source.strip():
        raise HTTPException(400, "Save the notebook before deploying.")
    await run_in_threadpool(export, slug, source)
    return PlainTextResponse(f"https://marimo.0xbf.ch/{slug}/")


app = Starlette(routes=[Route("/deploy", deploy, methods=["GET", "POST"])])
