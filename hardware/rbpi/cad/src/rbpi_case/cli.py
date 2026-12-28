"""rbpi-case: change, check, export, draw and render the rbpi case (hardware/rbpi/rbpi-case.sc).

One headless SolidCraft session at a time (16 GB Mac). The design is saved without its cache, so the
first open rebuilds it (about 7 min, the modelled threads). That open writes a cached copy to
cad/.work; the read-only commands then open the copy in seconds, until the design changes.
Never change the model in a session opened from a cached copy: SolidCraft 0.73 then loses the
moves of bodies between components (the cooler falls back to its old component).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import assembly, checks, drawings, fit, render
from .session import Session
from .stages import stage1, stage2, v7, v8, v9

RBPI = Path(__file__).resolve().parents[3]  # hardware/rbpi
DESIGN = RBPI / "rbpi-case.sc"
WORK = RBPI / "cad" / ".work"
OUT = {"export": RBPI / "export", "drawings": RBPI / "drawings", "renders": RBPI / "renders"}

STAGES = {**stage1.OUT, **stage2.OUT, **v7.OUT}  # lists of commands
LIVE = {"v8": v8.all_stages, "v9": v9.all_stages}  # functions: they read the live design
ORDER = ["stage1", "stage2", *v7.ORDER, *LIVE]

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


def cached_copy(design: Path) -> Path:
    return WORK / f"{design.stem}.sc"


def allowed(design: Path) -> list[Path]:
    WORK.mkdir(parents=True, exist_ok=True)
    return [WORK, design.parent, RBPI]


def open_design(design: Path) -> Session:
    """a session to read the design, from the cached copy when that is fresh"""
    cached = cached_copy(design)
    if cached.exists() and cached.stat().st_mtime > design.stat().st_mtime:
        return Session(cached, allowed(design))
    log(f"open {design.name}: it has no cache, the rebuild takes about 7 min")
    s = Session(design, allowed(design))
    s.save(cached, cache=True)
    return s


def save(s: Session, design: Path) -> None:
    s.save(design)
    design.with_name(f"{design.name}.bak").unlink(missing_ok=True)  # SolidCraft's copy; git has the old one
    log(f"saved {design}")


def apply(design: Path, out: Path, stages: list[str]) -> None:
    unknown = [k for k in stages if k not in ORDER]
    if unknown:
        sys.exit(f"unknown stage(s) {unknown}; known, in order: {', '.join(ORDER)}")
    log(f"open {design.name} without a cache: about 7 min")
    with Session(design, [*allowed(design), out.parent]) as s:
        for k in stages:
            log(f"stage {k}")
            if k in LIVE:
                LIVE[k](s, log)
            else:
                s.run(STAGES[k], log=log)
        save(s, out)


def export(s: Session) -> None:
    out = OUT["export"]
    for f, body in PRINT.items():
        log(f"  {f}.3mf")
        options = {"bodies": [body], "quality": "fine", "lay_on_print_faces": True}
        s.call("file.export_3mf", {"path": str(out / f"{f}.3mf"), **options})
    for f, sketch in LASER.items():
        log(f"  {f}.dxf")
        s.call("sketch.export_dxf", {"sketch": sketch, "path": str(out / f"{f}.dxf"), "join": True})
    log("  rbpi-case.step")
    s.call("file.export_step", {"path": str(out / "rbpi-case.step"), "bodies": STEP})


def draw(s: Session) -> None:
    drawings.build(s, OUT["drawings"], log=log)


def stills(s: Session) -> None:
    render.stills(s, OUT["renders"], log=log)


def animation(s: Session) -> None:
    render.animation(s, OUT["renders"], log=log)


def assemble(s: Session) -> None:
    log("  fit-test.3mf")
    fit.export(s, OUT["export"])
    assembly.build(s, WORK, OUT["drawings"], log=log)


def check(s: Session) -> None:
    if not checks.run(s, log=log):
        sys.exit(1)


STEPS = {  # command: what it does (build runs them all, in this order)
    "check": (check, "features in error, outside size, interference"),
    "export": (export, "export/: 3MF print files, DXF laser paths, STEP"),
    "drawings": (draw, "drawings/: PDF and one PNG per sheet; saves the sheets into the design"),
    "stills": (stills, "renders/*.png"),
    "animation": (animation, "renders/exploded.gif and exploded-back.gif"),
    # last: it changes the open session, which is not saved after it
    "assembly": (assemble, "drawings/rbpi-assembly.pdf, one PNG per page, export/fit-test.3mf"),
}


def main() -> None:
    ap = argparse.ArgumentParser(prog="rbpi-case", description=__doc__.splitlines()[0])
    ap.add_argument("--design", type=Path, default=DESIGN)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="all steps below in one session")
    for name, (_f, text) in STEPS.items():
        sub.add_parser(name, help=text)
    p = sub.add_parser("apply", help="run generator stages on the design and save it")
    p.add_argument("stages", nargs="+", metavar="stage", help=", ".join(ORDER))
    p.add_argument("--save", type=Path, help="save here (default: over the design)")

    a = ap.parse_args()
    design = a.design.resolve()
    if a.command == "apply":
        apply(design, (a.save or design).resolve(), a.stages)
        return
    with open_design(design) as s:
        for name in STEPS if a.command == "build" else [a.command]:
            log(name)
            STEPS[name][0](s)
            if name == "drawings":  # the sheets are also in the design, for the app
                save(s, design)
                s.save(cached_copy(design), cache=True)


if __name__ == "__main__":
    main()
