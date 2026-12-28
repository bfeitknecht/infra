"""Stills and exploded GIFs of the case, taken in one live session.

A session renders a picture in about 0.2 s, so nothing goes to disk but the results. The
animation moves the real occurrences (PARTS) and takes a front and a back picture per pose. Do
not use motion.export_animation: it moves every part at once in a straight line, and the boards
cut through the leads. Pictures are taken at twice the size and scaled down (clean edges).
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from .session import Session

# ---------- animation ----------
# The ExplodedFull offsets, played in stages so that nothing passes through anything:
# lid, panels, base down, the power leads out to +X (into the room of the side panel, through
# the open V-gap between the shrouds), back frame + duct + fans with the fan leads A, then the stack
# from the top down (an upper part starts first and moves further, so every gap only grows). The
# fan harness (leads B, splice, Pi lead, plug) rides with the 52Pi HAT: the leads span the rods in y,
# so it cannot leave sideways. Played backwards to assemble.
RODS = ("FL", "FR", "BL", "BR")
PARTS = [  # occurrence, offset (mm), start, duration (share of the explode)
    ("Lid:1", [0, 0, 140], 0.00, 0.25),
    *[(f"NutLidTop{r}:1", [0, 0, 165], 0.00, 0.25) for r in RODS],
    ("Front Panel:1", [0, -60, 0], 0.08, 0.25),
    ("Acrylic Panel:1", [-60, 0, 0], 0.08, 0.25),
    ("Side Panel:1", [130, 0, 0], 0.08, 0.25),
    ("Base:1", [0, 0, -60], 0.12, 0.25),
    ("ZY12PDN:1", [0, 0, -35], 0.12, 0.25),
    *[(f"NutBaseBottom{r}:1", [0, 0, -85], 0.12, 0.25) for r in RODS],
    ("Cabling:1", [75, 0, 0], 0.24, 0.22),
    ("Frame:1", [0, 85, 0], 0.47, 0.25),
    ("Fan Duct:1", [0, 45, 0], 0.47, 0.25),
    ("Fans:1", [0, 45, 0], 0.47, 0.25),
    ("Fan1LeadA:1", [0, 45, 0], 0.47, 0.25),
    ("Fan2LeadA:1", [0, 45, 0], 0.47, 0.25),
    ("L4:1", [0, 0, 108], 0.48, 0.28),
    ("Radxa Penta:1", [0, 0, 94], 0.51, 0.28),
    ("MolexPlug:1", [0, 0, 94], 0.51, 0.28),
    ("L3:1", [0, 0, 78], 0.54, 0.28),
    ("52Pi Double FPC:1", [0, 0, 66], 0.57, 0.28),
    *[
        (f"{o}:1", [0, 0, 66], 0.57, 0.28)
        for o in ("Fan1LeadB", "Fan2LeadB", "FanSplice", "PiFanLead", "FanPlug")
    ],
    ("PiCooler:1", [0, 0, 40], 0.63, 0.28),
    ("Raspberry Pi 5:1", [0, 0, 24], 0.66, 0.28),
    ("L1:1", [0, 0, 12], 0.69, 0.28),
    ("NvmeHeatsink1:1", [0, 0, -40], 0.60, 0.28),
    ("NvmeHeatsink2:1", [0, 0, -40], 0.60, 0.28),
    ("NVMe1:1", [0, 0, -20], 0.66, 0.28),
    ("NVMe2:1", [0, 0, -20], 0.66, 0.28),
]
N = 96  # frames: 4 hold, 40 apart, 12 hold, 40 together
SIZE = (800, 900)


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def phase(k: int) -> float:
    return 0 if k < 4 else (k - 4) / 39 if k < 44 else 1 if k < 56 else 1 - (k - 56) / 39


def camera(k: int, back: bool) -> dict:
    # the camera pulls back as fast as the lid and the base leave (first quarter of the explode)
    e = ease(min(1.0, phase(k) / 0.25))
    return {
        "target": [5 + 20 * e, 29 + 6 * e, 46 + 29 * e],
        "yaw": -0.75 + 0.45 * k / (N - 1) + (3.14 if back else 0),
        "pitch": 0.4 - 0.1 * e,
        "distance": 335 + 305 * e,
    }


# ---------- stills ----------
DRIVES = ["SSD1:1", "SSD2:1", "SSD3:1", "SSD4:1"]
FANS = ["Fans:1", "Fan1LeadA:1", "Fan2LeadA:1"]
WALLS = ["Side Panel:1", "Acrylic Panel:1", "Front Panel:1"]
SHELL = [*WALLS, "Lid:1", "Frame:1", "Fan Duct:1"]
LID_NUTS = [f"NutLid{k}{r}:1" for k in ("Top", "Below") for r in RODS]
THREADED = [f"Rod{k}{r}" for k in ("Arm", "Leg") for r in RODS]  # bodies
SMOOTH = ["Smooth Arms:1", "Smooth Legs:1"]
CLOSE = ("leads", "cooler", "nvme", "usbc")  # stills that show the real threads
ARMS = [*LID_NUTS, "Smooth Arms:1", *(f"RodArm{r}" for r in RODS)]
UPPER = [*SHELL, *FANS, *ARMS, "Radxa Penta:1", "MolexPlug:1", "L4:1", "Cabling:1"]
STILLS = {  # name: size, camera or view, occurrences (or bodies) to hide
    "iso": (1400, {"target": [5, 29, 46], "yaw": -0.75, "pitch": 0.4, "distance": 335}, []),
    "front": (1400, {"target": [5, 29, 48], "yaw": -0.35, "pitch": 0.3, "distance": 300}, []),
    "back": (1400, {"target": [5, 29, 48], "yaw": 2.4, "pitch": 0.4, "distance": 335}, []),
    "exploded": (1400, {"target": [25, 35, 75], "yaw": -0.75, "pitch": 0.3, "distance": 640}, []),
    "acrylic": (1400, {"target": [1.5, 26, 43], "yaw": 0.9, "pitch": 0.3, "distance": 330}, []),
    "stack": (1400, {"target": [3, 28, 42], "yaw": -0.6, "pitch": 0.3, "distance": 330}, SHELL),
    "cables": (1400, {"target": [5, 34, 40], "yaw": 2.3, "pitch": 0.35, "distance": 320}, SHELL),
    "shroud": (1000, {"target": [8, 32, 45], "yaw": -1.15, "pitch": 0.3, "distance": 350}, WALLS),
    "lid": (1000, {"target": [5, 29, 46], "yaw": 0.6, "pitch": 0.55, "distance": 360}, []),
    "top": (1000, "top", []),
    "bottom": (1000, "bottom", []),
    "usbc": (1000, {"target": [2, -47, -18], "yaw": -0.4, "pitch": 0.25, "distance": 130}, []),
    "penta": (
        1000,
        {"target": [2, 0, 30], "yaw": -0.5, "pitch": 0.75, "distance": 170},
        [*SHELL, *FANS, *ARMS, *DRIVES],
    ),
    "leads": (1000, {"target": [2, 6, 5], "yaw": -0.5, "pitch": 0.95, "distance": 135}, UPPER),
    "cooler": (
        1000,
        {"target": [0, 2, -4], "yaw": -0.5, "pitch": 0.8, "distance": 135},
        [*UPPER, "52Pi Double FPC:1", "L3:1", "Fan1LeadB:1", "Fan2LeadB:1", "FanSplice:1"],
    ),
    "nvme": (
        1000,
        {"target": [0, 0, -15], "yaw": -0.5, "pitch": -0.8, "distance": 145},
        [*UPPER, "Base:1", "ZY12PDN:1", "NvmeHeatsink1:1"],
    ),
}


def occurrences(s: Session) -> dict[str, list[int]]:
    """occurrence name -> its path of ids from the top (each component is placed once)"""
    placed = {}  # component id -> (occurrence name, occurrence id, parent component)
    for c in s.call("component.list", {"compact": True})["components"]:
        for o in c["occurrences"]:
            placed[c["id"]] = (o["name"], o["id"], o["parent"])

    def path(component: int) -> list[int]:
        if component not in placed:
            return []
        _name, occurrence, parent = placed[component]
        return [*path(parent), occurrence]

    return {name: path(c) for c, (name, *_) in placed.items()}


def smooth_rods(s: Session) -> None:
    """show the plain rods of stages/v9.py: from afar the edges of the threads turn the rods black"""
    bodies = [n.replace("Rod", "Smooth") for n in THREADED]
    s.call("browser.visibility", {"items": bodies, "visible": True})


def picture(
    s: Session, size: tuple[int, int], view, hide: list[str], paths: dict[str, list[int]]
) -> Image.Image:
    args = {"source": "model", "grid": False, "axes": False, "width": 2 * size[0], "height": 2 * size[1]}
    args |= {"view": view} if isinstance(view, str) else {"camera": view}
    if hide:
        args["hide"] = [paths.get(o, o) for o in hide]
    png = s.image("screenshot", args)
    return Image.open(io.BytesIO(png)).convert("RGB").resize(size, Image.Resampling.LANCZOS)


def stills(s: Session, out: Path, only: list[str] | None = None, log=print) -> None:
    smooth_rods(s)
    paths = occurrences(s)
    for name in only or STILLS:
        size, view, hide = STILLS[name]
        hide = [*hide, *(SMOOTH if name in CLOSE else THREADED)]
        log(f"  {name}.png")
        s.call("explode.show", {"view": "ExplodedFull"} if name == "exploded" else {})
        picture(s, (size, size), view, hide, paths).save(out / f"{name}.png", optimize=True)
    s.call("explode.show", {})


def animation(s: Session, out: Path, log=print) -> None:
    """exploded.gif and exploded-back.gif; moves the occurrences of the open design and puts them back"""
    s.call("explode.show", {})
    smooth_rods(s)
    at = {o: [0.0, 0.0, 0.0] for o, *_ in PARTS}
    frames: dict[bool, list[Image.Image]] = {False: [], True: []}
    for k in range(N):
        for o, offset, start, share in PARTS:
            to = [c * ease((phase(k) - start) / share) for c in offset]
            step = [round(b - a, 4) for a, b in zip(at[o], to)]
            if any(step):
                s.call("occurrence.move", {"occurrence": o, "space": "world", "translate": step})
                at[o] = [a + d for a, d in zip(at[o], step)]
        for back, pictures in frames.items():
            pictures.append(picture(s, SIZE, camera(k, back), THREADED, {}))
        if (k + 1) % 16 == 0:
            log(f"  frame {k + 1}/{N}")
    gif(frames[False], out / "exploded.gif")
    gif(frames[True], out / "exploded-back.gif")


def gif(frames: list[Image.Image], out: Path) -> None:
    # one palette from three poses: closed, half open, open
    sheet = Image.new("RGB", (SIZE[0], 3 * SIZE[1]))
    for i, k in enumerate((0, 24, 50)):
        sheet.paste(frames[k], (0, i * SIZE[1]))
    # median cut gives nearly all slots to the greys: keep 95 for the small coloured parts
    grey = sheet.quantize(colors=160, method=Image.Quantize.MEDIANCUT)
    vivid = [p for p in sheet.get_flattened_data() if max(p) - min(p) > 45]
    strip = Image.new("RGB", (len(vivid), 1))
    strip.putdata(vivid)
    colour = strip.quantize(colors=95, method=Image.Quantize.MEDIANCUT)
    palette = Image.new("P", (1, 1))
    palette.putpalette(grey.getpalette()[: 160 * 3] + colour.getpalette()[: 95 * 3])
    q = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    q[0].save(out, save_all=True, append_images=q[1:], duration=42, loop=0, optimize=True)
