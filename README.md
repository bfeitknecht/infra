# infra

One Kubernetes cluster on three machines. This repository declares it: Talos
Linux for the nodes, Flux for the cluster state.

| Node   | Machine                            | Place               | Job                               |
| ------ | ---------------------------------- | ------------------- | --------------------------------- |
| `oci`  | Ampere A1, 2 OCPU, 12 GB           | Oracle Cloud Zurich | control plane, Flux               |
| `rbpi` | Raspberry Pi 5, 16 GB              | home                | edge, DNS, small apps, monitoring |
| `rzbl` | Razer Blade 15, 16 GB, GTX 1660 Ti | home                | GPU, bulk storage, databases      |

## Topology

```mermaid
flowchart LR
  net((Internet)) -->|80 443 22 2222| router[Zyxel router]
  tail((Tailnet)) -.-> rbpi
  router --> rbpi

  subgraph home[Home 10.10.0.0/16]
    subgraph rbpi[rbpi]
      edge[Traefik, sshmux]
      agh[AGH .153]
      res[kresd, knotd]
      small[knot, pds, atuin, apex, exhib, stalwart, marimo]
      mon[Prometheus, Grafana, Gatus]
    end
    subgraph rzbl[rzbl]
      gpu[jellyfin, ollama, immich]
      data[authentik, dawarich, copyparty, litellm, marimohub]
      media[arr, qbittorrent, navidrome]
    end
    lan[lan-dhcp, lan-dns on both nodes]
  end

  subgraph cloud[Oracle Cloud 10.20.20.0/24]
    oci[oci: API, etcd, Flux]
  end

  rbpi <-->|VXLAN over WireGuard| oci
  rzbl <-->|VXLAN over WireGuard| oci
  rbpi <-->|LAN| rzbl
  rzbl -->|restic| nas[(Off-site NAS)]
  rbpi -->|restic| nas
```

## Delivery

A tag is the only way to change the cluster. The cluster does not read git.

```mermaid
flowchart LR
  edit[Commit] --> tag[Tag vX.Y.Z] --> ci[GitHub Actions] --> art[(OCI artifact on GHCR)] --> flux[Flux] --> k8s[Cluster]
  ren[Renovate] -->|pull request| edit
  keel[Keel] -->|latest digest| k8s
  topf[just talos] -->|version, machine config| nodes[Talos nodes]
```

```nu
just check          # format check, lint, Flux artifact test and docs build
just test           # test the working tree locally
just fmt            # format every file (treefmt.toml)
just serve          # preview the docs at http://127.0.0.1:8080
just release --patch --check  # verify a clean checkout at origin/main
just release --patch          # tag the next version: --patch, --minor or --major
```

| Tier | Image     | Deploy                                             |
| ---- | --------- | -------------------------------------------------- |
| 1    | pinned    | tag this repository                                |
| 2    | `:latest` | Keel follows the digest (apex, glob, vault, exhib) |
| 3    | any       | `kn` in namespace `whimsy`, not in this repository |

Talos machine config does not go through Flux. `topf` applies it from `talos/`.
The alert `TalosConfigDrift` reports a node that did not get the last change.

## DNS on the LAN

```mermaid
flowchart LR
  dhcp[lan-dhcp] -.->|lease and DNS order| client[LAN client]
  client -->|1| agh[AGH .153] --> kresd[kresd] --> root((DNS root))
  kresd -->|internal.| knotd[knotd]
  client -->|2| b[lan-dns rzbl .11]
  client -->|3| c[lan-dns rbpi .10]
```

`lan-dhcp` and `lan-dns` are Talos static pods. They start without the API.
Each `lan-dns` holds its own AGH, kresd and knotd.

## Layout

```text
talos/                     machine config: topf.yaml, schematics, patches
kubernetes/flux/           OCIRepository and root Kustomization
kubernetes/cluster/        CRD sources, infrastructure, applications
kubernetes/infrastructure/ storage, network, ingress, monitoring, backup, gpu
kubernetes/applications/   one directory = one namespace
renovate/                  shared Renovate preset
docs/                      documentation
```

## Addresses

`10.<location>.<zone>.<host>`. Location 10 is home, 20 is Oracle Cloud. Zone 10
is infrastructure, zone 20 is the nodes. Load balancer addresses are in
`10.10.20.128/25`: the last octet is `100 + (port mod 100)`.

| Name                   | Certificate                         |
| ---------------------- | ----------------------------------- |
| `0xbf.ch`, `*.0xbf.ch` | Let's Encrypt, DNS-01               |
| `*.internal`           | internal CA, limited to `.internal` |

## Backups

k8up (restic) writes to an off-site NAS each night: atuin, authentik, copyparty,
dawarich, etcd, exhib, immich, knot, litellm, marimo, marimohub, media configs,
pds, samba and stalwart. The media library and guestbook have no scheduled backup.
Guestbook keeps its SQLite database on rbpi `storage-nvme1` (encrypted) even when Knative scales to zero.
Restores of the PDS, etcd and Stalwart passed on 2026-12-29. The others are not tested.

## Secrets

SOPS with age. Files match `*.sops.yaml`. Flux decrypts them in the cluster.

## Documentation

| File                                             | Content                              |
| ------------------------------------------------ | ------------------------------------ |
| [AGENTS.md](AGENTS.md)                           | start here before a change           |
| [docs/CLUSTER.md](docs/CLUSTER.md)               | cluster rules and failure notes      |
| [docs/COMPONENTS.md](docs/COMPONENTS.md)         | notes per component                  |
| [docs/OPERATIONS.md](docs/OPERATIONS.md)         | owner runbook and daily use          |
| [docs/HARDWARE.md](docs/HARDWARE.md)             | machines, parts, datasheets          |
| [docs/CASE.md](docs/CASE.md)                     | rbpi case: design and build          |
| [docs/journey.md](docs/journey.md)               | the story so far                     |
| [docs/web](docs/web) (`just serve`)              | docs site: atlas, journey, every doc |
| [docs/presentation](docs/presentation/README.md) | slide deck                           |
| [ROADMAP.md](ROADMAP.md)                         | open work                            |

## License

[MIT](LICENSE).
