"""Renders of the case: the technical look (snapshots) and the product look (path traced).

Technical: the design as modelled. Stills with `solidcraft-cli snapshot` (cameras in STILLS);
the animation is one cached frame file per pose (real occurrence moves, see PARTS) and two
snapshots each (front and back), joined into GIFs. Do not use motion.export_animation: it moves
every part at once in a straight line, and the boards cut through the leads.

Product: a render copy of the design (`product_setup`):
1. render.preset.resolve, then render.preset.apply NATIVE-STUDIO-023 as setup "Product"
   (replace lighting, environment and stage; job gpu_path, denoise; fov in radians).
2. Glass stand-in: the B-rep FrontPanel fails on gpu_path ("glass triangle collapses"),
   thin_sheet and closed_mesh alike. Export FrontPanel as STL, file.insert_mesh it (component
   FrontGlass), hide FrontPanel, bind the acrylic optics to "frontglass" and AcrylicPanel.
   Unbind optics before you hide a body ("saved optical target is hidden").
3. Surfaces (FDM ABS, brushed copper, green PCB) and appearances (MAT). surface.bind takes the
   render target's ordinal: looked up by body name (render.library.targets), never fixed.
4. Stage ground half size 3000 mm (seamless floor), background [196,197,200], exposure -0.6.
   render.settings.set "job" replaces all job options: always send the hdr block with it.
Frames and stills are cached saves of that copy; `solidcraft-cli render` renders each one alone
(the headless session has no gpu_path executor): about 85 s a frame at 960x1200 and 96 samples,
about 10 min a 1600x2000 still at 256 samples.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import memory
from .session import Session, SolidCraftError

HDR = {
    "assume_linear_srgb": False,
    "intensity": 1.0,
    "resource": "593b9d1adad30917656095910b039c067de8ab83f4a8744ef5a1fc20c4e67e49",
    "rotation_rad": 3.491592653589793,
}


def job(samples: int) -> dict:
    return {
        "method": "gpu_path",
        "options": {
            "denoise": True,
            "hdr": HDR,
            "max_depth": 8,
            "samples": samples,
            "tone_map": "reinhard",
        },
    }


PRESET = "NATIVE-STUDIO-023"
SETUP = "Product"
ACRYLIC = {
    "ior": 1.49,
    "absorption_per_mm": [0.02, 0.008, 0.006],
    "boundary": "thin_sheet",
    "thickness_mm": 3,
    "shadow_transmission": True,
}
FLOOR = -50.823  # stage centre z (base underside) when assembled


def stage(dz: float = 0.0) -> list[dict]:
    return [
        {
            "id": "studio_ground",
            "center_mm": [0.53, 29.065, FLOOR + dz],
            "half_u_mm": [3000, 0, 0],
            "half_v_mm": [0, 3000, 0],
            "reflectance_linear": [0.45, 0.46, 0.48],
        }
    ]


# ---------- materials ----------
def n(base: str, k: int) -> list[str]:
    return [base] + [f"{base} ({i})" for i in range(2, k + 1)]


CHIPS = (
    n("Boss-Extrude2", 6)
    + n("Boss-Extrude1", 4)
    + ["Fillet1"]
    + [f"Boss-Extrude{i}" for i in (7, 8, 9, 10, 11, 12, 15, 17, 18, 19, 20, 21)]
    + [f"Boss-Extrude13[{i}]" for i in range(1, 5)]
    + [f"Boss-Extrude14[{i}]" for i in range(1, 8)]
    + ["Boss-Extrude16[1]", "Boss-Extrude16[2]"]
)
SURFACES = [  # library surface, body, texture plane
    *[("SURF-042", b, "yz") for b in ("Base", "Lid", "SidePanel", "Frame", "FanDuct")],
    *[("SURF-009", b, "xy") for b in ("PiCooler", "NvmeHeatsink1", "NvmeHeatsink2")],
    ("SURF-036", "Split Line1", "xy"),  # the Penta PCB
]
NUTS = [
    f"Nut{k}{r}" for k in ("BaseTop", "BaseBottom", "LidBelow", "LidTop") for r in ("FL", "FR", "BL", "BR")
]


def look(bodies, color, metallic, rough) -> dict:
    return {
        "command": "appearance.assign",
        "params": {
            "bodies": bodies,
            "color": color,
            "pbr": {"metallic": metallic, "roughness": rough, "dielectric_ior": 1.5},
        },
    }


LOOKS = [
    look([b for i in (0, 1, 3, 4) for b in n(f"L{i}", 4)], "#b5a642", 1, 0.3),  # brass standoffs
    {
        "command": "appearance.assign",
        "params": {
            "components": NUTS,
            "color": "#b5a642",
            "pbr": {"metallic": 1, "roughness": 0.3, "dielectric_ior": 1.5},
        },
    },
    look(n("PCB", 3), "#111315", 0, 0.42),
    look(n("SSD", 2), "#141414", 0, 0.45),
    look(n("Case", 4), "#8e9297", 0.7, 0.42),
    look(n("Plug", 4), "#1a1a1a", 0, 0.6),
    look(n("NONE", 5) + ["NONE (7)"], "#cfd1d4", 1, 0.28),
    look(["NONE (6)"] + n("GPIO", 2), "#151515", 0, 0.55),
    look(CHIPS, "#1d1d20", 0, 0.5),  # Pi 5 chips (body names from the STEP import)
    look(["Imported1"], "#e6e1d3", 0, 0.5),
]

# ---------- animation (both looks) ----------
# The ExplodedFull offsets, played in stages so that nothing passes through anything:
# lid, panels, base down, the power leads out to +X (into the room of the side panel, through
# the open V-gap between the shrouds), back frame + duct + fans with the fan leads A, then the stack
# from the top down (an upper part starts first and moves further, so every gap only grows). The
# fan harness (leads B, splice, Pi lead, plug) rides with the 52Pi HAT: the leads span the rods in y,
# so it cannot leave sideways. Played backwards to assemble. The product floor follows the base.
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
GLASS = ("FrontGlass:1", [0, -60, 0], 0.08, 0.25)  # product copy only: the front glass stand-in
N = 96  # frames: 4 hold, 40 apart, 12 hold, 40 together


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def phase(k: int) -> float:
    return 0 if k < 4 else (k - 4) / 39 if k < 44 else 1 if k < 56 else 1 - (k - 56) / 39


def poses(parts):
    """per frame: k, [(occurrence, delta)], camera pull-back E (0..1), base offset z"""
    cur = {o: [0, 0, 0] for o, *_ in parts}
    for k in range(N):
        e, out = phase(k), []
        for o, t, d0, du in parts:
            p = [c * ease((e - d0) / du) for c in t]
            d = [p[i] - cur[o][i] for i in range(3)]
            if max(map(abs, d)) > 1e-6:
                out.append((o, [round(x, 4) for x in d]))
                cur[o] = p
        # the camera pulls back as fast as the lid and the base leave (first quarter of the explode)
        yield k, out, ease(min(1.0, e / 0.25)), cur["Base:1"][2]


def yaw(k: int) -> float:
    return -0.75 + 0.45 * k / (N - 1)


def move(o: str, d) -> dict:
    return {"command": "occurrence.move", "params": {"occurrence": o, "space": "world", "translate": d}}


def tech_camera(k: int, E: float, back: bool) -> dict:
    return {
        "target": [5 + 20 * E, 29 + 6 * E, 46 + 29 * E],
        "yaw": yaw(k) + (3.14 if back else 0),
        "pitch": 0.4 - 0.1 * E,
        "distance": 335 + 305 * E,
    }


def product_camera(k: int, E: float) -> dict:
    return {
        "target": [5, 30, 45 + 50 * E],
        "yaw": yaw(k),
        "pitch": 0.4,
        "distance": 640 + 480 * E,
        "fov": 0.5,
    }


# ---------- stills ----------
PANELS_CLEAR = [
    "SidePanel:opacity=0.12",
    "AcrylicPanel:opacity=0.1",
    "FrontPanel:opacity=0.1",
    "Lid:opacity=0.15",
]
EXPLODED = {"commands": [{"command": "explode.show", "params": {"view": "ExplodedFull"}}]}
STILLS = {  # name: size, camera or view, extra snapshot options
    "iso": (1400, {"target": [5, 29, 46], "yaw": -0.75, "pitch": 0.4, "distance": 335}, {}),
    "front": (1400, {"target": [5, 29, 48], "yaw": -0.35, "pitch": 0.3, "distance": 300}, {}),
    "back": (1400, {"target": [5, 29, 48], "yaw": 2.4, "pitch": 0.4, "distance": 300}, {}),
    "exploded": (
        1400,
        {"target": [25, 35, 75], "yaw": -0.75, "pitch": 0.3, "distance": 640},
        {"script": EXPLODED},
    ),
    "shroud": (1000, {"target": [8, 72, 45], "yaw": -1.15, "pitch": 0.3, "distance": 340}, {}),
    "top": (1000, "top", {}),
    "bottom": (1000, "bottom", {}),
    "acrylic": (1000, {"target": [1.5, 26, 43], "yaw": 0.9, "pitch": 0.3, "distance": 420}, {}),
    "lid": (1000, {"target": [5, 29, 46], "yaw": 0.6, "pitch": 0.55, "distance": 420}, {}),
    "usbc": (1000, {"target": [5, -47, -30], "yaw": -0.4, "pitch": 0.25, "distance": 170}, {}),
    "penta": (
        1000,
        {"target": [15, -47, 25], "yaw": -0.3, "pitch": 0.2, "distance": 190},
        {"bodies": PANELS_CLEAR},
    ),
    "cables": (
        1000,
        {"target": [10, 30, 30], "yaw": 2.4, "pitch": 0.35, "distance": 330},
        {"bodies": PANELS_CLEAR + ["FanDuct:opacity=0.25", "Frame:opacity=0.25"]},
    ),
    "leads": (
        1000,
        {"target": [12, 20, 5], "yaw": 0.55, "pitch": 0.85, "distance": 220},
        {"section": "z=18"},
    ),
    "stack": (
        1000,
        {"target": [0, 10, 2], "yaw": -0.4, "pitch": 1.1, "distance": 170},
        {"section": "z=3"},
    ),
    "cooler": (
        1000,
        {"target": [-20, -14, 0], "yaw": -0.6, "pitch": 0.55, "distance": 110},
        {"section": "z=5.47"},  # just over the cooler top (hat_b), under the 52Pi HAT
    ),
}
PRODUCT_STILLS = {  # name: camera, frame pose (None: assembled)
    "product-hero": ({"target": [5, 30, 46], "yaw": -0.55, "pitch": 0.32, "distance": 600, "fov": 0.5}, None),
    "product-back": ({"target": [5, 30, 46], "yaw": 2.45, "pitch": 0.38, "distance": 600, "fov": 0.5}, None),
    "product-exploded": (
        {"target": [10, 32, 95], "yaw": -0.5, "pitch": 0.4, "distance": 1120, "fov": 0.5},
        50,
    ),
}


def snapshot(design: Path, out: Path, size: int, cam, opts: dict, work: Path) -> None:
    args = ["solidcraft-cli", "snapshot"]
    if "script" in opts:
        script = work / f"{out.stem}.json"
        script.write_text(json.dumps(opts["script"]))
        args.append(str(script))
    args += ["--in", str(design), "--out", str(out), "--width", str(size), "--height", str(size)]
    args += ["--no-grid", "--no-axes", "--quality", "fine"]
    args += ["--view", cam] if isinstance(cam, str) else ["--camera", json.dumps(cam)]
    for b in opts.get("bodies", []):
        args += ["--body", b]
    if "section" in opts:
        args += ["--section", opts["section"]]
    memory.wait_free()
    subprocess.run(args, check=True)


def tech_stills(cached: Path, out: Path, work: Path, only=None, log=print) -> None:
    for name, (size, cam, opts) in STILLS.items():
        png = out / f"{name}.png"
        if (only and name not in only) or (png.exists() and not only):
            continue
        log(f"  still {name}")
        snapshot(cached, png, size, cam, opts, work)


def tech_frames(s: Session, frames: Path, log=print) -> None:
    """cached frame files t000.sc .. t095.sc (occurrence moves; an active exploded view blocks the cache)"""
    frames.mkdir(parents=True, exist_ok=True)
    s.call("explode.show", {})
    for k, mv, _E, _bz in poses(PARTS):
        s.run([move(o, d) for o, d in mv], log=lambda m: None)
        s.save(frames / f"t{k:03d}.sc", cache=True)
        log(f"  frame t{k:03d}")


def tech_animation(frames: Path, out: Path, work: Path, log=print) -> None:
    """front and back snapshot per frame, then exploded.gif and exploded-back.gif"""
    pngs = work / "tframes"
    pngs.mkdir(parents=True, exist_ok=True)
    E = {k: e for k, _mv, e, _bz in poses(PARTS)}
    for k in range(N):
        for side in ("front", "back"):
            png = pngs / f"{side}{k:03d}.png"
            if png.exists():
                continue
            cam = tech_camera(k, E[k], side == "back")
            args = ["solidcraft-cli", "snapshot", "--in", str(frames / f"t{k:03d}.sc"), "--out", str(png)]
            args += ["--width", "800", "--height", "900", "--no-grid", "--no-axes", "--quality", "fine"]
            args += ["--camera", json.dumps(cam)]
            memory.wait_free()
            subprocess.run(args, check=True)
        log(f"  snapshots {k + 1}/{N}")
    gif([pngs / f"front{k:03d}.png" for k in range(N)], out / "exploded.gif")
    gif([pngs / f"back{k:03d}.png" for k in range(N)], out / "exploded-back.gif")


def gif(pngs: list[Path], out: Path, size=None, dither=False) -> None:
    from PIL import Image

    frames = [Image.open(p).convert("RGB") for p in pngs]
    if size:
        frames = [f.resize(size, Image.LANCZOS) for f in frames]
    pal = frames[min(50, len(frames) - 1)].quantize(colors=255, method=Image.MEDIANCUT)
    d = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    q = [f.quantize(palette=pal, dither=d) for f in frames]
    q[0].save(out, save_all=True, append_images=q[1:], duration=42, loop=0, optimize=True)


# ---------- product look ----------
def ordinal(s: Session, body: str) -> int:
    """the render target ordinal of a body (render.library.targets), by its name"""
    res = s.call("render.library.targets", {"query": body, "limit": 64})
    for t in walk(res):
        name = t.get("body_name") or t.get("name")
        idx = next((t[k] for k in ("body_index", "ordinal", "index") if isinstance(t.get(k), int)), None)
        if name == body and idx is not None:
            return idx
    raise LookupError(f"no render target {body!r}: {json.dumps(res)[:400]}")


def walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)


class Revision:
    """the render setup's own revision counter (not the document revision).
    render.preset.resolve gives it; every accepted change of the setup adds 1."""

    def __init__(self, value: int) -> None:
        self.value = value

    def call(self, s: Session, command: str, params: dict) -> dict:
        """a command that needs expected_revision; on "stale" try the next few values"""
        last = None
        for rev in range(self.value, self.value + 4):
            try:
                out = s.call(command, {**params, "expected_revision": rev})
            except SolidCraftError as e:
                if "stale" not in str(e):
                    raise
                last = e
                continue
            self.value = rev + 1
            return out
        raise last


def product_setup(s: Session, work: Path, log=print) -> None:
    """turn the open design into the product render copy (steps 1-4 of the module doc)"""
    log("  preset")
    r = s.call("render.preset.resolve", {"id": PRESET, "name": SETUP, "set": {"job": job(96)}})
    rev = Revision(r["revision"])
    rev.call(
        s,
        "render.preset.apply",
        {
            "id": PRESET,
            "name": SETUP,
            "replace_lighting_and_environment": True,
            "replace_stage": True,
            "set": {"job": job(96)},
        },
    )
    log("  glass stand-in")
    # the preset may bind the acrylic optics to the B-rep FrontPanel: unbind before hiding it
    cfg = s.call("render.settings.get", {"name": SETUP})
    for o in walk(cfg):
        tgt = o.get("target")
        if isinstance(tgt, dict) and tgt.get("definition") == "FrontPanel" and "optics" in json.dumps(o):
            rev.call(s, "render.optics.unbind", {"name": SETUP, "target": tgt})
    stl = (work / "frontglass.stl").resolve()
    s.call("file.export", {"path": str(stl), "bodies": ["FrontPanel"], "format": "stl"})
    s.call("file.insert_mesh", {"path": str(stl), "name": "FrontGlass"})
    s.call("browser.visibility", {"items": ["FrontPanel"], "visible": False})
    for body in ("frontglass", "AcrylicPanel"):
        rev.call(
            s,
            "render.optics.bind",
            {"name": SETUP, "body_index": ordinal(s, body), "body_name": body, "optics": ACRYLIC},
        )
    log("  materials")
    for sid, body, plane in SURFACES:
        s.call(
            "render.library.surface.bind",
            {
                "name": SETUP,
                "surface": {
                    "id": sid,
                    "body_index": ordinal(s, body),
                    "body_name": body,
                    "plane": plane,
                    "scale": 1,
                },
            },
        )
    s.run(LOOKS, log=lambda m: None)
    s.call(
        "render.settings.set",
        {
            "name": SETUP,
            "set": {
                "job": job(96),
                "width": 960,
                "height": 1200,
                "exposure_ev": -0.6,
                "background": [196, 197, 200],
                "stage": stage(),
            },
        },
    )


def product_files(s: Session, frames: Path, log=print) -> None:
    """cached saves of the render copy: one per animation frame (pNNN.sc) and one per still"""
    frames.mkdir(parents=True, exist_ok=True)
    s.call("explode.show", {})
    still_at = {pose: name for name, (_c, pose) in PRODUCT_STILLS.items()}
    for k, mv, E, bz in poses(PARTS + [GLASS]):
        s.run([move(o, d) for o, d in mv], log=lambda m: None)
        s.call(
            "render.settings.set",
            {"name": SETUP, "set": {"camera": product_camera(k, E), "stage": stage(bz)}},
        )
        s.save(frames / f"p{k:03d}.sc", cache=True)
        if k in still_at:
            name = still_at[k]
            cam = PRODUCT_STILLS[name][0]
            s.call(
                "render.settings.set",
                {"name": SETUP, "set": {"camera": cam, "job": job(256), "width": 1600, "height": 2000}},
            )
            s.save(frames / f"{name}.sc", cache=True)
            s.call(
                "render.settings.set",
                {"name": SETUP, "set": {"job": job(96), "width": 960, "height": 1200}},
            )
        log(f"  frame p{k:03d}")
    # the assembled stills: back to frame 0's pose (the last frame is assembled again)
    for name, (cam, pose) in PRODUCT_STILLS.items():
        if pose is None:
            s.call(
                "render.settings.set",
                {
                    "name": SETUP,
                    "set": {"camera": cam, "job": job(256), "width": 1600, "height": 2000, "stage": stage()},
                },
            )
            s.save(frames / f"{name}.sc", cache=True)


def render_file(sc: Path, png: Path, timeout: int = 1800) -> None:
    memory.wait_free(need_gb=3)
    subprocess.run(
        [
            "solidcraft-cli",
            "render",
            str(sc),
            "--setup",
            SETUP,
            "--out",
            str(png),
            "--overwrite",
            "--timeout",
            str(timeout),
        ],
        check=True,
    )


def product_render(frames: Path, out: Path, work: Path, stills=True, animation=True, log=print) -> None:
    """one render at a time; a PNG that exists is skipped, so a stopped run goes on where it was"""
    if stills:
        for name in PRODUCT_STILLS:
            png = out / f"{name}.png"
            if not png.exists():
                log(f"  render {name} (about 10 min)")
                render_file(frames / f"{name}.sc", png)
    if animation:
        pngs = work / "pframes"
        pngs.mkdir(parents=True, exist_ok=True)
        for k in range(N):
            png = pngs / f"p{k:03d}.png"
            if not png.exists():
                log(f"  render frame {k + 1}/{N} (about 85 s)")
                render_file(frames / f"p{k:03d}.sc", png)
        gif(
            [pngs / f"p{k:03d}.png" for k in range(N)],
            out / "product-exploded.gif",
            size=(480, 600),
            dither=True,
        )
