# Hardware

Home-lab Talos Linux Kubernetes cluster. One control plane `oci` in cloud. Two workers at home `rbpi` and `rzbl`. All nodes are provisioned with [topf](https://postfinance.github.io/topf). This file records hardware and provisioning state.

## Worker node `rbpi`: Raspberry Pi 5 (arm64)

### Host OS

- **Talos Linux 1.14.8** on Pi 5 (upgraded by `topf`, latest `just talos`). Boot from microSD.
- **System extensions are in image:** `tailscale`, `nvme-cli`. See `talos/schematic.rbpi.yaml` with `rpi_5` overlay. See Cluster topology below.
- **NVMe support:** NVMe driver is in Talos kernel `CONFIG_BLK_DEV_NVME=y`. `nvme-cli` extension adds userspace tool. It is not a driver.
- Talos on Pi 5 is community-tested. It is not officially supported. Example is `rpi_5` imager target and community talos-rpi5 builder.
- Note: `dtparam=pciex1`, `dtparam=pciex1_gen=3` are Pi `config.txt` params. On Talos, bake them into image via imager `config.txt` mechanism or SBC overlay. Do not edit on running system.
- **PCIe interrupts:** do not use `dtoverlay=pcie-32bit-dma-pi5` with the NVMe disks. It selects an interrupt controller without MSI-X. The Samsung 970 EVO then has one shared interrupt, loses signals and stalls (`timeout, completion polled` in `dmesg`, 30 s each, 2026-12-30). The default controller has 8 interrupts for all devices: `pcie_ports=compat` keeps them for the disks. Check: `dmesg` shows `4/0/0` and `2/0/0` queues. The SATA HAT (JMB585) needs the overlay: solve this conflict before you install it.

### PCIe topology note

52Pi B12 splitter uses ASMedia PCIe switch (Gen2 variant). It supports two PCIe devices at same time. It limits link to **Gen 2**. Seeed dual M.2 HAT is PCIe 2.0 with ASM1182E switch. It can use Hailo8/8L/Coral but no accelerator is installed. Both M.2 slots hold NVMe SSDs (`/dev/nvme0n1`, `/dev/nvme1n1`). Gen 2 end-to-end is consistent. Limit is accepted by design.

## Worker node `rzbl`: Razer Blade 15 Base (2019), GTX 1660 Ti (amd64)

- **Model:** Razer Blade 15" Base – GTX 1660 Ti (2019), RZ09-03009
- **CPU:** 9th Gen Intel Core i7-9750H, 6 cores / 12 threads, 2.6 GHz base / 4.5 GHz turbo, 12 MB cache, Intel HM370 chipset
- **GPU:** NVIDIA GeForce GTX 1660 Ti, 6 GB GDDR6 (Turing, TU116. No RT cores. Full CUDA support.)
- **RAM:** 16 GB dual-channel DDR4-2667 (2x 8 GB), expandable to 32 GB
- **Storage:** M.2 NVMe PCIe 3.0 x4 SSD + 2.5" SATA slot
- **Ports:** 3x USB 3.2 Type-A, Thunderbolt 3 (USB-C), HDMI, mini-DisplayPort, Gigabit Ethernet
- **Wireless:** Intel Wireless-AC 9560 (802.11ac, Bluetooth 5)
- **Role in cluster:** Talos **worker** node `rzbl` at `10.10.20.11`. Control plane is OCI Ampere A1 `oci` at `10.20.20.10`. Pi `rbpi` is also worker. GTX 1660 Ti is the only discrete GPU in cluster. No other node has GPU.
- Note: 1660 Ti is CUDA-capable (Turing). It works with NVIDIA device plugin and GPU operator in Kubernetes. On Turing, Talos uses open-source NVIDIA modules `nvidia-open-gpu-kernel-modules-lts` + `nvidia-container-toolkit-lts` (580.x LTS). See `talos/schematic.rzbl.yaml`. Modules are baked into installer image. You cannot add extensions on running node.
- **Known cause of a sudden drop: AC loss.** On 2026-12-28 the node lost AC at 13:40, ran on battery for 201 minutes and died at 17:00. It looked like a crash. Prometheus also shows AC off on 2026-12-20 at about 17:07, and the node booted again at about 23:50. The owner did not unplug it on 2026-12-28. Why AC went off is unknown: suspect the plug, the adapter or the cable. Check `node_power_supply_online` and `node_power_supply_capacity` first. The `NodeOnBattery` alert warns after 5 minutes.
- **Gotcha:** Secure Boot must be off. After the battery ran empty on 2026-12-28, the firmware had it on again and the node did not boot. Turn it off in the BIOS setup.

## Control-plane node `oci`: Oracle Cloud Ampere A1 (arm64)

- **Provider / region:** Oracle Cloud Infrastructure, `eu-zurich-1`
- **Shape:** Ampere A1 (Arm). **2 OCPU / 12 GB RAM** (as observed on running node)
- **CPU:** 2x Arm Neoverse-N1 (Ampere Altra; `CPU implementer 0x41`, `CPU part 0xd0c`), arm64
- **RAM:** 12 GB (`MemTotal` about 11.6 GiB), no swap
- **Boot disk:** 50 GB Block Volume (`/dev/sda`, virtio, model `BlockVolume`)
- **Network:** `eth0` (virtio). Private `10.20.20.10`, public `140.238.213.197`, tailnet `100.73.186.19` (cluster API endpoint)
- **Role:** control-plane node, tainted. Pure control plane since 2026-11-29 (no workloads; `resolver` DNS pod moved to rbpi)
- **Talos:** 1.14.8 running (declared 1.14.8 in `talos/topf.yaml`); extensions: `tailscale`; `bootloader: sd-boot` (`talos/schematic.oci.yaml`)
- **Gotcha:** VCN security list allows only UDP 41641 (Tailscale WireGuard). No cluster ports are exposed. Manage over tailnet. Node tailscale key must never expire. Expired key takes API endpoint down.

## Cluster topology & Talos provisioning (verified)

Three nodes. All three are enrolled in `talos/topf.yaml` (oci, rbpi, rzbl). Applied with [topf](https://postfinance.github.io/topf).

| Node   | Role                          | Address                                 | Board                            | Talos extensions (schematic file)                                                                                                          |
| ------ | ----------------------------- | --------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `oci`  | control-plane (tainted, none) | `10.20.20.10` (tailnet `100.73.186.19`) | Oracle Cloud Ampere A1 (arm64)   | `tailscale` (`talos/schematic.oci.yaml`, `bootloader: sd-boot`)                                                                            |
| `rbpi` | worker                        | `10.10.20.10`                           | Raspberry Pi 5 (arm64)           | `nvme-cli`, `tailscale` + `rpi_5` overlay (`talos/schematic.rbpi.yaml`)                                                                    |
| `rzbl` | worker                        | `10.10.20.11`                           | Razer Blade 15 Base 2019 (amd64) | `tailscale`, `intel-ucode`, `nvme-cli`, `nvidia-open-gpu-kernel-modules-lts`, `nvidia-container-toolkit-lts` (`talos/schematic.rzbl.yaml`) |

- Extensions are baked into installer image. They are selected by schematic ID. You cannot install them on running node. `topf` hashes each `schematic.*.yaml` to image-factory ID. Edit to schematic changes node image on next `topf upgrade`.
- Flow: Boot generic Talos media to maintenance mode. Run `topf apply` (a new cluster: `just talos --bootstrap`) to write machine config. After that, `just talos` runs `topf upgrade` to re-image a node when declared Talos version or schematic differs from running version. Custom boot media is needed only for first boot or recovery.
- Tailnet `--advertise-routes` are per node in `talos/patches/node/<host>/03-tailscale.yaml`: `oci` advertises `10.20.20.0/24`; `rbpi` advertises `10.10.10.0/24,10.10.20.0/24`.

## Parts List

| #   | Part                             | Spec/Variant                                                                                              | Qty | Total (CHF) | Ref. Number      | Date         |
| :-- | :------------------------------- | :-------------------------------------------------------------------------------------------------------- | :-- | :---------- | :--------------- | :----------- |
| 1   | Raspberry Pi 5                   | 16 GB RAM                                                                                                 | 1   | -           | -                | -            |
| 2   | Imou microSD                     | 64 GB, microSDXC, UHS-I, U3/V30 (boot medium; `topf` re-images to the declared Talos 1.14.8)              | 1   | 15.90       | -                | Delivered    |
| 3   | 52Pi Dual-FPC PCIe HAT (B12)     | ASMedia Gen2 PCIe switch, dual FPC out, bottlenecks to Gen 2 (accepted)                                   | 1   | 25.79       | 3050317770738061 | Mar 2, 2025  |
| 4   | Radxa ROCK Penta SATA HAT        | For RPi 5. 4x SATA + eSATA, JMB585 (needs `pcie-32bit-dma-pi5`), ships with its own custom FFC            | 1   | 62.49       | 3050317770718061 | Mar 2, 2025  |
| 5   | Seeed PCIe→Dual M.2 HAT          | 2x M.2 NVMe (both populated); Hailo/Coral-capable but no accelerator installed, PCIe 2.0, ASM1182E switch | 1   | 18.53       | 3052013889338061 | Mar 30, 2025 |
| 6   | SpotPear PCIE FPC cable          | PCIE-FPC-5CM-Bend, 90R differential. For Pi 5 to Seeed M.2 HAT link                                       | 1   | 2.70        | 3076228418308061 | Sep 13, 2026 |
| 7   | M.2 2280 NVMe heatsinks          | 6 mm, w/ thermal pad                                                                                      | 2   | 9.78        | 3076228418368061 | Sep 13, 2026 |
| 8   | Pi 5 Active Cooler (copper)      | Heatsink + acrylic plate, without fan                                                                     | 1   | 11.49       | 3073905593408061 | Jun 1, 2026  |
| 9   | Noctua NF-A4x20 5V PWM           | 40x40x20 mm, brown, 4-pin PWM (A2543), 5 V, max 0.1 A each. Damaged if run at 12V                         | 2   | 38.58       | -                | -            |
| 10  | ZY12PDN USB-C PD trigger         | Solder-pad ("Welding line") version, 5/9/12/15/20 V modes, set to 12V fixed                               | 1   | 1.85        | 3073944133918061 | Jun 8, 2026  |
| 11  | Molex IDE → floppy 4-pin adapter | 18 AWG, 30 cm. HAT power lead: floppy end cut, 12 V + GND soldered to the ZY12PDN                         | 1   | 1.71        | 3073944133938061 | Jun 8, 2026  |
| 12  | 4-pin PWM Y-splitter             | 1-to-2, standard PC PWM pinout. Not used: custom fan harness ([CASE.md](CASE.md#assembly))                | 1   | 1.58        | 3073944133958061 | Jun 8, 2026  |
| 13  | SH1.0 → Dupont breakout          | SH1.0 4P, 200 mm, Dupont 1P male. Its SH1.0 end is the Pi fan plug of the harness                         | 1   | 2.32        | 3073944133978061 | Jun 8, 2026  |
| 14  | M2.5 brass standoffs             | 6 mm thread / 5 mm, 30 pcs                                                                                | 1   | 3.15        | 3073944134018061 | Jun 8, 2026  |
| 15  | Brass threaded rods              | M2.5 × 150 mm                                                                                             | 5   | 8.01        | 3073944133898061 | Jun 8, 2026  |
| 16  | Zyxel AX7501 router              | 10 GbE, 10G plan. Pi 5's Ethernet is 1 GbE, so throughput through the Pi caps at 1 Gb/s                   | 1   | -           | -                | -            |
| 17  | Razer Blade 15 Base (2019)       | i7-9750H, GTX 1660 Ti 6 GB, 16 GB DDR4-2667, TB3, GbE. Talos worker node                                  | 1   | -           | -                | -            |

**Known total: CHF 203.88** (plus Pi 5 16GB, AX7501, and Razer Blade. Prices not in the order data)

### Part photos

Vendor photos. The case models these shapes (pins flush to the heatsink edges,
no lip; the Molex plug enters the Penta socket from above).

| Part                                  | Photo                                                                             |
| :------------------------------------ | :-------------------------------------------------------------------------------- |
| 3: 52Pi B12, top                      | ![52Pi B12 dual-FPC PCIe HAT](hardware/52pi-b12.png)                              |
| 3: 52Pi B12, package                  | ![52Pi B12 package: screws, pillars, FFCs, header](hardware/52pi-b12-package.png) |
| 3, 6: PCIe FFC cables                 | ![PCIe FFC cables](hardware/pcie-ffc-cables.png)                                  |
| 7: NVMe heatsink (16 × 67 mm)         | ![NVMe heatsink, flat base and pins](hardware/nvme-heatsink.png)                  |
| 7, 8: copper pin heatsinks (no lip)   | ![copper pin heatsinks](hardware/copper-heatsinks.png)                            |
| 10: ZY12PDN (pads opposite the USB-C) | ![ZY12PDN USB-C PD trigger](hardware/zy12pdn.png)                                 |
| 11: Molex → floppy adapter            | ![Molex to floppy adapter](hardware/molex-floppy-adapter.png)                     |

## References

Manuals, datasheets and product briefs for the parts above, as PDFs in
`docs/references/` (downloaded 2026-12-14). A part with no public PDF links to
its vendor wiki. On the docs site a file link opens the PDF on GitHub.

| Part                                  | File                                                                                              | What it covers                                                                 |
| :------------------------------------ | :------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------- |
| Zyxel AX7501-B1 router                | [zyxel-ax7501-b1-users-guide-5.17-5.70.pdf](references/zyxel-ax7501-b1-users-guide-5.17-5.70.pdf) | Full user guide, firmware 5.17–5.70: LAN/DHCP, USB file sharing, UPnP, routing |
| Raspberry Pi 5                        | [raspberry-pi-5-product-brief.pdf](references/raspberry-pi-5-product-brief.pdf)                   | Product brief: BCM2712, PCIe 2.0 x1 host port, power, mechanical               |
| 52Pi B12 Dual-FPC PCIe HAT            | (no PDF — [52Pi wiki EP-0230](https://wiki.52pi.com/index.php?title=EP-0230))                     | ASMedia Gen2 switch, dual FPC out, daisy-chaining                              |
| Radxa ROCK Penta SATA HAT             | [radxa-penta-sata-hat-product-brief.pdf](references/radxa-penta-sata-hat-product-brief.pdf)       | Product brief: 4x SATA + eSATA, JMB585, power options, top-board header        |
| Seeed PCIe→Dual M.2 HAT               | [seeed-dual-m2-hat-datasheet.pdf](references/seeed-dual-m2-hat-datasheet.pdf)                     | Datasheet: ASM1182E PCIe 2.0 switch, M.2 sizes, Hailo-8/8L and Coral support   |
| Noctua NF-A4x20 5V PWM fan            | [noctua-nf-a4x20-5v-pwm-specification.pdf](references/noctua-nf-a4x20-5v-pwm-specification.pdf)   | Spec sheet: 5 V, 0.10 A, 4-pin PWM, dimensions, MTBF                           |
| Noctua NF-A4x20 5V PWM fan            | [noctua-nf-a4x20-5v-pwm-infosheet.pdf](references/noctua-nf-a4x20-5v-pwm-infosheet.pdf)           | One-page overview with the same key numbers                                    |
| Patriot P300 256 GB (rbpi NVMe0)      | [patriot-p300-product-sheet.pdf](references/patriot-p300-product-sheet.pdf)                       | Product sheet: PCIe Gen3 x4, NVMe 1.3, Phison E13T, speeds per capacity        |
| Samsung 970 EVO 250 GB (rbpi NVMe1)   | [samsung-970-evo-datasheet.pdf](references/samsung-970-evo-datasheet.pdf)                         | Datasheet: Phoenix controller, TBW, power states                               |
| Samsung 980 PRO 1 TB (rzbl NVMe)      | [samsung-980-pro-datasheet.pdf](references/samsung-980-pro-datasheet.pdf)                         | Datasheet: PCIe Gen4 x4, Elpis controller, TBW, power                          |
| Samsung 870 EVO 4 TB (rzbl SATA)      | [samsung-870-evo-datasheet.pdf](references/samsung-870-evo-datasheet.pdf)                         | Datasheet: SATA III, 4 TB variant specs, TBW                                   |
| Razer Blade 15 Base 2019 (RZ09-03009) | [razer-blade-15-base-2019-master-guide.pdf](references/razer-blade-15-base-2019-master-guide.pdf) | Razer master guide: ports, keyboard, BIOS, power                               |

Chips without public datasheets, noted so nobody hunts for them:

- **JMB585** (Radxa Penta SATA HAT SATA controller): no public datasheet. The
  Radxa product brief and
  [Radxa docs](https://docs.radxa.com/en/accessories/storage/penta-sata-hat)
  cover the board.
- **ASM1182E / ASM1184E** (ASMedia PCIe Gen2 packet switches in the Seeed HAT
  and the 52Pi B12): no public datasheet. The Seeed datasheet and the 52Pi wiki
  describe the boards.

### Small parts (no manual)

Measurements and wiring facts from [CASE.md](CASE.md) and the part photos above.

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

## Build Outline

```
Zyxel AX7501 (10 GbE plan; Pi caps at 1 GbE) ── Ethernet ── Raspberry Pi 5 16GB
                                      │  Host OS: Talos Linux 1.14.8 (community port)
                                      │  Role: worker node (control plane = OCI Ampere A1)
                                      │  Extensions: tailscale, nvme-cli
                                      │  Boot: Imou 64GB microSD (UHS-I U3)
                                      │  config.txt params baked into Talos image:
                                      │    dtparam=pciex1, dtparam=pciex1_gen=3,
                                      │
                                      ├─ Cooling (CPU):
                                      │    Copper active cooler + acrylic plate
                                      │    └─ Fan 1: Noctua NF-A4x20 5V PWM  [tach master. Required]
                                      │
                                      ├─ Cooling (secondary):
                                      │    Fan 2: Noctua NF-A4x20 5V PWM
                                      │    → NVMe heatsink / SATA HAT airflow
                                      │
                                      ├─ Fan wiring (custom harness, CASE.md):
                                      │    Pi fan header (JST-SH 4-pin, 5V)
                                      │    └─ one heat-shrink splice (soldered)
                                      │        ├─ Fan 1 (lower, tach)
                                      │        └─ Fan 2 (upper, tach not connected)
                                      │    Warning: 5V fans die at 12V
                                      │
                                      └─ PCIe (single lane via 52Pi B12 ASMedia
                                           Gen2 switch. Gen 2 bottleneck accepted):
                                            ├─ Branch A: Radxa Penta SATA HAT
                                            │    ├─ 4x SATA bays (EMPTY: no drives
                                            │    │   bought) + 1x eSATA (front)
                                            │    ├─ FFC: use Radxa INCLUDED custom
                                            │    │   cable (HAT-side connector differs)
                                            │    └─ Power: ZY12PDN (12V fixed, green LED)
                                            │         → 5.5/2.5mm barrel, center-positive
                                            │         (alt: ATX via Molex to floppy adapter)
                                            │         Warning: no backfeed protection. Never
                                            │           barrel + Molex at once, never Pi USB-C too
                                            └─ Branch B: Seeed Dual M.2 HAT (PCIe 2.0)
                                                 ├─ FFC: SpotPear 5cm bend cable
                                                 ├─ M.2 NVMe SSD (heatsink #1). Storage
                                                 └─ M.2 NVMe SSD #2 (heatsink #2). Storage (no AI accelerator)

Worker node rzbl (same tailnet / Talos cluster):
  Razer Blade 15 Base 2019 (RZ09-03009)
    ├─ Host OS: Talos Linux 1.14.8 (amd64)
    ├─ CPU: i7-9750H, 6C/12T, 2.6/4.5 GHz
    ├─ GPU: NVIDIA GTX 1660 Ti 6GB GDDR6 (CUDA, Turing)
    ├─ RAM: 16GB DDR4-2667 (max 32GB)
    ├─ Storage: M.2 NVMe PCIe 3.0 x4 + 2.5" SATA slot
    ├─ Network: GbE / Wi-Fi 5 (AC 9560). Joins over Tailscale
    ├─ Extensions: tailscale, intel-ucode, nvme-cli, nvidia-open-gpu-kernel-modules-lts, nvidia-container-toolkit-lts
    └─ Role: AI/GPU workloads (NVIDIA GPU Operator), heavy compute
```

## Provisioning

1. **Talos (rbpi):** bake `dtparam=pciex1`, `dtparam=pciex1_gen=3` into image config.txt. Set machine config via boot medium. Install Tailscale extension. Use Talos disks/volumes for storage (NVMe + SATA). Fan control is automatic after tach is detected.
2. **Worker provisioning (rzbl):** Boot generic Talos media on Blade to maintenance mode. Add node to `talos/topf.yaml` with `schematicId: "@schematic.rzbl.yaml"` and node patch dir `talos/patches/node/rzbl/` (with real NIC name and NVMe `disk.dev_path`). Run `topf apply`. NVIDIA open-source driver extensions and tailscale/intel-ucode/nvme-cli come from schematic. Schedule GPU workloads via NVIDIA device plugin.

## Case (rbpi)

The rbpi stack lives in a printed case (v9, modelled, not printed yet). Drawings,
files, bill of materials and the build steps: [CASE.md](CASE.md).

## Bandwidth Note

All storage on Pi shares single PCIe lane. Link is limited to **Gen 2** by 52Pi B12. NVMe and SATA traffic share it. Do not expect full Gen 3 NVMe speed during heavy NAS transfers. This is accepted by design. It is fine for NAS workload. Network: AX7501 10G plan is limited to **1 GbE by Pi 5 Ethernet port**. Razer Blade GbE port has same 1 Gb/s cap. All inter-node LAN traffic is at gigabit speed. Router 10G capability does not change that.

Sources: [Razer Blade 15" Base GTX1660 Ti (2019) RZ09-03009 specs](https://mysupport.razer.com/app/answers/detail/a_id/3643), [iFixit Razer Blade 15 2019](https://www.ifixit.com/Device/Razer_Blade_15_2019), [Kingston memory compatibility RZ09-03009](https://www.kingston.com/en/memory/search/model/106608/razer-blade-15-base-gtx1660-ti-2019-rz09-03009)

## Planned: off-site media node (research 2026-11-28, not bought)

Goal: a fourth node, off-site (family location), that runs only the media
stack and holds ~30 TB usable for the family. It takes jellyfin, the *arr
apps, qbittorrent, navidrome, seerr and the bulk files off rzbl; rzbl keeps
ollama, authentik, immich and dawarich. Owner idea; nothing is
decided.

### Candidates

| Machine                                          | CPU / iGPU (transcode)                      | 3.5" bays + NVMe   | RAM                      | Network                  | Power (measured by reviewers)              | Price (barebone)            |
| ------------------------------------------------ | ------------------------------------------- | ------------------ | ------------------------ | ------------------------ | ------------------------------------------ | --------------------------- |
| **Aoostar WTR MAX** (suggested)                  | Ryzen 7 PRO 8845HS, Radeon 780M (VAAPI/AMF) | 6 + 5 M.2          | up to 128 GB, ECC        | 2x 10GbE SFP+, 2x 2.5GbE | ~18 W idle (no HDDs), 73-89 W all busy     | ~559-699 USD                |
| Minisforum N5 Pro                                | Ryzen AI 9 HX PRO 370, Radeon 890M          | 5 (hot-swap) + M.2 | ECC                      | 10GbE + 5GbE             | n/a                                        | ~899-1039 USD               |
| UGREEN DXP6800 Pro                               | Core i5-1235U, Iris Xe (Quick Sync)         | 6 + 2 M.2          | non-ECC                  | 2x 10GbE                 | n/a                                        | ~1100 USD                   |
| DIY: Jonsbo N3/N4 + CWWK N355 (or N150) Mini-ITX | Intel N355, UHD (Quick Sync)                | 6 SATA on board    | one DDR5 SODIMM, non-ECC | 2.5GbE                   | ~9-10 W idle with SSDs, 30-40 W under load | ~290 USD board + case + PSU |

Notes:

- **Transcoding:** Intel Quick Sync is the most reliable Jellyfin path; AMD
  VAAPI on 780M/890M works but has fewer codec paths. Most family clients
  can direct play; size for 2-3 transcodes. Talos needs the matching
  extension: `siderolabs/i915` (Intel) or `siderolabs/amdgpu` + `amd-ucode`.
- **ECC:** the WTR MAX and N5 Pro take ECC with a PRO CPU; worth it for a
  ZFS box that holds family data.
- **WTR MAX caveats:** 10GbE is SFP+ (copper needs a module), fan noise
  ~35-38 dBA on auto, BYO OS (fine: Talos).

### Storage on Talos

Talos has no mdraid. Use the `siderolabs/zfs` system extension (in the
schematic; load the `zfs` module in the machine config) and one RAIDZ2
pool: 6x 8 TB ≈ 32 TB usable, 6x 10 TB ≈ 40 TB, survives two disk
failures. Create the pool once from a privileged debug pod; local-path
(class `local-path-zfs`) on a dataset serves the PVCs. Check the extension
tag against the Talos version at each upgrade.

### Network and placement

- Joins the cluster over Tailscale like the home nodes: `tag:infra`,
  `--accept-routes --advertise-routes=<own-ip>/32`, route in the tailnet
  `autoApprovers`. It is on another LAN, so the rbpi rule 5200 does not
  apply; add rule 5190 (Tailscale endpoint loop) like every node.
- Label and taint it (`node-role/media`); media workloads select it,
  nothing else lands there. Jellyfin needs its own public path at that
  site (or stays behind the home edge and streams over the tailnet; check
  the upload bandwidth at the site first).
- Moving the media PVCs is a copy (local-path is node-bound): rsync the
  4 TB from `storage-ssd0` over the tailnet, then switch the PVs.

### Open questions for the owner

1. Site upload bandwidth (decides where Jellyfin streams from).
2. Budget for 6 disks (8 vs 10 TB).
3. Who power-cycles the box at the site (no IPMI on these).
