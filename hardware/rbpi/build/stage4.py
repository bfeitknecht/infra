import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"


def P(n, e, c):
    return {
        "command": "parameters.add",
        "params": {"name": n, "expression": e, "comment": c},
    }


C = [
    P("pz0", "z_floor - groove_d + clr / 2", "panel bottom edge (in the floor groove)"),
    P("pz1", "z_lid + groove_d - clr / 2", "panel top edge (in the lid groove)"),
    P("pd_x", "6.7 mm", "ZY12PDN board edge -X"),
    P("pd_w", "15 mm", "ZY12PDN board width"),
    P("pd_z", "-31 mm", "ZY12PDN board underside"),
    P("pd_t", "1 mm", "ZY12PDN board thickness"),
    P("pd_lip", "1.78 mm", "ZY12PDN: USB-C face ahead of the board edge"),
    P("pd_rail", "22 mm", "ZY12PDN rail length behind the front panel"),
    P("vent_m", "6 mm", "vent field margin from the panel edges"),
    P("fv_z0", "40 mm", "front vent field bottom (above the HAT connectors)"),
    P("fv_x0", "x_on + vent_m", "front vent field -X"),
    P("fv_x1", "x_op - vent_m", "front vent field +X"),
    P("fv_z1", "z_lid - vent_m", "front vent field top"),
    P("row_p", "slot_l + slot_p - slot_w", "vent row pitch"),
    P("fv_nx", "floor((fv_x1 - fv_x0 - slot_w) / slot_p) + 1", "front vent columns"),
    P("fv_nz", "floor((fv_z1 - fv_z0 - slot_l) / row_p) + 1", "front vent rows"),
    P(
        "fv_xs",
        "(fv_x0 + fv_x1) / 2 - ((fv_nx - 1) * slot_p + slot_w) / 2",
        "first front slot x",
    ),
    P(
        "fv_zs",
        "(fv_z0 + fv_z1) / 2 - ((fv_nz - 1) * row_p + slot_l) / 2",
        "first front slot z",
    ),
    P("sv_y0", "y_fi + vent_m", "side vent field front"),
    P("sv_y1", "y_bi - vent_m", "side vent field back"),
    P("sv_z0", "z_floor + vent_m", "side vent field bottom"),
    P("sv_z1", "z_lid - vent_m", "side vent field top"),
    P("sv_ny", "floor((sv_y1 - sv_y0 - slot_w) / slot_p) + 1", "side vent columns"),
    P("sv_nz", "floor((sv_z1 - sv_z0 - slot_l) / row_p) + 1", "side vent rows"),
    P(
        "sv_ys",
        "(sv_y0 + sv_y1) / 2 - ((sv_ny - 1) * slot_p + slot_w) / 2",
        "first side slot y",
    ),
    P(
        "sv_zs",
        "(sv_z0 + sv_z1) / 2 - ((sv_nz - 1) * row_p + slot_l) / 2",
        "first side slot z",
    ),
    {
        "command": "parameters.change",
        "params": {"name": "usbc_in", "expression": "max(0 mm, wall + clr - pd_lip)"},
    },
]
FRONT = {
    "x_dir": [1, 0, 0],
    "y_dir": [0, 0, 1],
    "origin": [0, "y_fo", 0],
}  # sketch x = X, y = Z, normal -Y
C += [
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Front Panel"}},
    {"command": "component.activate", "params": {"component": "Front Panel"}},
    {"command": "sketch.create", "params": {"plane": FRONT, "name": "FrontOutline"}},
    {
        "command": "sketch.rectangle.rounded",
        "params": {"p0": ["x_on", "pz0"], "p1": ["x_op", "pz1"], "radius": "r"},
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "FrontPlate",
            "sketch": "FrontOutline",
            "distance": "wall",
            "direction": "negative",
            "operation": "new",
            "body_name": "FrontPanel",
        },
    },
    {"command": "sketch.create", "params": {"plane": FRONT, "name": "FrontCutouts"}},
    # ports from the part model plus clr; corners r
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["-25 mm - clr", "-6.1 mm - clr"],
            "p1": ["-9 mm + clr", "7.2 mm + clr"],
            "radius": "r",
        },
    },
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["-6.5 mm", "-7.2 mm"],
            "p1": ["28.2 mm", "10.2 mm"],
            "radius": "r",
        },
    },
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["-27.2 mm", "24.2 mm"],
            "p1": ["28 mm", "36.6 mm"],
            "radius": "r",
        },
    },
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["9.7 mm - clr", "pd_z - clr"],
            "p1": ["18.7 mm + clr", "pd_z + 4.2 mm + clr"],
            "radius": "r",
        },
    },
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
    {"command": "sketch.create", "params": {"plane": FRONT, "name": "FrontSlot"}},
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["fv_xs", "fv_zs"],
            "p1": ["fv_xs + slot_w", "fv_zs + slot_l"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "FrontSlotCut",
            "sketch": "FrontSlot",
            "distance": "2 * wall + 2 mm",
            "direction": "symmetric",
            "operation": "cut",
            "targets": ["FrontPanel"],
        },
    },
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
    # ZY12PDN rails on the inner face
    {
        "command": "solid.box",
        "params": {
            "name": "PdRailR",
            "operation": "join",
            "targets": ["FrontPanel"],
            "corner": ["pd_x + pd_w - 1 mm", "y_fi - 0.01 mm", "z_floor + clr"],
            "length": "1 mm + clr + wall",
            "width": "pd_rail",
            "height": "pd_z + pd_t + clr + wall - z_floor - clr",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "PdRailL",
            "operation": "join",
            "targets": ["FrontPanel"],
            "corner": ["pd_x - clr - wall", "y_fi - 0.01 mm", "z_floor + clr"],
            "length": "wall + clr + 1 mm",
            "width": "pd_rail",
            "height": "pd_z - z_floor - clr",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "PdSlotR",
            "operation": "cut",
            "targets": ["FrontPanel"],
            "corner": ["pd_x + pd_w - 1 mm", "y_fi", "pd_z - clr"],
            "length": "1 mm + clr",
            "width": "pd_rail + 1 mm",
            "height": "pd_t + 2 * clr",
        },
    },
]
SIDE = {
    "x_dir": [0, 1, 0],
    "y_dir": [0, 0, 1],
    "origin": ["x_op", 0, 0],
}  # sketch x = Y, y = Z, normal +X
ACR = {"x_dir": [0, 1, 0], "y_dir": [0, 0, 1], "origin": ["x_on", 0, 0]}
C += [
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Side Panel"}},
    {"command": "component.activate", "params": {"component": "Side Panel"}},
    {"command": "sketch.create", "params": {"plane": SIDE, "name": "SideOutline"}},
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["y_fi + clr / 2", "pz0"],
            "p1": ["y_bi - clr / 2", "pz1"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "SidePlate",
            "sketch": "SideOutline",
            "distance": "wall",
            "direction": "negative",
            "operation": "new",
            "body_name": "SidePanel",
        },
    },
    {"command": "sketch.create", "params": {"plane": SIDE, "name": "SideSlot"}},
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["sv_ys", "sv_zs"],
            "p1": ["sv_ys + slot_w", "sv_zs + slot_l"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "SideSlotCut",
            "sketch": "SideSlot",
            "distance": "2 * wall + 2 mm",
            "direction": "symmetric",
            "operation": "cut",
            "targets": ["SidePanel"],
        },
    },
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "SideVents",
            "features": ["SideSlotCut"],
            "dir1": [0, 1, 0],
            "count1": "sv_ny",
            "spacing1": "slot_p",
            "dir2": [0, 0, 1],
            "count2": "sv_nz",
            "spacing2": "row_p",
        },
    },
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Acrylic Panel"}},
    {"command": "component.activate", "params": {"component": "Acrylic Panel"}},
    {"command": "sketch.create", "params": {"plane": ACR, "name": "AcrylicCutPath"}},
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["y_fi + clr / 2", "pz0"],
            "p1": ["y_bi - clr / 2", "pz1"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "AcrylicSheet",
            "sketch": "AcrylicCutPath",
            "distance": "t_acr",
            "operation": "new",
            "body_name": "AcrylicPanel",
        },
    },
    {"command": "component.activate", "params": {"component": 0}},
    {"command": "measure", "params": {"body": "FrontPanel"}},
    {"command": "measure", "params": {"body": "SidePanel"}},
    {"command": "measure", "params": {"body": "AcrylicPanel"}},
    {"command": "save", "params": {"cache": False}},
]
json.dump({"commands": C}, open(T + "v3_stage4.json", "w"))
