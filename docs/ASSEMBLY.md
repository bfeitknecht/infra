# rbpi Assembly

How to build the rbpi node in its case: power module, fan harness, PCIe chain,
stack and case. Parts: [HARDWARE.md](HARDWARE.md) (parts list) and
[CASE.md](CASE.md) (case parts, bill of materials, design). The renders in
`hardware/rbpi/renders/` show every step (`exploded.gif`, backwards).

Tools: soldering iron, solder, flush cutter, wire stripper (to 30 AWG),
heat gun, multimeter, 5 mm nut driver, double-sided tape. Heat shrink:
1.5 mm (8 pieces, 2:1), 3 mm (1 piece, 60 mm), 6 mm adhesive-lined (1 piece,
16 mm, 3:1).

Target time: 15 min for the case, plus about 45 min for the two harnesses.

## 1. Power module: ZY12PDN to Penta (verified)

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

## 2. Fan harness: two fans on the Pi fan header

One harness, no splitter, no inline plugs: both fan leads are cut to length
and soldered to one JST-SH plug for the Pi 5 fan header. One heat-shrink
splice on the 52Pi HAT holds all joints.

```
Fan 1 (lower, tach) ─┐
                     ├─ splice on the 52Pi HAT ── Pi lead ── JST-SH plug ── Pi 5 FAN header
Fan 2 (upper)       ─┘
```

### Pinout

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

### Parts

- 2 × Noctua NF-A4x20 5V PWM (HARDWARE.md #9).
- 1 × JST-SH 1.0 mm 4-pin pigtail, pre-crimped: the SH1.0 → Dupont breakout
  (HARDWARE.md #13). Cut the Dupont ends off. Do not crimp JST-SH yourself:
  1.0 mm pitch needs a special crimper.
- Heat shrink (see the tool list).

### Lengths

Measure each lead in the case (step 3), not on the bench. The model gives the
runs below; add 15 mm to each for the strip length and the joint. Keep the
pigtail at least 40 mm long: a shorter lead is hard to plug in.

| Lead                                   | Run in the model |
| :------------------------------------- | :--------------- |
| Fan 1: fan back to the splice rear end | 126 mm           |
| Fan 2: fan back to the splice rear end | 127 mm           |
| Pi lead: splice front end to the plug  | 22 mm            |

### Steps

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

## 3. PCIe chain

1. Connect the Pi 5 FFC port to the 52Pi B12, and the B12 branch ports to the
   HATs: the Radxa cable (included with the Penta, its HAT-side connector
   differs) to the Penta, the SpotPear 5 cm bend cable to the Seeed M.2 HAT.
2. Seat each FFC straight, contacts the right way. These links are fragile.
3. M.2 NVMe sticks into the Seeed HAT, a 6 mm heatsink with its thermal pad on
   each.

## 4. Stack and case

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

## 5. Before power-on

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

Provisioning (Talos image, machine config): [HARDWARE.md](HARDWARE.md).
