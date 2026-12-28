"""v9 stages (owner, 2026-12-28): the case goes together by hand. Each stage is a function of the open session.

- power: two spring strips in the base pocket click over the edges of the ZY12PDN. The clips of the
  12 V pair get a slit: the wires snap in.
- module: four snap arms on the back frame click into the fan duct. Eight posts press the fans on their
  rubber pads, so duct, fans and frame are one unit without screws.
- grooves: chamfers at the groove mouths, crush ribs against the panels, small chamfers at the first layer.
- nuts: hex pockets under the base hold the nuts of the legs.

Every overhang is 45 degrees or a short bridge in the print direction of its part: no supports.
"""

from __future__ import annotations

from .. import fit
from ..session import Session
from .v7 import CM, FRONTP, RODS, SIDEP, XY, P, act, box, comp, cyl, ext, rr, sk
from .v8 import BRASS, QUIET, looks, suppress, swap, threads


def line(points: list) -> dict:
    return {"command": "sketch.line", "params": {"points": points, "closed": True}}


# ---------- click-in power board ----------
def power(s: Session) -> None:
    s.run(
        [
            P("ps_t", "1.6 mm", "power board snap: thickness of the spring strip"),
            P("ps_g", "1 mm", "power board snap: free gap behind and in front of the strip"),
            P("ps_h", "0.7 mm", "power board snap: hook over the board edge"),
            P("ps_y0", "-37 mm", "power board snap: free end of the strip (y), clear of the button"),
            P("ps_l", "15 mm", "power board snap: free length of the strip"),
            P("ps_z", "pd_zb + pd_t + 0.2 mm", "power board snap: underside of the hook"),
            act("Base"),
        ],
        **QUIET,
    )
    for side, wall, d in (("N", "pd_x - clr", "-"), ("P", "pd_x + pd_w + clr", "+")):
        far = f"{wall} {d} ps_t"
        slot = f"{far} - ps_g" if d == "-" else wall
        reach = f"{wall} {'+' if d == '-' else '-'} (clr + ps_h)"
        s.run(
            [
                # a slot through the base, then the strip back in, fixed at its rear end only
                box(
                    f"PdSlot{side}",
                    "cut",
                    "Base",
                    [slot, "ps_y0 - ps_g", "z_bb - 1 mm"],
                    "ps_t + ps_g",
                    "ps_l + ps_g",
                    "base_t + 2 mm",
                ),
                box(
                    f"PdStrip{side}",
                    "join",
                    "Base",
                    [far if d == "-" else wall, "ps_y0", "pd_zb"],
                    "ps_t",
                    "ps_l + 0.01 mm",
                    "z_floor - pd_zb",
                ),
                *sk(
                    f"PdHook{side}Profile",
                    FRONTP("ps_y0"),
                    [
                        line(
                            [
                                [f"{wall} {d} 0.2 mm", "ps_z"],
                                [reach, "ps_z"],
                                [reach, "ps_z + 0.4 mm"],
                                [wall, "ps_z + 0.4 mm + 1.5 * (clr + ps_h)"],
                                [f"{wall} {d} 0.2 mm", "ps_z + 0.4 mm + 1.5 * (clr + ps_h)"],
                            ]
                        )
                    ],
                ),
                ext(f"PdHook{side}", f"PdHook{side}Profile", "2.5 mm", "join", "Base", "negative"),
            ],
            **QUIET,
        )
    # the clips of the 12 V pair were closed tunnels: a slit narrower than a wire lets the wires snap in
    s.run(
        [
            P("clip_s", "1.7 mm", "cable clip: slit (the wire is pw_d, 2.2 mm)"),
            act("Side Panel"),
            *[
                box(f"Clip{n}Slit", "cut", "SidePanel",
                    ["in_xp - (pw_d + clr) - clip_t - 1 mm", "pwy - clip_s / 2", f"{z} - clip_l / 2 - 1 mm"],
                    "clip_t + 1.2 mm", "clip_s", "clip_l + 2 mm")
                for n, z in (("PwA", "z_floor + 16 mm"), ("PwB", "z_split - 12 mm"))
            ],
            act(0),
        ],
        **QUIET,
    )  # fmt: skip


# ---------- click-on back frame ----------
ARMS = {  # corner: fan axis, direction away from the case middle, arm centre x
    "BL": ("fan_z1", "-", "fan_x - sn_x"),
    "BR": ("fan_z1", "-", "fan_x + sn_x"),
    "TL": ("fan_z2", "+", "fan_x - sn_x"),
    "TR": ("fan_z2", "+", "fan_x + sn_x"),
}


def module(s: Session) -> None:
    s.run(
        [
            P("sn_x", "26 mm", "frame snap: arm centre from the fan axis (x)"),
            P("sn_w", "10 mm", "frame snap: arm width"),
            P("sn_t", "1.6 mm", "frame snap: arm thickness"),
            P("sn_l", "14 mm", "frame snap: collar face to the middle of the hook"),
            P("sn_h", "1 mm", "frame snap: hook height (45 deg on both sides: pull hard to open)"),
            P("fp_s", "5.2 mm", "fan post: side (square)"),
            P("fp_c", "16.8 mm", "fan post: centre from the fan axis (x and z)"),
            P("fp_p", "0.2 mm", "fan post: pressure on the rubber pads of the fan"),
            P("y_pad", "fan_y + fan_t + 0.64 mm", "back face of the rubber pads of the fans"),
            P("g_l2", "27 mm", "fan grille: length of the outer slots (the fan bore is round)"),
        ],
        **QUIET,
    )
    # grille: the outer slots end inside the fan bore, so the posts stand on solid plate
    slots = [
        rr([f"g_xs + {i} * slot_p", f"{z} - {n} / 2"], [f"g_xs + {i} * slot_p + slot_w", f"{z} + {n} / 2"])
        for z in ("fan_z1", "fan_z2")
        for i, n in enumerate(("g_l2", "g_l", "g_l", "g_l", "g_l2"))
    ]
    s.call("timeline.delete", {"features": ["FanGuards"]})
    swap(s, "Frame", "GuardSlot", FRONTP("y_go"), slots, "GuardSlotCut", lambda i: {"sketch": i})
    s.call("timeline.delete", {"features": ["GuardSlot"]})
    s.run([CM("g_nx", "fan grille slots per fan (GuardSlotSq draws five)"), act("Frame")], **QUIET)
    posts = [
        box(f"FanPost{i}{a}{b}", "join", "Frame",
            [f"fan_x {a} fp_c - fp_s / 2", "y_pad - fp_p", f"fan_z{i} {b} fp_c - fp_s / 2"],
            "fp_s", "y_gi - y_pad + fp_p + 0.01 mm", "fp_s")
        for i in (1, 2) for a in "-+" for b in "-+"
    ]  # fmt: skip
    s.run(posts, **QUIET)
    for n, (z, d, x) in ARMS.items():
        inner = f"{z} {d} (sl / 2 + clr)"
        outer = f"{z} {d} (sl / 2 + clr + sn_t)"
        hook = f"{z} {d} (sl / 2 + clr - sn_h)"
        profile = [
            ["y_sl + 0.5 mm", inner],
            ["y_sl - sn_l + 0.2 mm + sn_h", inner],
            ["y_sl - sn_l + 0.2 mm", hook],
            ["y_sl - sn_l - 0.2 mm", hook],
            ["y_sl - sn_l - 0.2 mm - sn_h - 0.4 mm", f"{inner} {d} 0.4 mm"],
            ["y_sl - sn_l - 0.2 mm - sn_h - 0.4 mm", outer],
            ["y_sl - 2 mm", outer],
            ["y_sl", f"{outer} {d} 0.8 mm"],  # thicker root
            ["y_sl + 0.5 mm", f"{outer} {d} 0.8 mm"],
        ]
        s.run(
            [
                *sk(f"Snap{n}Profile", SIDEP(f"{x} - sn_w / 2"), [line(profile)]),
                ext(f"Snap{n}", f"Snap{n}Profile", "sn_w", "join", "Frame"),
            ],
            **QUIET,
        )
    s.run([act("Fan Duct")], **QUIET)
    for n, (z, d, x) in ARMS.items():
        floor = f"{z} {d} sl / 2"
        pit = f"{z} {d} (sl / 2 - sn_h)"
        far = f"{z} {d} (sl / 2 + 8 mm)"
        # channel for the arm, with a notch for the hook. The rear face of the notch holds the hook
        # 0.15 mm out of its free position: the spring pulls the frame on
        profile = [
            ["y_sl + 1 mm", floor],
            ["y_sl - sn_l - 0.25 mm + sn_h", floor],
            ["y_sl - sn_l - 0.25 mm", pit],
            ["y_sl - sn_l - 1 mm", pit],
            ["y_sl - sn_l - 1 mm - sn_h", floor],
            ["y_sl - sn_l - 2.4 mm - sn_h", floor],
            ["y_sl - sn_l - 2.4 mm - sn_h", far],
            ["y_sl + 1 mm", far],
        ]
        s.run(
            [
                *sk(f"Catch{n}Profile", SIDEP(f"{x} - sn_w / 2 - clr"), [line(profile)]),
                ext(f"Catch{n}", f"Catch{n}Profile", "sn_w + 2 * clr", "cut", "FanDuct"),
            ],
            **QUIET,
        )
    s.call("component.activate", {"component": 0})


# ---------- easy-fit grooves ----------
GROOVES = {  # corner, length (x), width (y): the grooves of v7
    "Front": (["x_on - clr / 2", "y_fo - clr / 2"], "x_op - x_on + clr", "t_acr + clr"),
    "Flange": (["x_on - clr / 2", "y_bi - clr / 2"], "x_op - x_on + clr", "wall + clr"),
    "Frame": (["x_on - clr / 2", "y_gi - clr / 2"], "x_op - x_on + clr", "wall + clr"),
    "SideN": (["x_on - clr / 2", "y_fo - clr / 2"], "t_acr + clr", "y_bo - y_fo + clr"),
    "SideP": (["x_op - wall - clr / 2", "y_fo - clr / 2"], "wall + clr", "y_bo - y_fo + clr"),
}
RIBS = {  # crush ribs on the inner groove walls of the base: centre of the round
    "FrontL": ("-20 mm", "y_fi + clr / 2 + rib_d / 2 - rib_h"),
    "FrontR": ("22 mm", "y_fi + clr / 2 + rib_d / 2 - rib_h"),
    "SideNF": ("-in_xn + clr / 2 + rib_d / 2 - rib_h", "-30 mm"),
    "SideNB": ("-in_xn + clr / 2 + rib_d / 2 - rib_h", "30 mm"),
    "SidePF": ("in_xp - clr / 2 - rib_d / 2 + rib_h", "-30 mm"),
    "SidePB": ("in_xp - clr / 2 - rib_d / 2 + rib_h", "30 mm"),
}


def edges(s: Session, name: str, body: str, points: list) -> None:
    """a chamfer against elephant foot; the points are parameter expressions"""
    v = {p["name"]: p["value"] for p in s.call("parameters.list", {})["parameters"]}
    at = [[v[c] if isinstance(c, str) else c for c in p] for p in points]
    s.call("solid.chamfer", {"name": name, "body": body, "edges": at, "distance": "ef_c"})


def grooves(s: Session) -> None:
    s.run(
        [
            P("gr_c", "0.6 mm", "groove mouth chamfer (45 deg): the walls find their groove"),
            P("rib_h", "0.3 mm", "crush rib: height over the groove wall (clr / 2 goes into the panel)"),
            P("rib_d", "1.6 mm", "crush rib: diameter of the round"),
            P("ef_c", "0.4 mm", "chamfer at the first layer (elephant foot)"),
        ],
        **QUIET,
    )
    for body, z, down in (("Base", "z_floor", True), ("Lid", "z_lid", False)):
        s.run([act(body)], **QUIET)
        for n, ((x, y), w, d) in GROOVES.items():
            outline = {
                "command": "sketch.rectangle.two_point",
                "params": {
                    "p0": [f"{x} - gr_c", f"{y} - gr_c"],
                    "p1": [f"{x} + {w} + gr_c", f"{y} + {d} + gr_c"],
                },
            }
            cut = ext(f"{body}Mouth{n}", f"{body}Mouth{n}Outline", "gr_c", "cut", body,
                      "negative" if down else None)  # fmt: skip
            cut["params"]["taper"] = "-45 deg"
            s.run([*sk(f"{body}Mouth{n}Outline", XY, [outline], offset=z), cut], **QUIET)
    ribs = [
        cyl(f"Rib{n}", "join", "Base", [x, y, "z_floor - groove_d - 0.1 mm"], "rib_d", "groove_d - gr_c")
        for n, (x, y) in RIBS.items()
    ]
    s.run([act("Base"), *ribs, act(0)], **QUIET)
    s.run([P("z_top", "z_lid + plate_t", "lid top face")], **QUIET)
    edges(s, "BaseEdge", "Base", [[0, "y_case0", "z_floor"]])
    edges(s, "LidEdge", "Lid", [[0, "y_case0", "z_top"]])
    edges(s, "FrameEdge", "Frame", [[0, "y_go", "pz0"], [0, "y_go", "pz1"]])
    edges(s, "SideEdge", "SidePanel", [["x_op", 0, "pz0"], ["x_op", 0, "pz1"]])
    edges(s, "DuctEdge", "FanDuct", [[0, "y_bi", "pz0"], [0, "y_bi", "pz1"]])


# ---------- captive nuts ----------
def nuts(s: Session) -> None:
    s.run([P("nut_c", "0.1 mm", "hex pocket: gap round the nut (per side)"), act("Base")], **QUIET)
    pockets = [
        {
            "command": "sketch.polygon.circumscribed",
            "params": {"center": [x, y], "radius": "nut_af / 2 + nut_c", "sides": 6, "angle": 30},
        }
        for x, y in RODS.values()
    ]
    s.call("timeline.delete", {"features": [f"BaseRodCb{n}" for n in RODS]})
    s.run(
        [
            *sk("NutPockets", XY, pockets, offset="z_bb"),
            ext("NutPocketsCut", "NutPockets", "nut_h + 0.5 mm", "cut", "Base"),
            act(0),
        ],
        **QUIET,
    )


# ---------- helper bodies ----------
def helpers(s: Session) -> None:
    """hidden parts for the pictures (plain rods) and the print (fit test). They are in the design
    because a new feature in a session opened from a cached copy loses the moves of bodies"""
    for kind, z, length in (("Arm", "arm_z0", "arm_len"), ("Leg", "leg_z0", "leg_len")):
        s.run(comp(f"Smooth {kind}s", 0), **QUIET)
        for r, (x, y) in RODS.items():
            rod = {"base": [x, y, z], "diameter": "rod_d", "height": length, "axis": "Z"}
            s.call("solid.cylinder", {"operation": "new", "body_name": f"Smooth{kind}{r}", **rod})
            s.call("appearance.assign", {"bodies": [f"Smooth{kind}{r}"], "color": BRASS, "pbr": None})
    fit.make(s)
    hidden = [*(f"Smooth{k}{r}" for k in ("Arm", "Leg") for r in RODS), *fit.BODIES]
    s.call("browser.visibility", {"items": hidden, "visible": False})


def all_stages(s: Session, log=print) -> None:
    names = threads(s)
    suppress(s, names, True)
    for text, stage in (
        ("click-in power board and wires", power),
        ("click-on back frame", module),
        ("easy-fit grooves", grooves),
        ("captive nuts", nuts),
        ("hidden helper parts", helpers),
    ):
        log(f"  {text}")
        stage(s)
    s.call("browser.visibility", {"folder": "sketches", "visible": False})
    log("  threads on (about 3 min)")
    suppress(s, names, False)
    looks(s)
