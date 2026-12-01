# The commands for this repository.

# List the recipes
default:
    @just --list

# Check: every Flux Kustomization path must build, every CRD tag must match its chart. Reads from disk, no cluster access.
check:
    #!/usr/bin/env sh
    set -eu
    # `kubectl kustomize` decrypts nothing: sops files build with their
    # ciphertext, which is what the OCI artifact carries too.
    # `path:` values sit two spaces in, in the Flux Kustomizations. Only
    # `./kubernetes/...` paths live in this repo (the OCI artifact root).
    # The CRD sources use paths inside their pinned GitRepositories instead.
    # `./kubernetes/cluster` is the Flux root: it holds Kustomization manifests
    # (Flux resources), not a kustomize directory. Flux applies it as a list.
    paths="$(grep -hE '^  path: \./kubernetes/' kubernetes/cluster/*.yaml kubernetes/flux/sync.yaml 2>/dev/null \
      | sed 's/^ *path: //' | grep -v '^\./kubernetes/cluster$' | sort -u)"
    [ -n "$paths" ] || { echo "check: no Kustomization paths found" >&2; exit 1; }
    for p in $paths; do
        printf '==> %s\n' "$p"
        kubectl kustomize "$p" > /dev/null
    done
    echo "all Kustomizations build"

    # A chart (or operator image) and its pinned CRD tag move together
    # (AGENTS.md). Renovate groups them (renovate.json5); this catches a
    # PR that bumps one alone. Columns: CRD GitRepository, tag prefix,
    # the file with the chart version (or image tag).
    crds=kubernetes/cluster/crds.yaml
    bad=0
    while read -r repo prefix file; do
        tag="$(yq "select(.kind == \"GitRepository\" and .metadata.name == \"${repo}\") | .spec.ref.tag" "$crds")"
        case "$file" in
          *operator.yaml) version="v$(grep -o 'operator/cmd/operator:v[0-9.]*' "$file" | head -n1 | sed 's/.*:v//')" ;;
          *) version="$(yq 'select(.kind == "HelmRelease") | .spec.chart.spec.version' "$file")" ;;
        esac
        if [ "$tag" != "${prefix}${version#v}" ] && [ "$tag" != "${prefix}${version}" ]; then
            echo "check: ${repo} is ${tag}, but ${file} has ${version}" >&2
            bad=1
        fi
    done <<'PAIRS'
    traefik-crds v kubernetes/infrastructure/ingress/traefik/traefik.yaml
    prometheus-crds kube-prometheus-stack- kubernetes/infrastructure/monitoring/kube-prometheus-stack.yaml
    k8up-crds k8up- kubernetes/infrastructure/backup/k8up/k8up.yaml
    sshpiper-crds sshpiper- kubernetes/applications/sshmux/sshpiper.yaml
    knative-operator-crds knative-v kubernetes/infrastructure/knative/operator/operator.yaml
    PAIRS
    [ "$bad" = 0 ] || exit 1
    echo "all CRD tags match their charts"

    # The LAN core static pods (topf) mirror the Flux DNS apps: same images, same zone records.
    lan=talos/patches/worker/01-lan-core.yaml.tpl
    for image in $(grep -hoE 'docker.io/(adguard/adguardhome|cznic/knot|cznic/knot-resolver):[^ ]+' kubernetes/applications/agh/deployment.yaml kubernetes/applications/dns/resolver.yaml); do
        grep -qF "$image" "$lan" || { echo "check: ${lan} does not use ${image}" >&2; bad=1; }
    done
    a="$(grep -E '[[:space:]]IN[[:space:]]+A[[:space:]]' kubernetes/applications/dns/knot/internal.zone | awk '{print $1,$4}' | sort)"
    b="$(grep -E '[[:space:]]IN[[:space:]]+A[[:space:]]' "$lan" | awk '{print $1,$4}' | sort)"
    [ "$a" = "$b" ] || { echo "check: the zone in ${lan} differs from internal.zone" >&2; bad=1; }
    [ "$bad" = 0 ] || exit 1
    echo "LAN core matches the DNS apps"

# Format the YAML tree and the justfile. `just fmt --check` only reports. Sops files excluded.
fmt *args:
    #!/usr/bin/env sh
    set -eu
    # `.yamlfmt` (repo root) holds the style and the exclusions. yamlfmt has
    # only single-dash flags, so the recipe owns them and takes just `--check`.
    if ! command -v yamlfmt >/dev/null 2>&1; then
        echo "yamlfmt not found: use the dev shell (direnv allow, or nix develop)" >&2
        exit 1
    fi
    case "{{ args }}" in
      "")
        yamlfmt
        just --fmt
        ;;
      "--check")
        yamlfmt -lint
        just --fmt --check
        ;;
      *)
        echo "fmt: unknown flag {{ args }} (known: --check)" >&2
        exit 1
        ;;
    esac

# Write the fingerprint of talos/ into the node annotation and the drift alert. `--check` only compares.
talos-rev *flags:
    #!/usr/bin/env sh
    set -eu
    out=talos/patches/all/05-revision.yaml
    rule=kubernetes/infrastructure/monitoring/talos-drift.yaml
    rev="$(git ls-files -co --exclude-standard talos | grep -vxF "$out" | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256 | cut -c1-12)"
    case "{{ flags }}" in
      "")
        sed -i.bak -E "s/(talos-rev: )\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$out"
        sed -i.bak -E "s/(annotation_0xbf_ch_talos_rev=)\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$rule"
        rm -f "$out.bak" "$rule.bak"
        echo "talos-rev: ${rev}"
        ;;
      "--check")
        grep -qF "\"${rev}\"" "$out" && grep -qF "\"${rev}\"" "$rule" \
          || { echo "talos-rev: talos/ changed; run 'just talos-rev', commit, then topf apply" >&2; exit 1; }
        ;;
    esac

# Tag vX.Y.Z and push. `--check` validates only. Never commits: tags a clean tree.
release version *flags:
    #!/usr/bin/env sh
    set -eu
    version="{{ version }}"
    tag="v${version}"
    flags="{{ flags }}"

    # The version is not stored in a file: pass X.Y.Z, and no 'v' prefix.
    printf '%s' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' \
      || { echo "release: version '${version}' is not X.Y.Z" >&2; exit 1; }
    ! git rev-parse -q --verify "refs/tags/${tag}" >/dev/null \
      || { echo "release: tag ${tag} exists" >&2; exit 1; }
    [ -z "$(git status --porcelain)" ] \
      || { echo "release: working tree is not clean; commit first" >&2; exit 1; }
    git fetch -q origin
    [ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ] \
      || { echo "release: HEAD differs from upstream; push or pull first" >&2; exit 1; }

    just check
    just talos-rev --check
    just fmt --check
    case "$flags" in *--check*) echo "${tag} is ready"; exit 0 ;; esac

    # A tag publishes the OCI artifact and Flux reconciles it. A broken tag
    # blocks reconcile until the next tag, so everything runs before it exists.
    git tag -a "${tag}" -m "Release ${version}"
    # One push, so a failed tag push cannot leave the branch without its tag.
    git push --atomic origin HEAD "${tag}"
    echo "release: pushed ${tag}; CI publishes ghcr.io/bfeitknecht/infra; Flux reconciles"
