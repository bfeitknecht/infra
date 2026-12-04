#!/usr/bin/env python3
"""Build docs/web/journey.html: the history of the GENESIS workspace.

Reads git from the sibling repos (infra, apex, exhib, glob, thyme, omni) and
every version of infra's ROADMAP.md, and writes one self-contained HTML page
(no build step, no network). Run from anywhere:

    python3 scripts/journey.py

Pass --reuse-data to re-render the template using the DATA payload already
embedded in docs/web/journey.html (useful in shallow clones without sibling
repositories).
"""

import json
import os
import re
import subprocess
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
INFRA = os.path.dirname(HERE)
ROOT = os.path.dirname(INFRA)
OUT = os.path.join(INFRA, "docs", "web", "journey.html")
REPOS = ["infra", "apex", "exhib", "glob", "thyme", "omni"]
ROLE = {
    "infra": "Talos cluster, Flux, every app",
    "apex": "0xbf.ch: Ratatui site, WASM app, SSH TUI",
    "exhib": "gallery.0xbf.ch: Hugo gallery + processor",
    "glob": "blog.0xbf.ch: Typst blog",
    "thyme": "Typst static-site package (Universe)",
    "omni": "nix: machines, home, devil VM",
}


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", os.path.join(ROOT, repo), *args], capture_output=True, text=True
    ).stdout


def collect():
    commits, tags, merges = [], [], {}
    for repo in REPOS:
        if not os.path.isdir(os.path.join(ROOT, repo, ".git")):
            continue
        log = git(
            repo,
            "log",
            "--all",
            "--no-merges",
            "--date=iso-strict",
            "--pretty=format:@@%H|%ad|%s",
            "--numstat",
        )
        cur = None
        for line in log.splitlines():
            if line.startswith("@@"):
                h, d, s = line[2:].split("|", 2)
                cur = {"r": repo, "h": h[:8], "d": d, "s": s, "a": 0, "x": 0, "f": 0}
                commits.append(cur)
            elif line.strip() and cur:
                parts = line.split("\t")
                if len(parts) == 3:
                    cur["a"] += int(parts[0]) if parts[0].isdigit() else 0
                    cur["x"] += int(parts[1]) if parts[1].isdigit() else 0
                    cur["f"] += 1
        merges[repo] = len(
            git(repo, "log", "--all", "--merges", "--pretty=format:%h").splitlines()
        )
        for t in git(
            repo,
            "for-each-ref",
            "--sort=creatordate",
            "--format=%(refname:short)|%(creatordate:iso-strict)|%(contents:subject)",
            "refs/tags",
        ).splitlines():
            if t:
                name, d, s = (t.split("|", 2) + ["", ""])[:3]
                tags.append({"r": repo, "t": name, "d": d, "s": s})
    # Every version of the roadmap: open and done counts, and when each done
    # item first appeared.
    roadmap, first_done = [], OrderedDict()
    for line in reversed(
        git(
            "infra",
            "log",
            "--date=iso-strict",
            "--pretty=format:%H|%ad|%s",
            "--",
            "ROADMAP.md",
        ).splitlines()
    ):
        h, d, s = line.split("|", 2)
        body = git("infra", "show", f"{h}:ROADMAP.md")
        done = [
            re.sub(r"^\s*- \[x\]\s*", "", l).strip()
            for l in body.splitlines()
            if re.match(r"^\s*- \[x\]", l)
        ]
        todo = [l for l in body.splitlines() if re.match(r"^\s*- \[ \]", l)]
        for item in done:
            key = re.sub(r"\s+", " ", item)
            first_done.setdefault(key, d)
        # Done = distinct items ticked so far (the file gets reorganized, so the
        # count in one version can drop without work being undone).
        roadmap.append({"d": d, "s": s, "done": len(first_done), "open": len(todo)})
    done_items = [{"d": d, "t": t} for t, d in first_done.items()]
    commits.sort(key=lambda c: c["d"])
    return {
        "repos": REPOS,
        "role": ROLE,
        "commits": commits,
        "tags": tags,
        "merges": merges,
        "roadmap": roadmap,
        "done": done_items,
    }


def load_existing_data():
    with open(OUT, "r", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"const DATA = (\{.*?\});\n", html)
    if not m:
        raise RuntimeError(f"Could not locate embedded DATA JSON in {OUT}")
    return json.loads(m.group(1))


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>0xbf infra — GENESIS Journey</title>
<style>
/* 0xbf palette: one grey scale (apex brand/palette.json). Monospace, flat. */
:root {
  color-scheme: light;
  --bg: #f2f2f2;
  --sidebar: #eaeaea;
  --surface: #f7f7f7;
  --surface-2: #e4e4e4;
  --surface-3: #d6d6d6;
  --border: #d4d4d4;
  --border-strong: #a8a8a8;
  --grid: #e0e0e0;
  --fg: #181818;
  --fg-2: #303030;
  --muted: #5b5b5b;
  --dim: #8a8a8a;
  --accent: #181818;
  --accent-hover: #303030;
  --accent-soft: rgba(24, 24, 24, 0.07);
  --accent-border: rgba(24, 24, 24, 0.4);
  --live: #181818;
  --live-bg: rgba(24, 24, 24, 0.08);
  --prep: #5b5b5b;
  --prep-bg: rgba(24, 24, 24, 0.05);
  --broken: #f2f2f2;
  --broken-bg: #181818;
  --off: #8a8a8a;
  --off-bg: transparent;
  --public: #181818;
  --public-bg: rgba(24, 24, 24, 0.1);
  --internal: #404040;
  --internal-bg: rgba(24, 24, 24, 0.06);
  --lan: #5b5b5b;
  --lan-bg: rgba(24, 24, 24, 0.04);
  --cluster: #8a8a8a;
  --cluster-bg: transparent;
  --tailnet: #404040;
  --s1: #181818;
  --s2: #3c3c3c;
  --s3: #5b5b5b;
  --s4: #7a7a7a;
  --s5: #9a9a9a;
  --s6: #bababa;
  --q1: #e4e4e4;
  --q2: #c4c4c4;
  --q3: #a0a0a0;
  --q4: #787878;
  --q5: #4c4c4c;
  --q6: #181818;
  --shadow-sm: none;
  --shadow-md: 0 0 0 1px var(--border-strong);
  --shadow-lg: 0 0 0 1px var(--border-strong);
  --r: 4px;
  --r-sm: 3px;
  --mono: ui-monospace, "JetBrains Mono", "SF Mono", Menlo, Consolas, monospace;
  --serif: var(--mono);
  --sans: var(--mono);
}
@media (prefers-color-scheme: dark) {
:root:not([data-theme="light"]) {
  color-scheme: dark;
  --bg: #0f0f0f;
  --sidebar: #141414;
  --surface: #181818;
  --surface-2: #262626;
  --surface-3: #303030;
  --border: #2a2a2a;
  --border-strong: #4a4a4a;
  --grid: #222222;
  --fg: #eeeeee;
  --fg-2: #cfcfcf;
  --muted: #9e9e9e;
  --dim: #6a6a6a;
  --accent: #eeeeee;
  --accent-hover: #ffffff;
  --accent-soft: rgba(238, 238, 238, 0.08);
  --accent-border: rgba(238, 238, 238, 0.4);
  --live: #eeeeee;
  --live-bg: rgba(238, 238, 238, 0.1);
  --prep: #9e9e9e;
  --prep-bg: rgba(238, 238, 238, 0.05);
  --broken: #0f0f0f;
  --broken-bg: #eeeeee;
  --off: #6a6a6a;
  --off-bg: transparent;
  --public: #eeeeee;
  --public-bg: rgba(238, 238, 238, 0.12);
  --internal: #c4c4c4;
  --internal-bg: rgba(238, 238, 238, 0.07);
  --lan: #9e9e9e;
  --lan-bg: rgba(238, 238, 238, 0.04);
  --cluster: #6a6a6a;
  --cluster-bg: transparent;
  --tailnet: #c4c4c4;
  --s1: #eeeeee;
  --s2: #c8c8c8;
  --s3: #a2a2a2;
  --s4: #7e7e7e;
  --s5: #5e5e5e;
  --s6: #444444;
  --q1: #262626;
  --q2: #3c3c3c;
  --q3: #5a5a5a;
  --q4: #808080;
  --q5: #b0b0b0;
  --q6: #eeeeee;
}
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0f0f0f;
  --sidebar: #141414;
  --surface: #181818;
  --surface-2: #262626;
  --surface-3: #303030;
  --border: #2a2a2a;
  --border-strong: #4a4a4a;
  --grid: #222222;
  --fg: #eeeeee;
  --fg-2: #cfcfcf;
  --muted: #9e9e9e;
  --dim: #6a6a6a;
  --accent: #eeeeee;
  --accent-hover: #ffffff;
  --accent-soft: rgba(238, 238, 238, 0.08);
  --accent-border: rgba(238, 238, 238, 0.4);
  --live: #eeeeee;
  --live-bg: rgba(238, 238, 238, 0.1);
  --prep: #9e9e9e;
  --prep-bg: rgba(238, 238, 238, 0.05);
  --broken: #0f0f0f;
  --broken-bg: #eeeeee;
  --off: #6a6a6a;
  --off-bg: transparent;
  --public: #eeeeee;
  --public-bg: rgba(238, 238, 238, 0.12);
  --internal: #c4c4c4;
  --internal-bg: rgba(238, 238, 238, 0.07);
  --lan: #9e9e9e;
  --lan-bg: rgba(238, 238, 238, 0.04);
  --cluster: #6a6a6a;
  --cluster-bg: transparent;
  --tailnet: #c4c4c4;
  --s1: #eeeeee;
  --s2: #c8c8c8;
  --s3: #a2a2a2;
  --s4: #7e7e7e;
  --s5: #5e5e5e;
  --s6: #444444;
  --q1: #262626;
  --q2: #3c3c3c;
  --q3: #5a5a5a;
  --q4: #808080;
  --q5: #b0b0b0;
  --q6: #eeeeee;
}


* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
html, body { margin: 0; min-height: 100%; }
body {
  background: var(--bg);
  color: var(--fg);
  font: 14px/1.55 var(--sans);
  -webkit-font-smoothing: antialiased;
  display: grid;
  grid-template-columns: 264px 1fr;
  min-height: 100vh;
}

/* ---------- Sidebar ---------- */
aside.sidebar {
  background: var(--sidebar);
  border-right: 1px solid var(--border);
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 18px 14px 16px;
  overflow-y: auto;
  z-index: 15;
}
.brand { display: flex; align-items: center; gap: 10px; padding: 4px 6px 14px; }
.brand-mark {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  display: grid;
  place-items: center;
  flex-shrink: 0;
  color: var(--accent);
}
.brand-title { font-family: var(--serif); font-size: 18px; font-weight: 500; letter-spacing: -0.02em; line-height: 1.1; }
.brand-sub { font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 2px; }

.mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 3px;
  margin-bottom: 10px;
}
.mode-switch a {
  text-align: center;
  text-decoration: none;
  font-size: 12.5px;
  font-weight: 500;
  padding: 5px 8px;
  border-radius: 6px;
  color: var(--muted);
  transition: background 0.14s, color 0.14s;
}
.mode-switch a:hover { color: var(--fg); }
.mode-switch a.current {
  background: var(--surface);
  color: var(--fg);
  box-shadow: var(--shadow-sm);
}

.cmd-trigger {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 7px 10px;
  border-radius: var(--r-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  font: inherit;
  font-size: 12.5px;
  cursor: pointer;
  margin-bottom: 14px;
  transition: border-color 0.14s, color 0.14s;
}
.cmd-trigger:hover { border-color: var(--border-strong); color: var(--fg); }
.kbd {
  font-family: var(--mono);
  font-size: 10.5px;
  padding: 1px 5px;
  border-radius: 5px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--muted);
}

.nav-group { margin-bottom: 12px; }
.nav-group-label {
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--dim);
  padding: 4px 10px 5px;
}
.nav-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6.5px 10px;
  border-radius: var(--r-sm);
  color: var(--fg-2);
  text-decoration: none;
  font-size: 13.5px;
  cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.nav-link:hover { background: var(--surface-2); color: var(--fg); }
.nav-link.active { background: var(--accent-soft); color: var(--accent); font-weight: 550; }
.nav-link .badge {
  font-family: var(--mono);
  font-size: 11px;
  padding: 0 7px;
  border-radius: 99px;
  background: var(--surface-2);
  color: var(--muted);
}
.nav-link.active .badge { background: var(--accent); color: var(--bg); }

.side-foot {
  margin-top: auto;
  padding-top: 14px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.side-meta { font-family: var(--mono); font-size: 11px; color: var(--dim); padding: 0 4px; }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: var(--surface);
  color: var(--fg-2);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 6px 10px;
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  text-decoration: none;
  transition: border-color 0.14s, background 0.14s, color 0.14s;
}
.btn:hover { border-color: var(--border-strong); background: var(--surface-2); color: var(--fg); }
.btn.primary { background: var(--accent); border-color: var(--accent); color: var(--bg); }
.btn.primary:hover { background: var(--accent-hover); border-color: var(--accent-hover); }
.btn[aria-pressed="true"], .btn.active { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }

.mobile-bar {
  display: none;
  position: sticky;
  top: 0;
  z-index: 14;
  background: var(--sidebar);
  border-bottom: 1px solid var(--border);
  padding: 10px 16px;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

/* ---------- Main Canvas ---------- */
main {
  padding: 34px 42px 92px;
  max-width: 1320px;
  width: 100%;
  min-width: 0;
  margin: 0 auto;
}
.block { scroll-margin-top: 24px; margin-bottom: 44px; }

.page-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px 20px;
  margin-bottom: 22px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border);
}
h1 {
  font-family: var(--serif);
  font-size: 34px;
  font-weight: 500;
  letter-spacing: -0.025em;
  margin: 0 0 6px;
  line-height: 1.12;
}
h2 {
  font-family: var(--serif);
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.02em;
  margin: 0 0 6px;
  line-height: 1.2;
}
h3 {
  font-family: var(--serif);
  font-size: 18px;
  font-weight: 500;
  margin: 0 0 8px;
}
.lead { color: var(--muted); margin: 0 0 14px; max-width: 74ch; font-size: 14.5px; }
.small { font-size: 12px; color: var(--muted); }
.mono, code { font-family: var(--mono); font-size: 12px; }
code {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 5px;
  padding: 0.5px 5px;
  color: var(--fg);
}
a.link { color: var(--accent); text-decoration: none; }
a.link:hover { text-decoration: underline; }

/* ---------- Cards & KPIs ---------- */
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)); gap: 12px; }
.tile {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--r);
  padding: 15px 17px;
  box-shadow: var(--shadow-sm);
}
.tile .n { font-family: var(--serif); font-size: 28px; font-weight: 500; line-height: 1.1; font-variant-numeric: tabular-nums; margin-bottom: 4px; }
.tile .l { font-size: 12.5px; font-weight: 550; color: var(--fg); }
.tile .s { font-size: 11.5px; color: var(--muted); margin-top: 2px; }

.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--r);
  padding: 18px 20px;
  box-shadow: var(--shadow-sm);
  position: relative;
}
.card.flush { padding: 0; overflow: hidden; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start; }

/* ---------- Chips, Pills & Tags ---------- */
.chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.chip {
  cursor: pointer;
  user-select: none;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  border-radius: 99px;
  padding: 4px 11px;
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  transition: border-color 0.12s, background 0.12s, color 0.12s;
}
.chip:hover { border-color: var(--border-strong); color: var(--fg); }
.chip.on { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
.tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--mono);
  font-size: 11.5px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--fg-2);
  border-radius: 6px;
  padding: 2px 7px;
}
.tag.accent { background: var(--accent-soft); border-color: var(--accent-border); color: var(--accent); }
.tag.live { background: var(--live-bg); border-color: transparent; color: var(--live); }
.sw { width: 10px; height: 10px; border-radius: 3px; display: inline-block; vertical-align: middle; flex-shrink: 0; }

/* ---------- Story Chapters ---------- */
.chapter-shell { display: grid; grid-template-columns: 300px 1fr; gap: 16px; align-items: start; }
.chapter-rail {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 520px;
  overflow-y: auto;
  padding-right: 4px;
}
.ch-btn {
  text-align: left;
  width: 100%;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 9px 12px;
  cursor: pointer;
  font: inherit;
  color: var(--fg);
  display: flex;
  align-items: baseline;
  gap: 9px;
  transition: border-color 0.12s, background 0.12s;
}
.ch-btn:hover { border-color: var(--border-strong); background: var(--surface-2); }
.ch-btn.on { border-color: var(--accent); background: var(--accent-soft); }
.ch-num { font-family: var(--mono); font-size: 11px; color: var(--accent); font-weight: 650; flex-shrink: 0; }
.ch-meta { min-width: 0; }
.ch-title { font-weight: 600; font-size: 13px; line-height: 1.25; }
.ch-date { font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 2px; }
.chapter-detail { min-height: 360px; display: flex; flex-direction: column; gap: 14px; }
.chapter-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.ch-kpi { background: var(--bg); border: 1px solid var(--border); border-radius: var(--r-sm); padding: 9px 12px; }
.ch-kpi .v { font-family: var(--serif); font-size: 20px; font-weight: 500; }
.ch-kpi .k { font-size: 11.5px; color: var(--muted); }
.chapter-bullets { margin: 0; padding-left: 18px; color: var(--fg-2); line-height: 1.6; font-size: 13.5px; }
.chapter-nav { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: auto; padding-top: 12px; border-top: 1px solid var(--border); flex-wrap: wrap; }

/* ---------- War Stories ---------- */
.story-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 14px; }
.story { display: flex; flex-direction: column; gap: 8px; }
.story-symptom { font-size: 12.5px; color: var(--muted); }
.story-fix {
  background: var(--surface-2);
  border-left: 3px solid var(--accent);
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 12.5px;
  color: var(--fg-2);
  margin-top: auto;
}

/* ---------- Charts & Controls ---------- */
.toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
.input, select.input {
  background: var(--surface);
  color: var(--fg);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 6px 10px;
  font: inherit;
  font-size: 12.5px;
  outline: none;
}
.input:focus { border-color: var(--accent); }
.legend { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 12.5px; color: var(--muted); margin: 4px 0 12px; }
.legend button { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; padding: 2px 6px; border-radius: 6px; transition: opacity 0.12s, background 0.12s; }
.legend button:hover { background: var(--surface-2); color: var(--fg); }
.legend button[aria-pressed="false"] { opacity: 0.34; }
svg text { fill: var(--muted); font-size: 11px; font-family: var(--sans); }
.chart-click { cursor: pointer; }

/* ---------- Tooltip ---------- */
.tip {
  position: fixed;
  pointer-events: none;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: 10px;
  padding: 9px 12px;
  font-size: 12.5px;
  box-shadow: var(--shadow-md);
  display: none;
  z-index: 50;
  max-width: 360px;
}
.tip b { font-variant-numeric: tabular-nums; }

/* ---------- Tables & Timelines ---------- */
.table-wrap { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r); overflow-x: auto; box-shadow: var(--shadow-sm); }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
th {
  color: var(--muted);
  font-weight: 600;
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  background: var(--surface-2);
  white-space: nowrap;
}
th.sort { cursor: pointer; user-select: none; }
th.sort:hover { color: var(--fg); }
th.sort.on { color: var(--accent); }
tr:last-child td { border-bottom: 0; }
tbody tr:hover { background: var(--surface-2); }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }

.log { max-height: 520px; overflow: auto; }
.tl { border-left: 2px solid var(--border); margin-left: 8px; padding-left: 18px; }
.tl .ev { position: relative; margin: 0 0 12px; }
.tl .ev::before {
  content: "";
  position: absolute;
  left: -24px;
  top: 5px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--surface);
  border: 2px solid var(--accent);
}
.tl .d { color: var(--dim); font-family: var(--mono); font-size: 11.5px; margin-bottom: 2px; }

/* ---------- Command Palette ---------- */
.palette-wrap {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(3px);
  display: none;
  align-items: flex-start;
  justify-content: center;
  padding-top: min(14vh, 110px);
  z-index: 40;
}
.palette-wrap.open { display: flex; }
.palette {
  width: min(600px, 92vw);
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: 14px;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}
.palette-head { display: flex; align-items: center; gap: 10px; padding: 13px 16px; border-bottom: 1px solid var(--border); }
.palette-head input { flex: 1; border: 0; background: transparent; color: var(--fg); font: 15px var(--sans); outline: none; }
.palette-list { max-height: 55vh; overflow-y: auto; padding: 6px; }
.pal-item { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 12px; border-radius: var(--r-sm); cursor: pointer; }
.pal-item:hover, .pal-item.sel { background: var(--accent-soft); }
.pal-title { font-weight: 550; font-size: 13.5px; }
.pal-sub { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pal-kind { font-family: var(--mono); font-size: 10.5px; color: var(--muted); background: var(--surface-2); border: 1px solid var(--border); border-radius: 5px; padding: 1px 6px; flex-shrink: 0; }

.hidden { display: none !important; }

@media (max-width: 1020px) {
  body { grid-template-columns: 1fr; }
  .mobile-bar { display: flex; }
  aside.sidebar {
    position: fixed;
    left: 0;
    top: 0;
    width: 276px;
    transform: translateX(-105%);
    transition: transform 0.2s;
    box-shadow: var(--shadow-lg);
    z-index: 35;
  }
  aside.sidebar.open { transform: none; }
  main { padding: 22px 18px 72px; }
  .chapter-shell { grid-template-columns: 1fr; }
  .chapter-rail { max-height: 230px; }
  .two { grid-template-columns: 1fr; }
}
/* 0xbf: terminal look */
* { animation: none !important; transition: none !important; }
body { font-size: 13px; }
button, input, select, textarea { font-family: var(--mono); }
h1, h2, h3, .brand-title, .tile .n, .ch-kpi .v { letter-spacing: 0 !important; font-weight: 600 !important; }
h1::before { content: "# "; color: var(--dim); }
h2::before { content: "## "; color: var(--dim); }
h3::before { content: "### "; color: var(--dim); }
.chip, .pill, .badge, .nav-link .badge { border-radius: 3px !important; }
.btn.primary, .nav-link.active .badge { color: var(--bg) !important; }
.nav-link.active { background: var(--surface-2) !important; color: var(--fg) !important; box-shadow: inset 2px 0 0 var(--fg); }
.palette-wrap, .modal-wrap { backdrop-filter: none !important; }
.brand-mark { background: none !important; border: 0 !important; color: var(--fg) !important; }
::selection { background: var(--fg); color: var(--bg); }
a { text-underline-offset: 2px; }

</style>
</head>
<body>

<div class="mobile-bar">
  <button class="btn" id="menuBtn">☰ Menu</button>
  <span style="font-family:var(--serif);font-size:17px">GENESIS Journey</span>
  <button class="btn" id="mobCmd">⌘K</button>
</div>

<aside class="sidebar" id="sidebar">
  <div class="brand">
    <div class="brand-mark" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="16" fill="currentColor"/><path transform="matrix(1 0 0 -1 3.8 22.75)" fill="var(--bg)" d="M 1.577 7.182h 1.634l 2.489 4.693l 2.489 -4.693h 1.634l -3.211 6.118h -1.824Z"/><g transform="translate(15.2 9.45)"><path fill="var(--bg)" d="M 0 0v 13.3h 11.4v -13.3Z"/><path transform="matrix(1 0 0 -1 0 13.3)" fill="currentColor" d="M 6.916 2.47c 0.874 0 1.634 0.437 2.147 1.178h 0.076l -0.057 -1.064h 1.387l 0.285 5.453c 0.152 2.812 -1.539 4.693 -4.237 4.693c -3.401 0 -5.966 -3.021 -5.966 -7.011c 0 -3.895 2.451 -6.669 5.909 -6.669c 1.482 0 2.793 0.513 3.705 1.463l -0.874 0.874c -0.646 -0.665 -1.691 -1.064 -2.793 -1.064c -2.679 0 -4.579 2.261 -4.579 5.415c 0 3.249 1.995 5.738 4.598 5.738c 1.862 0 3.021 -1.254 2.945 -3.135h -0.057c -0.437 0.817 -1.178 1.292 -2.109 1.292c -1.729 0 -3.078 -1.653 -3.078 -3.781c 0 -1.957 1.14 -3.382 2.698 -3.382Z m 0.437 1.273c -0.969 0 -1.672 0.912 -1.672 2.147c 0 1.349 0.855 2.451 1.919 2.451c 0.969 0 1.653 -0.912 1.653 -2.166c 0 -1.349 -0.836 -2.432 -1.9 -2.432Z"/></g></svg>
    </div>
    <div>
      <div class="brand-title">GENESIS Journey</div>
      <div class="brand-sub" id="sideRange">6 repos · git history</div>
    </div>
  </div>

  <div class="mode-switch" role="navigation" aria-label="Workspace views">
    <a href="index.html">Atlas</a>
    <a href="journey.html" class="current">Journey</a>
  </div>

  <button class="cmd-trigger" id="cmdBtn" title="Quick jump (Cmd/Ctrl + K)">
    <span>Search journey…</span>
    <span class="kbd">⌘K</span>
  </button>

  <nav id="sidenav">
    <div class="nav-group">
      <div class="nav-group-label">Narrative</div>
      <a class="nav-link active" href="#summary"><span>Overview</span><span class="badge" id="nbCommits"></span></a>
      <a class="nav-link" href="#chapters"><span>13 Story Chapters</span><span class="badge">13</span></a>
      <a class="nav-link" href="#lessons"><span>War Stories</span><span class="badge">8</span></a>
    </div>
    <div class="nav-group">
      <div class="nav-group-label">Analytics</div>
      <a class="nav-link" href="#activity"><span>Daily Activity</span></a>
      <a class="nav-link" href="#rhythm"><span>Calendar &amp; Rhythm</span></a>
      <a class="nav-link" href="#repos"><span>Repositories</span><span class="badge" id="nbRepos">6</span></a>
      <a class="nav-link" href="#roadmap"><span>Roadmap Curve</span></a>
    </div>
    <div class="nav-group">
      <div class="nav-group-label">Ledger</div>
      <a class="nav-link" href="#milestones"><span>Done &amp; Releases</span><span class="badge" id="nbTags"></span></a>
      <a class="nav-link" href="#commits"><span>Commit Explorer</span></a>
    </div>
  </nav>

  <div class="side-foot">
    <div class="side-meta" id="sideMeta"></div>
    <button class="btn" id="themeBtn" style="width:100%">Toggle theme</button>
    <a class="btn" href="index.html#nas" style="width:100%">Planned NAS in Atlas →</a>
  </div>
</aside>

<main>
  <!-- ==================== SUMMARY ==================== -->
  <section class="block" id="summary">
    <div class="page-head">
      <div>
        <h1>GENESIS: a homelab journey</h1>
        <p class="lead" id="sub"></p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn" href="index.html">Open Cluster Atlas →</a>
        <a class="btn primary" href="#chapters">Read 13 Chapters</a>
      </div>
    </div>
    <div class="tiles" id="tiles"></div>
  </section>

  <!-- ==================== 12 STORY CHAPTERS ==================== -->
  <section class="block" id="chapters">
    <h2>Evolution in 13 Chapters</h2>
    <p class="lead">From a single Raspberry Pi and free-tier Oracle Cloud VM to a 3-node hybrid Talos cluster, gitless OCI GitOps, Kata NixOS agents, and an upcoming 30 TB off-site ZFS media node. Click any chapter to inspect its exact commit window.</p>
    <div class="chapter-shell">
      <div class="chapter-rail" id="chapterRail"></div>
      <div class="card chapter-detail" id="chapterDetail"></div>
    </div>
  </section>

  <!-- ==================== DAILY ACTIVITY ==================== -->
  <section class="block" id="activity">
    <h2>Activity per Day</h2>
    <p class="lead">Stacked daily commits, lines touched, or cumulative growth across all six repositories. Click legend items to toggle repos, or <b>click any day bar</b> to inspect that day's commits below.</p>
    <div class="card">
      <div class="toolbar">
        <span class="small">View:</span>
        <button class="btn" data-m="c" aria-pressed="true">Daily commits</button>
        <button class="btn" data-m="l" aria-pressed="false">Lines changed</button>
        <button class="btn" data-m="cum" aria-pressed="false">Cumulative commits</button>
        <span style="flex:1"></span>
        <button class="btn" id="tbl1" aria-pressed="false">Table view</button>
      </div>
      <div class="legend" id="leg"></div>
      <div id="daily"></div>
      <div id="dailyTable" class="hidden log"></div>
    </div>
  </section>

  <!-- ==================== CALENDAR & RHYTHM ==================== -->
  <section class="block" id="rhythm">
    <div class="two">
      <div>
        <h2>Calendar Heatmap</h2>
        <p class="lead">Commits per day across all repos. Click any day tile to filter the Commit Explorer.</p>
        <div class="card">
          <div id="cal" style="overflow-x:auto"></div>
          <div class="small" id="calNote" style="margin-top:10px"></div>
        </div>
      </div>
      <div>
        <h2>When Work Happens</h2>
        <p class="lead">Commits by weekday and local hour.</p>
        <div class="card">
          <div id="week" style="overflow-x:auto"></div>
          <div class="small" id="weekNote" style="margin-top:10px"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== REPOSITORIES ==================== -->
  <section class="block" id="repos">
    <h2>Repositories</h2>
    <p class="lead">Volume across the six GENESIS repositories. Click any column header to sort, or click a repo row to filter the Commit Explorer.</p>
    <div class="table-wrap" id="repoTable"></div>
  </section>

  <!-- ==================== ROADMAP ==================== -->
  <section class="block" id="roadmap">
    <h2>Roadmap Velocity</h2>
    <p class="lead">Every committed snapshot of <code>ROADMAP.md</code>: cumulative distinct items ticked done vs. currently open queue. Hover along the curve for the exact commit.</p>
    <div class="card"><div id="road"></div></div>
  </section>

  <!-- ==================== WAR STORIES ==================== -->
  <section class="block" id="lessons">
    <h2>War Stories &amp; Hard-Won Traps</h2>
    <p class="lead">The gnarliest failure modes hit along the way — and the declarative invariants that keep them dead.</p>
    <div class="toolbar"><div class="chips" id="lessonChips"></div></div>
    <div class="story-grid" id="lessonGrid"></div>
  </section>

  <!-- ==================== DONE & RELEASES ==================== -->
  <section class="block" id="milestones">
    <div class="two">
      <div>
        <h2>Everything Done</h2>
        <p class="lead">Every roadmap item ticked, recorded at the first commit that checked it off.</p>
        <div class="card">
          <div class="toolbar">
            <input class="input" id="doneQ" placeholder="Filter done items…" style="flex:1">
            <span class="small" id="doneCount"></span>
          </div>
          <div class="log"><div class="tl" id="done"></div></div>
        </div>
      </div>
      <div>
        <h2>Releases</h2>
        <p class="lead">Annotated release tags across all repositories, newest first.</p>
        <div class="card">
          <div class="toolbar">
            <select class="input" id="tagRepo"></select>
            <input class="input" id="tagQ" placeholder="Filter tags…" style="flex:1">
            <span class="small" id="tagCount"></span>
          </div>
          <div class="log"><div class="tl" id="tags"></div></div>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== COMMIT EXPLORER ==================== -->
  <section class="block" id="commits">
    <h2>Commit Explorer</h2>
    <p class="lead">Search every non-merge commit across all six repositories.</p>
    <div class="card">
      <div class="toolbar">
        <input class="input" id="q" placeholder="Search commit subjects or hashes…" style="min-width:240px;flex:1;max-width:380px">
        <select class="input" id="logRepo"></select>
        <span id="datePillWrap"></span>
        <span class="small" id="logCount" style="margin-left:auto"></span>
      </div>
      <div class="log" id="log"></div>
      <div id="logMoreWrap" style="margin-top:12px;text-align:center"></div>
    </div>
  </section>
</main>

<div class="tip" id="tip"></div>

<!-- Cmd+K Command Palette -->
<div class="palette-wrap" id="palWrap" role="dialog" aria-modal="true" aria-label="Command palette">
  <div class="palette">
    <div class="palette-head">
      <span style="color:var(--accent);font-family:var(--mono)">&gt;</span>
      <input id="palIn" placeholder="Jump to chapter, war story, section, repo, or Atlas…" autocomplete="off">
      <span class="kbd">Esc</span>
    </div>
    <div class="palette-list" id="palList"></div>
  </div>
</div>

<script>
const DATA = __DATA__;

const CHAPTERS = [
  {
    num: "01", era: "Foundation", title: "Genesis & Gitless GitOps",
    start: "2026-09-13", end: "2026-09-21",
    summary: "Bootstrapped an immutable Talos Linux cluster spanning Oracle Cloud Zurich (Ampere A1 control plane) and a Raspberry Pi 5 at home, glued together over Tailscale WireGuard and reconciled exclusively from GHCR OCI artifacts via Flux.",
    bullets: [
      "Zero SSH on hosts: Talos API over mTLS + declarative `topf` schematics and patches.",
      "Gitless GitOps: `just release` tags `v*`, GitHub Actions pushes `oci://ghcr.io/bfeitknecht/infra`, Flux tracks `semver >=1.0.0`.",
      "SOPS + age encryption committed straight to git; Flux decrypts in-cluster.",
    ],
    atlasLink: "index.html#flux",
  },
  {
    num: "02", era: "Networking", title: "Split DNS & Escaping ISP Hijack",
    start: "2026-09-22", end: "2026-09-30",
    summary: "Discovered the home ISP router hijacks UDP/53 traffic. Solved it architecturally by placing a single DNS pod (`kresd` + `knotd`) on the tainted Oracle Cloud control plane with clean egress and fronting LAN/tailnet with AdGuard Home.",
    bullets: [
      "`resolver` (10.96.0.53) is the only non-system pod on `oci`, serving DNSSEC recursion and authoritative `.internal`.",
      "Cilium kube-proxy replacement + L2 LB-IPAM pool `10.10.20.128/25` (`100 + port mod 100`).",
      "Internal CA minted with critical X.509 Name Constraints (`permitted: [internal]`).",
    ],
    atlasLink: "index.html#network",
  },
  {
    num: "03", era: "Personal Web", title: "Edge Gateway & 3-Tier Delivery",
    start: "2026-10-01", end: "2026-10-12",
    summary: "Established Gateway API on Traefik (`rbpi` hostPorts + LB `.128`) and split delivery into three clean tiers: pinned Tier-1 apps in git, Keel `:latest` Tier-2 personal sites (`apex`, `glob`, `exhib`), and Knative scale-to-zero Tier-3 whims.",
    bullets: [
      "`apex` (`0xbf.ch`): Ratatui personal site compiled to WASM + interactive SSH TUI.",
      "`glob` (`blog.0xbf.ch`) built with Typst and the upstreamed `@preview/thyme` package.",
      "`exhib` (`gallery.0xbf.ch`): self-hosted Hugo gallery with automated photo processing.",
    ],
    atlasLink: "index.html#services",
  },
  {
    num: "04", era: "Compute", title: "Second Worker & GTX 1660 Ti (rzbl)",
    start: "2026-10-13", end: "2026-10-24",
    summary: "Repurposed a 2019 Razer Blade 15 (i7-9750H, GTX 1660 Ti, 1 TB NVMe + 4 TB SATA SSD) as a USB-booted Talos worker, multiplying compute and unlocking NVENC transcoding, GPU machine learning, and local LLM inference.",
    bullets: [
      "NVIDIA device plugin time-slices the 6 GB GTX 1660 Ti into 4 `nvidia.com/gpu` slots.",
      "Solved asymmetric Tailscale VXLAN SNAT with `/32` route advertisement and Talos RoutingRule `5200`.",
      "Rule `5190` prevents Tailscale from hijacking pod CIDR `10.244.0.0/16`.",
    ],
    atlasLink: "index.html#nodes",
  },
  {
    num: "05", era: "Identity & Family", title: "authentik SSO & Core Family Apps",
    start: "2026-10-25", end: "2026-11-05",
    summary: "Unified authentication behind `authentik` (`auth.0xbf.ch`) with custom monochrome branding and Proton SMTP invites, then rolled out Immich photos, Dawarich location history, `copyparty` file sharing, and macOS Time Machine SMB.",
    bullets: [
      "CiliumNetworkPolicies enforce that apps trusting `X-authentik-username` accept traffic only from Traefik.",
      "Immich pairs CUDA machine learning with VectorChord Postgres on `rzbl`.",
      "Time Machine serves SMB on deterministic LB IP `10.10.20.145`.",
    ],
    atlasLink: "index.html#services",
  },
  {
    num: "06", era: "Media", title: "Streaming, *arr Stack & VPN Kill-Switch",
    start: "2026-11-06", end: "2026-11-12",
    summary: "Built a self-contained media pipeline on `rzbl`: Jellyfin with NVENC transcoding and OIDC SSO, Sonarr/Radarr/Prowlarr/Lidarr/Bazarr/Seerr, Navidrome music, and qBittorrent locked inside a `gluetun` Proton VPN WireGuard kill-switch.",
    bullets: [
      "Jellyfin blocks password login on public `videos.0xbf.ch` (OIDC + Quick Connect for TVs).",
      "Jellyfin Enhanced integrates Seerr Request buttons directly inside search results.",
      "Self-healing liveness probes restart `gluetun` on port 0 and qBittorrent on 0 DHT nodes.",
    ],
    atlasLink: "index.html#services",
  },
  {
    num: "07", era: "Agentic Dev", title: "devil Kata VM & Persistent NixOS",
    start: "2026-11-13", end: "2026-11-18",
    summary: "Launched `devil`, a NixOS virtual machine running inside a Kata QEMU pod on `rzbl` (`omni` repo), reachable exclusively over Tailscale SSH and Rex so coding agents (`opencode`, Claude Code) run persistently from phone or laptop.",
    bullets: [
      "Persistent `/nix` and `/home` on NVMe PVC allow `nh os switch` to survive pod restarts.",
      "Zero `sshd`, zero Service, zero HTTPRoute — Tailscale SSH ACLs govern access.",
      "Tuned `socketLB.hostNamespaceOnly: true` and `page_reporting_order=5` to reclaim guest RAM.",
    ],
    atlasLink: "index.html#services",
  },
  {
    num: "08", era: "Observability", title: "Curated Monitoring & ntfy Alerts",
    start: "2026-11-19", end: "2026-11-21",
    summary: "Pinned Prometheus, Alertmanager, Grafana, and Gatus to `rbpi` so observability never fate-shares with `rzbl`. Replaced 40 noisy stock dashboards with a focused 0xbf home dashboard and iOS push alerts through `ntfy`.",
    bullets: [
      "Custom Grafana dashboard tracks node health, Flux Kustomization state, NVML GPU, and disk wear.",
      "Gatus verifies external/internal HTTPS routes and TLS expiry with alerts routed to `notify.0xbf.ch`.",
      "Separate pinned `prometheus-crds` Kustomization keeps Helm upgrades safe.",
    ],
    atlasLink: "index.html#services",
  },
  {
    num: "09", era: "Edge Polish", title: "SSH Multiplexer & Anubis PoW",
    start: "2026-11-22", end: "2026-11-23",
    summary: "Introduced `sshmux` (`sshpiper`) on WAN `:2222` using Kubernetes `Pipe` CRDs so future SSH TUIs need zero new WAN ports, while shielding `/cv` on `apex` with a custom monochrome Anubis proof-of-work gate.",
    bullets: [
      "Git SSH remains untouched on WAN `:22` directly to Forgejo so per-user SSH auth stays intact.",
      "`owner` pipe trusts `authorized_keys` + GitHub keys; `apex` pipe welcomes public visitors.",
      "Monochrome 0xbf branding extended across Forgejo, authentik, Immich, copyparty, and Anubis.",
    ],
    atlasLink: "index.html#network",
  },
  {
    num: "10", era: "Resilience", title: "Off-Site Relay Backups (k8up → Garage S3)",
    start: "2026-11-24", end: "2026-11-26",
    summary: "Solved Tailscale's tagged-node share restriction with a tiny untagged `tailscale-relay` (`socat`) pod bridging `k8up`/restic encrypted backups to a friend's shared-in Garage S3 NAS.",
    bullets: [
      "Nightly encrypted restic schedules green since `2026-11-26` for `atuin`, `authentik`, `forgejo`, and `pds`.",
      "Client-side encryption ensures the remote friend NAS sees only opaque restic blobs.",
      "Next gate: Forgejo restore drill + bulk schedules for Immich, copyparty, and Time Machine.",
    ],
    atlasLink: "index.html#storage",
  },
  {
    num: "11", era: "Platform Maturity", title: "Talos 1.14.7, PG Upgrades & GitHub Origin",
    start: "2026-11-27", end: "2026-11-28",
    summary: "Rolled the entire cluster to Talos `1.14.7` and Kubernetes `1.37.3`, upgraded Postgres major versions (`authentik` 17→19, `immich` 14→16), promoted GitHub to origin with hourly Forgejo pull mirrors, and wired Mend Renovate.",
    bullets: [
      "Upgraded `adguardhome` 1.0.0, `prowlarr` 3.1.0, `forgejo` 17.0.2, `traefik` chart 43.0.0 (stripping 15 Hub CRDs).",
      "Shared Renovate preset (`renovate/default.json5`) manages `infra`, `apex`, `glob`, and `exhib`.",
      "Authored the `presenterm` architecture deck and rebuilt the Atlas and Journey pages.",
    ],
    atlasLink: "index.html#flux",
  },
  {
    num: "12", era: "Hardening", title: "LAN Core, Post-Quantum Secrets & Backups",
    start: "2026-11-29", end: "2026-12-04",
    summary: "An rzbl outage (DHCP address drift, circular boot DNS) moved DHCP and DNS into Talos static pods on both home nodes, made the node addresses static, and rotated the Talos machine token. Backups grew to etcd and immich.",
    bullets: [
      "rbpi and rzbl: static `LinkConfig`, boot DNS via the router (`ResolverConfig 10.10.10.1`), Cilium `l2announcements` on.",
      "LAN core: dnsmasq and knot/kresd as static pods (topf, not Flux); Flux app `dhcp` removed.",
      "Nightly etcd snapshot and immich backups; Talos drift alert; sshmux Lua routes; treefmt for every file type.",
      "Post-quantum sops: every file re-keyed to `age1pq1` recipients with a Flux-only key, then the agent-owned values rotated (git history holds the old ones under X25519).",
    ],
    atlasLink: "index.html#network",
  },
  {
    num: "13", era: "Planned Horizon", title: "Off-Site 30 TB ZFS Media NAS",
    start: "2026-12-05", end: "2026-12-31", planned: true,
    summary: "Researched a dedicated 4th Talos worker at a family location (~32–40 TB usable ZFS RAIDZ2 via `siderolabs/zfs`) to absorb the entire media stack and 4 TB library, leaving `rzbl` dedicated to GPU AI, Postgres, and `devil`.",
    bullets: [
      "Front-runner hardware: Aoostar WTR MAX (Ryzen 7 PRO 8845HS, ECC RAM, 6× 3.5\" + 5× M.2, 2× 10GbE SFP+).",
      "Joins over Tailscale (`tag:infra`, rule `5190`), tainted `node-role/media`, backed by `local-path-zfs`.",
      "Three decisions left before buying: site upload speed, 6×8 TB vs 6×10 TB drives, and remote power cycle.",
    ],
    atlasLink: "index.html#nas",
  },
];

const LESSONS = [
  {
    cat: "Network", title: "ISP Port-53 Hijack",
    symptom: "Upstream DNS queries from the home LAN were silently intercepted by the ISP router firmware, breaking DNSSEC and leaking lookups.",
    fix: "Pinned a single `kresd` + `knotd` pod (`10.96.0.53`) on the tainted Oracle Cloud control plane with clean egress; AdGuard Home on `rbpi` forwards exclusively over WireGuard.",
  },
  {
    cat: "Network", title: "Tailscale Pod-CIDR Loop (Rule 5190)",
    symptom: "When a node advertised a subnet route, `tailscaled` table `52` swallowed local pod traffic (`10.244.0.0/16`) and looped packets into the tunnel.",
    fix: "Added Talos `RoutingRuleConfig` priority `5190` (`10.244.0.0/16 → main`) on every node so pod routing stays inside Cilium before Tailscale sees it.",
  },
  {
    cat: "Network", title: "Asymmetric VXLAN via rbpi SNAT (Rule 5200)",
    symptom: "`rzbl` packets to `oci` traversed `rbpi`'s subnet router and got SNATed, breaking direct Cilium VXLAN tunnels between workers and control plane.",
    fix: "Had `rzbl` advertise its own `/32` on Tailscale and added priority `5200` (`10.10.0.0/16 → main`) so LAN stays local while `oci` goes direct.",
  },
  {
    cat: "Backups & Auth", title: "Shared-In Tailscale Nodes Reject Tagged Peers",
    symptom: "Tailscale strips ACL tags across tailnet shares, so `tag:infra` nodes and `tag:k8s` proxies got connection-refused reaching a friend's shared Garage S3 NAS.",
    fix: "Deployed one untagged user-owned `tailscale-relay` pod (`k8s-relay` + `socat :3900`) in `egress` namespace; every `k8up` backup job targets the cluster Service.",
  },
  {
    cat: "Talos & Kata", title: "Kata VM Networking & RAM Reclamation",
    symptom: "Cilium host-level `socketLB` broke connections inside Kata QEMU guests, and freed guest pages stayed pinned in `rzbl`'s `/dev/shm` until OOM.",
    fix: "Set Cilium `socketLB.hostNamespaceOnly: true`, kernel `page_reporting_order=5`, and Kata `default_memory=1024` + `reclaim_guest_freed_memory=true`.",
  },
  {
    cat: "GitOps", title: "Traefik Hub CRD Bloat & Ordering",
    symptom: "Traefik chart v43 bundled 15 unused `*.hub.traefik.io` CRDs, and putting CRDs inside the same Kustomization as consumers caused apply races.",
    fix: "Split all 6 CRD sets into `cluster/crds.yaml` (`prune: false`), stripped Hub CRDs via `$patch: delete`, and gated `just check` to enforce CRD/chart tag parity.",
  },
  {
    cat: "GitOps", title: "Flux vs. Keel Image Tug-of-War",
    symptom: "Keel rolled Tier-2 personal web apps (`apex`, `glob`, `exhib`) to newly built `:latest` digests, and Flux immediately reconciled them back to the manifest spec.",
    fix: "Added `patches` / `ignore` directives on Tier-2 Flux Kustomizations so Flux owns structure while Keel owns container image rollouts.",
  },
  {
    cat: "Talos & Kata", title: "Knative PDBs Deadlocking Talos Upgrades",
    symptom: "`topf upgrade` hung indefinitely draining nodes because Knative Serving's `PodDisruptionBudget` refused to evict single-replica system pods.",
    fix: "Standardized on `topf upgrade --delete-if-eviction-fails --submit-to-factory` in the runbook and upgraded `oci`, `rbpi`, and `rzbl` cleanly to Talos `1.14.7`.",
  },
];

/* ============================================================
   HELPERS & THEME (synced with Atlas via localStorage 0xbf-theme)
   ============================================================ */
const $ = (s) => document.querySelector(s);
const NS = "http://www.w3.org/2000/svg";
const el = (t, a = {}, p) => {
  const e = document.createElementNS(NS, t);
  for (const k in a) e.setAttribute(k, a[k]);
  if (p) p.append(e);
  return e;
};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const rich = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>");
const color = (r) => `var(--s${DATA.repos.indexOf(r) + 1})`;
const day = (d) => d.slice(0, 10);
const fmt = (n) => n.toLocaleString("en");
const jumpTo = (id) => {
  location.hash = id;
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
};

const savedTheme = localStorage.getItem("0xbf-theme") || localStorage.getItem("atlas-theme");
if (savedTheme) document.documentElement.dataset.theme = savedTheme;
$("#themeBtn").onclick = () => {
  const r = document.documentElement;
  const cur = r.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  const next = cur === "dark" ? "light" : "dark";
  r.dataset.theme = next;
  localStorage.setItem("0xbf-theme", next);
  localStorage.setItem("atlas-theme", next);
};
$("#menuBtn").onclick = () => $("#sidebar").classList.toggle("open");

const tip = $("#tip");
function showTip(e, html) {
  tip.innerHTML = html;
  tip.style.display = "block";
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.min(innerWidth - w - 10, e.clientX + 14) + "px";
  tip.style.top = Math.max(10, e.clientY - h - 12) + "px";
}
const hideTip = () => { tip.style.display = "none"; };

/* ============================================================
   SUMMARY
   ============================================================ */
const C = DATA.commits;
const days = [...new Set(C.map((c) => day(c.d)))].sort();
const first = days[0], last = days[days.length - 1];
const span = Math.round((new Date(last) - new Date(first)) / 864e5) + 1;
const adds = C.reduce((s, c) => s + c.a, 0);
const dels = C.reduce((s, c) => s + c.x, 0);
const merges = Object.values(DATA.merges).reduce((a, b) => a + b, 0);

$("#sub").textContent = `${first} to ${last} (${span} calendar days) · ${DATA.repos.length} repositories · generated directly from git history & ROADMAP.md`;
$("#sideRange").textContent = `${first.slice(5)} → ${last.slice(5)} · ${span} days`;
$("#sideMeta").textContent = `${fmt(C.length)} commits · ${fmt(DATA.tags.length)} tags`;
$("#nbCommits").textContent = fmt(C.length);
$("#nbRepos").textContent = String(DATA.repos.length);
$("#nbTags").textContent = fmt(DATA.tags.length);

const tiles = [
  [fmt(C.length), "Commits", "non-merge across 6 repos"],
  [`${fmt(days.length)} / ${span}`, "Active / Calendar Days", `${Math.round(100 * days.length / span)}% consistency`],
  [(C.length / days.length).toFixed(1), "Commits / Active Day", "sustained build pace"],
  [fmt(merges), "Merged PRs", "GitHub + Forgejo history"],
  [fmt(DATA.tags.length), "Release Tags", "OCI & app versions"],
  ["+" + fmt(adds), "Lines Added", "git numstat insertions"],
  ["−" + fmt(dels), "Lines Removed", "refactors & cleanups"],
  [fmt(DATA.done.length), "Roadmap Items Done", "distinct ticked milestones"],
];
$("#tiles").innerHTML = tiles.map(([n, l, s]) =>
  `<div class="tile"><div class="n">${n}</div><div class="l">${l}</div><div class="s">${s}</div></div>`
).join("");

/* ============================================================
   12 INTERACTIVE STORY CHAPTERS
   ============================================================ */
let activeChapter = 0;
function chapterStats(ch) {
  const cs = C.filter((c) => { const d = day(c.d); return d >= ch.start && d <= ch.end; });
  const ts = DATA.tags.filter((t) => { const d = day(t.d); return d >= ch.start && d <= ch.end; });
  const repos = [...new Set(cs.map((c) => c.r))];
  const lines = cs.reduce((s, c) => s + c.a + c.x, 0);
  return { commits: cs.length, tags: ts.length, repos, lines };
}

function renderChapters() {
  $("#chapterRail").innerHTML = CHAPTERS.map((ch, i) => `
    <button class="ch-btn${i === activeChapter ? " on" : ""}" data-ch="${i}">
      <span class="ch-num">${ch.num}</span>
      <div class="ch-meta">
        <div class="ch-title">${esc(ch.title)}</div>
        <div class="ch-date">${ch.planned ? "Planned next" : `${ch.start.slice(5)} → ${ch.end.slice(5)}`}</div>
      </div>
    </button>
  `).join("");

  $("#chapterRail").querySelectorAll(".ch-btn").forEach((b) => {
    b.onclick = () => { activeChapter = +b.dataset.ch; renderChapters(); };
  });

  const ch = CHAPTERS[activeChapter];
  const st = chapterStats(ch);
  $("#chapterDetail").innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap">
      <div>
        <div style="display:flex;gap:6px;align-items:center;margin-bottom:6px">
          <span class="tag accent">Chapter ${ch.num}</span>
          <span class="tag">${esc(ch.era)}</span>
          <span class="tag${ch.planned ? " accent" : ""}">${ch.planned ? "Research & Design" : `${ch.start} → ${ch.end}`}</span>
        </div>
        <h3 style="font-size:23px;margin:0">${esc(ch.title)}</h3>
      </div>
      <a class="btn" href="${ch.atlasLink}">Inspect in Atlas →</a>
    </div>
    <p style="margin:0;color:var(--fg-2);font-size:14.5px;line-height:1.6">${rich(ch.summary)}</p>
    ${ch.planned ? `
      <div class="chapter-kpis">
        <div class="ch-kpi"><div class="v" style="color:var(--accent)">4th Node</div><div class="k">Off-site Talos worker</div></div>
        <div class="ch-kpi"><div class="v">~32–40 TB</div><div class="k">ZFS RAIDZ2 usable</div></div>
        <div class="ch-kpi"><div class="v">6 bays</div><div class="k">Aoostar WTR MAX / DIY</div></div>
        <div class="ch-kpi"><div class="v">Media</div><div class="k">Offloads 4 TB from rzbl</div></div>
      </div>
    ` : `
      <div class="chapter-kpis">
        <div class="ch-kpi"><div class="v">${fmt(st.commits)}</div><div class="k">Commits in window</div></div>
        <div class="ch-kpi"><div class="v">${fmt(st.tags)}</div><div class="k">Release tags</div></div>
        <div class="ch-kpi"><div class="v">${fmt(st.lines)}</div><div class="k">Lines touched</div></div>
        <div class="ch-kpi"><div class="v">${st.repos.length || "—"}</div><div class="k">Active repos</div></div>
      </div>
    `}
    <ul class="chapter-bullets">${ch.bullets.map((b) => `<li>${rich(b)}</li>`).join("")}</ul>
    ${st.repos.length ? `<div class="chips">${st.repos.map((r) => `<span class="tag"><span class="sw" style="background:${color(r)}"></span>${r}</span>`).join("")}</div>` : ""}
    <div class="chapter-nav">
      <div style="display:flex;gap:6px">
        <button class="btn" id="chPrev" ${activeChapter === 0 ? "disabled" : ""}>← Previous</button>
        <button class="btn" id="chNext" ${activeChapter === CHAPTERS.length - 1 ? "disabled" : ""}>Next →</button>
      </div>
      ${!ch.planned && st.commits > 0 ? `<button class="btn primary" id="chFilter">Filter Commit Explorer (${st.commits}) →</button>` : `<a class="btn primary" href="index.html#nas">Open ZFS Capacity Planner →</a>`}
    </div>
  `;
  const prev = $("#chPrev"), next = $("#chNext"), flt = $("#chFilter");
  if (prev) prev.onclick = () => { if (activeChapter > 0) { activeChapter--; renderChapters(); } };
  if (next) next.onclick = () => { if (activeChapter < CHAPTERS.length - 1) { activeChapter++; renderChapters(); } };
  if (flt) flt.onclick = () => {
    setDateFilter({ start: ch.start, end: ch.end, label: `Ch. ${ch.num}: ${ch.start.slice(5)}–${ch.end.slice(5)}` });
    jumpTo("commits");
  };
}

/* ============================================================
   DAILY / CUMULATIVE ACTIVITY CHART
   ============================================================ */
const allDays = [];
for (let t = new Date(first); t <= new Date(last); t = new Date(+t + 864e5)) {
  allDays.push(t.toISOString().slice(0, 10));
}
const per = {};
for (const d of allDays) per[d] = Object.fromEntries(DATA.repos.map((r) => [r, { c: 0, l: 0 }]));
for (const c of C) {
  const p = per[day(c.d)][c.r];
  p.c++;
  p.l += c.a + c.x;
}
const on = new Set(DATA.repos);
let measure = "c";

$("#leg").innerHTML = DATA.repos.map((r) =>
  `<button aria-pressed="true" data-r="${r}"><span class="sw" style="background:${color(r)}"></span>${r}</button>`
).join("");
$("#leg").onclick = (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const r = b.dataset.r;
  on.has(r) ? on.delete(r) : on.add(r);
  b.setAttribute("aria-pressed", on.has(r));
  drawDaily();
};
document.querySelectorAll("[data-m]").forEach((b) => {
  b.onclick = () => {
    measure = b.dataset.m;
    document.querySelectorAll("[data-m]").forEach((x) => x.setAttribute("aria-pressed", x === b));
    drawDaily();
  };
});
$("#tbl1").onclick = (e) => {
  const hidden = $("#dailyTable").classList.toggle("hidden");
  e.target.setAttribute("aria-pressed", !hidden);
  $("#daily").classList.toggle("hidden", !hidden);
};

function niceStep(v) {
  if (v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v)), m = v / p;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * p;
}
function niceMax(v) {
  if (v <= 0) return 5;
  const st = niceStep(v / 5);
  return Math.ceil(v / st) * st;
}

function drawDaily() {
  const box = $("#daily");
  box.innerHTML = "";
  const W = box.clientWidth || 1000, H = 270, L = 48, B = 26, T = 10, R = 10;
  const svg = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, box);
  const activeRepos = DATA.repos.filter((r) => on.has(r));

  if (measure === "cum") {
    const running = Object.fromEntries(DATA.repos.map((r) => [r, 0]));
    const pts = allDays.map((d) => {
      let tot = 0;
      const snap = {};
      for (const r of activeRepos) {
        running[r] += per[d][r].c;
        snap[r] = running[r];
        tot += running[r];
      }
      return { d, tot, snap };
    });
    const max = niceMax(Math.max(1, pts[pts.length - 1]?.tot || 1));
    const st = niceStep(max / 5);
    const X = (i) => L + (W - L - R) * (i / Math.max(1, pts.length - 1));
    const Y = (v) => H - B - (H - B - T) * v / max;

    for (let v = 0; v <= max + 1e-9; v += st) {
      const y = Y(v);
      el("line", { x1: L, x2: W - R, y1: y, y2: y, stroke: "var(--grid)" }, svg);
      el("text", { x: L - 7, y: y + 4, "text-anchor": "end" }, svg).textContent = fmt(Math.round(v));
    }

    // Stacked area for cumulative commits
    const prevBase = Array(pts.length).fill(0);
    activeRepos.forEach((r) => {
      const top = pts.map((p, i) => prevBase[i] + p.snap[r]);
      let dPath = pts.map((_, i) => (i ? "L" : "M") + X(i).toFixed(1) + "," + Y(top[i]).toFixed(1)).join("");
      dPath += pts.map((_, i) => {
        const j = pts.length - 1 - i;
        return "L" + X(j).toFixed(1) + "," + Y(prevBase[j]).toFixed(1);
      }).join("") + "Z";
      el("path", { d: dPath, fill: color(r), "fill-opacity": "0.78" }, svg);
      for (let i = 0; i < pts.length; i++) prevBase[i] = top[i];
    });
    el("path", {
      d: pts.map((p, i) => (i ? "L" : "M") + X(i).toFixed(1) + "," + Y(p.tot).toFixed(1)).join(""),
      fill: "none", stroke: "var(--fg)", "stroke-width": 1.6, "stroke-opacity": 0.65,
    }, svg);

    pts.forEach((p, i) => {
      if (i % 7 === 0) el("text", { x: X(i), y: H - 6, "text-anchor": "middle" }, svg).textContent = p.d.slice(5);
    });

    const cross = el("line", { y1: T, y2: H - B, stroke: "var(--accent)", "stroke-dasharray": "3 3", visibility: "hidden" }, svg);
    const hit = el("rect", { x: L, y: T, width: W - L - R, height: H - B - T, fill: "transparent", class: "chart-click" }, svg);
    let lastHit = null;
    hit.onmousemove = (e) => {
      const rect = svg.getBoundingClientRect();
      const sx = (e.clientX - rect.left) * (W / Math.max(1, rect.width));
      const ratio = Math.max(0, Math.min(1, (sx - L) / (W - L - R)));
      const idx = Math.round(ratio * (pts.length - 1));
      const p = pts[idx];
      lastHit = p.d;
      cross.setAttribute("x1", X(idx)); cross.setAttribute("x2", X(idx)); cross.setAttribute("visibility", "visible");
      const rows = activeRepos.filter((r) => p.snap[r] > 0).map((r) =>
        `<div><span class="sw" style="background:${color(r)}"></span> ${r} <b>${fmt(p.snap[r])}</b></div>`
      ).join("");
      showTip(e, `<div><b>${p.d}</b> · ${fmt(p.tot)} cumulative commits</div>${rows}<div class="small" style="margin-top:4px">Click to inspect ${p.d}</div>`);
    };
    hit.onclick = () => { if (lastHit) { setDateFilter({ start: lastHit, end: lastHit, label: lastHit }); jumpTo("commits"); } };
    hit.onmouseleave = () => { hideTip(); cross.setAttribute("visibility", "hidden"); };
  } else {
    const tot = (d) => activeRepos.reduce((s, r) => s + per[d][r][measure], 0);
    const max = niceMax(Math.max(1, ...allDays.map(tot)));
    const bw = (W - L - R) / allDays.length;
    const st = niceStep(max / 5);
    for (let v = 0; v <= max + 1e-9; v += st) {
      const y = H - B - (H - B - T) * v / max;
      el("line", { x1: L, x2: W - R, y1: y, y2: y, stroke: "var(--grid)" }, svg);
      el("text", { x: L - 7, y: y + 4, "text-anchor": "end" }, svg).textContent = fmt(Math.round(v));
    }
    allDays.forEach((d, i) => {
      let y = H - B;
      const x = L + i * bw + 1, w = Math.max(1.5, bw - 2);
      const segs = activeRepos.filter((r) => per[d][r][measure] > 0);
      segs.forEach((r, k) => {
        const h = (H - B - T) * per[d][r][measure] / max;
        const top = k === segs.length - 1;
        const g = Math.max(0.6, h > 2 && k > 0 ? h - 1.5 : h), yt = y - h, rr = top ? Math.min(3.5, w / 2, g) : 0;
        el("path", { d: `M${x},${yt + g}V${yt + rr}Q${x},${yt} ${x + rr},${yt}H${x + w - rr}Q${x + w},${yt} ${x + w},${yt + rr}V${yt + g}Z`, fill: color(r) }, svg);
        y -= h;
      });
      if (i % 7 === 0) el("text", { x: x + w / 2, y: H - 6, "text-anchor": "middle" }, svg).textContent = d.slice(5);
      const hit = el("rect", { x: L + i * bw, y: T, width: bw, height: H - B - T, fill: "transparent", class: "chart-click" }, svg);
      hit.onmousemove = (e) => {
        const rows = DATA.repos.filter((r) => per[d][r][measure] > 0).map((r) =>
          `<div><span class="sw" style="background:${color(r)}"></span> ${r} <b>${fmt(per[d][r][measure])}</b></div>`
        ).join("") || "<div>No commits</div>";
        showTip(e, `<div><b>${d}</b> · ${fmt(tot(d))} ${measure === "c" ? "commits" : "lines"}</div>${rows}<div class="small" style="margin-top:4px">Click bar to filter commits</div>`);
      };
      hit.onclick = () => { setDateFilter({ start: d, end: d, label: d }); jumpTo("commits"); };
      hit.onmouseleave = hideTip;
    });
  }

  const mKey = measure === "l" ? "l" : "c";
  const rowTot = (d) => activeRepos.reduce((s, r) => s + per[d][r][mKey], 0);
  $("#dailyTable").innerHTML = `<table><thead><tr><th>Day</th>${DATA.repos.map((r) => `<th class="num">${r}</th>`).join("")}<th class="num">Total</th></tr></thead><tbody>${
    allDays.filter((d) => rowTot(d) > 0).reverse().map((d) =>
      `<tr style="cursor:pointer" onclick="setDateFilter({start:'${d}',end:'${d}',label:'${d}'});jumpTo('commits')"><td class="mono">${d}</td>${DATA.repos.map((r) => `<td class="num">${per[d][r][mKey] || ""}</td>`).join("")}<td class="num"><b>${fmt(rowTot(d))}</b></td></tr>`
    ).join("")
  }</tbody></table>`;
}

/* ============================================================
   CALENDAR & WEEKDAY RHYTHM
   ============================================================ */
function drawCal() {
  const box = $("#cal");
  box.innerHTML = "";
  const cnt = {};
  for (const c of C) cnt[day(c.d)] = (cnt[day(c.d)] || 0) + 1;
  const peakDay = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0];
  const start = new Date(first);
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7));
  const weeks = Math.ceil((new Date(last) - start) / 864e5 / 7) + 1;
  const cs = 17, L = 32, T = 20;
  const svg = el("svg", { width: L + weeks * cs + 6, height: T + 7 * cs + 6 }, box);
  const max = Math.max(...Object.values(cnt));
  const step = (v) => v === 0 ? "var(--grid)" : `var(--q${Math.min(6, 1 + Math.ceil(5 * v / max))})`;
  ["Mon", "", "Wed", "", "Fri", "", "Sun"].forEach((t, i) => {
    if (t) el("text", { x: 0, y: T + i * cs + 12 }, svg).textContent = t;
  });
  for (let w = 0; w < weeks; w++) {
    for (let k = 0; k < 7; k++) {
      const t = new Date(+start + (w * 7 + k) * 864e5), d = t.toISOString().slice(0, 10);
      if (d < first || d > last) continue;
      if (t.getDate() <= 7 && k === 0) {
        el("text", { x: L + w * cs, y: 12 }, svg).textContent = t.toLocaleString("en", { month: "short" });
      }
      const v = cnt[d] || 0;
      const r = el("rect", { x: L + w * cs, y: T + k * cs, width: cs - 3, height: cs - 3, rx: 3.5, fill: step(v), class: "chart-click" }, svg);
      r.onmousemove = (e) => showTip(e, `<b>${d}</b> · ${v} commits<div class="small">Click to view commits</div>`);
      r.onclick = () => { setDateFilter({ start: d, end: d, label: d }); jumpTo("commits"); };
      r.onmouseleave = hideTip;
    }
  }
  if (peakDay) {
    $("#calNote").innerHTML = `Peak day: <b class="mono">${peakDay[0]}</b> with <b>${peakDay[1]} commits</b>. Click any cell to inspect that day.`;
  }
}

function drawWeek() {
  const box = $("#week");
  box.innerHTML = "";
  const g = Array.from({ length: 7 }, () => Array(24).fill(0));
  for (const c of C) {
    const m = c.d.match(/T(\d\d)/);
    const wd = (new Date(c.d.slice(0, 10) + "T12:00:00").getDay() + 6) % 7;
    if (m) g[wd][+m[1]]++;
  }
  const cs = 17, L = 36, T = 16;
  const svg = el("svg", { width: L + 24 * cs + 6, height: T + 7 * cs + 20 }, box);
  const max = Math.max(...g.flat());
  const names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  names.forEach((n, i) => el("text", { x: 0, y: T + i * cs + 12 }, svg).textContent = n);
  for (let hr = 0; hr < 24; hr += 3) {
    el("text", { x: L + hr * cs, y: T + 7 * cs + 14 }, svg).textContent = String(hr).padStart(2, "0");
  }
  let bestSlot = { wd: 0, hr: 0, v: 0 };
  g.forEach((row, i) => row.forEach((v, hr) => {
    if (v > bestSlot.v) bestSlot = { wd: i, hr, v };
    const r = el("rect", {
      x: L + hr * cs, y: T + i * cs, width: cs - 3, height: cs - 3, rx: 3.5,
      fill: v ? `var(--q${Math.min(6, 1 + Math.ceil(5 * v / max))})` : "var(--grid)",
    }, svg);
    r.onmousemove = (e) => showTip(e, `<b>${names[i]} ${String(hr).padStart(2, "0")}:00</b> · ${v} commits`);
    r.onmouseleave = hideTip;
  }));
  const wdTotals = g.map((r, i) => [names[i], r.reduce((a, b) => a + b, 0)]).sort((a, b) => b[1] - a[1]);
  $("#weekNote").innerHTML = `Busiest weekday: <b>${wdTotals[0][0]}</b> (${wdTotals[0][1]} commits) · Peak hour slot: <b>${names[bestSlot.wd]} ${String(bestSlot.hr).padStart(2, "0")}:00</b> (${bestSlot.v}).`;
}

/* ============================================================
   SORTABLE REPOSITORIES TABLE
   ============================================================ */
let repoSort = { key: "n", dir: -1 };
const REPO_ROWS = DATA.repos.map((r) => {
  const cs = C.filter((c) => c.r === r);
  const ds = [...new Set(cs.map((c) => day(c.d)))];
  return {
    r,
    what: DATA.role[r] || "",
    n: cs.length,
    days: ds.length,
    prs: DATA.merges[r] || 0,
    tags: DATA.tags.filter((t) => t.r === r).length,
    a: cs.reduce((s, c) => s + c.a, 0),
    x: cs.reduce((s, c) => s + c.x, 0),
    first: cs.length ? day(cs[0].d) : "-",
    last: cs.length ? day(cs[cs.length - 1].d) : "-",
  };
});

function drawRepos() {
  const max = Math.max(...REPO_ROWS.map((x) => x.n));
  const sorted = [...REPO_ROWS].sort((a, b) => {
    const av = a[repoSort.key], bv = b[repoSort.key];
    return typeof av === "string" ? repoSort.dir * av.localeCompare(bv) : repoSort.dir * (av - bv);
  });
  const cols = [
    ["r", "Repo", ""],
    ["what", "Role", ""],
    ["n", "Commits", ""],
    ["days", "Active days", "num"],
    ["prs", "PRs", "num"],
    ["tags", "Tags", "num"],
    ["a", "+Lines", "num"],
    ["x", "−Lines", "num"],
    ["first", "First", ""],
    ["last", "Last", ""],
  ];
  $("#repoTable").innerHTML = `<table><thead><tr>${
    cols.map(([k, l, cls]) => `<th class="${cls} sort${repoSort.key === k ? " on" : ""}" data-k="${k}">${l}${repoSort.key === k ? (repoSort.dir < 0 ? " ↓" : " ↑") : ""}</th>`).join("")
  }</tr></thead><tbody>${
    sorted.map((x) => `
      <tr style="cursor:pointer" data-repo="${x.r}" title="Click to filter commits to ${x.r}">
        <td><span class="sw" style="background:${color(x.r)}"></span> <b>${x.r}</b></td>
        <td style="color:var(--muted)">${esc(x.what)}</td>
        <td style="white-space:nowrap"><svg width="112" height="12" style="vertical-align:middle"><rect x="0" y="1" height="10" rx="3" width="${Math.max(3, 106 * x.n / max)}" fill="${color(x.r)}"/></svg> <span class="mono">${x.n}</span></td>
        <td class="num">${x.days}</td>
        <td class="num">${x.prs}</td>
        <td class="num">${x.tags}</td>
        <td class="num">${fmt(x.a)}</td>
        <td class="num">${fmt(x.x)}</td>
        <td class="mono">${x.first}</td>
        <td class="mono">${x.last}</td>
      </tr>
    `).join("")
  }</tbody></table>`;

  $("#repoTable").querySelectorAll("th.sort").forEach((th) => {
    th.onclick = () => {
      const k = th.dataset.k;
      if (repoSort.key === k) repoSort.dir *= -1;
      else repoSort = { key: k, dir: typeof REPO_ROWS[0][k] === "string" ? 1 : -1 };
      drawRepos();
    };
  });
  $("#repoTable").querySelectorAll("tbody tr").forEach((tr) => {
    tr.onclick = () => {
      $("#logRepo").value = tr.dataset.repo;
      renderLog(true);
      jumpTo("commits");
    };
  });
}

/* ============================================================
   ROADMAP VELOCITY CURVE
   ============================================================ */
function drawRoad() {
  const box = $("#road");
  box.innerHTML = "";
  const R = DATA.roadmap;
  if (!R.length) return;
  const W = box.clientWidth || 1000, H = 240, L = 44, B = 26, T = 12, Rt = 74;
  const svg = el("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}` }, box);
  const max = niceMax(Math.max(...R.map((v) => Math.max(v.done, v.open))));
  const t0 = +new Date(R[0].d), t1 = +new Date(R[R.length - 1].d) || t0 + 1;
  const X = (d) => L + (W - L - Rt) * ((+new Date(d) - t0) / Math.max(1, t1 - t0));
  const Y = (v) => H - B - (H - B - T) * v / max;
  const st = niceStep(max / 5);

  for (let v = 0; v <= max + 1e-9; v += st) {
    el("line", { x1: L, x2: W - Rt, y1: Y(v), y2: Y(v), stroke: "var(--grid)" }, svg);
    el("text", { x: L - 7, y: Y(v) + 4, "text-anchor": "end" }, svg).textContent = Math.round(v);
  }
  [["done", "var(--live)"], ["open", "var(--accent)"]].forEach(([k, c]) => {
    const lineD = R.map((v, i) => (i ? "L" : "M") + X(v.d).toFixed(1) + "," + Y(v[k]).toFixed(1)).join("");
    const areaD = lineD + `L${X(R[R.length - 1].d).toFixed(1)},${H - B}L${X(R[0].d).toFixed(1)},${H - B}Z`;
    el("path", { d: areaD, fill: c, "fill-opacity": "0.10" }, svg);
    el("path", { d: lineD, fill: "none", stroke: c, "stroke-width": 2.2 }, svg);
    const lv = R[R.length - 1];
    el("circle", { cx: X(lv.d), cy: Y(lv[k]), r: 3.5, fill: c }, svg);
    el("text", { x: X(lv.d) + 8, y: Y(lv[k]) + 4, style: "fill:var(--fg);font-weight:600" }, svg).textContent = `${k} ${lv[k]}`;
  });
  for (let k = 0; k <= 6; k++) {
    const t = new Date(t0 + (t1 - t0) * k / 6).toISOString().slice(0, 10);
    el("text", { x: X(t + "T12:00:00Z"), y: H - 6, "text-anchor": "middle" }, svg).textContent = t.slice(5);
  }
  const cross = el("line", { y1: T, y2: H - B, stroke: "var(--dim)", "stroke-dasharray": "3 3", visibility: "hidden" }, svg);
  const hit = el("rect", { x: L, y: T, width: W - L - Rt, height: H - B - T, fill: "transparent" }, svg);
  hit.onmousemove = (e) => {
    const rect = svg.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (W / Math.max(1, rect.width));
    let best = R[0];
    for (const v of R) if (Math.abs(X(v.d) - x) < Math.abs(X(best.d) - x)) best = v;
    cross.setAttribute("x1", X(best.d)); cross.setAttribute("x2", X(best.d)); cross.setAttribute("visibility", "visible");
    showTip(e, `<div><b>${best.d.slice(0, 16).replace("T", " ")}</b></div><div style="margin:3px 0">${esc(best.s)}</div><div><span class="sw" style="background:var(--live)"></span> done <b>${best.done}</b> · <span class="sw" style="background:var(--accent)"></span> open <b>${best.open}</b></div>`);
  };
  hit.onmouseleave = () => { hideTip(); cross.setAttribute("visibility", "hidden"); };
}

/* ============================================================
   WAR STORIES & LESSONS
   ============================================================ */
let lessonCat = "All";
function renderLessons() {
  const cats = ["All", ...new Set(LESSONS.map((l) => l.cat))];
  $("#lessonChips").innerHTML = cats.map((c) =>
    `<button class="chip${c === lessonCat ? " on" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`
  ).join("");
  $("#lessonChips").querySelectorAll(".chip").forEach((b) => {
    b.onclick = () => { lessonCat = b.dataset.cat; renderLessons(); };
  });
  const rows = LESSONS.filter((l) => lessonCat === "All" || l.cat === lessonCat);
  $("#lessonGrid").innerHTML = rows.map((l) => `
    <div class="card story">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
        <span class="tag accent">${esc(l.cat)}</span>
      </div>
      <h3 style="margin:2px 0 0">${esc(l.title)}</h3>
      <div class="story-symptom"><b>Trap:</b> ${rich(l.symptom)}</div>
      <div class="story-fix"><b>Invariant:</b> ${rich(l.fix)}</div>
    </div>
  `).join("");
}

/* ============================================================
   DONE TIMELINE & RELEASES
   ============================================================ */
function drawDone() {
  const q = ($("#doneQ").value || "").toLowerCase();
  const rows = [...DATA.done].reverse().filter((x) => !q || x.t.toLowerCase().includes(q) || x.d.includes(q));
  $("#doneCount").textContent = `${rows.length} / ${DATA.done.length}`;
  $("#done").innerHTML = rows.map((x) =>
    `<div class="ev"><div class="d">${day(x.d)}</div><div>${rich(x.t.replace(/\*\*/g, ""))}</div></div>`
  ).join("");
}
$("#doneQ").oninput = drawDone;

function initTags() {
  const sel = $("#tagRepo");
  sel.innerHTML = `<option value="">All repos</option>` + DATA.repos.map((r) => `<option>${r}</option>`).join("");
  const draw = () => {
    const q = ($("#tagQ").value || "").toLowerCase();
    const rows = [...DATA.tags]
      .filter((t) => (!sel.value || t.r === sel.value) && (!q || (t.t + " " + t.s + " " + t.d).toLowerCase().includes(q)))
      .sort((a, b) => b.d.localeCompare(a.d));
    $("#tagCount").textContent = `${rows.length} tags`;
    $("#tags").innerHTML = rows.map((t) =>
      `<div class="ev"><div class="d">${day(t.d)} · <span class="sw" style="background:${color(t.r)}"></span> ${t.r}</div><div><span class="tag">${esc(t.t)}</span> ${esc(t.s)}</div></div>`
    ).join("");
  };
  sel.onchange = draw;
  $("#tagQ").oninput = draw;
  draw();
}

/* ============================================================
   COMMIT EXPLORER (with day/chapter filter + load more)
   ============================================================ */
let dateFilter = null;
let logLimit = 200;

function setDateFilter(f) {
  dateFilter = f;
  logLimit = 200;
  renderLog(true);
}
window.setDateFilter = setDateFilter;
window.jumpTo = jumpTo;

function initLog() {
  const sel = $("#logRepo");
  sel.innerHTML = `<option value="">All repos</option>` + DATA.repos.map((r) => `<option>${r}</option>`).join("");
  sel.onchange = () => renderLog(true);
  $("#q").oninput = () => renderLog(true);
  renderLog(true);
}

function renderLog(resetLimit = false) {
  if (resetLimit) logLimit = 200;
  const sel = $("#logRepo");
  const q = ($("#q").value || "").toLowerCase();
  const rows = [...C].reverse().filter((c) => {
    const d = day(c.d);
    return (!sel.value || c.r === sel.value) &&
      (!dateFilter || (d >= dateFilter.start && d <= dateFilter.end)) &&
      (!q || c.s.toLowerCase().includes(q) || c.h.toLowerCase().includes(q));
  });

  $("#datePillWrap").innerHTML = dateFilter
    ? `<button class="chip on" id="clearDateBtn">Date: ${esc(dateFilter.label)} ×</button>`
    : "";
  const clr = $("#clearDateBtn");
  if (clr) clr.onclick = () => setDateFilter(null);

  $("#logCount").textContent = `${fmt(rows.length)} matching commits`;
  const slice = rows.slice(0, logLimit);
  $("#log").innerHTML = `<table><thead><tr><th>When</th><th>Repo</th><th>Hash</th><th>Subject</th><th class="num">+</th><th class="num">−</th></tr></thead><tbody>${
    slice.map((c) => `
      <tr>
        <td class="mono" style="white-space:nowrap">${c.d.slice(0, 16).replace("T", " ")}</td>
        <td style="white-space:nowrap"><span class="sw" style="background:${color(c.r)}"></span> ${c.r}</td>
        <td class="mono" style="color:var(--dim)">${esc(c.h)}</td>
        <td>${esc(c.s)}</td>
        <td class="num" style="color:var(--live)">${c.a ? "+" + fmt(c.a) : ""}</td>
        <td class="num" style="color:var(--accent)">${c.x ? "−" + fmt(c.x) : ""}</td>
      </tr>
    `).join("")
  }</tbody></table>`;

  $("#logMoreWrap").innerHTML = rows.length > logLimit
    ? `<button class="btn" id="loadMoreBtn">Load more (${fmt(rows.length - logLimit)} remaining)</button>`
    : "";
  const more = $("#loadMoreBtn");
  if (more) more.onclick = () => { logLimit += 250; renderLog(false); };
}

/* ============================================================
   SCROLL SPY FOR SIDEBAR NAV
   ============================================================ */
const navLinks = [...document.querySelectorAll("#sidenav .nav-link")];
navLinks.forEach((a) => a.addEventListener("click", () => $("#sidebar").classList.remove("open")));
if ("IntersectionObserver" in window) {
  const io = new IntersectionObserver((entries) => {
    const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    if (!vis) return;
    navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + vis.target.id));
  }, { rootMargin: "-15% 0px -70% 0px" });
  document.querySelectorAll("main section.block").forEach((s) => io.observe(s));
}

/* ============================================================
   COMMAND PALETTE (Cmd+K / Ctrl+K / '/')
   ============================================================ */
let palIdx = 0, palItems = [];
const PAL_ALL = [
  { kind: "Page", t: "Cluster Atlas", s: "Open docs/web/index.html (live topology, services, ZFS planner)", go: () => { location.href = "index.html"; } },
  { kind: "Page", t: "Planned Off-Site Media NAS", s: "Open Atlas #nas hardware matrix & ZFS RAIDZ2 calculator", go: () => { location.href = "index.html#nas"; } },
  ...navLinks.map((a) => ({ kind: "Section", t: a.querySelector("span").textContent, s: "Scroll to " + a.getAttribute("href"), go: () => { location.hash = a.getAttribute("href").slice(1); } })),
  ...CHAPTERS.map((ch, i) => ({ kind: "Chapter", t: `${ch.num}. ${ch.title}`, s: ch.summary, go: () => { activeChapter = i; renderChapters(); location.hash = "chapters"; } })),
  ...LESSONS.map((l) => ({ kind: "War Story", t: l.title, s: `${l.cat} · ${l.fix}`, go: () => { lessonCat = l.cat; renderLessons(); location.hash = "lessons"; } })),
  ...DATA.repos.map((r) => ({ kind: "Repo", t: r, s: DATA.role[r] || "", go: () => { $("#logRepo").value = r; renderLog(true); location.hash = "commits"; } })),
];

function openPalette() {
  $("#palWrap").classList.add("open");
  $("#palIn").value = "";
  palIdx = 0;
  drawPalette();
  $("#palIn").focus();
}
function closePalette() { $("#palWrap").classList.remove("open"); }
function drawPalette() {
  const q = ($("#palIn").value || "").toLowerCase().trim();
  palItems = PAL_ALL.filter((x) => !q || (x.t + " " + x.s + " " + x.kind).toLowerCase().includes(q)).slice(0, 14);
  if (palIdx >= palItems.length) palIdx = 0;
  $("#palList").innerHTML = palItems.length
    ? palItems.map((it, i) => `
      <div class="pal-item${i === palIdx ? " sel" : ""}" data-pi="${i}">
        <div style="min-width:0"><div class="pal-title">${esc(it.t)}</div><div class="pal-sub">${esc(it.s)}</div></div>
        <span class="pal-kind">${esc(it.kind)}</span>
      </div>
    `).join("")
    : `<div class="small" style="padding:18px;text-align:center">No matching entries.</div>`;
  $("#palList").querySelectorAll(".pal-item").forEach((el) => {
    el.onclick = () => { const it = palItems[+el.dataset.pi]; closePalette(); it.go(); };
    el.onmouseenter = () => { palIdx = +el.dataset.pi; };
  });
}
$("#cmdBtn").onclick = openPalette;
$("#mobCmd").onclick = openPalette;
$("#palWrap").onclick = (e) => { if (e.target.id === "palWrap") closePalette(); };
$("#palIn").oninput = () => { palIdx = 0; drawPalette(); };
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    $("#palWrap").classList.contains("open") ? closePalette() : openPalette();
  } else if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
    e.preventDefault();
    openPalette();
  } else if (e.key === "Escape") {
    closePalette();
    $("#sidebar").classList.remove("open");
  } else if ($("#palWrap").classList.contains("open")) {
    if (e.key === "ArrowDown") { e.preventDefault(); palIdx = (palIdx + 1) % Math.max(1, palItems.length); drawPalette(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); palIdx = (palIdx - 1 + Math.max(1, palItems.length)) % Math.max(1, palItems.length); drawPalette(); }
    else if (e.key === "Enter" && palItems[palIdx]) { e.preventDefault(); const fn = palItems[palIdx].go; closePalette(); fn(); }
  }
});

/* ============================================================
   BOOT
   ============================================================ */
renderChapters();
drawDaily();
drawCal();
drawWeek();
drawRepos();
drawRoad();
renderLessons();
drawDone();
initTags();
initLog();
addEventListener("resize", () => { drawDaily(); drawRoad(); });
</script>
</body>
</html>
"""


def main():
    reuse = "--reuse-data" in sys.argv[1:]
    data = load_existing_data() if reuse else collect()
    html = TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(
        f"wrote {OUT}: {len(data['commits'])} commits, {len(data['tags'])} tags, "
        f"{len(data['roadmap'])} roadmap versions, {len(data['done'])} done items"
    )


if __name__ == "__main__":
    main()
