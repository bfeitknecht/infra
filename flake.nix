{
  # After a lock update, compare talosctl and kubectl with talos/topf.yaml.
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
      # Use the same treefmt configuration in the editor, Just and CI.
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
            pkgs.go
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
              pkgs.jq
              pkgs.shellcheck
              pkgs.bun
              pkgs.go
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
        }
      );

      formatter = forAllSystems (system: treefmt (pkgsFor system));
    };
}
