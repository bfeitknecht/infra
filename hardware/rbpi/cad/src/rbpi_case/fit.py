"""Fit test: three small cut-outs of the real parts to print before the case.

- base corner: both groove widths with crush ribs, a hex nut pocket, an insert hole, the power board snaps.
- duct corner and frame corner: the snap arm in its channel.

Stage v9 makes them as a hidden component of the design, so they follow every parameter.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from .session import Session
from .stages.v7 import act, comp

NAME = "Fit Test"
FACES = {"Base": [30, -14, -34], "FanDuct": [-31, 80, 97], "Frame": [-31, 104.565, 100]}  # on the print bed
PLACES = (0, 40, 70)  # mm along x on the bed, in the order of CUTS
CUTS = {  # part: corner of the box that stays, its size (x, y, z)
    "Base": (["-9 mm", "y_case0 - 1 mm", "z_ft - 1 mm"], "50 mm", "-12 mm - y_case0 + 1 mm", "30 mm"),
    "FanDuct": (["x_on - 1 mm", "80 mm", "fan_z2 + 13.5 mm"], "-12 mm - x_on + 1 mm", "30 mm", "13.4 mm"),
    "Frame": (["x_on - 1 mm", "80 mm", "fan_z2 + 13.5 mm"], "-12 mm - x_on + 1 mm", "30 mm", "13.4 mm"),
}

BODIES = [f"Fit{b}" for b in CUTS]


def make(s: Session) -> None:
    """the cut-outs as bodies FitBase, FitFanDuct, FitFrame"""
    s.run(comp(NAME, 0), log=lambda m: None)
    for body, (corner, length, width, height) in CUTS.items():
        copy = s.call("component.copy_bodies", {"bodies": [body]})["bodies"][0]
        s.call("body.rename", {"body": copy, "name": f"Fit{body}"})
        box = {"corner": corner, "length": length, "width": width, "height": height}
        s.call(
            "solid.box", {"operation": "intersect", "targets": [f"Fit{body}"], "name": f"Fit{body}Cut", **box}
        )
        s.call("body.print_face", {"body": f"Fit{body}", "point": FACES[body]})
    s.run([act(0)], log=lambda m: None)


def export(s: Session, out: Path) -> None:
    path = out / "fit-test.3mf"
    options = {"bodies": BODIES, "quality": "fine", "lay_on_print_faces": True}
    s.call("file.export_3mf", {"path": str(path), **options})
    spread(path)


def spread(path: Path) -> None:
    """SolidCraft puts every body on the middle of the bed: move them apart along x"""
    with zipfile.ZipFile(path) as z:
        files = {i: z.read(i) for i in z.infolist()}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in files.items():
            if info.filename == "3D/3dmodel.model":
                for i, x in enumerate(PLACES, 2):
                    item = f'<item objectid="{i}"'
                    if data.count(item.encode()) != 1:
                        raise ValueError(f"{path.name}: no single {item}")
                    data = data.replace(
                        item.encode(), f'{item} transform="1 0 0 0 1 0 0 0 1 {x} 0 0"'.encode()
                    )
            z.writestr(info.filename, data)
