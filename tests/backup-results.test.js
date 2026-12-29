import { expect, test } from "bun:test";
import { handle } from "../kubernetes/infrastructure/monitoring/backup-results.js";

const post = (body) =>
  handle(new Request("http://x/", { method: "POST", body }));
const result = (name, Folder, errors) =>
  post(JSON.stringify({ name, backup_metrics: { Folder, errors } }));
const metrics = async () =>
  (await handle(new Request("http://x/metrics"))).text();

test("each volume keeps its own last backup result", async () => {
  await result("media", "/data/sonarr-config", 3);
  await result("media", "/data/radarr-config", 0);
  let text = await metrics();
  expect(text).toContain(
    'k8up_backup_file_errors{namespace="media",folder="/data/sonarr-config"} 3\n',
  );
  expect(text).toContain('folder="/data/radarr-config"} 0\n');
  expect(text).toMatch(
    /result_time_seconds{namespace="media",folder="\/data\/radarr-config"} \d{10}\n/,
  );

  await result("media", "/data/sonarr-config", 0);
  text = await metrics();
  expect(text).toContain('folder="/data/sonarr-config"} 0\n');
  expect(text).not.toContain("} 3\n");
});

test("snapshot lists are accepted and bad results are rejected", async () => {
  const before = await metrics();
  // k8up wants a status that starts with 200.
  expect((await post('{"name":"media","snapshots":[]}')).status).toBe(200);
  expect((await post("no json")).status).toBe(400);
  expect((await result("media", "/data/x", -1)).status).toBe(400);
  expect((await result("media", undefined, 1)).status).toBe(400);
  expect(await metrics()).toBe(before);
  await result("a", 'b"\n', 1);
  expect(await metrics()).toContain('folder="b\\"\\n"} 1\n');
});
