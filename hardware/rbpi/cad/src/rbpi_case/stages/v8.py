"""v8 stages (owner, 2026-12-27), on top of the v7 design. Each stage is a function of the open session.

- square: every wall that sits in a groove (back frame, duct flange) gets square corners, as the panels
  already have. The outer shroud sections and the frame collars follow, so the flat sides meet square.
- airflow: five grille slots per fan instead of four; the lead hole in the lower shroud only as large as
  the two leads (it was sized for plugs the soldered harness no longer has).
- boards: the 52Pi HAT, the Seeed HAT and the NVMe sticks were plain plates in the part STEP. They are
  modelled from the vendor photos (docs/hardware, docs/references). The 2.5" drives get labels.
- looks: one colour per material for the whole stack, by body or by face.
- parts: material, part number and description of each case part, for the parts list of the drawings.
"""

from __future__ import annotations

import math

from ..session import Session
from .v7 import CH, CM, FRONTP, RODS, XY, P, act, box, comp, ext, rect, rr, sk

QUIET = {"log": lambda m: None}


def threads(s: Session) -> list[str]:
    return [f["name"] for f in s.timeline() if f["type"] == "ThreadFeature" or "CoolThread" in f["name"]]


def suppress(s: Session, features: list[str], on: bool) -> None:
    s.call("timeline.suppress", {"features": features, "suppressed": on})


# ---------- square corners ----------
def swap(s: Session, component: str, old: str, plane, profile: list[dict], feature: str, edit) -> None:
    """a new sketch takes the timeline place and the job of an old one"""
    new = f"{old}Sq"
    s.run([act(component), *sk(new, plane, profile), act(0)], **QUIET)
    s.call("timeline.reorder", {"feature": new, "position": f"<pos:{old}>"})
    s.call("timeline.edit", {"feature": feature, "set": edit(f"<id:{new}>")})


def square(s: Session) -> None:
    plate = [rect(["x_on", "pz0"], ["x_op", "pz1"])]
    swap(s, "Frame", "FrameOutline", FRONTP("y_go"), plate, "FramePlate", lambda i: {"sketch": i})
    collar = "(sl / 2 + clr + wall)"
    swap(
        s,
        "Frame",
        "FrameCollarSide",
        FRONTP("y_gi"),
        [rect(["x_on", f"{z} - {collar}"], ["x_op", f"{z} + {collar}"]) for z in ("fan_z1", "fan_z2")],
        "Collars",
        lambda i: {"sketch": i},
    )
    swap(s, "Fan Duct", "DuctFlange", FRONTP("y_bi"), plate, "FlangePlate", lambda i: {"sketch": i})
    for i, z0, z1, fz in ((1, "z_floor", "z_split", "fan_z1"), (2, "z_split", "z_lid", "fan_z2")):
        mouth, sleeve = f"MouthSide{i}", f"SleeveSide{i}"
        s.run(
            [
                act("Fan Duct"),
                *sk(f"{mouth}Sq", FRONTP("y_bo"), [rect(["x_on", z0], ["x_op", z1])]),
                *sk(
                    f"{sleeve}Sq",
                    FRONTP("y_sl"),
                    [rect(["x_on", f"{fz} - sl / 2"], ["x_op", f"{fz} + sl / 2"])],
                ),
                act(0),
            ],
            **QUIET,
        )
        for name in (mouth, sleeve):
            s.call("timeline.reorder", {"feature": f"{name}Sq", "position": f"<pos:{name}>"})
        sections = [{"sketch": f"<id:{n}Sq>", "profiles": {"type": "all"}} for n in (mouth, sleeve)]
        s.call("timeline.edit", {"feature": f"Shroud{i}", "set": {"sections": sections}})
    old = ["FrameOutline", "FrameCollarSide", "DuctFlange"]
    old += [f"{n}{i}" for n in ("MouthSide", "SleeveSide") for i in (1, 2)]
    s.call("timeline.delete", {"features": old})


# ---------- airflow ----------
AIRFLOW = [
    CH("g_nx", "floor((fan - 2 mm - slot_w) / slot_p) + 1"),
    CM("g_nx", "fan grille slots per fan (the field is as wide as the fan bore)"),
    CH("cs_h", "8 mm"),
    CM("cs_w", "lead hole in the lower shroud top (x): both fan leads side by side, no plugs"),
    CM("cs_h", "lead hole length (y): the leads bend through it; larger only leaks air"),
]


# ---------- boards ----------
def circles(points, d) -> list[dict]:
    return [
        {"command": "sketch.circle.center", "params": {"center": [x, y], "diameter": d}} for x, y in points
    ]


def blocks(name: str, z: str, h, rects, down=False) -> list[dict]:
    """one sketch and one extrude for many parts of one height: rects are (x0, y0, x1, y1)"""
    return [
        *sk(f"{name}Sketch", XY, [rect([x0, y0], [x1, y1]) for x0, y0, x1, y1 in rects], offset=z),
        ext(name, f"{name}Sketch", h, "new", direction="negative" if down else None, body=name),
    ]


def text(value: str, at, height, **opt) -> dict:
    return {"command": "sketch.text", "params": {"text": value, "at": at, "height": height, **opt}}


def group(name: str, parent: str, commands: list[dict]) -> list[dict]:
    """a component of its own under the board: one colour, and it moves with the board"""
    return [*comp(name, parent), *commands, act(0)]


ROD_POINTS = list(RODS.values())


def b12_px(cx, cy, w, h):
    """52pi-b12.png (GPIO at the right = +X, FFC notch at the top = +Y) to world mm"""
    x, y = -27.168 + (cx - 50) / 9.23, 43.285 - (cy - 37) / 9.17
    dx, dy = w / 9.23 / 2, h / 9.17 / 2
    return tuple(round(v, 3) for v in (x - dx, y - dy, x + dx, y + dy))


B12_PASSIVES = [
    *[(x, 48, 11, 20) for x in (118, 129)],
    *[(x, 53, 11, 20) for x in (143, 154)],
    *[(x, 86, 14, 26) for x in (165, 182, 456, 471, 486)],
    *[(x, 176, 9, 20) for x in (121, 132, 151, 162, 188, 199, 210)],
    *[(x, 324, 9, 20) for x in (107, 118, 138, 164, 182, 195, 208)],
    *[(84, y, 20, 9) for y in (193, 205, 217, 229, 261, 273, 285)],
    *[(237, y, 20, 9) for y in (246, 268, 280, 292)],
    *[(370, y, 11, 9) for y in (141, 154, 167)],
    *[(x, 161, 14, 26) for x in (386, 402)],
    *[(270, y, 20, 14) for y in (292, 321, 430, 460)],
    *[(x, 299, 9, 14) for x in (425, 437)],
    *[(x, 371, 9, 14) for x in (417, 429, 441)],
    *[(456, y, 9, 18) for y in (227, 262, 400, 437)],
    (66, 166, 22, 13),
    (98, 166, 22, 13),
    (394, 191, 26, 14),
]
B12_FFC = [(326, 98), (326, 236), (326, 376)]  # From Pi, To HAT1, To HAT2


def b12() -> list[dict]:
    top = "hat_z"
    x0, y0, x1, y1 = -27.168, -21.715, 28.832, 43.285
    nx0, _, nx1, _ = b12_px(306.5, 50, 203, 0)
    sx0, sy0, sx1, sy1 = b12_px(152.5, 460, 159, 20)
    gold = [
        text("52Pi", [-6.5, -11.2], 6),
        text("Double FPC PCIe HAT", [-20.2, -16.4], 2.4),
        text("for Raspberry Pi 5", [1.8, -20.2], 1.5),
    ]
    return [
        act("PCIe Splitter"),
        *sk(
            "B12Outline",
            XY,
            [
                rr([x0, y0], [x1, y1], 3),
                rr([sx0, sy0], [sx1, sy1], round((sy1 - sy0) / 2 - 0.01, 3)),
                *circles(ROD_POINTS, 2.75),
            ],
            offset="hat_z - hat_t",
        ),
        ext("B12Board", "B12Outline", "hat_t", "new", body="B12Board"),
        *sk(
            "B12Notch",
            XY,
            [
                {
                    "command": "sketch.line",
                    "params": {
                        "points": [[nx0, 44], [nx0 + 1.2, 40.6], [nx1 - 1.2, 40.6], [nx1, 44]],
                        "closed": True,
                    },
                }
            ],
            offset="hat_z - hat_t - 1 mm",
        ),
        ext("B12NotchCut", "B12Notch", "hat_t + 2 mm", "cut", "B12Board"),
        act(0),
        *group(
            "B12 passives",
            "PCIe Splitter",
            blocks("B12Passives", top, 0.55, [b12_px(*p) for p in B12_PASSIVES]),
        ),
        *group(
            "B12 chips",
            "PCIe Splitter",
            [
                *blocks("B12Switch", top, 0.85, [b12_px(155.5, 249, 69, 68)]),
                *blocks("B12Inductors", top, 2, [b12_px(104, 129, 58, 52), b12_px(443, 163, 50, 53)]),
                *blocks(
                    "B12Regulators",
                    top,
                    1.1,
                    [
                        b12_px(432, 338, 28, 50),
                        *[b12_px(x, y, 27, 28) for x, y in ((124, 83), (421, 110))],
                        *[b12_px(430, y, 26, 14) for y in (232, 268, 402, 439)],
                    ],
                ),
            ],
        ),
        *group(
            "B12 FFC sockets",
            "PCIe Splitter",
            blocks("B12Ffc", top, 1.9, [b12_px(x, y - 4, 118, 32) for x, y in B12_FFC]),
        ),
        *group(
            "B12 FFC latches",
            "PCIe Splitter",
            blocks("B12Latch", top, 1.5, [b12_px(x, y + 18, 104, 10) for x, y in B12_FFC]),
        ),
        *group(
            "B12 print",
            "PCIe Splitter",
            [
                *sk("B12PrintSketch", XY, gold, offset=top),
                ext("B12Print", "B12PrintSketch", 0.03, "new", body="B12Print"),
            ],
        ),
    ]


# Seeed board: the M.2 side faces down, the notch (microSD) is at +Y, the sockets at -Y
SB, ST = -13.523, -12.123  # board faces (from the part STEP)
SLOTS_X = (-10.22, 11.78)  # M.2 centre lines (from the part STEP)
SSD_Y0 = -40.06  # contact end of the sticks


def seeed() -> list[dict]:
    m2_nuts = [(x, SSD_Y0 + length) for x in SLOTS_X for length in (80, 60, 42, 30)]
    chip = 6.8 / math.sqrt(2)
    passives = [(3.5 + 1.6 * i, -7.4, 4.3 + 1.6 * i, -5.9) for i in range(3)]
    passives += [(-6.5, y, -5, y + 0.8) for y in (-6, -4.4, 0, 1.6)]
    passives += [(x, 11, x + 0.8, 12.5) for x in (17.5, 19.2, 22, 23.6, 25.2)]
    passives += [(x, -33, x + 1.5, -32.2) for x in (-19, -11, -3, 5, 13, 21)]
    return [
        act("Seeed Double NMVe"),
        *sk(
            "SeeedOutline",
            XY,
            [rr([-27.188, -41.705], [28.812, 43.295], 3), *circles([*ROD_POINTS, *m2_nuts], 2.75)],
            offset=f"{SB} mm",
        ),
        ext("SeeedBoard", "SeeedOutline", ST - SB, "new", body="SeeedBoard"),
        *sk("SeeedNotch", XY, [rr([-6.86, 36.6], [8.87, 48], 2)], offset=f"{SB - 1} mm"),
        ext("SeeedNotchCut", "SeeedNotch", 4, "cut", "SeeedBoard"),
        act(0),
        *group(
            "Seeed M.2 sockets",
            "Seeed Double NMVe",
            [
                *blocks(
                    "M2Socket",
                    f"{SB} mm",
                    4.2,
                    [(x - 10.95, -41.5, x + 10.95, -34.6) for x in SLOTS_X],
                    down=True,
                ),
                *[
                    {
                        "command": "solid.box",
                        "params": {
                            "name": f"M2SocketSlot{i}",
                            "operation": "cut",
                            "targets": [b],
                            "corner": [x - 10.1, "-40.2 mm", f"{SB} mm - m2_st - m2_t - 0.1 mm"],
                            "length": 20.2,
                            "width": 7,
                            "height": "m2_t + 0.2 mm",
                        },
                    }
                    for i, (b, x) in enumerate(zip(("M2Socket", "M2Socket (2)"), SLOTS_X), 1)
                ],
            ],
        ),
        *group(
            "Seeed M.2 nuts",
            "Seeed Double NMVe",
            [
                *sk("M2NutSketch", XY, circles(m2_nuts, 4.4) + circles(m2_nuts, 2.75), offset=f"{SB} mm"),
                ext("M2Nut", "M2NutSketch", "m2_st", "new", direction="negative", body="M2Nut"),
            ],
        ),
        *group(
            "Seeed chips",
            "Seeed Double NMVe",
            [
                *sk(
                    "SeeedSwitchSketch",
                    XY,
                    [
                        {
                            "command": "sketch.line",
                            "params": {
                                "points": [[0, -2.7 - chip], [chip, -2.7], [0, -2.7 + chip], [-chip, -2.7]],
                                "closed": True,
                            },
                        }
                    ],
                    offset=f"{ST} mm",
                ),
                ext("SeeedSwitch", "SeeedSwitchSketch", 0.9, "new", body="SeeedSwitch"),
                *blocks("SeeedPower", f"{ST} mm", 1.6, [(22.8, -5.6, 27, -1.4), (22.6, 2, 25.4, 4.8)]),
            ],
        ),
        *group(
            "Seeed FFC socket",
            "Seeed Double NMVe",
            blocks("SeeedFfc", f"{ST} mm", 1.9, [(7.4, 31.8, 20, 36.2)]),
        ),
        *group("Seeed passives", "Seeed Double NMVe", blocks("SeeedPassives", f"{ST} mm", 0.55, passives)),
    ]


# sticks: y ranges from the contact end (mm), widths from the photos
STICKS = {
    # Patriot P300: DRAM-less, controller and up to four NAND packages under one white label
    "NVMe1": {
        "x": SLOTS_X[0],
        "chips": [(9, 20, 11), (24, 38, 18), (40, 54, 18)],
        "label": (6, 73, 18.7),
    },
    # Samsung 970 EVO: controller, DRAM, two NAND packages under a black label
    "NVMe2": {
        "x": SLOTS_X[1],
        "chips": [(7.7, 23.4, 15.7), (25.5, 36.5, 15), (44, 58.8, 18), (59.8, 74.5, 18)],
        "label": (7.7, 76, 17),
    },
}


def stick(name: str, d: dict) -> list[dict]:
    x, y0 = d["x"], SSD_Y0
    zb = f"{SB} mm - m2_st - m2_t"  # component side: down
    contacts = [
        (x - 9.7 + 0.5 * i, y0 + 0.2, x - 9.7 + 0.5 * i + 0.35, y0 + 2.6)
        for i in range(39)
        if abs(-9.7 + 0.5 * i + 0.175 - 6.125) > 1
    ]
    key = [
        rect([x - 12, y0 - 1], [x - 9.925, y0 + 5.6]),
        rect([x + 9.925, y0 - 1], [x + 12, y0 + 5.6]),
        rr([x + 5.525, y0 - 2], [x + 6.725, y0 + 3.5], 0.59),
        *circles([(x, y0 + 80)], 3.5),
    ]
    return [
        act(name),
        *sk(f"{name}Outline", XY, [rect([x - 11, y0], [x + 11, y0 + 80])], offset=zb),
        ext(f"{name}Board", f"{name}Outline", "m2_t", "new", body=f"{name}Board"),
        *sk(f"{name}Key", XY, key, offset=f"{zb} - 1 mm"),
        ext(f"{name}KeyCut", f"{name}Key", "m2_t + 2 mm", "cut", f"{name}Board"),
        act(0),
        *group(
            f"{name} chips",
            name,
            blocks(
                f"{name}Chips",
                zb,
                "m2_c - 0.08 mm",
                [(x - w / 2, y0 + a, x + w / 2, y0 + b) for a, b, w in d["chips"]],
                down=True,
            ),
        ),
        *group(f"{name} contacts", name, blocks(f"{name}Contacts", zb, 0.03, contacts, down=True)),
        *group(
            f"{name} label",
            name,
            blocks(
                f"{name}Label",
                f"{zb} - m2_c + 0.08 mm",
                0.08,
                [(x - d["label"][2] / 2, y0 + d["label"][0], x + d["label"][2] / 2, y0 + d["label"][1])],
                down=True,
            ),
        ),
        *group(
            f"{name} screw",
            name,
            [
                *sk(f"{name}ScrewSketch", XY, circles([(x, y0 + 80)], 5), offset=zb),
                ext(
                    f"{name}Screw",
                    f"{name}ScrewSketch",
                    1.2,
                    "new",
                    direction="negative",
                    body=f"{name}Screw",
                ),
            ],
        ),
    ]


def pads() -> list[dict]:
    out = []
    for i in (1, 2):
        corner = [f"nv_x{i} - nv_w / 2", "nv_yc - nv_l / 2", "nv_z - nv_pad"]
        pad = box(f"NvPad{i}", "new", None, corner, "nv_w", "nv_l", "nv_pad")
        pad["params"]["body_name"] = f"NvPad{i}"
        out += group(f"NVMe pad {i}", f"NvmeHeatsink{i}", [pad])
    return out


def drives() -> list[dict]:
    """labels on both faces of the 2.5" drives; the drives themselves come from the part STEP"""
    out = []
    yc, zc = 6.95, 82.0
    # the part STEP names the two right drives SSD4 (x 2) and SSD3 (x 13.5): the labels count from the left
    for n, component, x0 in ((1, "SSD1", -21.0), (2, "SSD2", -9.5), (3, "SSD4", 2.0), (4, "SSD3", 13.5)):
        for side, x, xdir in (("Top", x0 + 7, 1), ("Bottom", x0, -1)):
            plane = {"x_dir": [0, xdir, 0], "y_dir": [0, 0, 1], "origin": [x, 0, 0]}
            u = yc * xdir
            name = f"Drive{n}{side}"
            label = [
                *sk(f"{name}LabelSketch", plane, [rr([u - 29, zc - 38], [u + 29, zc + 38], 2.5)]),
                ext(f"{name}Label", f"{name}LabelSketch", 0.12, "new", body=f"{name}Label"),
            ]
            plane = {**plane, "origin": [x + 0.12 * xdir, 0, 0]}
            words = [
                text(f"SSD {n}", [u - 24, zc + 21], 9),
                text('2.5" SATA 6 Gb/s', [u - 24, zc + 11], 4),
                rect([u - 24, zc + 5], [u + 24, zc + 5.8]),
            ]
            print_ = [
                *sk(f"{name}PrintSketch", plane, words),
                ext(f"{name}Print", f"{name}PrintSketch", 0.03, "new", body=f"{name}Print"),
            ]
            out += group(f"{name} label", component, label) + group(f"{name} print", component, print_)
    return out


def boards(s: Session) -> None:
    s.run(
        [
            P("m2_st", "2.45 mm", "M.2 stick: gap to the Seeed board (H4.2 socket and nuts)"),
            P("m2_t", "0.8 mm", "M.2 stick: board thickness"),
            P("m2_c", "1.5 mm", "M.2 stick: parts and label over the board (single sided)"),
            CH("nv_z", f"{SB} mm - m2_st - m2_t - m2_c"),
            CM("nv_z", "underside of the M.2 label: the thermal pad starts here"),
            {
                "command": "solid.remove",
                "params": {"name": "RemovePlainBoards", "bodies": ["PCB (2)", "PCB (3)", "SSD", "SSD (2)"]},
            },
        ],
        **QUIET,
    )
    for part in (b12(), seeed(), *(stick(n, d) for n, d in STICKS.items()), pads(), drives()):
        s.run(part, **QUIET)
    s.call("browser.visibility", {"folder": "sketches", "visible": False})


# ---------- looks ----------
GRAPHITE, BLACK, CHIP = "#43474d", "#15171a", "#26282c"
GREEN, TIN, STEEL = "#1f7a4d", "#b9bec5", "#c4c8cd"
BRASS, COPPER, GOLD = "#d0ae55", "#c8794a", "#d9b44a"
NYLON, TAN, WHITE = "#ebe6d6", "#b99f78", "#eef0f2"


def numbered(base: str, k: int) -> list[str]:
    return [base] + [f"{base} ({i})" for i in range(2, k + 1)]


BODY_LOOKS = {  # colour: bodies (names from the part STEP)
    GRAPHITE: ["Base", "Lid", "SidePanel", "Frame", "FanDuct"],
    COPPER: ["PiCooler", "NvmeHeatsink1", "NvmeHeatsink2"],
    BRASS: [
        *[b for i in (0, 1, 3, 4) for b in numbered(f"L{i}", 4)],
        *[f"Rod{k}{r}" for k in ("Arm", "Leg") for r in RODS],
    ],
    "#5d636b": numbered("Case", 4),
    BLACK: [*numbered("Plug", 4), "B12Board", "NVMe1Board", "NVMe2Board", "NONE (6)", *numbered("GPIO", 2)],
    GREEN: ["SeeedBoard", "Split Line1"],
    TIN: ["NONE", "NONE (2)", "NONE (3)", "NONE (4)", "NONE (5)", "NONE (7)", "NONE (8)"],
    CHIP: [
        "NONE (9)",
        *numbered("Boss-Extrude2", 6),
        *[f"Boss-Extrude{i}" for i in (7, 8, 9, 10, 11, 12, 15, 17, 18, 19, 20, 21)],
        *[f"Boss-Extrude13[{i}]" for i in range(1, 5)],
        *[f"Boss-Extrude14[{i}]" for i in range(1, 8)],
        "Boss-Extrude16[1]",
        "Boss-Extrude16[2]",
    ],
    STEEL: ["Fillet1"],  # the BCM2712 lid
    NYLON: ["MolexPlug", "FanPlug", "Imported1", *numbered("Boss-Extrude1", 4)],
}
COMPONENT_LOOKS = {
    TAN: ["B12 passives", "Seeed passives"],
    CHIP: ["B12 chips", "Seeed chips", "Seeed M.2 sockets", "NVMe1 chips", "NVMe2 chips", "B12 FFC latches"],
    NYLON: ["B12 FFC sockets", "Seeed FFC socket"],
    GOLD: ["B12 print", "Seeed M.2 nuts", "NVMe1 contacts", "NVMe2 contacts"],
    STEEL: ["NVMe1 screw", "NVMe2 screw"],
    WHITE: ["NVMe1 label", *[f"Drive{n}{s} label" for n in range(1, 5) for s in ("Top", "Bottom")]],
    "#1b1d20": ["NVMe2 label", *[f"Drive{n}{s} print" for n in range(1, 5) for s in ("Top", "Bottom")]],
    "#7f93a6": ["NVMe pad 1", "NVMe pad 2"],
}


def penta_colour(f: dict) -> str:
    """the Penta HAT is one body in the part STEP: the place of a face tells the part it belongs to"""
    x, y, z = f["centroid"]
    if 24.69 <= z <= 26.31:
        return GREEN
    if z > 26.3:
        if y < -26 and x < -4:  # Molex socket and its pins
            return NYLON if f["area"] > 12 or f.get("surface_type") == "plane" else GOLD
        if y < -27 and x > 8:
            return TIN  # eSATA
        if y < -27:
            return NYLON  # fan and OLED header
        return CHIP if y > 25 else BLACK  # controller and flash; SATA sockets
    if x < -14:
        return TIN  # DC jack, below the board
    return BLACK  # 40-pin header


def looks(s: Session) -> None:
    def paint(colour: str, **target) -> None:
        s.call("appearance.assign", {**target, "color": colour, "pbr": None})

    for colour, bodies in BODY_LOOKS.items():
        paint(colour, bodies=bodies)
    for colour, components in COMPONENT_LOOKS.items():
        paint(colour, components=components)
    paint(
        BRASS,
        components=[f"Nut{k}{r}" for k in ("BaseTop", "BaseBottom", "LidBelow", "LidTop") for r in RODS],
    )
    groups: dict[str, list] = {}
    for f in s.tool("body_topology", {"body": "PCB"})["faces"]:
        groups.setdefault(penta_colour(f), []).append(f["point"])
    paint(GREEN, bodies=["PCB"])
    for colour, points in groups.items():
        if colour != GREEN:
            paint(colour, body="PCB", faces=points)


# ---------- part data ----------
MATERIALS = {"PETG": (1.27, GRAPHITE), "PMMA clear": (1.19, "#a8c4cc"), "Copper C1100": (8.94, COPPER)}
DATA = {  # component: part number, description, material, bodies
    "Base": ("RBPI-01", "Printed, top face down", "PETG", ["Base"]),
    "Lid": ("RBPI-02", "Printed, top face down", "PETG", ["Lid"]),
    "Side Panel": ("RBPI-03", "Printed, outer face down", "PETG", ["SidePanel"]),
    "Frame": ("RBPI-04", "Printed, outer face down", "PETG", ["Frame"]),
    "Fan Duct": ("RBPI-05", "Printed, flange down", "PETG", ["FanDuct"]),
    "Acrylic Panel": ("RBPI-06", "Laser cut, 3 mm", "PMMA clear", ["AcrylicPanel"]),
    "Front Panel": ("RBPI-07", "Laser cut, 3 mm", "PMMA clear", ["FrontPanel"]),
    "PiCooler": ("RBPI-08", "Bought, Pi 5 heatsink", "Copper C1100", ["PiCooler"]),
    "NvmeHeatsink1": ("RBPI-09", "Bought, 67 x 16 x 6", "Copper C1100", ["NvmeHeatsink1"]),
    "NvmeHeatsink2": ("RBPI-09", "Bought, 67 x 16 x 6", "Copper C1100", ["NvmeHeatsink2"]),
}


def parts(s: Session) -> None:
    for name, (density, colour) in MATERIALS.items():
        look = {"color": colour, "opacity": 0.3} if name.startswith("PMMA") else {"color": colour}
        s.call("material.create", {"name": name, "density_g_cm3": density, **look})
    for component, (number, description, material, bodies) in DATA.items():
        s.call("material.assign", {"bodies": bodies, "material": material})
        s.call(
            "component.metadata.set",
            {"component": component, "part_number": number, "description": description},
        )


def all_stages(s: Session, log=print) -> None:
    names = threads(s)
    log(f"  {len(names)} thread features off")
    suppress(s, names, True)
    log("  square corners")
    square(s)
    log("  airflow")
    s.run(AIRFLOW, **QUIET)
    log("  boards and drives")
    boards(s)
    parts(s)
    log("  threads on (about 3 min)")
    suppress(s, names, False)
    log("  looks")
    looks(s)
