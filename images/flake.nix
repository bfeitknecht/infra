{
  # Container images for the Tangled knot and spindle, built from the Tangled
  # source at one release tag. Upstream has no public image for either: the
  # knot image on atcr.io needs an ATProto login to pull, spindle has none.
  # CI (.github/workflows/publish-tangled.yaml) pushes them to GHCR.
  # Bump: change the tag in tangled.url, `nix flake lock`, and `version`.
  description = "Tangled knot and spindle images";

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
        // nixpkgs.lib.optionalAttrs (system == "x86_64-linux") {
          # spindle with the microVM engine: the tools the upstream NixOS
          # module puts on its PATH, and the NixOS guest image under
          # /images/nixos (SPINDLE_MICROVM_PIPELINES_IMAGE_DIR=/images).
          # Needs a privileged pod: /dev/kvm, /dev/vhost-vsock, /dev/net/tun.
          spindle =
            let
              images = pkgs.runCommand "spindle-images" { } ''
                mkdir -p $out/images
                ln -s ${t.spindle-nixos-image} $out/images/nixos
              '';
            in
            pkgs.dockerTools.streamLayeredImage {
              name = "spindle";
              tag = version;
              contents = [
                images
                pkgs.bashInteractive
                pkgs.coreutils
                pkgs.cacert
                pkgs.dockerTools.fakeNss
                pkgs.dockerTools.usrBinEnv
                pkgs.git
                pkgs.qemu_kvm
                pkgs.nftables
                pkgs.e2fsprogs
                pkgs.slirp4netns
                pkgs.iproute2
                pkgs.util-linux
                pkgs.nix
              ];
              extraCommands = "mkdir -p tmp var/log/spindle && chmod 1777 tmp";
              config = {
                Entrypoint = [ "${t.spindle}/bin/spindle" ];
                WorkingDir = "/var/lib/spindle";
                Env = [
                  "PATH=/bin"
                  "SSL_CERT_FILE=${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt"
                  "SPINDLE_MICROVM_PIPELINES_IMAGE_DIR=/images"
                  "SPINDLE_MICROVM_PIPELINES_DEFAULT_IMAGE=nixos"
                ];
                ExposedPorts."6555/tcp" = { };
              };
            };
        }
      );
    };
}
