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
  kubectl kustomize "$path" >/dev/null
  ((count += 1))
done <"$work/paths"
((count > 0)) || {
  echo "No Kustomizations found" >&2; exit 1
}
echo "Flux artifact: $count Kustomizations build"
