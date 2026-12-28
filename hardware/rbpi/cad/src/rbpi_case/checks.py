"""Checks of the open design: features in error, outside size, interference of the case parts."""

from __future__ import annotations

from .session import Session

SIZE = {"case_w": 0, "case_l": 1, "case_h": 2}  # parameter: axis
OWN = [  # every body the case adds to the stack
    "Base", "Lid", "SidePanel", "Frame", "FanDuct", "AcrylicPanel", "FrontPanel", "PiCooler",
    "NvmeHeatsink1", "NvmeHeatsink2", "NvPad1", "NvPad2", "Fan1LeadA", "Fan1LeadB", "Fan2LeadA",
    "Fan2LeadB", "FanSplice", "PiFanLead", "FanPlug", "PowerLead12V", "PowerLeadGnd", "MolexPlug",
]  # fmt: skip
SOFT = ("Lead", "Splice", "Plug")  # cables and heat shrink: they join or touch by design
SOFT_MM3 = 0.5
PRESS = {  # pairs that press on each other by design: largest shared volume
    ("Base", "FrontPanel"): 0.3,  # crush ribs
    ("Base", "AcrylicPanel"): 0.3,
    ("Base", "SidePanel"): 0.3,
    ("Frame", "FanDuct"): 5,  # preload of the four snap arms
    ("Frame", "fan pad"): 6,  # posts on the rubber pads of the fans
}


def run(s: Session, log=print) -> bool:
    ok = True
    for f in s.timeline():
        if f.get("error"):
            ok = False
            log(f"  FAIL feature {f['name']}: {f['error']}")

    values = {p["name"]: p["value"] for p in s.call("parameters.list", {})["parameters"]}
    box = s.call("component.properties", {"component": "Enclosure"})["total"]["bbox"]
    for name, axis in SIZE.items():
        size = box["max"][axis] - box["min"][axis]
        good = abs(size - values[name]) < 0.01
        ok &= good
        log(f"  {'ok  ' if good else 'FAIL'} {name}: {size:.2f} mm (parameter {values[name]:.2f})")

    r = s.call("inspect.interference", {"bodies": OWN, "against": "*"})
    for x in r["interferences"]:
        a, b, v = x["a"], x["b"], x["volume_mm3"]
        if v < 0.01 or any(n.startswith(("Fit", "Smooth")) for n in (a, b)):  # helper bodies of stage v9
            continue
        if "AVP9" in str(x.get("b_part")):
            b = "fan pad"
        press = v < PRESS.get((a, b), PRESS.get((b, a), 0))
        soft = v < SOFT_MM3 and any(k in n for k in SOFT for n in (a, b))
        ok &= soft or press
        log(f"  {'soft' if soft else 'fit ' if press else 'FAIL'} {a} and {b} share {v:.2f} mm³")
    if r.get("unchecked"):
        pairs = {f"{x['a_part']['component']} / {x['b_part']['component']}" for x in r["unchecked"]}
        log(f"  not checked (open vendor shell): {', '.join(sorted(pairs))}")
    log(f"  {r['checked']} pairs of bodies checked: {'passed' if ok else 'FAILED'}")
    return ok
