import { expect, test } from "bun:test";
import { mkdtempSync, rmSync } from "node:fs";
import { join } from "node:path";

test("pins follow named containers and reject missing or conflicting versions", async () => {
  const cwd = mkdtempSync("/tmp/infra-pins-");
  const server = "kubernetes/applications/immich/server.yaml";
  const crds = "kubernetes/cluster/crds.yaml";
  const check = (error) => {
    const result = Bun.spawnSync(
      ["bash", `${import.meta.dir}/../scripts/pins.sh`],
      { cwd },
    );
    expect(result.exitCode).toBe(error ? 1 : 0);
    if (error) expect(result.stderr.toString()).toContain(error);
  };
  try {
    for (const file of [
      crds,
      "kubernetes/applications/media/jellyfin.yaml",
      "kubernetes/applications/agh/deployment.yaml",
      "kubernetes/applications/dns/resolver.yaml",
      "kubernetes/applications/dns/knot/internal.zone",
      "kubernetes/infrastructure/ingress/traefik/traefik.yaml",
      "kubernetes/infrastructure/monitoring/kube-prometheus-stack.yaml",
      "kubernetes/infrastructure/backup/k8up/k8up.yaml",
      "kubernetes/infrastructure/knative/operator/operator.yaml",
      "talos/patches/worker/01-lan-core.yaml.tpl",
    ])
      await Bun.write(join(cwd, file), await Bun.file(file).text());

    const deployment = Bun.YAML.parse(await Bun.file(server).text()).find(
      (doc) => doc.kind === "Deployment",
    );
    const spec = deployment.spec.template.spec;
    spec.containers.unshift({ name: "sidecar", image: "other:1" });
    const save = () => Bun.write(join(cwd, server), JSON.stringify(deployment));
    await save();
    check();
    const web = spec.initContainers.find(
      (container) => container.name === "web",
    );
    const original = web.image;
    delete web.image;
    await save();
    check("missing image for web");
    web.image = "other:1";
    await save();
    check("match the web image to server");
    web.image = original;
    await save();
    const sources = Bun.YAML.parse(await Bun.file(crds).text());
    sources.find(
      (doc) =>
        doc.kind === "GitRepository" && doc.metadata.name === "traefik-crds",
    ).spec.ref.tag = "v0.0.0";
    await Bun.write(
      join(cwd, crds),
      sources.map((doc) => JSON.stringify(doc)).join("\n---\n"),
    );
    check("set traefik-crds to");
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});
