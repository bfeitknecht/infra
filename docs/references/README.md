# Hardware references

Manuals, datasheets and product briefs for the parts in
[HARDWARE.md](../HARDWARE.md), as PDFs next to this file. Downloaded
2026-12-14. A part with no public PDF links to its vendor wiki instead.
Small parts without any documentation are described in
[Small parts](#small-parts-no-manual) below.

## PDFs in this directory

Every file name is a link to the PDF in git. On the docs site the link opens
the same file on GitHub.

| Part                                  | File                                                                                   | What it covers                                                                 |
| :------------------------------------ | :------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------- |
| Zyxel AX7501-B1 router                | [zyxel-ax7501-b1-users-guide-5.17-5.70.pdf](zyxel-ax7501-b1-users-guide-5.17-5.70.pdf) | Full user guide, firmware 5.17–5.70: LAN/DHCP, USB file sharing, UPnP, routing |
| Raspberry Pi 5                        | [raspberry-pi-5-product-brief.pdf](raspberry-pi-5-product-brief.pdf)                   | Product brief: BCM2712, PCIe 2.0 x1 host port, power, mechanical               |
| 52Pi B12 Dual-FPC PCIe HAT            | (no PDF — [52Pi wiki EP-0230](https://wiki.52pi.com/index.php?title=EP-0230))          | ASMedia Gen2 switch, dual FPC out, daisy-chaining                              |
| Radxa ROCK Penta SATA HAT             | [radxa-penta-sata-hat-product-brief.pdf](radxa-penta-sata-hat-product-brief.pdf)       | Product brief: 4x SATA + eSATA, JMB585, power options, top-board header        |
| Seeed PCIe→Dual M.2 HAT               | [seeed-dual-m2-hat-datasheet.pdf](seeed-dual-m2-hat-datasheet.pdf)                     | Datasheet: ASM1182E PCIe 2.0 switch, M.2 sizes, Hailo-8/8L and Coral support   |
| Noctua NF-A4x20 5V PWM fan            | [noctua-nf-a4x20-5v-pwm-specification.pdf](noctua-nf-a4x20-5v-pwm-specification.pdf)   | Spec sheet: 5 V, 0.10 A, 4-pin PWM, dimensions, MTBF                           |
| Noctua NF-A4x20 5V PWM fan            | [noctua-nf-a4x20-5v-pwm-infosheet.pdf](noctua-nf-a4x20-5v-pwm-infosheet.pdf)           | One-page overview with the same key numbers                                    |
| Patriot P300 256 GB (rbpi NVMe0)      | [patriot-p300-product-sheet.pdf](patriot-p300-product-sheet.pdf)                       | Product sheet: PCIe Gen3 x4, NVMe 1.3, Phison E13T, speeds per capacity        |
| Samsung 970 EVO 250 GB (rbpi NVMe1)   | [samsung-970-evo-datasheet.pdf](samsung-970-evo-datasheet.pdf)                         | Datasheet: Phoenix controller, TBW, power states                               |
| Samsung 980 PRO 1 TB (rzbl NVMe)      | [samsung-980-pro-datasheet.pdf](samsung-980-pro-datasheet.pdf)                         | Datasheet: PCIe Gen4 x4, Elpis controller, TBW, power                          |
| Samsung 870 EVO 4 TB (rzbl SATA)      | [samsung-870-evo-datasheet.pdf](samsung-870-evo-datasheet.pdf)                         | Datasheet: SATA III, 4 TB variant specs, TBW                                   |
| Razer Blade 15 Base 2019 (RZ09-03009) | [razer-blade-15-base-2019-master-guide.pdf](razer-blade-15-base-2019-master-guide.pdf) | Razer master guide: ports, keyboard, BIOS, power                               |

Chips without public datasheets, noted so nobody hunts for them:

- **JMB585** (Radxa Penta SATA HAT SATA controller): no public datasheet. The
  Radxa product brief and
  [Radxa docs](https://docs.radxa.com/en/accessories/storage/penta-sata-hat)
  cover the board.
- **ASM1182E / ASM1184E** (ASMedia PCIe Gen2 packet switches in the Seeed HAT
  and the 52Pi B12): no public datasheet. The Seeed datasheet and the 52Pi wiki
  describe the boards.

## Small parts (no manual)

Measurements and wiring facts from [ASSEMBLY.md](../ASSEMBLY.md),
[CASE.md](../CASE.md) and the parts photos in [HARDWARE.md](../HARDWARE.md).

| Part                           | Facts                                                                                                                                                                               |
| :----------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| M.2 NVMe heatsinks (#7)        | 2×, 6 mm tall with thermal pad, base 16 × 67 mm (2280 length). One per rbpi NVMe.                                                                                                   |
| Pi 5 active cooler (#8)        | Copper pin heatsink + acrylic plate, no fan. Pins flush with the heatsink edges, no lip (the case models this shape).                                                               |
| PWM Y-splitter (#12)           | 1-to-2, standard PC PWM pinout. **Not used**: the custom fan harness replaced it.                                                                                                   |
| Molex IDE→floppy adapter (#11) | 18 AWG, 30 cm. Floppy end cut off; 12 V + GND soldered to the ZY12PDN pads. The Molex plug enters the Penta socket from above.                                                      |
| SH1.0→Dupont breakout (#13)    | SH1.0 4P, 200 mm, Dupont 1P male. Its SH1.0 end is the Pi fan plug of the harness; the Dupont ends are cut off and spliced.                                                         |
| ZY12PDN PD trigger (#10)       | Solder-pad ("welding line") version, 5/9/12/15/20 V modes, set to **12 V fixed**. Pads VOUT+/− opposite the USB-C. No backfeed protection: never barrel + Molex + Pi USB-C at once. |
| M2.5 standoffs (#14)           | 30 pcs, 6 mm thread over 5 mm body (brass).                                                                                                                                         |
| Threaded rods (#15)            | 5× M2.5 × 150 mm (case uses 105 mm + 30 mm per rod pair, see CASE.md).                                                                                                              |
