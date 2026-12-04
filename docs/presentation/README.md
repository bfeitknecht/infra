# Presentation: 0xbf Overkill Infrastructure

A [presenterm](https://github.com/mfontanini/presenterm) deck covering the full
architecture, 76-day journey, current state (`v1.115.0`), hard-won lessons, and
the planned off-site ZFS media NAS.

## Files

- `slides.md` — the main 22-slide deck (intro + 21 slides) with speaker notes on every slide
- `theme.yaml` — Claude Code dark theme (warm obsidian `#141413` + terracotta `#d97757`, default)
- `theme-light.yaml` — Claude Code warm-paper light theme (`#faf9f5`) for bright projectors

## Present (nushell)

```nu
# Standard run
presenterm docs/presentation/slides.md

# With speaker notes in a second terminal
presenterm docs/presentation/slides.md --publish-speaker-notes
presenterm docs/presentation/slides.md --listen-speaker-notes

# In Ghostty (font_size scaling in presenterm is Kitty >= 0.40 only)
ghostty --font-size=24 -e presenterm docs/presentation/slides.md

# Export to PDF (needs weasyprint)
presenterm --export-pdf docs/presentation/slides.md
```

To present in a bright room, change `path: theme.yaml` to `path: theme-light.yaml`
in `slides.md`'s front matter (hot-reloads automatically).

## Companion interactive views

- **Atlas:** `just web --serve`, page Atlas — live topology (with Planned NAS overlay), interactive request path tracer, service inspector, ZFS capacity planner
- **Journey:** `just web --serve`, page Journey — 76-day commit history, 12 interactive chapters, heatmap, roadmap velocity, and war stories

## Pacing (~25–30 min)

| Section                                               | Slides | Target |
| ----------------------------------------------------- | ------ | ------ |
| Premise, numbers & hardware                           | 1–4    | 5 min  |
| Immutable OS, placement, gitless GitOps, DAG, 3 tiers | 5–9    | 8 min  |
| Networking, DNS hijack, Gateway/TLS/SSH, SSO/SOPS     | 10–13  | 7 min  |
| Apps, `devil` Kata VM, monitoring & `k8up` relay      | 14–16  | 5 min  |
| 76-day path, war stories & planned off-site NAS       | 17–20  | 6 min  |
| Live demo & Q&A                                       | 21     | open   |
