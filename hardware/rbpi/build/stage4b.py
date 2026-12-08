import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"


def P(n, e, c):
    return {
        "command": "parameters.add",
        "params": {"name": n, "expression": e, "comment": c},
    }


FRONT = {"x_dir": [1, 0, 0], "y_dir": [0, 0, 1], "origin": [0, "y_fo", 0]}
ports = [
    ("eth", "-25 mm", "-9 mm", "-6.1 mm", "7.2 mm", "RJ45"),
    ("usb", "-6 mm", "27.7 mm", "-6.7 mm", "9.7 mm", "both USB stacks"),
    ("hat", "-27 mm", "27.8 mm", "24.5 mm", "36.3 mm", "Penta HAT connectors"),
    ("pdc", "9.7 mm", "18.7 mm", "pd_z", "pd_z + 4.2 mm", "ZY12PDN USB-C"),
]
C = [
    {
        "command": "timeline.delete",
        "params": {"features": ["FrontPortCuts", "FrontCutouts"]},
    }
]
for k, x0, x1, z0, z1, what in ports:
    C += [
        P(f"{k}_x0", x0, f"{what}: edge -X"),
        P(f"{k}_x1", x1, f"{what}: edge +X"),
        P(f"{k}_z0", z0, f"{what}: bottom"),
        P(f"{k}_z1", z1, f"{what}: top"),
    ]
C += [
    {"command": "component.activate", "params": {"component": "Front Panel"}},
    {"command": "sketch.create", "params": {"plane": FRONT, "name": "FrontCutouts"}},
]
for k, *_ in ports:
    C.append(
        {
            "command": "sketch.rectangle.rounded",
            "params": {
                "p0": [f"{k}_x0 - clr", f"{k}_z0 - clr"],
                "p1": [f"{k}_x1 + clr", f"{k}_z1 + clr"],
                "radius": "r",
            },
        }
    )
C += [
    {"command": "sketch.solve", "params": {}},
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "FrontPortCuts",
            "sketch": "FrontCutouts",
            "distance": "2 * wall + 2 mm",
            "direction": "symmetric",
            "operation": "cut",
            "targets": ["FrontPanel"],
        },
    },
    {"command": "component.activate", "params": {"component": 0}},
    {"command": "measure", "params": {"body": "FrontPanel"}},
]
json.dump({"commands": C}, open(T + "v3_stage4b.json", "w"))
