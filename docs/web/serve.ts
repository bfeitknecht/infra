// Local preview: build, serve dist/ on 127.0.0.1, rebuild when a source
// changes, and reload the open page. `bun run serve.ts [port]`.

import { watch } from "node:fs";
import { join, normalize } from "node:path";
import { build, git } from "./build";

const WEB = import.meta.dir;
const INFRA = normalize(join(WEB, "..", ".."));
const DIST = join(WEB, "dist");
const port = Number(process.argv[2] ?? process.env.PORT ?? 4000);

let version = String(Date.now());
const rebuild = () => {
  try {
    build({ reload: true });
    version = String(Date.now());
  } catch (e) {
    console.error("web: build failed:", e);
  }
};
rebuild();

// Sources: the docs tree (without the build output), the top-level Markdown
// files, and the git refs (a commit changes the journey).
let timer: ReturnType<typeof setTimeout> | undefined;
const later = (file: string | null) => {
  if (file && /(^|\/)(dist|node_modules)(\/|$)/.test(file)) return;
  clearTimeout(timer);
  timer = setTimeout(rebuild, 300);
};
watch(join(INFRA, "docs"), { recursive: true }, (_, f) => later(f));
watch(INFRA, (_, f) => (f && f.endsWith(".md") ? later(f) : undefined));
const gitPath = (name: string) =>
  git(
    "infra",
    "rev-parse",
    "--path-format=absolute",
    "--git-path",
    name,
  ).trim();
watch(gitPath("."), (_, f) =>
  f === "HEAD" || f === "ORIG_HEAD" ? later(f) : undefined,
);
watch(gitPath("refs"), { recursive: true }, (_, f) => later(f));

const server = Bun.serve({
  hostname: "127.0.0.1",
  port,
  async fetch(req) {
    const path = decodeURIComponent(new URL(req.url).pathname);
    if (path === "/__build")
      return new Response(version, {
        headers: { "cache-control": "no-store" },
      });
    const name = path === "/" ? "index.html" : path.slice(1);
    const file = normalize(join(DIST, name));
    if (!file.startsWith(DIST + "/"))
      return new Response("not found", { status: 404 });
    const f = Bun.file(file);
    if (await f.exists())
      return new Response(f, { headers: { "cache-control": "no-store" } });
    const html = Bun.file(file + ".html");
    if (await html.exists())
      return new Response(html, { headers: { "cache-control": "no-store" } });
    return new Response("not found", { status: 404 });
  },
});
console.log(
  `web: serving http://${server.hostname}:${server.port} (Ctrl-C stops)`,
);
