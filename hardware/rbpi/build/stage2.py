import json
import sys

T = (sys.argv[1] if len(sys.argv) > 1 else ".") + "/"
px = "(nv_w / (nv_nx / 1 mm))"
py = "(nv_l / (nv_ny / 1 mm))"
C = [
    {"command": "component.create", "params": {"name": "Cooling"}},
    {"command": "component.activate", "params": {"component": "Cooling"}},
    # NVMe heatsink 1: base on the pad under the SSD, pins downward
    {
        "command": "solid.box",
        "params": {
            "name": "NvBase",
            "body_name": "NvmeHeatsink1",
            "operation": "new",
            "corner": ["nv_x1 - nv_w/2", "nv_yc - nv_l/2", "nv_z - nv_pad - nv_base"],
            "length": "nv_w",
            "width": "nv_l",
            "height": "nv_base",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "NvPin",
            "operation": "join",
            "targets": ["NvmeHeatsink1"],
            "corner": [
                f"nv_x1 - nv_w/2 + {px}*0.2",
                f"nv_yc - nv_l/2 + {py}*0.2",
                "nv_z - nv_pad - nv_h",
            ],
            "length": f"{px}*0.6",
            "width": f"{py}*0.6",
            "height": "nv_h - nv_base + 0.01 mm",
        },
    },
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "NvPins",
            "features": ["NvPin"],
            "join": True,
            "dir1": [1, 0, 0],
            "count1": "nv_nx / 1 mm",
            "spacing1": px,
            "dir2": [0, 1, 0],
            "count2": "nv_ny / 1 mm",
            "spacing2": py,
        },
    },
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
    # Pi cooler
    {
        "command": "solid.box",
        "params": {
            "name": "CoolPedestal",
            "body_name": "PiCooler",
            "operation": "new",
            "corner": ["soc_x - soc_s/2", "soc_y - soc_s/2", "cool_z0"],
            "length": "soc_s",
            "width": "soc_s",
            "height": "cool_ped",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "CoolBase",
            "operation": "join",
            "targets": ["PiCooler"],
            "corner": ["cool_x0", "cool_y0", "cool_z0 + cool_ped"],
            "length": "cool_x1 - cool_x0",
            "width": "cool_y1 - cool_y0",
            "height": "cool_base",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "CoolPin",
            "operation": "join",
            "targets": ["PiCooler"],
            "corner": [
                "cool_x0 + (cool_p - cool_pw)/2",
                "cool_y0 + (cool_p - cool_pw)/2",
                "cool_z0 + cool_ped + cool_base - 0.01 mm",
            ],
            "length": "cool_pw",
            "width": "cool_pw",
            "height": "cool_pin + 0.01 mm",
        },
    },
    {
        "command": "solid.pattern.rectangular",
        "params": {
            "name": "CoolPins",
            "features": ["CoolPin"],
            "join": True,
            "dir1": [1, 0, 0],
            "count1": "floor((cool_x1 - cool_x0) / cool_p)",
            "spacing1": "cool_p",
            "dir2": [0, 1, 0],
            "count2": "floor((cool_y1 - cool_y0) / cool_p)",
            "spacing2": "cool_p",
        },
    },
    {
        "command": "solid.box",
        "params": {
            "name": "CoolGpioSlot",
            "operation": "cut",
            "targets": ["PiCooler"],
            "corner": ["gpio_x0", "gpio_y0", "cool_z0 - 1 mm"],
            "length": "cool_x1 - gpio_x0 + 1 mm",
            "width": "gpio_y1 - gpio_y0",
            "height": "cool_ped + cool_base + cool_pin + 2 mm",
        },
    },
]
for n, (x, y) in {
    "FL": ("rod_xl", "rod_yf"),
    "FR": ("rod_xr", "rod_yf"),
    "BL": ("rod_xl", "rod_yb"),
    "BR": ("rod_xr", "rod_yb"),
}.items():
    C.append(
        {
            "command": "solid.cylinder",
            "params": {
                "name": f"CoolRodHole{n}",
                "operation": "cut",
                "targets": ["PiCooler"],
                "diameter": "cool_hole",
                "height": "cool_ped + cool_base + cool_pin + 2 mm",
                "base": [x, y, "cool_z0 - 1 mm"],
                "axis": "Z",
            },
        }
    )
C.append({"command": "component.activate", "params": {"component": 0}})
C.append(
    {
        "command": "measure",
        "params": {
            "items": [
                {"type": "body", "name": n}
                for n in ["NvmeHeatsink1", "NvmeHeatsink2", "PiCooler"]
            ]
        },
    }
)
json.dump({"commands": C}, open(T + "v3_stage2.json", "w"))
