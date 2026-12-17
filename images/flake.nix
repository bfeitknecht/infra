{
  # Container image for the Tangled knot, built from the Tangled source at one
  # release tag. Upstream has no public image: the knot image on atcr.io needs
  # an ATProto login to pull. CI (.github/workflows/publish-tangled.yaml)
  # pushes it to GHCR.
  # Bump: change the tag in tangled.url, `nix flake lock`, and `version`.
  description = "Tangled knot image";

  inputs = {
    tangled.url = "git+https://tangled.org/tangled.org/core?ref=refs/tags/v1.20.2";
    nixpkgs.follows = "tangled/nixpkgs";
  };

  outputs =
    { tangled, nixpkgs, ... }:
    let
      version = "1.20.2";
      forSystems = nixpkgs.lib.genAttrs [
        "x86_64-linux"
        "aarch64-linux"
      ];
    in
    {
      packages = forSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          t = tangled.packages.${system};
        in
        {
          # knot-server is self-contained (no git binary). Runs as uid 1000
          # like the upstream image; state in /data.
          knot = pkgs.dockerTools.streamLayeredImage {
            name = "knot";
            tag = version;
            contents = [
              pkgs.cacert
              pkgs.dockerTools.fakeNss
            ];
            config = {
              Entrypoint = [ "${t.knot-rs}/bin/knot-server" ];
              Cmd = [
                "--config"
                "/etc/knot/config.toml"
              ];
              User = "1000:1000";
              WorkingDir = "/data";
              Env = [ "SSL_CERT_FILE=${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt" ];
              ExposedPorts = {
                "5555/tcp" = { };
                "2222/tcp" = { };
              };
            };
          };
        }
      );
    };
}
