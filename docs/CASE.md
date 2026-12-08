# rbpi Case

The case for the rbpi node: Pi 5 + 52Pi B12 + Seeed dual M.2 HAT + Radxa Penta
SATA HAT (4× 2.5" SSD), two Noctua NF-A4x20 in the owner's shrouds, ZY12PDN
12 V trigger. Parts list and wiring: [HARDWARE.md](HARDWARE.md). Later this case
goes into a small self-built rack (see [Rack](#rack-interface)).

![iso](../hardware/rbpi/renders/iso.png)

## Files

All files live in `hardware/rbpi/`. `flux push artifact` skips `hardware/`
(`--add-ignore-paths` in `.github/workflows/publish-manifests.yaml`).

| File                       | What                                                                                   |
| :------------------------- | :------------------------------------------------------------------------------------- |
| `rbpi-case.sc`             | SolidCraft design. Source of truth. Saved without model cache (rebuilds on open).      |
| `parts/rbpi-parts.step`    | The part models (Shapr3D export, 200 bodies, shrouds included). Imported in the `.sc`. |
| `export/frame.3mf`         | Print: Frame, laid on its back face.                                                   |
| `export/front-plate.3mf`   | Print: Front Plate, laid on its outer face.                                            |
| `export/lid.3mf`           | Print: Lid, laid on its top face.                                                      |
| `export/acrylic-panel.dxf` | Laser cut: acrylic side panel (mm, layers `OUTLINE` and `CUT`).                        |
| `export/rbpi-case.step`    | The four case parts as STEP (for other CAD tools).                                     |
| `renders/*.png`            | iso, front, back, left (acrylic), top, exploded, section YZ.                           |

The Shapr3D original (`.private/rbpi.x_t`, 26 MB Parasolid) is not in git.
SolidCraft cannot read `.x_t`; the STEP holds the same geometry.

Git diff of the design: `git config diff.solidcraft.textconv "solidcraft-cli textconv"`
(the CLI is `/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli`).
`.gitattributes` maps `*.sc` to it.

## Concept

Axes: +Y = back (fans), -Y = front (plugs), +Z = up. -X = acrylic side (no HAT
pins), +X = cable side (GPIO, HAT pins).

- **Inner box** (around the stack, not the shrouds): closed floor, lid, front
  plate, +X wall, acrylic window on -X. Voronoi vents in floor, lid and front
  plate only.
- **Outer cage** (around shrouds and fans): edge bars only, faces open, so the
  shrouds stay visible. The back rectangle carries two fan rings. 16 organic arms
  (pipes on 3D splines, flat front and back) tie the rings to the bars.
- The shrouds are the owner's design, unchanged. They hang on the stack rods
  through the "Hands" plate (y 43.3), the back end of the inner box.
- The ZY12PDN sits in two rails in the floor at the front. Its USB-C is flush
  with the front plate (`pd_dy`).

## Print parts

| Part          | Process                   | Orientation     | Volume (cm³) | Bbox (mm)            |
| :------------ | :------------------------ | :-------------- | :----------- | :------------------- |
| Frame         | FDM, MK4S                 | back face down  | 95.5         | 72.6 × 132.2 × 177.7 |
| Front Plate   | FDM, MK4S                 | outer face down | 20.2         | 72.6 × 2.4 × 175.3   |
| Lid           | FDM, MK4S                 | top face down   | 11.5         | 72.6 × 87.9 × 2.4    |
| Acrylic Panel | laser, 3 mm (`t_acr` 2–5) | flat            | 42.1         | 3 × 81.9 × 171.7     |

Printer: Prusa MK4S (250 × 210 × 220), Student Project House Zentrum. Frame
standing on its back is 177.7 mm tall: fits. Material: PETG or PLA, dark
(render colour `#2b2d30`).

## Assembly

![exploded](../hardware/rbpi/renders/exploded.png)

1. Press 4 M3 heat-set inserts into `RackInsert*` (frame underside).
2. Build the stack on the M2.5 rods with the shrouds attached (Hands plate).
3. Slide the stack into the Frame from the front. The rods go into `LegHole*`.
   The -X screw blocks are only `blk_n` = 4 mm wide, so the Hands plate passes.
4. Push the ZY12PDN into the floor rails (button up, notch `PDButtonNotch`).
5. Screw the fans to the fan rings from behind (4× each, `d_fan_screw` 3.4).
6. Route cables through the tie slots (`Tie*`, 2.5 mm zip ties) on the +X wall.
7. Front Plate: 5× M2.5 thread-forming screws into `FrontPilot*`.
8. Acrylic Panel: 6× M2.5 into `AcrPilot*`. Lid: 4× M2.5 into `LidPilot*`; the
   rod tips go through `RodHole*`.

## Hardware (BOM additions)

| Item                          | Qty | Use                                   |
| :---------------------------- | :-- | :------------------------------------ |
| M2.5 × 6 thread-forming screw | 15  | front plate (5), acrylic (6), lid (4) |
| M3 heat-set insert, 4 mm      | 4   | rack interface                        |
| M3 × 16 fan screw             | 8   | fans to rings (or Noctua's own)       |
| Zip tie 2.5 mm                | ~5  | cable routing                         |
| Acrylic sheet 3 mm            | 1   | ~90 × 180 mm                          |

## Parameters

All sizes are parameters (SolidCraft: Parameters panel). Main ones:

| Name        | Value       | Meaning                                                |
| :---------- | :---------- | :----------------------------------------------------- |
| `wall`      | 2.4         | printed wall                                           |
| `clr`       | 0.2         | fit clearance                                          |
| `t_acr`     | 3           | acrylic thickness (2–5); the frame follows (`frame_t`) |
| `box_xn/xp` | 30.5 / 34.2 | inner faces -X / +X                                    |
| `box_yf/yh` | 42.2 / 43.3 | inner front / back end of inner box                    |
| `cage_yb`   | 87.6        | back of the cage (fan covers)                          |
| `box_zb/zt` | 34 / 138.9  | floor top (at -34) / lid underside                     |
| `bar`       | 6           | cage edge bar section                                  |
| `fan_z1/z2` | 4 / 83.3    | fan centres                                            |
| `ring_od`   | 54          | fan ring outer diameter                                |
| `d_pilot`   | 2.2         | M2.5 thread-forming pilot                              |
| `d_insert`  | 4           | M3 insert hole                                         |
| `pd_dy`     | 1.14        | ZY12PDN shift so the USB-C is flush                    |

The organic arm splines (`ArmPaths`) have fixed points; they do not follow
`fan_z*` or `cage_yb`. Re-draw them after a change there.

## Timeline

Folders: `Frame` (inner box, screw blocks, power, cage bars, fan holders, rack
and leg holes, pilot holes, cable ties, organic arms, floor vents), `Front Plate`,
`Lid`, `Acrylic Panel`. Components: `Enclosure` → `Frame`, `Front Plate`, `Lid`,
`Acrylic Panel`; `rbpi-parts` holds the imported parts. Exploded view:
`Assembly`.

## Rack interface

Height 177.7 mm ≈ 4U (177.8). Footprint 72.6 × 132.2 mm. 4× M3 inserts in the
underside: two at the front blocks, two at the back cage corners. The rack
(router Zyxel AX7501, Razer Blade, Hue bridge, switch) is not designed yet.

## Checks done

- Interference: case vs. all 200 part bodies = 0; case parts vs. each other = 0.
- All print faces set; 3MF exports lie flat.

## Open work (for the next agent)

Do these in order. Read the memory note on SolidCraft quirks first (file
access only in the agent temp folder; copy files in and out).

1. **3D struts into the shrouds.** The owner wants organic supports from the
   cage edge bars into the shroud funnels, in 3D, so the shrouds sit stable.
   Pads must lie behind y 43.3 on the outer funnel faces (the stack slides in
   from the front with the shrouds on it). Section the Upper and Lower shroud
   bodies first to get their surfaces. Use `form.pipe` on `sketch.spline3d`, then
   cut with the shroud body + `clr`.
2. **Pi 5 copper active cooler** (part 8) and **6 mm M.2 2280 heatsinks**
   (part 7): no models yet. Search the shop pictures and dimensions, model them
   parametric in a `Cooling` component, place them, re-run interference.
3. **Printability:** chamfer or gusset the screw blocks that overhang when the
   Frame stands on its back. Slice in PrusaSlicer and check supports.
4. **Arms follow parameters:** drive `ArmPaths` points from `fan_z*`, `cage_yb`.
5. **Test print** the Front Plate first (cheap) to check the port cut-outs.
6. **Rack** design (own doc).

## History

- 2026-12-07: v1. One shell with Voronoi on all faces. Rejected: the owner
  wants open cage faces and organic supports only around the fans.
- 2026-12-08: v2. Inner box + edge-bar cage + organic fan arms, Front Plate,
  Lid, Acrylic Panel, exports, exploded view, renders.
