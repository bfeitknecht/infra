"""v7 stages: OUT maps a stage name (v7_stage0 .. v7_stage15b) to its command list.

Apply after stage1 (parts, parameters) and stage2 (cooling). Stage 0 sets the shared
parameters (rods cut to 5 mm steps, shroud split); stages 3..7 build the enclosure, the shrouds,
the hardware and the cabling of v6. Stages 8 and 8b apply the v7 changes: narrow case, fan
leads through the stack, splitter on the 52Pi HAT, SATA-only front window, fan_bore grille.
Stages 9..15 are the owner's later rounds; suppress the Thread* features while 9..11 run.
Order: ORDER below. "<id:Name>" and "<pos:Name>" fields (10b, 15b) are resolved by the session
(rbpi_case.session) from the design's timeline before a step is sent."""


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
    return [{"command": "sketch.create", "params": p}] + items + [{"command": "sketch.finish", "params": {}}]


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

# ---------- stage 0: shared parameters (rods, shrouds, cable lane, cables) ----------
rc = "r * (1 - 1 / sqrt(2))"
S = [
    P("rod_d", "2.5 mm", "M2.5 threaded rod"),
    P("arm_z0", "31.277 mm", "upper rod start (top of the L4 standoffs)"),
    P("leg_z1", "-14.023 mm", "lower rod end (inside the L0 standoffs)"),
    P(
        "arm_len",
        "ceil((z_drive + 2.2 mm + plate_t - arm_z0) / 5 mm) * 5 mm",
        "upper rod length: past the drives and through the lid, rounded up to 5 mm",
    ),
    P("base_tmin", "10 mm", "least base thickness (holds the ZY12PDN)"),
    P(
        "leg_len",
        "ceil((leg_z1 - z_floor + base_tmin - 0.5 mm) / 5 mm) * 5 mm",
        "lower rod length, rounded up to 5 mm",
    ),
    CH("z_lid", "arm_z0 + arm_len - plate_t"),
    CM("z_lid", "lid underside: the upper rod ends flush with the lid top"),
    CH("y_fi", "y_fo + t_acr"),
    CM("y_fi", "front panel inner face (acrylic)"),
    P("sh_t", "1.6 mm", "shroud wall"),
    P(
        "z_split",
        "arm_z0 + 1 mm",
        "shroud split (owner's): the upper shroud pulls through the SSDs, the lower over the NVMe and boards",
    ),
    P(
        "ln_w",
        "5 mm",
        "cable lane along the +X panel: the shroud mouths stop before it",
    ),
    CH("fan_x", "(in_xp - ln_w - in_xn) / 2"),
    CM("fan_x", "fan centre x (centre of the shroud mouths)"),
    CH("fan_z1", "(z_floor + z_split) / 2"),
    CM("fan_z1", "lower fan centre z (centre of the lower mouth)"),
    CH("fan_z2", "(z_split + z_lid) / 2"),
    CM("fan_z2", "upper fan centre z (centre of the upper mouth)"),
    P(
        "duct_a",
        "45 deg",
        "steepest inner shroud wall (rectangle to fan bore), from the fan axis",
    ),
    CH("fan_pt", "3 mm"),
    CM("fan_pt", "fan seat thickness (holds the anti-vibration pads)"),
    CH(
        "duct_l",
        "fan_pt + (max(max(z_lid - z_split, z_split - z_floor), in_xn + in_xp - ln_w) / 2 - sh_t - fan_bore / 2) / tan(duct_a)",
    ),
    CM("duct_l", "flange back face to fan front face (inner taper at duct_a)"),
    P("d_pad", "4.3 mm", "Noctua NA-AVP9 pad hole"),
    P("pad_h", "2 mm", "pad hole depth"),
    P("pen_y", "-43.74 mm", "Penta HAT front edge (board and Molex/eSATA housings)"),
    P("pen_x0", f"-26.2 mm - {rc}", "Penta HAT front parts: edge -X"),
    P("pen_x1", f"27.15 mm + {rc}", "Penta HAT front parts: edge +X"),
    P("pen_z0", f"24.7 mm - {rc}", "Penta HAT front parts: bottom"),
    P("pen_z1", f"33.1 mm + {rc}", "Penta HAT front parts: top"),
    P("cab_d", "3 mm", "fan lead diameter (Noctua sleeved)"),
    P("pil_d", "2 mm", "splitter to Pi lead diameter"),
    P("pw_d", "4.5 mm", "power lead: two 18 AWG wires (12 V, GND)"),
    P("clip_t", "1.6 mm", "cable clip wall"),
    P("clip_l", "5 mm", "cable clip length along the cable"),
    P(
        "fy2",
        "y_bi - clr / 2 - clip_t - cab_d / 2 - 0.2 mm",
        "lower fan lead in the lane (y)",
    ),
    P("fy1", "fy2 - cab_d - 0.4 mm", "upper fan lead in the lane (y)"),
    P("ccx", "in_xp - (cab_d + clr) / 2", "fan lead centre x in the lane"),
    P("ccp", "in_xp - (pil_d + clr) / 2", "Pi lead centre x in the lane"),
    P("pwx", "in_xp - (pw_d + clr) / 2", "power lead centre x in the lane"),
    P("pwy", "-30 mm", "power lead run up the lane (y)"),
]
OUT["v7_stage0"] = S

# ---------- stage 3: base and lid ----------
S = (
    [
        P(
            "base_t",
            "leg_len - (leg_z1 - z_floor) + 0.5 mm",
            "base thickness: set by the lower rod length",
        ),
        P("z_bb", "z_floor - base_t", "base underside"),
        P("foot_h", "6 mm", "stand height: air gap under the base"),
        P("foot_s", "14 mm", "stand size (square, corners r)"),
        P("z_ft", "z_bb - foot_h", "stand underside"),
        P("fan_air", "3 mm", "air gap between fan and back frame"),
        P("y_gi", "fan_y + fan_t + fan_air", "back frame inner face"),
        P("y_go", "y_gi + wall", "back frame outer face"),
        P(
            "usb_jx",
            "1.882 mm",
            "Pi inner USB stack centre x: the USB-C port lines up under it",
        ),
        CH("pd_x", "usb_jx - pd_w / 2"),
        CM("pd_x", "ZY12PDN board edge -X (USB-C centred on usb_jx)"),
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
        P("sp_w", "12 mm", "fan splitter body width (x)"),
        P("sp_h", "7 mm", "fan splitter body height (z)"),
        P("sp_l", "20 mm", "fan splitter body length (y), sockets at the back"),
        P(
            "sp_x",
            "in_xp - 1.2 mm - clr - sp_w / 2",
            "fan splitter centre x (pocket in the base under the +X back)",
        ),
        P(
            "sp_y",
            "rod_yb - d_cb / 2 - sp_l - 7 mm",
            "fan splitter front face (7 mm bend room behind, clear of the back nut)",
        ),
        P(
            "spz",
            "z_floor - sp_h / 2",
            "fan splitter centre z (top flush with the floor)",
        ),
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
        ("Front", ["x_on - clr/2", "y_fo - clr/2"], "x_op - x_on + clr", "t_acr + clr"),
        ("Flange", ["x_on - clr/2", "y_bi - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("Frame", ["x_on - clr/2", "y_gi - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("SideN", ["x_on - clr/2", "y_fo - clr/2"], "t_acr + clr", "y_bo - y_fo + clr"),
        (
            "SideP",
            ["x_op - wall - clr/2", "y_fo - clr/2"],
            "wall + clr",
            "y_bo - y_fo + clr",
        ),
    ]
    return [
        box(f"{body}Groove{n}", "cut", body, [c[0], c[1], z0], l, w, "groove_d + 1 mm") for n, c, l, w in g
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
    ),
    # fan splitter pocket: splitter top flush with the floor, bend room for the leads front and back
    box(
        "SplitterPocket",
        "cut",
        "Base",
        ["sp_x - sp_w / 2 - clr", "sp_y - 5 mm", "z_floor - sp_h - clr"],
        "sp_w + 2 * clr",
        "sp_l + 12 mm",
        "sp_h + clr + 1 mm",
    ),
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
    {"command": "measure", "params": {"body": "Base", "summary": True}},
    {"command": "measure", "params": {"body": "Lid", "summary": True}},
]
OUT["v7_stage3"] = S


# ---------- stage 4: acrylic front panel, +X side panel with cable clips, acrylic side, back frame ----------
def vfield(k, x0, x1, z0, z1, what):
    """front vent field: one row of slot_w slots from z0 to z1, columns at slot_p, centred"""
    return [
        P(f"{k}_x0", x0, f"{what}: field -X"),
        P(f"{k}_x1", x1, f"{what}: field +X"),
        P(f"{k}_z0", z0, f"{what}: slot bottom"),
        P(f"{k}_z1", z1, f"{what}: slot top"),
        P(
            f"{k}_nx",
            f"floor(({k}_x1 - {k}_x0 - slot_w) / slot_p) + 1",
            f"{what}: slots",
        ),
        P(
            f"{k}_xs",
            f"({k}_x0 + {k}_x1) / 2 - (({k}_nx - 1) * slot_p + slot_w) / 2",
            f"{what}: first slot x",
        ),
    ]


def vents(k, name):
    return sk(
        f"{name}Slot",
        FRONTP("y_fo"),
        [rr([f"{k}_xs", f"{k}_z0"], [f"{k}_xs + slot_w", f"{k}_z1"])],
    ) + [
        ext(
            f"{name}SlotCut",
            f"{name}Slot",
            "2 * t_acr + 2 mm",
            "cut",
            "FrontPanel",
            "symmetric",
        ),
        {
            "command": "solid.pattern.rectangular",
            "params": {
                "name": f"{name}Vents",
                "features": [f"{name}SlotCut"],
                "dir1": [1, 0, 0],
                "count1": f"{k}_nx",
                "spacing1": "slot_p",
            },
        },
    ]


S = (
    [
        P("sl", "fan + 2 * clr + 2 * sh_t", "fan sleeve outer size (square)"),
        P("col_d", "3 mm", "frame collar depth around the sleeve ends"),
        P("g_l", "fan - 4 mm", "fan guard slot length"),
        P("g_nx", "floor((g_l - slot_w) / slot_p) + 1", "fan guard slots per fan"),
        P(
            "g_xs",
            "fan_x - ((g_nx - 1) * slot_p + slot_w) / 2",
            "fan guard first slot x",
        ),
        CH("fv_z0", "pen_z1 + clr + vent_m / 2"),
        CM("fv_z0", "front SSD vents: field bottom (above the Penta window)"),
    ]
    + vfield(
        "fl",
        "-in_xn + vent_m / 2",
        "in_xp - vent_m / 2",
        "z_floor + vent_m / 2",
        "min(eth_z0, usb_z0) - port_m - vent_m / 2",
        "front vents under the ports (NVMe heatsinks)",
    )
    + vfield(
        "fu",
        "-in_xn + vent_m / 2",
        "in_xp - vent_m / 2",
        "max(eth_z1, usb_z1) + port_m + vent_m / 2",
        "pen_z0 - clr - vent_m / 2",
        "front vents over the ports (B12 and Pi cooler)",
    )
)
S += comp("Front Panel", "Enclosure")
S += sk("FrontOutline", FRONTP("y_fo"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [
    ext(
        "FrontPlate",
        "FrontOutline",
        "t_acr",
        "new",
        direction="negative",
        body="FrontPanel",
    )
]
# one window round both port blocks (air also passes the gap between them), one for the Penta front edge
S += sk(
    "FrontWindows",
    FRONTP("y_fo"),
    [
        rr(
            ["eth_x0 - port_m", "min(eth_z0, usb_z0) - port_m"],
            ["usb_x1 + port_m", "max(eth_z1, usb_z1) + port_m"],
        ),
        rr(["pen_x0 - clr", "pen_z0 - clr"], ["pen_x1 + clr", "pen_z1 + clr"]),
    ],
)
S += [
    ext(
        "FrontWindowCuts",
        "FrontWindows",
        "2 * t_acr + 2 mm",
        "cut",
        "FrontPanel",
        "symmetric",
    )
]
S += vents("fl", "FrontLow") + vents("fu", "FrontHigh")
S += sk(
    "FrontSlot",
    FRONTP("y_fo"),
    [rr(["fv_xs", "fv_zs"], ["fv_xs + slot_w", "fv_zs + slot_l"])],
)
S += [
    ext(
        "FrontSlotCut",
        "FrontSlot",
        "2 * t_acr + 2 mm",
        "cut",
        "FrontPanel",
        "symmetric",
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
# laser path: the outer face's edge loops, projected (follows every parameter)
S += [
    {
        "command": "sketch.create",
        "params": {"plane": FRONTP("y_fo"), "name": "FrontCutPath"},
    },
    {
        "command": "sketch.project",
        "params": {"refs": [{"face": [-32, -45, 0], "body": "FrontPanel"}]},
    },
    {"command": "sketch.finish", "params": {}},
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


def clip(n, run, at, lo, hi, cw, cd):
    """cable clip on the +X panel inner face: block with a channel cw wide, cd deep.
    run z: channel along z at z `at`, spanning y lo..hi; run y: along y at y `at`, spanning z lo..hi"""
    x = f"in_xp - {cd} - clip_t"
    if run == "z":
        blk = (
            [x, f"({lo}) - clip_t", f"{at} - clip_l / 2"],
            f"{cd} + clip_t",
            f"({hi}) - ({lo}) + 2 * clip_t",
            "clip_l",
        )
        cut = (
            [f"in_xp - {cd}", lo, f"{at} - clip_l / 2 - 1 mm"],
            f"{cd} + 0.01 mm",
            f"({hi}) - ({lo})",
            "clip_l + 2 mm",
        )
    else:
        blk = (
            [x, f"{at} - clip_l / 2", f"({lo}) - clip_t"],
            f"{cd} + clip_t",
            "clip_l",
            f"({hi}) - ({lo}) + 2 * clip_t",
        )
        cut = (
            [f"in_xp - {cd}", f"{at} - clip_l / 2 - 1 mm", lo],
            f"{cd} + 0.01 mm",
            "clip_l + 2 mm",
            f"({hi}) - ({lo})",
        )
    return [
        box(f"Clip{n}", "join", "SidePanel", *blk),
        box(f"Clip{n}Channel", "cut", "SidePanel", *cut),
    ]


# fan leads (pair, open to the flange at the back), Pi lead, power lead; all in the +X lane
FAN_LO = "fy1 - cab_d / 2 - clr"
FAN_HI = "y_bi - clr / 2 - clip_t"
for n, z in {"FanA": "z_split - 18 mm", "FanB": "z_floor + 30 mm"}.items():
    S += clip(n, "z", z, FAN_LO, FAN_HI, "x", "(cab_d + clr)")
for n, (run, at, c) in {
    "PiA": ("z", "z_floor + 18 mm", "hdr_y"),
    "PiB": ("y", "-13 mm", "z_floor + 5 mm"),
}.items():
    S += clip(
        n,
        run,
        at,
        f"{c} - (pil_d + clr) / 2",
        f"{c} + (pil_d + clr) / 2",
        "x",
        "(pil_d + clr)",
    )
for n, z in {"PwA": "z_floor + 16 mm", "PwB": "z_split - 12 mm"}.items():
    S += clip(
        n,
        "z",
        z,
        "pwy - (pw_d + clr) / 2",
        "pwy + (pw_d + clr) / 2",
        "x",
        "(pw_d + clr)",
    )
S += comp("Acrylic Panel", "Enclosure")
S += sk(
    "AcrylicCutPath",
    SIDEP("x_on"),
    [rr(["y_fi + clr / 2", "pz0"], ["y_bi - clr / 2", "pz1"])],
)
S += [ext("AcrylicSheet", "AcrylicCutPath", "t_acr", "new", body="AcrylicPanel")]
# back frame in the back grooves: collars locate the sleeve ends, slot guards over the fans
S += comp("Frame", "Enclosure")
S += sk("FrameOutline", FRONTP("y_go"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [ext("FramePlate", "FrameOutline", "wall", "new", body="Frame")]


def sqf(z, a):
    return rr(
        ["fan_x - " + a + " / 2", f"{z} - {a} / 2"],
        ["fan_x + " + a + " / 2", f"{z} + {a} / 2"],
    )


S += sk(
    "FrameCollar",
    FRONTP("y_gi"),
    [sqf(z, "(sl + 2 * clr + 2 * wall)") for z in ("fan_z1", "fan_z2")],
)
S += [ext("Collars", "FrameCollar", "col_d", "join", "Frame")]
S += sk(
    "CollarBore",
    FRONTP("y_gi"),
    [sqf(z, "(sl + 2 * clr)") for z in ("fan_z1", "fan_z2")],
)
S += [ext("CollarBoreCut", "CollarBore", "col_d", "cut", "Frame")]
S += sk(
    "GuardSlot",
    FRONTP("y_go"),
    [rr(["g_xs", f"{z} - g_l / 2"], ["g_xs + slot_w", f"{z} + g_l / 2"]) for z in ("fan_z1", "fan_z2")],
)
S += [
    ext("GuardSlotCut", "GuardSlot", "2 * wall + 2 mm", "cut", "Frame", "symmetric"),
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "FanGuards",
            "features": ["GuardSlotCut"],
            "dir1": [1, 0, 0],
            "count1": "g_nx",
            "spacing1": "slot_p",
        },
    },
    act(0),
]
S += [
    {"command": "measure", "params": {"body": b, "summary": True}}
    for b in ("FrontPanel", "SidePanel", "AcrylicPanel", "Frame")
]
OUT["v7_stage4"] = S

# ---------- stage 5: shrouds (owner's shape): rectangular mouths that meet on one edge, one outer taper to each
# sleeve, inner rectangle-to-fan-bore taper, pad seat, fan pocket; the flange closes the case back ----------
S = [
    P(
        "y_sl",
        "y_gi - col_d",
        "sleeve straight from here to the frame (inside the collar)",
    ),
    P("cab_w", "cab_d + 2 mm", "fan lead notch width"),
    P(
        "cs_w",
        "6 mm",
        "fan lead slot through the flange, in the lane (a fan plug passes)",
    ),
    P("cs_h", "11 mm", "fan lead slot height"),
    P("csx", "in_xp - ln_w - 0.4 mm + cs_w / 2", "fan lead slot centre x"),
]
S += comp("Fan Duct", "Enclosure")
S += sk("DuctFlange", FRONTP("y_bi"), [rr(["x_on", "pz0"], ["x_op", "pz1"])])
S += [ext("FlangePlate", "DuctFlange", "wall", "new", direction="negative", body="FanDuct")]


def sq(z, a="sl"):
    return rr(
        ["fan_x - " + a + " / 2", f"{z} - {a} / 2"],
        ["fan_x + " + a + " / 2", f"{z} + {a} / 2"],
    )


def circ(name, plane, z, d):
    return [
        {"command": "sketch.create", "params": {"plane": plane, "name": name}},
        {
            "command": "sketch.circle.center",
            "params": {"center": ["fan_x", z], "diameter": d},
        },
        {"command": "sketch.finish", "params": {}},
    ]


def loft(name, a, b, op):
    return {
        "command": "solid.loft",
        "params": {
            "name": name,
            "sections": [{"sketch": a}, {"sketch": b}],
            "operation": op,
            "targets": ["FanDuct"],
        },
    }


# the mouths share the edge at z_split: the top of shroud 1 starts where the bottom of shroud 2 starts
M = {
    1: ("z_floor", "z_split", "fan_z1"),
    2: ("z_split", "z_lid", "fan_z2"),
}
XM = "in_xp - ln_w"
for i, (z0, z1, fz) in M.items():
    S += sk(f"MouthOuter{i}", FRONTP("y_bo"), [rr(["-in_xn", z0], [XM, z1])])
    S += sk(f"SleeveOuter{i}", FRONTP("y_sl"), [sq(fz)])
    S += [loft(f"Shroud{i}", f"MouthOuter{i}", f"SleeveOuter{i}", "join")]
    S += sk(f"SleeveEnd{i}", FRONTP("y_sl"), [sq(fz)])
    S += [ext(f"SleeveEndExt{i}", f"SleeveEnd{i}", "col_d", "join", "FanDuct", "negative")]
for i, (z0, z1, fz) in M.items():
    inner = rr(["-in_xn + sh_t", f"{z0} + sh_t"], [f"{XM} - sh_t", f"{z1} - sh_t"])
    S += sk(f"InnerMouth{i}", FRONTP("y_bi - 1 mm"), [inner])
    S += [
        ext(
            f"InnerMouthCut{i}",
            f"InnerMouth{i}",
            "wall + 1 mm",
            "cut",
            "FanDuct",
            "negative",
        )
    ]
    S += sk(f"TaperMouth{i}", FRONTP("y_bo"), [inner]) + circ(f"FanBore{i}", FRONTP("fan_pl"), fz, "fan_bore")
    S += [
        loft(f"Taper{i}", f"TaperMouth{i}", f"FanBore{i}", "cut"),
        ext(
            f"FanBoreCut{i}",
            f"FanBore{i}",
            "fan_pt + 1 mm",
            "cut",
            "FanDuct",
            "negative",
        ),
    ]
    S += sk(f"FanPocket{i}", FRONTP("fan_pl + fan_pt"), [sq(fz, "(fan + 2 * clr)")])
    S += [
        ext(
            f"FanPocketCut{i}",
            f"FanPocket{i}",
            "y_gi - fan_pl - fan_pt + 1 mm",
            "cut",
            "FanDuct",
            "negative",
        )
    ]
    for n, (sx, sz) in {
        "a": ("-", "-"),
        "b": ("+", "-"),
        "c": ("-", "+"),
        "d": ("+", "+"),
    }.items():
        S.append(
            cyl(
                f"FanPad{i}{n}",
                "cut",
                "FanDuct",
                [
                    f"fan_x {sx} fan_s / 2",
                    "fan_pl + fan_pt - pad_h",
                    f"{fz} {sz} fan_s / 2",
                ],
                "d_pad",
                "pad_h + 0.5 mm",
                "Y",
            )
        )
# lead notches in the +X sleeve walls (near the edge between the shrouds), open to the back end;
# 1 mm off the lead start toward the other shroud: the lead bends that way inside the wall
for i, z in {1: "fan_z1 + fan / 2 - 5 mm", 2: "fan_z2 - fan / 2 + 5 mm"}.items():
    S.append(
        box(
            f"CableNotch{i}",
            "cut",
            "FanDuct",
            ["fan_x + fan / 2", "fan_y", f"{z} - cab_w / 2"],
            "(sl - fan) / 2 + 4 mm",
            "y_gi - fan_y + 1 mm",
            "cab_w",
        )
    )
# lead slot through the flange in the lane, at the shared edge
S += [
    box(
        "CableSlot",
        "cut",
        "FanDuct",
        ["csx - cs_w / 2", "y_bi - 1 mm", "z_split - cs_h / 2"],
        "cs_w",
        "wall + 2 mm",
        "cs_h",
    ),
    act(0),
    {"command": "measure", "params": {"body": "FanDuct", "summary": True}},
]
OUT["v7_stage5"] = S

# ---------- stage 6: hardware (threaded rods, cut in 5 mm steps) and cabling ----------
S = [
    P("arm_z1", "arm_z0 + arm_len", "upper rod end, flush with the lid top"),
    P(
        "leg_z0",
        "leg_z1 - leg_len",
        "lower rod end (flush with the nut in the counterbore)",
    ),
    P("hdr_x", "24.831 mm", "Pi 5 fan header centre x"),
    P("hdr_y", "-23.93 mm", "fan plug centre y (header front edge to cooler edge)"),
    P("hdr_z", "-2.273 mm", "Pi 5 fan header top (plug seat)"),
    P("ml_x0", "-24.6 mm", "Molex plug on the Penta HAT: -X"),
    P("ml_x1", "-5.4 mm", "Molex plug: +X"),
    P("ml_y0", "-41.1 mm", "Molex plug: front"),
    P("ml_y1", "-34.2 mm", "Molex plug: back"),
    P("ml_z", "36.8 mm", "Molex socket top (plug enters from above)"),
    P("ml_h", "9 mm", "Molex plug height above the socket"),
    P("pz_run", "ml_z + ml_h + 4 mm", "power lead run across the front (z)"),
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
                "height": "arm_len",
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
                "height": "leg_len",
                "axis": "Z",
            },
        },
    ]
S += comp("Cabling", "Hardware")
S += [
    box(
        "SplitterBody",
        "new",
        None,
        ["sp_x - sp_w / 2", "sp_y", "z_floor - sp_h"],
        "sp_w",
        "sp_l",
        "sp_h",
    ),
    box(
        "MolexPlugBody",
        "new",
        None,
        ["ml_x0", "ml_y0", "ml_z"],
        "ml_x1 - ml_x0",
        "ml_y1 - ml_y0",
        "ml_h",
    ),
]
S[-2]["params"]["body_name"] = "FanSplitter"
S[-1]["params"]["body_name"] = "MolexPlug"
YM, YR = "fan_y + fan_t / 2", "sp_y + sp_l"
X0, XO = "fan_x + fan / 2 + clr + cab_d / 2", "fan_x + sl / 2"
N1, N2 = "fan_z1 + fan / 2 - 6 mm", "fan_z2 - fan / 2 + 6 mm"
S1, S2 = "sp_x - 3 mm", "sp_x + 3 mm"
ZS = "z_split"
MX, MY = "(ml_x0 + ml_x1) / 2", "(ml_y0 + ml_y1) / 2"


def drop(x):
    """from above the splitter down into its back socket"""
    return (
        "cp",
        [
            [x, f"{YR} + 4 mm", "z_floor + 1 mm"],
            [x, f"{YR} + 4 mm", "spz"],
            [x, f"{YR} + 1 mm", "spz"],
            [x, YR, "spz"],
        ],
    )


# fan leads: notch -> along the +X shroud wall -> flange slot -> down the lane -> splitter (no crossings:
# the lower lead stays behind and low, the upper lead in front and high)
CABLES = {
    "Fan1Lead": (
        "cab_d",
        [
            (
                "cp",
                [
                    [X0, YM, N1],
                    [f"{XO} + 2 mm", YM, N1],
                    [f"{XO} + 6 mm", f"{YM} - 8 mm", f"{N1} + 3 mm"],
                    ["csx", "y_bo + 10 mm", f"{ZS} - 2 mm"],
                    ["csx", "y_bo + 4 mm", f"{ZS} - 2 mm"],
                ],
            ),
            (
                "line",
                [
                    ["csx", "y_bo + 4 mm", f"{ZS} - 2 mm"],
                    ["csx", "y_bi - 1 mm", f"{ZS} - 2 mm"],
                ],
            ),
            (
                "cp",
                [
                    ["csx", "y_bi - 1 mm", f"{ZS} - 2 mm"],
                    ["csx", "fy2", f"{ZS} - 2.5 mm"],
                    ["ccx", "fy2", f"{ZS} - 4 mm"],
                    ["ccx", "fy2", f"{ZS} - 8 mm"],
                ],
            ),
            (
                "line",
                [["ccx", "fy2", f"{ZS} - 8 mm"], ["ccx", "fy2", "z_floor + 12 mm"]],
            ),
            (
                "cp",
                [
                    ["ccx", "fy2", "z_floor + 12 mm"],
                    ["ccx", "fy2", "z_floor + 6 mm"],
                    [S2, f"{YR} + 4 mm", "z_floor + 5 mm"],
                    [S2, f"{YR} + 4 mm", "z_floor + 1 mm"],
                ],
            ),
            drop(S2),
        ],
    ),
    "Fan2Lead": (
        "cab_d",
        [
            (
                "cp",
                [
                    [X0, YM, N2],
                    [f"{XO} + 2 mm", YM, N2],
                    [f"{XO} + 6 mm", f"{YM} - 8 mm", f"{N2} - 3 mm"],
                    ["csx", "y_bo + 10 mm", f"{ZS} + 2 mm"],
                    ["csx", "y_bo + 4 mm", f"{ZS} + 2 mm"],
                ],
            ),
            (
                "line",
                [
                    ["csx", "y_bo + 4 mm", f"{ZS} + 2 mm"],
                    ["csx", "y_bi - 1 mm", f"{ZS} + 2 mm"],
                ],
            ),
            (
                "cp",
                [
                    ["csx", "y_bi - 1 mm", f"{ZS} + 2 mm"],
                    ["csx", "fy1 + 1 mm", f"{ZS} + 2 mm"],
                    ["ccx", "fy1", f"{ZS} + 1 mm"],
                    ["ccx", "fy1", f"{ZS} - 3 mm"],
                ],
            ),
            (
                "line",
                [["ccx", "fy1", f"{ZS} - 3 mm"], ["ccx", "fy1", "z_floor + 20 mm"]],
            ),
            (
                "cp",
                [
                    ["ccx", "fy1", "z_floor + 20 mm"],
                    ["ccx", "fy1", "z_floor + 14 mm"],
                    [S1, f"{YR} + 4 mm", "z_floor + 11 mm"],
                    [S1, f"{YR} + 4 mm", "z_floor + 6 mm"],
                ],
            ),
            (
                "line",
                [
                    [S1, f"{YR} + 4 mm", "z_floor + 6 mm"],
                    [S1, f"{YR} + 4 mm", "z_floor + 1 mm"],
                ],
            ),
            drop(S1),
        ],
    ),
    # splitter front -> along the floor in the lane -> up -> onto the Pi fan header from above
    "PiFanLead": (
        "pil_d",
        [
            (
                "cp",
                [
                    ["sp_x", "sp_y", "spz"],
                    ["sp_x", "sp_y - 3 mm", "spz"],
                    ["sp_x", "sp_y - 3 mm", "z_floor + 5 mm"],
                    ["sp_x", "sp_y - 6 mm", "z_floor + 5 mm"],
                ],
            ),
            (
                "cp",
                [
                    ["sp_x", "sp_y - 6 mm", "z_floor + 5 mm"],
                    ["sp_x", "sp_y - 10 mm", "z_floor + 5 mm"],
                    ["ccp", "sp_y - 12 mm", "z_floor + 5 mm"],
                    ["ccp", "sp_y - 16 mm", "z_floor + 5 mm"],
                ],
            ),
            (
                "line",
                [
                    ["ccp", "sp_y - 16 mm", "z_floor + 5 mm"],
                    ["ccp", "hdr_y + 4 mm", "z_floor + 5 mm"],
                ],
            ),
            (
                "cp",
                [
                    ["ccp", "hdr_y + 4 mm", "z_floor + 5 mm"],
                    ["ccp", "hdr_y", "z_floor + 5 mm"],
                    ["ccp", "hdr_y", "z_floor + 9 mm"],
                ],
            ),
            (
                "line",
                [["ccp", "hdr_y", "z_floor + 9 mm"], ["ccp", "hdr_y", "hdr_z - 1 mm"]],
            ),
            (
                "cp",
                [
                    ["ccp", "hdr_y", "hdr_z - 1 mm"],
                    ["ccp", "hdr_y", "hdr_z + 4 mm"],
                    ["hdr_x + 3 mm", "hdr_y", "hdr_z + 5 mm"],
                    ["hdr_x", "hdr_y", "hdr_z + 5 mm"],
                    ["hdr_x", "hdr_y", "hdr_z + 0.2 mm"],
                ],
            ),
        ],
    ),
    # ZY12PDN pads -> along the floor -> up the lane -> across in front of the SSDs -> into the Molex plug
    "PowerLead": (
        "pw_d",
        [
            (
                "cp",
                [
                    ["usbc_cx", "pd_y0 + pd_l - 4 mm", "pd_zb + 4 mm"],
                    ["usbc_cx", "pd_y0 + pd_l - 4 mm", "z_floor + 5 mm"],
                    ["usbc_cx", "pwy", "z_floor + 5 mm"],
                    ["usbc_cx + 6 mm", "pwy", "z_floor + 5 mm"],
                ],
            ),
            (
                "line",
                [
                    ["usbc_cx + 6 mm", "pwy", "z_floor + 5 mm"],
                    ["pwx - 6 mm", "pwy", "z_floor + 5 mm"],
                ],
            ),
            (
                "cp",
                [
                    ["pwx - 6 mm", "pwy", "z_floor + 5 mm"],
                    ["pwx", "pwy", "z_floor + 5 mm"],
                    ["pwx", "pwy", "z_floor + 11 mm"],
                ],
            ),
            (
                "line",
                [["pwx", "pwy", "z_floor + 11 mm"], ["pwx", "pwy", "pz_run - 6 mm"]],
            ),
            (
                "cp",
                [
                    ["pwx", "pwy", "pz_run - 6 mm"],
                    ["pwx", "pwy", "pz_run"],
                    ["pwx", MY, "pz_run"],
                    ["pwx - 6 mm", MY, "pz_run"],
                ],
            ),
            ("line", [["pwx - 6 mm", MY, "pz_run"], [f"{MX} + 6 mm", MY, "pz_run"]]),
            (
                "cp",
                [
                    [f"{MX} + 6 mm", MY, "pz_run"],
                    [MX, MY, "pz_run"],
                    [MX, MY, "ml_z + ml_h"],
                ],
            ),
        ],
    ),
}
CMD = {"cp": "sketch.spline3d.control_point", "line": "sketch.line3d"}
for name, (d, segs) in CABLES.items():
    S += [
        {"command": "sketch.create", "params": {"plane": XY, "name": f"{name}Path"}},
        {"command": "sketch.options", "params": {"sketch_3d": True}},
    ]
    S += [{"command": CMD[k], "params": {"points": pts}} for k, pts in segs]
    S += [
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.pipe",
            "params": {
                "name": name,
                "path_sketch": f"{name}Path",
                "path": [f"w{i + 1}" for i in range(len(segs))],
                "diameter": d,
                "operation": "new",
                "body_name": name,
            },
        },
    ]
S += [act(0)]
OUT["v7_stage6"] = S

# ---------- stage 6b: modelled M2.5 threads (max 190 turns: arms in two halves) and 16 nuts ----------
# face picks at the default sizes (rod surface = centre + rod_d / 2 in X)
PICK = {
    "FL": (-22.438, -18.205),
    "FR": (26.562, -18.205),
    "BL": (-22.438, 39.795),
    "BR": (26.562, 39.795),
}
ZTOP = 31.277 + 105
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
                "length": "arm_len / 2",
                "from": [x, y, ZTOP],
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
                "length": "arm_len / 2",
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
OUT["v7_stage6b"] = S

# ---------- stage 7: looks, exploded view, print faces ----------
GR = {
    "color": "#2b2d30",
    "pbr": {"metallic": 0.0, "roughness": 0.55, "dielectric_ior": 1.5},
}
ROD_B = [f"Rod{a}{n}" for a in ("Arm", "Leg") for n in RODS]
S = [
    {
        "command": "appearance.assign",
        "params": {"bodies": ["Base", "Lid", "SidePanel", "Frame", "FanDuct"], **GR},
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["AcrylicPanel", "FrontPanel"],
            "color": "#bedce4",
            "opacity": 0.25,
        },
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
            "color": "#b5a642",
            "pbr": {"metallic": 1.0, "roughness": 0.35, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {"bodies": ["FanSplitter"], "color": "#111111"},
    },
    {
        "command": "appearance.assign",
        "params": {"bodies": ["MolexPlug"], "color": "#e8e4da"},
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["Fan1Lead", "Fan2Lead", "PiFanLead", "PowerLead"],
            "color": "#1c1c1c",
            "pbr": {"metallic": 0.0, "roughness": 0.7, "dielectric_ior": 1.5},
        },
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
    ]
)
S += [{"command": "explode.create", "params": {"name": "Exploded", "moves": moves}}]
# print faces: base and lid upside down, side panel on its outer face, frame on its back, duct on its flange
PF = {
    "Base": [-23.688, -10, -34],
    "Lid": [-23.688, -10, ZTOP],
    "SidePanel": [36.6, 0, 50],
    "Frame": [-32, 104.5, 0],
    "FanDuct": [-32, 43.8, 49],
}
S += [{"command": "body.print_face", "params": {"body": b, "point": p}} for b, p in PF.items()]
# v6 leftovers that no feature reads any more (parameters.delete refuses a parameter in use)
DROP = [
    "z_rodtop",
    "d_fan_screw",
    "z_mid",
    "d_cable",
    "fb",
    "clip_h",
    "clip_c",
    "cab_x",
    "d_in",
    "ch_x",
    "cr_h",
]
S += [{"command": "parameters.delete", "params": {"name": n}} for n in DROP]
OUT["v7_stage7"] = S


# ---------- stage 8: owner rework (2026-12-09): narrow case, leads through the stack, SATA-only window,
# fan-strut grille. Deltas on top of stages 0-7. ----------
S = [
    # no fan turn: in the parts STEP the upper fan already sits turned 180 deg against the lower one, so the
    # leads leave at the facing edges (lower fan: top edge at -X, upper fan: bottom edge at +X)
    {
        "command": "timeline.delete",
        "params": {
            "features": [
                "CableNotch1",
                "CableNotch2",
                "CableSlot",
                "SplitterPocket",
                "FanGuards",
                "GuardSlot",
                "ClipFanA",
                "ClipFanAChannel",
                "ClipFanB",
                "ClipFanBChannel",
                "ClipPiA",
                "ClipPiAChannel",
                "ClipPiB",
                "ClipPiBChannel",
                "ClipPwA",
                "ClipPwAChannel",
                "ClipPwB",
                "ClipPwBChannel",
                "Fan1LeadPath",
                "Fan2LeadPath",
                "PiFanLeadPath",
                "PowerLeadPath",
            ]
        },
    },
    P("pcb_xn", "27.17 mm", "Pi PCB edge -X (distance from x 0)"),
    P("pcb_xp", "28.83 mm", "Pi PCB edge +X"),
    CH("in_xp", "pcb_xp + in_xn - pcb_xn"),
    CM("in_xp", "inner face of the +X panel: the same gap to the Pi PCB as on -X"),
    {
        "command": "parameters.change",
        "params": {"name": "ln_w", "new_name": "mo_xp", "expression": "0 mm"},
    },
    CM(
        "mo_xp",
        "shroud mouth inset from the +X panel (0: the mouths span the full width)",
    ),
    CH("pen_x0", f"8.445 mm - {rc}"),
    CM("pen_x0", "Penta SATA port (front, the only usable one): edge -X"),
    CH("pen_x1", f"27.145 mm + {rc}"),
    CM("pen_x1", "Penta SATA port: edge +X"),
    CM("pen_z0", "Penta SATA port window: bottom (room for the plug overmould)"),
    CM("pen_z1", "Penta SATA port: top"),
    P(
        "fan_cx",
        "10 mm",
        "NF-A4x20 lead exit: distance from the fan axis along the frame edge (back face)",
    ),
    CH("cs_w", "8 mm"),
    CM(
        "cs_w",
        "lead hole in the lower shroud top (x): both fan plugs pass, then both leads lie side by side",
    ),
    CM("cs_h", "lead hole length (y)"),
    P("gx", "in_xp - 9 mm", "lead hole centre x"),
    P("gy", "y_bo + 1 mm + cs_h / 2", "lead hole centre y (just behind the flange)"),
    P("hat_z", "6.677 mm", "52Pi HAT top face"),
    CH("sp_x", "15 mm"),
    CM(
        "sp_x",
        "fan splitter centre x: on the 52Pi HAT, front +X quarter, clear of the FFC connectors",
    ),
    CH("sp_y", "-18 mm"),
    CM(
        "sp_y",
        "fan splitter front end (y), 3.7 mm behind the HAT front edge (room for the Pi lead bend); sockets at the back end",
    ),
    CH("spz", "hat_z + 1.8 mm + sp_h / 2"),
    CM("spz", "fan splitter centre z (lies on the HAT parts)"),
    P(
        "flz",
        "19 mm",
        "fan lead run in the stack (z): over the GPIO extension, under the Penta",
    ),
    P(
        "lx1",
        "21 mm",
        "lower fan lead run in the stack (x), inboard of the back +X standoff",
    ),
    P("lx2", "lx1 - cab_d - 0.2 mm", "upper fan lead run in the stack (x)"),
    CH("pw_d", "2.2 mm"),
    CM("pw_d", "power wire diameter (one 18 AWG wire; 12 V and GND run side by side)"),
    P("pwo", "pw_d / 2 + 0.1 mm", "power wire offset from the pair centre"),
    CH("pwy", "(ml_y0 + ml_y1) / 2"),
    CM("pwy", "power pair centre y in the +X gap (in line with the Molex plug)"),
    {
        "command": "timeline.edit",
        "params": {
            "feature": "SplitterBody",
            "set": {"corner": ["sp_x - sp_w / 2", "sp_y", "spz - sp_h / 2"]},
        },
    },
]
# back frame: one round opening per fan, the fan's own hub and struts are the grille (owner's first design)
S += [act("Frame")]
S += [
    {
        "command": "sketch.create",
        "params": {"plane": FRONTP("y_go"), "name": "FanOpening"},
    },
    {
        "command": "sketch.circle.center",
        "params": {"center": ["fan_x", "fan_z1"], "diameter": "fan_bore"},
    },
    {
        "command": "sketch.circle.center",
        "params": {"center": ["fan_x", "fan_z2"], "diameter": "fan_bore"},
    },
    {"command": "sketch.finish", "params": {}},
    ext("FanOpeningCut", "FanOpening", "2 * wall + 2 mm", "cut", "Frame", "symmetric"),
]
# lead notches at the fan lead exits: sleeve end + frame collar, open to the back (the frame closes them)
NH = "((sl - fan) / 2 + clr + wall + 1.5 mm)"
NZ = {
    1: ("fan_x - fan_cx", "fan_z1 + fan / 2 - 0.5 mm"),
    2: ("fan_x + fan_cx", f"fan_z2 - fan / 2 + 0.5 mm - ({NH})"),
}
for i, (x, z) in NZ.items():
    for b in ("FanDuct", "Frame"):
        S.append(
            box(
                f"LeadNotch{i}{b}",
                "cut",
                b,
                [f"{x} - cab_w / 2", "fan_y + fan_t - 3 * cab_d", z],
                "cab_w",
                "y_gi + 0.5 mm - (fan_y + fan_t - 3 * cab_d)",
                NH,
            )
        )
S += [act("Fan Duct")]
S.append(
    box(
        "LeadHole",
        "cut",
        "FanDuct",
        ["gx - cs_w / 2", "gy - cs_h / 2", "z_split - 12 mm"],
        "cs_w",
        "cs_h",
        "12 mm",
    )
)
# power pair clips on the +X panel
S += [act("Side Panel")]
for n, z in {"PwA": "z_floor + 16 mm", "PwB": "z_split - 12 mm"}.items():
    S += clip(n, "z", z, "pwy - pw_d - clr / 2", "pwy + pw_d + clr / 2", "x", "(pw_d + clr)")
# leads
S += [act("Cabling")]
YB = "fan_y + fan_t - 1.5 mm"
ZT = lambda y, d: f"z_split + (fan_z1 + sl / 2 - z_split) * (({y}) - y_bo) / (y_sl - y_bo) + {d}"
ZH = "z_split - 8 mm"
YR = "sp_y + sp_l"
S1, S2 = "sp_x - 3 mm", "sp_x + 3 mm"
MX = "(ml_x0 + ml_x1) / 2"
X1, X2 = "fan_x - fan_cx", "fan_x + fan_cx"
H1, H2 = "gx + 2 mm", "gx - 2 mm"


def stack(h, lx, sock):
    """hole -> down into the lower duct -> along the stack to the splitter socket (tangent joints)"""
    return [
        (
            "cp",
            [
                [h, "gy", ZH],
                [h, "gy", "flz"],
                [lx, "gy - 4 mm", "flz"],
                [lx, "gy - 8 mm", "flz"],
            ],
        ),
        ("line", [[lx, "gy - 8 mm", "flz"], [lx, f"{YR} + 12 mm", "flz"]]),
        (
            "cp",
            [
                [lx, f"{YR} + 12 mm", "flz"],
                [lx, f"{YR} + 7 mm", "flz"],
                [sock, f"{YR} + 4 mm", "spz"],
                [sock, YR, "spz"],
            ],
        ),
    ]


def lerp(a, b, t):
    return [f"({p}) + {t} * (({q}) - ({p}))" for p, q in zip(a, b)]


def fan_lead(x, z0, zc, h, zb, lx, sock):
    """fan back edge -> out through the notch (corner C) -> straight between the shrouds to B -> into the
    lead hole at x h -> stack. Every spline ends on the line it meets (tangent joints, or the sweep fails)."""
    c = [x, YB, zc]
    b = [h, "gy + cs_h / 2 + 4 mm", zb]
    d, e = lerp(c, b, "0.3"), lerp(c, b, "0.85")
    return [
        ("cp", [[x, YB, z0], c, d]),
        ("line", [d, e]),
        ("cp", [e, b, [h, "gy", zb], [h, "gy", ZH]]),
    ] + stack(h, lx, sock)


ZB = ZT("gy + cs_h / 2 + 4 mm", "3.5 mm")
LEADS = {
    # lower fan: top edge exit, up through its notch, over the lower shroud; inner hole place, inner run
    "Fan1Lead": (
        "cab_d",
        fan_lead(
            X1,
            "fan_z1 + fan / 2 - 1 mm",
            f"fan_z1 + fan / 2 + {NH} + 0.5 mm",
            H2,
            ZB,
            "lx2",
            S1,
        ),
    ),
    # upper fan: bottom edge exit, down through its notch, between the shrouds; outer hole place, outer run
    "Fan2Lead": (
        "cab_d",
        fan_lead(
            X2,
            "fan_z2 - fan / 2 + 1 mm",
            f"fan_z2 - fan / 2 - {NH} - 1.5 mm",
            H1,
            f"{ZB} + 1.5 mm",
            "lx1",
            S2,
        ),
    ),
    # splitter front -> in front of the HAT edge -> down onto the Pi fan header
    "PiFanLead": (
        "pil_d",
        [
            (
                "cp",
                [
                    ["sp_x", "sp_y", "spz"],
                    ["sp_x", "hdr_y", "spz"],
                    ["hdr_x", "hdr_y", "spz"],
                    ["hdr_x", "hdr_y", "spz - 5 mm"],
                ],
            ),
            (
                "line",
                [
                    ["hdr_x", "hdr_y", "spz - 5 mm"],
                    ["hdr_x", "hdr_y", "hdr_z + 0.2 mm"],
                ],
            ),
        ],
    ),
}


def power(o, pin):
    """ZY12PDN pad -> floor -> up the +X gap -> across over the Penta front -> into the Molex pin"""
    yo = f"pwy + ({o})"
    zf = "z_floor + 5 mm"
    return [
        (
            "cp",
            [
                [f"usbc_cx + ({o})", "pd_y0 + pd_l - 4 mm", "pd_zb + 4 mm"],
                [f"usbc_cx + ({o})", "pd_y0 + pd_l - 4 mm", zf],
                [f"usbc_cx + ({o})", yo, zf],
                ["usbc_cx + 6 mm", yo, zf],
            ],
        ),
        ("line", [["usbc_cx + 6 mm", yo, zf], ["pwx - 6 mm", yo, zf]]),
        (
            "cp",
            [["pwx - 6 mm", yo, zf], ["pwx", yo, zf], ["pwx", yo, "z_floor + 11 mm"]],
        ),
        ("line", [["pwx", yo, "z_floor + 11 mm"], ["pwx", yo, "pz_run - 6 mm"]]),
        (
            "cp",
            [
                ["pwx", yo, "pz_run - 6 mm"],
                ["pwx", yo, "pz_run"],
                ["pwx - 6 mm", yo, "pz_run"],
            ],
        ),
        ("line", [["pwx - 6 mm", yo, "pz_run"], [f"{MX} + 6 mm", yo, "pz_run"]]),
        (
            "cp",
            [
                [f"{MX} + 6 mm", yo, "pz_run"],
                [pin, yo, "pz_run"],
                [pin, yo, "ml_z + ml_h"],
            ],
        ),
    ]


# Molex 4-pin: 12 V on pin 1 (-X end), GND on pin 2, 5.08 mm pitch
LEADS["PowerLead12V"] = ("pw_d", power("-pwo", f"{MX} - 7.62 mm"))
LEADS["PowerLeadGnd"] = ("pw_d", power("pwo", f"{MX} - 2.54 mm"))
for name, (d, segs) in LEADS.items():
    S += [
        {"command": "sketch.create", "params": {"plane": XY, "name": f"{name}Path"}},
        {"command": "sketch.options", "params": {"sketch_3d": True}},
    ]
    S += [{"command": CMD[k], "params": {"points": pts}} for k, pts in segs]
    S += [
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.pipe",
            "params": {
                "name": name,
                "path_sketch": f"{name}Path",
                "path": [f"w{i + 1}" for i in range(len(segs))],
                "diameter": d,
                "operation": "new",
                "body_name": name,
            },
        },
    ]
S += [act(0)]
# the Penta PCB front edge reaches 0.7 mm into the front plate: a slot for it (acrylic: through cuts only)
S += [
    P("pb_x0", "-26.2 mm", "Penta PCB front edge: -X end"),
    P("pb_x1", "27.8 mm", "Penta PCB front edge: +X end"),
    P("pb_z0", "24.7 mm", "Penta PCB underside"),
    P("pb_z1", "26.3 mm", "Penta PCB top"),
    act("Front Panel"),
]
S += sk(
    "PentaEdge",
    FRONTP("y_fo"),
    [
        rr(
            ["pb_x0 - clr", "pb_z0 - clr"],
            ["pb_x1 + clr", "pb_z1 + clr"],
            "(pb_z1 - pb_z0) / 2 + clr - 0.1 mm",
        )
    ],
)
S += [
    ext(
        "PentaEdgeCut",
        "PentaEdge",
        "2 * t_acr + 2 mm",
        "cut",
        "FrontPanel",
        "symmetric",
    )
]
# laser path again, after the last front plate cut
S += [
    {"command": "timeline.delete", "params": {"features": ["FrontCutPath"]}},
    {
        "command": "sketch.create",
        "params": {"plane": FRONTP("y_fo"), "name": "FrontCutPath"},
    },
    {
        "command": "sketch.project",
        "params": {"refs": [{"face": [-32, -45, 0], "body": "FrontPanel"}]},
    },
    {"command": "sketch.finish", "params": {}},
    act(0),
]
OUT["v7_stage8"] = S
# appearances of the new leads (stage 7 ran before them)
OUT["v7_stage8b"] = [
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["Fan1Lead", "Fan2Lead", "PiFanLead", "PowerLeadGnd"],
            "color": "#1c1c1c",
            "pbr": {"metallic": 0.0, "roughness": 0.7, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["PowerLead12V"],
            "color": "#e8c419",
            "pbr": {"metallic": 0.0, "roughness": 0.6, "dielectric_ior": 1.5},
        },
    },
] + [
    {"command": "parameters.delete", "params": {"name": n}}
    for n in ["fy1", "fy2", "ccx", "ccp", "csx", "g_xs", "g_nx", "g_l"]
]

# ---------- stage 9 (v7.1): whole outer sizes, front panel clear of the Penta, r 2.5, slotted grilles ----------
# Suppress the Thread* features before this stage and turn them on after it (5 min rebuild each).
S = [
    {
        "command": "timeline.delete",
        "params": {
            "features": [
                "PentaEdgeCut",
                "PentaEdge",
                "FrontCutPath",
                "FanOpeningCut",
                "FanOpening",
                "UsbcOpeningCut",
                "UsbcOpening",
            ]
        },
    },
    P("case_w", "73 mm", "outside width (x), whole mm"),
    P("case_l", "155 mm", "outside length (y), whole mm"),
    P("case_h", "187 mm", "outside height (z, stand bottom to lid top), whole mm"),
    P(
        "x_gap",
        "(case_w - 2 * rim - t_acr - wall - pcb_xn - pcb_xp) / 2",
        "gap Pi PCB edge to the inner side faces (same on -X and +X), set by case_w",
    ),
    CH("in_xn", "pcb_xn + x_gap"),
    CH("in_xp", "pcb_xp + x_gap"),
    CM("in_xp", "inner face of the +X panel: the same gap to the Pi PCB as on -X"),
    # usbc_in without y_fo (same value), so y_fo can follow case_l
    CH("usbc_in", "clr / 3 - clr / 2 - pd_lip"),
    CH("y_fo", "y_case1 - case_l - usbc_in + usbc_rec"),
    CM(
        "y_fo",
        "front panel outer face, set by case_l (the case front face = USB-C face + usbc_rec)",
    ),
    P(
        "fr_gap",
        "pen_y - y_fi",
        "gap Penta PCB front edge to the front panel (must stay > 0)",
    ),
    CM(
        "y_port",
        "front faces of the Pi USB and Ethernet ports (reference: behind the front panel by y_port - y_fo)",
    ),
    CH("foot_h", "case_h - (arm_z1 - z_floor) - base_t"),
    CM("foot_h", "stand height (air gap under the base), set by case_h"),
    CH("r", "2.5 mm"),
    CH("slot_p", "slot_w + 2.6 mm"),
    CM("slot_p", "vent slot pitch: 2.6 mm bars at any r"),
    P(
        "usbc_r",
        "min(r, usbc_oh / 2 - 0.1 mm)",
        "USB-C opening corner radius: r, at most just under half the opening height",
    ),
]
S += [act("Base")]
S += sk(
    "UsbcOpening",
    FRONTP("y_case0"),
    [
        rr(
            ["usbc_cx - usbc_ow / 2", "usbc_cz - usbc_oh / 2"],
            ["usbc_cx + usbc_ow / 2", "usbc_cz + usbc_oh / 2"],
            "usbc_r",
        )
    ],
)
S += [ext("UsbcOpeningCut", "UsbcOpening", "rim + 1 mm", "cut", "Base", "negative")]
# back frame: a slotted grille over each fan again (v6 guards)
S += [
    act("Frame"),
    P("g_l", "fan - 4 mm", "fan grille slot length"),
    P("g_nx", "floor((g_l - slot_w) / slot_p) + 1", "fan grille slots per fan"),
    P("g_xs", "fan_x - ((g_nx - 1) * slot_p + slot_w) / 2", "fan grille first slot x"),
]
S += sk(
    "GuardSlot",
    FRONTP("y_go"),
    [rr(["g_xs", f"{z} - g_l / 2"], ["g_xs + slot_w", f"{z} + g_l / 2"]) for z in ("fan_z1", "fan_z2")],
)
S += [
    ext("GuardSlotCut", "GuardSlot", "2 * wall + 2 mm", "cut", "Frame", "symmetric"),
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "FanGuards",
            "features": ["GuardSlotCut"],
            "dir1": [1, 0, 0],
            "count1": "g_nx",
            "spacing1": "slot_p",
        },
    },
]
# laser path of the front panel again (y_fo is now -47.305)
S += [
    act("Front Panel"),
    {
        "command": "sketch.create",
        "params": {"plane": FRONTP("y_fo"), "name": "FrontCutPath"},
    },
    {
        "command": "sketch.project",
        "params": {"refs": [{"face": [-32, -47.305, 0], "body": "FrontPanel"}]},
    },
    {"command": "sketch.finish", "params": {}},
    act(0),
]
S += [{"command": "parameters.delete", "params": {"name": n}} for n in ("pb_x0", "pb_x1", "pb_z0", "pb_z1")]
OUT["v7_stage9"] = S

# ---------- stage 10 (v7.1): shroud sides flush with the case sides ----------
# The outer shells loft from the full case width (x_on .. x_op) at the flange to a full-width section at the
# sleeve; top and bottom keep their tapers (the V-gap stays for the leads). The frame collars span the full width,
# so the flat sides run on into the frame. Positions are those of this design (MouthOuter1 at 98, FrameCollar at 92);
# suppress Thread* first. 10a makes the new section sketches and moves them before the lofts; timeline.edit needs
# sketch ids, so 10b holds "<id:Name>" placeholders: put in the ids 10a reports, then run 10b.
S = [act("Fan Duct")]
for i, (z0, z1, fz) in M.items():
    S += sk(f"MouthSide{i}", FRONTP("y_bo"), [rr(["x_on", z0], ["x_op", z1])])
    S += sk(
        f"SleeveSide{i}",
        FRONTP("y_sl"),
        [rr(["x_on", f"{fz} - sl / 2"], ["x_op", f"{fz} + sl / 2"])],
    )
S += [
    {
        "command": "timeline.reorder_many",
        "params": {
            "features": ["MouthSide1", "SleeveSide1", "MouthSide2", "SleeveSide2"],
            "position": 98,
        },
    },
    act("Frame"),
]
S += sk(
    "FrameCollarSide",
    FRONTP("y_gi"),
    [
        rr(
            ["x_on", f"{z} - (sl / 2 + clr + wall)"],
            ["x_op", f"{z} + (sl / 2 + clr + wall)"],
        )
        for z in ("fan_z1", "fan_z2")
    ],
)
S += [
    {
        "command": "timeline.reorder",
        "params": {"feature": "FrameCollarSide", "position": 92},
    },
    act(0),
]
OUT["v7_stage10a"] = S


def secs(i):
    return [
        {"sketch": f"<id:MouthSide{i}>", "profiles": {"type": "all"}},
        {"sketch": f"<id:SleeveSide{i}>", "profiles": {"type": "all"}},
    ]


OUT["v7_stage10b"] = [
    {
        "command": "timeline.edit",
        "params": {"feature": "Shroud1", "set": {"sections": secs(1)}},
    },
    {
        "command": "timeline.edit",
        "params": {"feature": "Shroud2", "set": {"sections": secs(2)}},
    },
    {
        "command": "timeline.edit",
        "params": {"feature": "Collars", "set": {"sketch": "<id:FrameCollarSide>"}},
    },
    {
        "command": "timeline.delete",
        "params": {
            "features": [
                "MouthOuter1",
                "SleeveOuter1",
                "MouthOuter2",
                "SleeveOuter2",
                "FrameCollar",
            ]
        },
    },
]


# ---------- stage 11 (v7.1): finishing touches ----------
# +X side panel to the front face (the acrylic front stops at its inner face), square acrylic corners,
# longer back: steeper shroud taper (duct_a 40) and the length slack behind the fans (fan_air derived).
# 11a makes the new outline sketches; move each before its old outline (timeline.reorder), point the plate
# extrude at it (timeline.edit takes the sketch id), delete the old outline; then 11b.
def rect(p0, p1):
    return {"command": "sketch.rectangle.two_point", "params": {"p0": p0, "p1": p1}}


S = [act("Front Panel")]
S += sk(
    "FrontOutlineSq",
    FRONTP("y_fo"),
    [rect(["x_on", "pz0"], ["in_xp - clr / 2", "pz1"])],
)
S += [act("Side Panel")]
S += sk("SideOutlineFull", SIDEP("x_op"), [rr(["y_fo", "pz0"], ["y_bi - clr / 2", "pz1"])])
S += [act("Acrylic Panel")]
S += sk(
    "AcrylicOutlineSq",
    SIDEP("x_on"),
    [rect(["y_fi + clr / 2", "pz0"], ["y_bi - clr / 2", "pz1"])],
)
S += [act(0)]
OUT["v7_stage11a"] = S
OUT["v7_stage11b"] = [
    # front panel position from the Penta edge; the case back follows case_l; the slack sits behind the fans
    CH("fr_gap", "0.5 mm"),
    CM("fr_gap", "gap Penta PCB front edge to the front panel"),
    CH("y_fo", "pen_y - fr_gap - t_acr"),
    CM("y_fo", "front panel outer face: fr_gap in front of the Penta PCB edge"),
    CH("y_case1", "y_case0 + case_l"),
    CM("y_case1", "case back face (base and lid), set by case_l"),
    CH("y_go", "y_case1 - rim"),
    CH("y_gi", "y_go - wall"),
    CH("fan_air", "y_gi - fan_y - fan_t"),
    CM("fan_air", "air gap between fan and back frame: the length slack (keep >= 3 mm)"),
    CH("duct_a", "40 deg"),
    CH("case_l", "162 mm"),
    {
        "command": "timeline.rename",
        "params": {"feature": "AcrylicOutlineSq", "name": "AcrylicCutPath"},
    },
    # the side panel plate is rebuilt from the new outline: set its print face again
    {
        "command": "body.print_face",
        "params": {"body": "SidePanel", "point": [35.03, 0, 50]},
    },
    {"command": "timeline.delete", "params": {"features": ["FrontCutPath"]}},
    act("Front Panel"),
    {
        "command": "sketch.create",
        "params": {"plane": FRONTP("y_fo"), "name": "FrontCutPath"},
    },
    {
        "command": "sketch.project",
        "params": {"refs": [{"face": [-32, -47.24, 0], "body": "FrontPanel"}]},
    },
    {"command": "sketch.finish", "params": {}},
    act(0),
]

# ---------- stage 12 (v7.1): open back, lid top inserts ----------
# Owner: keep the 45 deg shrouds and the 155 mm length; big windows in the back frame (between and above the
# fan collars, a slit under the lower one) and in the lid and base over and under the shrouds; M3 inserts in
# the lid top over the stand inserts (stacking, rack). Stands 12 mm so the base window grows; the corner inserts
# sit ins_in towards the middle in x and y so the lid ones clear the side and frame grooves. Suppress Thread*.
COL = "(sl / 2 + clr + wall)"
SLIT0 = "z_floor + 1 mm"
SLIT1 = f"fan_z1 - {COL} - wall"
S = [
    CH("duct_a", "45 deg"),
    CH("case_l", "155 mm"),
    CH("foot_s", "12 mm"),
    P("win_m", "6 mm", "margin of the big back windows (frame, lid, base)"),
    P(
        "ins_in",
        "2 mm",
        "corner inserts (stands, lid top): offset from the stand centre towards the middle in x and y",
    ),
    act("Frame"),
]
S += sk(
    "BackWindows",
    FRONTP("y_go"),
    [
        rr(
            ["x_on + win_m", f"fan_z2 + {COL} + wall"],
            ["x_op - win_m", "z_lid - win_m"],
        ),
        rr(
            ["x_on + win_m", f"fan_z1 + {COL} + wall"],
            ["x_op - win_m", f"fan_z2 - {COL} - wall"],
        ),
        # slit under the lower collar (low: its radius is capped at just under half its height)
        rr(
            ["x_on + win_m", SLIT0],
            ["x_op - win_m", SLIT1],
            f"min(r, ({SLIT1} - ({SLIT0})) / 2 - 0.1 mm)",
        ),
    ],
)
S += [ext("BackWindowsCut", "BackWindows", "2 * wall + 2 mm", "cut", "Frame", "symmetric")]
S += [act("Lid")]
# lid window: from 2 win_m behind the flange to the back stands (inserts above them)
S += sk(
    "LidWindow",
    XY,
    [rr(["x_on + win_m", "y_bo + 2 * win_m"], ["x_op - win_m", "y_case1 - foot_s"])],
    offset="z_lid",
)
S += [ext("LidWindowCut", "LidWindow", "2 * plate_t + 2 mm", "cut", "Lid", "symmetric")]
INS = {
    n: (
        f"{x} + foot_s / 2 {'+' if n[1] == 'L' else '-'} ins_in",
        f"{y} + foot_s / 2 {'+' if n[0] == 'F' else '-'} ins_in",
    )
    for n, (x, y) in corners.items()
}
for n, (x, y) in INS.items():
    S.append(
        cyl(
            f"LidInsert{n}",
            "cut",
            "Lid",
            [x, y, "z_lid + plate_t - l_insert"],
            "d_insert",
            "l_insert + 1 mm",
        )
    )
    S.append(
        {
            "command": "timeline.edit",
            "params": {
                "feature": f"StandInsert{n}",
                "set": {"base": [x, y, "z_ft - 1 mm"]},
            },
        }
    )
S += [act("Base")]
# base window: from just behind the flange groove to the back stands (wall clear of them)
S += sk(
    "BaseWindow",
    XY,
    [rr(["x_on + win_m", "y_bo + wall"], ["x_op - win_m", "y_case1 - foot_s - wall"])],
    offset="z_bb",
)
S += [ext("BaseWindowCut", "BaseWindow", "2 * base_t + 2 mm", "cut", "Base", "symmetric")]
S += [act(0)]
OUT["v7_stage12"] = S

# ---------- stage 13: own components, brass, hidden sketches ----------
# The cooling parts become one component each (they were bodies of one "Cooling" component, so the NVMe
# heatsinks moved with the Pi); the Molex plug rides on the Penta. All sketches hidden (their construction
# diagonals showed as orange lines).
COPPER = {
    "color": "#b87333",
    "pbr": {"metallic": 1.0, "roughness": 0.3, "dielectric_ior": 1.5},
}
BRASS = {
    "color": "#b5a642",
    "pbr": {"metallic": 1.0, "roughness": 0.35, "dielectric_ior": 1.5},
}
OUT["v7_stage13"] = [
    {
        "command": "component.from_bodies",
        "params": {"bodies": ["PiCooler", "NvmeHeatsink1", "NvmeHeatsink2"]},
    },
    {"command": "component.from_bodies", "params": {"bodies": ["MolexPlug"]}},
    # owner: every nut and hex standoff brass, as the rods
    {
        "command": "appearance.assign",
        "params": {"components": [f"Nut{k}{n}" for k in NUTS for n in RODS], **BRASS},
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": [f"L{i}" + (f" ({j})" if j > 1 else "") for i in range(5) for j in range(1, 5)],
            **BRASS,
        },
    },
    {
        "command": "browser.visibility",
        "params": {"folder": "sketches", "visible": False},
    },
]

# ---------- stage 14 (owner, 2026-12-10): fan harness, lead holes, cooler corner blocks, copper ----------
# The owner cuts the fan leads to measure and joins both onto one JST-SH plug for the Pi fan header: no
# splitter, no inline connectors, one heat-shrink splice. Each lead passes a closed round hole in its fan
# sleeve (threaded before crimping); the back frame has no lead notch. Each fan lead is two bodies, split at
# ZH under the duct hole: A (fan side) leaves with the fans and the duct in the exploded views, B (stack side)
# with the splice, the Pi lead and the plug. The Pi cooler gets solid corner blocks (merged pins, as the
# real cooler) with the standoff pocket and the rod hole. All three heatsinks copper.
# Designs that ran the old stage 13 first need v7_stage14_migrate (old exploded view, splitter component).
S = [
    {
        "command": "timeline.delete",
        "params": {
            "features": [
                "Fan1Lead",
                "Fan2Lead",
                "PiFanLead",
                "Fan1LeadPath",
                "Fan2LeadPath",
                "PiFanLeadPath",
                "SplitterBody",
                "LeadNotch1FanDuct",
                "LeadNotch2FanDuct",
                "LeadNotch1Frame",
                "LeadNotch2Frame",
            ]
        },
    },
    CH("sp_l", "16 mm"),
    CM(
        "sp_l",
        "heat-shrink splice length (y): both fan leads in at the back, the Pi lead out at the front",
    ),
    CH("sp_h", "2 * cab_d + 1 mm"),
    CM("sp_h", "heat-shrink splice diameter"),
    CH("sp_w", "sp_h"),
    CM("sp_w", "heat-shrink splice diameter (x)"),
    CH("pil_d", "2.5 mm"),
    CM("pil_d", "Pi fan lead diameter (four wires in heat shrink)"),
    P(
        "lh_d",
        "cab_d + 2 mm",
        "fan lead hole diameter in the fan sleeve (round, closed)",
    ),
    P("plug_w", "6 mm", "JST-SH 4-pin plug width (x)"),
    P("plug_h", "2.5 mm", "JST-SH plug height over the header (z)"),
    P("cb_m", "4 mm", "Pi cooler corner block: reach inboard of the rod axis"),
    act("Fan Duct"),
]
for i, (x, z) in NZ.items():
    S.append(cyl(f"LeadHole{i}", "cut", "FanDuct", [x, YB, z], "lh_d", NH))
S1N, S2N = "sp_x - cab_d / 2 - 0.1 mm", "sp_x + cab_d / 2 + 0.1 mm"
A1 = fan_lead(
    X1,
    "fan_z1 + fan / 2 - 1 mm",
    f"fan_z1 + fan / 2 + {NH} + 0.5 mm",
    H2,
    ZB,
    "lx2",
    S1N,
)
A2 = fan_lead(
    X2,
    "fan_z2 - fan / 2 + 1 mm",
    f"fan_z2 - fan / 2 - {NH} - 1.5 mm",
    H1,
    f"{ZB} + 1.5 mm",
    "lx1",
    S2N,
)
HARNESS = {
    "Fan1LeadA": ("cab_d", A1[:3]),
    "Fan1LeadB": ("cab_d", A1[3:]),
    "Fan2LeadA": ("cab_d", A2[:3]),
    "Fan2LeadB": ("cab_d", A2[3:]),
    # splice front -> in front of the HAT edge -> down into the plug on the Pi fan header
    "PiFanLead": (
        "pil_d",
        [
            (
                "cp",
                [
                    ["sp_x", "sp_y", "spz"],
                    ["sp_x", "hdr_y", "spz"],
                    ["hdr_x", "hdr_y", "spz"],
                    ["hdr_x", "hdr_y", "spz - 5 mm"],
                ],
            ),
            (
                "line",
                [
                    ["hdr_x", "hdr_y", "spz - 5 mm"],
                    ["hdr_x", "hdr_y", "hdr_z + plug_h"],
                ],
            ),
        ],
    ),
}
S += [act("Cabling")]
for name, (d, segs) in HARNESS.items():
    S += [
        {"command": "sketch.create", "params": {"plane": XY, "name": f"{name}Path"}},
        {"command": "sketch.options", "params": {"sketch_3d": True}},
    ]
    S += [{"command": CMD[k], "params": {"points": pts}} for k, pts in segs]
    S += [
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.pipe",
            "params": {
                "name": name,
                "path_sketch": f"{name}Path",
                "path": [f"w{i + 1}" for i in range(len(segs))],
                "diameter": d,
                "operation": "new",
                "body_name": name,
            },
        },
    ]
S += [
    {
        "command": "solid.cylinder",
        "params": {
            "name": "FanSplice",
            "operation": "new",
            "base": ["sp_x", "sp_y", "spz"],
            "diameter": "sp_h",
            "height": "sp_l",
            "axis": "Y",
            "body_name": "FanSplice",
        },
    },
    # plug on the header, in front of the cooler edge
    box(
        "FanPlugBody",
        "new",
        None,
        ["hdr_x - plug_w / 2", "hdr_y - 1.5 mm", "hdr_z"],
        "plug_w",
        "cool_y0 - 0.2 mm - (hdr_y - 1.5 mm)",
        "plug_h",
    ),
]
S[-1]["params"]["body_name"] = "FanPlug"
S += [
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["Fan1LeadA", "Fan1LeadB", "Fan2LeadA", "Fan2LeadB", "PiFanLead"],
            "color": "#1c1c1c",
            "pbr": {"metallic": 0.0, "roughness": 0.7, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["FanSplice"],
            "color": "#111111",
            "pbr": {"metallic": 0.0, "roughness": 0.35, "dielectric_ior": 1.5},
        },
    },
    {
        "command": "appearance.assign",
        "params": {
            "bodies": ["FanPlug"],
            "color": "#f2efe6",
            "pbr": {"metallic": 0.0, "roughness": 0.5, "dielectric_ior": 1.5},
        },
    },
]
# Pi cooler corner blocks: pins merged from the base plate up, then the standoff pocket, the rod hole and
# the GPIO slot again
CB = {
    "FL": ("cool_x0", "rod_xl + cb_m", "cool_y0", "rod_yf + cb_m"),
    "FR": ("rod_xr - cb_m", "cool_x1", "cool_y0", "rod_yf + cb_m"),
    "BL": ("cool_x0", "rod_xl + cb_m", "rod_yb - cb_m", "cool_y1"),
    "BR": ("rod_xr - cb_m", "cool_x1", "rod_yb - cb_m", "cool_y1"),
}
S += [act("PiCooler")]
for n, (x0, x1, y0, y1) in CB.items():
    S.append(
        box(
            f"CoolBlock{n}",
            "join",
            "PiCooler",
            [x0, y0, "cool_z0 + cool_ped"],
            f"({x1}) - ({x0})",
            f"({y1}) - ({y0})",
            "cool_zt - (cool_z0 + cool_ped)",
        )
    )
for n, (x, y) in RODS.items():
    S += [
        cyl(
            f"CoolBlockPocket{n}",
            "cut",
            "PiCooler",
            [x, y, "cool_top"],
            "cool_hole",
            "cool_zt - cool_top + 1 mm",
        ),
        cyl(
            f"CoolBlockRod{n}",
            "cut",
            "PiCooler",
            [x, y, "pi_top - 1 mm"],
            "d_rod",
            "cool_zt - pi_top + 2 mm",
        ),
    ]
S += [
    box(
        "CoolBlockGpioSlot",
        "cut",
        "PiCooler",
        ["gpio_x0", "gpio_y0", "pi_top - 1 mm"],
        "cool_x1 - gpio_x0 + 1 mm",
        "gpio_y1 - gpio_y0",
        "cool_zt - pi_top + 2 mm",
    ),
    act(0),
    {
        "command": "appearance.assign",
        "params": {"bodies": ["PiCooler", "NvmeHeatsink1", "NvmeHeatsink2"], **COPPER},
    },
    {
        "command": "component.from_bodies",
        "params": {
            "bodies": [
                "Fan1LeadA",
                "Fan2LeadA",
                "Fan1LeadB",
                "Fan2LeadB",
                "FanSplice",
                "PiFanLead",
                "FanPlug",
            ]
        },
    },
]
# full exploded view: the case parts and the stack spread along the rods from the Seeed NVMe board (fixed):
# NVMe sticks and their heatsinks down; L1, Pi 5, its cooler, L2, 52Pi HAT, L3, Penta with its SSDs and
# the Molex plug, L4 up. Fan leads A with the fans; the stack harness (leads B,
# splice, Pi lead, plug) with the 52Pi HAT, as it comes out in the real build (the leads span the rods in
# y, so nothing of it can leave sideways); the power pair (Cabling) out to +X. Rods and base-top nuts stay.
STACK = {
    "NvmeHeatsink1:1": -40,
    "NvmeHeatsink2:1": -40,
    "NVMe1:1": -20,
    "NVMe2:1": -20,
    "L1:1": 12,
    "Raspberry Pi 5:1": 24,
    "PiCooler:1": 40,
    "L2:1": 54,
    "52Pi Double FPC:1": 66,
    "L3:1": 78,
    "Radxa Penta:1": 94,
    "L4:1": 108,
    "MolexPlug:1": 94,
}
HARN_B = ["Fan1LeadB:1", "Fan2LeadB:1", "FanSplice:1", "PiFanLead:1", "FanPlug:1"]
# the +X side panel goes further out than in "Exploded", so the stack shows from the front left;
# the lid and its top nuts go higher (the Penta SSDs stand 70 mm tall and rise with the stack)
OWN = {
    "Side Panel:1": [130, 0, 0],
    "Lid:1": [0, 0, 140],
    "Cabling:1": [75, 0, 0],
    "Fan1LeadA:1": [0, 45, 0],
    "Fan2LeadA:1": [0, 45, 0],
}
OWN.update({f"NutLidTop{n}:1": [0, 0, 165] for n in RODS})
STACK.update({o: 66 for o in HARN_B})
FULL = [m for m in moves if m["occurrence"] not in OWN] + [mv(o, t) for o, t in OWN.items()]
S.append(
    {
        "command": "explode.create",
        "params": {
            "name": "ExplodedFull",
            "moves": FULL + [mv(o, [0, 0, z]) for o, z in STACK.items()],
        },
    }
)
S.append(
    {
        "command": "browser.visibility",
        "params": {"folder": "sketches", "visible": False},
    }
)
OUT["v7_stage14"] = S
# for designs built with the first stage 13 (splitter and Molex plug split off, old exploded view)
OUT["v7_stage14_migrate"] = [
    {"command": "explode.delete", "params": {"view": "ExplodedFull"}},
    {"command": "timeline.delete", "params": {"features": [1123]}},
]

# ---------- stage 15: square +X panel, threaded cooler corners ----------
# Owner (2026-12-11): the +X panel gets square corners as the acrylic ones (the plate fills the groove ends,
# no air leak at the corners). The Pi cooler corners are solid copper with M2.5 tapped holes, as on the
# real cooler: no standoff pocket, no nut. They rise to the 52Pi HAT underside, so the L3 stud screws into
# the copper from above and the Pi screws in from below; the L2 standoffs go. Outer corners round (cb_r).
COOL_C = {  # outer corner of each block, for the fillet pick (numbers: the pick follows the edge)
    "FL": (-26.7, -22.9),
    "FR": (28.312, -22.9),
    "BL": (-26.7, 42.8),
    "BR": (28.312, 42.8),
}
S = [
    P("hat_t", "1.2 mm", "52Pi HAT PCB thickness"),
    P(
        "hat_b",
        "hat_z - hat_t - 0.01 mm",
        "top of the cooler corner blocks: 0.01 mm under the 52Pi HAT (its STEP sits 0.0003 mm below hat_z - hat_t)",
    ),
    P(
        "pl_y",
        "(hdr_y - 1.5 mm + cool_y0 - 0.2 mm) / 2",
        "Pi fan lead: y over the plug centre, clear of the cooler front",
    ),
    P("cb_r", "2.5 mm", "Pi cooler corner blocks: outer corner radius (plan view; 2.7 max)"),
    {
        "command": "timeline.delete",
        "params": {"features": [f"CoolBlockPocket{n}" for n in RODS] + [f"CoolBlockRod{n}" for n in RODS]},
    },
]
for n, (x0, x1, y0, y1) in CB.items():
    S.append(
        {
            "command": "timeline.edit",
            "params": {
                "feature": f"CoolBlock{n}",
                "set": {"height": "hat_b - (cool_z0 + cool_ped)"},
            },
        }
    )
S += [
    {
        "command": "timeline.edit",
        "params": {
            "feature": "CoolBlockGpioSlot",
            "set": {"height": "hat_b - pi_top + 2 mm"},
        },
    },
    act("PiCooler"),
    {
        "command": "solid.fillet",
        "params": {
            "name": "CoolBlockCorners",
            "edges": [[x, y, 0] for x, y in COOL_C.values()],
            "radius": "cb_r",
        },
    },
]
# under the blocks the corner is the round pillar (boss_d) down to the Pi: refill its old rod hole, so the
# thread runs the full height (solid copper down to the PCB, as on the real cooler; a square block would hit
# the Pi USB-C, PoE and fan headers)
for n, (x, y) in RODS.items():
    S.append(
        cyl(
            f"CoolPillarFill{n}",
            "join",
            "PiCooler",
            [x, y, "pi_top"],
            "boss_d",
            "cool_z0 + cool_ped - pi_top",
        )
    )
for n, (x, y) in RODS.items():
    S.append(
        {
            "command": "solid.hole",
            "params": {
                "name": f"CoolThread{n}",
                "position": [x, y, "hat_b"],
                "thread": "M2.5",
                "thread_class": "6H",
                "modeled": True,
                "targets": ["PiCooler"],
            },
        }
    )
# the Pi lead came down at hdr_y and grazed the cooler front (0.2 mm): redraw its path over the plug centre.
# Path points held by expressions cannot be edited, so the wires go (w1, w2) and come back as w3, w4.
S += [
    act(0),
    {"command": "sketch.edit", "params": {"sketch": "PiFanLeadPath"}},
    {"command": "sketch.delete", "params": {"entities": ["w1", "w2"]}},
    {
        "command": "sketch.spline3d.control_point",
        "params": {
            "points": [
                ["sp_x", "sp_y", "spz"],
                ["sp_x", "pl_y", "spz"],
                ["hdr_x", "pl_y", "spz"],
                ["hdr_x", "pl_y", "spz - 5 mm"],
            ]
        },
    },
    {
        "command": "sketch.line3d",
        "params": {"points": [["hdr_x", "pl_y", "spz - 5 mm"], ["hdr_x", "pl_y", "hdr_z + plug_h"]]},
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "timeline.edit",
        "params": {"feature": "PiFanLead", "set": {"path": ["w3", "w4"]}},
    },
    {"command": "component.delete", "params": {"component": "L2"}},
    act("Side Panel"),
]
S += sk("SideOutlineSq", SIDEP("x_op"), [rect(["y_fo", "pz0"], ["y_bi - clr / 2", "pz1"])])
S += [act(0)]
OUT["v7_stage15a"] = S
# 15b: placeholders "<id:Name>" (feature id) and "<pos:Name>" (timeline index), resolved by the runner
S = [
    {
        "command": "timeline.reorder",
        "params": {"feature": "SideOutlineSq", "position": "<pos:SideOutlineFull>"},
    },
    {
        "command": "timeline.edit",
        "params": {"feature": "SidePlate", "set": {"sketch": "<id:SideOutlineSq>"}},
    },
    {"command": "timeline.delete", "params": {"features": ["SideOutlineFull"]}},
    {
        "command": "body.print_face",
        "params": {"body": "SidePanel", "point": [35.03, 0, 50]},
    },
    {"command": "explode.delete", "params": {"view": "ExplodedFull"}},
    {
        "command": "explode.create",
        "params": {
            "name": "ExplodedFull",
            "moves": FULL + [mv(o, [0, 0, z]) for o, z in STACK.items() if o != "L2:1"],
        },
    },
    {
        "command": "browser.visibility",
        "params": {"folder": "sketches", "visible": False},
    },
]
OUT["v7_stage15b"] = S

ORDER = [
    "v7_stage0",
    *[f"v7_stage{k}" for k in ("3", "4", "5", "6", "6b", "7", "8", "8b", "9")],
    *[f"v7_stage{k}" for k in ("10a", "10b", "11a", "11b", "12", "13", "14", "15a", "15b")],
]
