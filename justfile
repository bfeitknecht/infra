# The commands for this repository.

# List the commands
default:
    @just --list

# Serve the docs with live reload on http://127.0.0.1:8080
[arg("port", long)]
serve port="8080": _deps
    cd docs/web && bun run serve {{ quote(port) }}

# Build the documentation in docs/web/dist.
build: _deps
    cd docs/web && bun run build

# Remake files that git keeps: --cad (exports, drawings and renders of the rbpi case; docs/CASE.md has the single steps)
[arg("cad", long, value="yes")]
generate cad="":
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ -z "{{ cad }}" ]]; then echo "generate: choose --cad"; fi
    if [[ -n "{{ cad }}" ]]; then
        cd hardware/rbpi/cad && uv run rbpi-case build
    fi

# Format every file (treefmt.toml) and update the talos/ fingerprint. --check only reports.
[arg("check", long, value="--ci")]
fmt check="":
    treefmt {{ check }}
    @just _fingerprint {{ if check == "" { "" } else { "--check" } }}

# Check pins, the Flux payload and regressions.
test: _pins _artifact _firmware
    bun test tests
    cd images/kms && go vet ./... && go test ./...

# Build the ESP32 key server core for this computer and compare it with images/kms.
_firmware:
    #!/usr/bin/env bash
    set -euo pipefail
    out="$(mktemp -d)"
    trap 'rm -rf "${out}"' EXIT
    read -ra flags <<< "$(pkg-config --cflags --libs libnghttp2 mbedtls mbedx509 mbedcrypto)"
    cc -std=c11 -g -Wall -Wextra -Werror -Wno-deprecated-declarations -fsanitize=address,undefined \
      firmware/kms/main/kms.c firmware/kms/test/host.c -o "${out}/host" "${flags[@]}"
    cd images/kms && KMS_FIRMWARE="${out}/host" go test -count=1 -timeout 90s -run TestFirmware ./...

# Everything CI runs: format, lint, tests, build. No cluster access.
check: (fmt "--ci") _lint test build

# Remove build output
clean:
    rm -rf docs/web/dist

# Tag the next version and push. This deploys to the live cluster. --check only validates.
[arg("check", long, value="yes")]
[arg("major", long, value="major")]
[arg("minor", long, value="minor")]
[arg("patch", long, value="patch")]
[group("on request")]
release major="" minor="" patch="" check="":
    #!/usr/bin/env bash
    set -euo pipefail
    # The tags on origin count. '~' sorts a pre-release before its version.
    current="$(git ls-remote --tags --refs origin 'v[0-9]*' | sed 's|.*/v||; s|-|~|' | sort -V | tail -n 1 | tr '~' '-')"
    version="$(just _next "${current:-0.0.0}" "{{ major + minor + patch }}" "")"
    tag="v${version}"
    stop() { echo "release: $1" >&2; exit 1; }
    git fetch -q origin
    head="$(git rev-parse HEAD)"
    [[ -z "$(git status --porcelain)" ]] || stop "the working tree is not clean; commit first"
    [[ "${head}" == "$(git rev-parse origin/main)" ]] || stop "HEAD differs from origin/main; push or pull first"
    just check
    [[ -z "$(git status --porcelain)" && "${head}" == "$(git rev-parse HEAD)" ]] || stop "the checkout changed during the checks"
    if [[ -n "{{ check }}" ]]; then echo "release: ${tag} is ready"; exit; fi
    git tag -a --cleanup=whitespace "${tag}" "${head}" -m "Release ${version}"
    git push origin "refs/tags/${tag}"
    echo "release: pushed ${tag}; CI publishes the Flux artifact and Flux deploys it"

# Update nodes one at a time. Use --dry-run to preview. See docs/OPERATIONS.md section 11 for --bootstrap and --yes.
[group("on request")]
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

_deps:
    @cd docs/web && bun install --frozen-lockfile --silent

# Check scripts and documentation types.
_lint: _deps
    shellcheck scripts/*.sh
    cd docs/web && bun run typecheck

_pins:
    bash scripts/pins.sh

# Build all Kustomizations from the local Flux archive.
_artifact:
    bash scripts/artifact.sh

# Compare the node annotation with the expected fingerprint without Talos credentials.
[positional-arguments]
_fingerprint *flags:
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

# Print the version after `current`. A level ends a pre-release: 0.3.0-rc.1, minor, gives 0.3.0.
[positional-arguments]
_next current level pre="":
    #!/usr/bin/env bash
    set -euo pipefail
    [[ "$1" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)(-([a-z]+)\.([0-9]+))?$ ]] || { echo "version '$1' is not X.Y.Z or X.Y.Z-name.N" >&2; exit 1; }
    major="${BASH_REMATCH[1]}" minor="${BASH_REMATCH[2]}" patch="${BASH_REMATCH[3]}" name="${BASH_REMATCH[5]}" number="${BASH_REMATCH[6]}"
    [[ "$3" =~ ^[a-z]*$ ]] || { echo "--pre takes a name such as rc, alpha or preview" >&2; exit 1; }
    end=""
    if [[ -n "$name" && -z "$3" ]]; then end=yes; fi
    case "$2" in
        major) if [[ -z "$end" || "$minor.$patch" != 0.0 ]]; then major=$((major + 1)); fi; minor=0 patch=0 ;;
        minor) if [[ -z "$end" || "$patch" != 0 ]]; then minor=$((minor + 1)); fi; patch=0 ;;
        patch) if [[ -z "$end" ]]; then patch=$((patch + 1)); fi ;;
        "") [[ -n "$name" && -n "$3" ]] || { echo "choose one: --major, --minor or --patch" >&2; exit 1; } ;;
        *) echo "choose only one: --major, --minor or --patch" >&2; exit 1 ;;
    esac
    if [[ -z "$3" ]]; then echo "$major.$minor.$patch"
    elif [[ -z "$2" && "$name" == "$3" ]]; then echo "$major.$minor.$patch-$3.$((number + 1))"
    else echo "$major.$minor.$patch-$3.1"; fi
