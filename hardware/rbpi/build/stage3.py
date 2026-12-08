import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"
RODS = {
    "FL": ("rod_xl", "rod_yf"),
    "FR": ("rod_xr", "rod_yf"),
    "BL": ("rod_xl", "rod_yb"),
    "BR": ("rod_xr", "rod_yb"),
}


def grooves(
    body, z0
):  # z0 = groove bottom z (expr); grooves cut upward/downward groove_d+1 through face
    g = [
        ("Front", ["x_on - clr/2", "y_fo - clr/2"], "x_op - x_on + clr", "wall + clr"),
        ("Back", ["x_on - clr/2", "y_bi - clr/2"], "x_op - x_on + clr", "wall + clr"),
        (
            "Acrylic",
            ["x_on - clr/2", "y_fo - clr/2"],
            "t_acr + clr",
            "y_bo - y_fo + clr",
        ),
        (
            "Side",
            ["x_op - wall - clr/2", "y_fo - clr/2"],
            "wall + clr",
            "y_bo - y_fo + clr",
        ),
    ]
    return [
        {
            "command": "solid.box",
            "params": {
                "name": f"{body}Groove{n}",
                "operation": "cut",
                "targets": [body],
                "corner": [c[0], c[1], z0],
                "length": l,
                "width": w,
                "height": "groove_d + 1 mm",
            },
        }
        for n, c, l, w in g
    ]


C = [
    {
        "command": "parameters.add",
        "params": {
            "name": "d_insert",
            "expression": "4 mm",
            "comment": "M3 heat-set insert hole",
        },
    },
    {
        "command": "parameters.add",
        "params": {
            "name": "l_insert",
            "expression": "3 mm",
            "comment": "M3 heat-set insert depth (short inserts)",
        },
    },
    {
        "command": "parameters.add",
        "params": {
            "name": "ins_in",
            "expression": "7 mm",
            "comment": "rack insert inset from the wall faces",
        },
    },
    {
        "command": "parameters.add",
        "params": {
            "name": "d_cb",
            "expression": "nut_af / cos(30 deg) + 2 * clr",
            "comment": "counterbore for an M2.5 nut or screw head",
        },
    },
    {"command": "component.create", "params": {"name": "Enclosure"}},
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Floor"}},
    {"command": "component.activate", "params": {"component": "Floor"}},
    {
        "command": "sketch.create",
        "params": {
            "plane": "XY",
            "offset": "z_floor - plate_t",
            "name": "FloorOutline",
        },
    },
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["x_on - rim", "y_fo - rim"],
            "p1": ["x_op + rim", "y_bo + rim"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "FloorPlate",
            "sketch": "FloorOutline",
            "distance": "plate_t",
            "operation": "new",
            "body_name": "Floor",
        },
    },
] + grooves("Floor", "z_floor - groove_d")
for n, (x, y) in RODS.items():
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"FloorRodHole{n}",
                "operation": "cut",
                "targets": ["Floor"],
                "diameter": "d_rod",
                "height": "plate_t + 2 mm",
                "base": [x, y, "z_floor - plate_t - 1 mm"],
                "axis": "Z",
            },
        }
    )
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"FloorRodCb{n}",
                "operation": "cut",
                "targets": ["Floor"],
                "diameter": "d_cb",
                "height": "nut_h + 1.5 mm",
                "base": [x, y, "z_floor - plate_t - 1 mm"],
                "axis": "Z",
            },
        }
    )
for n, (x, y) in {
    "FL": ("x_on + ins_in", "y_fo + ins_in"),
    "FR": ("x_op - ins_in", "y_fo + ins_in"),
    "BL": ("x_on + ins_in", "y_bo - ins_in"),
    "BR": ("x_op - ins_in", "y_bo - ins_in"),
}.items():
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"FloorRackInsert{n}",
                "operation": "cut",
                "targets": ["Floor"],
                "diameter": "d_insert",
                "height": "l_insert + 1 mm",
                "base": [x, y, "z_floor - plate_t - 1 mm"],
                "axis": "Z",
            },
        }
    )
C += [
    {"command": "component.activate", "params": {"component": "Enclosure"}},
    {"command": "component.create", "params": {"name": "Lid"}},
    {"command": "component.activate", "params": {"component": "Lid"}},
    {
        "command": "sketch.create",
        "params": {"plane": "XY", "offset": "z_lid", "name": "LidOutline"},
    },
    {
        "command": "sketch.rectangle.rounded",
        "params": {
            "p0": ["x_on - rim", "y_fo - rim"],
            "p1": ["x_op + rim", "y_bo + rim"],
            "radius": "r",
        },
    },
    {"command": "sketch.finish", "params": {}},
    {
        "command": "solid.extrude",
        "params": {
            "name": "LidPlate",
            "sketch": "LidOutline",
            "distance": "plate_t",
            "operation": "new",
            "body_name": "Lid",
        },
    },
] + grooves("Lid", "z_lid - 1 mm")
for n, (x, y) in RODS.items():
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"LidRodHole{n}",
                "operation": "cut",
                "targets": ["Lid"],
                "diameter": "d_rod",
                "height": "plate_t + 2 mm",
                "base": [x, y, "z_lid - 1 mm"],
                "axis": "Z",
            },
        }
    )
C += [
    {"command": "component.activate", "params": {"component": 0}},
    {"command": "measure", "params": {"body": "Floor"}},
    {"command": "measure", "params": {"body": "Lid"}},
]
json.dump({"commands": C}, open(T + "v3_stage3.json", "w"))
