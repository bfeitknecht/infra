"""Cooling (v7): two NVMe pin heatsinks and the Pi copper cooler. Writes stage2.json into argv[1].
Pins are flush with the heatsink edges (no lip). The Pi cooler fills the gap from the Pi board
to the L2 standoffs: its corner bosses are the spacers (rods through them)."""

import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"


def P(n, e, c):
    return {
        "command": "parameters.add",
        "params": {"name": n, "expression": e, "comment": c},
    }


def CH(n, e):
    return {"command": "parameters.change", "params": {"name": n, "expression": e}}


def box(name, op, tgt, corner, l, w, h, body=None):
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
    if body:
        p["body_name"] = body
    return {"command": "solid.box", "params": p}


def cyl(name, op, base, d, h):
    return {
        "command": "solid.cylinder",
        "params": {
            "name": name,
            "operation": op,
            "targets": ["PiCooler"],
            "base": base,
            "diameter": d,
            "height": h,
            "axis": "Z",
        },
    }


def pattern(name, feature, nx, sx, ny, sy):
    return {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": name,
            "features": [feature],
            "join": True,
            "dir1": [1, 0, 0],
            "count1": nx,
            "spacing1": sx,
            "dir2": [0, 1, 0],
            "count2": ny,
            "spacing2": sy,
        },
    }


RODS = {
    "FL": ("rod_xl", "rod_yf"),
    "FR": ("rod_xr", "rod_yf"),
    "BL": ("rod_xl", "rod_yb"),
    "BR": ("rod_xr", "rod_yb"),
}
C = [
    P("nv_g", "1.4 mm", "NVMe heatsink: gap between the pins"),
    P(
        "nv_px",
        "(nv_w - (nv_nx / 1 mm - 1) * nv_g) / (nv_nx / 1 mm)",
        "NVMe heatsink pin size across (pins flush with the edges)",
    ),
    P(
        "nv_py",
        "(nv_l - (nv_ny / 1 mm - 1) * nv_g) / (nv_ny / 1 mm)",
        "NVMe heatsink pin size along",
    ),
    P("pi_top", "-6.723 mm", "Pi 5 board top face"),
    P(
        "cool_top",
        "0.476 mm",
        "L2 standoff underside = top of the cooler corner bosses",
    ),
    P("cool_zt", "cool_top + 4 mm", "cooler pin tops (1 mm under the B12 board)"),
    P("boss_d", "6 mm", "cooler corner boss diameter (Pi mounting pad)"),
    P("poe_x", "-17.67 mm", "Pi PoE header centre x (window in the cooler)"),
    P("poe_y", "-18.2 mm", "Pi PoE header centre y"),
    P("poe_s", "6 mm", "cooler window round the PoE header"),
    CH("cool_ped", "2.2 mm"),
    CH("cool_base", "2 mm"),
    CH("cool_pin", "cool_zt - cool_z0 - cool_ped - cool_base"),
    P(
        "cool_nx",
        "floor((cool_x1 - cool_x0 - cool_pw) / cool_p) + 1",
        "cooler pins across",
    ),
    P(
        "cool_ny",
        "floor((cool_y1 - cool_y0 - cool_pw) / cool_p) + 1",
        "cooler pins along",
    ),
    P(
        "cool_sx",
        "(cool_x1 - cool_x0 - cool_pw) / (cool_nx - 1)",
        "cooler pin pitch across (flush edges)",
    ),
    P(
        "cool_sy",
        "(cool_y1 - cool_y0 - cool_pw) / (cool_ny - 1)",
        "cooler pin pitch along",
    ),
    {"command": "component.activate", "params": {"component": 0}},
    {"command": "component.create", "params": {"name": "Cooling"}},
    {"command": "component.activate", "params": {"component": "Cooling"}},
    # NVMe heatsink 1: base on the pad under the SSD, pins downward, flush with the edges
    box(
        "NvBase",
        "new",
        None,
        ["nv_x1 - nv_w/2", "nv_yc - nv_l/2", "nv_z - nv_pad - nv_base"],
        "nv_w",
        "nv_l",
        "nv_base",
        "NvmeHeatsink1",
    ),
    box(
        "NvPin",
        "join",
        "NvmeHeatsink1",
        ["nv_x1 - nv_w/2", "nv_yc - nv_l/2", "nv_z - nv_pad - nv_h"],
        "nv_px",
        "nv_py",
        "nv_h - nv_base + 0.01 mm",
    ),
    pattern(
        "NvPins",
        "NvPin",
        "nv_nx / 1 mm",
        "nv_px + nv_g",
        "nv_ny / 1 mm",
        "nv_py + nv_g",
    ),
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "NvSecond",
            "bodies": ["NvmeHeatsink1"],
            "join": False,
            "dir1": [1, 0, 0],
            "count1": 2,
            "spacing1": "nv_x2 - nv_x1",
            "body_name_template": "NvmeHeatsink{i}",
            "body_name_start": 2,
        },
    },
    # Pi cooler: pedestal on the SoC, base plate, flush pins, corner bosses down to the board
    box(
        "CoolPedestal",
        "new",
        None,
        ["soc_x - soc_s/2", "soc_y - soc_s/2", "cool_z0"],
        "soc_s",
        "soc_s",
        "cool_ped",
        "PiCooler",
    ),
    box(
        "CoolBase",
        "join",
        "PiCooler",
        ["cool_x0", "cool_y0", "cool_z0 + cool_ped"],
        "cool_x1 - cool_x0",
        "cool_y1 - cool_y0",
        "cool_base",
    ),
    box(
        "CoolPin",
        "join",
        "PiCooler",
        ["cool_x0", "cool_y0", "cool_z0 + cool_ped + cool_base - 0.01 mm"],
        "cool_pw",
        "cool_pw",
        "cool_pin + 0.01 mm",
    ),
    pattern("CoolPins", "CoolPin", "cool_nx", "cool_sx", "cool_ny", "cool_sy"),
]
for n, (x, y) in RODS.items():
    C.append(
        cyl(
            f"CoolBoss{n}",
            "join",
            [x, y, "pi_top"],
            "boss_d",
            "cool_top - pi_top",
        )
    )
C += [
    box(
        "CoolGpioSlot",
        "cut",
        "PiCooler",
        ["gpio_x0", "gpio_y0", "pi_top - 1 mm"],
        "cool_x1 - gpio_x0 + 1 mm",
        "gpio_y1 - gpio_y0",
        "cool_zt - pi_top + 2 mm",
    ),
    box(
        "CoolPoeWindow",
        "cut",
        "PiCooler",
        ["poe_x - poe_s/2", "poe_y - poe_s/2", "pi_top - 1 mm"],
        "poe_s",
        "poe_s",
        "cool_zt - pi_top + 2 mm",
    ),
]
for n, (x, y) in RODS.items():
    C += [
        cyl(
            f"CoolStandoff{n}",
            "cut",
            [x, y, "cool_top"],
            "cool_hole",
            "cool_zt - cool_top + 1 mm",
        ),
        cyl(
            f"CoolRodHole{n}",
            "cut",
            [x, y, "pi_top - 1 mm"],
            "d_rod",
            "cool_zt - pi_top + 2 mm",
        ),
    ]
C.append({"command": "component.activate", "params": {"component": 0}})
for n in ["NvmeHeatsink1", "NvmeHeatsink2", "PiCooler"]:
    C.append({"command": "measure", "params": {"body": n, "summary": True}})
json.dump({"commands": C}, open(T + "stage2.json", "w"))
print("stage2", len(C))
