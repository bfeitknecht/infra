# rbpi Case: design and build

The case for the rbpi node: Pi 5 + 52Pi B12 + Seeed dual M.2 HAT + Radxa Penta
SATA HAT (4× 2.5" SSD), two Noctua NF-A4x20 in two shrouds, ZY12PDN 12 V
trigger, a soldered fan harness. Parts list: [HARDWARE.md](HARDWARE.md). Build
steps and wiring: [Assembly](#assembly).
Later this case goes into a small self-built rack (see
[Rack](#rack-interface)).

Status (2026-12-11): **v7 modelled, not printed.** The design is complete:
parts, exports and renders are in `hardware/rbpi/`. See
[Open items](#open-items).

## Files

| Path                                  | What                                                                                                                                                                                                                                                      |
| :------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `hardware/rbpi/rbpi-case.sc`          | SolidCraft design (v7 stage 15, saved without cache)                                                                                                                                                                                                      |
| `hardware/rbpi/parts/`                | part STEP of the stack (input, do not edit)                                                                                                                                                                                                               |
| `hardware/rbpi/cad/`                  | `rbpi-case` tool (uv project): stages, exports, drawings, renders. See [Tool](#tool)                                                                                                                                                                      |
| `hardware/rbpi/export/*.3mf`          | one print file per printed part, laid on its print face                                                                                                                                                                                                   |
| `hardware/rbpi/export/*-panel.dxf`    | laser cut paths: acrylic side panel (-X) and acrylic front panel                                                                                                                                                                                          |
| `hardware/rbpi/export/rbpi-case.step` | case, cabling and cooling bodies (no rods: stock parts)                                                                                                                                                                                                   |
| `hardware/rbpi/drawings/`             | engineering drawings: `rbpi-case.pdf` (7 sheets, ISO A3) and one PNG per sheet                                                                                                                                                                            |
| `hardware/rbpi/renders/`              | technical: iso, front, back, top, bottom, acrylic, exploded, usbc, penta, lid, shroud, cables, leads, stack, cooler, `exploded.gif`, `exploded-back.gif`; product: `product-hero.png`, `product-back.png`, `product-exploded.png`, `product-exploded.gif` |

`git diff` on the `.sc` file needs the textconv driver (`.gitattributes`):
`git config diff.solidcraft.textconv "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli textconv"`.

### Tool

`hardware/rbpi/cad` is a uv project (Python and uv come from the flake). It
drives SolidCraft in a headless session (`solidcraft-cli mcp --headless`) one
command at a time, so a step can use an id that an earlier step made (a sketch,
a drawing view). Each heavy step runs alone and waits for free memory (16 GB
Mac, no swap). Run from `hardware/rbpi/cad` (or `just case <command>` from the
repo root). `solidcraft-cli` comes with the SolidCraft app, not the flake:

```nu
uv run rbpi-case drawings --save   # drawings/ (PDF, PNGs), drawing saved into the design: ~6 min
uv run rbpi-case export            # export/ (3MF, DXF, STEP): ~6 min
uv run rbpi-case stills            # renders/ technical stills: ~6 min (missing ones only; --only NAME… to redo)
uv run rbpi-case animation         # renders/exploded.gif, exploded-back.gif: ~25 min
uv run rbpi-case product           # renders/product-*: ~3 h (--stills-only: ~40 min)
uv run rbpi-case clean             # delete cad/.work (frame designs: about 7 GB)
```

`stills`, `animation` and `product` skip a PNG that exists: a stopped run goes
on where it was. Delete the old PNGs first to make them again. Intermediate
files go to `cad/.work` (gitignored).

To rebuild from scratch:

1. `file.new`, `file.insert_step` of `parts/rbpi-parts.step` (name
   `rbpi-parts`), `file.save_as`.
2. `uv run rbpi-case apply stage1 stage2 v7_stage0 … v7_stage15b --design <file>`.
   The order is in `rbpi_case.stages.v7.ORDER` (`uv run rbpi-case batches <dir>`
   prints it and writes each stage as JSON for `solidcraft-cli run`). Stages 0
   to 7 build v6; stages 8 and 8b apply the v7 changes; stage 9 sets the whole
   outer sizes, `r` 2.5 and the slotted grilles; stage 10 makes the shroud sides
   flush with the case sides; stage 11 runs the +X panel to the front, squares
   the acrylic and lengthens the back; 12 to 15 are the later rounds. The
   session fills the `<id:…>` and `<pos:…>` fields of 10b and 15b from the
   timeline. Suppress the `Thread*` features before stage 9 and turn them on
   after stage 11.

The modelled threads (stage 6b and the cooler threads of stage 15) make every
full rebuild take about 5 min. For edits, suppress the `Thread*` and
`CoolThread*` features first and turn them on at the end. Snapshots and renders
use a copy saved with `cache: true` (the tool makes it), or each one rebuilds
the threads.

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

v7 feedback (owner, 2026-12-09), all done in v7:

- No extra space on the +X side. The case is as tight on +X as on -X.
- The fan leads go through the inside of the stack, not in a lane outside it.
- Keep the panels clamped between base and lid.
- No large cable slit. A fan lead leaves the fan at its back face, not at its
  side: the leads run along the shrouds from there.
- The front window at the Penta HAT is only as large as the usable SATA port
  (not the Molex and not the small power header).
- The back grilles are the fan struts: one round opening per fan, as in the
  owner's first design. (Replaced by the next round: the round openings look
  bad.)

v7 second round (owner, 2026-12-09), all done in v7:

- No collision of the front panel with the Penta PCB, and no slot for it: give
  the length more room instead.
- `r` 2.5; fix the USB-C opening for it.
- Whole outer sizes (width, length, height). A few tenths of a millimetre more
  gap on each side are fine.
- Back grilles: slotted, rectangular cut-outs again (as in v6).
- The shrouds align snugly with the case: flat sides, flush with the side
  panels (owner's choice; not a full block up to lid and base).

v7 finishing touches (owner, 2026-12-09), all done in v7:

- The +X side panel runs to the front face, so the acrylic front has no sliver
  in front of it.
- The acrylic panels have square corners.
- More room at the back (back frame, back of base and lid), to bring out the
  shrouds.

v7 final round (owner, 2026-12-10), all done in v7 (generator stage 14):

- The back frame has no lead notch. The lead exit in each fan sleeve is a
  closed round hole.
- The Pi cooler has solid corners (pins merged, as on the real part): the L2
  hex standoff no longer cuts into the pins.
- All heatsinks copper coloured.
- No splitter, no inline plugs: both fan leads are cut to length and soldered
  to one JST-SH plug for the Pi fan header, in one heat-shrink splice. Only the
  wires in use are connected (one tach). Instructions in
  [Assembly](#assembly).

v7 last touches (owner, 2026-12-11), all done in v7 (generator stage 15):

- The +X side panel has square corners too: the plate fills the groove ends of
  base and lid, so no air leaks at its corners.
- The Pi cooler corners are as on the real part: solid copper with an M2.5
  thread through, no standoff pocket, no hex, no nut. The thread runs from the
  Pi to the 52Pi HAT (`hat_b`): the L1 studs screw in from below through the Pi,
  the L3 studs from above through the HAT. The L2 standoffs go. Outer corners round (`cb_r` 2.5; the edge takes
  2.7 at most).
- Engineering drawings of every part (`hardware/rbpi/drawings/`).
- `build/` is now the `rbpi-case` uv tool in `hardware/rbpi/cad`.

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
sleeves in collars. The fan leads go into the stack, to one heat-shrink splice
on the 52Pi HAT, and one lead goes on to the Pi fan header.**

| Part          | Make  | Size (mm)        | Volume (cm³) | Print face        |
| :------------ | :---- | :--------------- | -----------: | :---------------- |
| Base          | print | 73 × 155 × 16.7  |         78.1 | top (upside down) |
| Lid           | print | 73 × 155 × 4     |         28.1 | top (upside down) |
| Side panel +X | print | 6.5 × 90.9 × 170 |         37.3 | outer face        |
| Fan duct      | print | 69 × 58.4 × 170  |        231.9 | flange front face |
| Back frame    | print | 69 × 5.4 × 170   |         26.0 | outer face        |
| Acrylic -X    | laser | 87.7 × 170 × 3   |            — | —                 |
| Acrylic front | laser | 66.5 × 170 × 3   |            — | —                 |

Outside: **73 wide, 155 deep, 187 high** (stand bottom to lid top; the rods end
flush with the lid). These are parameters (`case_w`, `case_l`, `case_h`); the
gaps follow from them. v6 was 74.1 wide. Printed total ≈ 401 cm³ (≈ 510 g
PETG solid, much less with infill).

- **Width** (`case_w`): the gap from the Pi PCB to the inner side faces is the
  same on -X and +X (`x_gap`, 3.8). The +X gap between the stack and the side
  panel is only for the power pair.
- **Length** (`case_l`): the front panel stands `fr_gap` (0.5) in front of the
  Penta PCB edge, so it needs no slot. The Pi USB and Ethernet faces sit
  2.2 mm behind the panel outer face (`y_port` - `y_fo`). The slack goes behind
  the fans (`fan_air`, 3.1): room for the lead bends at the fan backs.
- **Height** (`case_h`): the slack goes to the stands (`foot_h`, 6.2).
- **Base**: 10.5 mm plate (`base_t`, set by the leg length) on four stands
  (`foot_s` square, `foot_h` high). Rod holes with a counterbore from below for
  a nut. Grooves for the front panel, the side panels (to the flange), the
  flange and the back frame. A pocket for the ZY12PDN at the front: the board
  drops in from above, the bottom edge of the front panel holds it down. The
  USB-C port is centred under the inner USB stack of the Pi (`usb_jx`, x 1.88):
  the Ethernet port and the outer USB stack sit over the rod nuts. The
  USB-C receptacle sits 0.5 mm (`usbc_rec`) behind the base front face, in an
  opening 0.3 mm (`clr`) larger than the receptacle on each side. Its corner
  radius is `usbc_r` (`r`, at most just under half the opening height: 2.3). Vent slots
  behind and next to the board. A large window (`win_m` margin to the sides)
  under the shrouds, from the flange groove to the back stands. An M3 insert in
  each stand (`ins_in` towards the middle in x and y), two M3 inserts in the +X
  face (rack).
- **Lid**: plate on the rods, held by a nut below and a nut above. The top nuts
  sit in counterbores (`d_lcb`, room for a 5 mm nut driver), flush with the lid
  top; the rods end flush too. The same grooves underneath. Vent slots over the
  stack, a large window over the shrouds (from 2 `win_m` behind the flange to the
  back stands). Four M3 inserts in the top, over the stand inserts: a second
  case or a rack part stands on them. `ins_in` keeps them clear of the panel and
  frame grooves underneath.
- **Front panel** (acrylic, laser cut): port cut-outs for RJ45 and both USB
  stacks and a window for the one usable Penta SATA port (`pen_x0` …
  `pen_x1`). The Penta PCB edge stays behind the panel. Square corners. It
  ends at the +X panel inner face (`in_xp` - `clr` / 2). The Molex socket (fed from above, inside) and the small power header stay
  covered. Vent slots above the ports.
- **Side panel +X**: runs from the front face (`y_fo`) to the flange, so its
  front edge closes the front corner. No vents. Two clips (`PwA`, `PwB`) on the inner face hold
  the power pair in the +X gap.
- **Acrylic panel -X**: plain sheet with square corners in the grooves, no
  holes, no screws.
- **Fan duct** (two shrouds on one flange): a flange in the grooves at `y_bi`.
  Each shroud has an outer shell and a round inner cone. The outer shell spans
  the full case width (`x_on` … `x_op`) from the flange to the sleeve: its
  sides are flat and flush with the side panels; only its top and bottom taper.
  The two mouths span the
  full inner width (`mo_xp` = 0) and share one edge at `z_split`: the top of
  the lower shroud ends where the bottom of the upper shroud starts. Behind that
  edge the outer shells open a V-shaped gap, open to both sides. The inner cone is coaxial with its
  fan and tapers to the `fan_bore` circle at the fan plate (`duct_a` 45°). The
  outer walls are at 45° or less, so the duct prints flange-down without
  supports. The sleeve (`sl`) holds the fan and ends at the frame (`y_gi`).
  Each sleeve has a closed round hole (`lh_d`, 5) through its wall at the lead
  exit of its fan (`fan_cx` from the fan axis), 1.5 mm in front of the sleeve
  end. The lead is threaded through before it is soldered. One lead hole (`cs_w` ×
  `cs_h`, at `gx`, `gy`) in the top of the lower shroud, just behind the flange,
  takes both fan plugs into the duct.
- **Back frame**: a plate in the back grooves of base and lid. Two collars
  (`col_d` deep, full case width) on the inner face locate the sleeve ends and
  carry the flush shroud sides on to the frame. No lead notch: the frame is
  closed over the leads. A slotted grille over each fan:
  `g_nx` vertical slots (`slot_w` × `g_l`) at `slot_p`, centred on the fan.
  Two large windows (`win_m` margin to the sides and the top, one `wall` bar
  to each collar): one between the collars, one above the upper collar. A low
  slit under the lower collar (1 mm above the base top).
- **Cabling** (modelled, not printed):
  - Fan harness (owner, 2026-12-10: cut to length, soldered, no splitter, no
    inline plugs; build steps in [Assembly](#assembly)):
    - Fan leads (`cab_d`): each leaves the back face of its fan through its
      sleeve hole, runs forward in the V-gap between the shrouds, drops
      through the lead hole into the lower duct, passes the mouth into the
      stack at `flz` (over the GPIO extension, under the Penta), inboard of the
      back +X standoff (`lx1`, `lx2`), and ends in the back of the splice.
      Each lead is two bodies, split under the lead hole: `Fan*LeadA` (fan
      side) and `Fan*LeadB` (stack side), so the exploded views can part them.
    - Splice (`FanSplice`, `sp_h` diameter × `sp_l`): heat shrink over the
      soldered joints, on the 52Pi HAT at `sp_x`, `sp_y`, clear of the FFC
      connectors.
    - Pi lead (`pil_d`): from the splice front down to the JST-SH plug
      (`FanPlug`, `plug_w` × `plug_h`) on the Pi fan header (`hdr_*`), in
      front of the HAT edge.
  - Power pair (`pw_d`, 12 V yellow, GND black): from the ZY12PDN pads down to
    the base floor, up in the +X gap at the Molex y (`pwy`), across and down
    into Molex pins 1 and 2 from above.
  - All paths are 3D splines and lines with parameter expressions.
- **Hardware**: 4 M2.5 threaded rods in two parts each (arm above the stack,
  leg below it), modelled threads, 16 M2.5 nuts.
- **Cooling parts** (reference, not printed): Pi 5 copper pin-fin cooler, 2×
  NVMe pin-fin heatsinks, all parametric. The Pi cooler has solid corner
  blocks (pins merged, as on the real part, owner photos 2026-12-10 and
  2026-12-11) from each corner to `cb_m` (4) inboard of the rod, up to the
  52Pi HAT underside (`hat_b`, 0.01 mm clear). Under the blocks the round
  pillars (`boss_d` 6) go down to the Pi (a square block would hit the Pi
  USB-C, PoE and fan headers). Each corner has a modelled M2.5-6H thread
  through its full height (12.19 mm) and a rounded outer corner (`cb_r`). No
  L2 standoffs: the Pi and the HAT screw into the copper.

Fan orientation: the part STEP has the upper fan turned 180° against the lower
one. The lower fan lead leaves at its top edge (-X side), the upper fan lead at
its bottom edge (+X side). Both exits face the V-gap.

Airflow: the fans pull. Air comes in through the base slots, the lid slots and
the front slots, passes the boards and drives, goes through the two shrouds and
the fans, and leaves through the back frame. The flange is the only way out of
the case.

Design language: one corner radius `r` for every corner in plan view (plates,
cut-outs, slot ends: `slot_w` = 2 `r` + 0.4). One wall `wall`, one plate
thickness `plate_t`, one groove depth `groove_d`, one fit clearance `clr`. Port
cut-outs grow by `port_m`, so a square port clears the `r` corners.

Appearances in the design: graphite PETG `#2b2d30`, clear acrylic, brass rods,
nuts and hex standoffs, copper cooling parts, black leads, yellow 12 V wire.
Each part of the stack is its own component: Pi 5, Pi cooler, Seeed NVMe board,
each NVMe stick, each NVMe heatsink, 52Pi HAT, Penta, each standoff level and
the Molex plug. Each part of the fan harness is its own component (both
halves of each fan lead, the splice, the Pi lead, the plug). The power pair
stays in `Cabling`.
Sketches are hidden (their construction lines showed as orange lines on the
shrouds). Exploded views: `Exploded` (the case parts) and `ExplodedFull` (the
case parts and the stack spread along the rods: NVMe sticks and heatsinks down;
Pi 5, its cooler, 52Pi HAT with the fan harness, Penta with its SSDs and the
Molex plug, each standoff level up; the fan-side lead halves with the fans;
the power pair 75 mm to +X, between the stack and the side panel). The harness
rides with the 52Pi HAT, as in the real build: its leads span the rods in y,
so it cannot leave sideways.

Both animations play `ExplodedFull` in stages, so that no part passes through
another: lid, panels, base down, the power pair out to +X (through the open
V-gap between the shrouds), back frame with duct, fans and the fan-side lead
halves, then the stack from the top down (the harness with the 52Pi HAT). Backwards to assemble. 96 frames at 24 fps.

- Technical: the modelled shapes as they are. Snapshots, and `exploded.gif` and
  `exploded-back.gif`: one snapshot per frame file. Do not use
  `motion.export_animation`: it moves all parts at once, and the boards cut
  through the leads.
- Product: a render copy with studio light (`NATIVE-STUDIO-023`), textured FDM
  ABS, brushed copper, a green PCB, brass, nickel ports and acrylic glass on
  a seamless floor that follows the base, path traced (`gpu_path`).
  `product-*.png` and `product-exploded.gif`; the camera orbits and pulls back.
  The front glass is an STL stand-in: the B-rep panel fails in the path tracer.

Steps, staging and traps: `hardware/rbpi/cad/src/rbpi_case/render.py`. Run them
with the [tool](#tool).

## Assembly

How to build the rbpi node in its case: power module, fan harness, PCIe chain,
stack and case. The renders in `hardware/rbpi/renders/` show every step
(`exploded.gif`, backwards).

Tools: soldering iron, solder, flush cutter, wire stripper (to 30 AWG),
heat gun, multimeter, 5 mm nut driver, double-sided tape. Heat shrink:
1.5 mm (8 pieces, 2:1), 3 mm (1 piece, 60 mm), 6 mm adhesive-lined (1 piece,
16 mm, 3:1).

Target time: 15 min for the case, plus about 45 min for the two harnesses.

### 1. Power module: ZY12PDN to Penta (verified)

1. Set the ZY12PDN to **12 V fixed mode**: hold the button while you plug in a
   USB-C supply. The LED flashes fast. Click until it is green. Hold about 1 s
   to save. Re-plug to confirm (green).
2. Cut the floppy end off the Molex → floppy adapter (HARDWARE.md #11). Measure
   the length in the case: from the ZY12PDN pads down to the base floor, up in
   the +X gap to the Molex socket at the front edge of the Penta, plus 20 mm.
3. Solder the **yellow (12 V) wire to VOUT+** and **one black (GND) wire to
   VOUT-** on the ZY12PDN pads (the end opposite the USB-C). Heat-shrink both
   joints.
4. Do not connect the red (5 V) wire or the second black wire: cut them at the
   plug end or pull their pins out of the Molex plug. Insulate cut ends.
5. The Molex plug goes into the Penta socket from above. The pair runs in the
   +X gap and clips into the two clips on the +X side panel.

Supply: **12 V / 5 A (60 W)** for the HAT, the Pi and the drives. 12 V / 3 A
is enough for SSDs. It is tight for 3.5" HDD spin-up. eSATA needs 12 V DC or
the ATX path; USB-C mode does not support eSATA. The HAT DC jack (5.5 × 2.5 mm,
centre positive) is the other input; the case does not use it.

> **Warning:** the HAT has no backfeed protection. The 12 V barrel input and
> the Molex pins are joined. Never connect barrel and Molex at the same time.
> Never power the Pi from its own USB-C while the HAT feeds it through the
> 40-pin header.

### 2. Fan harness: two fans on the Pi fan header

One harness, no splitter, no inline plugs: both fan leads are cut to length
and soldered to one JST-SH plug for the Pi 5 fan header. One heat-shrink
splice on the 52Pi HAT holds all joints.

```
Fan 1 (lower, tach) ─┐
                     ├─ splice on the 52Pi HAT ── Pi lead ── JST-SH plug ── Pi 5 FAN header
Fan 2 (upper)       ─┘
```

#### Pinout

Pi 5 FAN header: JST-SH, 1.0 mm pitch, 4 pin, between the GPIO header and the
USB 2.0 ports, labelled FAN. Count the pins from the plug (pin 1 is marked on
the board). Do not trust the wire colours of the pigtail: they are not
standard.

| Pi 5 pin | Signal | Fan 1 wire | Fan 2 wire              |
| :------- | :----- | :--------- | :---------------------- |
| 1        | +5 V   | yellow     | yellow                  |
| 2        | PWM    | blue       | blue                    |
| 3        | GND    | black      | black                   |
| 4        | Tach   | green      | green: cut, not connect |

Noctua NF-A4x20 5V PWM wires: black GND, yellow +5 V, green RPM (tach), blue
PWM. Max 0.1 A per fan (two fans: 0.2 A on the header). The fans accept the
Pi 3.3 V, 25 kHz PWM signal.

Only one tach goes to the Pi: two tach outputs in parallel give a wrong
reading. The firmware spins the fan at boot and turns on its curve (0 % below
50 °C, 30 % from 50 °C, 50 % from 60 °C, 70 % from 67.5 °C, 100 % from 75 °C)
only if the tach shows rotation. So the tach fan (fan 1) must turn.

#### Parts

- 2 × Noctua NF-A4x20 5V PWM (HARDWARE.md #9).
- 1 × JST-SH 1.0 mm 4-pin pigtail, pre-crimped: the SH1.0 → Dupont breakout
  (HARDWARE.md #13). Cut the Dupont ends off. Do not crimp JST-SH yourself:
  1.0 mm pitch needs a special crimper.
- Heat shrink (see the tool list).

#### Lengths

Measure each lead in the case (step 3), not on the bench. The model gives the
runs below; add 15 mm to each for the strip length and the joint. Keep the
pigtail at least 40 mm long: a shorter lead is hard to plug in.

| Lead                                   | Run in the model |
| :------------------------------------- | :--------------- |
| Fan 1: fan back to the splice rear end | 126 mm           |
| Fan 2: fan back to the splice rear end | 127 mm           |
| Pi lead: splice front end to the plug  | 22 mm            |

#### Steps

1. **Cut the fan plugs off** both fans, 10 mm behind the plug.
2. **Thread the leads.** Push each fan into its sleeve from the back. Feed its
   lead from the inside of the sleeve out through the round hole (5 mm) in
   the sleeve wall at the lead exit. Turn the fan if the lead does not leave
   at the hole. Screw each fan from the back (through the fan) into the fan
   plate (4 × M3 × 25 per fan). Lay both leads forward in the V-gap between
   the shrouds and push them through the lead hole into the lower shroud.
   The hole is closed: you cannot thread a lead with a plug on it.
3. **Dry-fit and mark.** Build the stack (section 4, steps 1–3) and slide
   the duct into the base grooves. Route both fan leads through the shroud
   mouth into the stack: over the GPIO extension, under the Penta, inboard of
   the back +X standoff, to the splice place on the 52Pi HAT (15 mm from the
   Pi centre to +X, 18 mm to the front, clear of the FFC connectors). Plug the
   pigtail into the Pi FAN header and route it in front of the HAT edge to the
   same place. Mark each lead 5 mm past the splice place. Take the duct out
   again.
4. **Cut and strip.** Cut all three leads at the marks. Cut the fan 2 green
   wire 10 mm shorter than the others. Strip every other wire 5 mm.
5. **Shrink tubing first.** Slide the 6 mm splice sleeve and the 3 mm Pi lead
   sleeve onto the pigtail. Slide one 1.5 mm piece onto each pigtail wire.
6. **Join.** For each signal: twist the pigtail wire with the two fan wires of
   the table (tach: pigtail pin 4 with fan 1 green only), solder, let it cool.
   Stagger the four joints by 4 mm so that the bundle stays thin. Pull each
   1.5 mm piece over its joint and shrink it.
7. **Insulate the spare tach.** Put a 1.5 mm piece over the end of the fan 2
   green wire, 3 mm past the copper, and shrink it closed.
8. **Close the splice.** Push the 6 mm sleeve over all joints and the green
   end (16 mm long: the fan leads go in at the back, the Pi lead out at the
   front). Shrink it. Shrink the 3 mm sleeve over the four pigtail wires
   between the splice and the plug.
9. **Test before you close the case.** With the multimeter: each pigtail pin
   to its fan wires (beep), and no beep between +5 V and GND. Then fit the
   duct, plug in, boot: both fans must turn up at boot and fan 1 must report
   its speed:

   ```nu
   talosctl --talosconfig talos/talosconfig -e 10.20.20.10 -n 10.10.20.10 ls /sys/class/hwmon
   talosctl --talosconfig talos/talosconfig -e 10.20.20.10 -n 10.10.20.10 read /sys/class/hwmon/hwmon2/fan1_input
   ```

   (Use the hwmon directory whose `name` file reads `pwmfan`.)

10. Fix the splice on the 52Pi HAT with double-sided tape.

> **Warning:** the fans are 5 V. Never feed them from the 12 V rail: 12 V
> destroys them.

### 3. PCIe chain

1. Connect the Pi 5 FFC port to the 52Pi B12, and the B12 branch ports to the
   HATs: the Radxa cable (included with the Penta, its HAT-side connector
   differs) to the Penta, the SpotPear 5 cm bend cable to the Seeed M.2 HAT.
2. Seat each FFC straight, contacts the right way. These links are fragile.
3. M.2 NVMe sticks into the Seeed HAT, a 6 mm heatsink with its thermal pad on
   each.

### 4. Stack and case

1. Press the M3 inserts into the stands, the lid top and the base +X face
   (rack, optional).
2. Drop the ZY12PDN into the base pocket, USB-C into the opening.
3. Build the stack on the rods with the brass M2.5 standoffs: Seeed HAT and
   NVMe sticks, L1, Pi 5 with its copper cooler, 52Pi HAT, L3, Penta, L4. The
   cooler corners have an M2.5 thread through: the L1 studs come up through the
   Pi and screw into the cooler from below; the L3 studs go down through the
   52Pi HAT and screw into it from above. The HAT sits on the copper. No L2
   standoffs.
   Put the legs through the base: one nut in each counterbore below, one nut
   on the base top.
4. Build the fan harness (section 2). Its splice lies on the 52Pi HAT, its plug
   is on the Pi FAN header.
5. Plug the power pair into the Penta Molex socket from above. Slide the +X
   panel into the base grooves and clip the pair into its clips.
6. Slide the front panel into the front groove, over the ports. Its bottom edge
   holds the ZY12PDN.
7. Slide the duct (fans fitted, leads routed) into the base grooves.
8. Slide the acrylic -X panel and the back frame into the base grooves (the
   frame collars over the sleeve ends).
9. Set the 4 lower lid nuts at `z_lid`, drop the lid on (the grooves catch all
   walls), 4 nuts into the counterbores on top.

### 5. Before power-on

1. **Multimeter (not yet verified):** check that the B12 40-pin pass-through
   carries the Penta HAT 5 V feed to the Pi. If it does not, change the stack
   before the first boot.
2. **Clearance:** checked in CAD (see CASE.md, Checks). Check the FFC routes
   and the harness by eye before you close the lid. 52Pi says the B12 does
   not work with the official Hailo AI HAT+; the Seeed HAT is a different
   board. This matters only if you add an AI accelerator.
3. **Power-on order:** power the HAT (USB-C into the ZY12PDN) only. The HAT
   feeds the Pi through the 40-pin header. Do not power the Pi from its own
   USB-C at the same time.

Provisioning (Talos image, machine config): [HARDWARE.md](HARDWARE.md#provisioning).

## Bill of materials (case only)

| Qty | Part                                              |
| --: | :------------------------------------------------ |
|   4 | M2.5 threaded rod, brass, 105 mm (arm, `arm_len`) |
|   4 | M2.5 threaded rod, brass, 30 mm (leg, `leg_len`)  |
|  16 | M2.5 hex nut, brass (8 base, 8 lid)               |
|  10 | M3 heat-set insert, short (3 mm), stack and rack  |
|   8 | M3 × 25 self-tapping, through the fan, pilot 2.8  |
|   1 | JST-SH 1.0 mm 4-pin pigtail (fan harness plug)    |
|   — | heat shrink: 8 × 1.5 mm, 3 mm, 6 mm adhesive      |
|   1 | acrylic 3 mm, 87.7 × 170, laser cut (side, DXF)   |
|   1 | acrylic 3 mm, 66.5 × 170, laser cut (front, DXF)  |
|   — | PETG ≈ 510 g solid (less with infill)             |

Cut all rods from 150 mm stock (one arm and one leg per rod). The rod lengths
replace the STEP rods. The legs end in the L0 standoffs, the
arms start on the L4 standoffs.

## Parameters

Change a value in SolidCraft (Parameters) or with `parameters.change`. All
features follow. Main parameters:

| Name                            | Value           | Meaning                                                 |
| :------------------------------ | :-------------- | :------------------------------------------------------ |
| `r`                             | 2.5             | the one corner radius                                   |
| `wall`, `sh_t`                  | 2.4 / 1.6       | printed wall and panel thickness, shroud wall           |
| `plate_t`                       | 4               | lid thickness                                           |
| `base_t`                        | 10.5            | base thickness (derived from `leg_len`)                 |
| `case_w`, `case_l`, `case_h`    | 73 / 155 / 187  | outside sizes (whole mm); the gaps follow               |
| `x_gap`, `fr_gap`               | 3.8 / 0.5       | PCB to side panels (derived); Penta edge to front panel |
| `foot_h`, `foot_s`              | 6.2 / 12        | stand height (derived from `case_h`) and size           |
| `groove_d`                      | 2               | groove depth in base and lid                            |
| `clr`                           | 0.3             | fit clearance (grooves, cut-outs, slides)               |
| `rim`                           | 2               | plate border outside the walls                          |
| `t_acr`                         | 3               | acrylic thickness (2–5)                                 |
| `pcb_xn`, `pcb_xp`              | 27.17 / 28.83   | Pi PCB edges -X / +X                                    |
| `in_xn`, `in_xp`                | 30.97 / 32.63   | inner faces -X / +X (`pcb_x*` + `x_gap`)                |
| `mo_xp`                         | 0               | shroud mouth inset from the +X panel                    |
| `arm_len`, `leg_len`            | 105 / 30        | rod lengths (5 mm steps); set `z_lid`, `base_t`         |
| `y_port`, `y_fo`                | -45 / -47.24    | Pi port faces; front panel outer face (from `fr_gap`)   |
| `y_bi`                          | 43.8            | duct flange front face (`y_pcb` + 0.5)                  |
| `y_gi`, `y_go`                  | 102.2 / 104.6   | back frame faces (from `case_l`; sleeve end = `y_gi`)   |
| `col_d`, `sl`                   | 3 / 43.8        | frame collar depth, fan sleeve outer size               |
| `z_floor`                       | -34             | base top = leg seat                                     |
| `z_split`                       | 32.3            | edge where the shrouds meet (`arm_z0` + 1)              |
| `z_lid`                         | 132.3           | lid underside (`arm_z0` + `arm_len` - `plate_t`)        |
| `fan`, `fan_s`, `fan_t`         | 40 / 32 / 20    | fan size, screw spacing, depth                          |
| `fan_pt`, `fan_bore`, `fan_gap` | 3 / 38 / 0.5    | fan plate, bore, pad gap                                |
| `fan_air`                       | 3.1             | fan to back frame: the length slack (keep ≥ 3)          |
| `duct_a`, `duct_l`              | 45° / 32.4      | inner taper; flange to fan (derived)                    |
| `fan_cx`                        | 10              | fan lead exit: distance from the fan axis               |
| `lh_d`                          | 5               | fan lead hole in the sleeve wall (`cab_d` + 2)          |
| `cs_w`, `cs_h`, `gx`, `gy`      | 8 / 11 / —      | lead hole in the lower shroud top                       |
| `sp_h`, `sp_l`                  | 7 / 16          | heat-shrink splice diameter, length                     |
| `sp_x`, `sp_y`, `hat_z`         | 15 / -18 / 6.68 | splice position on the 52Pi HAT                         |
| `plug_w`, `plug_h`              | 6 / 2.5         | JST-SH plug on the Pi fan header                        |
| `cb_m`                          | 4               | Pi cooler corner block: reach inboard of the rod        |
| `cb_r`                          | 2.5             | Pi cooler corner block: outer corner radius (2.7 max)   |
| `hat_t`, `hat_b`                | 1.2 / 5.467     | 52Pi HAT PCB thickness; top of the cooler corners       |
| `pl_y`                          | -24.265         | Pi fan lead: y over the plug centre (clear of cooler)   |
| `flz`, `lx1`, `lx2`             | 19 / 21 / 17.8  | fan lead run in the stack (z, x)                        |
| `cab_d`, `pil_d`, `pw_d`        | 3 / 2.5 / 2.2   | fan lead, Pi lead, power wire diameter                  |
| `hdr_x`, `hdr_y`, `hdr_z`       | —               | Pi fan header plug seat (lead end)                      |
| `pen_x0`, `pen_x1`              | 7.86 / 27.73    | front window: usable SATA port                          |
| `g_l`, `g_nx`                   | 36 / 4          | back grille slot length, slots per fan                  |
| `usb_jx`                        | 1.882           | inner USB stack centre = USB-C centre                   |
| `slot_w`, `slot_l`, `slot_p`    | 5.4 / 24 / 8    | vent slot width (2 `r` + 0.4), length, pitch (2.6 bars) |
| `vent_m`                        | 6               | vent field margin; slot counts are derived              |
| `win_m`                         | 6               | margin of the large back windows (frame, lid, base)     |
| `ins_in`                        | 2               | corner inserts: offset from the stand centre inwards    |
| `d_rod`, `nut_af`, `nut_h`      | 2.9 / 5 / 2     | M2.5 rod hole and nut                                   |
| `rod_d`, `d_lcb`                | 2.5 / 8.4       | rod, lid top counterbore                                |
| `arm_z0`, `leg_z1`              | —               | rod ends at the stack standoffs (from the STEP)         |
| `d_insert`, `l_insert`          | 4 / 3           | M3 heat-set insert hole                                 |
| `pd_*`, `usbc_*`                | —               | ZY12PDN pocket, USB-C opening (`usbc_r` 2.3) and recess |
| `eth_*`, `usb_*`                | —               | port cut-outs                                           |
| `nv_*`                          | 67 / 16 / 6     | NVMe heatsink L / W / H                                 |
| `cool_*`                        | —               | Pi cooler (see below)                                   |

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

## Checks (2026-12-09, v7)

- Interference: every case part, lead and the splitter against every other
  body: 0. Stage 14 (2026-12-10): fan harness, splice, plug, Pi cooler and
  duct against every body: 0; the harness riding with the 52Pi HAT at 10 and
  40 mm lift (with the Penta and L3 above it): 0. Left: 22 overlaps inside the vendor STEP models (Pi, Penta, ZY12PDN
  parts touching each other) and the modelled leg threads in the base-top nuts
  (thread phase, not a fit problem). The front panel clears the Penta PCB edge
  by 0.57 mm.
- Stage 15 (2026-12-11): Pi cooler and +X side panel against every body: 0
  (threads ignored as engaged). The Pi lead now clears the cooler front (it
  grazed it by 0.2 mm in stage 14); left: the lead ends inside the splice and
  the plug (designed joins, < 0.07 mm³).
- Outside measured: 73.0 × 155.0 × 187.0.
- No feature in error.
- Flex test: `in_xn` 32, `pcb_xp` 29.5, `z_drive` 135, `sh_t` 2, `fan_cx` 9,
  `cab_d` 3.4, `r` 1.5 together rebuild with no error; duct, frame, notches,
  leads and splitter follow. With `usbc_r`, `r` 2.5 builds (before, the USB-C
  opening sketch flipped at `r` > 2.4).

The generator (`cad/src/rbpi_case/stages/v7.py`) holds every change made in
the design. It was not replayed on an empty design.

## Open items

- **Owner: measure the Pi cooler** with calipers (footprint, base, pin height)
  and set `cool_*`. Confirm the NVMe heatsink height (`nv_h`).
- Check that the finished splice is no thicker than 7 mm and lies flat on the
  52Pi HAT parts. If not, set `sp_h`, `sp_l`.
- The fan duct is solid between the outer shells and the inner cones (231.9 cm³). Print it with low
  infill. Each fan lead must leave its fan at its sleeve hole; turn the fan if
  it does not.
- The Pi USB and Ethernet ports sit 2.2 mm behind the front panel outer face.
  Check that a USB-A plug seats fully (its overmould must pass the cut-out). If
  not, reduce `fr_gap` (≥ 0.1) or grow `port_m`.
- Test print one corner of base + panel first to check `clr` on the MK4S.
- The base is solid 10.5 mm. Print it with low infill.
- Check the USB-C plug of your cable seats fully with the 0.5 mm recess. If
  not, set `usbc_rec` to 0.

## Rack interface

In the rack the case lies on its +X side (the side without acrylic). It rests
on the +X rims of base and lid (2 mm proud of the side panel). Height then 73:
fits 2U (88.9). Footprint 187 × 155: fits a 10" rack. Two M3 inserts in the
base +X face fix it to a shelf. The stand inserts and the four lid-top inserts
stay for standing use and stacking. The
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
  Rejected: an extra cable lane on the +X side, a large cable slit, fan leads
  from the fan sides, a large Penta window, slotted fan guards.
- 2026-12-09: v7. Narrow case (+X gap = -X gap, 72.1 wide), shrouds full width,
  fan leads from the fan back faces along the shrouds and through the stack to
  the splitter on the 52Pi HAT, power pair in the +X gap, acrylic front with a
  SATA-only window, round back openings (fan struts as grille), rods 105 / 30.
- 2026-12-09: v7, second round. Whole outer sizes 73 × 155 × 187 (parameters),
  front panel moved forward clear of the Penta PCB (no slot), `r` 2.5 with a
  capped USB-C opening radius, 2.6 mm bars between all vent slots, slotted back
  grilles again.
- 2026-12-09: v7, third round. Shroud sides flat and flush with the case sides
  (outer shells full width from flange to sleeve), full-width frame collars.
- 2026-12-09: v7, finishing touches. +X side panel to the front face (acrylic
  front ends at it), square acrylic corners, longer back (73 × 162 × 187):
  shroud taper 40°, slack behind the fans, lead notches measured from the fan.
- 2026-12-09: v7, open back. Back to the 45° taper and 73 × 155 × 187 (the
  longer back was not what the owner meant). Large windows in the back frame
  (between and above the fan collars) and in the lid and base over and under
  the shrouds; four M3 inserts in the lid top over the stand inserts. Then:
  lid window further back, a slit under the lower fan grille, a larger base
  window with 12 mm stands (`foot_s`).
- 2026-12-10: exploded-view animations (`ExplodedFull`: case and the full stack).
  Then: each cooling part its own component (the NVMe heatsinks rose through
  the Pi), sketches hidden, the NVMe sticks and heatsinks go down. Product
  renders and a path-traced animation next to the technical ones. Then: the
  leads no longer cut through the boards (staged animation, leads out to +X,
  splitter and Molex plug ride on their boards); all nuts and standoffs brass.
- 2026-12-10: stage 14. Round closed lead holes in the fan sleeves, no notch in
  the back frame; Pi cooler corner blocks; copper heatsinks; custom fan
  harness (two lead halves per fan, splice, Pi lead, JST-SH plug) instead of
  the Y-splitter; the harness rides with the 52Pi HAT in the exploded views.
  New [Assembly](#assembly) with the harness and power wiring steps.
- 2026-12-11: stage 15. Square +X side panel; Pi cooler corners solid copper
  with M2.5 threads up to the 52Pi HAT, R2.5 outer corners, no L2 standoffs;
  the Pi lead redrawn over the plug centre. Engineering drawings (7 sheets).
  `build/` becomes the `rbpi-case` uv tool: one headless session, memory
  guard, stages, exports, drawings, stills, animations and product renders.
- 2026-12-11: animations and product renders renewed for stage 15. The product
  setup tracks the render setup revision (`render.preset.resolve` gives it,
  each change adds 1); the document revision is refused as stale.
