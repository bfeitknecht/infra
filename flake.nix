{
  # The tools to work on infra: `direnv allow` (or `nix develop`) in the
  # repository. talosctl and kubectl must match the cluster (talos/topf.yaml
  # talosVersion, kubernetesVersion); flake.lock pins them, so check both
  # after `nix flake update`.
  description = "infra: cluster tools";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      forAllSystems = nixpkgs.lib.genAttrs [
        "aarch64-darwin"
        "aarch64-linux"
        "x86_64-linux"
      ];
      pkgsFor = system: nixpkgs.legacyPackages.${system};
      # One formatter per file type (treefmt.toml). `nix fmt`, `just fmt`, CI
      # and Zed's format on save all run this, so the output is the same.
      treefmt =
        pkgs:
        pkgs.writeShellApplication {
          name = "treefmt";
          runtimeInputs = [
            pkgs.yamlfmt
            pkgs.nixfmt
            pkgs.prettier
            pkgs.ruff
            pkgs.stylua
            pkgs.shfmt
            pkgs.just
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
          version = "0.6.2";

          src = pkgs.fetchFromGitHub {
            owner = "postfinance";
            repo = "topf";
            tag = "v${finalAttrs.version}";
            hash = "sha256-frUyZtpA0iyFwHxlN5SqZ0WFfU4sMalmdkHtulg+B3I=";
          };

          vendorHash = "sha256-VLZLPM1/a1Lf5ggk4pwB/AL+Drrdfmm3f9DYjvpBKcA=";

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
    in
    {
      packages = forAllSystems (system: {
        topf = topf (pkgsFor system);
      });

      devShells = forAllSystems (
        system:
        let
          pkgs = pkgsFor system;
        in
        {
          ci = pkgs.mkShellNoCC {
            packages = [
              (treefmt pkgs)
              pkgs.kubectl
              pkgs.fluxcd
              pkgs.just
              pkgs.yq-go
              pkgs.shellcheck
              pkgs.bun
            ];
          };
          default = pkgs.mkShellNoCC {
            inputsFrom = [ self.devShells.${system}.ci ];
            packages = [
              self.packages.${system}.topf
              pkgs.talosctl
              pkgs.kubernetes-helm
              pkgs.kn
              pkgs.cilium-cli
              # secrets
              pkgs.sops
              pkgs.age
              # the justfile, CI checks
              pkgs.yamlfmt
              pkgs.jq
              # backups (k8up's restic repository), the oci control plane
              pkgs.restic
              pkgs.oci-cli
              # scripts: Python with uv (`uv run`), formatted by ruff
              pkgs.python3
              pkgs.uv
            ];
          };
        }
      );

      formatter = forAllSystems (system: treefmt (pkgsFor system));
    };
}
