"""One headless SolidCraft session, driven over MCP (JSON-RPC on stdio).

`solidcraft-cli run` sends a whole script and cannot feed a step the id an earlier step made
(a drawing view, a sketch). This session sends one command at a time and returns its result,
so Python can read ids and fill the next step. It holds one design: start one session at a time
(16 GB Mac, no swap: two big designs plus a render ran it out of memory once).
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Self

PLACEHOLDER = re.compile(r"^<(id|pos):(.+)>$")


class SolidCraftError(RuntimeError):
    pass


class Session:
    def __init__(self, design: Path | None, allow: list[Path]):
        args = ["solidcraft-cli", "mcp", "--headless", "--structured", "--compact"]
        for d in allow:
            args += ["--allow-path", str(Path(d).resolve())]
        if design:
            args += ["--in", str(Path(design).resolve())]
        self.proc = subprocess.Popen(
            args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1
        )
        self._id = 0
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "rbpi-case", "version": "1"},
            },
        )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    # ---------- JSON-RPC ----------
    def _send(self, msg: dict) -> None:
        assert self.proc.stdin
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def _rpc(self, method: str, params: dict) -> Any:
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        assert self.proc.stdout
        for line in self.proc.stdout:
            msg = json.loads(line)
            if msg.get("id") != self._id:
                continue  # a notification
            if "error" in msg:
                raise SolidCraftError(f"{method}: {msg['error']}")
            return msg["result"]
        raise SolidCraftError(f"{method}: the session ended")

    def tool(self, name: str, arguments: dict) -> Any:
        res = self._rpc("tools/call", {"name": name, "arguments": arguments})
        text = "".join(c.get("text", "") for c in res.get("content", []))
        if res.get("isError"):
            if text.startswith("still running:"):
                return self._wait()
            raise SolidCraftError(f"{name} {json.dumps(arguments)[:300]}: {text[:2000]}")
        sc = res.get("structuredContent")
        if sc is not None:
            return sc.get("result", sc)
        try:
            return json.loads(text)
        except ValueError:
            return text

    def image(self, name: str, arguments: dict) -> bytes:
        """the first picture a tool returns (PNG)"""
        content = self._rpc("tools/call", {"name": name, "arguments": arguments})["content"]
        for c in content:
            if c["type"] == "image":
                return base64.b64decode(c["data"])
        raise SolidCraftError(f"{name}: no picture: {str(content)[:500]}")

    def _wait(self) -> Any:
        while True:
            r = self.tool("pending", {})
            if r.get("done", True) and r.get("pending") is not None:
                if "error" in r:
                    raise SolidCraftError(str(r["error"]))
                return r.get("result")
            if r.get("pending") is None:
                return None

    # ---------- commands ----------
    def call(self, command: str, params: dict | None = None) -> Any:
        params = self._resolve(params or {})
        return self.tool("call_command", {"id": command, "params": params})

    def run(self, commands: list[dict], log=print) -> list[Any]:
        """send each step alone; stops at the first error (raises)"""
        out = []
        for i, c in enumerate(commands):
            name = c["params"].get("name", "") if isinstance(c.get("params"), dict) else ""
            log(f"  [{i + 1}/{len(commands)}] {c['command']} {name}".rstrip())
            out.append(self.call(c["command"], c.get("params")))
        return out

    def open(self, path: Path) -> Any:
        return self.tool(
            "batch",
            {
                "commands": [{"command": "open", "params": {"path": str(Path(path).resolve())}}],
                "rollback": False,
                "verbose": False,
            },
        )

    def save(self, path: Path, cache: bool = False) -> Any:
        return self.call("file.save", {"path": str(Path(path).resolve()), "overwrite": True, "cache": cache})

    def timeline(self) -> list[dict]:
        d = self.tool(
            "inspect_design",
            {
                "timeline": "summary",
                "bodies": False,
                "sketches": False,
                "measure": False,
                "joints": False,
            },
        )
        return d["timeline"]

    def _resolve(self, value: Any, tl: list[dict] | None = None) -> Any:
        """fill "<id:Name>" (feature id) and "<pos:Name>" (timeline index) from the live timeline"""
        if isinstance(value, str):
            m = PLACEHOLDER.match(value)
            if not m:
                return value
            tl = tl if tl is not None else self.timeline()
            for i, f in enumerate(tl):
                if f.get("name") == m[2]:
                    return f["id"] if m[1] == "id" else i
            raise SolidCraftError(f"no feature named {m[2]!r} for {value}")
        if isinstance(value, dict):
            return {k: self._resolve(v, tl) for k, v in value.items()}
        if isinstance(value, list):
            return [self._resolve(v, tl) for v in value]
        return value

    def close(self) -> None:
        if self.proc.poll() is None:
            assert self.proc.stdin
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        self.close()
