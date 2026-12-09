# rbpi Case

The case for the rbpi node: Pi 5 + 52Pi B12 + Seeed dual M.2 HAT + Radxa Penta
SATA HAT (4× 2.5" SSD), two Noctua NF-A4x20 in two shrouds, ZY12PDN 12 V
trigger, 4-pin PWM Y-splitter. Parts list and wiring: [HARDWARE.md](HARDWARE.md).
Later this case goes into a small self-built rack (see
[Rack](#rack-interface)).

Status (2026-12-09): **v6 modelled, not printed.** The design is complete:
parts, exports and renders are in `hardware/rbpi/`. See
[Open items](#open-items).

## Files

| Path                                     | What                                                                |
| :--------------------------------------- | :------------------------------------------------------------------ |
| `hardware/rbpi/rbpi-case.sc`             | SolidCraft design (v6, saved without cache)                         |
| `hardware/rbpi/parts/`                   | part STEP of the stack (input, do not edit)                         |
| `hardware/rbpi/build/stage1.py`, `2`     | generators: parameters, parts clean-up, cooling parts               |
| `hardware/rbpi/build/v6.py`              | generator of the v6 enclosure, cabling, hardware, looks             |
| `hardware/rbpi/export/*.3mf`             | one print file per part, laid on its print face                     |
| `hardware/rbpi/export/acrylic-panel.dxf` | laser cut path of the acrylic panel                                 |
| `hardware/rbpi/export/rbpi-case.step`    | case, cabling and cooling bodies (no rods: stock parts)             |
| `hardware/rbpi/renders/`                 | iso, front, back, top, acrylic, exploded, usbc, lid, shroud, cables |

`git diff` on the `.sc` file needs the textconv driver (`.gitattributes`):
`git config diff.solidcraft.textconv "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli textconv"`.

To rebuild from scratch:

1. `file.new`, `file.insert_step` of `parts/rbpi-parts.step` (name
   `rbpi-parts`), `file.save_as`.
2. `python3 hardware/rbpi/build/stage1.py <dir>` and `stage2.py <dir>` write
   `v3_stage1.json` and `v3_stage2.json`. Run them as SolidCraft batches.
3. `python3 hardware/rbpi/build/v6.py <dir> --fresh` writes
   `v4_stage0.json` … `v4_stage7.json`. Run them in order: 0, 3, 4, 5, 6, 6b, 7.
4. Export: one `file.export_3mf` per printed body with
   `lay_on_print_faces: true`, `sketch.export_dxf` of `AcrylicCutPath`,
   `file.export_step`.

The modelled threads (stage 6b) make every full rebuild take about 5 min. For
edits, suppress the 12 `Thread*` features first and turn them on at the end.
Render from a copy saved with `cache: true`, or each render rebuilds the
threads.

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

v4 feedback (owner, 2026-12-08), all done in v4:

- Shield the fans. Put the fan cables and the Y-splitter inside.
- No vents in the +X side: that side is mostly blocked. Pull air in through the
  top and the bottom.
- No cut-out for the Penta power plug: the 12 V cable goes to it from inside.
- The ZY12PDN board must not stick out of the case.
- No slits in the back of the funnels: all air must come through the case.
- Less "simple box": USB-C in the base, stands under the base.
- Threaded rods, cut to the correct length.

v5 feedback (owner, 2026-12-09), all done in v5:

- Shrouds as in the owner's first version: an inner funnel for the air and an
  outer shell with a sleeve around each fan. Keep the two equal funnels.
- No side walls around the shrouds: a skeleton frame at the back holds them.
- Hold the cables: fans → Y-splitter → Pi fan header.
- Lid nuts inset into the lid.
- Tighter USB-C opening.
- Rack: the case lies on its +X side (the side without acrylic).

v6 feedback (owner, 2026-12-09), all done in v6:

- Shrouds with an outer cone and an inner cone, round inside for airflow.
- No box between the fans (the v5 splitter sleeve).
- Model the cabling.
- Shield the back of the fans.
- Align the USB-C port with a Pi port.
- The two shrouds meet on one edge, not on a face: the top of the lower shroud
  ends where the bottom of the upper shroud starts, at the wide end.

## Axes and reference

World axes come from the part STEP (`parts/rbpi-parts.step`), so the parts need
no move. +Y = back (fans), -Y = front (ports), +Z = up. -X = acrylic side (no
HAT pins), +X = cable side (GPIO).

| Reference                  | Value                                |
| :------------------------- | :----------------------------------- |
| Rods (Pi holes), x         | -23.688 / 25.312                     |
| Rods, y                    | -18.205 / 39.795                     |
| Base top (`z_floor`)       | z -34.0                              |
| Pi PCB                     | z -8.1 … -6.7, y -41.7 … 43.3        |
| Port faces (USB, Ethernet) | y -45.0                              |
| B12 PCB underside          | z 5.5 (gap above Pi: 12.2)           |
| Seeed HAT PCB              | z -13.5 … -12.1 (SSDs hang below it) |
| Penta HAT front edge       | y -43.74                             |
| 2.5" drives                | z 29.3 … 129.8, y -28.0 … 41.9       |
| Stack x extent             | -28.8 … 28.8                         |

The STEP has no Penta HAT PCB body (only its standoffs and SATA plugs) and old
3 mm NVMe heatsinks. Stage 1 removes the old heatsinks and the owner's shroud
bodies. Stage 6 removes the STEP's plain rods (`RemoveStepRods`).

## Architecture

**The rods carry base and lid. All walls slide into grooves between them. At
the back, two shrouds hang on the duct flange; the back frame locates their fan
sleeves in collars and guards the fans.**

| Part          | Make  | Size (mm)           | Volume (cm³) | Print face        |
| :------------ | :---- | :------------------ | -----------: | :---------------- |
| Base          | print | 74.1 × 143.1 × 16   |         92.9 | top (upside down) |
| Lid           | print | 74.1 × 143.1 × 4    |         33.6 | top (upside down) |
| Front panel   | print | 70.1 × 169.7 × 2.4  |         19.7 | outer face        |
| Side panel +X | print | 86.1 × 169.7 × 7.2  |         35.7 | outer face        |
| Fan duct      | print | 70.1 × 169.7 × 48.7 |        104.5 | flange front face |
| Back frame    | print | 70.1 × 169.7 × 5.4  |         24.8 | outer face        |
| Acrylic -X    | laser | 86.1 × 169.7 × 3    |            — | —                 |

Outside: 74.1 wide, 143.1 deep, 186 high (stand bottom to lid top; the rods end
flush with the lid). Printed total ≈ 311 cm³ (≈ 395 g PETG solid, much less
with infill).

- **Base**: 10 mm plate (`base_t`) under the rod legs, on four stands
  (`foot_s` square, `foot_h` high). Rod holes with a counterbore from below for
  a nut. Grooves for the front panel, the side panels (to the flange), the
  flange and the back frame. A pocket for the ZY12PDN at the front: the board
  drops in from above, the bottom edge of the front panel holds it down. The
  USB-C port is centred under the inner USB stack of the Pi (`usb_jx`, x 1.88):
  the Ethernet port and the outer USB stack sit over the rod nuts. The
  USB-C receptacle sits 0.5 mm (`usbc_rec`) behind the base front face, in an
  opening 0.3 mm (`clr`) larger than the receptacle on each side. The base front
  face follows the receptacle (`y_case0`). Vent slots behind and next to the
  board. An M3 insert in each stand, two M3 inserts in the +X face (rack).
- **Lid**: plate on the rods, held by a nut below and a nut above. The top nuts
  sit in counterbores (`d_lcb`, room for a 5 mm nut driver), flush with the lid
  top; the rods end flush too. The same grooves underneath. Vent slots over the
  stack.
- **Front panel**: port cut-outs for RJ45 and both USB stacks only. Vent slots
  above them. A pocket in the inner face (`PentaRelief`) clears the Penta HAT
  front edge. No HAT cut-out: the Molex power socket is fed from inside, the
  eSATA port is covered.
- **Side panel +X**: no vents. Four cable clips on the inner face hold the Pi
  fan lead: down at the back, then forward at Pi level to the Pi fan header
  (front +X corner of the Pi). Each clip channel fits a 2 mm lead.
- **Acrylic panel -X**: plain sheet in the grooves, no holes, no screws.
- **Fan duct** (two shrouds on one flange): a flange in the grooves at `y_bi`.
  Each shroud has an outer cone and an inner cone. The outer cone runs from its
  mouth (one half of the inner case section) to a square sleeve (`sl` = fan + 2
  `clr` + 2 `wall`). The two mouths share one edge at `z_mid`: the top of the
  lower shroud ends where the bottom of the upper shroud starts. Behind that
  edge the two outer cones open a V-shaped gap. The inner cone is round and
  coaxial with its fan: a `d_in` circle (59.9, tangent to the side walls) at
  the flange to the `fan_bore` circle (38) at the fan plate, about 30° half
  angle. The space between the outer and the inner cone is solid in the model;
  the slicer fills it with infill. The outer walls are at 45° or less, so the
  duct prints flange-down without supports. The sleeve holds the fan and ends at
  the frame (`y_gi`). A notch (`cab_w`) in each sleeve wall that faces the gap
  lets the fan lead out; the notch is open to the back end, so the lead drops
  in. Two rails (`cr_h`) on the lower sleeve hold the Y-splitter; they start
  on the 45° cone wall, so they print without overhang. A cable hole
  (`d_cable`, at `ch_x`) through the flange at the +X end of the shared edge
  takes the splitter lead into the case.
- **Back frame**: a plate in the back grooves of base and lid. Two square
  collars (`col_d` deep) on the inner face locate the sleeve ends. A guard of
  `g_nx` slots (`g_l` long) over each fan. One window between the collars
  shows the splitter and the cables.
- **Cabling** (modelled, not printed): the splitter body (`sp_w` × `sp_l` ×
  `sp_h`) on the lower sleeve, two 3 mm fan leads (`cab_d`) from the sleeve
  notches to the back of the splitter, one 2 mm lead (`pil_d`) from the
  splitter front through the flange hole, down through clips A and B, forward
  through clips C and D, and down onto the Pi fan header (`hdr_*`), in front of
  the cooler edge. The paths are 3D splines and lines with parameter
  expressions: they follow the duct, the clips and the header.
- **Hardware**: 4 M2.5 threaded rods in two parts each (arm above the stack,
  leg below it), modelled threads, 16 M2.5 nuts.
- **Cooling parts** (reference, not printed): Pi 5 copper pin-fin cooler, 2×
  NVMe pin-fin heatsinks, all parametric.

Airflow: the fans pull. Air comes in through the base slots, the lid slots and
the front slots, passes the boards and drives, goes through the two funnels and
the fans, and leaves through the back frame. The flange is the only way out of
the case.

Wiring: fan leads → sleeve notches → gap between the shrouds → Y-splitter (on
the lower sleeve) → splitter lead through the flange hole → clips on the +X
panel → Pi fan header. ZY12PDN 12 V output → Penta Molex socket (from inside).

Design language: one corner radius `r` for every corner in plan view (plates,
cut-outs, slot ends: `slot_w` = 2 `r` + 0.4). One wall `wall`, one plate
thickness `plate_t`, one groove depth `groove_d`, one fit clearance `clr`. Port
cut-outs grow by `port_m`, so a square port clears the `r` corners.

Appearances in the design: graphite PETG `#2b2d30`, clear acrylic, brass rods,
steel nuts, copper cooling parts, black cables. Exploded view: `Exploded`.

## Assembly

Target: 15 minutes, one 5 mm nut driver, a soldering iron for the inserts.

1. Press the M3 inserts into the stands and the base +X face (rack, optional).
2. Drop the ZY12PDN into the base pocket, USB-C into the opening. Connect its
   12 V lead to the Penta Molex socket.
3. Build the stack on the rods. Put the legs through the base: one nut in each
   counterbore below, one nut on the base top.
4. Slide the front panel into the front groove, over the ports. Its bottom edge
   holds the ZY12PDN.
5. Push each fan into its sleeve from the back, lead at the notch, and screw it
   from the back (through the fan) into the fan plate. Put the Y-splitter
   between the rails on the lower sleeve, plug in the fans, route its lead
   through the flange hole. Slide the duct into the base grooves.
6. Clip the splitter lead into the +X panel clips and plug it into the Pi fan
   header. Slide the +X panel, the acrylic and the back frame into the base
   grooves (the frame collars over the sleeve ends).
7. Set the 4 lower lid nuts at `z_lid`, drop the lid on (the grooves catch all
   walls), 4 nuts into the counterbores on top.

## Bill of materials (case only)

| Qty | Part                                                   |
| --: | :----------------------------------------------------- |
|   4 | M2.5 threaded rod, 104.7 mm (arm, `arm_z1` - `arm_z0`) |
|   4 | M2.5 threaded rod, 29.5 mm (leg, `leg_z1` - `leg_z0`)  |
|  16 | M2.5 hex nut (8 base, 8 lid)                           |
|   6 | M3 heat-set insert, short (3 mm), rack mount           |
|   8 | M3 × 25 self-tapping, through the fan, pilot 2.8       |
|   1 | 4-pin PWM Y-splitter (≤ 12 × 20 × 7 body)              |
|   1 | acrylic 3 mm, 86.1 × 169.7, laser cut (DXF)            |
|   — | PETG ≈ 395 g solid (less with infill)                  |

The rod lengths replace the STEP rods. The legs end in the L0 standoffs, the
arms start on the L4 standoffs.

## Parameters

Change a value in SolidCraft (Parameters) or with `parameters.change`. All
features follow. Main parameters:

| Name                            | Value         | Meaning                                         |
| :------------------------------ | :------------ | :---------------------------------------------- |
| `r`                             | 2             | the one corner radius                           |
| `wall`                          | 2.4           | printed wall and panel thickness                |
| `plate_t`                       | 4             | lid thickness                                   |
| `base_t`                        | 10            | base thickness (holds the ZY12PDN)              |
| `foot_h`, `foot_s`              | 6 / 14        | stand height and size                           |
| `groove_d`                      | 2             | groove depth in base and lid                    |
| `clr`                           | 0.3           | fit clearance (grooves, cut-outs, slides)       |
| `rim`                           | 2             | plate border outside the walls                  |
| `t_acr`                         | 3             | acrylic thickness (2–5)                         |
| `in_xn`, `in_xp`                | 30.5 / 34.2   | inner faces -X / +X                             |
| `y_port`                        | -45           | port faces = front panel outer face             |
| `y_bi`                          | 43.8          | duct flange front face (`y_pcb` + 0.5)          |
| `y_gi`, `y_go`                  | 92.5 / 94.9   | back frame faces (sleeve end = `y_gi`)          |
| `col_d`, `g_l`, `g_nx`          | 3 / 36 / 5    | frame collar depth, fan guard slots             |
| `sl`, `fb`                      | 45.4 / 6      | fan sleeve outer size, frame border width       |
| `cab_w`, `cab_x`                | 4 / 13.85     | fan lead notch in the sleeves                   |
| `clip_h`, `clip_c`, `clip_l`    | 4.8 / 3.5 / 5 | +X panel cable clips                            |
| `z_floor`                       | -34           | base top = leg seat                             |
| `z_lid`                         | 132           | lid underside (`z_drive` + 2.2, room for nuts)  |
| `fan`, `fan_s`, `fan_t`         | 40 / 32 / 20  | fan size, screw spacing, depth                  |
| `fan_pt`, `fan_bore`, `fan_gap` | 4 / 38 / 0.5  | fan plate, bore, pad gap                        |
| `duct_l`                        | 22.8          | flange to fan plate (derived: 45° outer cones)  |
| `d_in`                          | 59.9          | inner cone diameter at the flange               |
| `sp_w`, `sp_h`, `sp_l`, `cr_h`  | 12/7/20/4     | splitter body, rail height                      |
| `d_cable`, `ch_x`               | 5.5 / 30      | splitter lead hole in the flange                |
| `cab_d`, `pil_d`                | 3 / 2         | fan lead, Pi lead diameter                      |
| `hdr_x`, `hdr_y`, `hdr_z`       | —             | Pi fan header plug seat (lead end)              |
| `usb_jx`                        | 1.882         | inner USB stack centre = USB-C centre           |
| `slot_w`, `slot_l`, `slot_p`    | 4.4 / 24 / 7  | vent slot width, length, pitch                  |
| `vent_m`                        | 6             | vent field margin; slot counts are derived      |
| `d_rod`, `nut_af`, `nut_h`      | 2.9 / 5 / 2   | M2.5 rod hole and nut                           |
| `rod_d`, `d_lcb`                | 2.5 / 8.4     | rod, lid top counterbore                        |
| `arm_z0`, `leg_z1`              | —             | rod ends at the stack standoffs (from the STEP) |
| `d_insert`, `l_insert`          | 4 / 3         | M3 heat-set insert hole                         |
| `pd_*`, `usbc_*`                | —             | ZY12PDN pocket, USB-C opening and recess        |
| `eth_*`, `usb_*`, `pen_*`       | —             | port cut-outs, Penta HAT relief                 |
| `nv_*`                          | 67 / 16 / 6   | NVMe heatsink L / W / H                         |
| `cool_*`                        | —             | Pi cooler (see below)                           |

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

## Checks (2026-12-09, v6)

- Interference: every case part, cable and the splitter against every other
  body: 0. Left: 22 overlaps inside the vendor STEP models (Pi, Penta, ZY12PDN
  parts touching each other) and 4 of 1 mm³ where the modelled leg threads
  meet the base-top nuts (thread phase, not a fit problem; also in v5).
- All 52 sketches at 0 degrees of freedom.
- All six printed parts have a print face; the 3MF files lie on it.
- Fan duct is one closed body (104.5 cm³), cones open from mouth to fan.
- No feature in error.
- Flex test: `z_drive` +6 and `in_xp` +4 rebuild with no error; duct, frame,
  splitter and cables follow.

The generator `build/v6.py` holds every change made in the design. It was not
replayed on an empty design.

## Open items

- **Owner: measure the Pi cooler** with calipers (footprint, base, pin height)
  and set `cool_*`. Confirm the NVMe heatsink height (`nv_h`).
- Measure the Y-splitter body. If it is larger than 12 × 20 × 7, change `sp_*`.
- The fan duct is solid between the cones (104.5 cm³). Print it with low infill.
  Each fan lead leaves its fan at the notch side; turn the fan if it does not.
- Test print one corner of base + panel first to check `clr` on the MK4S.
- The eSATA port on the Penta is covered. Open a cut-out if it is ever needed.
- The base is solid 10 mm. Print it with low infill.
- Check the USB-C plug of your cable seats fully with the 0.5 mm recess. If
  not, set `usbc_rec` to 0.

## Rack interface

In the rack the case lies on its +X side (the side without acrylic). It rests
on the +X rims of base and lid (2 mm proud of the side panel). Height then 74.1:
fits 2U (88.9). Footprint 186 × 143.1: fits a 10" rack. Two M3 inserts in the
base +X face fix it to a shelf. The stand inserts stay for standing use. The
rack (Zyxel AX7501, Razer Blade, Hue bridge, switch) is not designed yet.

## History

- 2026-12-07: v1. One shell with Voronoi on all faces. Rejected: Voronoi with no
  purpose.
- 2026-12-08: v2. Inner box + edge-bar cage + organic fan arms. Rejected: gaps
  next to the shrouds, unclear assembly, USB-C sticks out, organic parts.
- 2026-12-08: v3. New parametric design: floor and lid on the rods, walls in
  grooves, two-funnel fan duct, modelled cooling parts. Rejected: open fans,
  side vents, slits in the funnels, ZY12PDN board out of the front.
- 2026-12-08: v4. Closed fan chamber with grille, splitter in the duct, base
  with stands and the USB-C port, vents in base and lid, threaded rods cut to
  length. Rejected: side walls around the fans, plain funnels.
- 2026-12-09: v5. Shrouds with fan sleeves (owner's first layout), skeleton back
  frame, cable notches and clips, lid nuts inset, tight USB-C opening, rack on
  the +X side. Rejected: square inner funnels, splitter box between the fans,
  open fan backs, shrouds meeting on a face.
- 2026-12-09: v6. Round inner cones, outer cones that meet on one edge,
  splitter on the lower sleeve, modelled cabling, fan guards and sleeve collars
  in the back frame, USB-C under the inner USB stack.
