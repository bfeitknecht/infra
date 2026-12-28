import {
  mkdirSync,
  copyFileSync,
  readFileSync,
  rmSync,
  writeFileSync,
  existsSync,
} from "node:fs";
import { dirname, join, normalize, relative } from "node:path";

const WEB = import.meta.dir;
const INFRA = normalize(join(WEB, "..", ".."));
const WORKSPACE = dirname(INFRA);
const DIST = join(WEB, "dist");
const BLOB = "https://github.com/bfeitknecht/infra/blob/main/";

// The journey reads these sibling repositories (missing ones are skipped).
const REPOS = ["infra", "apex", "exhib", "glob", "thyme", "omni"];
const ROLE: Record<string, string> = {
  infra: "Talos cluster, Flux, every app",
  apex: "0xbf.ch: Ratatui site, WASM app, SSH TUI",
  exhib: "gallery.0xbf.ch: Hugo gallery + processor",
  glob: "blog.0xbf.ch: Typst blog",
  thyme: "Typst static-site package (Universe)",
  omni: "nix: machines, home, devil VM",
};

type Page = { slug: string; title: string; group: string; md?: string };

// Nav order, in groups. A page with `md` renders that file; the others are
// pages/*.html. Repo files without a page (README, AGENTS, the deck) link to GitHub.
export const PAGES: Page[] = [
  { slug: "index", title: "Atlas", group: "Docs" },
  {
    slug: "cluster",
    title: "Cluster rules",
    group: "Docs",
    md: "docs/CLUSTER.md",
  },
  {
    slug: "components",
    title: "Components",
    group: "Docs",
    md: "docs/COMPONENTS.md",
  },
  {
    slug: "operations",
    title: "Operations",
    group: "Docs",
    md: "docs/OPERATIONS.md",
  },
  {
    slug: "hardware",
    title: "Hardware",
    group: "Hardware",
    md: "docs/HARDWARE.md",
  },
  { slug: "case", title: "Case", group: "Hardware", md: "docs/CASE.md" },
  { slug: "roadmap", title: "Roadmap", group: "History", md: "ROADMAP.md" },
  { slug: "journey", title: "Journey", group: "History" },
  { slug: "story", title: "Story", group: "History", md: "docs/journey.md" },
];

const read = (p: string) => readFileSync(p, "utf8");

// A CI checkout or linked worktree need not be named "infra".
const repoDir = (repo: string) =>
  repo === "infra" ? INFRA : join(WORKSPACE, repo);

export function git(repo: string, ...args: string[]): string {
  const r = Bun.spawnSync(["git", "-C", repoDir(repo), ...args]);
  return r.stdout.toString();
}

// "a|b|c|d" -> ["a", "b", "c|d"]: the subject may hold "|".
function split3(line: string): [string, string, string] {
  const i = line.indexOf("|");
  const j = line.indexOf("|", i + 1);
  return [line.slice(0, i), line.slice(i + 1, j), line.slice(j + 1)];
}

type Commit = {
  r: string;
  h: string;
  d: string;
  s: string;
  a: number;
  x: number;
  f: number;
};

function collect() {
  const commits: Commit[] = [];
  const tags: { r: string; t: string; d: string; s: string }[] = [];
  const merges: Record<string, number> = {};
  for (const repo of REPOS) {
    if (!existsSync(join(repoDir(repo), ".git"))) continue;
    let cur: Commit | undefined;
    const log = git(
      repo,
      "log",
      "--all",
      "--no-merges",
      "--date=iso-strict",
      "--pretty=format:@@%H|%ad|%s",
      "--numstat",
    );
    for (const line of log.split("\n")) {
      if (line.startsWith("@@")) {
        const [h, d, s] = split3(line.slice(2));
        cur = { r: repo, h: h.slice(0, 8), d, s, a: 0, x: 0, f: 0 };
        commits.push(cur);
      } else if (line.trim() && cur) {
        const parts = line.split("\t");
        if (parts.length === 3) {
          cur.a += /^\d+$/.test(parts[0]!) ? Number(parts[0]) : 0;
          cur.x += /^\d+$/.test(parts[1]!) ? Number(parts[1]) : 0;
          cur.f += 1;
        }
      }
    }
    merges[repo] = git(repo, "log", "--all", "--merges", "--pretty=format:%h")
      .split("\n")
      .filter(Boolean).length;
    const refs = git(
      repo,
      "for-each-ref",
      "--sort=creatordate",
      "--format=%(refname:short)|%(creatordate:iso-strict)|%(contents:subject)",
      "refs/tags",
    );
    for (const t of refs.split("\n").filter(Boolean)) {
      const [name, d, s] = split3(t + "||");
      tags.push({ r: repo, t: name, d, s: s.replace(/\|+$/, "") });
    }
  }
  // Done = distinct items ticked so far (the file gets reorganized, so the
  // count in one version can drop without work being undone).
  const roadmap: { d: string; s: string; done: number; open: number }[] = [];
  const firstDone = new Map<string, string>();
  const versions = git(
    "infra",
    "log",
    "--date=iso-strict",
    "--pretty=format:%H|%ad|%s",
    "--",
    "ROADMAP.md",
  )
    .split("\n")
    .filter(Boolean)
    .reverse();
  for (const v of versions) {
    const [h, d, s] = split3(v);
    const lines = git("infra", "show", `${h}:ROADMAP.md`).split("\n");
    for (const l of lines) {
      if (/^\s*- \[x\]/.test(l)) {
        const key = l
          .replace(/^\s*- \[x\]\s*/, "")
          .trim()
          .replace(/\s+/g, " ");
        if (!firstDone.has(key)) firstDone.set(key, d);
      }
    }
    roadmap.push({
      d,
      s,
      done: firstDone.size,
      open: lines.filter((l) => /^\s*- \[ \]/.test(l)).length,
    });
  }
  commits.sort((p, q) => (p.d < q.d ? -1 : p.d > q.d ? 1 : 0));
  const done = [...firstDone].map(([t, d]) => ({ d, t }));
  return { repos: REPOS, role: ROLE, commits, tags, merges, roadmap, done };
}

const esc = (s: string) =>
  s.replace(
    /[&<>"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!,
  );
const strip = (html: string) =>
  html
    .replace(/<[^>]+>/g, "")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"');

function nav(current: string): string {
  const groups = [...new Set(PAGES.map((p) => p.group))];
  const links = groups
    .map(
      (g) =>
        `<span>${esc(g)}</span>` +
        PAGES.filter((p) => p.group === g)
          .map(
            (p) =>
              `<a href="${p.slug}.html"${p.slug === current ? ' class="on" aria-current="page"' : ""}>${esc(p.title)}</a>`,
          )
          .join(""),
    )
    .join("");
  return `<style>
.site-nav{display:flex;flex-direction:column;background:var(--surface-2);border:1px solid var(--border);border-radius:4px;padding:4px 3px;margin-bottom:10px}
.site-nav span{font:10px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--muted);opacity:.75;padding:6px 8px 2px}
.site-nav span:first-child{padding-top:2px}
.site-nav a{font:12px var(--mono);text-decoration:none;color:var(--muted);padding:3px 8px;border-radius:3px}
.site-nav a:hover{color:var(--fg)}
.site-nav a.on{background:var(--surface);color:var(--fg);box-shadow:inset 2px 0 0 var(--fg)}
</style><nav class="site-nav" aria-label="Pages">${links}</nav>`;
}

// Links between the docs point at the rendered pages; links to other repo
// files point at GitHub.
function rewriteLinks(html: string, mdPath: string): string {
  const pageOf = new Map(PAGES.filter((p) => p.md).map((p) => [p.md!, p.slug]));
  // Images in the repo are copied into dist/ under their repo path.
  html = html.replace(/src="([^"]+)"/g, (whole, src: string) => {
    if (/^([a-z]+:|\/\/)/i.test(src)) return whole;
    const target = normalize(join(dirname(mdPath), src)).replace(/^\.\//, "");
    if (target.startsWith("..") || !existsSync(join(INFRA, target)))
      return whole;
    mkdirSync(dirname(join(DIST, target)), { recursive: true });
    copyFileSync(join(INFRA, target), join(DIST, target));
    return `src="${target}"`;
  });
  return html.replace(/href="([^"]+)"/g, (whole, href: string) => {
    if (/^([a-z]+:|#|\/\/)/i.test(href)) return whole;
    const [path = "", hash] = href.split("#");
    const target = normalize(join(dirname(mdPath), path)).replace(/^\.\//, "");
    if (target.startsWith("..")) return whole;
    if (target === "docs/web" || target === "docs/web/")
      return `href="index.html${hash ? "#" + hash : ""}"`;
    const slug = pageOf.get(target);
    if (slug) return `href="${slug}.html${hash ? "#" + hash : ""}"`;
    return `href="${BLOB}${target}${hash ? "#" + hash : ""}"`;
  });
}

function renderDoc(page: Page, template: string): string {
  const md = read(join(INFRA, page.md!));
  let html = Bun.markdown.html(md, { headings: { ids: true } });
  html = rewriteLinks(html, page.md!);
  const toc = [...html.matchAll(/<h([23]) id="([^"]+)">([\s\S]*?)<\/h\1>/g)]
    .map(
      ([, level, id, text]) =>
        `<a class="h${level}" href="#${id}">${esc(strip(text!))}</a>`,
    )
    .join("");
  return template
    .replace("__TITLE__", esc(page.title))
    .replace("__SOURCE__", esc(page.md!))
    .replace("__TOC__", () => toc)
    .replace("__CONTENT__", () => html);
}

type RoadmapItem = {
  done: boolean;
  group: string;
  date: string;
  html: string;
  text: string;
  owner: boolean;
  need: string;
};

// ROADMAP.md as data for the atlas: every "## " section with checkbox items.
// A line "Word (...):" or a "### Word" heading starts a group in a section.
function roadmap() {
  const md = read(join(INFRA, "ROADMAP.md"));
  const anchors = new Map(
    [
      ...Bun.markdown
        .html(md, { headings: { ids: true } })
        .matchAll(/<h2 id="([^"]+)">([\s\S]*?)<\/h2>/g),
    ].map(([, id, t]) => [strip(t!), id!]),
  );
  const sections: {
    title: string;
    id: string;
    items: RoadmapItem[];
  }[] = [];
  let group = "";
  // An item can wrap: join its indented lines before parsing.
  const lines = md.replace(/^(- \[[ x]\] .+(?:\n {2,}\S.*)+)/gm, (item) =>
    item.replace(/\n +/g, " "),
  );
  for (const line of lines.split("\n")) {
    const head = line.match(/^(##|###) (.+)$/);
    if (head) {
      group = head[1] === "###" ? head[2]!.split(" ")[0]! : "";
      if (head[1] === "##") {
        const title = strip(Bun.markdown.html(head[2]!)).trim();
        sections.push({ title, id: anchors.get(title) ?? "", items: [] });
      }
      continue;
    }
    const lead = line.match(/^(\w+) \([^)]*\):$/);
    if (lead) group = lead[1]!;
    const item = line.match(/^- \[( |x)\] (.+)$/);
    const sec = sections.at(-1);
    if (!item || !sec) continue;
    let src = item[2]!;
    const date = src.match(/^(\d{4}-\d{2}-\d{2}) /)?.[1] ?? "";
    if (date) src = src.slice(date.length + 1);
    const html = rewriteLinks(
      Bun.markdown
        .html(src)
        .trim()
        .replace(/^<p>([\s\S]*)<\/p>$/, "$1"),
      "ROADMAP.md",
    );
    const text = strip(html);
    sec.items.push({
      done: item[1] === "x",
      group,
      date,
      html,
      text,
      owner:
        ["Owner", "Decide"].includes(group) || /^bf:|\bowner\b/i.test(text),
      need: src.match(/\(atlas `([a-z0-9-]+)`\)/)?.[1] ?? "",
    });
  }
  return {
    asof: md.match(/Status as of (\d{4}-\d{2}-\d{2})/)?.[1] ?? "",
    sections: sections.filter((s) => s.items.length),
  };
}

// Facts the atlas must not repeat by hand: the release, the versions in
// talos/topf.yaml, and counts of files in the repository.
function meta() {
  const topf = read(join(INFRA, "talos", "topf.yaml"));
  const files = (glob: string) =>
    git("infra", "ls-files", "--", glob).split("\n").filter(Boolean).length;
  // Release notes: the subjects of the commits since the tag before.
  const tags: [string, string, string][] = [];
  const log = git(
    "infra",
    "log",
    "--first-parent",
    "--date=short",
    "--decorate-refs=refs/tags/v*",
    "--pretty=format:%D|%ad|%s",
  );
  let unreleased = 0;
  for (const line of log.split("\n").filter(Boolean)) {
    const [refs, date, subject] = split3(line);
    const tag = refs.match(/tag: (v[\d.]+)/)?.[1];
    if (tag) tags.push([tag, date, subject]);
    else if (tags.length) tags.at(-1)![2] += ` · ${subject}`;
    else unreleased += 1;
  }
  return {
    // A CI checkout has no tags.
    tag: tags[0]?.[0] ?? "untagged",
    date: git("infra", "log", "-1", "--format=%cs").trim(),
    unreleased,
    talos: topf.match(/^talosVersion: (\S+)/m)![1]!,
    k8s: topf.match(/^kubernetesVersion: (\S+)/m)![1]!,
    backups: files("kubernetes/**/backup-schedule.yaml"),
    // Exclude the root .sops.yaml policy from the encrypted file count.
    secrets: files("*/*.sops.yaml"),
    tags,
  };
}

const RELOAD = `<script>(()=>{let v;setInterval(async()=>{try{const r=await fetch("/__build");const n=await r.text();if(v&&n!==v)location.reload();v=n}catch{}},1000)})()</script>`;

export function build(opts: { reload?: boolean } = {}) {
  const t0 = performance.now();
  rmSync(DIST, { recursive: true, force: true });
  mkdirSync(DIST, { recursive: true });
  // Copies of apex brand/mark.svg and brand/mark-rounded.svg.
  for (const file of ["mark.svg", "favicon.svg"])
    copyFileSync(join(WEB, file), join(DIST, file));
  const pages = new Map<string, string>();
  const finish = (slug: string, html: string) => {
    if (!html.includes("<!-- NAV -->"))
      throw new Error(`${slug}: missing <!-- NAV --> in page template`);
    html = html.replace("<!-- NAV -->", () => nav(slug));
    if (opts.reload) html = html.replace("</body>", () => RELOAD + "</body>");
    pages.set(`${slug}.html`, html);
    writeFileSync(join(DIST, `${slug}.html`), html);
  };
  // "<" escaped: a commit subject must not close the <script>.
  const js = (v: unknown) => JSON.stringify(v).replace(/</g, "\\u003c");
  finish(
    "index",
    read(join(WEB, "pages", "atlas.html"))
      .replace("__ROADMAP__", () => js(roadmap()))
      .replace("__META__", () => js(meta())),
  );
  const data = collect();
  const json = js(data);
  finish(
    "journey",
    read(join(WEB, "pages", "journey.html")).replace("__DATA__", () => json),
  );
  const template = read(join(WEB, "pages", "doc.html"));
  for (const page of PAGES.filter((p) => p.md))
    finish(page.slug, renderDoc(page, template));
  for (const [file, html] of pages) {
    for (const [, target, id] of html.matchAll(
      /<a\b[^>]*\bhref="([\w-]+\.html)(?:#([\w-]+))?"/g,
    )) {
      const page = pages.get(target!);
      if (!page || (id && !page.includes(`id="${id}"`)))
        throw new Error(
          `${file}: broken link to ${target}${id ? `#${id}` : ""}`,
        );
    }
  }
  const ms = Math.round(performance.now() - t0);
  console.log(
    `web: ${PAGES.length} pages in ${relative(process.cwd(), DIST) || "."} (${data.commits.length} commits, ${data.tags.length} tags, ${data.roadmap.length} roadmap versions) in ${ms} ms`,
  );
}

if (import.meta.main) build();
