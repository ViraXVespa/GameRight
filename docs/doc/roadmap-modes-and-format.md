## `gameright doc roadmap <init|pillar|milestone|add|set|list|show|render|check|issues|sync|milestones>`

**New to roadmaps? Read [roadmaps.md](../roadmaps.md) first** — the
worker guide: what a roadmap is here, which mode to choose, and
the everyday loop. This section is the flag-by-flag reference.

A project's roadmap as one file, `design/roadmap.yaml`, that is
easy to create and edit. It holds the plan — the items, their
prose, and the GitHub issues they cite — while each cited item's
state is derived live from the board at generation time. The
progress is rendered dynamically — into the README, into a full
`ROADMAP.md`, and into a live badge — instead of being maintained
by hand in prose. The shape is DepthDriver's proven bespoke
system (its spec items, its generated ROADMAP.md, its mechanical
milestone-state rule), rebuilt as a format any project can adopt.

```bash
gameright doc roadmap init [--mode pillars] [--root <tree>]
gameright doc roadmap milestone --id M1 --title "Core harness" [--root <tree>]   # milestone mode
gameright doc roadmap pillar --id P1 --title "Foundations" [--root <tree>]       # pillar mode
gameright doc roadmap add --id first-piece --title "First piece" --milestone M1 [--needs gpu] [--subgroup rendering] [--want "..."] [--issue 123] [--stretch true] [--root <tree>]
gameright doc roadmap add --id side-quest --title "Side quest" --pillar P1 [--root <tree>]   # pillar mode names the pillar
gameright doc roadmap add --id new-idea --title "New idea" [--root <tree>]   # no group flag: the holding pen
gameright doc roadmap set --id first-piece --issue 123,124 [--root <tree>]   # cite one issue or a comma-separated list
gameright doc roadmap set --id hand-kept --manual "kept by hand — no GitHub board" [--root <tree>]
gameright doc roadmap set --id hand-kept --status done [--root <tree>]   # a manual item's stored status is its state
gameright doc roadmap set --id programme --ahead "two of three batches landed; the issue closes with the last" [--root <tree>]   # state a cited item's ahead state
gameright doc roadmap render [--sync-stored] [--root <tree>]
gameright doc roadmap check [--root <tree>]
gameright doc roadmap issues [--repo owner/name] [--root <tree>]   # read-only drift read: the summary by default (counts per kind and per group), one group's drift under --milestone/--pillar <id>, every drift line under --all
gameright doc roadmap sync [--dry-run] [--repo owner/name] [--root <tree>]   # pull GitHub state into the source
gameright doc roadmap milestones [--dry-run] [--repo owner/name] [--root <tree>]   # adopt the groups as native GitHub milestones
```

**The first choice is the mode.** A roadmap is one shape or the
other, declared by its `mode:` line (absent means milestones):

- **`mode: milestones`** — the groups are milestones, worked
  primarily in sequence (M1, then M2, then M3) toward the final
  milestone by the end of the roadmap period. Items name theirs
  with `milestone:`. Choose it when the work is a path: each
  stage unlocking the next, a deadline at the end.
- **`mode: pillars`** — the groups are pillars, worked across
  simultaneously; completing all of them by the end of the
  period is the goal. Items name theirs with `pillar:`; there is
  no milestone layer. Choose it when the work is a front:
  parallel themes with no real sequence between them.

The shapes do not layer. The #118 shape — milestones carrying a
`pillar:` field, pillars as a layer over milestones — was
retired in model v3: such a source is refused in plain words
naming the conversion, never silently reinterpreted.

**Which tree `--root` defaults to.** Like every tree command in
the CLI, the default root is the project tree the working
directory stands in: the nearest ancestor of the current
directory (itself included) carrying a project marker — a `.git`
entry, a `design/` folder, a `project.godot` file, or the
changelog layout (`CHANGELOG.md` beside a `changelog/` folder).
Run a
roadmap command from anywhere inside your tree, root or nested
subdirectory, and no `--root` is needed, pip-installed or not.
Outside any project tree the command refuses in plain words,
naming the markers it looked for, rather than guessing a root —
an invented root once made these commands read (and `init`
write) a venv's `site-packages` as if it were a project
(issue #137). `--root` always wins when given; the workflows
`gameright setup ci` generates pass `--root .` so CI never
depends on where it happens to stand.

**The format** is a strict block-style subset (the routes.yaml
discipline — this repo is stdlib-only, so there is no YAML
library; anything outside the subset is a plain-words refusal
naming the line):

- **Top lines** — `mode:` as above, plus optional `start:` and
  `deadline:` dates (YYYY-MM-DD) giving the roadmap a period
  (see deadlines and pace, below).
- **The groups** — a `milestones:` or `pillars:` map of group id
  → what the group brings, as a plain `M1: title` line, or the
  nested shape (`M1:` with `title:` under it) when the group
  carries extras: `stretch: true` (the group is bonus work
  beyond the plan) and/or a display-only `by: YYYY-MM-DD` target
  date. Group extras are set through the group actions:
  `milestone --id M1 --stretch true --by 2026-02-01` (no
  `--title`, which is what makes it an update, not a create).
- **`items:`** — one item per piece of work with `id` (lowercase
  kebab), `title`, its group (`milestone:` or `pillar:`, by
  mode), `status`, and optional `needs`, `group`, `stretch`,
  `want` (long text as a folded `>-` block), `issue` (the GitHub
  issue number the item tracks — or a comma-separated list of
  numbers), `manual` (the reason an item citing no issue is
  kept by hand), and `ahead` (the stated evidence: the evidence a
  cited item's stored status rests on when it stands ahead of
  the state its issues derive). Statuses are `planned`,
  `in-progress`, `done`, `pending-verification`; an absent
  status means planned. For a cited item the stored status is
  only the offline fallback: at generation time the item
  derives `done` when every cited issue is closed,
  `in-progress` when some are closed, and `planned` when none
  is. For a `manual:` item the stored status is the declared
  state. `check` fails an item that cites no issue and is not
  marked `manual:` with a reason. A cited item carrying
  `ahead:` whose stored status stands ahead of its derived
  state — a programme mid-flight whose single issue closes
  only at the end — is the one exception to derivation: the
  stored status is honored as the item's state, the render
  and the check name the item with its stated evidence, and the
  diagnosis carries it as its own class (standing, named, not
  a defect), apart from the board-moved divergence the sync
  bridge remedies. `done` is the board's word alone: no
  stated evidence makes an item done over an open cited issue,
  and a stored status the board has caught up with derives
  as usual.
- **The holding pen** — an item with **no group** is in the
  holding pen: the landing spot for new issues and findings that
  come up along the way, before anyone decides which group they
  belong to. It renders as its own section in the README block
  and in `ROADMAP.md`, and its items count in **no** group's
  progress — the overall line counts them separately ("…and N
  in the holding pen"), and that count is the pen's *unfinished*
  items only: finished pen work is noted beside it ("…and 1 in
  the holding pen (4 done)"), never presented as outstanding.
  Assigning one is a `set --milestone` (or
  `set --pillar`) away; an empty group flag on `set` moves an
  item back.
