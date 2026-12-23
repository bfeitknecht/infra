#!/usr/bin/env bash
set -euo pipefail

work=$(mktemp -d /tmp/infra-test.XXXXXXXX)
trap 'rm -f "$work"/{source.tar,output}; rmdir "$work"' EXIT
rev=$(git rev-parse HEAD)
worker=$(nix build --no-link --print-out-paths "$HOME/Projects/omni#agent")/bin/agent
# Include only the unrendered LAN template. Never archive the Talos checkout.
git archive --format=tar "$rev" kubernetes justfile scripts/{artifact.sh,pins.sh,policy.jq} tests \
  talos/patches/worker/01-lan-core.yaml.tpl >"$work/source.tar"
status=0
SECONDS=0
"$worker" --archive "$work/source.tar" just test >"$work/output" || status=$?
# Only output is guest-controlled. The host records identity, time and status.
jq -Rs --arg revision "$rev" --arg worker "$worker" --argjson seconds "$SECONDS" \
  --argjson status "$status" \
  '{task: "infra: just test", $revision, $worker, $seconds, $status, output: .}' "$work/output"
exit "$status"
