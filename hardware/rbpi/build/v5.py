"""rbpi case v5 generator: writes v4_stage0..v4_stage7.json into the dir given as argv[1].
Stage 0 removes the v3 enclosure; stages 3..7 rebuild it. Stages 1-2 (parts, cooling) are the v3 ones.
On a fresh design (stage 1, stage 2, then this) pass --fresh: stage 0 then skips the deletes of v3 objects."""

import json, sys

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
FRESH = "--fresh" in sys.argv
T = (ARGS[0] if ARGS else ".") + "/"


def P(n, e, c):
    return {
        "command": "parameters.add",
        "params": {"name": n, "expression": e, "comment": c},
    }


def CH(n, e):
    return {"command": "parameters.change", "params": {"name": n, "expression": e}}


def CM(n, c):
    return {"command": "parameters.comment", "params": {"name": n, "comment": c}}


def rr(p0, p1, r="r"):
    return {
        "command": "sketch.rectangle.rounded",
        "params": {"p0": p0, "p1": p1, "radius": r},
    }


def sk(name, plane, items, offset=None):
    p = {"plane": plane, "name": name}
    if offset is not None:
        p["offset"] = offset
    return (
        [{"command": "sketch.create", "params": p}]
        + items
        + [{"command": "sketch.finish", "params": {}}]
    )


def act(c):
    return {"command": "component.activate", "params": {"component": c}}


def comp(name, parent):
    return [
        act(parent),
        {"command": "component.create", "params": {"name": name}},
        act(name),
    ]


def box(name, op, tgt, corner, l, w, h):
    p = {
        "name": name,
        "operation": op,
        "corner": corner,
        "length": l,
        "width": w,
        "height": h,
    }
    if tgt:
        p["targets"] = [tgt]
    return {"command": "solid.box", "params": p}


def cyl(name, op, tgt, base, d, h, axis="Z"):
    return {
        "command": "solid.cylinder",
        "params": {
            "name": name,
            "operation": op,
            "targets": [tgt],
            "base": base,
            "diameter": d,
            "height": h,
            "axis": axis,
        },
    }


def ext(name, sketch, dist, op, tgt=None, direction=None, body=None):
    p = {"name": name, "sketch": sketch, "distance": dist, "operation": op}
    if tgt:
        p["targets"] = [tgt]
    if direction:
        p["direction"] = direction
    if body:
        p["body_name"] = body
    return {"command": "solid.extrude", "params": p}


def field(k, x0, x1, y0, y1, what):
    """parameters of a slot field: slots slot_w x slot_l, columns at slot_p, rows at row_p, centred"""
    return [
        P(f"{k}_x0", x0, f"{what}: field -X"),
        P(f"{k}_x1", x1, f"{what}: field +X"),
        P(f"{k}_y0", y0, f"{what}: field start"),
        P(f"{k}_y1", y1, f"{what}: field end"),
        P(
            f"{k}_nx",
            f"floor(({k}_x1 - {k}_x0 - slot_w) / slot_p) + 1",
            f"{what}: columns",
        ),
        P(f"{k}_ny", f"floor(({k}_y1 - {k}_y0 - slot_l) / row_p) + 1", f"{what}: rows"),
        P(
            f"{k}_xs",
            f"({k}_x0 + {k}_x1) / 2 - (({k}_nx - 1) * slot_p + slot_w) / 2",
            f"{what}: first slot x",
        ),
        P(
            f"{k}_ys",
            f"({k}_y0 + {k}_y1) / 2 - (({k}_ny - 1) * row_p + slot_l) / 2",
            f"{what}: first slot start",
        ),
    ]


XY = "XY"


def FRONTP(y):
    return {
        "x_dir": [1, 0, 0],
        "y_dir": [0, 0, 1],
        "origin": [0, y, 0],
    }  # sketch (X, Z), normal -Y; negative = +Y


def SIDEP(x):
    return {
        "x_dir": [0, 1, 0],
        "y_dir": [0, 0, 1],
        "origin": [x, 0, 0],
    }  # sketch (Y, Z), normal +X; negative = -X


RODS = {
    "FL": ("rod_xl", "rod_yf"),
    "FR": ("rod_xr", "rod_yf"),
    "BL": ("rod_xl", "rod_yb"),
    "BR": ("rod_xr", "rod_yb"),
}
OUT = {}

# ---------- stage 0: remove the v3 enclosure and the parameters only it used ----------
S = (
    []
    if FRESH
    else [
        {"command": "explode.delete", "params": {"view": "Assembly"}},
        {"command": "component.delete", "params": {"component": "Enclosure"}},
    ]
)
for n in [
    "hat_x0",
    "hat_x1",
    "hat_z0",
    "hat_z1",
    "pdc_x0",
    "pdc_x1",
    "pdc_z0",
    "pdc_z1",
    "pd_rail",
    "pd_grip",
    "sv_ys",
    "sv_zs",
    "sv_ny",
    "sv_nz",
    "sv_y0",
    "sv_y1",
    "sv_z0",
    "sv_z1",
    "ins_in",
]:
    S.append({"command": "parameters.delete", "params": {"name": n}})
S.append(CH("z_lid", "z_drive + 2.2 mm"))  # room for the lid-below nuts over SSD1
OUT["v4_stage0"] = S

# ---------- stage 3: base and lid ----------
S = (
    [
        P("base_t", "10 mm", "base thickness (holds the ZY12PDN)"),
        P("z_bb", "z_floor - base_t", "base underside"),
        P("foot_h", "6 mm", "stand height: air gap under the base"),
        P("foot_s", "14 mm", "stand size (square, corners r)"),
        P("z_ft", "z_bb - foot_h", "stand underside"),
        P("fan_air", "3 mm", "air gap between fan and grille"),
        P("y_gi", "fan_y + fan_t + fan_air", "grille inner face"),
        P("y_go", "y_gi + wall", "grille outer face"),
        CH("pd_x", "5 mm"),
        CM("pd_x", "ZY12PDN board edge -X (clear of the FR rod nut)"),
        P("pd_l", "30 mm", "ZY12PDN board length"),
        P("pd_hm", "4.215 mm", "ZY12PDN height: board underside to USB-C top"),
        P("pd_pc", "2.115 mm", "ZY12PDN USB-C centre above the board underside"),
        CH("pd_lip", "0.645 mm"),
        P(
            "pd_y0",
            "y_fo - clr / 2",
            "ZY12PDN board front edge = pocket front wall (front groove line)",
        ),
        P(
            "pd_zb",
            "z_floor - groove_d - 1 mm - pd_hm - clr",
            "ZY12PDN board underside = pocket floor",
        ),
        P("usbc_cx", "pd_x + pd_w / 2", "USB-C centre x"),
        P("usbc_cz", "pd_zb + pd_pc", "USB-C centre z"),
        P("usbc_w", "8.94 mm", "USB-C receptacle width (ZY12PDN model)"),
        P("usbc_h", "4.2 mm", "USB-C receptacle height (ZY12PDN model)"),
        P(
            "usbc_ow",
            "usbc_w + 2 * clr",
            "USB-C opening width (tight around the receptacle)",
        ),
        P("usbc_oh", "usbc_h + 2 * clr", "USB-C opening height"),
        P(
            "usbc_rec",
            "0.5 mm",
            "USB-C face behind the base front face (plug still mates)",
        ),
        P(
            "y_case0",
            "y_fo + usbc_in - usbc_rec",
            "case front face (base and lid), set by the USB-C face",
        ),
        P(
            "d_lcb",
            "d_cb + 2 mm",
            "lid top counterbore: nut flush, room for a 5 mm nut driver",
        ),
        P("y_case1", "y_go + rim", "case back face (base and lid)"),
    ]
    + field(
        "bva",
        "rod_xl + vent_m",
        "rod_xr - vent_m",
        "pd_y0 + pd_l + clr + vent_m / 2",
        "y_bi - vent_m / 2",
        "base vents behind the ZY12PDN",
    )
    + field(
        "bvb",
        "rod_xl + vent_m",
        "pd_x - clr - vent_m / 2",
        "y_fi + vent_m / 2",
        "pd_y0 + pd_l + clr",
        "base vents beside the ZY12PDN",
    )
    + field(
        "lv",
        "rod_xl + vent_m",
        "rod_xr - vent_m",
        "y_fi + vent_m / 2",
        "y_bi - vent_m / 2",
        "lid vents",
    )
)


def grooves(body, z0):
    g = [
        ("Front", ["x_on - clr/2", "y_fo - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("Flange", ["x_on - clr/2", "y_bi - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("Grille", ["x_on - clr/2", "y_gi - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("SideN", ["x_on - clr/2", "y_fo - clr/2"], "t_acr + clr", "y_bo - y_fo + clr"),
        (
            "SideP",
            ["x_op - wall - clr/2", "y_fo - clr/2"],
            "wall + clr",
            "y_bo - y_fo + clr",
        ),
    ]
    return [
        box(f"{body}Groove{n}", "cut", body, [c[0], c[1], z0], l, w, "groove_d + 1 mm")
        for n, c, l, w in g
    ]


def slots(body, k, z, h, name):
    return sk(
        f"{name}Slot",
        XY,
        [rr([f"{k}_xs", f"{k}_ys"], [f"{k}_xs + slot_w", f"{k}_ys + slot_l"])],
        offset=z,
    ) + [
        ext(f"{name}SlotCut", f"{name}Slot", h, "cut", body, "symmetric"),
        {
            "command": "solid.pattern.rectangular",
            "params": {
                "name": f"{name}Vents",
                "features": [f"{name}SlotCut"],
                "dir1": [1, 0, 0],
                "count1": f"{k}_nx",
                "spacing1": "slot_p",
                "dir2": [0, 1, 0],
                "count2": f"{k}_ny",
                "spacing2": "row_p",
            },
        },
    ]


OUTLINE = [rr(["x_on - rim", "y_case0"], ["x_op + rim", "y_case1"])]
S += comp("Enclosure", 0) + comp("Base", "Enclosure")
S += sk("BaseOutline", XY, OUTLINE, offset="z_bb") + [
    ext("BasePlate", "BaseOutline", "base_t", "new", body="Base")
]
corners = {
    "FL": ("x_on - rim", "y_case0"),
    "FR": ("x_op + rim - foot_s", "y_case0"),
    "BL": ("x_on - rim", "y_case1 - foot_s"),
    "BR": ("x_op + rim - foot_s", "y_case1 - foot_s"),
}
S += sk(
    "Feet",
    XY,
    [rr([x, y], [f"{x} + foot_s", f"{y} + foot_s"]) for x, y in corners.values()],
    offset="z_bb",
)
S += [ext("Stands", "Feet", "foot_h", "join", "Base", "negative")]
S += grooves("Base", "z_floor - groove_d")
for n, (x, y) in RODS.items():
    S += [
        cyl(
            f"BaseRodHole{n}",
            "cut",
            "Base",
            [x, y, "z_bb - 1 mm"],
            "d_rod",
            "base_t + 2 mm",
        ),
        cyl(
            f"BaseRodCb{n}",
            "cut",
            "Base",
            [x, y, "z_bb - 1 mm"],
            "d_cb",
            "nut_h + 1.5 mm",
        ),
    ]
for n, (x, y) in corners.items():
    S.append(
        cyl(
            f"StandInsert{n}",
            "cut",
            "Base",
            [f"{x} + foot_s / 2", f"{y} + foot_s / 2", "z_ft - 1 mm"],
            "d_insert",
            "l_insert + 1 mm",
        )
    )
# rack: the case lies on its +X side; two M3 inserts in the base +X face
for n, y in {"F": "rod_yf", "B": "rod_yb"}.items():
    S.append(
        cyl(
            f"RackInsert{n}",
            "cut",
            "Base",
            ["x_op + rim - l_insert", y, "z_bb + base_t / 2"],
            "d_insert",
            "l_insert + 1 mm",
            "X",
        )
    )
S += [
    box(
        "PdPocket",
        "cut",
        "Base",
        ["pd_x - clr", "pd_y0", "pd_zb"],
        "pd_w + 2 * clr",
        "pd_l + clr",
        "z_floor - pd_zb + 1 mm",
    )
]
S += sk(
    "UsbcOpening",
    FRONTP("y_case0"),
    [
        rr(
            ["usbc_cx - usbc_ow / 2", "usbc_cz - usbc_oh / 2"],
            ["usbc_cx + usbc_ow / 2", "usbc_cz + usbc_oh / 2"],
        )
    ],
)
S += [ext("UsbcOpeningCut", "UsbcOpening", "rim + 1 mm", "cut", "Base", "negative")]
S += slots("Base", "bva", "z_bb", "2 * base_t + 2 mm", "BaseA") + slots(
    "Base", "bvb", "z_bb", "2 * base_t + 2 mm", "BaseB"
)
S += comp("Lid", "Enclosure")
S += sk("LidOutline", XY, OUTLINE, offset="z_lid") + [
    ext("LidPlate", "LidOutline", "plate_t", "new", body="Lid")
]
S += grooves("Lid", "z_lid - 1 mm")
for n, (x, y) in RODS.items():
    S += [
        cyl(
            f"LidRodHole{n}",
            "cut",
            "Lid",
            [x, y, "z_lid - 1 mm"],
            "d_rod",
            "plate_t + 2 mm",
        ),
        cyl(
            f"LidRodCb{n}",
            "cut",
            "Lid",
            [x, y, "z_lid + plate_t - nut_h"],
            "d_lcb",
            "nut_h + 1 mm",
        ),
    ]
S += slots("Lid", "lv", "z_lid", "2 * plate_t + 2 mm", "Lid")
S += [
    act(0),
    {"command": "measure", "params": {"body": "Base"}},
    {"command": "measure", "params": {"body": "Lid"}},
]
OUT["v4_stage3"] = S

# ---------- stage 4: front panel, +X side panel with cable clips, acrylic, back frame ----------
S = [
    P("sl", "fan + 2 * clr + 2 * wall", "fan sleeve outer size (square)"),
    P("fb", "6 mm", "back frame bar width"),
    P("clip_h", "4 mm", "cable clip height from the +X panel"),
    P("clip_c", "3.5 mm", "cable clip channel width"),
    P("clip_l", "5 mm", "cable clip length along the cable"),
]
S += comp("Front Panel", "Enclosure")
S += sk("FrontOutline", FRONTP("y_fo"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [
    ext(
        "FrontPlate",
        "FrontOutline",
        "wall",
        "new",
        direction="negative",
        body="FrontPanel",
    )
]
S += sk(
    "FrontCutouts",
    FRONTP("y_fo"),
    [
        rr(
            [f"{k}_x0 - port_m", f"{k}_z0 - port_m"],
            [f"{k}_x1 + port_m", f"{k}_z1 + port_m"],
        )
        for k in ("eth", "usb")
    ],
)
S += [
    ext(
        "FrontPortCuts",
        "FrontCutouts",
        "2 * wall + 2 mm",
        "cut",
        "FrontPanel",
        "symmetric",
    )
]
S += sk(
    "FrontSlot",
    FRONTP("y_fo"),
    [rr(["fv_xs", "fv_zs"], ["fv_xs + slot_w", "fv_zs + slot_l"])],
)
S += [
    ext(
        "FrontSlotCut", "FrontSlot", "2 * wall + 2 mm", "cut", "FrontPanel", "symmetric"
    ),
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "FrontVents",
            "features": ["FrontSlotCut"],
            "dir1": [1, 0, 0],
            "count1": "fv_nx",
            "spacing1": "slot_p",
            "dir2": [0, 0, 1],
            "count2": "fv_nz",
            "spacing2": "row_p",
        },
    },
]
S += comp("Side Panel", "Enclosure")
S += sk(
    "SideOutline",
    SIDEP("x_op"),
    [rr(["y_fi + clr / 2", "pz0"], ["y_bi - clr / 2", "pz1"])],
)
S += [
    ext(
        "SidePlate",
        "SideOutline",
        "wall",
        "new",
        direction="negative",
        body="SidePanel",
    )
]
# clips on the inner face hold the Pi fan lead: flange hole -> down at the back -> forward -> Pi fan header
CLIPS = {
    "A": ("y_bi - 6 mm", "z_mid - 12 mm", "z"),
    "B": ("y_bi - 6 mm", "z_floor + 48 mm", "z"),
    "C": ("rod_yf + 38 mm", "z_floor + 33 mm", "y"),
    "D": ("rod_yf + 8 mm", "z_floor + 33 mm", "y"),
}
for n, (cy, cz, run) in CLIPS.items():
    if run == "z":  # channel along z
        blk = (
            ["in_xp - clip_h", f"{cy} - clip_c / 2 - wall", f"{cz} - clip_l / 2"],
            "clip_h",
            "clip_c + 2 * wall",
            "clip_l",
        )
        cut = (
            [
                "in_xp - clip_h + wall",
                f"{cy} - clip_c / 2",
                f"{cz} - clip_l / 2 - 1 mm",
            ],
            "clip_h - wall + 0.01 mm",
            "clip_c",
            "clip_l + 2 mm",
        )
    else:  # channel along y
        blk = (
            ["in_xp - clip_h", f"{cy} - clip_l / 2", f"{cz} - clip_c / 2 - wall"],
            "clip_h",
            "clip_l",
            "clip_c + 2 * wall",
        )
        cut = (
            [
                "in_xp - clip_h + wall",
                f"{cy} - clip_l / 2 - 1 mm",
                f"{cz} - clip_c / 2",
            ],
            "clip_h - wall + 0.01 mm",
            "clip_l + 2 mm",
            "clip_c",
        )
    S += [
        box(f"Clip{n}", "join", "SidePanel", *blk),
        box(f"Clip{n}Channel", "cut", "SidePanel", *cut),
    ]
S += comp("Acrylic Panel", "Enclosure")
S += sk(
    "AcrylicCutPath",
    SIDEP("x_on"),
    [rr(["y_fi + clr / 2", "pz0"], ["y_bi - clr / 2", "pz1"])],
)
S += [ext("AcrylicSheet", "AcrylicCutPath", "t_acr", "new", body="AcrylicPanel")]
# skeleton back frame in the back grooves: windows hold the fan sleeves, bars around them
S += comp("Frame", "Enclosure")
S += sk("FrameOutline", FRONTP("y_go"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [ext("FramePlate", "FrameOutline", "wall", "new", body="Frame")]
wins = [
    rr(
        ["fan_x - sl / 2 - clr", f"{z} - sl / 2 - clr"],
        ["fan_x + sl / 2 + clr", f"{z} + sl / 2 + clr"],
    )
    for z in ("fan_z1", "fan_z2")
]
bars = [
    ("pz0 + fb", "fan_z1 - sl / 2 - clr - fb"),
    ("fan_z1 + sl / 2 + clr + fb", "z_mid - fb / 2"),
    ("z_mid + fb / 2", "fan_z2 - sl / 2 - clr - fb"),
    ("fan_z2 + sl / 2 + clr + fb", "pz1 - fb"),
]
wins += [rr(["x_on + fb", z0], ["x_op - fb", z1]) for z0, z1 in bars]
S += sk("FrameWindows", FRONTP("y_go"), wins) + [
    ext(
        "FrameWindowCut", "FrameWindows", "2 * wall + 2 mm", "cut", "Frame", "symmetric"
    )
]
S += [act(0)] + [
    {"command": "measure", "params": {"body": b}}
    for b in ("FrontPanel", "SidePanel", "AcrylicPanel", "Frame")
]
# pocket in the front panel inside face for the Penta HAT front edge (board, Molex, eSATA); r corners need the margin
rc = "r * (1 - 1 / sqrt(2))"
S += [
    P("pen_y", "-43.74 mm", "Penta HAT front edge (board and Molex/eSATA housings)"),
    P("pen_x0", f"-25 mm - {rc}", "Penta HAT front parts: edge -X"),
    P("pen_x1", f"27.15 mm + {rc}", "Penta HAT front parts: edge +X"),
    P("pen_z0", f"24.7 mm - {rc}", "Penta HAT front parts: bottom"),
    P("pen_z1", f"33.1 mm + {rc}", "Penta HAT front parts: top"),
    act("Front Panel"),
]
S += sk(
    "PentaRelief",
    FRONTP("y_fi"),
    [rr(["pen_x0 - clr", "pen_z0 - clr"], ["pen_x1 + clr", "pen_z1 + clr"])],
)
S += [
    ext("PentaReliefCut", "PentaRelief", "y_fi - pen_y + clr", "cut", "FrontPanel"),
    act(0),
]
OUT["v4_stage4"] = S

# ---------- stage 5: fan shrouds (funnel + fan sleeve), splitter sleeve, cable notches ----------
S = [
    P(
        "mid_s",
        "12 mm",
        "flange strip between the two mouths (cable hole, splitter sleeve)",
    ),
    CH("fan_z1", "z_floor + (in_h - mid_s) / 4"),
    CH("fan_z2", "z_lid - (in_h - mid_s) / 4"),
    CH(
        "duct_l",
        "fan_pt + max(z_mid - mid_s / 2 + wall - fan_z1 - fan / 2, max(fan_z1 - fan / 2 - z_floor, in_xp - fan_x - fan / 2))",
    ),
    CM(
        "duct_l",
        "flange to fan plate back face; sets the steepest funnel wall to 45 deg",
    ),
    CH("d_cable", "5.5 mm"),
    CM("d_cable", "cable hole through the flange (Pi fan cable with JST-SH plug)"),
    P("sp_w", "12.6 mm", "splitter sleeve inner width (x)"),
    P("sp_h", "7.6 mm", "splitter sleeve inner height (z)"),
    P("sp_l", "24 mm", "splitter sleeve length (y)"),
    P("sp_x", "in_xp - wall - sp_w / 2", "splitter sleeve centre x"),
]
S += comp("Fan Duct", "Enclosure")
S += sk("DuctFlange", FRONTP("y_bi"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [
    ext(
        "FlangePlate", "DuctFlange", "wall", "new", direction="negative", body="FanDuct"
    )
]


def sq(z, a="sl"):
    return rr(
        ["fan_x - " + a + " / 2", f"{z} - {a} / 2"],
        ["fan_x + " + a + " / 2", f"{z} + {a} / 2"],
    )


M = {
    1: (
        ["-in_xn", "z_floor"],
        ["in_xp", "z_mid - mid_s / 2 + wall"],
        ["-in_xn + wall", "z_floor + wall"],
        ["in_xp - wall", "z_mid - mid_s / 2"],
        "fan_z1",
    ),
    2: (
        ["-in_xn", "z_mid + mid_s / 2 - wall"],
        ["in_xp", "z_lid"],
        ["-in_xn + wall", "z_mid + mid_s / 2"],
        ["in_xp - wall", "z_lid - wall"],
        "fan_z2",
    ),
}
for i, (o0, o1, i0, i1, fz) in M.items():
    S += sk(f"MouthOuter{i}", FRONTP("y_bo"), [rr(o0, o1)]) + sk(
        f"FanOuter{i}", FRONTP("fan_pl"), [sq(fz)]
    )
    S += [
        {
            "command": "solid.loft",
            "params": {
                "name": f"Funnel{i}",
                "sections": [{"sketch": f"MouthOuter{i}"}, {"sketch": f"FanOuter{i}"}],
                "operation": "join",
                "targets": ["FanDuct"],
            },
        }
    ]
    S += sk(f"FanPlate{i}", FRONTP("fan_pl"), [sq(fz)]) + [
        ext(
            f"FanPlateExt{i}",
            f"FanPlate{i}",
            "y_go - fan_pl",
            "join",
            "FanDuct",
            "negative",
        )
    ]  # plate + sleeve to the frame face
S += [
    box(
        "SplitterSleeve",
        "join",
        "FanDuct",
        ["sp_x - sp_w / 2 - wall", "y_bo - 0.01 mm", "z_mid - sp_h / 2 - wall"],
        "sp_w + 2 * wall",
        "sp_l",
        "sp_h + 2 * wall",
    )
]
for i, (o0, o1, i0, i1, fz) in M.items():
    # inner loft starts 1 mm ahead of the flange: the cut opens the flange and leaves no closed cavity
    S += sk(f"MouthInner{i}", FRONTP("y_bi - 1 mm"), [rr(i0, i1)]) + sk(
        f"MouthTrue{i}", FRONTP("y_bo"), [rr(i0, i1)]
    )
    S += [
        {
            "command": "sketch.create",
            "params": {"plane": FRONTP("fan_pl"), "name": f"FanBore{i}"},
        },
        {
            "command": "sketch.circle.center",
            "params": {"center": ["fan_x", fz], "diameter": "fan_bore"},
        },
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.loft",
            "params": {
                "name": f"Funnel{i}Inner",
                "sections": [{"sketch": f"MouthInner{i}"}, {"sketch": f"FanBore{i}"}],
                "operation": "cut",
                "targets": ["FanDuct"],
            },
        },
        {
            "command": "solid.loft",
            "params": {
                "name": f"Funnel{i}True",
                "sections": [{"sketch": f"MouthTrue{i}"}, {"sketch": f"FanBore{i}"}],
                "operation": "cut",
                "targets": ["FanDuct"],
            },
        },  # wall thickness from the mouth
        ext(
            f"FanBoreCut{i}",
            f"FanBore{i}",
            "fan_pt + 1 mm",
            "cut",
            "FanDuct",
            "negative",
        ),
    ]
    for n, (sx, sz) in {
        "a": ("-", "-"),
        "b": ("+", "-"),
        "c": ("-", "+"),
        "d": ("+", "+"),
    }.items():
        S.append(
            cyl(
                f"FanScrew{i}{n}",
                "cut",
                "FanDuct",
                [f"fan_x {sx} fan_s / 2", "fan_pl - 1 mm", f"{fz} {sz} fan_s / 2"],
                "d_fan_screw",
                "fan_pt + 2 mm",
                "Y",
            )
        )
for i, fz in ((1, "fan_z1"), (2, "fan_z2")):
    S += sk(f"FanPocket{i}", FRONTP("fan_pl + fan_pt"), [sq(fz, "(fan + 2 * clr)")])
    S += [
        ext(
            f"FanPocketCut{i}",
            f"FanPocket{i}",
            "y_go - fan_pl - fan_pt + 1 mm",
            "cut",
            "FanDuct",
            "negative",
        )
    ]
# cable notches in the sleeve walls that face the middle band (fan leads -> splitter); turn the fan so its lead meets it
S += [
    P("cab_w", "4 mm", "fan lead notch width"),
    P("cab_x", "fan_x + fan / 2 - 8 mm", "fan lead notch centre x"),
    box(
        "CableNotch1",
        "cut",
        "FanDuct",
        ["cab_x - cab_w / 2", "fan_y", "fan_z1 + fan / 2"],
        "cab_w",
        "y_gi - clr - fan_y",
        "wall + clr + 1 mm",
    ),
    box(
        "CableNotch2",
        "cut",
        "FanDuct",
        ["cab_x - cab_w / 2", "fan_y", "fan_z2 - fan / 2 - wall - clr - 1 mm"],
        "cab_w",
        "y_gi - clr - fan_y",
        "wall + clr + 1 mm",
    ),
]
S += [
    box(
        "SplitterPocket",
        "cut",
        "FanDuct",
        ["sp_x - sp_w / 2", "y_bo", "z_mid - sp_h / 2"],
        "sp_w",
        "sp_l + 1 mm",
        "sp_h",
    ),
    cyl(
        "CableHole",
        "cut",
        "FanDuct",
        ["sp_x", "y_bi - 1 mm", "z_mid"],
        "d_cable",
        "wall + 2 mm",
        "Y",
    ),
]
S += [act(0), {"command": "measure", "params": {"body": "FanDuct"}}]
OUT["v4_stage5"] = S

# ---------- stage 6: hardware (threaded rods, splitter), ZY12PDN into the base ----------
S = [
    P("rod_d", "2.5 mm", "M2.5 threaded rod"),
    P("arm_z0", "31.277 mm", "upper rod start (top of the L4 standoffs)"),
    P("leg_z1", "-14.023 mm", "lower rod end (inside the L0 standoffs)"),
    P("arm_z1", "z_lid + plate_t", "upper rod end, flush with the lid top"),
    P(
        "leg_z0",
        "z_bb + 0.5 mm",
        "lower rod end (flush with the nut in the counterbore)",
    ),
    {
        "command": "solid.remove",
        "params": {
            "name": "RemoveStepRods",
            "bodies": [
                "Arms",
                "Arms (2)",
                "Arms (3)",
                "Arms (4)",
                "Legs",
                "Legs (2)",
                "Legs (3)",
                "Legs (4)",
            ],
        },
    },
    CH("usbc_in", "pd_y0 + clr / 3 - pd_lip - y_fo"),
    CM(
        "usbc_in",
        "USB-C face relative to y_fo (negative = ahead of the front panel, inside the base)",
    ),
    {
        "command": "occurrence.move",
        "params": {
            "occurrence": 158,
            "translate": ["pd_x - 6.7 mm", 0, "pd_zb + 31 mm"],
        },
    },
]
S += comp("Hardware", 0)
for n, (x, y) in RODS.items():
    S += [
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"Arm{n}",
                "operation": "new",
                "body_name": f"RodArm{n}",
                "base": [x, y, "arm_z0"],
                "diameter": "rod_d",
                "height": "arm_z1 - arm_z0",
                "axis": "Z",
            },
        },
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"Leg{n}",
                "operation": "new",
                "body_name": f"RodLeg{n}",
                "base": [x, y, "leg_z0"],
                "diameter": "rod_d",
                "height": "leg_z1 - leg_z0",
                "axis": "Z",
            },
        },
    ]
S += comp("Fan Splitter", "Hardware")
S += [
    {
        "command": "solid.box",
        "params": {
            "name": "SplitterBody",
            "operation": "new",
            "body_name": "FanSplitter",
            "corner": [
                "sp_x - sp_w / 2 + clr",
                "y_bo + 1 mm",
                "z_mid - sp_h / 2 + clr",
            ],
            "length": "sp_w - 2 * clr",
            "width": "sp_l - 2 mm",
            "height": "sp_h - 2 * clr",
        },
    }
]
S += [act(0)]
OUT["v4_stage6"] = S

# ---------- stage 6b: modelled M2.5 threads (max 190 turns: arms in two halves) and 16 nuts ----------
# face picks are the default rod positions (rod surface = centre + rod_d / 2 in X)
PICK = {
    "FL": (-22.438, -18.205),
    "FR": (26.562, -18.205),
    "BL": (-22.438, 39.795),
    "BR": (26.562, 39.795),
}
S = []
for n, (x, y) in PICK.items():
    S += [
        {
            "command": "solid.thread",
            "params": {
                "name": f"ThreadLeg{n}",
                "face": [x, y, -30],
                "designation": "M2.5",
                "modeled": True,
                "tip": "both",
            },
        },
        {
            "command": "solid.thread",
            "params": {
                "name": f"ThreadArm{n}top",
                "face": [x, y, 130],
                "designation": "M2.5",
                "modeled": True,
                "extent": "length",
                "length": "(arm_z1 - arm_z0) / 2",
                "from": [x, y, 136],
                "tip": "start",
            },
        },
        {
            "command": "solid.thread",
            "params": {
                "name": f"ThreadArm{n}bot",
                "face": [x, y, 40],
                "designation": "M2.5",
                "modeled": True,
                "extent": "length",
                "length": "(arm_z1 - arm_z0) / 2",
                "from": [x, y, 31.277],
            },
        },
    ]
S += [act("Hardware")]
NUTS = {
    "BaseTop": ("z_floor", 1),
    "BaseBottom": ("z_bb + nut_h + 0.5 mm", -1),
    "LidBelow": ("z_lid", -1),
    "LidTop": ("z_lid + plate_t - nut_h", 1),
}
for k, (z, d) in NUTS.items():
    for n, (x, y) in RODS.items():
        S += [
            {
                "command": "parts.insert",
                "params": {
                    "family": "hex_nut",
                    "size": "M2.5",
                    "name": f"Nut{k}{n}",
                    "point": [0, 0, 0],
                    "direction": [0, 0, d],
                },
            },
            {
                "command": "occurrence.move",
                "params": {
                    "occurrence": f"Nut{k}{n}:1",
                    "space": "world",
                    "translate": [x, y, z],
                },
            },
        ]
S += [act(0)]
OUT["v4_stage6b"] = S

# ---------- stage 7: looks, exploded view, print faces ----------
GR = {
    "color": "#2b2d30",
    "pbr": {"metallic": 0.0, "roughness": 0.55, "dielectric_ior": 1.5},
}
ROD_B = [f"Rod{a}{n}" for a in ("Arm", "Leg") for n in RODS]
S = [
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["Base", "Lid", "FrontPanel", "SidePanel", "Frame", "FanDuct"],
            **GR,
        },
    },
    {
        "command": "appearance.assign",
        "params": {"bodies": ["AcrylicPanel"], "color": "#bedce4", "opacity": 0.25},
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ROD_B,
            "color": "#b5a642",
            "pbr": {"metallic": 1.0, "roughness": 0.35, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {
            "components": [f"Nut{k}{n}" for k in NUTS for n in RODS],
            "color": "#9a9ea3",
            "pbr": {"metallic": 1.0, "roughness": 0.3, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {"bodies": ["FanSplitter"], "color": "#111111"},
    },
]


def mv(o, t):
    return {"occurrence": o, "translate": t}


moves = (
    [mv("Lid:1", [0, 0, 70])]
    + [mv(f"NutLidTop{n}:1", [0, 0, 95]) for n in RODS]
    + [mv("Base:1", [0, 0, -60]), mv("ZY12PDN:1", [0, 0, -35])]
    + [mv(f"NutBaseBottom{n}:1", [0, 0, -85]) for n in RODS]
    + [
        mv("Front Panel:1", [0, -60, 0]),
        mv("Side Panel:1", [60, 0, 0]),
        mv("Acrylic Panel:1", [-60, 0, 0]),
        mv("Frame:1", [0, 85, 0]),
        mv("Fan Duct:1", [0, 45, 0]),
        mv("Fans:1", [0, 45, 0]),
        mv("Fan Splitter:1", [0, 45, 0]),
    ]
)
S += [{"command": "explode.create", "params": {"name": "Exploded", "moves": moves}}]
# print faces: base and lid upside down, panels on their outer face, duct on its flange (picks at default sizes)
PF = {
    "Base": [-23.688, -10, -34],
    "Lid": [-23.688, -10, 136],
    "FrontPanel": [-28, -45, 128],
    "SidePanel": [36.6, 0, 50],
    "Frame": [-30, 97, 0],
    "FanDuct": [-20, 43.8, 49],
}
S += [
    {"command": "body.print_face", "params": {"body": b, "point": p}}
    for b, p in PF.items()
]
OUT["v4_stage7"] = S

for k, v in OUT.items():
    json.dump({"commands": v}, open(T + k + ".json", "w"))
    print(k, len(v))
