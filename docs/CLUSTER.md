# Cluster rules and failure notes

Read the sections that apply to your change.
The full notes per component (how, why, history) are in `docs/COMPONENTS.md`:
**read the section of a component before you change it**, and update it in the
same commit. Owner runbook: `docs/OPERATIONS.md`.

## What this is

Declarative infra for a hybrid Talos Linux cluster (Talos 1.15.0, K8s 1.37.4). One control plane in Oracle Cloud `eu-zurich-1` at `10.20.20.10` (oci). Two workers at home: `10.10.20.10` (rbpi, Pi 5) and `10.10.20.11` (rzbl, Razer Blade 15, i7-9750H, GTX 1660 Ti). Flux manages all cluster state from this repo.

## Rules

Use ASD-STE100. Write short sentences. Be terse and explicit.

The cluster consumes only published OCI artifacts:

```
edit manifests -> git commit -> push vX.Y.Z tag -> CI publishes to ghcr.io/bfeitknecht/infra -> Flux reconciles
```

- Do not run `kubectl apply`. Dry-run is allowed.
- OCIRepository tracks `semver >=1.0.0`. Re-tagging the same commit does nothing. Check tag content with `git show <tag>:<path>`.
- A broken tag can block reconciliation. Use `just release --patch --check` to verify the release without creating a tag.
- `just serve` previews the docs on 127.0.0.1:8080. `just build` writes `docs/web/dist`. Register Markdown pages in `docs/web/build.ts`.
- Owner runs nushell. Write all owner-facing commands in nushell (`let`, `$env.X` only for export, `http get`, `from json`, quoted `"@nameserver"` args).

## Layout

```
flake.nix             dev shell (direnv): topf (built in flake.nix), talosctl, kubectl, flux, helm, kn, cilium, sops, just, bun (docs site only), python3 + uv (scripts), treefmt (all formatters)
images/               flake for the Tangled knot image (CI publish-tangled.yaml, own flake.lock)
images/kms/           disk key server for Talos (Go, not deployed yet)
vendor/               third-party source the cluster runs as a binary, unchanged (Allowance plugin); not formatted, not in the Flux artifact
hardware/             CAD (not in the Flux artifact): rbpi/ SolidCraft case, part STEP, print/laser exports, drawings, renders; rbpi/cad `rbpi-case` uv tool (`just generate --cad`)
talos/                topf config, schematics, node patches (talos/patches/node/<node>/)
docs/                 (not in the Flux artifact: kustomize-controller fetches it every reconcile) COMPONENTS.md (full notes), OPERATIONS.md (runbook and daily use), HARDWARE.md (parts, datasheets in references/), CASE.md (rbpi case design and build), journey.md, presentation/, web/ (docs site: pages/, build.ts, serve.ts)
kubernetes/
├── flux/             source.yaml (OCIRepository), sync.yaml (root Kustomization)
├── cluster/          root Kustomizations: crds.yaml (pinned CRD sources), infrastructure.yaml, applications.yaml
├── components/       shared kustomize bases without a namespace (internal-allowlist)
├── infrastructure/   storage, backup (k8up), egress (tailscale-relay), gpu, keel, knative,
│                     monitoring, network (cilium, ipam), ingress (cert-manager, traefik, tailscale)
└── applications/     one directory = one namespace = one Flux Kustomization
```

Apps: apex (`0xbf.ch` + SSH TUI), glob (`blog`), exhib (`gallery`), shop (`shop`), atuin, pds, immich (`photos`), authentik (`auth`), agh, ddns, dns, media (jellyfin `videos`, *arr, navidrome `music`, seerr, bazarr, flaresolverr), qbittorrent (ns media), ollama, litellm (model gateway, `litellm.internal`), copyparty (`files`), dawarich (`places`), samba (Time Machine), devil (ns + RBAC only: the agents' cluster access; devil itself is a VM on VSOS, omni), sshmux (sshpiper on WAN 2222), knot (Tangled git server, `knot.0xbf.ch`, WAN 22), stalwart (DAV at `cal`, `stalwart.internal`), marimo (`marimo`), marimohub (`marimohub.internal`), marimo-kernels (notebook pods).

## Naming conventions

One rule per kind. New resources must follow them.

- **Namespace = app directory name.** Platform parts use their component name (`ingress`, `egress`, `gpu`).
- **Workload and Service = `<app>`**; helpers `<app>-<role>` (`<app>-db`, `<app>-redis`, `<app>-<component>`). File names match the role.
- **PVC = `<app>-<role>`**, role: `data` (state, SQLite), `db` (Postgres), `files` (bulk user content), `cache` (rebuildable). Shared volumes use the namespace as `<app>`.
- **StorageClass by role:** `data`/`db`/`cache` on `local-path-nvme`, `files` on `local-path-ssd` (rzbl). rbpi apps use `local-path-nvme1` (encrypted).
- **Secret = `<app>-secrets`** (env keys) or `<app>-config` (whole config file). **File = `<secret-name>.sops.yaml`.** Exception: GHCR pull secret `dockerconfigjson` in `ghcr.sops.yaml`.
- **ConfigMap = `<app>-config`** (`configMapGenerator`, hash suffix).
- **Hostnames:** public services by **purpose** (`git`, `auth`, `blog`, `gallery`, `shop`, `videos`, `files`, `photos`, `places`, `music`, `cal`). `calendar` is reserved for an own calendar frontend. The authentik launcher shows them as `Purpose (Software)`, e.g. `Photos (Immich)`. Avoid names with two meanings. Internal tools by **software**: `<app>.internal`. Every new `*.internal` name goes into the `internal-hosts` certificate `dnsNames` in the same PR.
- **LB IPs:** last octet = `100 + (port mod 100)`. Check for a clash first. Gateway is `.128`.
- **Flux Kustomization = app directory name.**
- Known exceptions: Service `pds-http` (a Service `pds` injects `PDS_PORT` and breaks the image); Service `resolver` in `dns`; qbittorrent runs in ns `media` (shares PVC `media-files`).
- PVC rename without copying: PV `Retain`, suspend + scale 0, delete PVC, set PV `claimRef` to the new name (no uid), tag, resume.

## Workload placement

One node failure must take down one role only.

- **oci:** control plane, Flux (tolerates the taint), one CoreDNS. The taint stays. No other workloads.
- **rbpi** (always-on edge): Traefik (pinned), AGH, tier-1 small-state apps (knot, pds, atuin), tier-2 sites, monitoring. Platform controllers **prefer** rbpi (`preferredDuringScheduling`, weight 100): cert-manager, Keel, tailscale operator, local-path-provisioner. Flux prefers oci and CoreDNS runs one per node (`infrastructure/placement`).
- **rzbl** (heavy): GPU, bulk storage, Postgres apps (authentik, immich, dawarich, litellm). It boots from USB: do not make the cluster depend on it to heal. It is a laptop with a battery: it rides through short power cuts, so authentik and the Postgres apps stay here (owner, 2026-12-16).
- Stateless apps float. Stateful apps follow their PVC (local-path PVs are node-bound).

## Git

- **GitHub is the origin** (`bfeitknecht/<repo>`, again since 2026-12-17) for apex, exhib, finma, glob, infra, polyphony, spicky, syndicate, thyme: push, CI, GHCR, Typst releases, Renovate. SHA-1, default branch `main`. On every push, the workflow `mirror.yaml` (reusable `.github/workflows/mirror-knot.yaml`) copies all branches and tags to the knot (`knot.0xbf.ch/0xbf.ch/<repo>`): never push to the knot copy, the next run overwrites it. A new GitHub-primary repo needs `mirror.yaml` and the secret `KNOT_DEPLOY_KEY`.
- **Museum** uses GitHub as its origin. The mirror to the knot failed on 30 December. Check the destination and the Mirror workflow before relying on that copy. `ethz-vpn` is a local macOS helper on GitHub.
- **Knot primary:** cv, omni and personal projects (`git@knot.0xbf.ch:0xbf.ch/<repo>`). For all of them except chauf, a workflow on Tangled's hosted spindle (`.tangled/workflows/mirror.yaml`, spindle secret `GITHUB_DEPLOY_KEY`) copies them to GitHub on every push: never push to their GitHub copy.
- **Renovate** is the Mend GitHub App with the shared preset `renovate/default.json5`. The Mend account was deleted on 2026-12-17; bf installs the app again.

## Kustomization dependency tree

```
storage -> cilium -> ipam;  storage -> egress-tailscale
cilium also dependsOn prometheus-crds
cilium -> cert-manager -> traefik -> tailscale
traefik also dependsOn gateway-api-crds, traefik-crds
monitoring dependsOn prometheus-crds, traefik
backup dependsOn k8up-crds, egress-tailscale
knative-operator dependsOn knative-operator-crds; knative-serving dependsOn knative-operator
keel, gpu: no dependencies

apps: most depend on storage and traefik
agh +dns; media, ollama +gpu; devil: none
qbittorrent +media; authentik +k8up-crds
sshmux +traefik
litellm, knot, exhib, dawarich, copyparty, media, samba +k8up-crds
stalwart +authentik +k8up-crds
marimo +k8up-crds; marimo-kernels depends on cilium only
marimohub +authentik +k8up-crds +marimo-kernels
```

Dry-run validates all manifests in a Kustomization before apply. A CR without its CRD fails the dry-run, and then nothing in that Kustomization applies (also not the HelmRelease that would make the CRD). So:

- Never put CRs and their CRD source in the same Kustomization.
- CRDs come from pinned upstream GitRepository tags in `cluster/crds.yaml` (`prune: false`), from Helm charts, or from an operator at runtime. Never vendor CRD YAML.
- Bump a chart and its CRD GitRepository tag in the same commit.

## Traps

Each line broke something once. Details in `docs/COMPONENTS.md`.

- **Cilium:** `kubeProxyReplacement: true` with `socketLB.hostNamespaceOnly: true` (set for Kata VMs, which bypassed socket hooks; no Kata since 2026-12-16). `gatewayAPI.enabled: false` (Traefik owns Gateway API). Do not vendor Cilium CRDs. **NetBIOS drop noise (2026-12-14):** since `l2announcements` went on (2026-11-30, commit ad587ef), rbpi answers ARP for the LAN LB IPs `.128` (gateway), `.153` (AGH) and `.145` (Time Machine). The Zyxel (`10.10.10.1`) then probes each of them with NetBIOS Name Service (UDP 137) about every 75 s, forever (Windows-style discovery; Linux answers nothing, so it keeps probing). Cilium has no Service on :137 and drops (`SERVICE_BACKEND_NOT_FOUND`): ~4000/day on rbpi only, visible in `hubble_drop_total` and nowhere else. Correct behavior, no impact: no NetBIOS in the cluster (Time Machine is SMB 445 only). Not fixable from the cluster: Cilium 1.20 has no per-reason drop-metric filter and policies only drop. Clean fix is on the router (disable SMB/NetBIOS discovery).
- **Traefik:** values schema is strict (`global`, not `globalArguments`; `http.redirections.entryPoint`, not `redirectTo`). Listeners use entrypoint ports `8000/8443/22/2222`, not Service ports. `experimentalChannel: true` (TCPRoute). To change the Gateway API channel, delete the `safe-upgrades` VAP and binding first. Do not add a hostname filter to `websecure`: it breaks the bare domain.
- **Router:** the Zyxel forwards WAN only to DHCP-known devices, so Traefik binds `hostPort` 80/443/22/2222 on rbpi. DNS is grey-cloud only; the owner rejects the Cloudflare proxy.
- **DNS:** do not point the router DNS at the LAN resolver (ISP firmware hijack, loop). AGH at `10.10.20.153` is the LAN edge; kresd Service pinned at `10.96.0.53`. CoreDNS forwards `internal.` to it (`infrastructure/placement/coredns-config.yaml`); `upgrade-k8s` can reset it, `just talos` reconciles placement after it, Gatus `dns pods internal` shows it.
- **Internal CA:** name-constrained to `.internal`; `internal-hosts` lists explicit names (no `*.internal`). After a CA re-issue, delete Secret `internal-hosts-tls` and re-install the CA on devices.
- **Tailscale operator:** do not rename Secret `operator-oauth`. OAuth client tags are fixed at creation.
- **Tailscale nodes:** an extra home node needs `--accept-routes --advertise-routes=<ip>/32` Rule 5200 (`dst 10.10.0.0/16 table main`, `talos/patches/worker/02-lan-direct.yaml`) is on every home node: without it a peer's advertised LAN route in table 52 sends LAN traffic (Cilium VXLAN too) through WireGuard (rbpi until 2026-12-08). Keep rule 5190 (`talos/patches/all/04-tailscale-loop.yaml`): without it tailscaled picks the cilium_host IP as a path, loops through VXLAN and stalls the API every 1-2 min.
- **Home node IP:** rbpi/rzbl are static (`LinkConfig`), never DHCP: the DHCP servers are pods on these nodes, so a link loss strands both (2026-11-30).
- **LAN core:** DHCP and DNS are static pods on rbpi and rzbl (`talos/patches/worker/01-lan-core.yaml.tpl`, topf, not Flux). Change one node at a time. An image or zone change there goes with `applications/agh` and `applications/dns` (`just check`).
- **L2 announce:** keep Cilium `l2announcements.enabled: true`, or LB IPs answer only via Tailscale. Test with Tailscale off.
- **Home node DNS:** rbpi/rzbl must resolve via the router, not DHCP/AGH: `ResolverConfig` `10.10.10.1` in `talos/patches/node/*/05-resolver.yaml`. AGH `10.10.20.153` is a Cilium LB IP that needs kubelet+cilium up; kubelet waits for NTP which needs DNS — circular, the node never boots (rzbl stuck "Waiting for time sync", 2026-11-30).
- **Tagged nodes cannot reach shared-in machines.** Use the untagged `tailscale-relay` (ns `egress`) for shared targets (Garage).
- **devil:** a NixOS VM on VSOS since 2026-12-16 (omni `modules/hosts/devil.nix`), not in the cluster. ns `devil` holds only ai's RBAC (`rbac.yaml`): do not delete the namespace, that revokes `ai-token`. opencode on devil: Tailscale Serve `https://devil.tailac5960.ts.net/` or SSH `ai@devil`; no route in the cluster.
- **Tier-2 (apex, glob, vault, exhib):** `:latest` + Keel; the Kustomization must ignore the image field, or Flux reverts Keel. No Keel on tier 1, tier 3 or Knative.
- **Knative storage:** include `whimsy` when checking the PV inventory. A service with zero pods can still hold data. `whimsy-data` (all whims with the label `data=true`, one folder each) and `guestbook-files` use rbpi `storage-nvme1` and have no K8up schedule.
- **Knative:** all config in the `KnativeServing` CR `spec.config` (the operator overwrites ConfigMaps). Istio plugin disabled. Its PDBs block drains: `topf upgrade --delete-if-eviction-fails`. Whims (`whimsy` ns) are outside Flux: deploy with `kn`.
- **Web client patches** (jellyfin, immich): initContainer `web` copies the image's web root and patches it with sed. Its image tag must equal the server's. After an upgrade, check its log for "did not match".
- **Seeded configs** (AGH, jellyfin SSO) are copied only if absent; the app owns the file after. Configs from Secrets (copyparty) need a `0xbf.ch/config-rev` bump.
- **Services:** a Service named like an app can inject `<NAME>_PORT` env and break images (pds, atuin): use `enableServiceLinks: false` or another name.
- **authentik:** rename blueprint objects in the blueprint, never in the GUI (a GUI rename ends in a duplicate).
- **Header trust:** apps that trust `X-authentik-*` (navidrome, copyparty, exhib upload) need a CNP that admits only Traefik.
- **sshmux:** any username goes to apex, no prompt; a new SSH TUI = a name in `routes.lua`, never a new WAN port. The apps must be public. Git is not on the mux.
- **Tangled:** the knot hostname is its identity (`did:web:knot.0xbf.ch`): never rename it. `KNOT_MASTER_KEY` unseals its keys: never rotate or lose it. The image comes from `images/flake.nix` (no public upstream image).
- **Binary files:** Flux drops `*.png`, `*.jpg`, `*.gif`, `*.zip` and more. `just test` detects omissions. Ship PNGs as `binaryData` in a plain ConfigMap YAML (`*-branding-png.yaml`: jellyfin, immich). v1.95.0 broke media and immich this way.
- **YAML:** quote `"0xbf"` (unquoted it is the number 191).
- **Talos:** `just talos` is the one way to the nodes: Talos version and image, Kubernetes (`talosctl upgrade-k8s`, before the config), machine config; one node at a time (rzbl, rbpi, oci), stops at the first unhealthy node, skips nodes that match. `--dry-run` shows the changes, `--yes` answers topf's prompts; `--bootstrap` makes a new cluster (`docs/OPERATIONS.md` section 11). Do not bump `kubernetesVersion` and run a bare `topf apply`: it sets the version without skew checks. topf has no reboot mode: use auto, then `talosctl reboot`.
- **Talos change:** edit `talos/`, `just fmt` (it updates the fingerprint), commit, owner runs `just talos`, then release. Wait out a `try` apply before the real one: while `try` is active topf sees no change.
- **Talos token rotation:** apply oci, reboot oci (trustd reads the machine token only at start), then apply the workers. Never print rendered configs.
- **Backups:** Garage is a shared-in NAS: when its tailnet IP changes, update the relay forwarder (`egress/tailscale/relay.yaml`). Never rotate the restic repo password (`k8up-secrets` `password`).
- **Backup as root:** every k8up Schedule sets `backup.podSecurityContext.runAsUser: 0`. A non-root restic skips files it cannot read (app user, mode 600/700) and still ends "Succeeded": until 2026-12-18 the knot keys, the etcd snapshot, jellyfin and part of exhib were never backed up. A new Schedule needs it too. Check `"errors": 0` in the backup pod log, not only the Backup status.

## Secrets

- SOPS + age, post-quantum recipients only (`age1pq1`, since 2026-12-04): the owner (anti), devil, and a Flux-only key. `.sops.yaml` matches `*.sops.yaml`. Flux decrypts with Secret `sops-age` in `flux-system`, key `pq.agekey`; its only copy outside the cluster is `recovery/sops-age.sops.yaml`, encrypted to the owner key only (the owner makes it: `docs/OPERATIONS.md` section 11). Lost: make a new one, add it as recipient, `sops updatekeys` + `sops rotate` with an owner key. The file list is in `docs/COMPONENTS.md` (Secrets).
- **Do not decrypt existing secrets to read them. Never print, log or write a plaintext value.**
- Agents may seed **random** secrets. Generate the value in memory. Pipe `kubectl create secret ... --dry-run=client -o yaml` directly to `sops --encrypt --filename-override <file> --input-type yaml --output-type yaml /dev/stdin > <file>`. Check the encrypted structure without decryption.
- Owner-provided values come from a file in `.private/` or from `input -s` on the owner's side.
- Some apps echo their config on errors. After a crash loop, check logs before you share them, and rotate any leaked value.

## Cluster access

- `kubectl --kubeconfig kubeconfig ...` (repo root, gitignored; 24 h cert, renew with `topf kubeconfig`). Endpoint: oci tailscale IP `100.73.186.19:6443`. Manage from a tailnet device only.
- `talosctl --talosconfig talos/talosconfig -e 10.20.20.10 -n <node-ip>` for node work.
- Storage: rbpi `/var/mnt/storage-nvme0|1`; rzbl `/var/mnt/storage-nvme0` and `/var/mnt/storage-ssd0` (4 TB). rzbl Talos is on a USB stick.

## Debugging playbook

1. `flux get kustomizations`: check the first red or Unknown link.
2. `kubectl -n flux-system describe kustomization <name>`: build, dry-run, apply or health error.
3. `kubectl -n <ns> describe helmrelease <name>`: chart values schema error.
4. All Flux controllers crash with `dial tcp 10.96.0.1:443: no route to host`: in-cluster routing is down (often after a Cilium restart). Fix the datapath, then `kubectl -n flux-system rollout restart deployment`.
5. Before a tag, run `just check`. Run `kubectl apply --dry-run=server -f <file>` for each changed file in `kubernetes/cluster/`.
6. After a chart bump, diff `values.yaml` against the pinned values.

## Conventions

- **The 0xbf mark (owner rule, 2026-12-26):** one logo for every theme: black shape, white ^, white box, black @ (apex `brand/mark.svg`, favicons `brand/mark-rounded.svg`). Never invert it and never color it with theme variables.
- Format with `just fmt` (treefmt, `treefmt.toml`, plus the talos/ fingerprint; also `nix fmt` and Zed's format on save). Cluster YAML: yamlfmt with `.yamlfmt` (2-space indent, comments and key order kept). Markdown, other YAML, JSON, CSS, HTML, TypeScript: prettier. Sops files and `docs/web/bun.lock` are excluded.
- Use Gateway API for all routing. The Traefik dashboard IngressRoute is the only exception.
- For each internal HTTPRoute, include `../../components/internal-allowlist` in the app's `resources:`. Set the app namespace. Reference that Middleware on every rule. Add the name to the `internal-hosts` certificate. `just artifact` checks the [rendered routes](COMPONENTS.md#internal-routes).
- Do not vendor manifests. Operators and charts are pinned.
- Keep YAML comments only for load-bearing facts.
- No hardcoded IPs in Helm values. Keep cluster-specific values in git resources (ipam pool, middlewares).
- Mail: one address, `noreply@0xbf.ch` (Proton SMTP). Bot users take a plus-address. Admin mail to `admin@0xbf.ch`.
- Identities: personal account `bf` / `Basil` / `io@0xbf.ch` everywhere (it is the authentik user). Native admin accounts are `admin` / `admin@0xbf.ch`, never `bf`.
- authentik is the IdP for every app that supports it. Table: `docs/OPERATIONS.md` section 1.
