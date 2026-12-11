"""Engineering drawings of the case parts (ISO A3, third angle, mm), built in a live session.

One drawing, "rbpi-case", one sheet per part. Views and dimensions are associative: they
follow the model, so a parameter change and a re-run give new numbers. Edge picks come from
the live topology (a quarter arc's or a circle's length names it), never fixed points.
Exports: drawings/rbpi-case.pdf (all sheets, vector) and one PNG per sheet for the docs.
"""

from __future__ import annotations

import math
from pathlib import Path

from .session import Session, SolidCraftError

A3 = {"standard": "a3"}
QUARTER = math.pi / 2
FULL = 2 * math.pi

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

    # ---------- drawing commands ----------
    def sheet(self, name: str, comp: str | None, doc: str, material: str, first: bool = False) -> str:
        over = {"document_type": doc, "document_status": "Released", "material": material}
        if comp is None or material:
            over["mass"] = "—"  # the model has no densities: no mass
        if comp is None:
            over["title"] = name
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
        try:
            return self.s.call("drawing.dimension.add", {"view": view, "kind": kind, **opt})["dimension"]
        except SolidCraftError as e:  # a pick the view cannot measure: report it, keep the sheet
            self.log(f"    dimension skipped: {str(e)[-400:]}")
            return None

    def overall(self, view: str, body: str, path, direction: str, **opt):
        return self.dim(view, {"overall": {"body": body, "path": path, "direction": direction}}, **opt)

    def radial(self, view: str, point, path, n: int = 1, diameter=False, **opt):
        k = {"radial": {"edge": {"point": point, "path": path}}}
        if diameter:
            k["radial"]["diameter"] = True
        if n > 1:
            opt["override_text"] = f"{n}× {{value}}"
        return self.dim(view, k, **opt)

    def note(self, anchor: dict, at, text: str, cap=3.5, align="left"):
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
                    "description": "Raspberry Pi 5 NAS case, v7 stage 15",
                }
            },
        )
        for f in (
            self.assembly,
            self.base,
            self.lid,
            self.side_panel,
            self.frame_duct,
            self.acrylic,
            self.cooler,
        ):
            self.log(f"  sheet: {f.__name__}")
            f()

    def assembly(self):
        sh = self.sheet("Assembly", "Enclosure", "Assembly drawing", "PETG, PMMA, brass", first=True)
        v = self.s.call("drawing.view.standard", {"sheet": sh, "view": "front", "scale": "1:2"})
        front, right = v["view"], v["right"]
        base = self.path(*PARTS["Base"])
        self.overall(front, "Base", base, "horizontal")
        self.overall(right, "Base", base, "horizontal")
        # whole height: foot underside to lid top (two faces the right view sees edge-on)
        p = self.p
        lid = self.path(*PARTS["Lid"])
        foot = [p["x_on"] + p["foot_s"] / 2, p["y_case0"] + p["foot_s"] / 2, p["z_ft"]]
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
        self.s.call(
            "drawing.table.add",
            {"sheet": sh, "kind": "parts_list", "set": {"list": {"component": self.comp["Enclosure"]}}},
        )
        self.note(
            {"sheet": sh},
            [228, 214],
            "Print: PETG or ABS, 0.2 mm layers, 4 walls. Laser: 3 mm clear acrylic.\n"
            "Rods M2.5 threaded, brass nuts. See docs/CASE.md and docs/ASSEMBLY.md.",
            cap=3,
        )

    def plate(self, sh, body, view, side, at, scale="1:1"):
        path = self.path(*PARTS[body])
        main = self.view(sh, view, at, path, scale, "visible_hidden")
        edge = self.proj(main, side)
        self.overall(main, body, path, "horizontal")
        self.overall(main, body, path, "vertical")
        return main, edge, path

    def base(self):
        p = self.p
        sh = self.sheet("Base", "Base", "Part drawing", "PETG (FDM)")
        top, front, path = self.plate(sh, "Base", "top", "below", [130, 175])
        self.overall(front, "Base", path, "vertical")
        r, zt = p["r"], p["z_floor"]
        x0, y0 = p["x_on"] + p["win_m"], p["y_bo"] + p["wall"]
        self.radial(top, self.arc("Base", r, lambda e: dist(e, [x0, y0, zt])), path, n=4)
        self.radial(
            top,
            self.arc("Base", p["d_rod"] / 2, lambda e: dist(e, [p["rod_xl"], p["rod_yf"], zt]), FULL),
            path,
            n=4,
            diameter=True,
        )
        iso = self.view(sh, "iso_back_left", [320, 190], path, "1:1", "shaded_visible")
        self.note(
            {"view": iso},
            [-40, -75],
            "Rod holes Ø2.9 with a nut pocket from below.\nM3 heat-set inserts in the four stands.",
            cap=3,
        )

    def lid(self):
        p = self.p
        sh = self.sheet("Lid", "Lid", "Part drawing", "PETG (FDM)")
        top, front, path = self.plate(sh, "Lid", "top", "below", [130, 175])
        self.overall(front, "Lid", path, "vertical")
        r, zt = p["r"], p["z_lid"] + p["plate_t"]
        x0, y0 = p["x_on"] + p["win_m"], p["y_bo"] + 2 * p["win_m"]
        self.radial(top, self.arc("Lid", r, lambda e: dist(e, [x0, y0, zt])), path, n=4)
        self.radial(
            top,
            self.arc("Lid", p["d_insert"] / 2, lambda e: -e["mid"][2], FULL),
            path,
            n=4,
            diameter=True,
        )
        self.view(sh, "iso", [320, 190], path, "1:1", "shaded_visible")

    def side_panel(self):
        sh = self.sheet("Side panel +X", "Side Panel", "Part drawing", "PETG (FDM)")
        _main, edge, path = self.plate(sh, "SidePanel", "right", "left", [140, 160])
        self.overall(edge, "SidePanel", path, "horizontal")
        self.view(sh, "iso_front_left", [310, 180], path, "1:1", "shaded_visible")
        self.note(
            {"sheet": sh},
            [40, 22],
            "Square corners: the plate fills the groove ends of base and lid (no air leak).\n"
            "Cable clips on the inner face (hidden lines).",
            cap=3,
        )

    def frame_duct(self):
        p = self.p
        sh = self.sheet("Frame and fan duct", "Frame", "Part drawing", "PETG (FDM)")
        fpath, dpath = self.path(*PARTS["Frame"]), self.path(*PARTS["FanDuct"])
        back = self.view(sh, "back", [85, 160], fpath, "1:1", "visible")
        self.overall(back, "Frame", fpath, "horizontal")
        self.overall(back, "Frame", fpath, "vertical")
        r = p["r"]
        self.radial(back, self.arc("Frame", r, lambda e: -e["mid"][2]), fpath, n=12)
        side = self.view(sh, "right", [250, 160], dpath, "1:1", "visible_hidden")
        self.overall(side, "FanDuct", dpath, "horizontal")
        self.overall(side, "FanDuct", dpath, "vertical")
        self.note(
            {"sheet": sh},
            [140, 22],
            f"Shrouds: {p['duct_a']:.0f}° funnels, fan bore Ø{p['fan_bore']:.0f}.",
            cap=3,
        )

    def acrylic(self):
        p = self.p
        sh = self.sheet("Acrylic panels", None, "Laser cut drawing", "PMMA clear, 3 mm")
        apath, fpath = self.path(*PARTS["AcrylicPanel"]), self.path(*PARTS["FrontPanel"])
        side = self.view(sh, "left", [90, 160], apath, "1:1", "visible")
        self.overall(side, "AcrylicPanel", apath, "horizontal")
        self.overall(side, "AcrylicPanel", apath, "vertical")
        front = self.view(sh, "front", [250, 160], fpath, "1:1", "visible")
        self.overall(front, "FrontPanel", fpath, "horizontal")
        self.overall(front, "FrontPanel", fpath, "vertical")
        try:
            pt = self.arc("FrontPanel", p["r"], lambda e: -e["mid"][2])
            self.radial(front, pt, fpath)
        except LookupError as e:
            self.log(f"    {e}")
        self.note(
            {"sheet": sh},
            [20, 22],
            f"3 mm clear acrylic (t_acr {p['t_acr']:.0f}). Cut paths: export/acrylic-panel.dxf, "
            "export/front-panel.dxf. Square outer corners.",
            cap=3,
        )

    def cooler(self):
        p = self.p
        sh = self.sheet("Pi cooler", "PiCooler", "Part drawing", "Copper C1100 (bought part)")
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
        self.dim(top, {"linear": {"a": centre(fl), "b": centre(bl), "direction": "vertical"}}, offset_mm=16)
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
            [200, 110],
            "Copper, nickel free. Corners solid copper, R"
            f"{p['cb_r']:.1f}, round pillars Ø{p['boss_d']:.0f} down to the Pi.\n"
            "M2.5 thread through: the L1 studs screw in from below through the Pi,\n"
            "the L3 studs from above through the 52Pi HAT. No nut, no hex pocket, no L2.",
            cap=3,
        )

    def feature(self, name: str) -> int:
        for f in self.s.timeline():
            if f.get("name") == name:
                return f["id"]
        raise LookupError(name)

    # ---------- output ----------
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
    return d.export(out)
