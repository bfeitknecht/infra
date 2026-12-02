---
title: "0xbf: Overkill Infrastructure"
sub_title: "Three nodes, zero host SSH, gitless GitOps, and a Razer Blade running Kubernetes"
author: "Basil Feitknecht · 0xbf.ch"
theme:
  path: theme.yaml
---

<!--
Present:
  presenterm docs/presentation/slides.md

With speaker notes (two terminals):
  presenterm docs/presentation/slides.md --publish-speaker-notes
  presenterm docs/presentation/slides.md --listen-speaker-notes

In Ghostty / terminals without font_size support:
  ghostty --font-size=24 -e presenterm docs/presentation/slides.md

Light room / projector:
  switch `path: theme.yaml` above to `path: theme-light.yaml`
-->

The premise: why build this?
===

<!--
speaker_note: |
  Welcome! This is the story of building an unapologetically overkill personal
  platform over 76 days: one Oracle Cloud free-tier VM, one Raspberry Pi 5,
  and one 2019 gaming laptop booting immutable Linux from a USB stick.
  Own the joke early: nobody *needs* Kubernetes, Talos, Cilium, and Kata
  Containers to host a blog and Jellyfin. The goal was to treat a homelab like
  a small production platform — immutable hosts, declarative state, strict
  failure domains, and zero manual drift. Keep pacing brisk: ~1 to 1.5 min/slide.
-->

<!-- column_layout: [3, 2] -->
<!-- column: 0 -->

A personal platform I own **end to end**:

- **Public web:** site, blog, gallery, ATProto PDS, git mirrors
- **Identity:** one passkey SSO for family, friends, and myself
- **Home cloud:** streaming, photos, files, location history, backups
- **Dev box:** a NixOS VM inside Kubernetes, reachable from my phone
- **Zero click-ops:** every disk, route, cert, and secret declared in git

<!-- pause -->

> Yes, running eBPF, Gateway API, Kata VMs, Knative, and SOPS for one person
> and their family is completely absurd. **That's the point.**

<!-- column: 1 -->

```
  no SSH on hosts
  no kubectl apply
  no git clone in cluster
  no Cloudflare proxy
  no vendored CRDs
  no clicked state
```

<span class="muted">Repo:</span> `github.com/bfeitknecht/infra`
<span class="muted">Tag:</span> `v1.115.0` · `2026-12-01`

<!-- end_slide -->

By the numbers
===

76 calendar days of the **GENESIS** workspace (`2026-09-13` → `2026-11-28`):

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

| Metric                 |                                                     Count |
| ---------------------- | --------------------------------------------------------: |
| Active / calendar days |                                               **47** / 76 |
| Repositories           | **6** (`infra`, `apex`, `exhib`, `glob`, `thyme`, `omni`) |
| Commits (+ merged PRs) |                                       **720+** (+123 PRs) |
| Releases / tags        |                           **258** (`infra` at `v1.109.0`) |
| Lines touched          |                                         **+195k / −131k** |

<!-- column: 1 -->

| Cluster today             |                              Count |
| ------------------------- | ---------------------------------: |
| Nodes                     | **3** active (+ **1** NAS planned) |
| Live services             |     **30+** apps & platform layers |
| Public `*.0xbf.ch` routes |             **13** + Knative whims |
| SOPS-encrypted secrets    |        **27** (`*.sops.yaml`, age) |
| Peak single day           |             **66 commits** (Nov 9) |

<!-- reset_layout -->

<span class="dim">Interactive companions in this repo:</span> `docs/web/index.html` <span class="muted">(Atlas)</span> · `docs/web/journey.html` <span class="muted">(Journey)</span>

<!--
speaker_note: |
  Point out the six-repo workspace: infra is the cluster; apex is a Rust/Ratatui
  portfolio (WASM + SSH TUI); exhib is a Hugo gallery + upload processor; glob
  is a Typst blog built on thyme (my own Typst Universe package); omni is Nix
  for every machine including the dev VM.
-->

<!-- end_slide -->

The hardware: cloud free-tier, a Pi, and a gaming laptop
===

<!-- column_layout: [1, 1, 1] -->
<!-- column: 0 -->

## `oci` · control plane

<span class="muted">Oracle Cloud `eu-zurich-1`</span>

- Ampere A1 **free tier**
- 2 OCPU · 12 GB RAM · `arm64`
- 50 GB virtio block volume
- Private `10.20.20.10`
- Tailnet `100.73.186.19`
- **1 open port:** UDP `41641`

<span class="sky">Tainted:</span> control plane, Flux, CoreDNS

<!-- column: 1 -->

## `rbpi` · always-on edge

<span class="muted">Home · `10.10.20.10`</span>

- Raspberry Pi 5 · 16 GB · `arm64`
- 52Pi B12 PCIe Gen2 splitter
- Dual M.2 NVMe (`256 + 250 GB`)
- Radxa Penta SATA HAT + 12V PD
- 2× Noctua 5V PWM (re-pinned!)
- **Known parts BOM:** CHF 203.88

<span class="sage">Role:</span> edge, controllers, observers

<!-- column: 2 -->

## `rzbl` · heavy compute

<span class="muted">Home · `10.10.20.11`</span>

- Razer Blade 15 (2019) · `amd64`
- i7-9750H (6C/12T) · 16 GB RAM
- **GTX 1660 Ti** (6 GB, Turing)
- 1 TB NVMe + **4 TB SATA SSD**
- Boots Talos from a **62 GB USB stick**
- 1 GbE LAN + Tailscale

<span class="accent">Role:</span> GPU, bulk storage, Postgres, VM

<!--
speaker_note: |
  Everyone loves the hardware story:
  - oci is Oracle's always-free ARM instance in Zurich, zero exposed K8s ports.
  - rbpi has a custom 3-board stack with a soldered ZY12PDN USB-C PD trigger
    fixed at 12V and a JST-SH crossover harness for two 5V Noctua fans (feeding
    12V fries them).
  - rzbl is a retired Razer Blade booting Talos Linux off a SanDisk USB stick,
    giving the cluster a CUDA GPU and 4 TB of SATA SSD.
-->

<!-- end_slide -->

Immutable OS: Talos Linux + `topf`
===

No SSH. No shell. No `apt`. Read-only rootfs. Managed purely via gRPC (`talosctl`) and **topf**.

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

```yaml {1-6|8-20|all}
# talos/topf.yaml
clusterName: infra
clusterEndpoint: https://100.73.186.19:6443
kubernetesVersion: 1.37.3
talosVersion: 1.14.7
patchesDir: patches # all/ -> role/ -> node/

nodes:
  - host: oci
    ip: 10.20.20.10
    role: control-plane
    schematicId: "@schematic.oci.yaml"
  - host: rbpi
    ip: 10.10.20.10
    role: worker
    schematicId: "@schematic.rbpi.yaml"
  - host: rzbl
    ip: 10.10.20.11
    role: worker
    schematicId: "@schematic.rzbl.yaml"
```

<!-- column: 1 -->

```yaml {1-8}
# talos/schematic.rzbl.yaml
customization:
  systemExtensions:
    officialExtensions:
      - siderolabs/tailscale
      - siderolabs/intel-ucode
      - siderolabs/nvme-cli
      - siderolabs/kata-containers
      - siderolabs/nvidia-open-gpu-kernel-modules-lts
      - siderolabs/nvidia-container-toolkit-lts
```

- Extensions baked into **Image Factory** installer images
- `rbpi` bakes `rpi_5` overlay + PCIe `config.txt`
- Upgrades: `topf upgrade --submit-to-factory --delete-if-eviction-fails`
- `kubeconfig` is a **24 h cert** (`topf kubeconfig`)

<!--
speaker_note: |
  Highlight why Talos + topf works so well here:
  - You cannot SSH into a node and hotfix anything.
  - Patches layer cleanly: all/ -> control-plane/ -> node/<host>/.
  - Every schematic hashes locally to an Image Factory ID. Want NVIDIA drivers
    or Kata Containers or ZFS later? Add one line to schematic.<node>.yaml and
    run topf upgrade.
  - Note the --delete-if-eviction-fails flag: Knative Serving's 1-replica PDBs
    set minAvailable: 80%, which deadlocks normal node drains!
-->

<!-- end_slide -->

Failure domains & workload placement
===

Rule: **one node failure must take down one role only.**

```text
Internet (80/443/22/2222) ─▶ Zyxel AX7501 ─▶ rbpi (10.10.20.10)
                                              │
 ┌────────────────────────────────────────────┼─────────────────────────────────┐
 │ rbpi · Edge, Core & Observers              │ rzbl · GPU, Bulk & Heavy        │
 │ • Traefik, AGH (.153), kresd/knotd, sshmux │ • GTX 1660 Ti (4 time-slices)   │
 │ • cert-manager, Keel, ts-op (prefer)       │ • Jellyfin, *arr, qBit (VPN)    │
 │ • forgejo, pds, atuin, ntfy, apex, exhib   │ • Immich (ML), Ollama, Music    │
 │ • Prometheus, Alertmanager, Grafana, Gatus │ • authentik, Dawarich, Files    │
 │ • lan-dhcp + lan-dns (static pods)         │ • lan-dhcp + lan-dns            │
 │                                            │ • Time Machine, devil (Kata)    │
 └─────────────────────┬──────────────────────┴────────────────┬────────────────┘
                       │ WireGuard (Tailscale) + Cilium VXLAN  │
              ┌────────┴───────────────────────────────────────┴────────┐
              │ oci · Oracle Cloud Zurich · Control Plane (tainted)     │
              │ • kube-apiserver, etcd, CoreDNS, Flux                   │
              └─────────────────────────────────────────────────────────┘
```

<!-- pause -->

- **Why monitoring lives on `rbpi`:** so it can page my phone when `rzbl` dies.
- **Why controllers prefer `rbpi`:** `rzbl` boots from USB — the cluster never needs it to heal.

<!--
speaker_note: |
  Explain the fate-sharing design:
  - If rbpi is down, WAN ingress is down anyway, so all cluster-healing
    controllers (Flux, cert-manager, Keel, tailscale-operator, local-path)
    prefer rbpi with soft affinity weight 100.
  - If rzbl is down (or rebooting its USB stick), public sites, git, DNS,
    monitoring, and alerting stay completely up.
  - Stateless pods (glob, ddns, knative-serving, metrics-server) float freely.
-->

<!-- end_slide -->

Gitless GitOps: OCI artifacts only
===

The cluster **never clones Git** and never reads a working tree.

```text
  edit ─▶ commit ─▶ just release X.Y.Z
                       │ (yamlfmt + kustomize build + CRD tag check)
                       ▼ (atomic push HEAD + tag vX.Y.Z)
                    GitHub Actions
                       │ flux push artifact oci://ghcr.io/bfeitknecht/infra
                       ▼
                    GHCR OCI Artifact (immutable semver >=1.0.0)
                       │
                       ▼
                    Flux OCIRepository ─▶ SOPS decrypt ─▶ reconcile
```

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

```yaml {1-12}
# kubernetes/flux/source.yaml
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: flux-system
  namespace: flux-system
spec:
  interval: 10m0s
  url: oci://ghcr.io/bfeitknecht/infra
  ref:
    semver: ">=1.0.0"
  secretRef:
    name: ghcr-pat
```

<!-- column: 1 -->

### Why gitless?

- **Immutable releases:** every deploy is a versioned OCI digest
- **Hard gate:** `just release` checks formatting, builds **every** Kustomization, and verifies CRD tags match Helm charts
- **Zero `kubectl apply`:** a broken tag blocks reconcile until the next tag
- **Zero git credentials** in the cluster — only a read-only GHCR pull token

<!--
speaker_note: |
  This is one of the coolest patterns in the repo. Flux does NOT watch a Git
  branch. GitHub Actions packages the entire repo into an OCI artifact on every
  v* tag and pushes it to GHCR. Flux pulls the highest semver tag >=1.0.0.
  Mention the just check script: it parses every Flux Kustomization path from
  cluster/*.yaml, runs kubectl kustomize on each, and cross-checks that every
  pinned CRD GitRepository tag matches its Helm chart version!
-->

<!-- end_slide -->

The Kustomization DAG & the CRD rule
===

Flux server-side dry-runs an entire Kustomization before applying **anything** inside it.

<!-- column_layout: [3, 2] -->
<!-- column: 0 -->

```text
cluster/crds.yaml  (pinned upstream GitRepositories, prune: false)
  gateway-api v1.7.0 │ traefik v43.0.0 │ prometheus 94.2.0
  k8up 4.10.1 │ knative-operator v1.24.1 │ sshpiper 0.6.0
          │
          ▼
cluster/infrastructure.yaml
  storage ──▶ cilium (+prometheus-crds) ──▶ ipam
                 └──▶ cert-manager ──▶ traefik (+gw, +traefik-crds)
                                          ├──▶ tailscale
                                          └──▶ monitoring
  storage ──▶ egress-tailscale ──▶ backup (+k8up-crds)
  knative-operator-crds ──▶ knative-operator ──▶ knative-serving
  keel · gpu · kata  (independent)
          │
          ▼
cluster/applications.yaml  (one dir = one ns = one Kustomization)
```

<!-- column: 1 -->

### The iron rule

**Never put a CR and its CRD source in the same Kustomization.**

- Dry-run sees an unknown CRD → entire Kustomization fails → even the HelmRelease that would create the CRD never runs!
- Example: Cilium creates its CRDs at runtime, so `CiliumLoadBalancerIPPool` lives in separate `ipam` (`dependsOn: cilium`).
- **Never vendor CRD YAML.**
- Bonus: `$patch: delete` strips **15 unused Traefik Hub CRDs** to save apiserver RAM.

<!--
speaker_note: |
  This lesson cost ~20 of those early 60 tags in September.
  Also point out `prune: false` on every CRD Kustomization so a transient source
  glitch can never cascade-delete all CRDs and wipe out routes or backups.
  And notice `authentik` depends on `k8up-crds` (for its Backup Schedule) — NOT
  on `backup`, so a backup fault can never block SSO login!
-->

<!-- end_slide -->

Three tiers of application delivery
===

Not everything deserves a git tag in `infra`.

| Tier                                         | Release trigger                 | How it updates                                                                        | Examples                                                       |
| -------------------------------------------- | ------------------------------- | ------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| **Tier 1** <span class="sky">Pinned</span>   | `just release X.Y.Z` in `infra` | Pinned image tags; Renovate PR → merge → tag                                          | Forgejo, authentik, Immich, Jellyfin, `*arr`, PDS, Atuin, ntfy |
| **Tier 2** <span class="sage">Keel</span>    | Tag in app repo → `:latest`     | **Keel** polls registry digest & rolls Deployment; Flux `spec.ignore` on image        | `apex` (`0xbf.ch`), `glob` (`blog`), `exhib` (`gallery`)       |
| **Tier 3** <span class="accent">Whims</span> | `kn service create`             | **Knative Serving** in `whimsy` ns (outside Flux!), scale-to-zero, zero git manifests | Instant `https://<name>.0xbf.ch` experiments                   |

<!-- pause -->

```nu
# Tier 3 whim: zero manifests, automatic HTTPS, scales to zero
let img = "ghcr.io/bfeitknecht/sketch:0.1.0"
kn service create sketch --image $img --port 8080 -n whimsy
# -> live at https://sketch.0xbf.ch via Knative net-gateway-api
```

<!--
speaker_note: |
  Explain why three tiers beat one-size-fits-all:
  - Tier 1 gives strict reproducibility and rollback for stateful / critical apps.
  - Tier 2 means publishing a blog post or updating my portfolio never touches
    the infra repo — CI pushes :latest, Keel notices the digest changed, and
    Flux ignores /spec/template/spec/containers/0/image so they don't fight.
  - Tier 3 gives "Vercel at home" for weekend experiments via Knative Serving.
-->

<!-- end_slide -->

Networking: decade subnets, Cilium eBPF & Tailscale
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Addressing: `10.<loc>.<fn>.<host>`

|  Zone   | Home (`10`)     | OCI (`20`)      | Purpose            |
| :-----: | --------------- | --------------- | ------------------ |
|  `10`   | `10.10.10.0/24` | `10.20.10.0/24` | Infra, router, DNS |
|  `20`   | `10.10.20.0/24` | `10.20.20.0/24` | K8s nodes & LBs    |
|  `30`   | `10.10.30.0/24` | `10.20.30.0/24` | Storage / internal |
| `40–60` | `10.10.40–60`   | —               | LAN, IoT, DMZ      |

### Cilium eBPF (`1.20.5`)

- `kubeProxyReplacement: true`
- `socketLB.hostNamespaceOnly: true` _(for Kata VMs)_
- LB-IPAM pool `10.10.20.128/25`, L2 on `rbpi end0`
- **LB IP rule:** `100 + (port mod 100)`
  `DNS :53 → .153` · `SMB :445 → .145` · `GW → .128`

<!-- column: 1 -->

## Two load-bearing kernel rules

### 1. Rule `5200` on `rzbl` (LAN hijack fix)

`rbpi` advertises `10.10.20.0/24`; VXLAN through `rbpi` SNAT broke.
`rzbl` advertises its own `/32` + routes `10.10.0.0/16` via `table main`.

### 2. Rule `5190` on all nodes (loop fix!)

```yaml {1-9}
# talos/patches/all/04-tailscale-loop.yaml
apiVersion: v1alpha1
kind: RoutingRuleConfig
name: "5190"
dst: 10.244.0.0/16
iifName: lo
fwMark: 524288 # 0x80000 (tailscaled)
fwMask: 16711680 # 0xff0000
action: unreachable
```

<span class="muted">Stopped `tailscaled` from routing WireGuard over `cilium_host` → VXLAN → WireGuard (7 s stalls every 90 s!).</span>

<!--
speaker_note: |
  Rule 5190 is a legendary debug story! Every 1-2 minutes API calls from home
  to OCI timed out for ~7 seconds, dropping k8up leases and metrics-server.
  etcd was sub-400ms. Turned out tailscaled advertised the cilium_host pod-CIDR
  IP as a direct peer endpoint, so peers tried to send WireGuard inside Cilium
  VXLAN inside WireGuard! Firewall rules failed because both peers pinged and
  conntrack allowed replies. Blocking tailscaled's fwmark to 10.244.0.0/16 at
  routing rule priority 5190 killed the bug permanently.
-->

<!-- end_slide -->

DNS: our own, on both home nodes
===

LAN DNS must start **without** the API, Cilium or Flux.

```text
LAN clients (DHCP) ─────────┐
Tailnet (split .internal) ──┴▶ AdGuard Home · 10.10.20.153 (rbpi LB)
                                 │ ad-blocking · UI: agh.internal
                                 │ sole upstream: 10.96.0.53
                                 ▼
                               kresd · 10.96.0.53 (rbpi)
                                 ├─ *.internal ─▶ knotd (127.0.0.1)
                                 │   • *.internal     -> 10.10.20.128
                                 │   • router.internal -> 10.10.10.1
                                 └─ public ─────▶ recursion + DNSSEC
```

<!-- pause -->

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

- **The ISP trap:** Zyxel firmware hijacks port `53` on the home segment. Pointing router DNS at a LAN resolver creates a loop.
- **The fix:** router DHCP off; `lan-dhcp` + `lan-dns` (AGH, kresd, knotd) as Talos **static pods** on `rbpi` and `rzbl`

<!-- column: 1 -->

- **Public DNS:** Cloudflare **grey-cloud only** (no MITM proxy)
- `favonia/cloudflare-ddns` keeps `0xbf.ch`, `*.0xbf.ch`, `*.pds.0xbf.ch` synced to WAN IP `31.164.81.63`

<!--
speaker_note: |
  Walk through the diagram top to bottom.
  Notice how neat knotd is: one 20-line zone file in git
  (applications/dns/knot/internal.zone). Wildcard *.internal goes to Traefik's
  LB IP .128, so adding a new internal app never needs a DNS edit — while
  explicit records like router.internal override the wildcard for non-cluster
  LAN hardware.
-->

<!-- end_slide -->

Ingress, Gateway API, TLS & dual SSH ports
===

Pure **Gateway API** (`v1.7.0` experimental, Traefik `v3.8`) — zero Ingress objects.

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Three TLS certificate chains

1. **Public:** `0xbf.ch` + `*.0xbf.ch`
   Let's Encrypt wildcard via Cloudflare DNS-01
2. **ATProto handles:** `*.pds.0xbf.ch`
   Second-level wildcard (LE `*.0xbf.ch` matches 1 label!)
3. **Internal CA (`*.internal`):**
   Self-bootstrapped 10y CA with **critical X.509 Name Constraints** (`permitted: [internal]`)
   - Explicit `dnsNames` list (browsers reject `*.internal`)
   - A leaked CA key can **never** sign for real domains

<span class="muted">Router quirk: Zyxel refuses to NAT-forward to LB `.128`, so Traefik binds `hostPort` 80/443/22/2222 on `rbpi`.</span>

<!-- column: 1 -->

## Two SSH ports, two philosophies

```text
  WAN :22   ─▶ Traefik gitssh (TCPRoute)
               └─▶ Forgejo git SSH directly
                   (authenticates real user keys)

  WAN :2222 ─▶ Traefik muxssh (TCPRoute)
               └─▶ sshmux (sshpiper v1.6.1)
                   ├─ Pipe "owner" (bf + GitHub keys)
                   └─ Pipe "apex"  (someone|apex|guest)
                        └─▶ apex-tui (Ratatui SSH!)
```

- Try it: `ssh -p 2222 0xbf.ch`
- New SSH TUI = a new `Pipe` CRD, **never** a new WAN port
- `devil` has **no** WAN port: Tailscale SSH only

<!--
speaker_note: |
  Two gems to highlight:
  1. The name-constrained internal CA — even if you install it in macOS and iOS
     trust stores, the critical Name Constraint extension prevents it from ever
     being accepted for any domain outside `.internal`.
  2. sshpiper replaced a custom OpenSSH container: routes are Kubernetes Pipe
     CRDs, and `owner` trusts my GitHub keys directly.
-->

<!-- end_slide -->

Secrets, identity & zero-trust boundaries
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Secrets: SOPS + `age`

- **27** `*.sops.yaml` files live in git
- Encrypted to **2 age keys**: `anti` (MacBook) + `devil` (VM)
- Flux decrypts in-cluster via `sops-age`
- Agents seed **random** secrets straight into `sops --encrypt` — plaintext is never printed or saved

## Naming discipline

- Public apps named by **purpose**:
  `videos`, `photos`, `files`, `music`, `locations`, `git`, `auth`, `blog`, `gallery`
- Internal tools named by **software**:
  `sonarr.internal`, `agh.internal`, `gatus.internal`

<!-- column: 1 -->

## Identity: `authentik` (`auth.0xbf.ch`)

- Single IdP, **invitation-only**, Passkey + TOTP
- One mail sender: `noreply@0xbf.ch` (Proton SMTP)
- **OIDC:** Forgejo, Grafana, Immich, Jellyfin, Dawarich
- **Forward Auth:** copyparty, Navidrome, gallery `/upload`, `*arr`, qBittorrent, Gatus
- **Groups:** `family`, `friends`, `developers`, `authentik Admins`

### Header-trust defense

Apps trusting `X-authentik-*` (`copyparty`, `navidrome`, `exhib`) enforce **Cilium NetworkPolicies** admitting **only Traefik**, plus `strip-identity` middleware on public `/shr/` share links.

<!--
speaker_note: |
  Also mention the identity separation rule: personal account `bf` (io@0xbf.ch)
  vs native break-glass `admin` (admin@0xbf.ch) — never mixed.
  And Forgejo runs with ENABLE_INTERNAL_SIGNIN=false and ACCOUNT_LINKING=login
  (never auto, because authentik users can edit their own email).
-->

<!-- end_slide -->

What actually runs: the application catalog
===

<!-- column_layout: [1, 1, 1] -->
<!-- column: 0 -->

## Own web & dev

- **apex** `0xbf.ch`
  Ratatui WASM + SSH TUI
  Monochrome **Anubis** PoW on `/cv`
- **glob** `blog.0xbf.ch`
  Typst blog (`@preview/thyme`)
- **exhib** `gallery.0xbf.ch`
  Hugo gallery + `/upload` editor
- **Forgejo** `git.0xbf.ch`
  Hourly pull mirrors of GitHub
- **ATProto PDS** `pds.0xbf.ch`
- **Atuin** `atuin.0xbf.ch` (E2EE)

<!-- column: 1 -->

## Media & home

- **Jellyfin** `videos.0xbf.ch`
  NVENC transcode + SSO + Quick Connect
- **In-app requests:** Jellyfin Enhanced → **Seerr** → Sonarr / Radarr
- **Media pipeline:** Sonarr, Radarr, Lidarr, Prowlarr, Bazarr, FlareSolverr
- **qBittorrent + gluetun**
  Proton VPN kill-switch, self-healing NAT-PMP + DHT probes, ratio `0`
- **Navidrome** `music.0xbf.ch`
- **Time Machine** `smb://.145`

<!-- column: 2 -->

## Data, AI & ops

- **Immich** `photos.0xbf.ch`
  GPU ML + Postgres 16 VectorChord
- **Dawarich** `locations.0xbf.ch`
  PostGIS timeline + Immich GPS sync
- **copyparty** `files.0xbf.ch`
  Per-user `/u/` + `/shared` + `/shr/`
- **Ollama** (cluster-only)
  `qwen2.5-coder:7b` on GTX 1660 Ti
  _(GPU time-sliced into **4 slots**)_
- **ntfy** `ntfy.internal`
  iPhone push for Alertmanager + Gatus

<!--
speaker_note: |
  Mention a couple fun touches:
  - Unified 0xbf circle mark and monochrome branding injected across Forgejo,
    authentik, Jellyfin, Immich, copyparty, and even Anubis (replacing xess.min.css
    via a URLRewrite sidecar!).
  - GTX 1660 Ti is time-sliced into 4 virtual slots by the NVIDIA device plugin
    so Jellyfin, Immich ML, and Ollama can all share one 6 GB Turing card.
-->

<!-- end_slide -->

`devil`: a NixOS dev VM inside Kubernetes
===

My persistent dev machine & coding-agent host runs as a **Kata Containers** VM pod on `rzbl`.

<!-- column_layout: [3, 2] -->
<!-- column: 0 -->

```text
Mac (Ghostty/Zed) ─Tailscale SSH─┐
iPhone (Rex app)  ─Tailscale SSH─┴▶ devil (Kata QEMU VM)
                                     • NixOS, systemd PID 1
                                     • /nix on PVC (nh survives!)
                                     • opencode + Claude Code
                                     • NO sshd, Service, or route
```

### The Kata `/dev/shm` rabbit hole

- Kata backs guest RAM with `rzbl`'s `/dev/shm` (**8.3 GB**); full shm = silent QEMU `SIGBUS`
- Custom `configuration-qemu.toml`: `default_memory = 1024`, `reclaim_guest_freed_memory = true`
- Guest kernel param: `page_reporting.page_reporting_order=5` (reclaim 128 KiB blocks, not 2 MiB!)
- Tried a second isolated Kata VM (`opencode.internal` + bubblewrap) — retired at 78% RAM on `rzbl`

<!-- column: 1 -->

```yaml {1-10}
# applications/devil/deployment.yaml
metadata:
  annotations:
    io.katacontainers.config.hypervisor.kernel_params: >-
      page_reporting.page_reporting_order=5
spec:
  runtimeClassName: kata-qemu
  nodeSelector:
    kubernetes.io/hostname: rzbl
  automountServiceAccountToken: false
  resources:
    requests: { cpu: "1", memory: 3Gi }
    limits: { cpu: "6", memory: 5Gi }
```

> "The cheapest isolation wall is the one you do not run."

<!--
speaker_note: |
  Explain the persistence trick: initContainer seed-nix copies bootstrap Nix
  store paths into the PVC, and the container boots
  /nix/var/nix/profiles/system/init (the last nh os switch).
  And explain why Rex + Tailscale SSH is so clean: start an agent or build on
  the Mac, close the lid, check in from the iPhone over ssh://devil.
-->

<!-- end_slide -->

Observability, off-site backups & automation
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Observability (`rbpi`)

- **kube-prometheus-stack 94** (15d / 15 GB NVMe)
- Stock 40 dashboards **disabled** → curated set + custom **`0xbf` home dashboard**
- **Flux status** via `kube-state-metrics` CR state
- **Gatus** probes through the real public edge (+ TLS cert expiry)
- **nvidia_gpu_exporter 2.0** (NVML on `rzbl`)
- Alerts → **ntfy** (`ntfy.internal`) → iPhone push

## Automation

- **GitHub** is origin (`CI`, `GHCR`, Typst Universe)
- **Forgejo** keeps hourly **pull mirrors** as backup
- **Mend Renovate App** + shared `renovate/default.json5`
  Groups Helm charts + CRD tags, `flake.lock`, Typst packages, Dockerfile ARGs

<!-- column: 1 -->

## Backups: `k8up` + the relay trick

```text
  k8up (restic, encrypted)
     │  S3 over HTTP :3900 (WireGuard transport)
     ▼
  tailscale-relay (ns egress)
     │  UNTAGGED user device ("k8s-relay")
     │  socat :3900 -> 100.101.234.110:3900
     ▼
  Friend's NAS (Garage S3, shared-in)
```

- **Why the relay?** Tailscale strips tags across shares — `tag:infra` and `tag:k8s` **cannot reach shared-in machines**!
- Nightlies <span class="sage">green since Nov 26</span>: `atuin`, `authentik`, `forgejo`, `pds`
- **Next gate:** restore drill + bulk Schedules (`immich`, `copyparty`, `samba`, `exhib`)

<!--
speaker_note: |
  The tailscale-relay trick is a classic Tailscale gotcha that surprises even
  experienced users: shared-in machines are user-scoped, so tagged cluster nodes
  cannot see them. One tiny pod with an untagged authkey + socat bridges the
  whole cluster to a friend's off-site Garage S3 bucket.
  Emphasize the discipline: "Rule until restore drill & bulk Schedules pass:
  test data only for photos and bulk files."
-->

<!-- end_slide -->

The path: 76 days from one Pi to `v1.109.0`
===

| Era                      | Dates     | What happened                                                                                                                                                 |
| ------------------------ | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1. Foundation**        | Sep 13–30 | Talos + Flux OCI (`v1.0.0`), Flannel → Cilium, Gateway API, DNS → OCI; **60 tags in 15 days**                                                                 |
| **2. Dev box & Nix**     | Oct       | `devil` Kata VM, `tailscale-relay`, `atuin`, `omni` Nix flake, `apex` begins                                                                                  |
| **3. Sites & 2nd node**  | Nov 8–16  | `thyme` on Universe, `glob`, `exhib`, `apex` live; **66 commits on Nov 9**; `rzbl` joins (GPU + 4 TB)                                                         |
| **4. Identity & scale**  | Nov 17–20 | authentik SSO, Grafana v2, Immich, copyparty, K8s `1.35→1.36→1.37` in one night, port `22`/`2222` cutover                                                     |
| **5. Real use & ghosts** | Nov 21–26 | `devil` → `rzbl`, ghost VM exorcism, `sshpiper`, `echo` → `anti` Mac migration, backups turn green                                                            |
| **6. The great upgrade** | Nov 27–28 | Retire isolated `opencode` VM & Forgejo runner, GitHub primary + Renovate App, **~45 upgrades** (`v1.103→v1.109`, PG 17→19 & 14→16, Talos 1.14.7, K8s 1.37.3) |

<!-- pause -->

<span class="muted">Explore every commit, tag, and roadmap curve interactively:</span> `docs/web/journey.html`

<!--
speaker_note: |
  Notice how the architecture *simplified* in phases 5 and 6!
  Early on we built an in-cluster Forgejo runner, an in-cluster Renovate
  CronJob, an isolated opencode Kata VM, per-task sandbox VMs, a browser
  terminal, and browsh over SSH. By Nov 28 we deleted everything that cost RAM
  or maintenance without earning its keep. Good infra isn't just adding pieces —
  it's deleting the wrong ones.
-->

<!-- end_slide -->

Hall of fame: what broke (and what it taught)
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

- **`0xbf` unquoted in YAML = integer `191`**
  Broke Grafana, Dawarich, and authentik branding
- **Tailscale + Cilium VXLAN loop**
  `tailscaled` picked `cilium_host` → 7 s API stalls every 90 s (fixed: rule `5190`)
- **Ghost `devil` on `rbpi`**
  Orphan QEMU survived a node move, kept the copied Rex identity, and answered instead of the new VM
- **Flux drops `*.png` twice**
  Dropped on `flux push artifact` AND in source-controller → ship icons as `binaryData` ConfigMaps

<!-- column: 1 -->

- **Kata `/dev/shm` silent `SIGBUS`**
  Filled 8.3 GB shm → QEMU died with zero guest logs
- **`register-nix-paths.service` deadlock**
  Hung systemd's job queue — VM stayed up while SSH froze at banner exchange
- **11 alerts = silent phone**
  Combined Alertmanager webhook exceeded ntfy's body limit (`max_alerts: 5` fixed it)
- **`--skip-local-2fa` silent no-op**
  Forgejo 16 accepted the CLI flag and stored nothing in the DB

<!--
speaker_note: |
  This slide always gets laughs and nods from anyone who has operated
  Kubernetes or Linux in anger. Pick your favorite 3-4 stories to riff on
  depending on time (YAML 191, the ghost VM, and Flux dropping PNGs twice are
  guaranteed hits).
-->

<!-- end_slide -->

Next chapter: planned off-site media NAS (~30 TB)
===

**Goal:** a 4th node at a family site running **only the media stack** (`~30 TB` usable).

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

### Why add node #4?

- Moves **Jellyfin, `*arr`, qBittorrent, Navidrome, Seerr, Bazarr** + bulk library off `rzbl`
- `rzbl` focuses cleanly on `devil`, `ollama`, `authentik`, `immich`, `dawarich`
- Pairs with cheap `rzbl` RAM bump (`16 → 32 GB` DDR4 SODIMM, `< 100 CHF`)

<!-- column: 1 -->

### Hardware shortlist (barebone)

| Candidate                                         | CPU / iGPU              |   Bays    |   ECC   | Net        |   Est. |
| ------------------------------------------------- | ----------------------- | :-------: | :-----: | ---------- | -----: |
| **Aoostar WTR MAX** <span class="accent">★</span> | R7 PRO 8845HS (780M)    | 6 + 5 M.2 | **Yes** | 2×10G SFP+ |  ~$600 |
| Minisforum N5 Pro                                 | AI 9 HX PRO 370         |  5 + M.2  | **Yes** | 10G + 5G   |  ~$950 |
| UGREEN DXP6800 Pro                                | i5-1235U (Quick Sync)   | 6 + 2 M.2 |   No    | 2×10G      | ~$1100 |
| DIY Jonsbo + N355                                 | Intel N355 (Quick Sync) |  6 SATA   |   No    | 2.5G       |  ~$290 |

<!-- reset_layout -->

<span class="muted">★ Front-runner:</span> **Aoostar WTR MAX** — ECC RAM for ZFS, ~18 W idle (no HDDs), 6× 3.5" + 5 M.2, BYO OS (Talos!).
<span class="dim">Trade-off: Intel Quick Sync is rock-solid for Jellyfin; AMD VAAPI works well for 2–3 transcodes while most clients direct-play.</span>

<!--
speaker_note: |
  Explain the design split:
  - Right now rzbl is doing double duty as gaming-laptop GPU/dev box AND media
    server on a single 4 TB SSD.
  - Offloading media to a quiet 6-bay ZFS box at family's place gives 30+ TB of
    redundant storage AND separates bulk media from personal compute/databases.
-->

<!-- end_slide -->

NAS architecture on Talos: ZFS, Tailscale & migration
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Storage: ZFS on Talos

Talos has **no `mdraid`** — use official system extensions:

```yaml {1-6}
# talos/schematic.nas.yaml (planned)
customization:
  systemExtensions:
    officialExtensions:
      - siderolabs/tailscale
      - siderolabs/zfs
      - siderolabs/amdgpu # or siderolabs/i915
      - siderolabs/amd-ucode
```

- One **RAIDZ2** pool (survives **2** dead drives):
  - `6 × 8 TB` ≈ **32 TB usable**
  - `6 × 10 TB` ≈ **40 TB usable**
- Exposed to pods via `StorageClass: local-path-zfs`

<!-- column: 1 -->

## Cluster join & migration

- Joins over Tailscale (`tag:infra`, `/32` auto-approved)
- Different LAN → **no rule `5200`**, keep **rule `5190`**
- Tainted `node-role/media`: only media pods land there
- Migration: `rsync` 4 TB from `rzbl` over Tailscale → flip PVs

### Three open questions before buying

1. **Site upload bandwidth** — direct edge vs stream over tailnet via `rbpi`?
2. **Disk budget** — 6× 8 TB vs 6× 10 TB drives?
3. **Human IPMI** — no BMC on consumer NAS boxes; who hits power?

<!--
speaker_note: |
  Highlight how seamlessly a 4th off-site node fits the existing architecture:
  because the control plane is already in Zurich over Tailscale and every node
  config is a topf schematic + patch directory, adding a node in another house
  is just one entry in talos/topf.yaml and one schematic file.
  Also invite audience opinions on the Aoostar WTR MAX vs DIY Quick Sync!
-->

<!-- end_slide -->

What's next & future overkill
===

<!-- column_layout: [1, 1] -->
<!-- column: 0 -->

## Immediate (`NOW`)

- [ ] **Backup restore drill** (`forgejo`) + bulk k8up Schedules _(gate for real photos & files)_
- [ ] **Age key** off-machine backup
- [ ] **`rzbl` RAM** `16 → 32 GB` (< 100 CHF)
- [ ] **Dawarich** phone app + disable password login
- [ ] **Time Machine** on `anti` + macOS rice (`omni`)
- [ ] **`rbpi` case** final assembly
- [ ] **`thyme` 0.2.0** merged → release `glob 0.1.8`

<!-- column: 1 -->

## Owner projects & someday

- **`radio.0xbf.ch`** — live-coded **Strudel** music + Icecast / Liquidsoap + Navidrome library
- **Second brain** — Obsidian vault in Forgejo → public digital garden + private wiki behind authentik
- **Own comments** for blog & gallery
- **Mesh & protocols someday:**
  XMPP (Prosody), Mumble, I2P, Yggdrasil, Reticulum, Meshtastic, wasmCloud, ATProto knot/spindle

<!--
speaker_note: |
  Emphasize that even an overkill homelab stays disciplined: real family data
  doesn't go into Immich until a restore drill actually proves the restic
  backup comes back cleanly.
-->

<!-- end_slide -->

Demo & questions
===

<!-- jump_to_middle -->

# Thanks — let's break something live

<!-- new_line -->

| Where               | Link / command                                                 |
| ------------------- | -------------------------------------------------------------- |
| Portfolio & TUI     | `https://0xbf.ch` · `ssh -p 2222 0xbf.ch`                      |
| Blog & Gallery      | `https://blog.0xbf.ch` · `https://gallery.0xbf.ch`             |
| Git & Mirrors       | `https://github.com/bfeitknecht/infra` · `https://git.0xbf.ch` |
| Interactive Atlas   | `docs/web/index.html`                                          |
| Interactive Journey | `docs/web/journey.html`                                        |

<!-- new_line -->

<span class="muted">Want to see</span> `flux get kustomizations`<span class="muted">, the live Atlas, or</span> `ssh -p 2222 0xbf.ch`<span class="muted">?</span>

<!--
speaker_note: |
  Open floor for Q&A!
  Good live demos ready to go:
  1. `ssh -p 2222 0xbf.ch` (Ratatui SSH portfolio over sshpiper)
  2. Open `docs/web/index.html` (Topology + Planned NAS toggle + Request Path Tracer)
  3. Open `docs/web/journey.html` (Phase scrubber + commit heatmap)
  4. `flux get kustomizations` and `kubectl get nodes -o wide`
-->
