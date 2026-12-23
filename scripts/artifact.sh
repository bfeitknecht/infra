#!/usr/bin/env bash
set -euo pipefail

# Only kubernetes/ belongs in the release. Flux filters binary assets even
# when kustomize needs them. Validate the extracted payload before publication.
work=$(mktemp -d /tmp/infra-artifact.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
stage=${1:-"$work/stage"}
mkdir "$stage"
mkdir "$stage/kubernetes"
flux build artifact --path kubernetes --output "$work/manifests.tgz"
tar -xzf "$work/manifests.tgz" -C "$stage/kubernetes"
diff -qr kubernetes "$stage/kubernetes"

cd "$stage"
# Flux applies the root directory as a list. External CRD sources live elsewhere.
yq -N 'select(.kind == "Kustomization" and .spec.sourceRef.kind == "OCIRepository") | .spec.path' \
  kubernetes/cluster/*.yaml kubernetes/flux/sync.yaml | sort -u >"$work/paths"
count=0
while IFS= read -r path; do
  if [[ $path == */../* || $path == */.. ]]; then
    echo "Flux path outside its subtree: $path" >&2
    exit 1
  fi
  case "$path" in
  ./kubernetes/cluster) continue ;;
  ./kubernetes/*) ;;
  *)
    echo "Unexpected Flux path: $path" >&2; exit 1
    ;;
  esac
  # Test rendered resources. A patch can override the value in the source.
  kubectl kustomize "$path" | yq -N '
    select(.apiVersion == "k8up.io/v1" and .kind == "Schedule" and .spec.backup != null)
    | select(.spec.backup.podSecurityContext.runAsUser != 0)
    | .metadata.name + ": set backup.podSecurityContext.runAsUser to 0"
  ' >>"$work/errors"
  ((count += 1))
done <"$work/paths"
((count > 0)) || {
  echo "No Kustomizations found" >&2; exit 1
}
echo "Flux artifact: $count Kustomizations build"
if [[ -s $work/errors ]]; then
  cat "$work/errors" >&2
  exit 1
fi
