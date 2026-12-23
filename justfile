# List commands.
default:
    @just --list

# Run the same gates as CI. No cluster access.
check: (fmt "--check") lint test build

# Check scripts and documentation types.
lint: _deps
    shellcheck scripts/*.sh
    cd docs/web && bun run typecheck

# Check pins, the Flux payload and regressions. On devil, --agent tests HEAD in a VM.
[arg("agent", long, value="yes")]
test agent="no":
    @just {{ if agent == "yes" { "_agent" } else { "_local" } }}

_local: _pins artifact
    bun test tests

_agent:
    @bash scripts/agent.sh

_pins:
    bash scripts/pins.sh

# Build all Kustomizations from the local Flux archive.
artifact:
    bash scripts/artifact.sh

# Format every file (treefmt.toml) and update the talos/ fingerprint. `just fmt --check` only reports.
fmt *flags:
    @treefmt {{ if flags == "--check" { "--ci" } else { flags } }}
    @just fingerprint {{ if flags == "--check" { "--check" } else { "" } }}

# The fingerprint of talos/ goes into the node annotation (topf apply sets it)
# and into the TalosConfigDrift alert, so Prometheus sees a node that missed
# an apply without Talos credentials in the cluster. `just fmt` runs it.
[private]
fingerprint *flags:
    #!/usr/bin/env sh
    set -eu
    out=talos/patches/all/05-revision.yaml
    rule=kubernetes/infrastructure/monitoring/talos-drift.yaml
    rev="$(git ls-files -co --exclude-standard talos | grep -vxF "$out" | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-12)"
    if grep -qF "\"${rev}\"" "$out" && grep -qF "\"${rev}\"" "$rule"; then exit 0; fi
    case "{{ flags }}" in
      --check)
        echo "fingerprint: talos/ changed; run 'just fmt', commit, then 'just talos'" >&2
        exit 1
        ;;
    esac
    sed -i.bak -E "s/(talos-rev: )\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$out"
    sed -i.bak -E "s/(annotation_0xbf_ch_talos_rev=)\"[0-9a-f]{12}\"/\\1\"${rev}\"/" "$rule"
    rm -f "$out.bak" "$rule.bak"
    echo "fingerprint: ${rev}: commit, then 'just talos'"

# Bring every node to talos/: Talos version and image, Kubernetes version, machine config. One node at a time, rzbl, rbpi, oci; stops at the first error or unhealthy node. Run it again at any time: a node that matches is skipped. `--dry-run` only shows the changes. `--yes` answers every topf [y/n] prompt with yes. `--bootstrap` sets up a new cluster from nodes in maintenance mode (docs/OPERATIONS.md, section 11).
talos *flags:
    #!/usr/bin/env sh
    set -eu
    cd talos
    dry=""
    bootstrap=""
    for flag in {{ flags }}; do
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

_deps:
    @cd docs/web && bun install --frozen-lockfile --silent

# Build the documentation in docs/web/dist.
build: _deps
    cd docs/web && bun run build

# Preview the docs on localhost and reload on change.
serve port="4000": _deps
    cd docs/web && bun run serve {{ quote(port) }}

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
    case "$flags" in *--check*) echo "${tag} is ready"; exit 0 ;; esac

    # A tag publishes the OCI artifact and Flux reconciles it. A broken tag
    # blocks reconcile until the next tag, so everything runs before it exists.
    git tag -a "${tag}" -m "Release ${version}"
    # One push, so a failed tag push cannot leave the branch without its tag.
    git push --atomic origin HEAD "${tag}"
    echo "release: pushed ${tag}; CI publishes ghcr.io/bfeitknecht/infra; Flux reconciles"

# rbpi case CAD tool (hardware/rbpi/cad): stages, exports, drawings, renders. `just case --help`
case *args:
    cd hardware/rbpi/cad && uv run rbpi-case {{ args }}
