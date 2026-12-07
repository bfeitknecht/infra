# LAN core: DHCP and DNS as static pods. They start from disk, without the API
# (oci), Cilium or Flux. Not managed by Flux: deploy with topf.
# Pools do not overlap: rbpi 10.10.10.x, rzbl 10.10.11.x (one flat /16).
# Not dhcp-authoritative: a server must not NAK the other server's leases.
# Zone and kresd config mirror kubernetes/applications/dns (just check).
# AGH here is declarative (seeded at each start). The AGH with the UI is .153.
{{- $pool := "10.10.10" }}{{ $if := "end0" }}{{ $ip := "10.10.20.10" }}
{{- if eq .Node.Host "rzbl" }}{{ $pool = "10.10.11" }}{{ $if = "enp2s0" }}{{ $ip = "10.10.20.11" }}{{ end }}
machine:
  # Boot must not wait forever for NTP: kubelet (and LAN DNS) comes up without WAN.
  time:
    bootTimeout: 2m0s
  pods:
    - apiVersion: v1
      kind: Pod
      metadata:
        name: lan-dhcp
        namespace: kube-system
        labels:
          app.kubernetes.io/name: lan-dhcp
      spec:
        hostNetwork: true
        dnsPolicy: Default
        priorityClassName: system-node-critical
        priority: 2000001000
        containers:
          - name: dnsmasq
            image: docker.io/4km3/dnsmasq:2.90-r3
            imagePullPolicy: IfNotPresent
            command:
              - /usr/sbin/dnsmasq
              - --keep-in-foreground
              - --conf-file=/dev/null
              - --user=root
              - --port=0
              - --interface={{ $if }}
              - --bind-dynamic
              - --dhcp-range={{ $pool }}.10,{{ $pool }}.254,255.255.0.0,86400
              - --dhcp-option=option:router,10.10.10.1
              # .153 = AGH with the UI (Cilium LB). Then the static pods.
              - --dhcp-option=option:dns-server,10.10.20.153,10.10.20.11,10.10.20.10
              # The nodes are static (02-network.yaml). These only reserve.
              - --dhcp-host=2c:cf:67:d7:76:a7,10.10.20.10
              - --dhcp-host=90:20:3a:1c:0c:b8,10.10.20.11
              - --dhcp-leasefile=/leases/dnsmasq.leases
              - --log-dhcp
              - --log-facility=-
            securityContext:
              capabilities:
                add: ["NET_ADMIN", "NET_RAW"]
            resources:
              requests:
                cpu: 5m
                memory: 16Mi
              limits:
                memory: 64Mi
            volumeMounts:
              - name: leases
                mountPath: /leases
        volumes:
          - name: leases
            hostPath:
              path: /var/lib/lan-dhcp
    - apiVersion: v1
      kind: Pod
      metadata:
        name: lan-dns
        namespace: kube-system
        labels:
          app.kubernetes.io/name: lan-dns
      spec:
        hostNetwork: true
        dnsPolicy: Default
        priorityClassName: system-node-critical
        priority: 2000001000
        containers:
          - name: agh
            image: docker.io/adguard/adguardhome:v1.0.1
            imagePullPolicy: IfNotPresent
            command:
              - sh
              - -c
              - |
                mkdir -p /data/work && printf '%s' "$CONFIG" > /tmp/agh.yaml
                # The blocklist download needs kresd. Do not wait forever.
                i=0; until nc -z 127.0.0.1 5353 || [ $i -ge 60 ]; do i=$((i+1)); sleep 1; done
                exec /opt/adguardhome/AdGuardHome -c /tmp/agh.yaml -w /data/work --no-check-update
            env:
              - name: CONFIG
                value: |
                  http:
                    address: 127.0.0.1:3053
                  dns:
                    bind_hosts: [{{ $ip }}]
                    port: 53
                    upstream_dns: ["127.0.0.1:5353"]
                    bootstrap_dns: []
                    upstream_mode: load_balance
                    cache_enabled: true
                    cache_size: 4194304
                    cache_optimistic: true
                    enable_dnssec: true
                    refuse_any: true
                    ratelimit: 0
                  querylog:
                    enabled: true
                    file_enabled: false
                    interval: 24h
                    size_memory: 1000
                  statistics:
                    enabled: false
                    interval: 24h
                  filters:
                    - enabled: true
                      url: https://adguardteam.github.io/HostlistsRegistry/assets/filter_1.txt
                      name: AdGuard DNS filter
                      id: 1
                    - enabled: true
                      url: https://adguardteam.github.io/HostlistsRegistry/assets/filter_2.txt
                      name: AdAway Default Blocklist
                      id: 2
                  filtering:
                    blocking_mode: default
                    filtering_enabled: true
                    protection_enabled: true
                    filters_update_interval: 24
                    blocked_response_ttl: 10
                  schema_version: 35
            livenessProbe:
              tcpSocket:
                host: {{ $ip }}
                port: 53
              initialDelaySeconds: 60
              periodSeconds: 30
            resources:
              requests:
                cpu: 10m
                memory: 64Mi
              limits:
                memory: 256Mi
            volumeMounts:
              - name: agh
                mountPath: /data
          - name: kresd
            image: docker.io/cznic/knot-resolver:v6.5.1
            imagePullPolicy: IfNotPresent
            command:
              - sh
              - -c
              - |
                printf '%s' "$CONFIG" > /tmp/kresd.yaml
                exec /usr/bin/knot-resolver -c /tmp/kresd.yaml
            env:
              - name: CONFIG
                value: |
                  workers: 1
                  network:
                    listen:
                      - interface: 127.0.0.1@5353
                  forward:
                    - subtree: internal
                      servers: ["127.0.0.54"]
                      options:
                        authoritative: true
                        dnssec: false
            livenessProbe:
              tcpSocket:
                host: 127.0.0.1
                port: 5353
              initialDelaySeconds: 60
              periodSeconds: 30
            resources:
              requests:
                cpu: 10m
                memory: 128Mi
              limits:
                memory: 384Mi
            volumeMounts:
              - name: kresd-cache
                mountPath: /var/cache/knot-resolver
          - name: knotd
            image: docker.io/cznic/knot:v3.6.2
            imagePullPolicy: IfNotPresent
            command:
              - sh
              - -c
              - |
                printf '%s' "$CONFIG" > /tmp/knot.conf
                printf '%s' "$ZONE" > /tmp/internal.zone
                exec knotd -c /tmp/knot.conf
            env:
              - name: CONFIG
                value: |
                  server:
                      listen: [ "127.0.0.54@53" ]
                  log:
                      - target: stderr
                        any: info
                  zone:
                      - domain: internal
                        file: /tmp/internal.zone
              - name: ZONE
                value: |
                  $ORIGIN internal.
                  $TTL 1h
                  @ IN SOA ns.internal. hostmaster.internal. ( 2026120701 6h 1h 1w 5m )
                  @ IN NS ns.internal.
                  ns IN A 10.10.20.128
                  @ IN A 10.10.20.128
                  * IN A 10.10.20.128
                  router IN A 10.10.10.1
                  ; opencode web UI on devil (Tailscale Serve, tailnet IP; cert is for the ts.net name)
                  opencode IN A 100.115.11.6
            resources:
              requests:
                cpu: 5m
                memory: 32Mi
              limits:
                memory: 128Mi
        volumes:
          - name: agh
            hostPath:
              path: /var/lib/lan-dns
          - name: kresd-cache
            emptyDir:
              medium: Memory
              sizeLimit: 128Mi
