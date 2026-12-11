"""rbpi-case: build, export, draw and render the rbpi case (hardware/rbpi/rbpi-case.sc).

Every heavy step runs alone: one headless session or one solidcraft-cli process at a time.
Large intermediate files (cached frame designs, frame PNGs) go to --work (default cad/.work).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import drawings, render
from .session import Session
from .stages import stage1, stage2, v7

HERE = Path(__file__).resolve().parents[2]  # hardware/rbpi/cad
RBPI = HERE.parent
DESIGN = RBPI / "rbpi-case.sc"

STAGES = {**stage1.OUT, **stage2.OUT, **v7.OUT}
ORDER = ["stage1", "stage2", *v7.ORDER]

PRINT = {  # 3MF file: printed body
    "base": "Base",
    "lid": "Lid",
    "side-panel": "SidePanel",
    "frame": "Frame",
    "fan-duct": "FanDuct",
}
LASER = {"acrylic-panel": "AcrylicCutPath", "front-panel": "FrontCutPath"}  # DXF file: sketch
STEP = [
    "Base", "Lid", "FrontPanel", "SidePanel", "AcrylicPanel", "Frame", "FanDuct", "MolexPlug",
    "Fan1LeadA", "Fan1LeadB", "Fan2LeadA", "Fan2LeadB", "FanSplice", "PiFanLead", "FanPlug",
    "PowerLead12V", "PowerLeadGnd", "NvmeHeatsink1", "NvmeHeatsink2", "PiCooler",
]  # fmt: skip


def log(m: str) -> None:
    print(m, flush=True)


def session(design: Path, *dirs: Path) -> Session:
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    log(f"open {design} (an uncached design rebuilds for about 5 min)")
    return Session(design, list(dirs))


def cmd_batches(a) -> None:
    a.out.mkdir(parents=True, exist_ok=True)
    for k, v in STAGES.items():
        (a.out / f"{k}.json").write_text(json.dumps({"commands": v}))
    log(f"{len(STAGES)} batches in {a.out} (order: {', '.join(ORDER)})")


def cmd_apply(a) -> None:
    unknown = [k for k in a.stages if k not in STAGES]
    if unknown:
        sys.exit(f"unknown stage(s) {unknown}; known: {', '.join(ORDER)}")
    out = a.save or a.design
    with session(a.design, out.parent) as s:
        for k in a.stages:
            log(f"stage {k}")
            s.run(STAGES[k], log=log)
        s.save(out)
    log(f"saved {out}")


def cmd_export(a) -> None:
    with session(a.design, a.out) as s:
        for f, body in PRINT.items():
            log(f"  {f}.3mf")
            s.call(
                "file.export_3mf",
                {
                    "path": str(a.out / f"{f}.3mf"),
                    "bodies": [body],
                    "quality": "fine",
                    "lay_on_print_faces": True,
                },
            )
        for f, sketch in LASER.items():
            log(f"  {f}.dxf")
            s.call("sketch.export_dxf", {"sketch": sketch, "path": str(a.out / f"{f}.dxf"), "join": True})
        log("  rbpi-case.step")
        s.call("file.export_step", {"path": str(a.out / "rbpi-case.step"), "bodies": STEP})


def cmd_drawings(a) -> None:
    with session(a.design, a.out) as s:
        files = drawings.build(s, a.out, log=log)
        if a.save:
            s.save(a.design)
            log(f"saved the drawing into {a.design}")
    for f in files:
        log(f"  {f}")


def cached_copy(design: Path, work: Path) -> Path:
    """snapshots of an uncached design rebuild it each time: write one cached copy first"""
    cached = work / "cached.sc"
    if not cached.exists() or cached.stat().st_mtime < design.stat().st_mtime:
        with session(design, work) as s:
            s.save(cached, cache=True)
    return cached


def cmd_stills(a) -> None:
    cached = cached_copy(a.design, a.work)
    render.tech_stills(cached, a.out, a.work, only=a.only, log=log)


def cmd_animation(a) -> None:
    frames = a.work / "tframes-sc"
    if not (frames / f"t{render.N - 1:03d}.sc").exists():
        with session(a.design, frames) as s:
            render.tech_frames(s, frames, log=log)
    render.tech_animation(frames, a.out, a.work, log=log)


def cmd_product(a) -> None:
    frames = a.work / "pframes-sc"
    last = frames / "product-back.sc"
    if not last.exists():
        with session(a.design, frames, a.work) as s:
            render.product_setup(s, a.work, log=log)
            s.save(a.work / "product.sc", cache=True)
            render.product_files(s, frames, log=log)
    # the session is closed: now one render at a time
    render.product_render(
        frames, a.out, a.work, stills=not a.animation_only, animation=not a.stills_only, log=log
    )


def cmd_clean(a) -> None:
    if a.work.exists():
        shutil.rmtree(a.work)
        log(f"removed {a.work}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="rbpi-case", description=__doc__.splitlines()[0])
    ap.add_argument("--work", type=Path, default=HERE / ".work", help="intermediate files (large)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("batches", help="write the stage batches as JSON (for solidcraft-cli run)")
    p.add_argument("out", type=Path)
    p.set_defaults(f=cmd_batches)

    p = sub.add_parser("apply", help="apply stages to a design in a headless session")
    p.add_argument("stages", nargs="+")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--save", type=Path, help="save here (default: over --design)")
    p.set_defaults(f=cmd_apply)

    p = sub.add_parser("export", help="3MF print files, DXF laser paths, STEP")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--out", type=Path, default=RBPI / "export")
    p.set_defaults(f=cmd_export)

    p = sub.add_parser("drawings", help="engineering drawings: PDF and one PNG per sheet")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--out", type=Path, default=RBPI / "drawings")
    p.add_argument("--save", action="store_true", help="also save the drawing into the design")
    p.set_defaults(f=cmd_drawings)

    p = sub.add_parser("stills", help="technical stills (snapshots, a few seconds each)")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--out", type=Path, default=RBPI / "renders")
    p.add_argument("--only", nargs="*", help="these stills only (made again even if they exist)")
    p.set_defaults(f=cmd_stills)

    p = sub.add_parser("animation", help="technical exploded GIFs (front and back)")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--out", type=Path, default=RBPI / "renders")
    p.set_defaults(f=cmd_animation)

    p = sub.add_parser("product", help="product renders, path traced (long: about 3 h)")
    p.add_argument("--design", type=Path, default=DESIGN)
    p.add_argument("--out", type=Path, default=RBPI / "renders")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--stills-only", action="store_true")
    g.add_argument("--animation-only", action="store_true")
    p.set_defaults(f=cmd_product)

    p = sub.add_parser("clean", help="delete the work folder")
    p.set_defaults(f=cmd_clean)

    a = ap.parse_args(argv)
    for k in ("design", "out", "save", "work"):
        if isinstance(getattr(a, k, None), Path):
            setattr(a, k, getattr(a, k).resolve())
    a.f(a)


if __name__ == "__main__":
    main()
