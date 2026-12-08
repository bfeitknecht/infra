import json, sys
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"
P = [  # name, expression, comment
    ("r", "2 mm", "the one corner radius: plates, cut-outs, slot ends"),
    ("wall", "2.4 mm", "printed wall and panel thickness"),
    ("plate_t", "4 mm", "floor and lid thickness"),
    ("groove_d", "2 mm", "depth of the wall grooves in floor and lid"),
    ("clr", "0.3 mm", "fit clearance: grooves, cut-outs, slides"),
    ("rim", "2 mm", "plate border outside the walls"),
    ("t_acr", "3 mm", "acrylic sheet thickness (2 to 5 mm)"),
    ("rod_xl", "-23.688 mm", "rod column -X (Pi mounting holes)"),
    ("rod_xr", "25.312 mm", "rod column +X"),
    ("rod_yf", "-18.205 mm", "rod row front"),
    ("rod_yb", "39.795 mm", "rod row back"),
    ("d_rod", "2.9 mm", "M2.5 clearance hole"),
    ("nut_af", "5 mm", "M2.5 nut across flats"),
    ("nut_h", "2 mm", "M2.5 nut height"),
    ("z_floor", "-34 mm", "floor top = bottom end of the rod legs"),
    ("z_rodtop", "141.3 mm", "top end of the rods"),
    ("z_drive", "129.8 mm", "top of the 2.5 in drives"),
    ("y_port", "-45 mm", "front faces of the USB and Ethernet ports"),
    ("y_pcb", "43.3 mm", "back edge of the boards"),
    ("in_xn", "30.5 mm", "inner face of the acrylic side, distance from x 0"),
    ("in_xp", "34.2 mm", "inner face of the cable side (+X)"),
    ("y_fo", "y_port", "front panel outer face"),
    ("y_fi", "y_fo + wall", "front panel inner face"),
    ("y_bi", "y_pcb + 0.5 mm", "duct flange front face (inner back face)"),
    ("y_bo", "y_bi + wall", "duct flange back face"),
    ("z_lid", "z_drive + 1.7 mm", "lid underside"),
    ("x_on", "-(in_xn + t_acr)", "outer face -X (acrylic)"),
    ("x_op", "in_xp + wall", "outer face +X"),
    ("in_h", "z_lid - z_floor", "inner height"),
    ("fan", "40 mm", "fan size"),
    ("fan_t", "20 mm", "fan depth"),
    ("fan_s", "32 mm", "fan screw spacing"),
    ("d_fan_screw", "3.4 mm", "fan screw clearance"),
    ("duct_l", "24 mm", "funnel length; keep the slope at 45 deg or less"),
    ("fan_x", "(in_xp - in_xn) / 2", "fan centre x"),
    ("fan_z1", "z_floor + in_h / 4", "lower fan centre z"),
    ("fan_z2", "z_floor + 3 * in_h / 4", "upper fan centre z"),
    ("fan_y", "y_bo + duct_l", "fan front face = duct end"),
    ("slot_w", "2 * r + 0.4 mm", "vent slot width; the ends round with r"),
    ("slot_l", "24 mm", "vent slot length"),
    ("slot_p", "7 mm", "vent slot pitch"),
    ("usbc_y0", "-45.34 mm", "ZY12PDN USB-C face in the part STEP"),
    ("usbc_in", "0 mm", "USB-C inset behind the front face"),
    ("nv_l", "67 mm", "NVMe heatsink length (shop drawing)"),
    ("nv_w", "16 mm", "NVMe heatsink width (shop drawing)"),
    ("nv_h", "6 mm", "NVMe heatsink height (variant bought)"),
    ("nv_base", "2 mm", "NVMe heatsink base under the pins"),
    ("nv_pad", "1 mm", "thermal pad between SSD and heatsink"),
    ("nv_nx", "4", "pins across"),
    ("nv_ny", "17", "pins along"),
    ("nv_x1", "-10.2 mm", "NVMe 1 centre x"),
    ("nv_x2", "11.8 mm", "NVMe 2 centre x"),
    ("nv_yc", "-0.1 mm", "NVMe centre y"),
    ("nv_z", "-15.5 mm", "SSD underside"),
    ("cool_z0", "-4.42 mm", "SoC top on the Pi (cooler pad sits here)"),
    ("cool_ped", "2 mm", "cooler pedestal onto the SoC"),
    ("cool_base", "2 mm", "cooler base plate"),
    ("cool_pin", "3 mm", "cooler pin height (total height 7 mm)"),
    ("cool_p", "3.5 mm", "cooler pin pitch"),
    ("cool_pw", "2 mm", "cooler pin width"),
    ("cool_x0", "-26.7 mm", "cooler edge -X"),
    ("cool_x1", "28.3 mm", "cooler edge +X"),
    ("cool_y0", "-22.9 mm", "cooler edge front (behind USB and Ethernet)"),
    ("cool_y1", "42.8 mm", "cooler edge back"),
    ("cool_hole", "5.5 mm", "cooler hole round the rods (standoffs above the Pi)"),
    ("soc_x", "-4.368 mm", "SoC centre x"),
    ("soc_y", "10.2 mm", "SoC centre y"),
    ("soc_s", "17 mm", "SoC size"),
    ("gpio_x0", "22.3 mm", "GPIO header slot edge -X"),
    ("gpio_y0", "-15.1 mm", "GPIO header slot front"),
    ("gpio_y1", "36.7 mm", "GPIO header slot back"),
]
C = [{"command": "component.unlock", "params": {"component": "rbpi-parts"}}]
C += [
    {"command": "parameters.add", "params": {"name": n, "expression": e, "comment": c}}
    for n, e, c in P
]
old = (
    ["Upper", "Lower", "Hands", "Heatsink", "Heatsink (2)"]
    + ["Cover"]
    + [f"Cover ({i})" for i in range(2, 11)]
    + [
        "Nooks",
        "Nooks (2)",
        "Nooks (3)",
        "Nooks (4)",
        "Nooks (1)",
        "Nooks (1) (2)",
        "Nooks (1) (3)",
        "Nooks (1) (4)",
    ]
)
C += [
    {
        "command": "solid.remove",
        "params": {"name": "RemoveOldShroudsAndHeatsinks", "bodies": old},
    }
]
C += [
    {
        "command": "occurrence.move",
        "params": {"occurrence": 158, "translate": [0, "y_fo + usbc_in - usbc_y0", 0]},
    },
    {
        "command": "occurrence.move",
        "params": {
            "occurrence": 134,
            "translate": ["fan_x - 0.8 mm", "fan_y - 65.1 mm", "fan_z1 - 4.1 mm"],
        },
    },
    {
        "command": "occurrence.move",
        "params": {
            "occurrence": 110,
            "translate": ["fan_x - 0.8 mm", "fan_y - 65.1 mm", "fan_z2 - 83.3 mm"],
        },
    },
    {"command": "save", "params": {"cache": False}},
]
json.dump({"commands": C}, open(T + "v3_stage1.json", "w"), indent=0)
print(len(C))
