import { expect, test } from "bun:test";

const allowlist = { ipAllowList: { sourceRange: ["10.10.0.0/16"] } };
const middleware = {
  apiVersion: "traefik.io/v1alpha1",
  kind: "Middleware",
  metadata: { namespace: "app", name: "internal-allowlist" },
  spec: allowlist,
};
const cert = {
  kind: "Certificate",
  metadata: { namespace: "ingress" },
  spec: { secretName: "internal-hosts-tls", dnsNames: ["app.internal"] },
};
const rule = {
  filters: [
    {
      type: "ExtensionRef",
      extensionRef: {
        group: "traefik.io",
        kind: "Middleware",
        name: "internal-allowlist",
      },
    },
  ],
};

function errors(...resources) {
  const result = Bun.spawnSync(
    [
      "jq",
      "-rs",
      "--argjson",
      "allowlist",
      JSON.stringify(allowlist),
      "-f",
      "scripts/policy.jq",
    ],
    { stdin: Buffer.from(resources.map((r) => JSON.stringify(r)).join("\n")) },
  );
  expect(result.exitCode).toBe(0);
  return result.stdout.toString();
}

test("each internal rule needs its namespace's shared filter and a certificate", () => {
  const route = {
    kind: "HTTPRoute",
    metadata: { namespace: "app", name: "web" },
    spec: { hostnames: ["app.internal"], rules: [rule, rule] },
  };
  expect(errors(route, middleware, cert)).toBe("");
  expect(errors(route, middleware)).toContain("internal-hosts certificate");
  const wrong = structuredClone(middleware);
  wrong.metadata.namespace = "elsewhere";
  expect(errors(route, wrong, cert)).toContain("this namespace");
  wrong.metadata.namespace = "app";
  wrong.spec.ipAllowList.sourceRange = ["0.0.0.0/0"];
  expect(errors(route, wrong, cert)).toContain("shared internal-allowlist");
  route.spec.rules[1] = {};
  expect(errors(route, middleware, cert)).toContain("every rule");
  route.spec.hostnames = ["public.example"];
  expect(errors(route)).toBe("");
  route.spec.parentRefs = [{ sectionName: "websecure-internal" }];
  expect(errors(route)).toContain("every rule");
});

test("backup jobs must explicitly request numeric UID zero", () => {
  for (const uid of [undefined, "0", 1000, 0]) {
    const result = errors({
      kind: "Schedule",
      apiVersion: "k8up.io/v1",
      metadata: { namespace: "app", name: "nightly" },
      spec: { backup: { podSecurityContext: { runAsUser: uid } } },
    });
    if (uid === 0) expect(result).toBe("");
    else expect(result).toContain("app/nightly: set backup");
  }
});
