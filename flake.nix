{
  # The tools for this repository: `nix develop`, or direnv (`.envrc`).
  # After a lock update, compare talosctl and kubectl with talos/topf.yaml.
  description = "infra: cluster tools";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    { nixpkgs, ... }:
    let
      systems = [
        "aarch64-darwin"
        "aarch64-linux"
        "x86_64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      # One formatter per file type (treefmt.toml). `nix fmt`, `just fmt`, CI
      # and Zed's format on save all run this, so the output is the same.
      treefmt =
        pkgs:
        pkgs.writeShellApplication {
          name = "treefmt";
          runtimeInputs = [
            pkgs.nixfmt
            pkgs.prettier
            pkgs.taplo
            pkgs.just
            pkgs.go
            pkgs.ruff
            pkgs.shfmt
            pkgs.stylua
            pkgs.yamlfmt
          ];
          text = ''exec ${pkgs.lib.getExe pkgs.treefmt} "$@"'';
        };
      # topf (Talos orchestrator by PostFinance) is not in nixpkgs: built from
      # the release tag. Bump: version, then the two hashes (build once with
      # lib.fakeHash to get each).
      topf =
        pkgs:
        pkgs.buildGoModule (finalAttrs: {
          pname = "topf";
          version = "0.7.0";

          src = pkgs.fetchFromGitHub {
            owner = "postfinance";
            repo = "topf";
            tag = "v${finalAttrs.version}";
            hash = "sha256-m5g0W6ESPaw8ehFeO4Bm3RRB+cVlpa3IExI93U5JpqQ=";
          };

          vendorHash = "sha256-JK1QvB1gZuQ4wfgEnt94i9DiKgr5j47CDzCdS2/95vY=";

          # 0.7.0 waits for the StaticPodStatus of static pods, but Talos has it only on
          # control planes: `just talos` hung on rzbl and rbpi (lan-dns, lan-dhcp).
          postPatch = ''
            substituteInPlace internal/topf/staticpods.go \
              --replace-fail 'pending = append(pending, manifest.Name+": not started")' ""
          '';

          subPackages = [ "cmd/topf" ];
          env.CGO_ENABLED = 0;
          ldflags = [
            "-s"
            "-w"
            "-X main.version=${finalAttrs.version}"
          ];

          meta = {
            description = "Talos orchestrator by PostFinance";
            homepage = "https://github.com/postfinance/topf";
            license = pkgs.lib.licenses.mit;
            mainProgram = "topf";
          };
        });
      # The official binary: nixpkgs has 1.14.8, which refuses nodes with Talos 1.15.
      # Remove when the nixpkgs pin has 1.15 (pkgs.talosctl).
      talosctl =
        pkgs:
        pkgs.runCommand "talosctl-1.15.0" {
          src = pkgs.fetchurl {
            url = "https://github.com/siderolabs/talos/releases/download/v1.15.0/talosctl-${pkgs.go.GOOS}-${pkgs.go.GOARCH}";
            sha256 =
              {
                aarch64-darwin = "09128abdc02211ad46ff4061fddb35e677f899b01cb4d27eb88029a0a9fe88e6";
                aarch64-linux = "039f7b831dabb96a7811d9e7330a974e9cbf16d6e6f81406a54b1a47ec146399";
                x86_64-linux = "609de34d0484df86edd70c75b6718e5de7260f11ca7b55cd68bc629d8fccd8da";
              }
              .${pkgs.stdenv.hostPlatform.system};
          };
        } "install -Dm755 $src $out/bin/talosctl";
      # What `just check` needs. CI uses only this shell.
      ci =
        pkgs:
        pkgs.mkShellNoCC {
          packages = [
            (treefmt pkgs)
            pkgs.just
            pkgs.bun
            pkgs.fluxcd
            pkgs.go
            pkgs.jq
            pkgs.kubectl
            pkgs.shellcheck
            pkgs.yq-go
            # the host test of firmware/kms
            pkgs.stdenv.cc
            pkgs.pkg-config
            pkgs.mbedtls
            pkgs.nghttp2
          ];
        };
    in
    {
      packages = forAllSystems (pkgs: {
        topf = topf pkgs;
      });
      devShells = forAllSystems (pkgs: {
        ci = ci pkgs;
        default = pkgs.mkShellNoCC {
          inputsFrom = [ (ci pkgs) ];
          packages = [
            (topf pkgs)
            (talosctl pkgs)
            pkgs.kubernetes-helm
            pkgs.kn
            pkgs.cilium-cli
            # secrets
            pkgs.sops
            pkgs.age
            # backups (k8up's restic repository), the oci control plane
            pkgs.restic
            # Remove when the nixpkgs pin includes the 2026-12-28 oci-cli fix.
            (pkgs.oci-cli.overridePythonAttrs (old: {
              pythonRelaxDeps = old.pythonRelaxDeps ++ [ "python-dateutil" ];
            }))
            # scripts: Python with uv (`uv run`), formatted by ruff
            pkgs.python3
            pkgs.uv
            # rbpi case assembly sheets
            pkgs.typst
          ];
        };
      });
      formatter = forAllSystems treefmt;
    };
}
