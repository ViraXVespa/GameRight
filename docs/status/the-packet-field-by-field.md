## The packet, field by field

Top level: `requester`, `mode`, `generated_at`, `clocks`,
`tool`, and `repos` — one section per watched repo:

- `clocks`: the report format's opening pair, computed by the
  packet itself. `clocks.deadline` is the countdown to the
  nearest future deadline among the watch's declared
  `deadlines:` — `{state: "live", name, at, remaining_seconds,
  remaining}` with `remaining` in the format's `hh:mm:ss` shape
  (hours unbounded) — or a named absence: `{"state":
  "none-declared"}` when the config declares none, `{"state":
  "all-passed", "nearest_past": {...}}` when every declared
  deadline has passed. Never a fabricated zero.
  `clocks.since_last_report` measures from the requester's
  pre-advance watermark — the previous run's start, read before
  this run moves it — as `{state: "measured", seconds, elapsed,
  previous_run_at, source}`, the `source` naming the state file
  it read; a requester's first run carries `{"state":
  "first-run", "source": ...}` instead.
- `tool`: the running package's own provenance — the per-repo
  discipline extended to the tool itself (issue #566).
  `{package, version, published, releases_behind, state}`:
  `version` is the `gameright` that produced the packet;
  `published` is the current published version of the
  `gameright-core` dist, read from PyPI in the same run, or
  `null` when the read failed. `state` is `current` (the
  running version is the published one; `releases_behind` is
  a stated 0, never an omission), `behind` (`releases_behind`
  counts the published releases between the running version
  and current), `ahead` (a build newer than the published
  line — the lag is 0 and the build is named as not a
  published release), or `unknown` (the published figure was
  not read; `releases_behind` is `null` — the distance is
  named as unknown, never a fabricated zero). The packet
  run's summary and the report render both print the section
  as one sentence — `gameright 0.2.0 — 4 published releases
  behind current (0.3.2).` — so the lag is named wherever the
  output is read. When the published read failed because the
  network is unreachable, the section also carries
  `posture: "offline"` and its sentence names the posture —
  the run's one statement of the condition its other
  reachability degradations (the gauges' unmeasured board
  reads, setup install's unread published line) share as
  their cause, each naming the posture in the same words
  where it degrades (issue #948). A read that fails for
  another reason carries no posture: it is named when it is
  the cause, not as a guess at one.

- `issues.new` / `issues.closed`: `{number, title}` lists for
  the window, with `new_count` / `closed_count` beside them, and
  `issues.remaining_open`: the current open count. These are the
  report's *New Issue*, *Issues Closed* and *Remaining Issues*.
- `prs.merged`: PRs merged in the window (`prs.merged_count`) —
  the report's *PRs Merged*. `prs.open`: every currently open
  PR — the stall-watching list behind *Active Work*.
- `roadmap` (only when read, see below): `done` / `total` /
  `percent` over the items that count, `holding_pen`
  (`items`, `done`), `stretch` (`items`, `done`, and `phase` —
  whether the plan is complete and stretch work has joined the
  counts), plus `start` / `deadline` and a structured `pace`
  read (state — ahead / on-pace / behind / no-pace-yet /
  deadline-only states — with `by_pieces`, `eta`,
  `days_remaining`, `needed_per_day` as they apply). These feed
  the report's *Roadmap Progress* and Progress lines.
- `roadmap.checkout`: the provenance of the copy the roadmap was
  read from — `versioned`, and for a git checkout its `head`
  short sha, its `branch` (`null` when HEAD is detached), and
  `roadmap_dirty`, whether the roadmap file itself has
  uncommitted changes. The per-repo summary line names it too
  (`— checkout main@5b8e61f, clean`). See the roadmap read,
  below.
- `roadmap.github` (in github read mode, instead of
  `roadmap.checkout`): the provenance of the GitHub copy —
  `ref`, the repo's default branch, and `sha`, the blob sha the
  API returned for the roadmap file. The summary line names it
  too (`— github main@1a8e1eddb513`). The two keys never appear
  together, so a GitHub read cannot be mistaken for a checkout
  read.
- `roadmap.derivation` (only when the roadmap cites issues):
  whether the counts above were derived from the board —
  `{"state": "live", "changed": [...]}` naming the items whose
  derived state differs from the source's stored status, or
  `{"state": "source-state", "reason": ...}` when they were
  not. The summary line carries the same statement in words
  beside the provenance. See derivation, below.
- `doors` (only when the repo carries a readable map — see
  the door axis, below): the section's counts resolved by
  door: `counts` per door, `exceptions` per exception class,
  and the `unaddressed` remainder — the three buckets
  partition the section's own counts exactly. Each carried
  brief (`issues.new` / `issues.closed` / `prs.merged` /
  `prs.open`) also gains an `address`: its door, or `""`
  where the line stands in another bucket. The summary line
  prints the axis in compact form (`; by door: …`).
- `notes`: plain-words notes (e.g. why a roadmap was not read).
- A failed repo's section is `{repo, read: "failed", problem}` —
  and nothing else.
