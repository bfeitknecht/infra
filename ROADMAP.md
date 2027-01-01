# Roadmap

Status as of 2026-12-30. Three lanes: **infra** (this repo), **omni** (Nix), **web** (apex, glob, exhib, shop, whims). Owner steps: `docs/OPERATIONS.md` and the atlas "Needs you". See `README.md` for placement.

## Where things stand

- **Cluster:** 3 nodes, Talos 1.15.0 and K8s 1.37.4. DHCP and DNS run as Talos static pods on rbpi and rzbl (topf, not Flux). Both nodes have static addresses and resolve via the router at boot.
- **Git:** see `docs/OPERATIONS.md` section 6 for each origin and mirror. GitHub runs CI, GHCR builds, Typst releases and Renovate. The hosted spindle mirrors personal repositories from the knot to GitHub, except chauf.
- **Machines:** anti (MacBook, nix-darwin) is the daily driver. devil (NixOS VM on VSOS at ETH, not in the cluster) is the dev box: Tailscale SSH `ssh bf@devil`, Rex over `ssh://devil`, the agents run there. Forge CLIs (`gh`, `tea`, `glab`) logged in on both.
- **Public:** apex `0xbf.ch`, glob `blog.0xbf.ch`, exhib `gallery.0xbf.ch`, shop `shop.0xbf.ch`, the whims `yap`, `polyphony` and `guestbook`, knot (Tangled), pds, atuin, jellyfin `videos`, immich `photos`, copyparty `files`, navidrome `music`, dawarich `places`, stalwart `cal`, marimo `marimo`, authentik. sshmux on WAN 2222: any username reaches apex.
- **Internal:** AGH, knot/kresd, *arr, qBittorrent (Proton VPN), Time Machine, ollama (GPU), litellm, marimohub.
- **Backup:** 15 K8up schedules to Garage. The PDS, etcd and Stalwart restore drills passed on 2026-12-29 (Operations section 9). Guestbook has no scheduled backup.

## NOW

- [x] **Museum mirror** (2026-12-30): made the knot repository and a key. `main` and `v0.1.0` match on both sides.
- [x] **Published images** (2026-12-30): guestbook v0.1.2 and exhib v0.8.0 (museum v0.1.0) are live. The pages of the gallery did not change.

- [x] **Agent access:** the default `ai` context only reads the cluster and
      Prometheus (2026-12-27).
- [ ] **Cluster login through authentik:** the levels `deploy` and `admin` for `ai@devil` are on `main`, not live.
      Roll them out at home: [steps](docs/OPERATIONS.md#cluster-login-from-devil-authentik).
- [x] **GHCR package `devil`** (image of the old Kata devil): deleted by the owner (2026-12-26). The rest of the devil move is done (v1.130.1: rzbl without Kata).
- [x] **Postgres rollbacks deleted** (2026-12-16): authentik and immich `pgdata/` and dumps, Prowlarr 2.7 copy; Forgejo is gone.
- [x] **Backup coverage:** 15 K8up schedules include Time Machine, Immich files and media configs. The media library is excluded. Rehearsed the PDS and etcd restore commands with test data.
- [x] **Restore drill** (2026-12-29): restored the PDS and etcd snapshots of that night to an encrypted image on anti. All checks passed. Results: `docs/OPERATIONS.md` section 9.
- [x] **Backup file errors** (2026-12-29): `BackupFileErrors` and `BackupResultMissing` cover all 15 schedules. Live since v1.144.8.
- [ ] **Check that each database dump is complete.** On 2027-01-01 K8up cut the end off an authentik dump
      (102 of 105 MB) and reported success. Six backups ran at that time. The 11 daily dumps before it were complete.
      After each backup, read the dump from the store and look for `PostgreSQL database dump complete`.
      Raise an alert if it is missing. Then restore each dump into an empty Postgres once per week and compare the row counts.
      First look for a fix in a newer K8up.
- [ ] **Backup budget:** set an off-site budget for Immich that includes the space Time Machine already uses. Track devil `/home` in `omni/ROADMAP.md`.
- [x] Recorded the worker disk inventory, migration order and rollback gates in [Operations](docs/OPERATIONS.md#worker-disk-migration-plan-2026-12-29-not-applied).
- [ ] **Declarative disk encryption:** protect the Talos data volumes on
      rbpi and rzbl before bulk imports. Include Stalwart, Immich, Dawarich
      and their databases. Inventory existing volumes and verify restores.
      Declare encryption and key sources in Talos. Keep recovery material
      offline. The keys come from a key server on an ESP32-S3 at home
      (owner, 2026-12-30). oci is the fallback plan. rbpi `storage-nvme1` uses it since v1.146.7. A restart opened it. All rbpi claims are on it since v1.146.12 (2026-12-31). The
      Patriot NVMe (`storage-nvme0`, empty) is encrypted too. The NVMe of rzbl is encrypted since 2027-01-02, its SSD is next: [plan](docs/OPERATIONS.md#rzbl-encryption-plan). Only the data volumes
      use it: `/var` keeps DHCP and DNS alive without it. Test unlock after a cold boot,
      the behavior without WAN and recovery on
      replacement hardware. Migrate one workload at a time to new encrypted
      storage. Verify the copy and rollback path before each cutover.
- [x] **rbpi `/var` to NVMe** (2026-12-30): encrypted, 64 GiB on the Samsung NVMe. The microSD card only boots the node and holds `STATE`.
- [x] **oci network traffic** (2026-12-27): normal, 55 KB/s out, about 5 GB per day. A
      dashboard summed loopback and tunnels. node-exporter now reports the physical NIC only.
- [x] **v1.144.6:** all three nodes report `3e5b9f0e7e74`. Cilium handles services. Both DNS servers resolve `placeholder.internal`. The Talos drift alerts cleared.
- [x] **kube-proxy** (2026-12-29): applied `enabled: false` and removed the old DaemonSet. DNS and service checks passed on all three nodes. Check again after the next control-plane reboot.
- [x] **Shop:** `shop.0xbf.ch` serves the `pages` branch of `0xbf.ch/chauf` (2026-12-29).
- [x] Prepared Talos 1.14.9, the matching etcd backup image, AdGuard Home 1.0.3 and the Talos fingerprint (#127 and #128).
- [x] **Talos 1.14.9** (2026-12-29): all three nodes ready on Kubernetes 1.37.4. Cilium, CoreDNS and HTTP checks passed. All 15 backups and prunes succeeded. Confirmed the Navidrome snapshot.
- [x] **Talos 1.15.0** (2026-12-30): all three nodes. The NVIDIA GPU Operator replaces the runtime of the old extension.
- [x] **New cluster keys** (2026-12-30): the CA of the Talos API is ML-DSA-65 (post-quantum). The CAs of Kubernetes and etcd are ECDSA P-384, because they do not support ML-DSA yet. Steps: OPERATIONS.md section 11.
- [ ] **Kubernetes 1.38:** after Talos 1.15, when a Cilium release supports it.
- [x] **Discord replaces ntfy** (2026-12-18): Alertmanager, Gatus, Sonarr, Radarr, Lidarr, Prowlarr and Seerr post to Discord; ntfy removed (v1.138.0).
- [x] **Dawarich:** iPhone paired by QR. Owner checked point sync and authentik sign-in (2026-12-26).
- [ ] **Failure tests** at home with the agent: router reboot, rbpi off, rzbl off, power cut, cold start without WAN (atlas `power-tests`).

## Review follow-up

- [x] **Stalwart:** `calendars.sh` skips when the owner account is missing and
      sends real failures to Discord `#alerts` (2026-12-27).
- [x] **Lix:** CI, both publish workflows and the knot mirror install Lix 2.95.4
      by hash (`.github/actions/lix`, 2026-12-27). The other repositories get it
      in the mirror when they bump the pinned workflow commit.
- [ ] **Atlas:** Move service data out of `docs/web/pages/atlas.html`.
      Derive facts from manifests where possible.
- [x] **References:** Point the devil access notes to `omni/docs/ai.md`.

## Plan: Calendar, contacts, group invites and Immich v4 (2026-12-19)

**A. Group-based invite flows (authentik)**

- [x] Agent: add flows `invite-family` and `invite-friends` in
      `applications/authentik/blueprints.yaml`. Copy the `invitation.yaml` flow.
      Use a unique slug, display name and stage names for each.
      Names: `Join 0xbf.ch — Family`, `Join 0xbf.ch — Friends`.
      Set on each User Write stage:
      `create_users_group: !Find [authentik_core.group, [name, family]]`
      (or `friends`).
- [ ] bf: invite with Admin > Directory > Invitations > Create and pick the
      flow for the group. Use single use for named people. Use multi-use links
      only with a short expiry, and rotate them.
- [x] Agent: add the `groups` claim to the OIDC provider for Stalwart. Map it
      in Stalwart (`claimGroups: groups`). Group names match: `family`,
      `friends`.
- [x] Agent: keep flow `invite` for open links.
- [ ] bf: retire flow `invite` after its open invitations expire.
- [x] Agent: update `docs/OPERATIONS.md` (invite steps) and `docs/COMPONENTS.md`
      (authentik section).

Security: a user keeps the group of the invitation. Removing a user from an
Authentik group does not revoke Stalwart access or app passwords. Offboarding
also needs a Stalwart step: revoke app passwords, change shares, or delete the
account.

**B. Stalwart 1.3.2 for calendar, contacts and tasks (trial)**

Decision (2026-12-22): public DAV, internal browser UI. Use test data only.

Trial with test data for 1 to 2 weeks before family data moves. Fallback:
Nextcloud, if the trial fails or built-in embeds are needed immediately. Skip
Bulwark in phase one. Mail stays on Proton; a mail move is a separate plan.

- [x] bf: confirm exposure: `stalwart.internal` (admin, LAN/tailnet) plus
      `calendar.0xbf.ch` (family devices, public), or `stalwart.internal` first.
- [x] Agent: add `kubernetes/applications/stalwart/` (tier 1, pinned image):
      Deployment `stalwart`, Service `stalwart`, PVC `stalwart-data`
      (local-path-nvme), Secret `stalwart-secrets`, ConfigMap `stalwart-config`,
      HTTPRoutes, k8up Schedule, Kustomization in `cluster/applications.yaml`
      (depends on storage, traefik, k8up-crds).
- [x] Agent: `stalwart.internal`: HTTPRoute on listener `websecure-internal`
      with the shared `internal-allowlist` base. Add `stalwart.internal` to
      `internal-hosts` `dnsNames` in
      `infrastructure/ingress/traefik/certificates.yaml` in the same PR.
- [x] Agent: `calendar.0xbf.ch`: HTTPRoute on `websecure` (LE wildcard cert).
      Moved to `cal.0xbf.ch` on 2026-12-25.
      No DNS record or cert change. Launcher label: `Calendar (Stalwart)`.
- [x] Agent: protect browser paths with Authentik forward auth. `/dav` and
      `/.well-known/*` bypass it for DAV clients. Admin and account UI on
      `stalwart.internal`.
- [x] Agent: OIDC provider for Stalwart in `blueprints.yaml` with the `groups`
      claim. Groups `family` and `friends` in Stalwart match Authentik.
      App passwords for DAV clients.
- [x] Owner confirmed `io@0xbf.ch` after OIDC login and created a new
      `iota` app password (2026-12-24).
- [x] Agent: DAV at `cal.0xbf.ch`. Create Personal, Academia and Social from
      Git, with read access for `family` on the last two. Turn off and remove
      the calendars that Stalwart makes. Tested on a local Stalwart 1.3.2 with
      an owner, a family member and a friend (2026-12-25).
- [x] CalDAV on iota with `cal.0xbf.ch` (owner, 2026-12-26).
- [ ] Check the live calendars with one family member and one friend (atlas `calendar-family`).
- [ ] Later: own calendar frontend at `calendar.0xbf.ch`. Keep the name Public
      for a calendar that anyone can read.
- [x] Restored a Stalwart test calendar in isolation (2026-12-29, Operations section 9).
- [ ] Agent: verify in the trial with test data: - Thunderbird: calendar, contacts, tasks (VTODO). - iOS/macOS: Apple Calendar (CalDAV) and Contacts (CardDAV) as two
      separate accounts with app passwords. Test `cal.0xbf.ch` outside
      the LAN. Test `stalwart.internal` with internal CA trust and LAN/tailnet.
      Apple Reminders does not sync `VTODO`: tasks stay in Thunderbird or the
      Stalwart UI. Evaluate Vikunja later for tasks. Keep one task store. - Firefox: `/account` app passwords, and `/admin` on `stalwart.internal`.
      Stalwart 1.4.0 adds secret ICS links. Assess permissions and routes with test data before enabling sharing. Booking and poll pages send `X-Frame-Options: DENY`.
      Keep CalDAV, CardDAV and OIDC standard. Do not build a custom
      when2meet-style frontend on Stalwart internals yet.
- [ ] bf: after the trial, import Google Calendar, Contacts and Tasks. Give
      family members the shared calendars and address book.
- [x] Agent: docs: Stalwart section in `docs/COMPONENTS.md`, app table and
      device setup in `docs/OPERATIONS.md`, atlas DATA (`SERVICES`, `DONE`).

**C. Immich v4**

- [x] Agent: upgrade Immich from v3.4.2 to the latest v4.x. Read the v4 release
      notes first: breaking changes, Postgres and vectorchord images, ML CUDA
      tag, env vars, web build paths.
- [x] Agent: take a `pg_dump` before the upgrade. Rollback is the old image tag
      plus the dump if v4 changes the schema.
- [x] Agent: update `server.yaml` (initContainer `web` and server),
      `machine-learning.yaml` (`v4.x-cuda`), and `db.yaml` if v4 needs a newer
      Postgres or vectorchord image. Check that the web patch initContainer
      paths (`/build/www`, `_app` chunks, manifest) still match v4. Update the
      immich line in `docs/COMPONENTS.md`.
- [x] Immich v4.0.1: verified authentik-only browser login.
- [ ] Check the 0xbf branding. Defer upload, thumbnail and ML search tests until recovery is proven and the library is sorted. Keep Google Photos imports on hold until disk encryption and the off-site budget are ready.

## Software factory pilot (2026-12-23)

Start with omni and infra. See `omni/docs/ai.md` for agent access.

- [x] Validate the local Flux artifact before upload. A missing branding PNG
      failed the check even when the source built successfully.
- [x] Verified that Flux applied the published OCI digest for `v1.143.1`.
- [x] Use one atlas feature page to show the user path, last evidence and
      next manual check. Start with the Jellyfin season picker.

## Plan: AI, forge and keys (2026-12-15)

The infra part of one plan. Decisions, facts and the omni steps: omni `ROADMAP.md`, same
heading. Step numbers are the plan's.

**1. Gateway (LiteLLM)** — `applications/litellm/`, COMPONENTS note.

- [x] Agent: app at `litellm.internal` (LAN, tailnet, devil),
      Postgres with a `pg_dump` in k8up, metadata-only logs (commits 893e497, 2832ce4).
- [x] Agent: aliases with fallbacks. fast = GLM 5.3 Flash (Mistral) -> Gemini 3.8 Flash;
      cheap = GLM 5.3 (Mistral) -> GLM 5.3 (OpenRouter); smart = Claude Opus 5.5 (Anthropic)
      -> Gemini 4 Carbon -> Gemini 4 Neon (OpenRouter).
- [x] Agent: budgets per 30 days: Mistral 150, Anthropic 20, OpenRouter 10 USD; client key 180.
- [x] Agent: auth (bf): master key for admin, one gateway key `clients` for all clients.
- [ ] bf: new provider keys named "gateway" with spend limits (Mistral API scope, OpenRouter,
      Anthropic) into `litellm-secrets`; revoke the old keys.
- [ ] bf: release, restart the pod, create the `clients` key (OPERATIONS section 5).

**3. Backups**

- [ ] bf: an ML-DSA recovery rotation key for the PDS `did:plc`, offline only (atlas `pds-recovery`). Waits for did-method-plc #185: today did:plc takes only 256-bit curves.

The restore drill passed (2026-12-29). The knot and repository moves are complete.

**4. Knot and spindle**

- [x] Knot `knot.0xbf.ch`, tag >= 1.20.2. Master key in sops plus an off-machine copy. Repos
      and keys in k8up.
- [x] WAN 22: Traefik `gitssh` route from Forgejo to the knot's SSH (2222). HTTPS through
      Traefik. No clash: the DNS server is `knotd` in ns `dns`. (v1.128.0)
- [x] Retired the local spindle on 2026-12-17. The cv and omni mirrors use Tangled's hosted spindle.
- [x] bf: knot and spindle registered on tangled.org (2026-12-16).
- [x] bf: offline copy of `KNOT_MASTER_KEY` (2026-12-26).

**7. Move the repos (infra part)**

- [x] Split (owner, 2026-12-17): GitHub stays primary for apex, exhib, finma, glob, infra, spicky, syndicate, thyme (Renovate, GHCR, Typst releases); on every push, the workflow `mirror.yaml` (reusable `mirror-knot.yaml` in infra) copies them to the knot (secret `KNOT_SSH_KEY`, key "io@0xbf.ch github actions mirror" (mldsa44-ed25519) on bf's Tangled profile; was a timer on devil). cv, omni and personal projects have the knot as origin; a workflow on Tangled's hosted spindle mirrors cv and omni to GitHub. Checks stay on GitHub Actions.
- [x] Mend Renovate app reinstalled (2026-12-17); `renovate.json5` in all 8 GitHub-primary repos.
- [x] Retire Forgejo (`git.0xbf.ch`): app, data, authentik objects (2026-12-16). Its restic snapshots age out with k8up prune.
- [ ] bf: confirm the old Forgejo mirror and Renovate CronJob tokens are revoked in GitHub. See `docs/OPERATIONS.md` section 6. These are separate from GHCR pull tokens.

## PQ rotation (since 2026-12-04)

In v1.120.0 we re-keyed the 27 SOPS files that existed then. We used new data keys and hybrid `age1pq1` recipients. Flux holds only `pq.agekey`. The Atlas inventory also includes newer files and the owner-only Flux recovery copy. Git history still contains older values under X25519 keys. Replace credentials that remain valid. In omni the owner rotated Atuin and the devil password. Use one commit per group. The owner updates existing encrypted files.

Agent (random values, no third party):

- [x] `authentik-secrets` (v1.120.3): secret key, DB password (`ALTER ROLE`), bootstrap password, Immich and Jellyfin OIDC client secrets with `immich-config` and the live Jellyfin `SSO-Auth.xml`. Blueprints re-applied by hand (`ak apply_blueprint`): an `!Env` change does not re-run them.
- [x] `dawarich-secrets` `POSTGRES_PASSWORD` (v1.120.3, `ALTER ROLE`).
- [ ] dawarich `SECRET_KEY_BASE`: dawarich derives its Active Record encryption keys from it (2FA secrets, service and instance settings, trip sources); first pin `OTP_ENCRYPTION_PRIMARY_KEY` and `OTP_ENCRYPTION_DETERMINISTIC_KEY` to the derived old values.
- [x] `immich-secrets` `DB_PASSWORD` (v1.120.2, `ALTER ROLE`).
- [x] `forgejo-secrets` `internal-token` (live `app.ini` too), `admin-password` (`change-password`) (v1.120.3).
- [x] forgejo `secret-key`: moot, Forgejo is gone (2026-12-16).
- [x] `pds-secrets` `PDS_JWT_SECRET`, `PDS_ADMIN_PASSWORD` (v1.120.3; sessions ended).
- [ ] PDS: wait for the `pds-recovery` task above. Test recovery before retiring the current signer.
- [x] Retired ntfy (v1.138.0). Discord replaced it. The old publisher tokens need no further rotation.
- [x] `grafana-credentials` (reset in the pod, login tested), `copyparty-config` admin (v1.120.3). `agh-config` has no users.
- [x] `timemachine-secrets` (v1.144.4): the owner confirmed a backup on anti after the Samba password change and Mac restart (2026-12-28).
- [x] SSH host keys `apex-ssh-host-key`, `sshmux-keys` (v1.120.2). New mux fingerprint `SHA256:f4AUoxNRkkVAoTv37Ah38UB9AqOSpOwHF/WXSgyt+mA`; clients of `ssh -p 2222 0xbf.ch` see a changed host key once.

Owner (third-party tokens; you set the new value, the agent restarts and checks, you revoke the old one; steps: `docs/OPERATIONS.md` section 7, PQ rotation):

- [ ] Cloudflare: both new tokens are live. DDNS read all three records. No update was necessary. The PDS wildcard renewal passed on 2026-12-28. Left: confirm revocation of both old tokens (`ddns` and `cert-manager`).
- [ ] GHCR PATs: `cluster/ghcr-pat`, `knative/operator/ghcr`.
- [ ] Tailscale: `operator-oauth` (new OAuth client, same tags), `tailscale-relay-secrets`, Talos `02-tailscale` auth key (topf apply).
- [ ] Proton SMTP token (`AUTHENTIK_EMAIL__PASSWORD`, `PDS_EMAIL_SMTP_URL`).
- [ ] Proton VPN (`qbittorrent-secrets`): wait for a compatible tunnel or an explicit exception before issuing another WireGuard key.
- [ ] Garage S3 keys in `k8up-secrets` (`access-key-id`, `secret-access-key`; friend's NAS).

Decide (heavy or forbidden):

- [ ] `k8up-secrets` `password` (restic repo): never rotate in place (AGENTS). Only a new restic repo with a fresh full backup helps; the old repo stays readable with the old password.
- [ ] `talos/secrets.sops.yaml`: Talos and Kubernetes CAs (`talosctl rotate-ca`), bootstrap token and secretbox key; the etcd CA has no rotation path. Accept, or plan a rotation window.

## Key migration (2026-12-26)

Prefer post-quantum signatures and key exchange. Require at least P-384
equivalent strength for new classical keys. RSA-3072 and RSA-4096 fall
below that target. Track host and client keys in `omni/ROADMAP.md`.
Rotate old credentials above even where the algorithm already meets policy.

- [x] Check the declared SOPS policy and sample TLS connections. `0xbf.ch`,
      `auth.0xbf.ch`, `pds.0xbf.ch` and `litellm.internal` negotiated P-384
      signatures and X25519MLKEM768. Other clients can negotiate other groups.
- [ ] Check TLS fallback groups, issuer chains, ACME account keys and
      service-to-service connections. Test Apple DAV and older clients before
      restricting ingress. Include the NAS relay and SMTP.
- [ ] Authentik: all five OIDC providers publish RSA-4096 (RS256). Test ES384
      support in authentik and each client before switching. Keep the old
      public key until tokens expire. Check passkey algorithms separately.
      Test a second login and recovery before removing a credential.
- [ ] Kubernetes publishes RSA-4096 for service accounts. Check Talos support
      for a new signer, overlapping verification, API and etcd certificates,
      kubelets and client certificates. Test token renewal in isolation first.
      Include the persistent `ai` token. The restore drill passed.
- [ ] SSH: test replacement host signatures for sshpiper, apex TUI and the
      knot. Verify new fingerprints before updating omni and all eight GitHub
      mirror workflows. The mirror client uses a hybrid key. The knot pin is
      Ed25519. Preserve the knot master key.
- [ ] Tailscale and Proton VPN use WireGuard (X25519). Check hybrid support
      on both ends for node traffic, the NAS and VPN. Add authenticated TLS
      where possible. OAuth and enrollment key changes do not upgrade tunnels.
- [ ] PDS: track PLC rotation, repository signing and `atproto_kem` separately.
      Check directory, PDS and client support before migrating each role.

## Audit findings (2026-11-25)

- [x] **UDP DNS from rzbl to rbpi** (2026-12-28): Sonarr on rzbl resolved `0xbf.ch` through both `10.10.20.10` and `10.10.20.11`. Hubble confirmed UDP to port 53.

- [x] **rbpi to rzbl kubelet** (2026-12-28): rule 5200 sends LAN traffic to `main`. The route to `10.10.20.11:10250` and all 10 sampled Hubble egress events used `end0`.

## NEXT

- [ ] **Samsung 870 SSDs on rbpi, next to both NVMe disks** (owner: February 2027). The Radxa
      SATA HAT (JMB585) needs `dtoverlay=pcie-32bit-dma-pi5`. With this overlay the Samsung
      970 EVO loses interrupts and stalls ([Hardware](docs/HARDWARE.md)). All disks share one
      PCIe lane and one interrupt controller, so both must work with one setting. Test on a
      spare boot card before any data moves. Options to test, in this order: 1. The HAT without the overlay on the current Talos kernel. 2. The overlay, with an NVMe that has more than one MSI vector in place of the 970 EVO.
      The Patriot P300 has them and ran without errors under the overlay. 3. A SATA adapter with 64-bit DMA (for example ASM1166) in place of the JMB585.
      Then encrypt the SSDs with the disk key server and plan the move of the rzbl files.
- [x] **rbpi case:** v9 CAD checks, drawings, fit test model and assembly instructions complete (2026-12-28).
- [ ] **rbpi case:** measure the Pi cooler and NVMe heatsink. Print and check `fit-test.3mf` before the full print and assembly. See `docs/CASE.md` open items.
- [ ] **Off-site media node** (~30 TB usable, family): research in `docs/HARDWARE.md` (Aoostar WTR MAX, Minisforum N5 Pro, UGREEN DXP6800 Pro, DIY N355). Takes the media stack off rzbl. Open: site upload bandwidth, disk budget, remote power cycle.
- [ ] **rzbl RAM 16 -> 32 GB** (2x 16 GB DDR4-2667 SODIMM, < 100 CHF): the cheapest headroom until the media node.
- [ ] **Usenet:** a provider (owner asks a friend) + an indexer in Prowlarr + SABnzbd in ns `media`; Sonarr/Radarr prefer Usenet, torrents stay as fallback. Decluttarr gets the SABnzbd client.
- [ ] **Unwatched shows cleanup** (owner, 2026-12-17: shows not watched by anyone in a month are deleted, no API keys): Media Cleaner live (v1.131.0; `docs/COMPONENTS.md`, Unwatched shows). Sonarr "Unmonitor Deleted Episodes" is on (owner, 2026-12-26). Left: owner checks the first Leaving Soon list.
- [ ] **Music streaming:** connect qBittorrent in Lidarr, Navidrome app on the phone (`music.0xbf.ch` is public since 2026-11-23).
- [ ] **Jellyfin screen time** (owner, 2026-12-16/17): a real per-user watch time flow; `holyscorpionz` (regular user) 3 hours per day. Plugin Allowance live (v1.131.0; `docs/COMPONENTS.md`, Screen time). Left: owner sets the rule in Dashboard, Allowance, Rules.
- [x] **Jellyfin delete of requests** (owner, 2026-12-16): dropped 2026-12-17 for the unwatched shows cleanup (the hook needed API keys; reverted).
- [x] **Jellyfin live TV** (owner, 2026-12-16): dropped 2026-12-17. No free M3U has SRF, RTS or RSI; Adult Swim live is US-only. Adult Swim shows come on demand through Sonarr (EZTV).
- [ ] **Jellyfin UI** (owner, 2026-12-16/18): Jellyfish with a 0xbf palette (dark monochrome, documented palette variables), no other tweaks; the 0xbf mark as logo (round in the header and the TV layout); authentik the only way in; Media Bar without trailers. Live v1.136.0. Left: owner checks (web and TV app).
- [ ] Check each repo for its own Nix dev shell and move any remaining project tools out of omni.
- [ ] glob post descriptions (wording).

### omni (details in omni/ROADMAP.md)

- [ ] Rice on anti, one piece per `nh darwin switch` (tiling, bar, keys, look).
- [x] Rex on the phone over `ssh://bf@devil`; then delete the Tailscale node `iotar`.

## LATER

- [ ] Identity: atproto login source.
- [ ] **Dependency updates for cv and omni:** choose how to check dependencies on the knot. The GitHub copies are mirrors.
- [x] **DX sweep across all repos** (owner, 2026-12-16; done 2026-12-29): the same just commands, flake, formatter, CI, AGENTS.md and mirror secrets in all 17 projects. New projects start from the GitHub template `bfeitknecht/template`.

## Done (recent)

- [x] 2026-12-16 devil is a NixOS VM on VSOS, outside the cluster. Removed: its Deployment, PVC, GHCR secret, `opencode.internal`, the Kata RuntimeClass. Tailnet policy: tag:devil reaches oci:6443, the gateway :443 and AGH :53 only. spindle runs two workflows (11Gi).
- [x] **Renovate:** the Mend app now opens update PRs. Check GitHub for the current queue.
- [x] **Age key backup** off the Mac (omni NOW). It decrypts omni and infra; `talos/talosconfig` and `kubeconfig` regenerate from it.
- [x] **Resume devil** (2026-11-28): rzbl on Talos 1.14.7, devil runs with `default_memory` 1024 and `page_reporting_order=5`.
- [x] **CLI logins** (2026-12-03): `gh`, `tea`, `glab` on devil and anti.
- [x] **Time Machine on anti** (2026-12-01): first full backup done.
- [x] **thyme 0.2.0** on Universe (merged 2026-11-30); thyme is at 0.6.0, glob at 0.1.10.
- [x] **LG TV** online again after the LAN core move (2026-12-03).
- [x] **API timeouts from home to oci** (2026-11-27): tailscaled used the `cilium_host` IP (pod CIDR) as a path; it loops through Cilium VXLAN over Tailscale and stalled ~7 s every 1-2 min. etcd was fast (all lease writes < 0.4 s). Fixed with Talos rule 5190 (`talos/patches/all/04-tailscale-loop.yaml`) on all nodes. Watch k8up restarts and the apiserver lease 504 count.
- [x] **devil rollout hangs (cause found 2026-11-28):** SIGTERM to systemd (PID 1) is ignored, and the `preStop` exec cannot enter the Kata guest. Fix: image `STOPSIGNAL SIGRTMIN+3` (omni README, 8da0841); the owner rebuilds and pushes the image on anti. Check: the next devil restart ends by itself.
- [x] **podman on devil:** undecided (omni SOMEDAY).
- [x] 2026-12-13 Alerting (v1.124.0): stock overcommit and client-cert rules replaced by `NodeRequestsHigh` and `CertificateExpiring`; `FluxNotReady`, `BackupStale`, Gatus Watchdog check; ntfy priority by severity. Media: indexers off FlareSolverr, 1337x off, qBittorrent skips executables, Decluttarr with config in git.
- [x] 2026-12-05 Jellyfin enhanced (v1.120.4 to v1.120.8): theme Jellyfish with the Coal palette (self-hosted, pinned), Media Bar, Home Screen Sections, Intro Skipper, File Transformation, Trickplay on the GPU, Jellyfin Enhanced with Seerr requests (since 2026-11-20) (`docs/COMPONENTS.md`, jellyfin).
- [x] 2026-12-04 Post-quantum sops (v1.120.0): 27 files re-keyed to `age1pq1` (anti, devil, Flux-only key) with new data keys; Flux decrypts with `pq.agekey` only, old key removed from `sops-age`. qBittorrent loop fixed (gluetun stale ip rules, 535 restarts since 2026-11-30). Renovate in mode full; 11 PRs merged (kps 94.4.1, tailscale 1.106.3, knative operator 1.24.2 (Serving stays 1.24.0: the operator has no 1.24.1, and v1.120.0 failed on it; Renovate now skips Serving patches), AGH 1.0.1 incl. LAN core, navidrome 0.65.0, dawarich 1.24.0, atuin 18.26.0, actions pinned). `talos-rev` uses `sha256sum` (devil has no `shasum`).
- [x] 2026-12-03 Atlas and journey in the 0xbf grey palette, monospace, flat; ROADMAP current. topf built in `flake.nix`.
- [x] 2026-12-02 treefmt for every file type (CI uses the flake); favicons are the rounded-square mark (v1.119.0); sshmux owner keys dropped.
- [x] 2026-12-01 LAN core: DHCP and DNS as static pods on rbpi and rzbl, Flux app `dhcp` removed (v1.114.0); ntfy internal only (v1.115.0); etcd and immich backups (v1.116.0); Talos drift alert, CoreDNS and Flux placement in git (v1.117.0); ntfy topic `media` (v1.117.1); sshmux Lua routes (v1.118.0); docs redesign (PR 71).
- [x] 2026-11-30 rzbl outage fixed: static node addresses, boot DNS via the router, Cilium `l2announcements` (v1.113.0); Talos machine and bootstrap token rotated.
- [x] 2026-11-28 All upgrades (v1.103.0 to v1.109.0, apex 0.1.25, exhib 0.7.1, glob master): ~45 infra updates in 4 batches, chart+CRD groups, Traefik 43/3.8 (TCPRoute v1, gateway-api 1.7), kps 94, Forgejo 17 (authorized_keys fix), AGH 1.0, Prowlarr 3, GPU exporter 2 (NVML), authentik Postgres 17 -> 19 and immich 14 -> 16 (dump/restore, rollbacks kept), Talos 1.14.7 (oci, rbpi; rzbl staged), K8s 1.37.3, CI on ubuntu-26.04. Pretty Little Liars: profile 720p/1080p, dead torrents blocklisted. sshmux owner trusts the GitHub keys. rzbl memory: devil VM shm, fix staged.
- [x] 2026-11-28 opencode leftovers gone (GHCR packages opencode, sshmux, browser absent; Forgejo users renovate and opencode deleted). Old GitHub tokens revoked, Renovate App installed (owner).
- [x] 2026-11-28 GitHub primary, Forgejo pull mirrors (1 h) as backup; Renovate moves from the in-cluster CronJob (Forgejo bot) to the Mend GitHub App with a shared preset (no PR limits, actions pinned, lock files, Typst imports, Dockerfile ARGs, Knative Serving, topf) (v1.102.0).
- [x] 2026-11-28 Streaming: qBittorrent self-heals (gluetun port forward and DHT probes), queue 8/10 (v1.101.0).
- [x] 2026-11-27 Forgejo runner out of the tree (namespace, PVC, Kustomization, secret) and Forgejo Actions off (seed and live `app.ini`): Forgejo is the origin, GitHub the mirror and CI (v1.99.0). No Forgejo workflows in any repo, all branches checked.
- [x] 2026-11-27 Rex over Tailscale SSH: the Rex nodes `deviler`, `antir` are gone; clients use `ssh://devil` and `ssh://anti`. anti runs the open-source tailscaled (`tag:anti`).
- [x] 2026-11-25 echo -> anti: anti is the daily driver (omni RESET and MIGRATION runbooks retired 2026-11-27).
- [x] 2026-11-25 Duplicate CI gone: Forgejo workflows removed from all repos; merged fork branches `thyme-0.1.0`...`0.1.3` deleted; Renovate works on Forgejo.
- [x] 2026-11-25 authentik passkey recovery, go-live with test data, Forgejo token cleanup, thyme 0.1.3 in glob and apex.
- [x] 2026-11-27 opencode server out of the tree (app, cert name, authentik objects absent, image and CI step, release pin check): rzbl memory; the agents run on devil. Live in v1.98.0, with k8up 4.10.1 and the CRD tag check in `just check`; devil 3Gi/5Gi. Atlas and journey current as of v1.97.0.

- [x] 2026-11-20 devil browser terminal removed (v1.58.0); 89 merged branches deleted across the repos.
- [x] 2026-11-20 Forgejo primary with GitHub push mirrors, Renovate on Forgejo (v1.57.0); docs unified (OPERATIONS, GUIDE, README diagram); Anubis on `/cv` plain monochrome (v1.56.x); exhib web uploader (0.5.8, v1.55.0); glob links in the footer (0.1.5); thyme 0.1.3 PR; `.private` cleanup.
- [x] 2026-11-19 Jellyfin + copyparty SSO, opencode isolated with bubblewrap sandbox + Forgejo bot, agent sandboxes removed, Rex on devil, anti host in omni.
- [x] 2026-11-19 Immich public at `photos.0xbf.ch` (v1.46.0); browser removed (v1.45.0); Arachnidium dropped (v1.44.0); apex 0.1.12-0.1.14 (plain help, syndicate in projects, cursor and selection fixes); thyme 0.1.2 released (Universe PR #6452).
- [x] 2026-11-18 Port cutover (v1.42.x): git on `22`, sshmux on `2222`, devil on `2223`; `justfile` (check, fmt, release) + yamlfmt + CI format gate.
- [x] 2026-11-18 Mail via Proton SMTP (noreply@0xbf.ch) for authentik, Forgejo, PDS, Immich; authentik SSO for Immich, Dawarich, Navidrome and the admin tools; forgot-password flow.
- [x] 2026-11-18 qBittorrent over Proton VPN, Renovate live, ntfy with Alertmanager + Gatus alerts, omni ssh git.0xbf.ch port 2223.
- [x] 2026-11-18 Lidarr, Navidrome, Dawarich, Time Machine live; thyme history email rewrite (bundle in `.private/`).
- [x] 2026-11-17 Kubernetes 1.35.3 -> 1.36.6 -> 1.37.2; journey page + deck.
- [x] 2026-11-17 copyparty (files.0xbf.ch), Immich with GPU ML, Forgejo Actions + runner, agent sandbox slots (scripts/sandbox.nu).
- [x] 2026-11-17 monitoring v2 (curated dashboards, 0xbf home, Gatus, GPU exporter), Flux on rbpi, Forgejo landing /bf, apex one-line footer (0.1.9).
- [x] 2026-11-17 authentik admin with passkey, Forgejo SSO linked (grant_types fix v1.30.0), circle mark everywhere.
- [x] 2026-11-17 Agent Sandbox (v1.29.0), placement review (controllers prefer rbpi), atlas pan/zoom, copyparty hosts, release unification (apex, glob, thyme), exhib v0.5.6 (video pauses on navigation), apex v0.1.6 (Firefox freeze after new tab), apex v0.1.7 (Polyring, mobile nav + touch scroll, light cursor, iOS dvh).
- [x] 2026-11-17 authentik live + blueprints, Forgejo SSO + theme, Jellyfin public + branding, opencode in Kata with CNP + forward auth, Cilium `socketLB.hostNamespaceOnly`, devil clean stop.
- [x] 2026-11-16 rbpi storage migration, rzbl workloads (media), GPU plugin, relay fix, thyme on Typst Universe, Zyxel `2223`.
- [x] 2026-11-15 Talos 1.14.6 on all nodes, rzbl join, Traefik pinned to rbpi, SSH ports (apex `22`, git `2223`), exhib live with one container.

## Projects (owner ideas, not scheduled)

- [ ] **radio.0xbf.ch** — internet radio. Music made with **Strudel** (live-coded patterns in the browser); the station plays recorded sets and the library (Navidrome). Likely Icecast + Liquidsoap on rzbl, public by purpose (`radio`).
- [ ] **exhib: playlist content type** (maybe) — a collection of tracks next to photos and writing, possibly fed by radio sets.
- [ ] **Second brain** — Obsidian as the editor; a public digital garden plus a private wiki of everything known. Vault in git on the knot; garden published as a static site (Quartz or thyme-based), wiki internal behind authentik.
- [ ] **Comments for blog and gallery** — own project (owner builds it), replaces the identity-rollout idea of third-party comments.

## SOMEDAY / ideas

XMPP (Prosody), Mumble, I2P, Yggdrasil, Reticulum, Meshtastic, wasmCloud, opengist, atproto ecosystem experiments (knot, spindle), flake exposes apps/tools (nvim, home), deeper nvf config.

## Whims workflow (standing)

Use `kn` for tier-3 apps. After publication, select the new image explicitly in `whimsy`:

```nu
kn service create <name> --image ghcr.io/bfeitknecht/<name>:<tag> --port <port> -n whimsy
kn service update <name> -n whimsy --image ghcr.io/bfeitknecht/<name>:<new-tag>
```

A whim that keeps data gets `--label data=true` once. It then has a persistent `/data`.

Domain template is `{{.Name}}.0xbf.ch`. KSvc name sets subdomain. Pull secrets are on namespace default SA. Candidates: idea tracker, blog backend, any framework itch.

## PVC layout

| Node | Path                     | Disk                   | Users                                                                                                  |
| ---- | ------------------------ | ---------------------- | ------------------------------------------------------------------------------------------------------ |
| rbpi | `/var/mnt/storage-nvme0` | NVMe 256 GB            | empty, encrypted                                                                                       |
| rbpi | `/var/mnt/storage-nvme1` | NVMe 250 GB, encrypted | agh, pds, atuin, exhib, monitoring, etcd snapshots, Stalwart, knot, Marimo, guestbook (no backup)      |
| rzbl | `/var/mnt/storage-nvme0` | NVMe 893 GB, encrypted | empty until step 3 of the encryption plan                                                              |
| rzbl | `/var/mnt/storage-ssd0`  | SATA SSD 4 TB          | media library, immich photos, copyparty, Time Machine; for now also all app data and databases of rzbl |

## Conventions for every new application

- One directory per app in `kubernetes/applications/<category>/<app>/` with own `kustomization.yaml`.
- One Kustomization entry in `cluster/applications.yaml`. Set `dependsOn` only to what it needs (usually `traefik`).
- Exposure via `HTTPRoute` (Gateway API only); secrets via SOPS; storage via local-path PVCs.
- DNS: one apex record + wildcard cert; new app needs only HTTPRoute, never DNS entry. Exception: non-cluster LAN devices get explicit records in knot `internal.` zone (e.g. `router.internal` to router IP). No HTTPRoute, no Traefik, no internal CA.
- Tier discipline: tier 1 is pinned image, git-tagged; tier 2 is Keel-polled `:latest` with `spec.ignore` on image; tier 3 is `kn` in `whimsy`, never in this tree. Do not put Keel annotations on tier 1/tier 3.
