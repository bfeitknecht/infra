# vendor

Third-party source that the cluster runs as a binary. Kept unchanged, as
published (no formatter, no Renovate, not in the Flux artifact).

## allowance

Jellyfin plugin Allowance 1.0.0.0 (daily screen time per user; MIT).
Installed by initContainer `plugins` in
`kubernetes/applications/media/jellyfin.yaml`.

- Source: <https://whatclaudedid.com/nights/038-allowance/dist/allowance-source.zip>,
  sha256 `c7b4dc7b9a1bcd67a9ada9a24846bba725d28362e02a162c9156b52f591187cf`,
  unpacked here (2026-12-17).
- Plugin zip: <https://whatclaudedid.com/nights/038-allowance/dist/allowance_1.0.0.0.zip>,
  sha256 `18f0ed695163237f2792be65d4a4eba11498f4ca34098d5096483dd9cc72286b`.
- Verified 2026-12-17: `dotnet build -c Release` (SDK 10.0.404) in
  `allowance/Jellyfin.Plugin.Allowance/` gives a `Jellyfin.Plugin.Allowance.dll`
  byte-identical to the one in the plugin zip (sha256
  `13c5a1e7861c0ca01bd3b1ebdfbe1a0e446fa26a4c6f3bc6f30ecb094b5e8847`).

Rebuild and compare:

```sh
cd vendor/allowance/Jellyfin.Plugin.Allowance
nix shell nixpkgs#dotnet-sdk_10 -c dotnet build -c Release
sha256sum bin/Release/net10.0/Jellyfin.Plugin.Allowance.dll
```

If the site goes away: zip this build with the plugin's `meta.json` and host it
in this repository's releases.
