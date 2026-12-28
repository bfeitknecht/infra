"""Engineering drawings of the case parts (ISO A3, third angle, mm), built in a live session.

One drawing, "rbpi-case": assembly, exploded view with parts list, section, one sheet per part.
Views and dimensions are associative: they follow the model, so a parameter change and a re-run
give new numbers. Picks come from the live topology (a face by its place, an arc or a circle by
its length), never fixed points. Material and mass come from the model (stages/v8.py, DATA).
Exports: drawings/rbpi-case.pdf (all sheets, vector) and one PNG per sheet for the docs.
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

from .session import Session, SolidCraftError

A3 = {"standard": "a3"}
QUARTER = math.pi / 2
FULL = 2 * math.pi
TOLERANCES = "Unless stated: linear ±0.2 mm, angles ±0.5°. Break sharp edges 0.2 mm."
LINE = 1.68  # line pitch of a note, in cap heights

# body -> its occurrences from the top
PARTS = {
    "Base": ("Enclosure:1", "Base:1"),
    "Lid": ("Enclosure:1", "Lid:1"),
    "SidePanel": ("Enclosure:1", "Side Panel:1"),
    "Frame": ("Enclosure:1", "Frame:1"),
    "FanDuct": ("Enclosure:1", "Fan Duct:1"),
    "AcrylicPanel": ("Enclosure:1", "Acrylic Panel:1"),
    "FrontPanel": ("Enclosure:1", "Front Panel:1"),
    "PiCooler": ("PiCooler:1",),
}


class Drawing:
    def __init__(self, s: Session, log=print):
        self.s, self.log = s, log
        ps = s.call("parameters.list", {})
        ps = ps.get("parameters", ps) if isinstance(ps, dict) else ps
        self.p = {p["name"]: p["value"] for p in ps}
        comps = s.call("component.list", {"compact": True})["components"]
        self.comp = {c["name"]: c["id"] for c in comps}
        self.occ = {o["name"]: o["id"] for c in comps for o in c.get("occurrences", [])}
        self.topo: dict[str, list[dict]] = {}
        self.faces: dict[str, list[dict]] = {}

    # ---------- model lookups ----------
    def path(self, *names: str) -> list[int]:
        return [self.occ[n] for n in names]

    def edges(self, body: str, length: float, tol: float = 0.02) -> list[dict]:
        """edges of a body whose length is `length` (an arc of a radius: r * angle)"""
        if body not in self.topo:
            self.topo[body] = self.s.tool("body_topology", {"body": body, "edges": {"min_length": 0}})[
                "edges"
            ]
        return [e for e in self.topo[body] if abs(e["length"] - length) < tol]

    def arc(self, body: str, r: float, pick, angle: float = QUARTER) -> list[float]:
        """midpoint of the arc edge of radius r (a quarter turn by default) that `pick` likes best"""
        cands = self.edges(body, r * angle)
        if not cands:
            raise LookupError(f"{body}: no arc r={r}")
        return min(cands, key=pick)["mid"]

    def flat(self, body: str) -> list[dict]:
        """the flat faces of a body"""
        if body not in self.faces:
            r = self.s.tool("body_topology", {"body": body, "faces": "all"})
            self.faces[body] = [f for f in r["faces"] if f["surface_type"] == "plane"]
        return self.faces[body]

    def across(self, body: str, axis: int, at, solid: bool = False, tol: float = 6.0) -> tuple:
        """the two flat faces on both sides of the point `at` along an axis: the sides of the opening
        there, or (solid) of the wall there. `tol`: how far a face centre may lie off the point"""
        found = {}
        for f in self.flat(body):
            n, c = f["plane_normal"], f["centroid"]
            if abs(n[axis]) < 0.999 or any(abs(c[i] - at[i]) > tol for i in range(3) if i != axis):
                continue
            d = c[axis] - at[axis]
            side = 1 if d > 0 else -1
            if (n[axis] * side > 0) == solid and (side not in found or abs(d) < found[side][0]):
                found[side] = (abs(d), f["point"])
        if len(found) < 2:
            raise LookupError(f"{body}: no pair of faces across axis {axis} at {at}")
        return found[-1][1], found[1][1]

    # ---------- drawing commands ----------
    def sheet(
        self, name: str, comp: str | None, doc: str, number: str, material: str = "", first: bool = False
    ) -> str:
        over = {
            "title": name,
            "identification_number": number,
            "document_type": doc,
            "document_status": "Released",
            "date_of_issue": date.today().isoformat(),
            "general_tolerances": TOLERANCES,
        }
        if material:
            over["material"] = material
        if comp is None:
            over["mass"] = "—"
        params = {"name": name, "size": A3, "orientation": "landscape", "title_block_overrides": over}
        if comp:
            params["documents"] = {"source": self.source, "component": self.comp[comp]}
        if first:
            self.s.call("drawing.sheet.set", {"sheet": self.first, **params})
            return self.first
        return self.s.call("drawing.sheet.add", params)["sheet"]

    def view(self, sheet: str, view, at, path=None, scale="1:1", style="visible") -> str:
        p = {
            "sheet": sheet,
            "view": view,
            "scale": scale,
            "position_mm": at,
            "visual_style": style,
        }
        if path:
            p["source"] = {"occurrences": [path]}
        return self.s.call("drawing.view.base", p)["view"]

    def proj(self, parent: str, side: str, at=None) -> str:
        p = {"parent": parent, "side": side}
        if at:
            p["place"] = {"at": at}
        return self.s.call("drawing.view.projected", p)["view"]

    def dim(self, view: str, kind: dict, **opt) -> str | None:
        opt.setdefault("decimals", 1)  # the general tolerance is 0.2 mm
        try:
            return self.s.call("drawing.dimension.add", {"view": view, "kind": kind, **opt})["dimension"]
        except SolidCraftError as e:  # a pick the view cannot measure: report it, keep the sheet
            self.log(f"    dimension skipped: {str(e)[-400:]}")
            return None

    def overall(self, view: str, body: str, path, direction: str, **opt):
        return self.dim(view, {"overall": {"body": body, "path": path, "direction": direction}}, **opt)

    def between(self, view: str, path, a, b, direction: str, **opt):
        """distance between two flat faces the view sees edge-on"""
        kind = {"a": {"point": a, "path": path}, "b": {"point": b, "path": path}, "direction": direction}
        return self.dim(view, {"faces": kind}, **opt)

    def opening(self, view: str, body: str, path, axis: int, at, direction: str, solid=False, tol=6.0, **opt):
        try:
            a, b = self.across(body, axis, at, solid, tol)
        except LookupError as e:
            self.log(f"    {e}")
            return None
        return self.between(view, path, a, b, direction, **opt)

    def section(self, parent: str, points, arrows: str, at) -> str:
        line = {"kind": "full", "points": points, "arrows": arrows}
        p = {"parent": parent, "line": line, "place": {"at": at}}
        return self.s.call("drawing.view.section", p)["view"]

    def radial(self, view: str, point, path, n: int = 1, diameter=False, **opt):
        k = {"radial": {"edge": {"point": point, "path": path}}}
        if diameter:
            k["radial"]["diameter"] = True
        if n > 1:
            opt["override_text"] = f"{n}× {{value}}"
        return self.dim(view, k, **opt)

    def note(self, anchor: dict, at, text: str, cap=3.5, align="left"):
        if "sheet" in anchor:  # `at` is the top left corner; the command wants the middle of the block
            at = [at[0], at[1] - text.count("\n") * cap * LINE / 2]
        return self.s.call(
            "drawing.note.add",
            {"anchor": anchor, "at": at, "content": text, "cap_mm": cap, "align": align},
        )

    # ---------- the sheets ----------
    def build(self) -> None:
        s = self.s
        for d in s.call("drawing.list", {})["drawings"]:
            if d["name"] == "rbpi-case":
                s.call("drawing.delete", {"drawing": d["id"]})
        d = s.call("drawing.create", {"name": "rbpi-case", "template": "iso-a3-part"})
        self.source = d["sources"][0]["id"]
        self.first = d["sheets"][0]["id"]
        s.call(
            "drawing.properties.set",
            {
                "values": {
                    "project": "rbpi case",
                    "part_number": "RBPI-CASE",
                    "description": "Raspberry Pi 5 NAS case, v9",
                }
            },
        )
        for f in (
            self.assembly,
            self.exploded,
            self.section_sheet,
            self.base,
            self.lid,
            self.side_panel,
            self.frame,
            self.duct,
            self.acrylic,
            self.cooler,
        ):
            self.log(f"  sheet: {f.__name__}")
            f()

    def assembly(self):
        sh = self.sheet(
            "Assembly", "Enclosure", "Assembly drawing", "RBPI-00", "PETG, PMMA, brass", first=True
        )
        v = self.s.call("drawing.view.standard", {"sheet": sh, "view": "front", "scale": "1:2"})
        front, right = v["view"], v["right"]
        base = self.path(*PARTS["Base"])
        self.overall(front, "Base", base, "horizontal", line_through_mm=[58, 18])
        self.overall(right, "Base", base, "horizontal", line_through_mm=[176, 18])
        # whole height: foot underside to lid top (two faces the right view sees edge-on)
        p = self.p
        lid = self.path(*PARTS["Lid"])
        foot = min(self.flat("Base"), key=lambda f: f["centroid"][2])["point"]
        self.dim(
            right,
            {
                "faces": {
                    "a": {"point": [0, 30, p["z_lid"] + p["plate_t"]], "path": lid},
                    "b": {"point": foot, "path": base},
                    "direction": "vertical",
                }
            },
        )
        self.note(
            {"sheet": sh},
            [228, 280],
            "RBPI NAS CASE\n"
            "Raspberry Pi 5, 52Pi B12, Seeed dual M.2, Radxa Penta SATA.\n"
            '2 NVMe sticks, 4 drives 2.5", 2 fans Noctua NF-A4x20.\n'
            "\n"
            "1. The four M2.5 rods clamp the base and the lid.\n"
            "2. All walls slide into 2 mm grooves in the base and the lid.\n"
            f"3. Fit clearance {p['clr']:.1f} mm on each side of a groove.\n"
            "4. All walls have square corners: they fill the grooves, no air leaks.\n"
            f"5. Radius of every other corner: R{p['r']:.1f}.\n"
            "6. Print: PETG, 0.2 mm layers, 4 walls, no supports.\n"
            "7. Laser: 3 mm clear acrylic (DXF files in export/).\n"
            "\n"
            "Assembly steps: rbpi-assembly.pdf. Wiring: docs/CASE.md.",
            cap=3,
        )

    def exploded(self):
        sh = self.sheet("Exploded view", "Enclosure", "Assembly drawing", "RBPI-00", "PETG, PMMA, brass")
        params = {
            "sheet": sh,
            "view": "iso",
            "scale": "1:2",
            "position_mm": [118, 150],
            "visual_style": "visible",
            "exploded": "ExplodedFull",
        }
        v = self.s.call("drawing.view.base", params)["view"]
        table = {"list": {"component": self.comp["Enclosure"], "mass": {"unit": "g", "decimals": 0}}}
        self.s.call("drawing.table.add", {"sheet": sh, "kind": "parts_list", "set": table})
        p = self.p
        top, mid = p["z_lid"] + p["plate_t"], p["z_split"]
        for body, near, at in (  # body, a point near the edge it names, balloon from the view centre
            ("Lid", [p["x_op"], 20, top], [40, 108]),
            ("AcrylicPanel", [p["x_on"], 0, p["pz1"]], [-92, 48]),
            ("FrontPanel", [0, p["y_fo"], p["pz0"]], [-88, -70]),
            ("SidePanel", [p["x_op"], -45, p["pz0"]], [52, -106]),
            ("Base", [p["x_on"] + 20, p["y_case0"], p["z_floor"]], [-75, -115]),
            ("FanDuct", [0, p["y_bi"], p["pz1"]], [62, 84]),
            ("Frame", [p["x_op"], p["y_go"], mid], [100, 40]),
        ):
            path = self.path(*PARTS[body])
            self.edges(body, 0)
            e = min((e for e in self.topo[body] if e["length"] > 20), key=lambda e: dist(e, near))
            edge = {"body": body, "index": e["index"], "path": path}
            try:
                self.s.call("drawing.balloon.add", {"view": v, "edge": edge, "at": at})
            except SolidCraftError as err:
                self.log(f"    balloon {body}: {str(err)[-300:]}")
        self.note(
            {"sheet": sh},
            [250, 220],
            "Stack from the bottom (bought parts):\n"
            "NVMe heatsinks with pads, 2 NVMe sticks, Seeed dual M.2 HAT,\n"
            "Raspberry Pi 5, copper cooler, 52Pi B12, Radxa Penta SATA HAT,\n"
            '4 drives 2.5". Brass standoffs M2.5 between the boards.\n'
            "\n"
            "Order: build the stack on the rods, put its legs through the base,\n"
            "click duct, fans and frame together, lower them into the grooves,\n"
            "then the side panels and the front. Lid on, four nuts.\n"
            "\n"
            "Masses are for solid parts. Low infill makes the printed parts lighter.",
            cap=3,
        )

    def section_sheet(self):
        p = self.p
        sh = self.sheet("Section", "Enclosure", "Assembly drawing", "RBPI-00", "PETG, PMMA, brass")
        path = self.path("Enclosure:1")
        front = self.view(sh, "front", [62, 180], path, "1:1", "visible")
        x = p["fan_x"]
        cut = [[x, p["z_ft"] - 4], [x, p["z_lid"] + p["plate_t"] + 4]]
        sec = self.section(front, cut, "left", [205, 180])
        duct, frame = self.path(*PARTS["FanDuct"]), self.path(*PARTS["Frame"])
        self.overall(sec, "FanDuct", duct, "horizontal")
        self.overall(sec, "Frame", frame, "vertical", line_through_mm=[290, 180])
        self.note(
            {"sheet": sh},
            [300, 280],
            "AIR PATH\n"
            "In: slots of the front panel, the lid\n"
            "and the base. Across the boards and\n"
            "between the drives. Out: one funnel\n"
            f"per fan ({p['duct_a']:.0f}\u00b0, bore \u00d8{p['fan_bore']:.0f}), then the\n"
            f"back grille ({p['g_nx']:.0f} slots per fan).\n"
            "\n"
            "The funnel mouths fill the whole\n"
            "back of the stack room. The square\n"
            "flange closes the grooves: air can\n"
            "pass the fans only.",
            cap=3,
        )

    def plate(self, sh, body, view, side, at, scale="1:1", width_at=None):
        path = self.path(*PARTS[body])
        main = self.view(sh, view, at, path, scale, "visible_hidden")
        edge = self.proj(main, side)
        self.overall(main, body, path, "horizontal", **({"line_through_mm": width_at} if width_at else {}))
        self.overall(main, body, path, "vertical")
        return main, edge, path

    def rods(self, view, body, path, z, across, along):
        """rod pitch, and the first rod from the outer edges; two lines in paper mm"""
        p = self.p

        def hole(x, y):
            pick = min(
                self.edges(body, FULL * p["d_rod"] / 2, 0.05), key=lambda e: math.dist(e["mid"], [x, y, z])
            )
            return {"centre": {"body": body, "index": pick["index"]}, "path": path}

        fl, fr = hole(p["rod_xl"], p["rod_yf"]), hole(p["rod_xr"], p["rod_yf"])
        bl = hole(p["rod_xl"], p["rod_yb"])
        self.dim(view, {"linear": {"a": fl, "b": fr, "direction": "horizontal"}}, line_through_mm=across)
        self.dim(view, {"linear": {"a": fl, "b": bl, "direction": "vertical"}}, line_through_mm=along)

    def base(self):
        p = self.p
        sh = self.sheet("Base", "Base", "Part drawing", "RBPI-01")
        top, front, path = self.plate(sh, "Base", "top", "below", [80, 185], width_at=[80, 279])
        self.overall(front, "Base", path, "vertical")
        r, zt = p["r"], p["z_floor"]
        x0, y0 = p["x_op"] - p["win_m"], p["y_bo"] + p["wall"]
        corner = self.arc("Base", r, lambda e: dist(e, [x0, y0, zt]))
        self.radial(top, corner, path, n=4, text_to_mm=[128, 194])
        self.radial(
            top,
            self.arc("Base", p["d_rod"] / 2, lambda e: dist(e, [p["rod_xr"], p["rod_yf"], zt]), FULL),
            path,
            n=4,
            diameter=True,
            text_to_mm=[130, 146],
        )
        self.rods(top, "Base", path, zt, [80, 98], [30, 185])
        window = [0.5, 70.4, -39.3]
        self.opening(top, "Base", path, 0, window, "horizontal", line_through_mm=[80, 271])
        self.opening(top, "Base", path, 1, window, "vertical", line_through_mm=[126, 230])
        x = p["rod_xl"]
        sec = self.section(top, [[x, p["y_case0"] - 4], [x, p["y_case1"] + 4]], "left", [180, 185])
        self.opening(sec, "Base", path, 2, [0, 18, -41], "horizontal", solid=True, tol=60)
        self.view(sh, "iso_back_left", [320, 190], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [150, 64],
            "Section through the rod holes: \u00d82.9, hex\n"
            f"nut pocket {p['nut_af'] + 2 * p['nut_c']:.1f} from below. Grooves 2 mm deep,\n"
            f"mouth chamfer {p['gr_c']:.1f}, crush ribs {p['rib_h']:.1f}. Two springs\n"
            "hold the power board.\n"
            "M3 heat-set inserts: four in the stands,\n"
            "two in the +X face (rack).",
            cap=2.5,
        )

    def lid(self):
        p = self.p
        sh = self.sheet("Lid", "Lid", "Part drawing", "RBPI-02")
        top, front, path = self.plate(sh, "Lid", "top", "below", [80, 185], width_at=[80, 279])
        self.overall(front, "Lid", path, "vertical")
        r, zt = p["r"], p["z_lid"] + p["plate_t"]
        x0, y0 = p["x_op"] - p["win_m"], p["y_bo"] + 2 * p["win_m"]
        corner = self.arc("Lid", r, lambda e: dist(e, [x0, y0, zt]))
        self.radial(top, corner, path, n=4, text_to_mm=[128, 206])
        self.radial(
            top,
            self.arc("Lid", p["d_insert"] / 2, lambda e: -e["mid"][0] - e["mid"][1], FULL),
            path,
            n=4,
            diameter=True,
            text_to_mm=[130, 262],
        )
        self.rods(top, "Lid", path, zt, [80, 98], [30, 185])
        window = [0.5, 76.4, 134.3]
        self.opening(top, "Lid", path, 0, window, "horizontal", line_through_mm=[80, 271])
        self.opening(top, "Lid", path, 1, window, "vertical", line_through_mm=[126, 230])
        x = p["rod_xl"]
        self.section(top, [[x, p["y_case0"] - 4], [x, p["y_case1"] + 4]], "left", [180, 185])
        self.view(sh, "iso", [320, 190], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [150, 64],
            "Section through the rod holes: \u00d82.9, nut\n"
            f"counterbore \u00d8{p['d_lcb']:.1f} from the top.\n"
            "Grooves 2 mm deep. M3 heat-set inserts\n"
            "in the four corners (stacking).",
            cap=2.5,
        )

    def side_panel(self):
        sh = self.sheet("Side panel +X", "Side Panel", "Part drawing", "RBPI-03")
        _main, edge, path = self.plate(sh, "SidePanel", "right", "left", [140, 160])
        self.overall(edge, "SidePanel", path, "horizontal")
        plate = [33.8, -1.7, 49.2]
        self.opening(
            edge, "SidePanel", path, 0, plate, "horizontal", solid=True, tol=2, line_through_mm=[60, 60]
        )
        self.view(sh, "iso_front_left", [310, 180], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [40, 46],
            "Square corners: the plate fills the groove ends of base and lid (no air leak).\n"
            f"Two clips on the inner face hold the 12 V pair (2 wires \u00d8{self.p['pw_d']:.1f}).",
            cap=3,
        )

    def frame(self):
        p = self.p
        sh = self.sheet("Back frame", "Frame", "Part drawing", "RBPI-04")
        path = self.path(*PARTS["Frame"])
        back = self.view(sh, "back", [90, 170], path, "1:1", "visible")
        self.overall(back, "Frame", path, "horizontal", line_through_mm=[90, 277])
        self.overall(back, "Frame", path, "vertical", line_through_mm=[34, 170])
        y = 103.4
        z1, z2 = p["fan_z1"], p["fan_z2"]
        pitch, xs = p["slot_p"], p["g_xs"]
        for k, z in enumerate((117.8, (z1 + z2) / 2, -30.4)):
            self.opening(back, "Frame", path, 2, [0.5, y, z], "vertical", line_through_mm=[140, 170])
            if k == 0:
                self.opening(
                    back, "Frame", path, 0, [0.5, y, z], "horizontal", tol=8, line_through_mm=[90, 268]
                )
        slot = [xs + pitch, y, z2]
        self.opening(back, "Frame", path, 2, slot, "vertical", line_through_mm=[140, 170])
        try:
            a, b = self.across("Frame", 0, slot)
            self.between(back, path, a, b, "horizontal", line_through_mm=[90, 170 - 47])
            n, _ = self.across("Frame", 0, [xs + 2 * pitch, y, z2])
            self.between(back, path, a, n, "horizontal", line_through_mm=[90, 170 + 70])
        except LookupError as e:
            self.log(f"    {e}")
        x = p["fan_x"]
        sec = self.section(back, [[x, p["pz0"] - 4], [x, p["pz1"] + 4]], "left", [185, 170])
        self.overall(sec, "Frame", path, "horizontal")
        self.view(sh, "iso", [320, 180], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [40, 52],
            f"Two grilles, {p['g_nx']:.0f} slots each. The collars on the inner face\n"
            f"hold the fan sleeves ({p['col_d']:.0f} mm deep). Four snap arms {p['sn_w']:.0f} \u00d7 {p['sn_t']:.1f},\n"
            f"hook {p['sn_h']:.0f} mm. Eight posts press the fans on their pads. Square outer corners;\n"
            f"windows and slots R{p['r']:.1f}.",
            cap=3,
        )

    def duct(self):
        p = self.p
        sh = self.sheet("Fan duct", "Fan Duct", "Part drawing", "RBPI-05")
        path = self.path(*PARTS["FanDuct"])
        back = self.view(sh, "back", [75, 175], path, "1:1", "visible")
        self.overall(back, "FanDuct", path, "horizontal")
        self.overall(back, "FanDuct", path, "vertical")
        try:
            bore = self.arc("FanDuct", p["fan_bore"] / 2, lambda e: -e["mid"][2], FULL)
            self.radial(back, bore, path, n=2, diameter=True, text_to_mm=[122, 242])
        except LookupError as e:
            self.log(f"    {e}")
        x = p["fan_x"]
        sec = self.section(back, [[x, p["pz0"] - 4], [x, p["pz1"] + 4]], "left", [185, 175])
        self.overall(sec, "FanDuct", path, "horizontal")
        fan = [p["fan_x"], 90.4, p["fan_z2"]]
        self.opening(sec, "FanDuct", path, 2, fan, "vertical", tol=4)
        self.view(sh, "iso", [325, 185], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [40, 74],
            f"Inner funnels {p['duct_a']:.0f}\u00b0, round, bore \u00d8{p['fan_bore']:.0f}.\n"
            f"Fan pocket {p['fan'] + 2 * p['clr']:.1f} square, fan {p['fan']:.0f} \u00d7 {p['fan_t']:.0f}.\n"
            "Four channels with a notch: the snap arms of the back frame.\n"
            f"One lead hole \u00d8{p['lh_d']:.0f} in each sleeve wall; one hole\n"
            f"{p['cs_w']:.0f} \u00d7 {p['cs_h']:.0f} in the top of the lower shroud for both leads.\n"
            "Flange and outer shell: square corners.\n"
            "Print with the flange down, 10 to 15 % infill.",
            cap=3,
        )

    def acrylic(self):
        p = self.p
        sh = self.sheet("Acrylic panels", None, "Laser cut drawing", "RBPI-06, -07", "PMMA clear, 3 mm")
        apath, fpath = self.path(*PARTS["AcrylicPanel"]), self.path(*PARTS["FrontPanel"])
        side = self.view(sh, "left", [85, 175], apath, "1:1", "visible")
        self.overall(side, "AcrylicPanel", apath, "horizontal", decimals=2)
        self.overall(side, "AcrylicPanel", apath, "vertical", decimals=2)
        front = self.view(sh, "front", [235, 175], fpath, "1:1", "visible")
        self.overall(front, "FrontPanel", fpath, "horizontal", decimals=2)
        self.overall(front, "FrontPanel", fpath, "vertical", line_through_mm=[186, 175], decimals=2)
        y = (p["y_fo"] + p["y_fi"]) / 2
        ports = [1.4, y, 1.5]
        sata = [(p["pen_x0"] + p["pen_x1"]) / 2, y, (p["pen_z0"] + p["pen_z1"]) / 2]
        self.opening(
            front, "FrontPanel", fpath, 0, ports, "horizontal", tol=8, line_through_mm=[235, 82], decimals=2
        )
        self.opening(front, "FrontPanel", fpath, 2, ports, "vertical", line_through_mm=[288, 130], decimals=2)
        self.opening(
            front, "FrontPanel", fpath, 0, sata, "horizontal", line_through_mm=[235, 164], decimals=2
        )
        self.opening(front, "FrontPanel", fpath, 2, sata, "vertical", line_through_mm=[278, 155], decimals=2)
        slot = [p["fv_xs"] + p["slot_w"] / 2 - 2.8, y, 108.3]
        self.opening(front, "FrontPanel", fpath, 2, slot, "vertical", line_through_mm=[192, 230], decimals=2)
        try:
            pt = self.arc("FrontPanel", p["r"], lambda e: -e["mid"][2])
            self.radial(front, pt, fpath)
        except LookupError as e:
            self.log(f"    {e}")
        self.note(
            {"sheet": sh},
            [300, 280],
            f"Clear acrylic, {p['t_acr']:.0f} mm.\n"
            "Cut paths:\n"
            "export/acrylic-panel.dxf\n"
            "export/front-panel.dxf\n"
            "Square outer corners: do not\n"
            "round them (air leak).\n"
            f"Slots {p['slot_w']:.1f} \u00d7 {p['slot_l']:.0f}, pitch {p['slot_p']:.0f}.",
            cap=3,
        )

    def cooler(self):
        p = self.p
        sh = self.sheet("Pi cooler", "PiCooler", "Part drawing", "RBPI-08")
        path = self.path(*PARTS["PiCooler"])
        top = self.view(sh, "top", [95, 175], path, "2:1", "visible")
        self.overall(top, "PiCooler", path, "horizontal", line_through_mm=[95, 250])
        self.overall(top, "PiCooler", path, "vertical")
        zt = p["hat_b"]
        # rod pitch: centre to centre of the thread bores (their top edges are arcs)
        es = self.edges("PiCooler", 0, tol=1e9)

        def bore(x, y):
            for e in es:
                m = e["mid"]
                if (
                    "bore:side" in e["name"]
                    and abs(m[2] - zt) < 0.05
                    and math.hypot(m[0] - x, m[1] - y) < 1.5
                ):
                    return {"body": "PiCooler", "index": e["index"]}
            raise LookupError(f"no thread bore at {x}, {y}")

        fl, fr = bore(p["rod_xl"], p["rod_yf"]), bore(p["rod_xr"], p["rod_yf"])
        bl = bore(p["rod_xl"], p["rod_yb"])

        def centre(edge):
            return {"centre": edge, "path": path}

        self.dim(
            top,
            {"linear": {"a": centre(fl), "b": centre(fr), "direction": "horizontal"}},
            line_through_mm=[95, 101],
        )
        self.dim(top, {"linear": {"a": centre(fl), "b": centre(bl), "direction": "vertical"}}, offset_mm=18)
        # corner: detail at 5:1 with the radius and the thread
        x, y = p["rod_xl"], p["rod_yf"]
        det = self.s.call(
            "drawing.view.detail",
            {
                "parent": top,
                "boundary": {"circle": {"centre": [x - 0.5, y - 1.5], "radius": 6.5}},
                "scale": "5:1",
                "place": {"at": [255, 215]},
            },
        )["view"]
        cx, cy = p["cool_x0"] + p["cb_r"], p["cool_y0"] + p["cb_r"]
        self.radial(
            det,
            self.arc("PiCooler", p["cb_r"], lambda e: dist(e, [cx, cy, zt])),
            path,
        )
        call = self.s.call("drawing.hole_callout", {"feature": self.feature("CoolThreadFL")})
        text = call.get("text") or "M2.5-6H THRU"
        self.note(
            {"edge": {"view": det, "edge": {**fl, "path": path}}},
            [30, 35],
            f"4× {text}",
            cap=3.5,
        )
        # section through the front rods: the thread runs the full height, Pi to HAT
        sec = self.s.call(
            "drawing.view.section",
            {
                "parent": top,
                "line": {
                    "kind": "full",
                    "points": [[p["cool_x0"] - 3, y], [p["cool_x1"] + 3, y]],
                    "arrows": "right",
                },
                "place": {"at": [95, 50]},
            },
        )["view"]
        self.overall(sec, "PiCooler", path, "vertical")
        self.note(
            {"sheet": sh},
            [200, 117],
            "Bought part. Copper, nickel free. Corners solid copper, R"
            f"{p['cb_r']:.1f}, round pillars Ø{p['boss_d']:.0f} down to the Pi.\n"
            "M2.5 thread through: the L1 studs screw in from below through the Pi,\n"
            "the L3 studs from above through the 52Pi HAT.",
            cap=3,
        )

    def feature(self, name: str) -> int:
        for f in self.s.timeline():
            if f.get("name") == name:
                return f["id"]
        raise LookupError(name)

    # ---------- output ----------
    def check(self) -> None:
        sheets = {sh["id"]: sh["name"] for sh in self.s.call("drawing.inspect", {})["sheets"]}
        for f in self.s.call("drawing.check", {})["findings"]:
            if f["kind"] not in ("empty_field", "overridden"):
                self.log(f"    {f['kind']} on sheet {sheets[f['sheet']]}: {f['why'][:200]}")

    def export(self, out: Path) -> list[Path]:
        out.mkdir(parents=True, exist_ok=True)
        files = []
        pdf = out / "rbpi-case.pdf"
        self.s.call("drawing.print", {"path": str(pdf.resolve())})
        files.append(pdf)
        info = self.s.call("drawing.inspect", {})
        for i, sh in enumerate(info["sheets"], 1):
            slug = sh["name"].lower().replace("+", "p").replace(" ", "-")
            png = out / f"{i:02d}-{slug}.png"
            self.s.call(
                "drawing.export",
                {"sheet": sh["id"], "format": "png", "dpi": 150, "path": str(png.resolve())},
            )
            files.append(png)
        return files


def dist(e: dict, q) -> float:
    return math.dist(e["mid"], q)


def build(s: Session, out: Path, log=print) -> list[Path]:
    d = Drawing(s, log)
    d.build()
    d.check()
    return d.export(out)
