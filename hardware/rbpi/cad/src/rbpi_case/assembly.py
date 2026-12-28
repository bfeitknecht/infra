"""Assembly overview: one picture per step from the live model, set on two A3 pages with Typst.

A step shows the parts that are in place in light grey and the new case parts in orange, moved off
their seat. The arrows are computed: a session camera is orthographic, VIEW mm high at distance 1.
Text and layout: cad/assembly.typ. Out: drawings/rbpi-assembly.pdf and one PNG per page.
The colours change in the open session only: do not save the design after this.
"""

from __future__ import annotations

import io
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from . import fit
from .render import RODS, THREADED, occurrences, smooth_rods
from .session import Session

TEMPLATE = Path(__file__).resolve().parents[2] / "assembly.typ"
VIEW = 0.789  # picture height in mm per mm of camera distance
SIZE = 2400
GREY, NEW = "#cfd3d8", "#f07f2e"
CASE = {  # occurrence: body
    "Base:1": "Base",
    "Lid:1": "Lid",
    "Side Panel:1": "SidePanel",
    "Frame:1": "Frame",
    "Fan Duct:1": "FanDuct",
}
CLEAR = {"Acrylic Panel:1": "AcrylicPanel", "Front Panel:1": "FrontPanel"}

NVME = ["NVMe1:1", "NVMe2:1", "NvmeHeatsink1:1", "NvmeHeatsink2:1"]
DRIVES = [f"SSD{i}:1" for i in range(1, 5)]
HARNESS = ["Fan1LeadB:1", "Fan2LeadB:1", "FanSplice:1", "PiFanLead:1", "FanPlug:1"]
LEADS = ["Fan1LeadA:1", "Fan2LeadA:1"]
LEGS, ARMS = ["Smooth Legs:1"], ["Smooth Arms:1"]


def nuts(kind: str) -> list[str]:
    return [f"Nut{kind}{r}:1" for r in RODS]


# step: (yaw, pitch), camera height in mm, target, new parts as (parts, offset, arrow); the parts of
# earlier steps stay. "alone": a sub-assembly on the bench. "fade": parts to look through.
ISO = (-0.6, 0.45)
STEPS = [
    {"view": (-0.45, 0.75), "ready": ["Base:1"], "new": [(["ZY12PDN:1"], [0, 0, 32], True)]},
    {
        "view": (-0.6, 0.35),
        "fade": ["Base"],
        "new": [
            (nuts("BaseBottom"), [0, 0, -24], True),
            (LEGS, [0, 0, 0], False),
            (nuts("BaseTop"), [0, 0, 32], True),
        ],
    },
    {"view": ISO, "new": [(["L0:1", "Seeed Double NMVe:1", *NVME], [0, 0, 45], True)]},
    {
        "view": ISO,
        "new": [
            (["L1:1", "Raspberry Pi 5:1"], [0, 0, 22], False),
            (["PiCooler:1"], [0, 0, 44], False),
            (["52Pi Double FPC:1"], [0, 0, 66], False),
            (["L3:1"], [0, 0, 80], True),
        ],
    },
    {
        "view": ISO,
        "hide": DRIVES,  # parts of the Penta component
        "new": [(["Radxa Penta:1", "MolexPlug:1"], [0, 0, 30], False), (["L4:1"], [0, 0, 55], True)],
    },
    {"view": ISO, "new": [(ARMS, [0, 0, 0], False), (DRIVES, [0, 0, 70], True)]},
    {
        "view": (2.45, 0.35),
        "alone": True,
        "new": [
            (["Fan Duct:1"], [0, 0, 0], False),
            (["Fans:1", *LEADS], [0, 55, 0], False),
            (["Frame:1"], [0, 110, 0], True),
        ],
    },
    {"view": (2.3, 0.35), "new": [(["Fan Duct:1", "Fans:1", *LEADS, "Frame:1"], [0, 0, 75], True), (HARNESS, [0, 0, 0], False)]},
    {
        "view": ISO,
        "new": [
            (["Side Panel:1"], [0, 0, 60], False),
            (["Cabling:1"], [0, 0, 0], False),
            (["Acrylic Panel:1"], [0, 0, 90], False),
            (["Front Panel:1"], [0, 0, 30], True),
        ],
    },
    {
        "view": ISO,
        "new": [
            (nuts("LidBelow"), [0, 0, 0], False),
            (["Lid:1"], [0, 0, 35], False),
            (nuts("LidTop"), [0, 0, 55], True),
        ],
    },
]  # fmt: skip


class Camera:
    def __init__(self, target, yaw: float, pitch: float, height: float):
        self.target, self.height = target, height
        self.args = {"target": target, "yaw": yaw, "pitch": pitch, "distance": height / VIEW}
        look = (math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch))
        self.right = (math.cos(yaw), -math.sin(yaw), 0.0)
        r = self.right
        self.up = (r[1] * look[2], -r[0] * look[2], r[0] * look[1] - r[1] * look[0])

    def at(self, p) -> tuple[float, float]:
        d = [a - b for a, b in zip(p, self.target)]
        k = SIZE / self.height
        x, y = (sum(a * b for a, b in zip(d, axis)) for axis in (self.right, self.up))
        return SIZE / 2 + k * x, SIZE / 2 - k * y


class Book:
    def __init__(self, s: Session, work: Path):
        self.s, self.work = s, work
        s.call("explode.show", {})
        smooth_rods(s)
        self.paths = occurrences(s)

    # ---------- what a picture shows ----------
    def hidden(self, shown: list[str]) -> list:
        """everything but the shown occurrences"""
        keep = [self.paths[n] for n in shown]
        out: list = list(THREADED)
        for path in self.paths.values():
            inside = any(path[: len(k)] == k for k in keep)
            above = any(k[: len(path)] == path for k in keep)
            if path and not inside and not above:
                out.append(path)
        return out

    def colour(self, new: list[str]) -> None:
        for names, look in ((CASE, {}), (CLEAR, {"opacity": 0.45})):
            for o, body in names.items():
                c = NEW if o in new else GREY
                self.s.call("appearance.assign", {"bodies": [body], "color": c, "pbr": None, **look})

    def picture(self, cam: Camera, hide: list, fade=(), **more) -> Image.Image:
        args = {"source": "model", "grid": False, "axes": False, "transparent": True}
        args |= {"width": SIZE, "height": SIZE, "camera": cam.args, "hide": hide, **more}
        if fade:
            args["opacity"] = [{"percent": 30, "bodies": list(fade)}]
        return Image.open(io.BytesIO(self.s.image("screenshot", args))).convert("RGBA")

    def box(self, names: list[str]) -> list[list[float]]:
        """corners of the box round some occurrences, where they are now"""
        lo, hi = [1e9] * 3, [-1e9] * 3
        for n in names:
            b = self.s.call("component.properties", {"component": n.removesuffix(":1")})["total"]["bbox"]
            lo = [min(p, q) for p, q in zip(lo, b["min"])]
            hi = [max(p, q) for p, q in zip(hi, b["max"])]
        return [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]

    def move(self, names: list[str], offset: list[float], sign: int = 1) -> None:
        if any(offset):
            for n in names:
                if any(self.paths[n][: len(self.paths[m])] == self.paths[m] for m in names if m != n):
                    continue  # rides on its parent
                by = [sign * c for c in offset]
                self.s.call("occurrence.move", {"occurrence": n, "space": "world", "translate": by})

    # ---------- steps ----------
    def step(self, i: int, spec: dict, before: list[str]) -> list[str]:
        new = [n for names, *_ in spec["new"] for n in names]
        self.colour(new)
        shown = ([] if spec.get("alone") else before) + spec.get("ready", []) + new
        cam = Camera([5, 30, 55], *spec["view"], 420)
        arrows = []
        for names, offset, arrow in spec["new"]:
            if arrow:
                arrows.append((self.box(names), offset))
            self.move(names, offset)
        im = self.picture(
            cam, self.hidden(shown) + [self.paths[n] for n in spec.get("hide", [])], spec.get("fade", ())
        )
        for names, offset, _ in spec["new"]:
            self.move(names, offset, -1)
        for corners, offset in arrows:
            self.arrow(im, cam, corners, offset)
        crop(im).save(self.work / f"step-{i}.png")
        return before if spec.get("alone") else shown

    def arrow(self, im: Image.Image, cam: Camera, corners, offset) -> None:
        """beside the part, from where it is drawn to its seat"""
        seat = [cam.at(c) for c in corners]
        (x0, y0), (x1, y1) = cam.at([0, 0, 0]), cam.at(offset)
        dx, dy = x1 - x0, y1 - y0
        cx = sum(p[0] for p in seat) / 8
        cy = sum(p[1] for p in seat) / 8
        if abs(dx) < 1:  # up or down: right of the part
            cx = max(p[0] for p in seat) + 70
        else:  # along y: under the part
            cy = max(p[1] for p in seat) + 40
        draw = ImageDraw.Draw(im)
        tip, tail = (cx, cy), (cx + dx, cy + dy)
        n = math.hypot(dx, dy)
        ux, uy = dx / n, dy / n
        neck = (tip[0] + 60 * ux, tip[1] + 60 * uy)
        draw.line([tail, neck], fill=NEW, width=22)
        draw.polygon(
            [tip, (neck[0] - 38 * uy, neck[1] + 38 * ux), (neck[0] + 38 * uy, neck[1] - 38 * ux)], fill=NEW
        )

    # ---------- details ----------
    def details(self) -> None:
        p = {q["name"]: q["value"] for q in self.s.call("parameters.list", {})["parameters"]}
        self.colour(["Base:1"])
        self.cut("XZ", p["ps_y0"] + 1)
        cam = Camera([p["usb_jx"], 0, (p["z_floor"] + p["z_bb"]) / 2], 0, 0, 27)
        self.picture(cam, self.hidden(["Base:1", "ZY12PDN:1"])).save(self.work / "detail-power.png")
        self.s.call("inspect.section", {"clear": True})
        cam = Camera([p["rod_xr"] - 3, p["rod_yf"], p["z_bb"]], -0.5, -0.8, 34)
        shown = ["Base:1", *(f"NutBaseBottom{r}:1" for r in RODS)]
        self.picture(cam, self.hidden(shown)).save(self.work / "detail-nut.png")
        self.colour(["Frame:1"])
        # cut through a snap arm of the upper fan, seen from +X
        x = p["fan_x"] + p["sn_x"]
        self.cut("YZ", x)
        cam = Camera([x, p["y_sl"] - 7, p["fan_z2"] + p["sl"] / 2], -math.pi / 2, 0, 34)
        shown = ["Fan Duct:1", "Fans:1", "Frame:1"]
        self.picture(cam, self.hidden(shown)).save(self.work / "detail-snap.png")
        self.s.call("inspect.section", {"clear": True})

    def cut(self, plane: str, at: float) -> None:
        self.s.call("inspect.section", {"plane": plane, "at": at, "hatch": False, "flip": plane == "XZ"})

    def fit(self) -> None:
        self.s.call("browser.visibility", {"items": fit.BODIES, "visible": True})
        for n in fit.BODIES:
            self.s.call("appearance.assign", {"bodies": [n], "color": NEW, "pbr": None})
        for n, target, view in (
            ("FitBase", [14, -30, -40], (-0.5, 0.7)),
            ("FitFanDuct", [-23, 90, 103], (2.6, 0.5)),
            ("FitFrame", [-23, 97, 103], (-0.6, 0.4)),
        ):
            cam = Camera(target, *view, 80)
            args = {"source": "model", "grid": False, "axes": False, "transparent": True, "isolate": [n]}
            png = self.s.image("screenshot", {**args, "width": SIZE, "height": SIZE, "camera": cam.args})
            crop(Image.open(io.BytesIO(png)).convert("RGBA")).save(self.work / f"{n.lower()}.png")


def crop(im: Image.Image) -> Image.Image:
    x0, y0, x1, y1 = im.getbbox()
    if min(x0, y0) <= 0 or max(x1, y1) >= SIZE:
        raise ValueError("the picture does not hold the parts: raise the camera height")
    return im.crop((x0, y0, x1, y1)).reduce(2)


def build(s: Session, work: Path, out: Path, log=print) -> None:
    """`out`: where the PDF and the page pictures go"""
    pictures = work / "assembly"
    pictures.mkdir(exist_ok=True)
    book = Book(s, pictures)
    done: list[str] = []
    for i, spec in enumerate(STEPS, 1):
        log(f"  step {i}")
        done = book.step(i, spec, done)
    log("  details")
    book.details()
    book.fit()
    log("  pages")
    pages(pictures, out)


def pages(pictures: Path, out: Path) -> None:
    root = TEMPLATE.parent
    common = ["typst", "compile", "--root", str(root), "--input", f"pictures=/{pictures.relative_to(root)}"]
    for name, extra in (("rbpi-assembly.pdf", []), ("assembly-{p}.png", ["--ppi", "150"])):
        subprocess.run([*common, *extra, str(TEMPLATE), str(out / name)], check=True)
