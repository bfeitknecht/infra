import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"
FRONT = {"x_dir": [1, 0, 0], "y_dir": [0, 0, 1], "origin": [0, "y_fo", 0]}
C = [
    {
        "command": "timeline.delete",
        "params": {"features": ["FrontPortCuts", "FrontCutouts"]},
    },
    {
        "command": "parameters.change",
        "params": {"name": "pd_lip", "expression": "0.64 mm"},
    },
    {
        "command": "parameters.change",
        "params": {"name": "usbc_in", "expression": "0 mm"},
    },
    {
        "command": "parameters.comment",
        "params": {
            "name": "usbc_in",
            "comment": "USB-C inset behind the front face (0 = flush; the board edge sits in a slot)",
        },
    },
    {
        "command": "parameters.add",
        "params": {
            "name": "port_m",
            "expression": "clr + r * (1 - 1 / sqrt(2))",
            "comment": "port cut-out margin: a square port fits inside the r corners",
        },
    },
    {
        "command": "parameters.add",
        "params": {
            "name": "pd_grip",
            "expression": "0.4 mm",
            "comment": "rail lip over the ZY12PDN board edge",
        },
    },
    {"command": "component.activate", "params": {"component": "Front Panel"}},
    {"command": "sketch.create", "params": {"plane": FRONT, "name": "FrontCutouts"}},
]
for k in ["eth", "usb", "hat", "pdc"]:
    C.append(
        {
            "command": "sketch.rectangle.rounded",
            "params": {
                "p0": [f"{k}_x0 - port_m", f"{k}_z0 - port_m"],
                "p1": [f"{k}_x1 + port_m", f"{k}_z1 + port_m"],
                "radius": "r",
            },
        }
    )
C += [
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
    {
        "command": "solid.box",
        "params": {
            "name": "PdBoardSlot",
            "operation": "cut",
            "targets": ["FrontPanel"],
            "corner": ["pd_x - clr", "y_fo - 1 mm", "pd_z - clr"],
            "length": "pd_w + 2 * clr",
            "width": "wall + 2 mm",
            "height": "pd_t + 2 * clr",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "PdLipTrim",
            "operation": "cut",
            "targets": ["FrontPanel"],
            "corner": ["pd_x + pd_w - 1 mm", "y_fi", "pd_z + pd_t + clr"],
            "length": "1 mm - pd_grip",
            "width": "pd_rail + 1 mm",
            "height": "wall + 1 mm",
        },
    },
    {"command": "component.activate", "params": {"component": 0}},
    {
        "command": "inspect.interference",
        "params": {
            "against": ["Floor", "Lid", "FrontPanel", "SidePanel", "AcrylicPanel"]
        },
    },
    {"command": "save", "params": {"cache": False}},
]
json.dump({"commands": C}, open(T + "v3_stage4c.json", "w"))
