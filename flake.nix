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
            pkgs.talosctl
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
