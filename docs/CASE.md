# rbpi Case

The case for the rbpi node: Pi 5 + 52Pi B12 + Seeed dual M.2 HAT + Radxa Penta
SATA HAT (4× 2.5" SSD), two Noctua NF-A4x20 on a two-funnel duct, ZY12PDN 12 V
trigger. Parts list and wiring: [HARDWARE.md](HARDWARE.md). Later this case goes
into a small self-built rack (see [Rack](#rack-interface)).

Status (2026-12-08): **v3 modelled, not printed.** The design is complete:
parts, exports and renders are in `hardware/rbpi/`. See
[Open items](#open-items).

## Files

| Path                                     | What                                              |
| :--------------------------------------- | :------------------------------------------------ |
| `hardware/rbpi/rbpi-case.sc`             | SolidCraft design (v3, saved without cache)       |
| `hardware/rbpi/parts/`                   | part STEP of the stack (input, do not edit)       |
| `hardware/rbpi/build/stage*.py`          | generators of the v3 batch steps, in order        |
| `hardware/rbpi/export/*.3mf`             | one print file per part, laid on its print face   |
| `hardware/rbpi/export/acrylic-panel.dxf` | laser cut path of the acrylic panel               |
| `hardware/rbpi/export/rbpi-case.step`    | case and cooling bodies                           |
| `hardware/rbpi/renders/`                 | iso, front, back, top, acrylic, exploded, section |

`git diff` on the `.sc` file needs the textconv driver (`.gitattributes`):
`git config diff.solidcraft.textconv "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli textconv"`.

To rebuild from scratch: `python3 hardware/rbpi/build/stageN.py <dir>` writes
`v3_stageN.json` into `<dir>`. Run the files in order as SolidCraft batches.
Before stage 1: `file.new`, `file.insert_step` of `parts/rbpi-parts.step`
(name `rbpi-parts`), `file.save_as`. Stage 1 unlocks it and removes the old
shroud and heatsink bodies.

## Requirements (owner, 2026-12-08)

1. Easy and quick to assemble.
2. Easy to print (MK4S, no supports).
3. Acrylic on the left side (-X) to see in.
4. Tight fit for airflow.
5. One design language: industrial, utilitarian, slightly rounded corners. One
   radius, not 1 mm here and 1.5 mm there.
6. Parametric: a change is one parameter edit.
7. Model the missing parts: Pi 5 copper cooler, NVMe heatsinks.
8. Everything connects through the four rods in the Pi mounting holes.

No organic or generative parts.

## Axes and reference

World axes come from the part STEP (`parts/rbpi-parts.step`), so the parts need
no move. +Y = back (fans), -Y = front (ports), +Z = up. -X = acrylic side (no
HAT pins), +X = cable side (GPIO).

| Reference                  | Value                                |
| :------------------------- | :----------------------------------- |
| Rods (Pi holes), x         | -23.688 / 25.312                     |
| Rods, y                    | -18.205 / 39.795                     |
| Leg bottom (floor top)     | z -34.0                              |
| Rod top                    | z 141.3                              |
| Pi PCB                     | z -8.1 … -6.7, y -41.7 … 43.3        |
| Port faces (USB, Ethernet) | y -45.0                              |
| B12 PCB underside          | z 5.5 (gap above Pi: 12.2)           |
| Seeed HAT PCB              | z -13.5 … -12.1 (SSDs hang below it) |
| 2.5" drives                | z 29.3 … 129.8, y -28.0 … 41.9       |
| Stack x extent             | -28.8 … 28.8                         |

The STEP has no Penta HAT PCB body (only its standoffs and SATA plugs) and old
3 mm NVMe heatsinks. v3 removes the old heatsinks and the owner's shroud bodies
(feature `RemoveOldShroudsAndHeatsinks`).

## Architecture

**Rods carry floor and lid. Walls slide into grooves between them.**

| Part          | Make  | Size (mm)              | Volume (cm³) | Print face        |
| :------------ | :---- | :--------------------- | -----------: | :---------------- |
| Floor         | print | 74.1 × 95.2 × 4        |         25.9 | underside         |
| Lid           | print | 74.1 × 95.2 × 4        |         26.3 | top               |
| Front panel   | print | 70.1 × 169.2 (+ rails) |         19.1 | outer face        |
| Side panel +X | print | 86.1 × 169.2 × 2.4     |         21.5 | outer face        |
| Fan duct      | print | 70.1 × 169.2 × 27.8    |         30.9 | flange front face |
| Acrylic -X    | laser | 86.1 × 169.2 × 3       |            — | —                 |

Outside: 74.1 wide, 173.5 high (floor underside to lid top), 118.6 deep without
fans, 139.7 with fans. Printed total ≈ 124 cm³ (≈ 160 g PETG solid, less with
infill).

- **Floor**: plate under the rod legs. Rod holes with a counterbore from below
  (`d_cb`) for an M2.5 nut or screw head. Perimeter groove for the walls. 4× M3
  heat-set inserts underneath for the rack (`ins_in` from the wall faces).
- **Lid**: plate on the rods, held by a nut below and a nut above. The same
  groove underneath.
- **Front panel**: port cut-outs (RJ45, both USB stacks, Penta HAT connectors,
  USB-C). Vent slots above the HAT connectors. Two rails on the inner face hold
  the ZY12PDN board; the USB-C face is flush with the outer face.
- **Side panel +X**: vent slots over the full height.
- **Acrylic panel -X**: plain sheet in the grooves, no holes, no screws.
- **Fan duct**: the back wall. A flange in the grooves with two mouths. The
  mouths split the inner section in two halves. Each half goes through a lofted
  funnel to a 40 mm fan plate (`fan_s` 32 screw pattern, bore `fan_bore`). The
  funnel slope is 45° (`duct_l` follows from the section), so it prints
  flange-down without supports. A cable hole (`d_cable`) on the +X side of each
  funnel. The fans sit on their Noctua anti-vibration pads (`fan_gap`).
- **Cooling parts** (reference, not printed): Pi 5 copper pin-fin cooler, 2×
  NVMe pin-fin heatsinks, all parametric.

Airflow: the fans pull. Air comes in through the front and +X slots, passes the
boards and drives, and leaves through the two funnels.

Design language: one corner radius `r` for every corner in plan view (plates,
cut-outs, slot ends: `slot_w` = 2 `r` + 0.4). One wall `wall`, one plate
thickness `plate_t`, one groove depth `groove_d`, one fit clearance `clr`. Port
cut-outs grow by `port_m`, so a square port clears the `r` corners.

Appearances in the design: graphite PETG `#2b2d30`, clear acrylic, copper.
Exploded view: `Assembly`.

## Assembly

Target: 10 minutes, one screwdriver, one 5 mm nut driver.

1. Build the stack on the rods. Slide the ZY12PDN into the front panel rails
   from behind.
2. Push the front panel over the ports.
3. Lower stack + front panel onto the floor: legs on the rod holes, panel in the
   front groove. 4 nuts or screws from below.
4. Screw the fans to the duct (pads between). Slide the +X panel, the acrylic
   and the fan duct into the floor grooves.
5. Set the 4 lower lid nuts at `z_lid`, drop the lid on (the grooves catch all
   walls), 4 nuts on top.

## Bill of materials (case only)

| Qty | Part                                                  |
| --: | :---------------------------------------------------- |
|  12 | M2.5 hex nut (4 floor, 8 lid)                         |
|   4 | M3 heat-set insert, short (3 mm), rack mount          |
|   8 | fan screws (Noctua box) or M3 self-tapping, pilot 2.8 |
|   1 | acrylic 3 mm, 86.1 × 169.2, laser cut (DXF)           |
|   — | PETG ≈ 160 g                                          |

## Parameters

Change a value in SolidCraft (Parameters) or with `parameters.change`. All
features follow. Main parameters:

| Name                               | Value        | Meaning                                       |
| :--------------------------------- | :----------- | :-------------------------------------------- |
| `r`                                | 2            | the one corner radius                         |
| `wall`                             | 2.4          | printed wall and panel thickness              |
| `plate_t`                          | 4            | floor and lid thickness                       |
| `groove_d`                         | 2            | groove depth in floor and lid                 |
| `clr`                              | 0.3          | fit clearance (grooves, cut-outs, slides)     |
| `rim`                              | 2            | plate border outside the walls                |
| `t_acr`                            | 3            | acrylic thickness (2–5)                       |
| `in_xn`, `in_xp`                   | 30.5 / 34.2  | inner faces -X / +X                           |
| `y_port`                           | -45          | port faces = front panel outer face           |
| `y_bi`                             | 43.8         | duct flange front face (`y_pcb` + 0.5)        |
| `z_floor`                          | -34          | floor top = leg bottom                        |
| `z_lid`                            | 131.5        | lid underside (`z_drive` + 1.7)               |
| `fan`, `fan_s`, `fan_t`            | 40 / 32 / 20 | fan size, screw spacing, depth                |
| `fan_pt`, `fan_bore`, `fan_gap`    | 4 / 38 / 0.5 | fan plate, bore, pad gap                      |
| `duct_l`                           | 25.4         | flange to fan plate (derived: 45° funnels)    |
| `slot_w`, `slot_l`, `slot_p`       | 4.4 / 24 / 7 | vent slot width, length, pitch                |
| `vent_m`                           | 6            | vent field margin; slot counts are derived    |
| `d_rod`, `nut_af`, `nut_h`         | 2.9 / 5 / 2  | M2.5 rod hole and nut                         |
| `d_insert`, `l_insert`             | 4 / 3        | M3 heat-set insert hole                       |
| `pd_*`, `usbc_in`                  | —            | ZY12PDN board, rails, USB-C inset (0 = flush) |
| `eth_*`, `usb_*`, `hat_*`, `pdc_*` | —            | port cut-out edges                            |
| `nv_*`                             | 67 / 16 / 6  | NVMe heatsink L / W / H                       |
| `cool_*`                           | —            | Pi cooler (see below)                         |

## Cooling parts (research 2026-12-08)

- **NVMe heatsink** (HARDWARE.md #7): pure copper, pin fins, 4 columns × 17
  rows. Shop drawing: **16 × 67 mm**; height 6 mm (variant bought). Source:
  owner's AliExpress order snapshot (`.private/nvme-heatsink.png`).
- **Pi 5 cooler** (HARDWARE.md #8): SHCHV "Raspberry Pi 5 Active Cooler Pure
  Copper Heatsink", variant without fan, acrylic base plate. Pin-fin block over
  the board, open over the USB/Ethernet end, slot for the GPIO header, window
  for the PoE header. The shop page has no dimensions
  (`.private/pi-heatsink.png`). The model uses a 2.2 pedestal, 2 base, 3 pins
  (7.2 total) and the footprint from the photos.

## Checks (2026-12-08)

- Interference: every case part against every other body (stack, fans, cooling
  parts, other case parts): 0.
- All sketches at 0 degrees of freedom.
- All five printed parts have a print face; the 3MF files lie on it.

## Open items

- **Owner: measure the Pi cooler** with calipers (footprint, base, pin height)
  and set `cool_*`. Confirm the NVMe heatsink height (`nv_h`).
- Test print one corner of floor + panel first to check `clr` on the MK4S.
- The +X slots let some air bypass the drives. If the drives run warm, lower the
  side vent field top (`sv_z1`) or close the slots.
- The rods stand 5.8 mm above the lid. Shorten them, or use cap nuts.

## Rack interface

Height 173.5, below 4U (177.8). 4× M3 inserts in the floor underside. The rack
(Zyxel AX7501, Razer Blade, Hue bridge, switch) is not designed yet.

## History

- 2026-12-07: v1. One shell with Voronoi on all faces. Rejected: Voronoi with no
  purpose.
- 2026-12-08: v2. Inner box + edge-bar cage + organic fan arms. Rejected: gaps
  next to the shrouds, unclear assembly, USB-C sticks out, organic parts.
- 2026-12-08: v3. New parametric design: floor and lid on the rods, walls in
  grooves, two-funnel fan duct, modelled cooling parts.
