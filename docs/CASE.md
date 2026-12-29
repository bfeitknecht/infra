# rbpi Case: design and build

A printed and laser-cut case for the rbpi node: a Raspberry Pi 5 NAS with two
NVMe sticks and four 2.5" drives. Two fans pull the air through the whole
stack. Four threaded rods hold everything. The power board, the fans and the back
frame click in: a 5 mm nut driver is the only tool for the case.

**Status (2026-12-28): v9 modelled and checked in CAD, not printed.** See
[Open items](#open-items) before you print.

![Exploded view, animated](../hardware/rbpi/renders/exploded.gif)

| Front                                        | Back                                       | Through the acrylic side                         |
| :------------------------------------------- | :----------------------------------------- | :----------------------------------------------- |
| ![front](../hardware/rbpi/renders/front.png) | ![back](../hardware/rbpi/renders/back.png) | ![acrylic](../hardware/rbpi/renders/acrylic.png) |

**Assembly on one page:** [rbpi-assembly.pdf](../hardware/rbpi/drawings/rbpi-assembly.pdf).
The second page has the click details, the fit test and the print settings.

[![Assembly in ten steps](../hardware/rbpi/drawings/assembly-1.png)](../hardware/rbpi/drawings/rbpi-assembly.pdf)

## Key data

| What           | Value                                                                  |
| :------------- | :--------------------------------------------------------------------- |
| Outside        | **73 × 155 × 187 mm** (width × depth × height, with stands)            |
| Printed parts  | 5: base, lid, side panel, back frame, fan duct. 510 g PETG if solid    |
| Laser parts    | 2: side and front, 3 mm clear acrylic                                  |
| Boards         | Pi 5, 52Pi B12 (PCIe switch), Seeed dual M.2 HAT, Radxa Penta SATA HAT |
| Drives         | 2 × M.2 2280 NVMe, 4 × 2.5" SATA                                       |
| Fans           | 2 × Noctua NF-A4x20 5V PWM, pull                                       |
| Power          | USB-C PD 12 V, 5 A (ZY12PDN trigger in the base)                       |
| Structure      | 4 × M2.5 brass rods in the Pi mounting holes                           |
| Print          | Prusa MK4S, no supports                                                |
| Clearance      | 0.3 mm in grooves and slides (`clr`)                                   |
| Tools to close | 5 mm nut driver                                                        |

Parts to buy: [HARDWARE.md](HARDWARE.md#parts-list).

## Drawings

All sheets in one file:
[rbpi-case.pdf](../hardware/rbpi/drawings/rbpi-case.pdf) (ISO A3, third angle, mm).

| Sheet | Drawing                                                           | Number       | Shows                                            |
| ----: | :---------------------------------------------------------------- | :----------- | :----------------------------------------------- |
|     1 | [Assembly](../hardware/rbpi/drawings/01-assembly.png)             | RBPI-00      | three views, outside size, build notes           |
|     2 | [Exploded view](../hardware/rbpi/drawings/02-exploded-view.png)   | RBPI-00      | numbered parts, parts list with material, mass   |
|     3 | [Section](../hardware/rbpi/drawings/03-section.png)               | RBPI-00      | cut through the fans: grooves, funnels, air path |
|     4 | [Base](../hardware/rbpi/drawings/04-base.png)                     | RBPI-01      | rod pitch, window, nut pockets                   |
|     5 | [Lid](../hardware/rbpi/drawings/05-lid.png)                       | RBPI-02      | rod pitch, window, counterbores                  |
|     6 | [Side panel +X](../hardware/rbpi/drawings/06-side-panel-px.png)   | RBPI-03      | plate, cable clips                               |
|     7 | [Back frame](../hardware/rbpi/drawings/07-back-frame.png)         | RBPI-04      | grilles, windows, collars                        |
|     8 | [Fan duct](../hardware/rbpi/drawings/08-fan-duct.png)             | RBPI-05      | funnels, fan pockets, lead holes                 |
|     9 | [Acrylic panels](../hardware/rbpi/drawings/09-acrylic-panels.png) | RBPI-06, -07 | cut-outs and slots                               |
|    10 | [Pi cooler](../hardware/rbpi/drawings/10-pi-cooler.png)           | RBPI-08      | bought part as modelled, M2.5 threads            |

![Exploded view with parts list](../hardware/rbpi/drawings/02-exploded-view.png)

## Design

### How it holds together

The rods go through the four Pi mounting holes. They clamp the base and the
lid. All walls are plates that stand in 2 mm grooves of base and lid: no
screws, no glue. Take off four nuts and the case opens.

![Section through the fans](../hardware/rbpi/drawings/03-section.png)

### Air path

1. Air comes in through the slots of the front panel, the lid and the base.
2. It passes the boards, the heatsinks and the drives.
3. Two funnels fill the whole back of the stack room. Each one narrows at 45°
   to the 38 mm bore of its fan.
4. The fans push the air out through the back grilles.

The two funnels are the only way out, apart from one small hole for the fan
leads. So the fit of the walls decides how much air
goes over the hardware. v8 improved this:

| Change in v8                                                            | Effect                                                                                                     |
| :---------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------- |
| Square corners on every wall (now also back frame, duct, frame collars) | The plates fill the groove ends: no leak at the corners                                                    |
| 5 grille slots per fan, was 4                                           | 775 mm² open area over the fan bore, was 703 mm² (+10 %). v9 ends the outer slots at the fan bore (-0.4 %) |
| Lead hole in the lower shroud 8 × 8 mm, was 8 × 11 mm                   | 27 % less bypass area. The old size was for plugs that are gone                                            |

The areas are calculated. No flow or temperature is measured yet.

Rounded corners stay where air or fingers pass: vent slots, windows, funnel
mouths, and the outer corners of base and lid.

### Click-in parts (v9)

![Click details, fit test and print settings](../hardware/rbpi/drawings/assembly-2.png)

| What        | How                                                                                          | To open                     |
| :---------- | :------------------------------------------------------------------------------------------- | :-------------------------- |
| Power board | two springs in the base pocket snap over the board edges (`ps_*`)                            | push both springs outwards  |
| Fan module  | four arms of the back frame snap into the fan duct (`sn_*`); hooks 45° on both sides         | pull the frame straight off |
| Fans        | eight posts press the fan corners on their rubber pads (`fp_*`): no fan screws               | take off the frame          |
| 12 V pair   | the two clips on the side panel have a slit (`clip_s`): the wires snap in                    | pull the wires out          |
| Leg nuts    | hex pockets under the base hold the nuts (`nut_c`): tighten from the top only                | —                           |
| Walls       | 0.6 mm chamfers lead into the grooves (`gr_c`); small ribs hold the panels upright (`rib_h`) | lift them out               |

Calculated strain when the parts snap: about 0.9 % in the frame arms and in the
base springs. PETG takes this. The frame arms stand up in the print, so their layers
carry the load: print the frame solid. The fit test shows if they hold.

### Parts

| Part          | Make  | Size (mm)        | Mass (g, solid) | Print face        |
| :------------ | :---- | :--------------- | --------------: | :---------------- |
| Base          | print | 73 × 155 × 16.7  |              98 | top (upside down) |
| Lid           | print | 73 × 155 × 4     |              35 | top (upside down) |
| Side panel +X | print | 6.5 × 90.9 × 170 |              47 | outer face        |
| Back frame    | print | 69 × 21 × 170    |              35 | outer face        |
| Fan duct      | print | 69 × 58.4 × 170  |             293 | flange front face |
| Acrylic -X    | laser | 87.7 × 170 × 3   |              53 | —                 |
| Acrylic front | laser | 66.5 × 170 × 3   |              23 | —                 |

- **Base.** Four stands with an M3 insert each. Nut pockets from below. A
  pocket at the front holds the ZY12PDN: the board drops in from above and two
  springs snap over its edges. The USB-C port is in line with the inner USB stack of
  the Pi. Two M3 inserts in the +X face are for a rack.
- **Lid.** A nut below and a nut above on each rod. The top nuts and the rod
  ends are flush. Four M3 inserts on top, over the stand inserts: a second case
  can stand on them.
- **Front panel.** Cut-outs for Ethernet, both USB stacks and the one Penta SATA
  port that is reachable. The Penta board ends 0.5 mm behind it (`fr_gap`).
- **Side panel +X.** Closed: this side is mostly blocked by the GPIO header. Two
  clips on the inner face hold the 12 V pair.
- **Acrylic panel -X.** A plain sheet. It shows the stack.
- **Fan duct.** Two shrouds on one flange. The outer shells are flat and flush
  with the side panels. The inner funnels are round. The two mouths meet on one
  edge (`z_split`). Behind that edge the shells open a V-shaped gap: the fan
  leads run there. Each fan sleeve has a round lead hole (`lh_d`); one more hole
  (`cs_w` × `cs_h`) takes both leads into the lower shroud.
- **Back frame.** Closes the back. Two collars hold the fan sleeves, four arms
  snap into the duct and eight posts press on the fans. The
  windows between the grilles save material and do not touch the air path.

### Hardware models

![The stack without the case](../hardware/rbpi/renders/stack.png)

The models of the bought parts decide the clearances. This is how good each one
is:

| Model                | Source                                                | Trust                                                    |
| :------------------- | :---------------------------------------------------- | :------------------------------------------------------- |
| Pi 5, fans, ZY12PDN  | vendor or community STEP                              | good                                                     |
| Radxa Penta SATA HAT | STEP (board with sockets)                             | good                                                     |
| 52Pi B12             | outline from the STEP, parts from the vendor photo    | outline good; part positions ± 0.5 mm, heights estimated |
| Seeed dual M.2 HAT   | outline from the STEP, parts from the datasheet views | sockets and nuts good; small parts estimated             |
| NVMe sticks          | M.2 2280-M standard, chips and labels from photos     | outline good; the stick now sits 2.45 mm below the board |
| 2.5" drives          | STEP body (7 mm), no branding                         | good. No drives are bought yet                           |
| Pi cooler            | photos; no dimensions from the shop                   | **measure it** ([open item](#open-items))                |
| NVMe heatsinks       | shop drawing 67 × 16 mm, height 6 mm                  | check the height                                         |
| FFC cables           | not modelled                                          | check the route by eye                                   |

| 52Pi B12, fan leads and splice               | Pi cooler                                      | NVMe side (one heatsink off)               |
| :------------------------------------------- | :--------------------------------------------- | :----------------------------------------- |
| ![leads](../hardware/rbpi/renders/leads.png) | ![cooler](../hardware/rbpi/renders/cooler.png) | ![nvme](../hardware/rbpi/renders/nvme.png) |

The NVMe heatsinks moved with the sticks: the pins now end 8.7 mm above the
base top (before v8 the model had them 2.8 mm higher).

The Pi cooler has solid corners with an M2.5 thread through. The L1 studs screw
in from below through the Pi, the L3 studs from above through the 52Pi HAT. The
HAT lies on the copper. L2 standoffs are not used.

### Axes

The axes come from the part STEP, so no part needs a move.

| Axis | Direction                                    |
| :--- | :------------------------------------------- |
| X    | - acrylic side, + GPIO and cable side        |
| Y    | - front (ports), + back (fans)               |
| Z    | up. Base top at -34, Pi board at -8.1 … -6.7 |

Rods: x -23.688 and 25.312, y -18.205 and 39.795.

### Design rules

1. The rods in the Pi mounting holes carry everything.
2. Quick to assemble, no supports in the print.
3. Tight for airflow: walls with square corners in grooves, air leaves through the
   fans only.
4. One radius (`r` 2.5) for every rounded corner, one wall (`wall` 2.4), one
   clearance (`clr` 0.3).
5. Whole numbers outside: the gaps follow from `case_w`, `case_l`, `case_h`.
6. Every size is a parameter.
7. Industrial and plain. No organic or generative shapes.

## Assembly

The animation at the top, played backwards, shows the order. From the back:

![Exploded view from the back, animated](../hardware/rbpi/renders/exploded-back.gif)

Tools: soldering iron, solder, flush cutter, wire stripper (to 30 AWG),
heat gun, multimeter, 5 mm nut driver, double-sided tape. Heat shrink:
1.5 mm (8 pieces, 2:1), 3 mm (1 piece, 60 mm), 6 mm adhesive-lined (1 piece,
16 mm, 3:1).

Expected time: 15 min for the case, plus about 45 min for the two harnesses.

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

![Penta HAT with the 12 V pair](../hardware/rbpi/renders/penta.png)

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

![Both fan leads run over the 52Pi HAT to the splice](../hardware/rbpi/renders/cables.png)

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
   at the hole. Do not fit
   screws: the back frame holds the fans. Lay both leads forward in the V-gap between
   the shrouds and push them through the 8 × 8 mm lead hole into the lower
   shroud, one after the other. A plug does not fit through the holes.
3. **Dry-fit and mark.** Build the stack (section 4, steps 1–5) and slide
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

The pictures are in [rbpi-assembly.pdf](../hardware/rbpi/drawings/rbpi-assembly.pdf).
The numbers match its steps.

Before you start: print `export/fit-test.3mf` and try the snaps, a nut and a
panel. Press the M3 inserts into the stands, the lid top and the base +X face
(rack, optional).

1. **Power board.** Solder the 12 V pair (section 1). Put the USB-C into the
   opening and press the back of the ZY12PDN down until both springs click.
2. **Legs.** Push a nut into each hex pocket under the base. Turn in the four
   30 mm rods until they end 0.5 mm inside the bottom face. Fit the top nuts and
   tighten them.
3. **NVMe board.** Fit the sticks and their heatsinks to the Seeed HAT. L0
   standoffs on the legs, then the HAT.
4. **Pi, cooler, 52Pi HAT.** L1 standoffs, Pi 5, copper cooler, 52Pi HAT, L3
   standoffs. The cooler corners have an M2.5 thread through: the L1 studs come
   up through the Pi and screw into the cooler from below; the L3 studs go down
   through the 52Pi HAT and screw into it from above. The HAT sits on the copper.
   No L2 standoffs. Plug in the PCIe cables (section 3).
5. **SATA board.** Penta HAT on the 40-pin header, L4 standoffs, its PCIe cable,
   the Molex plug from above.
6. **Rods and drives.** Turn the four 105 mm rods into L4. Push the drives into
   the Penta sockets.
7. **Fan module.** On the bench: fans into the duct, leads out through their
   holes, then press the back frame on until all four arms click. The frame goes
   on along the fan axis and the grooves run down, so join them before you put
   them in the case. Build the fan harness (section 2).
8. **Fan module in.** Lead the fan leads through the stack and lower the module
   into the two back grooves. The splice lies on the 52Pi HAT, its plug goes on
   the Pi FAN header.
9. **Walls.** Slide the +X panel into its groove and press the 12 V pair into its
   two clips. Then the acrylic panel and the front panel, over the ports. The
   ribs in the base hold them upright.
10. **Lid.** Turn one nut onto each rod until 4 mm of rod stands above it. Drop
    the lid on: the chamfers catch all walls. Four nuts into the counterbores on
    top.

### 5. Before power-on

1. **Multimeter (not yet verified):** check that the B12 40-pin pass-through
   carries the Penta HAT 5 V feed to the Pi. If it does not, change the stack
   before the first boot.
2. **Clearance:** checked in CAD (see [Checks](#checks)). Check the FFC routes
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
features follow. Then run `just generate --cad`. Main parameters:

| Name                            | Value             | Meaning                                                 |
| :------------------------------ | :---------------- | :------------------------------------------------------ |
| `r`                             | 2.5               | the one corner radius                                   |
| `wall`, `sh_t`                  | 2.4 / 1.6         | printed wall and panel thickness, shroud wall           |
| `plate_t`                       | 4                 | lid thickness                                           |
| `base_t`                        | 10.5              | base thickness (derived from `leg_len`)                 |
| `case_w`, `case_l`, `case_h`    | 73 / 155 / 187    | outside sizes (whole mm); the gaps follow               |
| `x_gap`, `fr_gap`               | 3.8 / 0.5         | PCB to side panels (derived); Penta edge to front panel |
| `foot_h`, `foot_s`              | 6.2 / 12          | stand height (derived from `case_h`) and size           |
| `groove_d`                      | 2                 | groove depth in base and lid                            |
| `clr`                           | 0.3               | fit clearance (grooves, cut-outs, slides)               |
| `rim`                           | 2                 | plate border outside the walls                          |
| `t_acr`                         | 3                 | acrylic thickness (2–5)                                 |
| `pcb_xn`, `pcb_xp`              | 27.17 / 28.83     | Pi PCB edges -X / +X                                    |
| `in_xn`, `in_xp`                | 30.97 / 32.63     | inner faces -X / +X (`pcb_x*` + `x_gap`)                |
| `mo_xp`                         | 0                 | shroud mouth inset from the +X panel                    |
| `arm_len`, `leg_len`            | 105 / 30          | rod lengths (5 mm steps); set `z_lid`, `base_t`         |
| `y_port`, `y_fo`                | -45 / -47.24      | Pi port faces; front panel outer face (from `fr_gap`)   |
| `y_bi`                          | 43.8              | duct flange front face (`y_pcb` + 0.5)                  |
| `y_gi`, `y_go`                  | 102.2 / 104.6     | back frame faces (from `case_l`; sleeve end = `y_gi`)   |
| `col_d`, `sl`                   | 3 / 43.8          | frame collar depth, fan sleeve outer size               |
| `z_floor`                       | -34               | base top = leg seat                                     |
| `z_split`                       | 32.3              | edge where the shrouds meet (`arm_z0` + 1)              |
| `z_lid`                         | 132.3             | lid underside (`arm_z0` + `arm_len` - `plate_t`)        |
| `fan`, `fan_s`, `fan_t`         | 40 / 32 / 20      | fan size, screw spacing, depth                          |
| `fan_pt`, `fan_bore`, `fan_gap` | 3 / 38 / 0.5      | fan plate, bore, pad gap                                |
| `fan_air`                       | 3.1               | fan to back frame: the length slack (keep ≥ 3)          |
| `duct_a`, `duct_l`              | 45° / 32.4        | inner taper; flange to fan (derived)                    |
| `fan_cx`                        | 10                | fan lead exit: distance from the fan axis               |
| `lh_d`                          | 5                 | fan lead hole in the sleeve wall (`cab_d` + 2)          |
| `cs_w`, `cs_h`, `gx`, `gy`      | 8 / 8 / —         | lead hole in the lower shroud top                       |
| `sp_h`, `sp_l`                  | 7 / 16            | heat-shrink splice diameter, length                     |
| `sp_x`, `sp_y`, `hat_z`         | 15 / -18 / 6.68   | splice position on the 52Pi HAT                         |
| `plug_w`, `plug_h`              | 6 / 2.5           | JST-SH plug on the Pi fan header                        |
| `cb_m`                          | 4                 | Pi cooler corner block: reach inboard of the rod        |
| `cb_r`                          | 2.5               | Pi cooler corner block: outer corner radius (2.7 max)   |
| `hat_t`, `hat_b`                | 1.2 / 5.467       | 52Pi HAT PCB thickness; top of the cooler corners       |
| `pl_y`                          | -24.265           | Pi fan lead: y over the plug centre (clear of cooler)   |
| `flz`, `lx1`, `lx2`             | 19 / 21 / 17.8    | fan lead run in the stack (z, x)                        |
| `cab_d`, `pil_d`, `pw_d`        | 3 / 2.5 / 2.2     | fan lead, Pi lead, power wire diameter                  |
| `hdr_x`, `hdr_y`, `hdr_z`       | —                 | Pi fan header plug seat (lead end)                      |
| `pen_x0`, `pen_x1`              | 7.86 / 27.73      | front window: usable SATA port                          |
| `g_l`, `g_nx`                   | 36 / 5            | back grille slot length, slots per fan (derived)        |
| `usb_jx`                        | 1.882             | inner USB stack centre = USB-C centre                   |
| `slot_w`, `slot_l`, `slot_p`    | 5.4 / 24 / 8      | vent slot width (2 `r` + 0.4), length, pitch (2.6 bars) |
| `vent_m`                        | 6                 | vent field margin; slot counts are derived              |
| `win_m`                         | 6                 | margin of the large back windows (frame, lid, base)     |
| `ins_in`                        | 2                 | corner inserts: offset from the stand centre inwards    |
| `d_rod`, `nut_af`, `nut_h`      | 2.9 / 5 / 2       | M2.5 rod hole and nut                                   |
| `nut_c`                         | 0.1               | gap round a nut in its hex pocket (per side)            |
| `ps_t`, `ps_l`, `ps_h`          | 1.6 / 15 / 0.7    | power board spring: thickness, length, hook             |
| `sn_t`, `sn_l`, `sn_h`, `sn_w`  | 1.6 / 14 / 1 / 10 | frame snap arm: thickness, length, hook, width          |
| `fp_s`, `fp_c`, `fp_p`          | 5.2 / 16.8 / 0.2  | fan post: side, offset from the axis, pad pressure      |
| `gr_c`, `rib_h`, `ef_c`         | 0.6 / 0.3 / 0.4   | groove chamfer, crush rib, first layer chamfer          |
| `clip_s`                        | 1.7               | slit of the cable clips                                 |
| `g_l2`                          | 27                | back grille: length of the two outer slots              |
| `rod_d`, `d_lcb`                | 2.5 / 8.4         | rod, lid top counterbore                                |
| `arm_z0`, `leg_z1`              | —                 | rod ends at the stack standoffs (from the STEP)         |
| `d_insert`, `l_insert`          | 4 / 3             | M3 heat-set insert hole                                 |
| `pd_*`, `usbc_*`                | —                 | ZY12PDN pocket, USB-C opening (`usbc_r` 2.3) and recess |
| `eth_*`, `usb_*`                | —                 | port cut-outs                                           |
| `nv_*`                          | 67 / 16 / 6       | NVMe heatsink L / W / H                                 |
| `nv_z`                          | -18.27            | top of the NVMe pads (derived from `m2_*`)              |
| `m2_st`, `m2_t`, `m2_c`         | 2.45 / 0.8 / 1.5  | M.2 stick: gap to the board, PCB, parts with label      |
| `cool_*`                        | —                 | Pi cooler                                               |

## Checks

`uv run rbpi-case check` (2026-12-28, v9):

- No feature in error.
- Outside: 73.00 × 155.00 × 187.00 mm.
- Interference of all 22 case, cooling and cable bodies against every other
  body: none between hard parts. The fan leads graze the edge of their holes
  (0.42 and 0.16 mm³) and each other (0.10 mm³): soft cable, no problem.
- Parts that press on each other by design: crush ribs and panels (0.22 mm³ each),
  the snap arms (4.2 mm³) and the fan posts on their rubber pads.
- Not checked by the tool: the two fan frames. Their STEP bodies are open shells.

## Open items

Before the first print:

- **Owner: measure the Pi cooler** with calipers (footprint, base, pin height)
  and set `cool_*`. Confirm the NVMe heatsink height (`nv_h`).
- **Print `export/fit-test.3mf`** and try every snap, a nut, 3 mm acrylic and the
  ZY12PDN. The snaps are calculated, not tested. The square corners need a clean
  groove end: remove any blob there.
- Print the base (10.5 mm solid) and the fan duct (solid between shell and funnel)
  with low infill.

With the parts in hand:

- Check the FFC routes from the 52Pi B12 to both HATs. They are not modelled.
- Check that the splice is at most 7 mm thick and lies flat on the 52Pi HAT. If
  not, set `sp_h`, `sp_l`.
- Each fan lead must leave its fan at its sleeve hole. Turn the fan if not.
- The Pi ports sit 2.2 mm behind the front face. Check that a USB-A plug seats
  fully. If not, reduce `fr_gap` (≥ 0.1) or increase `port_m`.
- Check that the USB-C plug seats fully with the 0.5 mm recess. If not, set
  `usbc_rec` to 0.

## Files

| Path (`hardware/rbpi/`) | What                                                           |
| :---------------------- | :------------------------------------------------------------- |
| `rbpi-case.sc`          | SolidCraft design with the drawing sheets, saved without cache |
| `parts/`                | part STEP of the stack (input, do not edit)                    |
| `export/*.3mf`          | one print file per printed part, on its print face             |
| `export/*-panel.dxf`    | laser cut paths                                                |
| `export/rbpi-case.step` | case, cable and cooling bodies                                 |
| `export/fit-test.3mf`   | three small cut-outs of the real parts, to print first         |
| `drawings/`             | drawing PDF, assembly PDF, one PNG per sheet                   |
| `renders/`              | stills and the two exploded animations                         |
| `cad/`                  | the `rbpi-case` tool                                           |

`git diff` on the `.sc` file needs the textconv driver (`.gitattributes`):
`git config diff.solidcraft.textconv "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli textconv"`.

## Tool

`hardware/rbpi/cad` is a uv project. It drives SolidCraft in one headless
session. `solidcraft-cli` comes with the SolidCraft app, not the flake.

```nu
just generate --cad                       # everything below, in one session
cd hardware/rbpi/cad                      # the single steps:
uv run rbpi-case check        # features in error, outside size, interference
uv run rbpi-case export       # 3MF, DXF, STEP
uv run rbpi-case drawings     # PDF, PNGs; saves the sheets into the design
uv run rbpi-case stills       # renders/*.png
uv run rbpi-case animation    # exploded.gif, exploded-back.gif
uv run rbpi-case assembly     # assembly PDF and PNGs, fit-test.3mf
```

The first command after a design change takes about 7 min: it rebuilds the
modelled threads. It then keeps a cached copy in `cad/.work` (gitignored) and the
next commands start in about a minute. A full `build` takes about 9 min.

Traps:

- Change the model only in a session that opened `rbpi-case.sc` itself, as
  `apply` does. After an edit in a cached copy, SolidCraft 0.73 loses the moves of
  bodies between components.
- Turn off the `Thread*` and `CoolThread*` features before a larger edit, and on
  again after it. Each rebuild is slow with them.
- The design has hidden helper parts: smooth rods for the pictures (the edges of the threads
  turn the rods black in wide views) and the fit test pieces.
- Do not use `motion.export_animation`. It moves all parts at once and the boards
  cut through the leads. `render.py` moves them in stages (`PARTS`).

To rebuild the design from nothing: insert `parts/rbpi-parts.step` into a new
design, save it, then run `uv run rbpi-case --design <file> apply <stages>` with all stages in
the order that `uv run rbpi-case apply --help` prints. Turn the threads off
before `v7_stage9` and on after `v7_stage11`. This full replay is not tested; `v8` and
`v9` on the v7 design are.

## Rack interface

In the rack the case lies on its +X side (the side without acrylic). It rests
on the +X rims of base and lid (2 mm proud of the side panel). Height then 73:
fits 2U (88.9). Footprint 187 × 155: fits a 10" rack. Two M3 inserts in the
base +X face fix it to a shelf. The stand inserts and the four lid-top inserts
stay for standing use and stacking. The
rack (Zyxel AX7501, Razer Blade, Hue bridge, switch) is not designed yet.

## History

| Version | Date       | What                                                                                                 |
| :------ | :--------- | :--------------------------------------------------------------------------------------------------- |
| v1, v2  | 2026-12-07 | Voronoi shell, then an inner box with organic fan arms. Rejected: no purpose, gaps                   |
| v3      | 2026-12-08 | New parametric design: base and lid on the rods, walls in grooves, two funnels                       |
| v4      | 2026-12-08 | Closed fan chamber, USB-C in the base, stands, threaded rods cut to length                           |
| v5      | 2026-12-09 | Shrouds with fan sleeves, back frame                                                                 |
| v6      | 2026-12-09 | Round funnels that meet on one edge, modelled cables                                                 |
| v7      | 2026-12-11 | 73 × 155 × 187, leads through the stack, soldered harness, cooler with threads, drawings             |
| v8      | 2026-12-27 | Square corners on all walls, more grille area, detailed board and drive models, new drawing set      |
| v9      | 2026-12-28 | Click-in power board, fans and back frame, captive nuts, easy-fit grooves, fit test, assembly sheets |

The full history is in git: `git log -- hardware/rbpi docs/CASE.md`.
