"""rbpi case renders: writes SolidCraft batches into argv[1] (argv[2]: the agent folder for the frames).

Two looks. Technical: the design file (rbpi-case.sc, v7 stage 14) as modelled; stills with
`solidcraft-cli snapshot`, the animation from tech_frames.json (cached frame files, one
snapshot per frame and camera from tech_cameras.json). Do not use motion.export_animation for
it: it moves every part at once in a straight line, and the boards cut through the leads.
Product: a render copy (from the design, with these steps):

1. render.preset.resolve, then render.preset.apply NATIVE-STUDIO-023 as setup "Product"
   (replace lighting, environment and stage; job gpu_path, denoise; fov in radians).
2. Glass stand-in: the B-rep FrontPanel fails on gpu_path ("glass triangle collapses"),
   thin_sheet and closed_mesh alike. Export FrontPanel as STL, file.insert_mesh it (component
   FrontGlass), hide FrontPanel, bind the acrylic optics to "frontglass" and AcrylicPanel.
   Unbind optics before you hide a body ("saved optical target is hidden").
3. render_materials.json: surfaces (FDM ABS, brushed copper, green PCB) and appearances.
   surface.bind body_index is the render target ordinal: check it with render.library.targets.
   The ordinals here are those of the render copy after v7 stage 14 (with FrontGlass); the
   bindings keep stable targets, so a later design change does not move a bound surface.
4. Stage ground half size 3000 mm (seamless floor), background [196,197,200], exposure -0.6.
5. render_frames.json: the animation. Each frame is real occurrence.move deltas (an active
   exploded view blocks the cache save, and a frame without cache rebuilds for 5 min), a camera,
   and a cached save to frames/fNNN.sc. Close tabs between files (the app limits open designs).
   The staging is in PARTS; the stage floor follows the base. Start from the render copy
   assembled, with no exploded view shown.
6. Render with the CLI (the headless MCP has no gpu_path executor), about 85 s a frame at
   960x1200, 96 samples:
     solidcraft-cli render frames/f000.sc --setup Product --out f000.png --overwrite
   Then join the PNGs into a GIF with Pillow (no ffmpeg on the machine).
   render.settings.set "job" replaces all job options: always send the hdr block with it.
"""

import json, sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"
AGENT = sys.argv[2] if len(sys.argv) > 2 else "."

HDR = {
    "assume_linear_srgb": False,
    "intensity": 1.0,
    "resource": "593b9d1adad30917656095910b039c067de8ab83f4a8744ef5a1fc20c4e67e49",
    "rotation_rad": 3.491592653589793,
}
JOB = lambda samples: {
    "method": "gpu_path",
    "options": {
        "denoise": True,
        "hdr": HDR,
        "max_depth": 8,
        "samples": samples,
        "tone_map": "reinhard",
    },
}


def surf(sid, idx, name, plane):
    return {
        "command": "render.library.surface.bind",
        "params": {
            "name": "Product",
            "surface": {
                "id": sid,
                "body_index": idx,
                "body_name": name,
                "plane": plane,
                "scale": 1,
            },
        },
    }


def look(bodies, color, metallic, rough):
    return {
        "command": "appearance.assign",
        "params": {
            "bodies": bodies,
            "color": color,
            "pbr": {"metallic": metallic, "roughness": rough, "dielectric_ior": 1.5},
        },
    }


def n(base, k):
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
MAT = [
    *[
        surf("SURF-042", i, b, "yz")
        for i, b in (
            (38, "Base"),
            (39, "Lid"),
            (40, "SidePanel"),
            (42, "Frame"),
            (43, "FanDuct"),
        )
    ],
    *[
        surf("SURF-009", i, b, "xy")
        for i, b in ((8, "PiCooler"), (9, "NvmeHeatsink1"), (10, "NvmeHeatsink2"))
    ],
    surf("SURF-036", 182, "Split Line1", "xy"),
    look(sum((n(f"L{i}", 4) for i in range(5)), []), "#b5a642", 1, 0.3),
    {  # every nut brass, as the rods and the standoffs
        "command": "appearance.assign",
        "params": {
            "components": [
                f"Nut{k}{r}"
                for k in ("BaseTop", "BaseBottom", "LidBelow", "LidTop")
                for r in ("FL", "FR", "BL", "BR")
            ],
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
# so it cannot leave sideways. Played backwards to
# assemble. The product floor follows the base (stage centre z), so the base stands on it.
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
    ("L2:1", [0, 0, 54], 0.60, 0.28),
    ("PiCooler:1", [0, 0, 40], 0.63, 0.28),
    ("Raspberry Pi 5:1", [0, 0, 24], 0.66, 0.28),
    ("L1:1", [0, 0, 12], 0.69, 0.28),
    ("NvmeHeatsink1:1", [0, 0, -40], 0.60, 0.28),
    ("NvmeHeatsink2:1", [0, 0, -40], 0.60, 0.28),
    ("NVMe1:1", [0, 0, -20], 0.66, 0.28),
    ("NVMe2:1", [0, 0, -20], 0.66, 0.28),
]
GLASS = (
    "FrontGlass:1",
    [0, -60, 0],
    0.08,
    0.25,
)  # product copy only: the front glass stand-in
N = 96  # frames: 4 hold, 40 apart, 12 hold, 40 together
FLOOR = -50.823  # stage centre z (base underside) when assembled


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def phase(k):
    return (
        0 if k < 4 else (k - 4) / 39 if k < 44 else 1 if k < 56 else 1 - (k - 56) / 39
    )


def poses(parts):
    """per frame: [(occurrence, delta)], camera pull-back E (0..1), base offset z"""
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


def camera(k, E):
    t = k / (N - 1)
    return {"yaw": -0.75 + 0.45 * t, "pitch": 0.4, "E": E}


def move(o, d):
    return {
        "command": "occurrence.move",
        "params": {"occurrence": o, "space": "world", "translate": d},
    }


def product_frames():
    cmds = [{"command": "explode.show", "params": {}}]
    for k, mv, E, bz in poses(PARTS + [GLASS]):
        cmds += [move(o, d) for o, d in mv]
        c = camera(k, E)
        cam = {
            "target": [5, 30, 45 + 50 * E],
            "yaw": c["yaw"],
            "pitch": c["pitch"],
            "distance": 640 + 480 * E,
            "fov": 0.5,
        }
        stage = [
            {
                "id": "studio_ground",
                "center_mm": [0.53, 29.065, FLOOR + bz],
                "half_u_mm": [3000, 0, 0],
                "half_v_mm": [0, 3000, 0],
                "reflectance_linear": [0.45, 0.46, 0.48],
            }
        ]
        cmds.append(
            {
                "command": "render.settings.set",
                "params": {"name": "Product", "set": {"camera": cam, "stage": stage}},
            }
        )
        cmds.append(
            {
                "command": "file.save",
                "params": {"path": f"{AGENT}/frames/f{k:03d}.sc", "cache": True},
            }
        )
    return cmds


def tech_frames():
    """occurrence moves + cached saves; snapshot each with tech_cameras.json (solidcraft-cli snapshot --camera)"""
    cmds, cams = [{"command": "explode.show", "params": {}}], {}
    for k, mv, E, bz in poses(PARTS):
        cmds += [move(o, d) for o, d in mv]
        cmds.append(
            {
                "command": "file.save",
                "params": {"path": f"{AGENT}/tframes/t{k:03d}.sc", "cache": True},
            }
        )
        c = camera(k, E)
        tgt, dist = [5 + 20 * E, 29 + 6 * E, 46 + 29 * E], 335 + 305 * E
        cams[f"t{k:03d}"] = {
            "front": {
                "target": tgt,
                "yaw": c["yaw"],
                "pitch": c["pitch"] - 0.1 * E,
                "distance": dist,
            },
            "back": {
                "target": tgt,
                "yaw": c["yaw"] + 3.14,
                "pitch": c["pitch"] - 0.1 * E,
                "distance": dist,
            },
        }
    return cmds, cams


TECH, CAMS = tech_frames()
OUT = {
    "render_settings": [
        {
            "command": "render.settings.set",
            "params": {
                "name": "Product",
                "set": {
                    "job": JOB(96),
                    "width": 960,
                    "height": 1200,
                    "exposure_ev": -0.6,
                    "background": [196, 197, 200],
                },
            },
        }
    ],
    "render_materials": MAT,
    "render_frames": product_frames(),
    "tech_frames": TECH,
}
for k, v in OUT.items():
    json.dump({"commands": v}, open(T + k + ".json", "w"))
    print(k, len(v))
json.dump(CAMS, open(T + "tech_cameras.json", "w"))
