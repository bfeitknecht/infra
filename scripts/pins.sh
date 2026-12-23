#!/usr/bin/env bash
set -euo pipefail

fail() {
  echo "pins: $*" >&2
  exit 1
}

apps=kubernetes/applications
platform=kubernetes/infrastructure
crds=kubernetes/cluster/crds.yaml

image() {
  NAME=$2 yq -Ne 'select(.kind == "Deployment") | .spec.template.spec |
    .'"${3:-containers}"'[] | select(.name == strenv(NAME)) | .image | select(length > 0)' "$1" ||
    fail "$1: missing image for $2"
}

web() {
  local init server
  init=$(image "$1" web initContainers)
  server=$(image "$1" "$2")
  [[ $init == "$server" ]] || fail "$1: match the web image to $2 ($server)"
}

web "$apps/immich/server.yaml" server
web "$apps/media/jellyfin.yaml" jellyfin

pin() {
  local tag version
  tag=$(REPO=$1 yq -Ne 'select(.kind == "GitRepository" and .metadata.name == strenv(REPO)) | .spec.ref.tag' "$crds") ||
    fail "$crds: missing $1 tag"
  if [[ $1 == knative-operator-crds ]]; then
    version=$(image "$3" knative-operator)
    version=${version##*:}
  else
    version=$(yq -Ne 'select(.kind == "HelmRelease") | .spec.chart.spec.version' "$3") ||
      fail "$3: missing chart version"
  fi
  [[ -n $version && $tag == "$2${version#v}" ]] || fail "$crds: set $1 to $2${version#v} to match $3"
}

pin traefik-crds v "$platform/ingress/traefik/traefik.yaml"
pin prometheus-crds kube-prometheus-stack- "$platform/monitoring/kube-prometheus-stack.yaml"
pin k8up-crds k8up- "$platform/backup/k8up/k8up.yaml"
pin knative-operator-crds knative-v "$platform/knative/operator/operator.yaml"

# This is a topf template. Compare literal pins without rendering machine configs.
lan=talos/patches/worker/01-lan-core.yaml.tpl
for name in agh kresd knotd; do
  file=$apps/dns/resolver.yaml
  if [[ $name == agh ]]; then file=$apps/agh/deployment.yaml; fi
  expected=$(image "$file" "$name")
  awk -v img="$expected" '$1 == "image:" && $2 == img {found=1} END {exit !found}' "$lan" ||
    fail "$lan: match $name to $expected from $file"
done

records() {
  awk '$2 == "IN" && $3 == "A" {print $1,$4}' "$1" | LC_ALL=C sort
}
zone=$apps/dns/knot/internal.zone
expected=$(records "$zone")
actual=$(records "$lan")
[[ -n $expected && $actual == "$expected" ]] || fail "$lan: match A records in $zone"
