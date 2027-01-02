# Operations: the owner's runbook

How to use the homelab and everything a person does by hand. Rules and traps are in `docs/CLUSTER.md`, the full
notes per component in `docs/COMPONENTS.md`; open tasks are in `ROADMAP.md` and the atlas (`just serve`, source `docs/web/pages/atlas.html`,
"Needs you").

Commands are nushell. Run them from the infra repo root with
`$env.KUBECONFIG = "kubeconfig"`. The kubeconfig is a 24 h certificate: renew it with
`cd talos; topf kubeconfig | save -f ../kubeconfig`. A valid talosconfig is also enough:
`talosctl --talosconfig talos/talosconfig -e 10.20.20.10 -n 10.20.20.10 kubeconfig ./kubeconfig --force --merge=false`.

**Rule until backups work: test data only.** Every PVC is one disk on one node, and k8up
has no working backend yet (section 9). Real photos and files go in after that.

## 1. Accounts and sign-in (authentik)

authentik at `https://auth.0xbf.ch` is the login for every app that supports it. One
account, `bf`, for everything. Apps with SSO show "Login with 0xbf" or "Sign in with
authentik".

- **The login asks for the password, then a passkey** (your second factor). The passkey must be
  the one registered _at authentik_ (`auth.0xbf.ch`, made 2026-11-17). Delete the old `git.0xbf.ch`
  passkey and password from Apple Passwords: Forgejo is gone (2026-12-16).

| App                                | Address                         | How                                          | Who                                                   |
| ---------------------------------- | ------------------------------- | -------------------------------------------- | ----------------------------------------------------- |
| Calendar (Stalwart)                | cal.0xbf.ch, stalwart.internal  | DAV app passwords; OIDC for browser          | family, friends (trial)                               |
| Grafana                            | grafana.internal                | OIDC (PKCE)                                  | developers; authentik Admins = Grafana admin          |
| Immich                             | photos.0xbf.ch, immich.internal | OIDC                                         | family, developers                                    |
| Jellyfin                           | videos.0xbf.ch                  | OIDC via SSO plugin; "Sign in with 0xbf"     | family, friends, developers; authentik Admins = admin |
| copyparty                          | files.0xbf.ch                   | forward auth; share links `/shr/` open       | family, developers                                    |
| Gallery editor                     | exhib.internal                  | forward auth                                 | user bf only                                          |
| Notebooks (marimohub)              | marimohub.internal              | forward auth                                 | user bf only                                          |
| Dawarich                           | places.0xbf.ch                  | OIDC (PKCE)                                  | family, developers                                    |
| Navidrome                          | music.0xbf.ch                   | forward auth; `/rest` open for Subsonic apps | family, friends, developers                           |
| *arr, qBittorrent, Gatus           | *.internal                      | forward auth                                 | authentik Admins                                      |
| PDS, atuin, AGH, Traefik dashboard |                                 | own login                                    |                                                       |

**Invite someone:** Admin > Directory > Invitations > Create. Select `invite-family`
or `invite-friends`. The flow adds the user to that group. Family also gets photos
and files. Always bind the invitation to a flow. Use single use for one person.
Give shared links a short expiry and rotate them. Send mail from `noreply@0xbf.ch`
or copy the link. Keep `invite` until outstanding links expire. For those links,
set the group manually under Directory > Users > Groups. Jellyfin: they click
"Sign in with 0xbf"; for the TV or phone app they use Quick Connect from a logged-in
browser.

**Calendar trial:** Use test data for one to two weeks. Keep mail on Proton.

| Calendar | Who can read | Who can write |
| -------- | ------------ | ------------- |
| Personal | owner        | owner         |
| Academia | family       | owner         |
| Social   | family       | owner         |

Git creates these calendars (`kubernetes/applications/stalwart/calendars.sh`).
Do not create them on the phone. Put classes and exams in Academia. Put other
shared events in Social. Do not copy events between calendars.

Connect a device:

1. On LAN or Tailscale, trust the internal CA. Open `https://stalwart.internal/account`.
   The first screen asks for an address to find the identity provider. Check the
   account address after authentik returns.
2. Create one app password per device.
3. iPhone: Settings > Apps > Calendar > Calendar Accounts > Add Account > Other >
   Add CalDAV Account. Server `cal.0xbf.ch`, the account address and the app
   password. The owner is `io@0xbf.ch`. For contacts add a CardDAV account with
   the same values.
4. Owner: set Personal as the default calendar.

Add a family member:

1. Invite them with `invite-family`. They register with their own email address and
   choose a username. They need no mailbox here.
2. They connect a device as above. Their account address is `<username>@0xbf.ch`.
   It is only a login name. `stalwart.internal` needs the LAN or Tailscale, so do
   this step at home.
3. Academia and Social show up on their device. They cannot edit them.

Test with one event per calendar and on mobile data. A friend must see none of
the three. In Thunderbird also check `VTODO`. Keep one task store. The
restore test passed on 2026-12-29. Before you import Google data, finish the disk
encryption task in the roadmap.
When a person leaves, revoke app passwords and shares in Stalwart too. The admin
UI is `https://stalwart.internal/admin`.

**Forgot password:** login page > "Forgot password?" mails a reset link (30 min).
Test mail: `kubectl -n authentik exec deploy/authentik-worker -- ak test_email <address>`.

### Cluster login from devil (authentik)

Agents on `ai@devil` change the cluster only with your approval. `kubectl` or `kn` prints a link. Open it in any
browser, sign in as `bf` and approve. Approve only a link that you asked for.

| Context          | Rights                                                  | Time    |
| ---------------- | ------------------------------------------------------- | ------- |
| `view` (default) | read the cluster, no Secrets                            | always  |
| `deploy`         | `view`, and create or update whims (no delete)          | 8 hours |
| `admin`          | everything: restarts, `flux reconcile`, Secrets, delete | 1 hour  |

Every process of `ai` can use an approved login until it expires. How it works: [cluster access](COMPONENTS.md#cluster-access).

**Not live yet (2027-01-01).** `just talos` needs the key server, so do this at home:

1. On anti, check that the key server answers. Then apply Talos and release infra. The API server restarts for a short time.
   ```nu
   cd ~/Projects/infra
   git pull --ff-only
   just talos --dry-run
   just talos
   just release --minor
   ```
2. On devil as `bf`, activate omni. This also installs the new Kubernetes CA: until then `kubectl` of `ai` fails.
   ```nu
   cd ~/Projects/omni
   git pull --ff-only
   nh os switch .#devil
   ```
3. As `ai`, run `kubectl --context deploy auth whoami` and approve the link. The name must be `authentik:bf`
   and the group `authentik:kube-deploy`. Do the same with `admin`.
4. Remove this list and check the task in `ROADMAP.md`.

Step 2 works alone and before step 1: it repairs `view`. If you release infra before `just talos`, the alert
`TalosConfigDrift` fires and the new logins do not work. Nothing else changes.
If authentik is down, use the kubeconfig on anti.

### Passkey trouble: get back in and make it solid

1. One-time login link, valid 30 minutes (on a Mac with the kubeconfig):
   ```nu
   kubectl -n authentik exec deploy/authentik-server -- ak create_recovery_key 30 bf
   ```
   Open `https://auth.0xbf.ch` + the printed path.
2. In authentik: avatar > Settings > MFA Devices. Delete the old "Apple Passwords" passkey.
   Enroll a new passkey and give it a clear name (e.g. `apple-passwords-2026-11`).
3. Make it solid with a second way in:
   - **TOTP**: enroll an authenticator app (Proton Pass or Apple Passwords codes).
   - **Static recovery codes**: enroll "Static tokens" and keep them in Proton Pass.
4. In the Passwords app: search `0xbf`. For `auth.0xbf.ch` keep the password and the _new_
   passkey only.

### PDS password (Bluesky, tangled.org)

The PDS (`pds.0xbf.ch`) has its own login: handle `0xbf.ch`, DID
`did:plc:hqauco76tcremv5twwv5jl6r`. Apps such as tangled.org sign in with OAuth on the PDS
page. Do the whole sign-in in one browser on one device: a login link opened on another
device fails ("This request was initiated from another device", then "Unknown request_uri").

- **Forgot password:** on the PDS sign-in page, "Forgot password?", enter the account
  **email** (not the handle). The PDS mails a code from `noreply@0xbf.ch`; enter it on the
  same page with the new password.
- **No mail:** set a new password with the admin API:
  ```nu
  let admin = (kubectl -n pds get secret pds-secrets -o json | from json | get data.PDS_ADMIN_PASSWORD | decode base64 | decode)
  let pw = (input -s "new PDS password: ")
  http post --user admin --password $admin --content-type application/json https://pds.0xbf.ch/xrpc/com.atproto.admin.updateAccountPassword {did: "did:plc:hqauco76tcremv5twwv5jl6r", password: $pw}
  ```

### PDS recovery key (on hold)

did:plc accepts only secp256k1 and P-256 rotation keys. Neither meets the
owner's minimum for new keys. Wait for a supported post-quantum option.

- The current rotation key is secp256k1. Keep `pds-secrets` and the owner's age
  identity safe. The owner must verify that the stored key matches the public
  rotation key before relying on this recovery path.
- Watch [did-method-plc #185](https://github.com/did-method-plc/did-method-plc/pull/185)
  (ML-DSA-44 and ML-DSA-65). Wait for directory and PDS support. Make an
  ML-DSA-65 recovery key offline. Put it first. Verify recovery and a new
  operational signer before removing the old key.

## 2. Going live (one-time steps)

1. **Time Machine of anti** (echo is retired).
   Password: `sops -d kubernetes/applications/samba/timemachine-secrets.sops.yaml | from yaml | get data.PASSWORD | decode base64 | decode`.
   Finder > Go > Connect to Server > `smb://10.10.20.145/TimeMachine`, user `timemachine`.
   System Settings > General > Time Machine > Add Backup Disk. First run on the LAN.
2. **Router:** done (WAN `2222` answers). Remove the old `2223` rule if it is still there.
3. **Tailscale ACL:** `autoApprovers.routes` for `tag:infra` (snippet in `docs/COMPONENTS.md`,
   tailscale on nodes).
4. **Immich admin:** sign up first at `https://immich.internal` (LAN or tailnet). The first
   account becomes admin; `photos.0xbf.ch` blocks admin sign-up on purpose.
5. **Discord on the phone:** the owner's server, private category `infra`. Notification settings: `#critical` and `#status` all messages, `#alerts` nothing (read when you want), `#media` your choice. A new webhook: Edit Channel > Integrations > Webhooks, URL into `.private/discord-webhooks.env`, the agent regenerates the Secret (`docs/COMPONENTS.md`, Discord).
6. **Dawarich:** Select **Sign in with 0xbf** at `https://places.0xbf.ch`.
   Pair the phone under Account → API access. Check that a new point reaches
   the web map. Keep the QR code private.

## 3. Streaming: Jellyfin and the *arr apps

Watch at `https://videos.0xbf.ch` ("Sign in with 0xbf"). TV and phone apps (Jellyfin, Swiftfin,
Finamp for music): open the app, choose Quick Connect, approve the code in a logged-in browser
(Jellyfin > avatar > Quick Connect).

**Request a show or movie:** search in Jellyfin. Titles you don't have yet appear below your
library with a **Request** button (also whole seasons). The request goes through Seerr to
Sonarr/Radarr; the title shows up in Jellyfin when the download is done. Nothing seeds: a torrent
stops the moment it is complete. Admin view of all requests: `seerr.internal`.

Jellyfin one-time settings (sign in with 0xbf as an authentik admin; no password sign-in since 2026-12-17) > Dashboard:
Playback > Transcoding = NVIDIA NVENC; Networking > Known proxies = `10.244.0.0/16`;
Libraries: Movies `/data/media/movies`, Shows `/data/media/tv`, Music `/data/media/music`.

The apps reach each other as `http://<name>` on port 80 (`sonarr`, `radarr`, `prowlarr`,
`lidarr`, `qbittorrent`, `jellyfin`); you open them at `<name>.internal`.

Once:

1. qBittorrent (`qbittorrent.internal`): set the Web UI password (the first one is in the pod
   log: `kubectl -n media logs deploy/qbittorrent -c qbittorrent`). Options > Web UI: bypass
   authentication for localhost (gluetun needs it). Check the VPN:
   `kubectl -n media exec deploy/qbittorrent -c gluetun -- wget -qO- https://ipinfo.io/ip`
   must not print the home IP.
2. Prowlarr: Indexers > Add. Settings > Apps > add Sonarr and Radarr (Prowlarr server
   `http://prowlarr`, app server `http://sonarr` / `http://radarr`, API key from the app's
   Settings > General).
3. Sonarr (and Radarr the same way): Media Management > Root Folder `/data/media/tv`
   (`/data/media/movies`); Download Clients > qBittorrent: host `qbittorrent`, port 80,
   category `sonarr` (`radarr`); Connect > Emby/Jellyfin: host `jellyfin`, port 80, API key
   from Jellyfin > Dashboard > API Keys.

By hand, in the *arr apps:

1. **Shows:** `sonarr.internal` > Add New > search > root folder `/data/media/tv`, monitor what
   you want, a quality profile, "start search" > Add.
2. **Movies:** `radarr.internal`, the same with `/data/media/movies`.
3. **Music:** `lidarr.internal` > `/data/media/music`; listen in Jellyfin or Navidrome
   (`music.0xbf.ch`, any Subsonic app).
4. Downloads run in qBittorrent through Proton VPN only (`qbittorrent.internal` shows progress).
   When done, the *arr app moves the file into the library and Jellyfin shows it within a minute.

## 4. Photos, files, gallery, Time Machine

- **Immich** (`photos.0xbf.ch`): phone app server `https://photos.0xbf.ch`, "Login with 0xbf".
  Share links use the public name. No "back up all photos" before section 9.
- **Immich -> Dawarich** (photo locations on the map, per user, by hand: the key is yours).
  Immich > Account Settings > API Keys > New API Key (name `dawarich`, permission
  `asset.read` is enough), copy it. Dawarich (`places.0xbf.ch`) > Settings > Integrations:
  Immich URL `http://immich-server.immich.svc.cluster.local` (in-cluster, no public hop),
  paste the key, save. Then Imports > Immich to pull the GPS points of existing photos.
- **copyparty** (`files.0xbf.ch`): login through authentik. Your folder `/u/bf`, the family's
  `/shared`. Share links (`/shr/...`) open without an account. `copyparty.internal` still takes
  the password of `bf` (in `copyparty-config`).
- **Gallery editor** (`exhib.internal`, LAN or Tailscale, only you): the `just new` editor in the
  browser. Open any item or make a new one, add or delete files, set order, cover, crop,
  captions; **save** keeps a draft, **publish** puts it live (deleted files go to a trash
  folder). Monthly album: kind collection, sort "date". The gallery publishes GPS positions.
  Check EXIF and XMP before upload. See the [exhib commands](https://github.com/bfeitknecht/exhib)
  and the [museum manual](https://github.com/bfeitknecht/museum/blob/main/docs/manual.md).
- **Shop** (`shop.0xbf.ch`): in `chauf`, use `just serve` to preview and `just publish`
  to update `pages`. Allow one minute for git-sync. `just update` changes the ladae
  version. `just generate --zines` needs the local artwork under `zine/art/`.
- **Time Machine** for another Mac: as in section 2, step 1.

## 5. Remote development (devil, Rex, agents)

On anti, `omni` supplies OpenConnect for the ETH VPN. The
[ethz-vpn](https://github.com/bfeitknecht/ethz-vpn) helper uses the macOS Keychain.
Keep the VPN password and TOTP seed out of repository files and agent sessions.

devil runs NixOS on VSOS outside the cluster. It reaches the cluster API
and `*.internal` over Tailscale. See `omni/docs/devil.md` for recovery.

- **Rex:** On anti, use `rex -S devil` for `bf` or `rex -S ai` for agent
  work. The login server uses Tailscale Serve on port 7297. Keep anti
  user-owned. Tagged clients do not send the user identity to Serve.
  If the login server fails, use `ssh://devil` or `ssh://ai@devil`.
- **SSH:** Use `ssh bf@devil` or `ssh ai@devil` over Tailscale. For the
  VSOS serial console, use `ssh devil@sshportal.sos.ethz.ch`.
- **OpenCode:** The `ai` user service keeps sessions on devil. Run
  `agent pair` on anti to pair a client with `https://devil.tailac5960.ts.net/`.
  Keep client and server versions in sync through omni. See `omni/docs/ai.md`.
- **Access:** `ai` has its own home and no sudo. Its default cluster context
  only reads. See [cluster access](COMPONENTS.md#cluster-access).

### Marimo notebooks

Open `https://marimohub.internal` on the LAN or Tailscale. Sign in as `bf`.
Run a cell. Check that Hub starts a pod in `marimo-kernels`.
Save the notebook before closing the editor. Hub keeps the notebook source
and `pyproject.toml`. Treat other kernel files as temporary.

Save the notebook. Select **Deploy** in the Hub header or open
`https://marimohub.internal/deploy`. Select the project and notebook.
Check the suggested page name. Select **Deploy** to replace that page.
Only the saved code ships. Visitors can read it. Workspace files stay private.
Open `https://marimo.0xbf.ch/<slug>/` without signing in. Test a control.

For a local file, use a cluster context with `pods/exec` access in `marimo`.
Run `just publish ~/Projects/study.py` in `~/Projects/marimo`.

### Model gateway (LiteLLM)

One OpenAI-compatible endpoint for all API models: `https://litellm.internal` (LAN,
tailnet and devil, internal CA). Clients ask for `fast`, `cheap` or `smart`; each alias falls back to a second
provider. The gateway holds the provider keys. Clients hold one gateway key (`clients`). Keep personal
subscriptions separate from metered API usage.

1. Provider keys (name "gateway", with a spend limit at the provider). One per provider:
   ```nu
   let f = "kubernetes/applications/litellm/litellm-secrets.sops.yaml"
   input -s "Mistral key: " | encode base64 | to json | sops set --value-stdin $f '["data"]["MISTRAL_API_KEY"]'
   input -s "OpenRouter key: " | encode base64 | to json | sops set --value-stdin $f '["data"]["OPENROUTER_API_KEY"]'
   input -s "Anthropic key: " | encode base64 | to json | sops set --value-stdin $f '["data"]["ANTHROPIC_API_KEY"]'
   ```
   Commit, release, then `kubectl -n litellm rollout restart deployment litellm` (envFrom does
   not roll the pod).
2. The client key, once after the first start. No `models` list on it: a key that lists only
   the aliases may not call their fallbacks.
   ```nu
   let mk = (sops -d $f | from yaml | get data.LITELLM_MASTER_KEY | decode base64 | decode)
   http post --content-type application/json --headers [Authorization $"Bearer ($mk)"] https://litellm.internal/key/generate {key_alias: clients, max_budget: 180, budget_duration: 30d} | get key
   ```
   Put the key into omni sops (the agent wires it into opencode and aichat).
3. Spend: admin UI at `https://litellm.internal/ui` (user `admin`, password = master
   key), or `GET /provider/budgets`. Logs and the database keep metadata only, no prompts.

## 6. Git hosting

### Tangled knot (since 2026-12)

`knot.0xbf.ch` is your Tangled knot (git over SSH on port 22 and HTTPS). CI for knot repos runs on
Tangled's hosted spindle (own spindle removed 2026-12-17: rzbl has user namespaces off, so its
microVMs could not start). Your account stays on your PDS (handle `0xbf.ch`).

One-time steps:

1. The first image build publishes `ghcr.io/bfeitknecht/knot` as a private package. Make it
   public: GitHub > Packages > knot > Package settings > Change visibility.
2. Keep an offline copy of the knot master key (password manager). Without it the knot cannot
   control your repos, and the backup is useless:
   ```nu
   sops -d kubernetes/applications/knot/knot-secrets.sops.yaml | from yaml | get data.KNOT_MASTER_KEY | decode base64 | decode
   ```
3. After the release: tangled.org > Settings > Knots > add `knot.0xbf.ch`. Pick the hosted spindle
   per repo in the repo's Settings > Pipelines.
4. Your SSH public key must be on your profile (Settings > Keys): the knot reads it from your PDS.

Clone: `git clone git@knot.0xbf.ch:0xbf.ch/<repo>`.

Each repository has one origin. A workflow copies all branches and tags to the other side on every
push. Never push to the copy: the next run overwrites it.

| Origin          | Repositories                                                                        | Workflow                                                               | Secret                              |
| --------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ----------------------------------- |
| GitHub, no copy | template, ethz-vpn                                                                  | none                                                                   | none                                |
| GitHub          | apex, datum, exhib, finma, glob, infra, museum, polyphony, spicky, syndicate, thyme | `.github/workflows/mirror.yaml` (reusable `mirror-knot.yaml` in infra) | `KNOT_DEPLOY_KEY` in GitHub Actions |
| Knot            | bb, cv, guestbook, ladae, marimo, omni, placeholder, yap                            | `.tangled/workflows/mirror.yaml` on the hosted spindle                 | `GITHUB_DEPLOY_KEY` in Tangled      |
| Knot, no copy   | chauf                                                                               | none                                                                   | none                                |

The secret has the name of the forge that receives the push. There are no other mirror secrets.
`KNOT_DEPLOY_KEY` is one mldsa44-ed25519 key on bf's Tangled profile. datum and museum each have a key of their own. `GITHUB_DEPLOY_KEY` is one deploy
key for each repository, ECDSA P-384 for new ones: GitHub has no hybrid key type. CI, GHCR images, the
Typst releases and Renovate run on GitHub.

A new project starts from the template `bfeitknecht/template`. Its README has the steps. For the copy,
make a key in a temporary directory, set the secret, delete the directory:

```nu
# origin is the knot, the copy is on GitHub
ssh-keygen -t ecdsa -b 384 -N '' -f key
gh repo create bfeitknecht/NAME --public
gh repo deploy-key add key.pub -R bfeitknecht/NAME --allow-write -t "Tangled mirror"
open --raw key | tg secret add GITHUB_DEPLOY_KEY -R 0xbf.ch/NAME
# origin is GitHub, the copy is on the knot
nix shell nixpkgs#openssh^out -c ssh-keygen -t mldsa44-ed25519 -N '' -f key
tg repo create NAME --knot knot.0xbf.ch
tg ssh-key add key.pub -t "KNOT_DEPLOY_KEY (NAME mirror)"
open --raw key | gh secret set KNOT_DEPLOY_KEY -R bfeitknecht/NAME
```

The private part of `KNOT_DEPLOY_KEY` is only in the GitHub secrets. Thus a new GitHub repository gets a
key of its own.

Renovate is the Mend Renovate GitHub App (github.com/apps/renovate) on the 8 GitHub-primary repos
(reinstalled 2026-12-17). It reads `renovate.json5` in
each repo (shared preset: infra `renovate/default.json5`) and opens PRs; the Dependency Dashboard
is an issue in each repo. Left for you: revoke the GitHub tokens that only the old Forgejo and the old
CronJob used (push mirror token in `.private/github-mirror-token.sops.yaml`, Renovate's
`GITHUB_COM_TOKEN`) in GitHub > Settings > Developer settings > Personal access tokens.

Some updates need work by hand (a hash, or a flash of the ESP32): Jellyfin plugins, the Stalwart
CLI, Lix, topf and the ESP32 library. Approve them in the Dependency Dashboard first. Not watched:
the Allowance plugin (no releases) and the Stalwart web interface (`v2` moves by itself).

## 7. Secrets

SOPS + age; Flux decrypts. Rules: `docs/CLUSTER.md`, Secrets. Full list: `docs/COMPONENTS.md`, Secrets. Patterns:

- Read one value (example): `sops -d <file> | from yaml | get data.<KEY> | decode base64 | decode`.
- A new secret from a value you have (never echoed):
  ```nu
  let v = (input -s "value: ")
  let f = "kubernetes/applications/<app>/<app>-secrets.sops.yaml"
  kubectl create secret generic <app>-secrets -n <app> --from-literal=$"KEY=($v)" --dry-run=client -o yaml
    | sops --encrypt --filename-override $f --input-type yaml --output-type yaml /dev/stdin | save -f $f
  ```
- Random values: the agent seeds them straight into sops (allowed since 2026-11-17).

### PQ rotation: the owner's tokens

Why: git history holds the old values under the old X25519 keys (ROADMAP, PQ rotation). Only the owner sets new provider credentials. One group at a time: make the new token, test it, set it, commit, push, tell the agent. The agent adds the pod restarts, asks for the release, checks the service. Then you revoke the old token. On anti, in the repo:

```nu
# Set one value. data: keys are base64, stringData: keys are plain.
def rot [file: string, path: string, --b64] {
  let v = (input -s "new value: ")
  if ($v | is-empty) { error make {msg: "Empty value"} }
  let value = (if $b64 { $v | encode base64 } else { $v })
  $value | to json | sops set --value-stdin $file $path
}
```

1. **Cloudflare** (two tokens, "Edit zone DNS", zone `0xbf.ch` only). Test each: `http get -H [Authorization $"Bearer (input -s 'token: ')"] https://api.cloudflare.com/client/v4/user/tokens/verify | get success`.
   `rot kubernetes/applications/ddns/ddns-secrets.sops.yaml '["stringData"]["token"]'`
   `rot kubernetes/infrastructure/ingress/cert-manager/cert-manager-secrets.sops.yaml '["stringData"]["token"]'`
2. **GHCR** (classic PAT, `read:packages` only). A bad Flux token stops every later reconcile, and the fix then needs `kubectl apply`: test first, `http get -u bfeitknecht -p (input -s 'PAT: ') "https://ghcr.io/token?scope=repository:bfeitknecht/infra:pull" | get token | is-not-empty`. Both files hold a docker config JSON:
   ```nu
   let p = (input -s "PAT: ")
   let j = ({auths: {"ghcr.io": {username: "bfeitknecht", password: $p, auth: ($"bfeitknecht:($p)" | encode base64)}}} | to json -r)
   $j | to json | sops set --value-stdin kubernetes/cluster/ghcr-pat.sops.yaml '["stringData"][".dockerconfigjson"]'
   ```
   `kubernetes/infrastructure/knative/operator/ghcr.sops.yaml` has three documents: `sops edit` it and replace `.dockerconfigjson` with `$j`. Revoke the old PAT only after Flux has pulled the next tag.
3. **Tailscale.** OAuth client with the same tags as the old one (Tailscale fixes the tags at creation): `rot kubernetes/infrastructure/ingress/tailscale/operator-oauth.sops.yaml '["stringData"]["client_id"]'`, then the same for `client_secret`. Relay auth key: `rot kubernetes/infrastructure/egress/tailscale/tailscale-relay-secrets.sops.yaml '["stringData"]["authkey"]'`. Talos auth key: `sops edit talos/patches/all/02-tailscale.sops.yaml`, `just fmt`, commit, `just talos` (one node at a time). Logged-in nodes keep their state; the new keys matter only at the next login.
4. **Proton SMTP** (new SMTP token for `noreply@0xbf.ch`): `rot kubernetes/applications/authentik/authentik-secrets.sops.yaml '["data"]["AUTHENTIK_EMAIL__PASSWORD"]' --b64`; `sops edit kubernetes/applications/pds/pds-secrets.sops.yaml` and swap the token inside `PDS_EMAIL_SMTP_URL`. Hold Proton VPN key changes until the owner resolves the WireGuard exception in the roadmap.
5. **Garage S3** (friend makes a new key pair on the NAS with the same bucket rights): `rot kubernetes/infrastructure/backup/k8up/k8up-secrets.sops.yaml '["stringData"]["access-key-id"]'`, the same for `secret-access-key`. Never `password` (AGENTS).
6. **Time Machine:** `rot kubernetes/applications/samba/timemachine-secrets.sops.yaml '["data"]["PASSWORD"]' --b64` with a new password, then enter it on anti (Time Machine, the disk, reconnect).

Check after each `rot`: `sops -d <file> | from yaml | columns` (structure only; never print values).

## 8. Browser oddities

### Favicons look wrong

Every site uses the round mark (SVG, `favicon.ico`, `apple-touch-icon.png`). Old icons are
browser cache. Safari (quit it first):

```nu
for d in ["Favicon Cache" "Touch Icons Cache" "Template Icons"] { let p = ($env.HOME | path join "Library/Safari" $d); if ($p | path exists) { rm -r $p } }
```

Firefox (quit it first): `glob ~/Library/"Application Support"/Firefox/Profiles/*/favicons.sqlite | each { rm $in }`.
iPhone: Settings > Apps > Safari > Clear History and Website Data. Jellyfin and Immich
keep their own icons.

### What is `/.within.website/`?

The URL prefix that Anubis, the bot check in front of `0xbf.ch/cv`, reserves for itself: its
challenge script, its stylesheet (replaced by our monochrome one) and the endpoint that checks
the solved puzzle. The route sends that prefix to Anubis; everything else on the site goes
straight to apex. Remove Anubis and the prefix goes with it.

## 9. Backups

k8up sends restic snapshots to Garage through `tailscale-relay`. If the NAS IP
changes, check `tailscale status | find ugreen` and update the relay in Git.
`bash scripts/artifact.sh` rejects non-root backup jobs. A successful Job alone does not
prove that restic read all files. Check for zero errors and plausible byte counts.

### Restore drill (PDS and etcd)

Last run: 2026-12-29, both checks passed. See the results below. Run it again after a
change to k8up, restic or Garage.

Run it on anti in the infra repository, on Tailscale. It only reads the backup. Do not
start a PDS or an etcd from the copies. The etcd snapshot holds every cluster secret:
keep it on the encrypted image and never print its content. An agent can run steps 3 to 6
in the owner's shell. The owner runs step 2.

1. Make an encrypted scratch image. Choose a one-time password:
   ```nu
   let pw = (input -s "one-time password: ")
   $pw | diskutil image --stdinpassphrase create blank --encrypt --size 4g --volumeName drill /tmp/drill.asif
   $pw | diskutil image --stdinpassphrase attach /tmp/drill.asif
   ```
2. Load the repository access for this shell. It prints nothing:
   ```nu
   sops -d kubernetes/infrastructure/backup/k8up/k8up-secrets.sops.yaml | from yaml | get stringData | {RESTIC_REPOSITORY: "s3:http://100.101.234.110:3900/k8up", RESTIC_PASSWORD: $in.password, AWS_ACCESS_KEY_ID: ($in | get access-key-id), AWS_SECRET_ACCESS_KEY: ($in | get secret-access-key)} | load-env
   ```
3. Take the IDs of the newest snapshots. Then open the tools and restore:
   ```nu
   kubectl get snapshots.k8up.io -n pds --sort-by=.spec.date
   kubectl get snapshots.k8up.io -n etcd-backup --sort-by=.spec.date
   nix shell nixpkgs#restic nixpkgs#sqlite nixpkgs#etcd nixpkgs#nushell --command nu
   cd /Volumes/drill
   $env.RESTIC_CACHE_DIR = "/Volumes/drill/.cache"
   restic restore --no-lock "<pds id>" --target pds --verify
   restic restore --no-lock "<etcd id>" --target etcd --verify
   ```
4. Check the PDS. Every file must say `ok`:
   ```nu
   glob pds/**/*.sqlite | each {|f| {file: ($f | path basename), check: (sqlite3 $f "pragma integrity_check" | str trim)} }
   glob pds/**/store.sqlite | each {|f| sqlite3 -json $f "select (select rev from repo_root) as rev, (select count(*) from record) as records, (select count(*) from blob) as blobs" | from json } | flatten
   http get https://pds.0xbf.ch/xrpc/com.atproto.sync.listRepos | get repos | select rev
   ```
   The two `rev` values are equal, or the live one is newer if a record changed since the
   backup. Revisions sort as text: the newer one is the larger one.
5. Check etcd. The restore verifies the hash of the snapshot:
   ```nu
   let e = (glob etcd/**/etcd.snapshot | first)
   etcdutl snapshot status $e --write-out table
   etcdutl snapshot restore $e --data-dir etcd-restored
   ```
6. Destroy the copies. `exit` leaves the tool shell:
   ```nu
   exit
   hide-env RESTIC_REPOSITORY RESTIC_PASSWORD AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
   diskutil eject /Volumes/drill
   rm /tmp/drill.asif
   ```
7. Record the date, the snapshot age and the counts below.

Watch out for:

- `hdiutil create` and `hdiutil attach` are deprecated. Use `diskutil image`.
- `diskutil image info` opens a password window for an encrypted image. Do not use it in
  a script.
- `diskutil eject` fails while a shell is in `/Volumes/drill`. Leave it first.
- Without `RESTIC_CACHE_DIR`, restic keeps its cache in the home directory, outside the image.
- The PDS makes a new revision for each changed record, also for records that Tangled
  writes. A newer live revision alone is not a fault.

| Date       | Snapshot        | Age  | Result                                                                                                                                  |
| ---------- | --------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-12-29 | PDS `4bb2c976`  | 16 h | 12 files, 900 KiB, restic verify passed. 4 SQLite files `ok`. 27 records, 0 blobs. All 27 match the live PDS, which had 1 newer record. |
| 2026-12-29 | etcd `51ebe922` | 17 h | 1 file, 113 MB, restic verify passed. Hash `46a02f4b`, revision 46685143, 4463 keys. `etcdutl` 3.7.5 restored it without errors.        |

**Stalwart (2026-12-29, passed).** The owner added an all-day test event on the iPhone.
A manual k8up Backup made snapshot `bb2a8774` (0 errors, 35 files, 3.9 MiB). The restored
copy started in an isolated Stalwart 1.4.0 and returned the event from Personal with the
right date. To repeat it:

1. Restore the newest `stalwart` snapshot to the encrypted image, as in steps 1 to 3 above.
2. Run the Stalwart image of the cluster with `docker run --network none`. Mount the restored
   `stalwart-files` at `/var/lib/stalwart` and `config.json` at `/etc/stalwart`. Set
   `STALWART_RECOVERY_MODE=1`, `STALWART_RECOVERY_MODE_BIND=127.0.0.1` and a one-time
   `STALWART_RECOVERY_ADMIN`. This mode opens one loopback port and sends no mail.
3. Wait about 30 seconds: without a network, the download of the web UI must time out first.
4. Read the calendars inside the container over CalDAV as `io@0xbf.ch%admin`, as
   `calendars.sh` does. This needs no authentik.
5. A new, empty database answers 403 until Stalwart has started once in normal mode. A
   restored one does not have this problem.

The drill does not prove a cluster start from the etcd copy (section 11), a k8up `Restore`
into a PVC, or the other backups.

### Worker disk migration plan (2026-12-29, not applied)

Prometheus reported these sizes and free space in GiB. Device names can change at boot.
Check the serial, partition UUID, filesystem UUID and mount on anti before each move.
Use `talosctl get disks` and `talosctl get discoveredvolumes` for each node.

| Node | Mount under `/var`  | Device today         | Size | Free | Contents                                   |
| ---- | ------------------- | -------------------- | ---- | ---- | ------------------------------------------ |
| rbpi | `/var` itself       | Samsung, partition 1 | 64   | 50   | EPHEMERAL, LAN state (encrypted, `nodeID`) |
| rbpi | `mnt/storage-nvme1` | Samsung, partition 2 | 168  | 148  | all rbpi PVCs (encrypted, key server)      |
| rbpi | `mnt/storage-nvme0` | Patriot              | 238  | 236  | empty (encrypted, key server)              |
| rzbl | `/var` itself       | nvme0n1p1            | 99   | 46   | EPHEMERAL, LAN state (encrypted, `nodeID`) |
| rzbl | `mnt/storage-nvme0` | nvme0n1p2            | 831  | —    | 18 app claims (encrypted, key server)      |
| rzbl | `mnt/storage-ssd0`  | sda1                 | 3724 | —    | 4 file claims (encrypted, key server)      |

**Unlock decision (owner, 2026-12-30): a key server on an ESP32-S3 at home.** The nodes
then open their data volumes without WAN, and no port opens on oci. The board
stands next to the router for now and is not locked (owner, 2026-12-30): no eFuse is
burned. A thief who takes the board and a node can open the disks. A lock is permanent:
ask the owner again first. The fallback is the same
protocol on oci (`images/kms`), if the ESP32 fails the VM test. Limits to design around:

- `STATE` cannot use this key. Talos needs the network before it opens `STATE`, and the
  static IP of both workers is in the machine config inside `STATE`. DHCP cannot help: the
  DHCP server runs on these nodes. `STATE` holds node secrets, so after a theft also revoke
  the node and its Tailscale key. rzbl has a TPM 2.0, rbpi has none.
- Do not add a `static` recovery key: the passphrase would be in the machine config on the
  unencrypted `STATE`. Talos also syncs the key slots with the config, so do not count on
  a slot added by hand. The recovery material is an offline copy of the KMS master key.
  Prove that a second KMS with this copy opens a throwaway disk.
- Tailscale and the cluster start after `/var`. The nodes must reach the key server on the
  LAN by a fixed IP. It must start without cluster DNS, DHCP, storage or WAN.

**Key server design (2026-12-29, tested on a throwaway VM, not deployed).** The test ran
Talos 1.14.9 with one empty disk and the reference server of Sidero (`kms-server`) over TLS:

| Step                                        | Result                           |
| ------------------------------------------- | -------------------------------- |
| Encrypt an empty disk, server on            | `ready`, LUKS2                   |
| Restart, server on                          | `ready`                          |
| Restart, server off                         | volume `failed`, Talos API is up |
| Second server with a copy of the master key | `ready`, without a restart       |
| Restart, server with a wrong master key     | `encryption key rejected`        |
| Right key again                             | `ready`, without a restart       |

**Only the data volumes use the key server (owner, 2026-12-30).** A second VM test ran
`images/kms` with a static pod in place of lan-dhcp and lan-dns:

| Step                       | `/var` with the server key       | `/var` with `nodeID`, data with the server key |
| -------------------------- | -------------------------------- | ---------------------------------------------- |
| Restart, server off        | kubelet and static pod **down**  | static pod runs, data `failed`                 |
| Server back, no restart    | all `ready`                      | all `ready`                                    |
| Restart, node UUID blocked | not tested                       | static pod runs, data stays closed             |
| Fast restart (kexec)       | kernel crash once, cause unknown | all `ready`                                    |

So `EPHEMERAL` uses `nodeID`. That protects a removed disk, not a stolen node. `/var` holds
Kubernetes Secrets of running pods, logs and images. After a theft, rotate those secrets.

- **Protocol:** `images/kms` is the reference. Each node key comes from the master key and
  the hardware UUID (`nodeKey`). An ESP32 must derive the same key, so either server can
  replace the other. It must refuse `Seal` for unknown nodes: the library of Sidero
  encrypts their disk with a random key that it forgets.
- **Firmware:** `firmware/kms`. `kms.c` is the portable core: `just test` compares it with
  `images/kms`. The board has the fixed address `10.10.20.12:4050` and no gateway. Build with
  `docker run --rm -v $"($env.PWD)/firmware/kms:/p" -w /p espressif/idf:v5.5.7 idf.py build`.
  Flash with `esptool write-flash @flash_args` in `build/`. Then run
  `uv run firmware/kms/setup.py /dev/cu.usbmodem101`: it erases the old settings and
  asks for the Wi-Fi. The port name can differ: `ls /dev/cu.usbmodem*`.
- **ESP32:** an ESP32-S3FH4R2 (4 MB flash, 2 MB PSRAM, revision v0.2). No eFuse is burned.
  The VM test with Talos 1.14.9 passed on 2026-12-30: first boot, restart, board off (data
  `failed`, static pod runs), board back (opens without a restart), wrong address refused,
  `images/kms` with the same master key as a replacement, and a fast restart. A TLS
  connection takes about 1 s. The board needs about 11 s to join the Wi-Fi.
- **Login:** a UUID is not a secret. Anyone on the LAN who has the sealed data of a disk can
  ask. Accept only the two node addresses. rbpi hides tailnet clients behind its own address
  (subnet route), so they look like rbpi to the board. That is a weak check: the real protection is
  that the board stays at home.
- **TLS:** one self-signed P-384 certificate, `firmware/kms/cert.pem`, in
  `TrustedRootsConfig` on both workers. It is valid from 1970, because rbpi has no clock
  battery and starts at 1970 until it reaches a time server.
- **Offline copy of the master key:** Proton Pass (owner). It must open without the home
  network and authentik. The first run of `setup.py` makes it and
  shows it once. No agent sees it. The TLS key comes from it, so it is the only secret.
  Recovery: run `setup.py` with a new board and enter the master key. Without a board, run
  `setup.py files DIR` and start `images/kms` with these files at the address that the
  node expects.

**A repeat with Talos 1.15.0 passed (2026-12-30).** `EPHEMERAL` used `nodeID` and the data
volume used the server key, with `images/kms` and a certificate from `setup.py`. New cases:
a power cut without WAN and a clock at 1970. The static pod starts in both cases. With the
server on, the data volume opens. With the server off, it stays closed and opens without a
restart when the server is back.

**Apps must wait for a closed disk.** A volume of type `hostPath` makes a new empty directory
on `/var` when the disk is not mounted, and the app starts without its data. The storage
classes now make volumes of type `local`: the pod waits. Volumes keep their old type, so
only encrypt a disk when all its claims are new. Kubernetes applies `fsGroup` to `local`
volumes: it adds group rights to every file. Remove `fsGroup` from knot before its move,
because SSH refuses host keys that a group can read. A test in a throwaway cluster proved the
wait and the added group rights (2026-12-30).

**Before each cutover.** Confirm a recent error-free backup and restore the workload.
Check available space in bytes, including the temporary copy. Keep an independent copy
of data outside K8up, especially the media library. Check AC, backup jobs, active agents
and the other LAN server. Save DHCP leases and DNS state from `/var/lib/lan-dhcp` and
`/var/lib/lan-dns`. Keep console access and the old boot media. Get explicit approval
for each disk by serial. Never use the device names in this table as wipe targets.

1. All rbpi claims moved to `storage-nvme1` on 2026-12-31 (v1.146.8 to v1.146.12). The pattern:
   - Release 1: a new claim, and an init container that copies the files with `cp -a`, checks
     them with `diff -r` and writes a marker file. `git show v1.146.9` has an example.
   - Start a K8up `Backup`. Restore it to a temporary claim and compare the files.
     The gallery (6.3 GiB) needs more than 80 minutes to restore from the NAS.
   - Release 2: remove the init container and the old claim. Finished backup pods keep the
     old claim in `Terminating`: delete these pods.
   - Check first on which node the volume is (`kubectl get pv`). The annotation
     `selected-node` can be wrong: the Tailscale relay is on rzbl.
   - Prometheus and Alertmanager: a new `volumeClaimTemplate.metadata.name` makes a new claim.
   - Grafana: set `helm.sh/resource-policy: keep` on the old claim one release earlier.
2. `whimsy/guestbook-files` has no backup (owner). It is outside Flux: a job copied it, then
   `kn service update guestbook --mount /data=pvc:guestbook-files`.
3. The Samsung NVMe of rbpi is encrypted since 2026-12-30 (v1.146.7), without a spare card:
   - Remove the old volume from `talos/` and add the encrypted `EPHEMERAL`. Run `just talos`.
   - Drain the node. Wipe the old partition: `talosctl wipe disk <partition> --drop-partition`.
     Find it by serial and filesystem UUID.
   - `talosctl reset --system-labels-to-wipe EPHEMERAL --reboot --graceful=false`. The node
     makes `/var` on the new disk. It needs a valid Tailscale key in
     `talos/patches/all/02-tailscale.sops.yaml` (90 days at most) and gets a new tailnet IP.
   - Add the encrypted `UserVolumeConfig` only after that: it takes all the free space.
   - If the node is not ready, `topf` refuses to upgrade. Then use `talosctl upgrade`, with
     `--namespace inmem` when `/var` is slow.
   - A new `/var` on the microSD card is the way back. This is not tested.
4. The Patriot NVMe (`storage-nvme0`) is encrypted with the key server since 2026-12-31. The order:
   remove the volume from `talos/`, `just talos`, check the serial and the filesystem UUID, wipe,
   add the encrypted `UserVolumeConfig`, `just talos`. No restart was necessary.
   Still open: a cold boot without WAN and offline recovery.
5. Both rzbl disks use LUKS2 since 2027-01-02. See the migration below.

After each move, check a fresh backup, a restore, the controller (Flux or Knative) and application access.
Do not retire the rollback copy until all four pass.

### rzbl encryption plan

**2027-01-02 (v1.147.1 to v1.147.5).** Both NVMe volumes opened after a restart.
Talos made and opened the new SATA volume without a restart. Its unlock after a restart is not tested.
The verified copies `*-files-nvme` stay on the NVMe until that test passes: `media-files` has no other second copy.
Then delete these four claims.
The four Postgres restores passed, including the replacement authentik dump `f610aa9f` (242 tables).

rzbl had two disks without encryption. Each disk has room for the data of the other, so the apps stay on rzbl and
no new disk is necessary.

| Disk             | Volume          | Used (GiB) | Size (GiB) | Key        |
| ---------------- | --------------- | ---------- | ---------- | ---------- |
| NVMe 980 PRO     | `/var`          | 56         | 99         | `nodeID`   |
| NVMe 980 PRO     | `storage-nvme0` | 23         | 831        | key server |
| SATA SSD 870 4TB | `storage-ssd0`  | 562        | 3724       | key server |

The NVMe is first: its data is small, and the large files then go only to an encrypted disk.
All 22 claims on rzbl changed from `hostPath` to `local`.

**Gates before step 1**

- `just talos` and the release of the cluster login are done. The key server answers.
- Skipped (owner, 2027-01-01): a cold boot of rbpi opens both data disks. Not tested.
- rzbl has AC and a full battery. The cause of the AC loss on 28 December is unknown. The owner
  skips the change of the plug and the adapter ([Hardware](HARDWARE.md)).
- The last K8up backup of each app has no errors, and one restore of each Postgres dump works.
- `media-files` is not in K8up. The owner accepts that one copy exists during steps 4 and 5 (2027-01-01).

**Steps**

| Step | Action                                                                                           | Apps down                 | Place  |
| ---- | ------------------------------------------------------------------------------------------------ | ------------------------- | ------ |
| 1    | Move the NVMe claims to `local-path-ssd`, one app for each release                               | that app, during its copy | remote |
| 2    | Encrypt the NVMe: `/var` and `storage-nvme0`                                                     | all of rzbl, whims        | home   |
| 3    | Move all claims on the SSD to `local-path-nvme`. The NVMe then holds about 585 of 831 GiB        | that app, during its copy | remote |
| 4    | Encrypt the SSD                                                                                  | file apps                 | home   |
| 5    | Move the files back to `local-path-ssd`. Check photos, files, Time Machine and the media library | that app, during its copy | remote |

- **Names:** the temporary claims of step 1 end in `-ssd`. Step 3 uses the old names again.
- **Order in step 1:** Ollama, media configs and MarimoHub together, then Tailscale relay,
  LiteLLM, Dawarich, Immich, and authentik last. Backups use the relay: do not move it during a backup.
- **Steps 3 to 5:** suspend Flux for each affected app. Stop writers, including Postgres.
  Mount the source read-only. Copy with `rsync -aHAXS --numeric-ids`. Check with
  `rsync -aHAXnc --numeric-ids --delete --out-format='%i'` (dry run). Require exit 0 and no changes.
  Check the PV paths and node before removing old claims. Keep the four file apps down until the
  return copies pass. Exclude temporary claims from K8up.
- **Time Machine, photos and files** change all the time. Stop the app, copy, compare, then start it on the new claim.
- **Free space in step 3:** pause qBittorrent and the *arr apps, so that the NVMe does not fill.

**Traps of step 2:**

- `just talos` waits for Flux, and Flux waits for the apps of a drained node. Apply only the node then, in `talos/`:
  `topf --nodes-filter '^rzbl$' apply`. Run `just talos` after the uncordon.
- A dump can lose its end when the upload is slow, and K8up still reports success (kubernetes/kubernetes#142376).
  The backup commands wait 60 seconds after `pg_dump` for this reason. Check the end of a dump before you depend on it.
- Stop K8up during the work: `flux suspend kustomization backup`, then scale `k8up/k8up-k8up` to 0. Flux does not
  scale it back: do that by hand after the resume.

**Step 2 in detail.** authentik is down during this step: use the kubeconfig on anti.

1. Save `/var/lib/lan-dhcp` and `/var/lib/lan-dns`. Check that DHCP and DNS on rbpi answer.
2. Put a valid Tailscale key in `talos/patches/all/02-tailscale.sops.yaml`. rzbl gets a new tailnet address.
3. In `talos/patches/node/rzbl/04-storage.yaml` remove `storage-nvme0` and add `nodeID` encryption to
   `EPHEMERAL`. Run `just talos`.
4. Check the disk serial and that no claim uses `storage-nvme0`. **The owner approves the wipe by serial.**
5. Drain rzbl. Wipe the data partition. Then reset only `EPHEMERAL` (commands: number 3 in the list above).
   Never use a reset without `--system-labels-to-wipe EPHEMERAL`: it can erase the SSD.
6. Add the encrypted `storage-nvme0` with the key server. Run `just talos`.
7. Restart rzbl once. Check that both volumes open, then uncordon it.

**Step 4** is the order of the Patriot disk (number 4 in the list above), again with approval by serial.

**Way back:** the old copy stays until the checks of the new one pass. After the wipe in step 2 the SSD holds the
app data, and after the wipe in step 4 the NVMe holds the files. K8up is the second copy of everything except
`media-files`, the Ollama models and the state of the Tailscale relay (the relay can log in again).

## 10. Workspace conventions

Use the repository flake and `just` to list its commands. Both infra and omni
provide `fmt`, `test` and `check`. Infra also has `serve`, `build`, `generate`,
`clean`, `release` and `talos`. The names mean the same in every project. Run `just test` in the checkout
you want to check. It includes local edits. Run `just check` before a commit.

## 11. Talos and a rebuild

`talos/` is the declared state of the nodes. `just talos` brings every node to it: Talos
version and image, Kubernetes, machine config. It works one node at a time (rzbl, rbpi,
oci), stops at the first node that is not healthy, and skips nodes that already match. It
needs `talos/talosconfig` (`cd talos; topf talosconfig`) and the tailnet.

### A change

1. Edit `talos/` (or merge a Renovate PR that changes it), `just fmt`, commit, push.
2. `just talos --dry-run`: read the diff.
3. `just talos`. topf shows each diff and asks before it applies it. After a dry-run you
   have read: `just talos --yes` answers every prompt with yes.
4. `just release --patch` (the drift alert compares the nodes with the new fingerprint).

If a node stops the run, fix the cause and run `just talos` again.

### Lessons from Talos 1.15.0 (2026-12-30)

- Read the release notes of the extensions too (`siderolabs/extensions`). The NVIDIA extension
  lost its container runtime in 1.15, and the Talos notes do not say so. The GPU Operator
  replaces it (`kubernetes/infrastructure/gpu/`).
- `topf` 0.7.0 hangs on workers with static pods: it waits for a status that Talos has only on
  control planes. The flake patches it. Check this line at the next `topf` update.
- `talosctl` must have the version of the nodes. The flake pins it until nixpkgs has 1.15.
- The Knative `activator` and `webhook` budgets block the drain (one replica each). Delete these
  two pods; they start on another node.

To go back on one node: `talosctl rollback -n <node-ip>`.

### Rotate the cluster keys

Done on 2026-12-30. First make an etcd snapshot. Rotate one CA at a time, and store each new CA before the next one.

1. Run `talosctl rotate-ca` with `--dry-run=false`, `--with-docs=false`, `--with-examples=false`, `--control-plane-nodes` and
   `--worker-nodes`. Talos API: `--with-pqc --kubernetes=false`. Kubernetes: `--talos=false`. etcd: `--talos=false --kubernetes=false --etcd`.
2. Get the new bundle: `talosctl gen secrets --from-controlplane-config` with the machine config of oci.
   Pipe `certs.os`, `certs.k8s` or `certs.etcd` as JSON to `sops set --value-stdin talos/secrets.sops.yaml`. Delete the clear files.
3. Make `talos/talosconfig` and `kubeconfig` again. The old files do not work any more.
4. After the Kubernetes CA, restart Cilium, then each workload that has its own service account.
5. `topf apply --dry-run` must show no changes. Then `just fmt`, commit, `just talos`, release.

### Back up the Flux key (once, and after every new Flux key)

Flux decrypts with the age key in Secret `sops-age`. Without a copy outside the cluster, a
rebuild needs a new key and a re-key of every `*.sops.yaml`. Keep a copy in git, encrypted
to the owner key only (`.sops.yaml`, rule `recovery/`). Run on anti, from the repo root:

```nu
mkdir recovery
let data = (kubectl -n flux-system get secret sops-age -o json | from json | get data)
{apiVersion: v1, kind: Secret, type: Opaque, metadata: {name: sops-age, namespace: flux-system}, data: $data}
  | to yaml
  | sops --encrypt --filename-override recovery/sops-age.sops.yaml --input-type yaml --output-type yaml /dev/stdin
  | save -f recovery/sops-age.sops.yaml
sops -d recovery/sops-age.sops.yaml | from yaml | get metadata.name   # sops-age
git add recovery/sops-age.sops.yaml; git commit -m "recovery: Flux age key, owner key only"; git push
```

Restore: `sops -d recovery/sops-age.sops.yaml | kubectl apply -f -`.

### Get a node into maintenance mode

- **Talos API still answers:** `cd talos; topf --nodes-filter '^rzbl$' reset --full=false`.
  `--full=false` wipes only STATE and EPHEMERAL; the default wipes the whole install disk.
  On oci this also removes the only etcd member: the cluster is gone, continue with path A.
- **Home node, API dead:** keyboard and screen, reboot, and pick "Reset Talos installation
  and return to maintenance mode" in the boot menu. Or boot Talos media for its schematic.
- **oci, API dead:** OCI console (or `oci` CLI, in the dev shell), instance, Console
  connection: reboot, and pick the same reset entry in the boot menu. If the boot menu does
  not come up: replace the boot volume with the Talos Oracle image for `schematic.oci.yaml`.
  Not tried yet.

oci cannot join the tailnet before it has its machine config, so the first apply goes over
the public IP (path A, step 3). An alternative is to give the instance its rendered machine
config as user data at launch: Talos on Oracle reads it, and oci joins the tailnet at first
boot. Not used: the user data then holds the Talos secrets and the Tailscale key, and every
process on the node can read it from the metadata service.

### A rebuild

Use this after a total loss or when the cluster moves. **Not drilled yet:** the steps
follow from this repo, but nobody has run them end to end.

What must exist outside the cluster:

- This repo on GitHub (the knot runs in the cluster).
- The owner age key (anti). It opens every `*.sops.yaml`, also `talos/secrets.sops.yaml`
  and `recovery/sops-age.sops.yaml`. With the same Talos secrets the cluster keeps its CAs,
  so the kubeconfig and talosconfig stay valid.
- The Tailscale admin console. The API endpoint is oci's tailnet IP `100.73.186.19`: a new
  machine gets a new IP, so set it back (Machines, `...`, "Edit machine IPv4").
- Backups: restic on Garage (repo password in `k8up-secrets`), etcd snapshots in
  `.private/`, and the nightly etcd snapshot inside restic (`etcd-backup` namespace).

**Path A: same disks (move, broken Talos, lost control plane).** etcd comes back, with every
Secret, PV and Flux object, and the PVC data is still on the node disks.

1. Tailscale admin console: remove the old machines `oci`, `rbpi` and `rzbl` (a removed
   machine frees its IP). Check that the node auth key in
   `talos/patches/all/02-tailscale.sops.yaml` is still valid.
2. Get each node into maintenance mode (above).
3. oci has no tailnet yet in maintenance mode, and its security list allows only UDP 41641.
   Open TCP 50000 and 6443 for your own IP for the time of the bootstrap. Point the `oci`
   entry in `topf.yaml` at the public IP (`140.238.213.197`; there is a comment there).
   Do not commit that change.
4. `cd talos; topf apply` (without `--auto-bootstrap`). The nodes install, join the tailnet
   and wait for etcd. Set the new `oci` machine to `100.73.186.19` in the Tailscale console.
5. Restore etcd on oci from the newest snapshot:
   ```nu
   talosctl --talosconfig talos/talosconfig -e 10.20.20.10 -n 10.20.20.10 bootstrap --recover-from=./etcd.snapshot
   ```
6. `just talos --dry-run` must show no changes. Close the security list again and undo the
   `topf.yaml` change.
7. `topf kubeconfig`, then `flux get kustomizations`: Flux runs from the restored state.

**Path B: new hardware or no etcd snapshot.** The cluster starts empty. Data comes from restic.

1. Steps 1 to 4 of path A. If an IP or a disk changes, update `topf.yaml` and the node
   patches first (`talos/patches/node/<node>/`: install disk, NIC, storage, `LinkConfig`).
2. `just talos --bootstrap` (`topf apply --auto-bootstrap`), then
   `cd talos; topf kubeconfig | save -f ../kubeconfig`.
3. Flux:
   ```nu
   flux install
   sops -d recovery/sops-age.sops.yaml | kubectl apply -f -
   sops -d kubernetes/cluster/ghcr-pat.sops.yaml | kubectl apply -f -
   kubectl apply -f kubernetes/flux/source.yaml -f kubernetes/flux/sync.yaml
   ```
   No `recovery/sops-age.sops.yaml`: make a new key (`age-keygen -o flux.agekey`, outside
   the repo), replace the Flux recipient in `.sops.yaml`, `sops updatekeys` every
   `*.sops.yaml`, release, create Secret `sops-age` (key `pq.agekey`) from it, and back it
   up as above.
4. Restore app data with k8up (`k8up.io/v1` Restore per PVC, newest snapshot first:
   authentik, knot, pds, immich). Postgres apps: restore the dump, not the data directory.
5. `just talos --dry-run` must show no changes.
