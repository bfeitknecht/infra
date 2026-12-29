# infra

Flux deploys Talos cluster manifests from a tagged OCI artifact. GitHub is
`origin`. Push only to GitHub. The knot is a mirror.

## Before editing

- Read the affected entry in [Components](docs/COMPONENTS.md). Update it in
  the same commit. Find sections with `rg -n '^##' docs/COMPONENTS.md`.
- For cluster work, read the relevant [rules and traps](docs/CLUSTER.md):
  naming, workload placement, dependencies, secrets and conventions.
  For incidents use its debugging playbook and [Operations](docs/OPERATIONS.md).
- Write short active sentences. Give the owner Nushell commands.

## Boundaries

- Never run a live `kubectl apply`. Only server dry-runs are allowed.
  Do not tag, release, switch a host or change live data without approval.
- Never read secrets, print rendered configs or decrypt existing SOPS files.
  Follow the Secrets section of `docs/CLUSTER.md` for new random values.
- Edit `talos/` separately. `just fmt` updates the fingerprint. The owner
  runs `just talos` before a release. Never use bare `topf apply`.
- Keep CRDs separate from their consumers. Update chart and CRD pins together.
  Use Gateway API. Protect internal routes with the shared allowlist.
- Backups run as root. Never rotate the restic password or knot master key.

## Finish

- `just fmt` then `just check` (format, lint, Flux payload and docs).
  `bash scripts/artifact.sh` checks the payload alone. `just serve` previews the docs.
- For `kubernetes/cluster/` changes, also run the server dry-run on the
  changed files. Report any missing access.
- Add each completed task to `DONE` in `docs/web/pages/atlas.html`, newest
  first. For cluster changes update its service, node, task and secret data.
- `just release --patch` (or `--minor`, `--major`) deploys to the cluster. Run
  `release` and `talos` only after explicit approval.
  Verify the applied Flux revision and the affected user path afterwards.
