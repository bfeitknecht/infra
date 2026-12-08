import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"


def P(n, e, c):
    return {
        "command": "parameters.add",
        "params": {"name": n, "expression": e, "comment": c},
    }


def ch(n, e):
    return {"command": "parameters.change", "params": {"name": n, "expression": e}}


def PL(y):
    return {"x_dir": [1, 0, 0], "y_dir": [0, 0, 1], "origin": [0, y, 0]}


def rr(p0, p1, r="r"):
    return {
        "command": "sketch.rectangle.rounded",
        "params": {"p0": p0, "p1": p1, "radius": r},
    }


def sk(name, y, items):
    return (
        [{"command": "sketch.create", "params": {"plane": PL(y), "name": name}}]
        + items
        + [{"command": "sketch.finish", "params": {}}]
    )


C = [
    P("fan_pt", "4 mm", "fan plate thickness (screw grip)"),
    P("fan_gap", "0 mm", "gap between fan and fan plate"),
    P("fan_bore", "38 mm", "fan plate bore"),
    P("z_mid", "z_floor + in_h / 2", "split between the two funnels"),
    P("d_cable", "5 mm", "fan cable hole in the funnel wall"),
    ch("d_fan_screw", "2.8 mm"),
    {
        "command": "parameters.comment",
        "params": {
            "name": "d_fan_screw",
            "comment": "pilot for self-tapping fan screws (3.4 for M3 + nut)",
        },
    },
    ch("duct_l", "fan_pt + max((in_h / 2 - fan) / 2, (in_xn + in_xp - fan) / 2)"),
    {
        "command": "parameters.comment",
        "params": {
            "name": "duct_l",
            "comment": "funnel + fan plate length; sets the funnel slope to 45 deg",
        },
    },
    ch("fan_y", "y_bo + duct_l + fan_gap"),
    P("fan_pl", "fan_y - fan_gap - fan_pt", "funnel end = fan plate front face"),
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Fan Duct"}},
    {"command": "component.activate", "params": {"component": "Fan Duct"}},
]
C += sk("DuctFlange", "y_bi", [rr(["x_on", "pz0"], ["x_op", "pz1"])])
C += [
    {
        "command": "solid.extrude",
        "params": {
            "name": "FlangePlate",
            "sketch": "DuctFlange",
            "distance": "wall",
            "direction": "negative",
            "operation": "new",
            "body_name": "FanDuct",
        },
    }
]


def sq(z):
    return rr(["fan_x - fan/2", z + " - fan/2"], ["fan_x + fan/2", z + " + fan/2"])


M = {
    1: (
        ["-in_xn", "z_floor"],
        ["in_xp", "z_mid"],
        ["-in_xn + wall", "z_floor + wall"],
        ["in_xp - wall", "z_mid - wall / 2"],
        "fan_z1",
    ),
    2: (
        ["-in_xn", "z_mid"],
        ["in_xp", "z_lid"],
        ["-in_xn + wall", "z_mid + wall / 2"],
        ["in_xp - wall", "z_lid - wall"],
        "fan_z2",
    ),
}
for i, (o0, o1, i0, i1, fz) in M.items():
    C.extend(sk(f"MouthOuter{i}", "y_bo", [rr(o0, o1)]))
    C.extend(sk(f"FanOuter{i}", "fan_pl", [sq(fz)]))
    C.append(
        {
            "command": "solid.loft",
            "params": {
                "name": f"Funnel{i}",
                "sections": [{"sketch": f"MouthOuter{i}"}, {"sketch": f"FanOuter{i}"}],
                "operation": "join",
                "targets": ["FanDuct"],
            },
        }
    )
    C.extend(sk(f"FanPlate{i}", "fan_pl", [sq(fz)]))
    C.append(
        {
            "command": "solid.extrude",
            "params": {
                "name": f"FanPlateExt{i}",
                "sketch": f"FanPlate{i}",
                "distance": "fan_pt",
                "direction": "negative",
                "operation": "join",
                "targets": ["FanDuct"],
            },
        }
    )
for i, (o0, o1, i0, i1, fz) in M.items():
    C.extend(sk(f"MouthInner{i}", "y_bo", [rr(i0, i1)]))
    C.extend(
        [
            {
                "command": "sketch.create",
                "params": {"plane": PL("fan_pl"), "name": f"FanBore{i}"},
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
                    "sections": [
                        {"sketch": f"MouthInner{i}"},
                        {"sketch": f"FanBore{i}"},
                    ],
                    "operation": "cut",
                    "targets": ["FanDuct"],
                },
            },
            {
                "command": "solid.extrude",
                "params": {
                    "name": f"MouthCut{i}",
                    "sketch": f"MouthInner{i}",
                    "distance": "2 * wall + 2 mm",
                    "direction": "symmetric",
                    "operation": "cut",
                    "targets": ["FanDuct"],
                },
            },
            {
                "command": "solid.extrude",
                "params": {
                    "name": f"FanBoreCut{i}",
                    "sketch": f"FanBore{i}",
                    "distance": "fan_pt + 1 mm",
                    "direction": "negative",
                    "operation": "cut",
                    "targets": ["FanDuct"],
                },
            },
        ]
    )
for i, fz in [(1, "fan_z1"), (2, "fan_z2")]:
    for n, (sx, sz) in {
        "a": ("-", "-"),
        "b": ("+", "-"),
        "c": ("-", "+"),
        "d": ("+", "+"),
    }.items():
        C.append(
            {
                "command": "solid.cylinder",
                "params": {
                    "name": f"FanScrew{i}{n}",
                    "operation": "cut",
                    "targets": ["FanDuct"],
                    "diameter": "d_fan_screw",
                    "height": "fan_pt + 2 mm",
                    "base": [
                        f"fan_x {sx} fan_s/2",
                        "fan_pl - 1 mm",
                        f"{fz} {sz} fan_s/2",
                    ],
                    "axis": "Y",
                },
            }
        )
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"FanCable{i}",
                "operation": "cut",
                "targets": ["FanDuct"],
                "diameter": "d_cable",
                "height": "fan",
                "base": ["fan_x", "fan_pl - d_cable", fz],
                "axis": "X",
            },
        }
    )
C += [
    {"command": "component.activate", "params": {"component": 0}},
    {"command": "measure", "params": {"body": "FanDuct"}},
]
json.dump({"commands": C}, open(T + "v3_stage5.json", "w"))
