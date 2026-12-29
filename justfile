# The commands for this repository.

# List the recipes
default:
    @just --list

_deps:
    @cd docs/web && bun install --frozen-lockfile --silent

# Serve the docs with live reload on http://127.0.0.1:8080
[arg("port", long)]
serve port="8080": _deps
    cd docs/web && bun run serve {{ quote(port) }}

# Build the documentation in docs/web/dist.
build: _deps
    cd docs/web && bun run build

# Format every file (treefmt.toml) and update the talos/ fingerprint. `just fmt --check` only reports.
fmt *flags:
    treefmt {{ if flags == "--check" { "--ci" } else { flags } }}
    @just fingerprint {{ if flags == "--check" { "--check" } else { "" } }}

# Check scripts and documentation types.
lint: _deps
    shellcheck scripts/*.sh
    cd docs/web && bun run typecheck

# Check pins, the Flux payload and regressions.
test: _pins artifact
    bun test tests
    cd images/kms && go vet ./... && go test ./...

# Everything CI runs: format check, lint, tests, build. No cluster access.
check: (fmt "--check") lint test build

# Tag vX.Y.Z and push. `--check` validates only. Never commits: tags a clean tree.
[arg("version", pattern='[0-9]+\.[0-9]+\.[0-9]+')]
[arg("check", long, value="yes")]
release version check="no":
    #!/usr/bin/env sh
    set -eu
    tag=v{{ version }}
    check={{ check }}
    rev=$(git rev-parse HEAD)
    [ -z "$(git status --porcelain)" ] \
      || { echo "release: working tree is not clean; commit first" >&2; exit 1; }
    git fetch -q origin
    if git show-ref --verify --quiet "refs/tags/$tag"; then
      echo "release: tag $tag exists" >&2; exit 1
    fi
    [ "$rev" = "$(git rev-parse origin/main)" ] \
      || { echo "release: HEAD differs from origin/main" >&2; exit 1; }

    just check
    [ "$rev" = "$(git rev-parse HEAD)" ] && [ -z "$(git status --porcelain)" ] \
      || { echo "release: checkout changed during checks" >&2; exit 1; }
    if [ "$check" = yes ]; then echo "${tag} is ready"; exit 0; fi

    # A release tag triggers publication and Flux reconciliation.
    git tag -a "$tag" "$rev" -m "Release {{ version }}"
    git push origin "refs/tags/$tag"
    echo "release: pushed ${tag}; CI publishes ghcr.io/bfeitknecht/infra; Flux reconciles"

_pins:
    bash scripts/pins.sh

# Build all Kustomizations from the local Flux archive.
artifact:
    bash scripts/artifact.sh

# Compare the node annotation with the expected fingerprint without Talos credentials.
[positional-arguments]
[private]
fingerprint *flags:
    #!/usr/bin/env sh
    set -eu
    out=talos/patches/all/05-revision.yaml
    rule=kubernetes/infrastructure/monitoring/talos-drift.yaml
    rev="$(git ls-files -co --exclude-standard talos | grep -vxF "$out" | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-12)"
    if grep -qF "\"${rev}\"" "$out" && grep -qF "\"${rev}\"" "$rule"; then exit 0; fi
    case "${1:-}" in
      --check)
        echo "fingerprint: talos/ changed; run 'just fmt', commit, then 'just talos'" >&2
        exit 1
        ;;
    esac
    sed -i.bak -E "s/(talos-rev: )\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$out"
    sed -i.bak -E "s/(annotation_0xbf_ch_talos_rev=)\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$rule"
    rm -f "$out.bak" "$rule.bak"
    echo "fingerprint: ${rev}: commit, then 'just talos'"

# Update nodes one at a time. Use --dry-run to preview. See docs/OPERATIONS.md section 11 for --bootstrap and --yes.
[positional-arguments]
talos *flags:
    #!/usr/bin/env sh
    set -eu
    cd talos
    dry=""
    bootstrap=""
    for flag do
        case "$flag" in
          --dry-run) dry=--dry-run ;;
          --bootstrap) bootstrap=1 ;;
          # topf asks [y/n] before each change; --yes answers them all
          --yes) export TOPF_CONFIRM=false ;;
          *) echo "talos: flags are --dry-run, --bootstrap, --yes" >&2; exit 1 ;;
        esac
    done
    if [ -n "$bootstrap" ]; then
        [ -z "$dry" ] || { echo "talos: --bootstrap has no --dry-run" >&2; exit 1; }
        topf apply --auto-bootstrap
        exit 0
    fi

    # rbpi is the always-on edge: a bad change stops on rzbl first. The
    # control plane goes last.
    order="rzbl rbpi oci"
    [ "$(printf '%s\n' $order | sort)" = "$(yq '.nodes[].host' topf.yaml | sort)" ] \
      || { echo "talos: the order '${order}' does not list the nodes in topf.yaml" >&2; exit 1; }

    # A dry run exits 2 when it finds a change: that is no error here.
    run() {
        "$@" && return 0 || rc=$?
        [ -n "$dry" ] && [ "$rc" = 2 ] && return 0
        echo "talos: stopped: '$*' failed (exit ${rc})" >&2
        exit "$rc"
    }

    # 1. Talos version and image (schematic), with drain. A new schematic must
    # be in the Image Factory before the node pulls it. The Knative PDBs allow
    # no eviction: delete those pods instead.
    for node in $order; do
        echo "==> ${node}: Talos"
        run env TOPF_DELETE_IF_EVICTION_FAILS=true \
            topf --nodes-filter "^${node}\$" --submit-to-factory upgrade $dry
    done

    # 2. Kubernetes, before the machine config: `topf apply` would set the
    # new version without the skew checks of `upgrade-k8s` (control plane
    # first, then the kubelets). No change if the cluster is at the version.
    k8s="$(yq '.kubernetesVersion' topf.yaml)"
    echo "==> Kubernetes ${k8s}"
    run talosctl --talosconfig talosconfig -e 10.20.20.10 -n 10.20.20.10 \
        upgrade-k8s --to "$k8s" $dry
    # upgrade-k8s re-applies the Talos manifests and can reset the fields
    # that placement owns (CoreDNS Corefile with the internal: block, CoreDNS
    # replicas). Put them back now, not at the next interval.
    [ -n "$dry" ] || run flux reconcile kustomization placement --with-source

    # 3. Machine config. topf waits until the static pods run their new
    # manifests (LAN core on the workers) and the node stays ready.
    for node in $order; do
        echo "==> ${node}: config"
        run topf --nodes-filter "^${node}\$" apply --stabilization-duration=60s $dry
    done
    [ -n "$dry" ] || echo "talos: all nodes match talos/"

# rbpi case CAD tool (hardware/rbpi/cad): stages, exports, drawings, renders. `just case --help`
[positional-arguments]
case *args:
    cd hardware/rbpi/cad && uv run rbpi-case "$@"
