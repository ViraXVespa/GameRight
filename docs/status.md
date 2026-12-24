# Status packets: progress reports without the manual tracking

Part of [GameRight](../README.md). `gameright status packet`
polls a pool of watched GitHub repos and writes one tight JSON
packet holding everything a status report needs: per repo, the
issues created and closed since the last run, the issues still
open, the PRs merged since the last run, the PRs currently open,
and — where the repo carries a GameRight roadmap — its progress.
The coordinator (or the timer job) runs the tool; the report is
written from the packet, not from memory and re-derivation.

## The loop

1. **Configure** (optional): name the watched repos in the
   watching tree's `design/status.yaml` — or skip the file and
   pass `--repo` on each run.
2. **Run**: `gameright status packet` (from the watching tree, or
   with `--root`). It prints a one-line summary per repo and
   writes the packet file.
3. **Report**: read the packet and write the status report from
   its fields (the mapping is below). Nothing else needs looking
   up. Where the report wiring is configured (deadlines, a
   checkpoint, a bullets file — see *The wired report*, below),
   `gameright status report` does steps 2–3 in one run and
   prints the finished report.

## Configuring the watch

`design/status.yaml` is written in the routes.yaml subset — block
style, two-space indents, no YAML library involved:

```yaml
requesters:
  hub:
```

This is the same example `gameright status about` prints, from
the one copy the tool itself carries; a test runs it through the
config parser, so the block cannot drift from the shape the tool
accepts. (The example declares the hub profile alone: what a
profile may declare — its mode, its read, and its pool, the
pool as a flow list on a single line, which the parser
carries, never folded over two lines — stands in words in the
key list below, and the worked config further down carries a
profile's full shape. The example declares no top-level
`repos:` pool either; that shape stands in words there too.)

A tree that reads roadmaps from local checkouts declares them
under `checkouts:` — a map of repo to the checkout's path, an
entry for any repo, watched or not:

```yaml
checkouts:
  acme/widgets: ~/workspace/widgets
```

- `--requester <name>` selects a profile. A name with no saved
  profile still works: it watches the default pool, under its
  own watermarks. `--repo owner/name` (repeatable) overrides the
  pool for one run; `--mode` overrides the output mode; `--read`
  overrides the roadmap read source for one run.
- A malformed config is a plain-words refusal before anything is
  written, and an empty pool refuses too — the tool never reports
  success over an empty universe.

## Watermarks: whose window is it?

The tool's only state is `design/status-watermarks.json`: for
each (requester, repo), the instant that requester's last
successful read finished (the stamp rule, issue #961 — see
*The Status Update flow*, below). The packet's per-repo
`window` names the `since`/`until` its deltas cover, and the
`until` is that repo's own read finish, so windows tile.

- **Per requester.** One agent's pull never consumes another
  agent's delta: the hub's report, a timer job, and a repo chat's
  own check each track their own window.
- **Anti-silent-loss.** A repo whose GitHub read fails does not
  advance its watermark — the next run re-covers the gap — and
  its packet section says `read: failed` with the problem in
  plain words. It never carries fabricated zero counts. In
  github roadmap mode the same rule covers the roadmap read: a
  failed one holds the watermark while the repo's issues and
  PRs still land in the packet.
- **First runs are baselines.** A requester's first packet for a
  repo reports the snapshot (open issues, open PRs, roadmap) with
  empty delta lists; deltas count from that run on.
- **The roadmap memory.** Beside the watermarks, the state
  remembers each repo's last-read roadmap figures (`roadmaps`:
  per requester and repo, `done` / `total` / `percent`), written
  in the same save that advances the watermarks — the baseline
  the report's *Roadmap Progress* delta measures from. State
  version 2 carries both halves; a version-1 state (watermarks
  alone) still reads, as an empty memory.
- **The run stamp.** Beside both, the state carries each
  repo's run stamp (`stamps`, from state version 3): the run
  time, the head identity the roadmap was read at, the
  citation fingerprint the derivation stood on, each cited
  item's derivation outcome, the derivation entry as a whole,
  the run's board map, and the section the run built. A later
  run whose light probes find every input unchanged — the
  roadmap source identity, no issue or PR record touched
  since the stamp, the repo's open count, and the cited
  issues' states re-read directly — reuses the stamped
  section instead of repeating the full read, and the packet
  names the stamp it reused (time + sha) wherever it reuses
  one; a run that does read in full still reuses the stamped
  derivation when the head and the citation fingerprint
  match its own. A derivation failure stamps like any other
  outcome, so it is paid once per change, not once per run.
  A probe that cannot answer counts as *changed*, never
  *unchanged*, and a malformed stamp is no stamp.
- `--dry-run` builds the packet and prints the summary but
  writes nothing — no packet file, no watermark movement.

## Output modes: rolling or archive

The packet content is identical either way; the mode governs
only persistence.

- **Rolling** (the default): one file, `status-packet.json` in
  the watching tree, always holding the latest run.
- **Archive**: one stamped file per run under `status-packets/`
  (`<requester>-<YYYYmmdd-HHMMSS>.json`), retained — the mode
  that makes timer-driven progress reports browsable over time.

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

## The roadmap read

The roadmap half reads the repo's own `design/roadmap.yaml`.
Where the text comes from is the watch's **read source**:

- **`read: checkout`** (the default): from the local checkout
  named in `checkouts:`. No checkout configured: the section is
  omitted and a note says so. This is the mode for offline use
  and for roadmap work that is not pushed yet.
- **`read: github`**: from the repo's default branch on GitHub,
  through the same `gh` CLI as the issue/PR reads. No local
  checkout is consulted at all, so a stale or missing one cannot
  freeze the numbers — the failure this mode answers is a hub
  checkout silently reporting an old roadmap as current. A
  `checkouts:` entry for a repo read this way is unused, and
  the packet's section notes say so.
- **`read: db`**: from the signal domain's prepared views on
  PostgreSQL — `standing_status_issues`,
  `standing_status_pull_requests`, and
  `standing_status_documents` (issue #1845). The window
  counts, the roadmap derivation, and the door counts are
  read from those views. Provenance names the database and
  the time it was read (`db <database>@<read time>`), the way
  a GitHub read names `github main@<sha>`. The connection
  string never stands in this file. `db.deployment` is the
  path of the signal deployment; the packet reads that
  deployment's journal when the journal is PostgreSQL. A db
  read that cannot answer — a view that did not answer, a
  row with no `opened_at`, a closed issue with no `closed_at`,
  a merged pull request with no `merged_at`, or a document
  listing that carries no design documents — fails named in
  the run's output. It does not fall back to a stamp or a
  carried figure, and it does not call `gh`. A listing that
  answered and omits `design/roadmap.yaml` omits the roadmap
  section; one that omits `design/routes.yaml` omits the door
  axis. An empty roadmap body, or a roadmap outside the
  summary subset, is a named note and holds the watermark.
  The checkout and github reads are unchanged.

The source is layered like the output mode: `--read` wins for
one run, then the requester profile's `read:`, then the config's
top-level `read:`, then the `checkout` default. The top-level
`read:` may instead be a map — a `default:` entry plus one
entry per repo — for a pool that mixes the two:

```yaml
read:
  default: github
  acme/widgets: checkout
```

Either way, the summary mirrors the roadmap model's counting
(the plan counts; stretch joins only in the stretch phase; the
pen never counts), computed by one small summary reader in
core — one parser. Checkout and github are the two file
transports; `db` is the third, and it feeds the same reader
from the document view. A source outside the subset
degrades to a note, never a guessed count. The reader mirrors
the model's derivation too (below), and the mirror is pinned
rather than trusted: the doc toolset's test suite runs shared
roadmap fixtures through both readers and asserts the same
derived verdicts. A repo with no
roadmap file — in its checkout, or on GitHub, or, on a db
read, when the document listing that answered does not carry
`design/roadmap.yaml` — omits the section silently: the repo
has no roadmap, and the packet carries no placeholder for one.

Because a read always stands on some copy, the packet says
which copy. A checkout read carries `roadmap.checkout`
provenance — the checkout's git HEAD short sha and branch, and
whether the roadmap file itself has uncommitted changes (the
dirty scope is the roadmap file, not the whole tree: the packet
reads exactly that file, so unrelated work in progress
elsewhere does not make its numbers stale). A stale or wrong
checkout wired into `checkouts:` is therefore visible in the
packet itself, in the JSON and in the summary line, instead of
reporting old progress under a clean PASS. A checkout that is a
plain folder without git reports `versioned: false` — the
section still works, the signal just says what it is — and a
git probe that fails degrades the provenance fields to `null`
(unknown), never the section with them. A GitHub read carries
`roadmap.github` provenance instead — the default branch's
name and the blob sha the API returned — under a different key,
so the two sources cannot be mistaken for each other.

A failed GitHub roadmap read (no network, `gh` not signed in)
degrades that repo's roadmap section to a note and holds the
repo's watermark, exactly like a failed issue/PR read: the
packet still carries the repo's issues and PRs, and the next
run re-covers the window.

### Derivation

The counts are derived, not trusted from the source — the same
model `gameright doc roadmap` computes with. An item citing
issues (`issue: 123`, or a list, plus any "also cites #N"
clauses in its `title`/`want` prose — the multi-issue
convention some roadmaps record there, collected with the
doc reader's strict list rule: numbers joined by commas,
"and" or "&", where a #N after other prose words is a
mention, not a citation) takes its state from the board:
done when every cited issue is closed, in progress when
some are, planned when none is. A `manual:` item keeps its declared
state; the stored `status:` of a cited item is only the
fallback for when no derivation stands behind the figures.

Derivation runs in **github read mode**, where the roadmap
text and the issue states come from the same GitHub universe
in the same run: the states are the packet's own issue read of
the repo, no second read is made. In **checkout read mode**
the text is a local copy whose relationship to the live board
is exactly what is unmeasured, so nothing is derived there.
And a cited issue missing from the run's issue read — it may
not exist, or the read was partial — degrades the whole
derivation: a partial read is no read, never half a derivation
presented as whole.

Either way the section says which happened. A derived section
carries `roadmap.derivation` as `{"state": "live", "changed":
[...]}` and the summary line appends doc's own line — "state
derived live from GitHub issues: …" — after the provenance.
An underived one carries `{"state": "source-state", "reason":
...}` and the line reads "state NOT derived: …; the state
shown is the source's stored status — source-state,
UNMEASURED against the board", so the `main@<sha>` provenance
beside it never silently covers a figure that was not derived.
A roadmap citing no issues carries no `derivation` entry at
all: there is nothing to derive and nothing to confess.

## The door axis

Beside the roadmap, the packet reads the repo's own map —
`design/routes.yaml` and, where the repo carries one,
`design/code-map.md` — through the same transport as the
roadmap read (the default branch in github mode, the
configured checkout otherwise), and derives an address for
every work line the repo's section carries (issue #1228).
The witnesses are the derivation grammar's own, in the form
this read can see: an issue's address comes from the
derivation record standing in its body — `Row (predicted):
<row>` joined to its door through the routes' declared
`systems:` join, `Row: none — door:<name>` naming a door
outright, `Row: none — <reason>` naming an exception class
that stands as the line's area — and a PR's address is
measured from its files, the majority code-map row's joined
door, or the door whose own doc the PR amended. A record
naming a row or a door the map does not declare is a miss:
the line stands unaddressed and the axis lists the miss,
naming the issue and what it named. The counts partition
exactly — every counted line lands under one door, one
exception class (a declared doorless row counts under
`doorless`), or the unaddressed remainder — and the axis
carries its map's provenance (`map`: the transport, and in
github mode the two files' blob shas), so which copy of the
map the addresses derive from is part of the packet.

The axis is additive: a repo GitHub (or its checkout) shows
carrying no `routes.yaml` carries no `doors` section and no
note — it simply has no map — and a map read that fails
earns a note on the section, never a failed read and never
a held watermark. A repo carrying routes but no code-map
derives door records and doc-file doors; its row records
stand unaddressed, there being no declared rows to judge
them against.

## Honest degradations, and the MCP note

Reads go through the `gh` CLI. No `gh`, no network, or an
unreadable repo degrades that repo's section only; if every repo
fails, the run's status is INFO (the packet still records the
failures) — never a PASS over nothing. `gh` is an optional dep
for exactly this reason (`gameright prove deps` reports it).

Over MCP, `status packet` classifies as a **write** — it writes
the packet file and moves watermarks — except `--dry-run`,
which writes nothing and classifies as a read. `status report`
classifies as a **write** the same way: it generates a packet.
`status active-check` and `status mechanism-check` (below)
classify as **read**s: they write nothing and move no
watermark.
See [core.md](core.md) for core's other commands.

## The wired report: `gameright status report`

The report itself — Vira's fixed template, the two clocks over
Active Work, Completed Work, the By Door section and the
Progress lines — is
rendered by `gameright status report`, so the coordinator's
one hand-written input is the bullets. One run generates the
packet through the packet's own code path (watermarks advance
exactly once, exactly as a packet run's do) and renders from
three inputs only: the fresh packet, the driver checkpoint's
Active Work block, and the bullets file. The By Door section
renders from the packet's own door axis: one line per door
the axis carries for a repo, in the packet's order, then the
axis's unaddressed line; a repo whose section carries no
axis prints its Unaddressed line alone, from its own totals.

The wiring lives in the same `design/status.yaml`, layered like
the read source — a requester profile's declarations win over
the top level's:

```yaml
mode: rolling
read: github
repos:
  - ViraXVespa/DepthDriver
  - ViraXVespa/WhatDwellsBelow
  - ViraXVespa/GameRight
requesters:
  hub:
    mode: rolling
    read: github
    repos:
      - ViraXVespa/DepthDriver
      - ViraXVespa/WhatDwellsBelow
      - ViraXVespa/GameRight
    deadlines:
      game release: 2027-01-01 00:00 America/Chicago
    checkpoint: ~/workspace/goals/dd-program/hidden_files/driver-checkpoint.md
    bullets: ~/workspace/coordination/status-bullets.md
```

A requester on the signal chain declares `read: db` and
names the deployment directory. The connection string does
not stand here. The retired `signal: mode: shadow` leaves
that profile in the same act. The watching tree's
`design/status.yaml` is not a file in this repo, so the
re-point is this shape:

```yaml
read: db
db:
  deployment: <path>
requesters:
  main:
    read: db
    db:
      deployment: <path>
```

- **`deadlines:`** — a name → instant map. An instant is
  ISO-8601 with its UTC offset (`2027-01-01T00:00:00-06:00`),
  or a local time with its IANA zone named after it
  (`2027-01-01 00:00 America/Chicago`); a bare local time names
  no instant and is a config refusal. The packet counts down
  to the nearest future one.
- **`checkpoint:`** — the driver checkpoint's path. The
  report lifts Active Work from its machine-lifted block, and
  only from there:

  ```
  ## Active Work (machine-lifted — gameright status report)
  - DepthDriver - <the work being done>
  - WhatDwellsBelow - <the work being done>
  ```

  One line per active worker or stream, in the driver's own
  order; the renderer numbers them from 1. The block is
  lifted, never scraped — nothing else in the checkpoint is
  read.
- **`bullets:`** — the one hand-written input: per-repo
  sections, a `## <Repo>` heading (the repo's display name)
  over `- <bullet>` lines, naming that repo's notable work for
  the period. A repo with no section renders no *Notable Work*
  block, the template's own rule; a configured file that does
  not stand yet reads as no bullets anywhere.
- **`mechanisms:`** — a kind → command map naming the
  substrate readers the checkpoint mechanism gate (below)
  resolves against: the laptop queue's status command under
  `queue:`, a cron listing under `cron:`, a running-worker
  listing under `worker:` (each of the latter two printing
  its live set, one entry per line). Layered like
  `deadlines:` — a profile's map replaces the top level's
  whole. A kind with no declared command is not an error:
  the gate reports references to it as unverified, in plain
  words, rather than standing behind a name it cannot check.
- **`gates:`** — the approval-gates registry's path, read
  by the gates check (below). Layered like `checkpoint:` —
  a profile's path wins over the top level's. Undeclared,
  the check reads `gates.md` at the watching tree's root,
  and `--registry` names the file directly for one run.

Every field is sourced, or the render refuses in plain words
naming what is missing — a report that prints a blank or a
stale figure in the template's shape is worse than none. The
input files are validated *before* the packet is generated, so
a broken checkpoint or bullets file never consumes a delta
window: no checkpoint configured, a checkpoint that is not a
file, a block absent, empty or carrying a line that is not an
entry, a bullets section naming an unwatched repo or a line
that is not a bullet. What only the run can decide is refused
after generation, and the refusal says the packet stands: a
repo whose read failed, a repo carrying no roadmap section, a
clock the packet could only name as absent (no deadline
declared, every deadline past, a baseline run's missing
since-last-report span), and a *Roadmap Progress* delta whose
prior figure was never recorded — that one is self-healing,
because the run that hits it records the current figure in the
state's roadmap memory, and the next report carries the delta.
On a baseline run the delta is 0 by the baseline's own
definition: deltas count from that run on.

## The Status Update flow: `gameright status populate` and `gameright status generate`

The wired report above is one run doing two acts. The Status
Update flow (issue #961) is the Author's own shape for the
same report, split into the two requests she specified:

1. **`gameright status populate`** — the reading. Populate
   validates the wired inputs first (the checkpoint, exactly
   as the report validates it, so a broken input never
   consumes a window), then performs the packet read with
   the report's cross-checks riding. The watermarks advance
   at populate — to each repo's own read finish, the stamp
   rule below — and populate writes the flow's files under
   `status-flow/` in the watching tree: the **staging file**
   (`staging-<requester>.json`: the packet, the checkpoint's
   Active Work entries, and the roadmap memory as it stood
   before the read — everything the composition needs) and
   **one PR report file per tracked repo**
   (`prs-<requester>-<Repo>.json`: its window and the PRs
   merged inside it; a repo whose read failed carries its
   problem there instead of an empty list).
2. The caller reads the PR report files and writes the
   notable work into a **notables file** of its own —
   JSON, per-repo separated:
   `{"repos": {"owner/name": ["<bullet>", ...]}}`.
3. **`gameright status generate`** — the composition.
   Generate reads the staging file and the notables file
   (`--notables <path>`; `--out <path>` overrides where the
   report lands) and writes the report as a file
   (`status-flow/report-<requester>.md`) the caller edits
   and returns verbatim. Generate never opens the watermark
   state: a report can be regenerated against the same
   window without consuming the next one.

The composed report follows the **composition rule**: it
carries live state — the two clocks, Active Work, the
Completed Work counts, the live check findings — and
standing history as counts. The claims ledger renders
composed here: live collisions are named (repo, issue, both
agents, never the claim comments' own text), and the
lapsed, released and malformed claims stand as one counts
line whose enumeration lives in the ledger's detailed
output (`gameright status claims-check`). The standing
`status report` keeps the ledger's full lines; the flow's
report is the delivered surface, and the delivered surface
carries what is live.

**The stamp rule** (the Author's amendment, 2026-12-17):
the watermark stamp is taken when the reading finishes —
each repo's watermark advances to the instant its own read
(board and roadmap) completed — so consecutive windows tile
exactly: no interval falls between two measurements, and
none is claimed by both. The since-last-report clock
measures from the previous read's finish, a true
report-to-report interval, not the machinery's internal
gap between a run's start and its own packet. A repo whose
read fails still does not advance (the anti-silent-loss
rule above stands unchanged); only the stamp's placement
moved, from the run's start to the read's finish.

Both requests are MCP **writes**: populate writes its
files and moves the watermarks; generate writes the report
file. Populate's `--dry-run` builds the staging in memory
and writes nothing.

## The bullets gather: `gameright status bullets-gather`

The report's one hand-written input is the bullets file —
and until this command, the bullets were the one part of the
report with no gather behind them: everything else is derived
by a tool from a named source, while the bullets were composed
from the narrator's memory of what crossed the desk, with no
provenance. A figure in them could be right only by the
accident of a correction arriving before they were written.
`gameright status bullets-gather --requester <profile>`
assembles the period's raw material and prints a per-repo
draft brief the hand then edits into bullets:

```
gameright status bullets-gather --requester hub
```

The window is the last packet run's — the per-repo windows
the packet itself recorded (its pre-advance watermark to its
run instant) — and the gather runs against that run's packet
output, so the bullets and the counts share one read. It
generates no packet, writes no file and moves no watermark:
two runs over one window return the same brief, and a later
packet run's window is exactly what it would have been had
the gather never run. In rolling mode it reads the tree's
`status-packet.json`; in archive mode, the requester's
newest packet under `status-packets/`. A packet standing for
another requester, or none standing at all, is a named gap,
never a silent empty brief.

Three sources stand behind the brief, each item carrying
its source on its face:

- **The packet's lists** — each watched repo's merged PRs,
  closed issues and new issues from the packet's sections,
  grouped under that repo. A repo whose packet section
  records a failed read contributes a gap, not material; a
  baseline run's empty delta lists are noted as the
  baseline's own shape, not dressed as a quiet period.
- **The receipts batches** — the batch files the watch
  declares under **`receipts:`** in `design/status.yaml`:
  a list of paths, one per desk channel, layered like
  `claims:` (a profile's list replaces the top level's
  whole). A batch file's contents are that desk's receipts
  for the period by the channel's own accumulation
  discipline — a batch holds what gathered since the desk's
  last successful send, the same window the receipts check
  gates on. Each paragraph stands in the brief whole,
  grouped under the watched repo it names first, or under
  the brief's untied material when it names none.
- **The checkpoint's Completed Work block** — the driver
  checkpoint's machine-lifted completed-work record, at the
  `checkpoint:` path the watch already declares, lifted in
  the same shape as its Active Work block and never scraped
  from the checkpoint's prose:

  ```
  ## Completed Work (machine-lifted — gameright status bullets-gather)
  - DepthDriver - <the work that landed>
  - WhatDwellsBelow - <the work that landed>
  ```

The discipline the gather mechanizes is the report's own
provenance rule, extended to its last hand-written field:
**a bullet may only state what the gather surfaced** —
anything the narrator knows that the gather did not surface
is either added to the gather's sources or left out, because
memory is not a source. A declared source that cannot be
read — a missing batch file, a checkpoint with no Completed
Work block, a packet that is not the requester's — stands
in the brief's gaps, named with its problem, never as an
empty section presented as complete. A watch that declares
no `receipts:` or no `checkpoint:` simply has no such
source; the brief's header names the sources that stood,
so the absence is on its face either way. The gather
drafts; it does not write the bullets — the bullets file
stays the hand's, edited from the brief.

## The Active Work cross-check: `gameright status active-check`

The block the report lifts is hand-written prose in the
checkpoint, and a rendering can only lift it — it cannot say
whether the boards agree with it. The cross-check compares
the block with the watched boards, in both directions: every
stream the block names must have **live work** on its board,
and every stream with live work must be named. Live work is
defined mechanically, so the check never stands on a
judgment: a stream's repo has at least one open PR, or at
least one open issue carrying a live claim. A claim is a
comment in the contributor protocol's §3 grammar — it opens
with `/claim` and carries `Agent:` / `Row:` / `Date:` lines
— and it is live while the protocol's expiry leaves it
standing: a claim with no PR and no progress note within 48
hours lapses. The check measures the progress-note half from
the board (the standing claim's last activity is the later
of the claim itself and any comment standing after it on the
issue); the PR half is the named simplification — a claim
kept alive only by a PR, with no comment activity inside 48
hours, reads as lapsed here, because PR linkage is the
claims ledger's computation, not this check's. A holder's
release is likewise not parsed here — the release grammar
stands in the claims ledger, and this check, which asks
only whether a stream has shown live work, still reads a
released claim live until it lapses. The exact reader is
the ledger; this reader stays loose, and says so.

The check runs in two forms over the same inputs:

- **Inside `status report`.** The report hands the block's
  entries to the packet build, which computes the verdicts
  from its own repo read plus one claims read per repo and
  records them as the packet's `active_work` section —
  per-stream verdicts, the open-PR and live-claim counts
  behind them, and the read's provenance. The rendered report
  prints the agreement in its Active Work area when the block
  and the boards agree, and one plain-words line per failing
  stream when they do not; the render stands either way,
  because the report is the surface the finding belongs on,
  and the run's fields carry the check's state
  (`active_check`, `active_problems`) for a caller gating on
  it. The check consumes no delta window of its own — it
  reads only, and the run's watermark movement is the
  packet's, exactly as a run without the check moves it.
- **Standalone.** `gameright status active-check` reads the
  configured checkpoint and the boards, writes nothing,
  moves no watermark (the state file is never opened), and
  fails on a mismatch or on a board it could not read, so the
  driver or the heartbeat can gate on its exit. Its input
  refusals are the report's: a config problem, no checkpoint
  configured, a checkpoint that is not a file, a block
  absent, empty or malformed — each named before any board
  is read.

Neither form passes silently or vacuously: a repo whose read
failed is a named unknown in the section, never a zero, and
nothing named with nothing live anywhere is the named
**idle** state, stated as such.

## The checkpoint mechanism gate: `gameright status mechanism-check`

The cross-check judges the block; this gate judges the
checkpoint's **next steps**. The house rule (R6) is that
every next step names a live mechanism — a running worker, a
cron, a queue job, another named, checkable live thing — and
that a mechanism-less next step is a defect to report, not a
state to note. The gate mechanizes the rule the heartbeat
used to enforce by eyeball.

A next step is a line opening `Next step ... :` — the
checkpoint writes `Next step (live mechanism): <text>`, one
per program under its `## ` heading, and the heading is the
step's recorded context. The checkpoint's prose stays
hand-kept; the gate judges only the step lines' mechanism
references:

- A **board reference** (`#NNN`, or `owner/repo#NNN`)
  resolves against the watched boards through `gh`: open is
  **live**; closed or merged is **spent** (the named thing
  finished, so the step as written stands on nothing live);
  on no watched board is **unresolved**; a board that could
  not be read leaves the reference **unverified**, never
  absent.
- A **queue**, **cron** or **worker** reference resolves
  against the substrate command the config declares for its
  kind under `mechanisms:` (see *The wired report*, above):
  the queue's status output is read for its pending/running
  counts, a cron/worker command's non-blank lines are its
  live set. A kind with no declared substrate, or whose read
  fails, is **unverified** — named, but not verifiably live,
  and never counted as standing. A mechanism that is merely
  named is the failure this gate exists to refuse.
- A desk's claim→fix→verify→merge **loop** resolves against
  the boards themselves: live while any watched board
  carries live work in the cross-check's sense.
- The **owner herself** named as a mechanism (a release, a
  review pass) is its own class: a real named mechanism the
  check cannot mechanically verify — standing as recorded,
  never counted as verified.

Per step the verdict is `ok`, `unverified`, `human-gated`,
`dead` (every reference spent, unresolved or not-live), or
`bare` (no reference at all — the R6 defect). The section's
state is `sound`, `partial`, `defective`, or `no-steps` (the
checkpoint names no step lines at all — a named state, not a
pass). The named simplifications: a bare `#NNN` resolves
against the watched boards in config order, the first board
carrying the number deciding; the queue read verifies
standing work, not wedge detection; cron and worker
references judge at kind level, not by matching a named job
in the prose.

Like the cross-check, the gate runs in two forms over the
same inputs: inside `status report`, where the packet gains
a `mechanisms` section (per-step verdicts, the verdict and
note behind every reference, the substrates' state, the
read's provenance), the rendered report prints the section's
plain-words lines in its Active Work area, and the run's
fields carry `mechanism_check` and `mechanism_problems`;
and standalone as `gameright status mechanism-check`, which
reads the configured checkpoint, the boards and the declared
substrates, writes nothing, moves no watermark, and fails on
any state but `sound`, so the driver or the heartbeat can
gate on its exit.

## The claims ledger: `gameright status claims-check`

The cross-check counts live claims; the ledger **is** the
claims. Claims live as protocol comments on issues (§3 of
the contributor protocol), and the 48-hour lapse rule was
enforced by memory: nobody could read, in one place, who
holds what, since when, and what has lapsed — a second live
claim on a held issue was discovered by collision, if at
all. The ledger parses the §3 grammar across the watched
repos into one record and gates it:

- **No issue under two live claims.** Two agents' claims
  live on one open issue is a **collision**, named with
  both claimants; the earliest stands (the protocol's
  *first claim wins*).
- **Lapsed claims flagged.** A claim whose window has
  closed is printed on the ledger as lapsed — a flag, not
  a failure: the protocol makes lapsing a normal event,
  the release valve that returns an issue to the pool.

The ledger is the **full-grammar** reader, where the
cross-check reads loosely (a claim counts there on a valid
date alone, because that check only asks whether a stream
has live work). `Agent:` and `Date:` are required, and the
claim carries the ledger line that is actually in force.
The claim act posts `Row:` (`<system> — batch: <name>`, or
the door form `none — door:<door>`). An Address-form
comment carries `Address:` instead: a door, a `door.job`
address, or an exception word (`programme`, `none`,
`underdetermined`), with the same `— batch:` separator when
the address names a batch. A comment that carries both
lines must name the same claim. A comment that opens with
`/claim` but fails the grammar is a **malformed** record of
its own class, named with its defect, never guessed into
validity. The door in either line is a name in
`design/routes.yaml` — dispatch by door means a door that
file names, and a `task:*` label is grouping, not a door.
The check still reads a Row comment whose door token the
map does not name, so a hold already on the board stays a
hold; the claim act is what refuses to post a new one.

**Liveness** is the cross-check's definition, extended by
the half that check deferred to this one. A claim is live
while its last activity stands within 48 hours of the run
instant, the boundary included. Activity is the claim
itself, any later comment on the issue that is not another
agent's claim block (a rival's claim is a competing act,
not a progress note on the standing claim), and the PR
half: an open PR that references the issue and was opened
at or after the claim's first block counts as the claim's
PR, its creation and latest update standing as activity.

**The release grammar.** A comment opening with `/release`
and carrying `Agent:` / `Date:` lines is the holder's
release of its claim on that issue (no `Row:` — the
release is of the agent's hold, whatever its row). A
release by the same agent standing at or after that
agent's latest claim block ends the hold at the release's
instant: the claim's state is `released` — not standing,
not lapsed — and no later activity revives it. The
agent's blocks split into holds at its releases, and the
ledger's per-agent entry reports the latest hold, its
*since* that hold's first block: a claim posted after a
release is a new hold, not a revival. A release by an
agent holding no claim on the issue, or standing before
its claim, is inert — it releases nothing and is no
defect. A comment that opens with `/release` but fails
the grammar is a malformed record of the standing class,
named with its defect beside the claim attempts. A
released claim is flagged like a lapsed one — a flag,
never a failure — and an issue whose claims all stand
released reads verdict `released`.

**Supersession, pinned.** Identity lives in the grammar —
the `Agent:` line is who is claiming — so supersession
does too. A later claim block by the *same* agent
supersedes that agent's earlier block: the ledger's record
is the latest block's, and the hold's *since* is the first
block's. A prose correction note (the house's practice on
issue #493, where a holder's note corrected a claim's Row
slug) carries no grammar identity, so the ledger counts it
as progress activity, never as an amendment of the parsed
record — the thread is the record the house keeps, and the
ledger does not rewrite parsed fields from prose. The gate
judges the standing board: two claims that overlapped in
the past but no longer stand live together read as the
lapse they ended in, not as a collision.

Per claim the state is `standing`, `colliding`,
`released` or `lapsed`; per issue the verdict is `held`,
`collision`, `lapsed`, `released` or `malformed`; the
section's state is
`collision`, `partial` (a board could not be read — its
claims are **unverified**, never a zero), `flagged`, or
`clean`. Like the checks beside it, the ledger runs in two
forms: inside `status report`, where the packet gains a
`claims` section (per-repo, per-issue, per-claim verdicts
and the read's provenance), the rendered report prints the
section's plain-words lines in its Active Work area, and
the run's fields carry `claims_check`, `claims_collisions`,
`claims_lapsed` and `claims_released`; and standalone as
`gameright status claims-check`, which reads the watched
boards alone (no checkpoint input — the boards are its
only source), writes nothing, moves no watermark, and
fails on a collision or on a board it could not read. A
lapse alone never fails it.

**The per-repo claims mode.** A board can be declared out
of the ledger's reading entirely. The status config's
`claims_mode:` setting names, per repo, whether the
ledger reads the board: `read` — the standing behaviour,
the board is read and gated — or `off` — the board is
skipped by the ledger and by claims-check, and the
packet's claims section names it **off**, a verdict of its
own beside `read` and `unverified`. An unread board and an
off board are different states and the section says which:
one is an unknown, the other a declaration. The setting
takes the per-repo shape the roadmap read source already
establishes in this config — a scalar naming the mode for
the whole pool, or a map with a `default:` entry and one
entry per repo it overrides, at the top level; a profile
may name one scalar mode for its whole pool, which
replaces the top-level map for its runs, exactly as a
profile's `read:` does. A repo with no mode declared
stands at `read` — the declaration's absence never changes
a board's treatment:

```yaml
claims_mode:
  default: read
  acme/gadgets: off
```

The mode governs the house's **reading**, never the act of
claiming. A claim comment in the §3 grammar on an off
board is still a comment standing on that board; only the
protocol's own discipline governs whether it is posted.
What `off` switches off is the ledger's read of the board —
its claims stand unread by this machinery, not read as
none, and the packet says so on its face.

**The per-repo claims form (issue #1460).** A board's
claims can stand in a second carriage, declared by the
status config's `claims_form:` setting — the same scalar
or per-repo-map shape as the mode, with a profile's scalar
replacing the map. The forms are `comment` (the standing
behaviour above, and the default: a board with no form
declared is read exactly as before) and `assignment`. On
an assignment board the claim stands in the issue's
**assignment field** and in the **journal's claim
derivation** (GR #1729): the field carries THAT the issue
is held — it names the acting account, never the holder —
and the derivation is the only holder record: a claim is
effected programmatically when the journal event that
triggers work on the issue lands (the worker's start),
and stands in the journal's own projection until the
worker's finish, departure or death releases it. No
claim comment is posted, no claim label is applied, and
no hand act appends a claim event on such a board.

The ledger reads an assignment board by joining the two:
a derived hold is **standing** while its activity stands
within the lapse window — the assignment field
corroborates the hold but does not constitute it, so a
hold stands on the derivation alone. (The derivation
holds at most one claim per issue, so the collision
verdict cannot arise on this form.) A hold whose window
closed reads **lapsed** — the lapse residue, derived
from the journal against the field — and an assignment
still standing over only lapsed holds is an
**assignment fossil**, named by the derivation for the
sweep to clear. An assignment standing with no derived
hold at all reads **unrecorded** (a hand-set assignee:
held on the board, its holder unknown to the journal,
because the journal never effected a claim for it). The
journal leg reads through the serve's composed claims
read — one request, the derivation's standing claims
whole, composed at the serve with its span: the seq the
derivation stands through and how many claims stand
(issue #1691's composition, re-homed by GR #1729); the
span stands in the read's provenance. There is no scan
and no window, so the windowed read's **scan-bounded**
state retired with it. The
journal leg is declared beside the form — `claims_journal:`
names the publish door's base `url:` and the `actor:` its
token authenticates; the token itself rides the run's
environment (`GAMERIGHT_CLAIMS_JOURNAL_TOKEN`), never the
config. An assignment board whose journal cannot be read
stands **unverified** in the ledger, never zero: without
the journal there is no holder record to read.

## The claim act: `gameright status claim`

The ledger reads the §3 grammar; this command performs
it. `gameright status claim --repo owner/name
--issue N --agent NAME` performs the claim act on one
issue as one atomic operation:

- **The grammar block, posted by construction** — a
  comment opening with `/claim`, carrying `Agent:` /
  `Row:` / `Date:` lines, composed by the tool and
  verified against the ledger's own parser before it
  is posted, so the ledger reads the tool's output as
  a well-formed claim because it cannot be anything
  else. `--note` appends prose after the block, as the
  board's real claims carry. `--agent` is required: the
  grammar's identity is never defaulted.
- **The board's claim label, in the same act** — the
  `claimed` label applied to the issue; a board that
  does not carry it gets it created with the protocol's
  standing description, as adopting the act on a board
  includes its label. Comment first, label second —
  the comment is the claim's substance, the label its
  cache. After both, the act re-reads the issue
  through the ledger and verifies the claim standing,
  keyed as derived, with the label beside it; either
  half missing is named a half-act with its remedy,
  and a re-run completes it (the standing claim is
  read, no second block posted, the label applied).
- **The Row keyed from the triage derivation, never
  typed** — the issue's derivation record (the body's
  record wins, else the first record-carrying comment:
  `Row (predicted): <slug>`, or the `Row: none — …`
  exception) supplies the key. A record naming a row
  yields `<slug> — batch: <batch>` — `--batch` names
  the work, the one free-typed field, and is required
  there; a door record yields `none — door:<door>` and
  refuses a batch. The door is accepted only when
  `design/routes.yaml` on the target repo names it.
  That file is the single source of truth for doors;
  the command reads it and keeps no second list. A
  `task:*` label (page, supply, router, claims, and
  the rest) is grouping, not a door. Dispatch by door
  means a door named in `design/routes.yaml`. A name
  the file does not declare, or a map that was not
  read, refuses in plain words and posts nothing. A
  record declaring no row and no door, or no record at
  all, refuses the same way: the tool accepts no
  free-typed Row, because a Row typed from memory is
  the failure the command exists to retire. A row slug
  is still the derivation record's; a wrong slug
  standing on a record is rows-check's named defect,
  fixed on the record. The code-map's row vocabulary
  is that check's. The door slot is this command's,
  and it binds to the routes.

The guards are the ledger's own read, taken before
acting: another agent's live claim refuses in plain
words, naming the holder — the first claim wins, and
the tool does not manufacture the collision the gate
then names. The same agent already holding the issue
live completes idempotently; the same agent's lapsed
claim takes a fresh block, the renewal. On an `off`
board (the claims mode above) the command refuses in
plain words, naming the mode and where it is set — the
tool declining to act, stated as such.

With `--release`, the same command performs the
release act: it posts the `/release` block (the
release grammar above) ending the named agent's own
hold — a release naming another agent refuses, naming
the holder; a lapsed claim is already back in the
pool and refuses as nothing-to-release; an
already-released hold completes idempotently. The
`claimed` label is removed only when the verification
re-read shows no live claim remaining on the issue —
another holder's live claim keeps it standing, and the
run's lines say why it stays. The command is a write:
it posts to the board, and MCP classifies it so.

**On an assignment-form board** the command declines,
and the comment form's acts never run: the form's hand
acts retired with GR #1729, because claiming there is
programmatic — the journal event that triggers work on
the issue effects its claim in the journal's derivation,
and the worker's finish, departure or death releases
it. The act answers in plain words (the
`claim-gate-retired` refusal) and writes nothing:
no assignment is set or cleared, no event is appended,
and no journal token is needed — the token leg retired
with the append it authenticated, and the Row derivation
that served the act's journal event retires as a
claiming gate with it. The remedy the refusal names is
the mechanism itself: the dispatch's start emission
takes the claim before the seat's first command, and
the ledger reads the standing claim from the
derivation.

## The claims sweep: `gameright status claims-sweep` and `gameright status claims-event`

The claim act performs one act on one issue; the sweep is
the board-side half that keeps the whole board reconciled
to the ledger (issue #837) — the coupled successor to
DepthDriver's local `tools/claims.py`, whose behaviours
are the census this surface covers. Both commands judge
every act through the ledger itself, the same read
`claims-check` verifies, so the sweep can never disagree
with the gate about what an issue needs. A tree carrying
the sweep's settings file, `.github/claims-sweep.yml`,
earns the generated workflow from `setup ci`
(`.github/workflows/gameright-claims-sweep.yml`: an event
job and an hourly sweep job under one concurrency group);
the settings' one honoured key is `label` — the claim
label, `claimed` by default — and a malformed file
refuses in plain words.

`claims-sweep` walks the repo's open issues, plus the
claim label's standing set in any state, and performs
three acts:

- **Label reconciliation** — the `claimed` label stands
  exactly where a live claim stands: applied where a
  live claim stands without it (a hand-posted claim's
  missing half — the claim act performs its own label,
  so this completes claims the tool did not post), and
  removed where it stands with no live claim: a lapsed
  or released hold, an issue carrying no claim at all,
  and a closed issue still wearing it — the fossil the
  ledger cannot see, because it reads open issues.
- **Lapse naming** — a claim the ledger reads lapsed,
  on an issue no live claim holds, gets its pool return
  named on the issue: one comment per hold, naming the
  holder, the scope, the last activity, and the hold's
  referencing PRs as the continuation point. The label
  comes off in the same pass.
- **Collision naming** — an issue the ledger reads in
  collision gets the collision named on the issue, both
  claimants named and the first claim standing (§3),
  once per formation; when a named collision no longer
  stands, the naming lifts with a comment of its own. A
  changed pair is a new formation and is named again.

`claims-event` is the same per-issue pass aimed by one
event — it reads the event payload the runner hands it
(`GITHUB_EVENT_PATH` / `GITHUB_EVENT_NAME`) and acts
only on events that can change claim state: a
well-formed `/claim` block posted (the label half
ensured; a collision the posting forms named in the
same handling), a well-formed `/release` block posted
(the label reconciled), an issue closed (the label
removed if it stands). Anything else — a plain comment,
a malformed block, a bot's comment, a comment on a pull
request, an unhandled event — performs no act, and the
run's outcome says why.

State lives on the board: the label, and hidden markers
inside the sweep's own comments. Only the sweep's own
(bot) comments count as its state — a quoted marker in
a person's comment is prose — and the marked comments
stand outside the ledger's activity computation
entirely: a lapse note is machinery, not a progress
note, and counted as activity it would revive the very
hold it names as lapsed. A repeat pass over an
unchanged board changes nothing; `--dry-run` prints
the pass and changes nothing at all. A repo whose
claims mode is `off` is named off, and nothing is swept
there. The commands read and act through the GitHub API
with the run's token (`GITHUB_TOKEN`, else `GH_TOKEN`);
the repo is `--repo` or `GITHUB_REPOSITORY`. Both are
writes, and MCP classifies them so.

**On an assignment-form board** the sweep reconciles
the other carriage: the assignment stands exactly where
a live derived hold stands — set where a live hold
lacks it, cleared where it stands with no live hold:
the lapsed residue, the unrecorded hand-set
assignment, and the closed issue's fossil. The retired
`claimed` / `active` pair comes off wherever it stands —
the migration of standing claims is the sweep's own act,
performed by its first pass on the board. No comment is
posted on this form: lapse and collision naming retire
there, and the ledger's lines are the record. The event
handler reacts to the issue's `assigned`, `unassigned`
and `closed` events and reads no comment grammar. A
sweep whose journal cannot be read refuses by name
before any act — it never reconciles blind.

## The board-organization actors: `gameright status issue-sort`, `gameright status issue-event` and `gameright status issue-route`

GameRight verifies board organization and renders
briefs; the actors APPLY the organization the checks
verify (issue #841) — the coupled successors to
DepthDriver's local `tools/issue_sort.py` and
`tools/route.py`. Every act is judged through the
shipped checks' own reads, so an actor can never
disagree with the gate about what an issue needs: an
act is taken only where a check would pass it, and
every act is named on the issue it touches. The
settings stand in `.github/issue-sort.yml` — `desks:`
(the board's desk vocabulary), `default_desk:`
(optional; there is no built-in default), and
`template_rows:` (a standing label → a row slug) — and
a malformed file refuses in plain words. A tree
carrying the settings file earns the generated
workflow from `setup ci`
(`.github/workflows/gameright-issue-sort.yml`: an
event job and an hourly sweep job under one
concurrency group). This tree does not carry it: its
board runs no `desk:` labels and its issues are born
organized by the desks' filing, so the surface stands
absent here.

`issue-sort` walks the repo's open issues and performs
the mechanical half of the birth rule, judging each
issue through rows-check's own read
(`statusrows.issue_entry`):

- **Row-cache reconciliation** — rows-check's
  mechanical remedies, applied on sight: a record
  standing without its label gets `row:<slug>`
  applied; a label disagreeing with the record is
  relabelled to the record (dropped where the record
  says `Row: none`); a multi-label issue is trimmed
  to the record's row. Only where the record's slug
  is declared in the board's own code-map vocabulary
  — an undeclared row is named on the issue, never
  labelled, since the check would still fail it. A
  board whose code-map cannot be read earns no row
  acts at all: the pass names the board unverified,
  as the check does.
- **Desk default** — where the settings declare a
  `default_desk` and no `desk:` label stands, it is
  applied and named as a default in the sort comment.
  Fill-only: the sorter never moves a standing desk
  label; routing moves those.
- **Namings** — one marker-carrying sort comment per
  sorted state names what only a person cures (a
  label with no record under it; an undeclared row; a
  multi-label issue with no record to trim to) and
  the **suggested row** where one derives — from the
  settings' template defaults keyed by a standing
  label, else from the code-map ownership of the files
  the body names. A suggestion, never the record.

`issue-event` is the same per-issue pass aimed by one
runner event: an issue opened or edited, or a comment
created (a comment can carry the record), gets the
pass; a bot's comment, a pull-request event and an
unhandled event perform no act, and the run's outcome
names the reason.

`issue-route` is the router — a desk-run act, not a
workflow actor. It selects a batch on the derived
axes: row (the record first, the cache label second;
a disagreement named as a stale cache, the derivation
winning), door (the tree's `design/routes.yaml`
join), state (the consolidated vocabulary derived
from the labels — buildable derived, never a label),
desk, needs. The membership prints first; only under
`--execute` does the route perform: the `/route`
statement in the claims grammar's form (marker
`gr-issue-route`) and the `desk:` label moved to the
destination, in the same act, the destination
validated against the settings' desk vocabulary where
one is declared. Exceptions and underived records
under a row selection are named, never silently
routed.

State lives on the board: the labels, and hidden
`gr-issue-sort` markers in the sorter's own comments
— only its own (bot) comments count as state. A
repeat pass over an unchanged issue posts nothing,
and `--dry-run` changes nothing at all. The commands
read and act through the GitHub API with the run's
token (`GITHUB_TOKEN`, else `GH_TOKEN`); the repo is
`--repo` or `GITHUB_REPOSITORY`. All three are
writes, and MCP classifies them so.

## The roadmap gauges: `gameright status gauges-check`

Two surfaces publish a repo's roadmap progress, and they
derive separately. The packet recomputes its figures in
every run from the roadmap source it reads — in github
mode from the default branch, with cited items' states
derived from the run's own live issue read. The badge —
`roadmap-badge.json`, the shields.io endpoint the repo's
front door displays — is a committed copy, rendered by
`gameright doc roadmap render` from the source's stored
states whenever someone last ran the render. A closure
moves the packet's figures the moment it lands; the badge
moves only when a re-render is committed, and the owed
re-render used to be carried as a prose note, if it was
carried at all. The pair diverged silently: measured on
2026-12-13, DepthDriver's packet read 89 of 127 against
its badge's 88 of 127, and WhatDwellsBelow's 15 of 50
against 14 of 50.

The gauges check is the reconciliation, computed at read
time. In the same run that computes the packet's figures,
it reads the committed badge through the same transport
the roadmap was read through and compares the same
quantity both surfaces count — the counted items' done
and total. Agreement is stated; a divergence is **named
on the packet's face** with both figures and each
surface's provenance, so the stale copy is visible in the
surface that reports progress. Where the badge cannot be
read in the same run — no badge is committed on the
surface the roadmap was read from, or the read fails —
the repo's gauge verdict is UNMEASURED with the reason
named: no badge figure is carried, and a stale figure is
never presented as current. A repo whose board could not
be read is `unverified`; a repo carrying no roadmap
section has nothing to gauge.

The check's second half is read-path honesty. The config
names local checkouts (`checkouts:`); under github read
mode an entry is dormant, but dormancy used to be silent
about the path itself — a config can name checkouts that
do not exist on the machine, and nothing said so until a
local read fell back to the missing path. The check names
every configured checkout's state, whatever the read
mode: `missing` (not a directory), `unversioned` (no
`.git` — how far behind it stands cannot be measured),
`current` (its HEAD is the default branch's head),
`behind` (an ancestor of it, with the commit count),
`ahead`, `diverged`, or `unmeasured` (the comparison
could not be made, with the reason). Behind-ness is
measured, never inferred from the HEAD sha alone: the
checkout's HEAD and the default branch's head are read in
the same run, and GitHub's compare counts the commits
between them.

Per repo the gauge verdict is `agree`, `diverged`,
`unmeasured`, `no-roadmap` or `unverified`; the section's
state is `diverged`, `partial` (a board could not be
read), `flagged` (unmeasured gauges or named read paths
stand, nothing diverged), or `sound`. Like the checks
beside it, the gauges run in two forms: inside
`status report`, where the packet gains a `gauges`
section (per-repo verdicts with both figures and their
provenance, per-checkout states, and the read's
provenance), the rendered report prints the section's
plain-words lines in its Active Work area, and the run's
fields carry `gauges_check`, `gauges_diverged` and
`gauges_unmeasured`; and standalone as
`gameright status gauges-check`, which reads the same
surfaces, writes nothing, moves no watermark, and fails
on a divergence or on a board it could not read. A named
read path or an unmeasured gauge alone never fails it —
the gate's failure mode was silence, and the check
eliminates it by construction: what it finds, it prints.

## Receipts completeness: `gameright status receipts-check`

The checks above face the watched repos; this one faces
the house's own reporting channel. Desks report their
merges to the coordinating chat in hourly batched
receipts — hand prose on a channel that runs on trust
alone. The gloss stays hand-written by design; what this
gate checks is the coverage: whether every merge that
landed on a desk's board in the batch's window actually
appears in the batch, and whether every merge the batch
claims actually happened. It judges coverage only, never
wording — a gate, not a replacement (incorporation
proposal, adoption item 10).

The board side is derived, not remembered: the named
repo's merged PRs in the window, read through `gh` with
their merge instants. The window is explicit and named
on the verdict — `--since` to `--until`, both inclusive
(a merge at exactly `--since` is in the window);
`--until` defaults to the run's instant. A completeness
claim without its window is the hand-wave the gate
replaces. The batch side (`--batch PATH`, or `--batch -`
for stdin) is parsed for the merges it names, and a
merge **appears** only in the channel's checkable form:
its PR number named as a PR — `PR #512`, or a list under
one heading, `PRs #499/#507/#509`. That is the form the
house's receipts already use, and the only form a reader
can tie to a board record without guessing.

Per repo the verdict is `complete`, `incomplete` or
`unverified`, from four findings:

- **missing** — a merge in the window the batch never
  names at all: a completeness defect.
- **ambiguous** — a merge in the window the batch
  gestures at without the checkable form: its number
  appears only bare, or only as its issue's number.
  Named, and counted neither as covered nor as missing.
  A line that claims a merge in merge vocabulary and
  names no PR at all is the same class at batch level:
  an uncheckable claim, named with its line.
- **unconfirmed** — a merge the batch names in PR form
  that the board does not confirm as merged: no such
  number on the board, an issue wearing a PR's clothes,
  or a PR standing open or closed-unmerged. Named with
  its reason, distinctly from missing — a receipt
  claiming a merge that did not happen is the worse
  defect.
- **unverified** — the board could not be read: the
  check names the problem and never reports complete
  over a board it did not read.

A merge the batch names that the board confirms merged
outside the window is counted as confirmed-outside and
stated on the verdict: a late receipt is a true
statement, not a defect, and the gate does not hide it
either. The run fails on any state but `complete`, and
writes nothing.

The composition the check is built for is a desk's
hourly receipts cron, immediately before the send:

```
gameright status receipts-check \
  --repo owner/name \
  --batch ~/workspace/<desk>-chat/receipts-pending.md \
  --since <the cron's last successful send, ISO>
```

`--since` is the previous batch's send instant: the
window is exactly the span the new batch answers for.
The cron holds the send on a non-zero exit and surfaces
the check's lines — the batch goes out only when the
board agrees it is complete. Unlike the checks beside
it, this one is standalone only, deliberately: receipts
are per-desk channels, each desk's cron holds its own
batch file and its own last-send instant, and the hub
packet has neither a receipts input nor a window source
to wire it into.

## Drafting the batch: `gameright status receipts-draft`

The check above verifies a batch the desk composed by
hand; this command drafts the batch's mechanical
skeleton so the hand composes only the gloss. For the
window it is handed — `--window` to `--until`, both
inclusive, `--window` a desk's last successful send,
exactly the span the batch answers for — over the
board(s) named with `--repo`, the draft enumerates
the window's merges from the board and prints one
block per landing: the PR number in the checkable
form, the merge sha, the linked issue and the state
the board states for it, the branch standing or
deleted, and the final head's check counts. The
counts come from the check-runs read for the head sha
— the payload of the connector's `get_check_runs`,
stated per check name over the runs standing at
that name's latest start (every run in the newest
cluster, so duplicate names across workflow families
at one start second are each read), counted success /
skipped / failed / outstanding. The legacy combined
status is never consulted.

The skeleton passes receipts-check by construction
on its mechanical fields: the completeness derivation
runs over the same enumeration the draft prints, and
the skeleton's lines are shaped so the passage is
mechanical — every merge named in PR form in its own
block, and no line carrying merge vocabulary without
its number, the outcome slots and the framing
carrying none at all. The outcome lines stand as
marked slots: what each landing means — the outcome
narration, the named follow-ups, the wording of
cross-repo references — stays the desk's. The tool
owns enumeration, counts, shas and form; it writes no
claim about the work. A per-merge read that fails
(the linked issues, the check-runs) stands on its
block as a named gap, never as an invented field; a
board that cannot be read drafts nothing and the run
fails, as the check never calls a batch complete over
an unread board. The run writes nothing — the
skeleton is its printed output, for the desk to write
its gloss into.

## The approval gates: `gameright status gates-check`

The checks above face the watched repos and the house's
reporting channel; this one faces the house's own
restraint. The Author places work behind her approval,
her certification, or a named condition, and the
coordinating chat keeps the live registry of those
gates in `gates.md`: each entry names the held work,
the gate, what it releases on, and its state. The
registry exists because of a failure — a go-signal sent
on a desk's completion report while the Author's
certification gate was still outstanding, the gate
existing in prose memory with nothing consulting it at
signal time. This check is the consultation, mechanized.

The registry is read fresh on every run and never
edited — releases are recorded in it by the coordinating
chat on the releasing event. The path resolves in order:
`--registry PATH`, then the `gates:` path a profile (or
the top level) declares in `design/status.yaml`, then
`gates.md` at the watching tree's root — the coordination
root that holds `design/status.yaml`, where the live
registry sits. With `--registry` the config is not loaded
at all: the registry is the run's only input.

Every entry — a `## G-N · <title>` section — must carry
its held work (`**Held work:**`), its gate (`**Gate:**`,
or `**Gates ...:**` where a gate has parts), and its
state (`**State:**`), and the state word must be one of
the registry's own vocabulary: WAITING, RELEASED,
PARKED. A gate marked RELEASED must cite its releasing
event on its State line — a date and a source (a URL, an
issue or PR reference, or a commit). The defect classes
are named: **malformed** (a missing field, two entries
under one gate id, or a registry with no entries at
all), **unknown-state** (a word outside the vocabulary),
and **uncited-release** (a release standing on a report
instead of a record). A registry that cannot be read is
**unverified**, never an empty pass. The verdict names
every gate's state with its provenance, and the run
fails on any state but sound:

```
gameright status gates-check --root ~/workspace/coordination
```

This one is standalone only, deliberately, like
receipts-check: the registry is consulted at signal
time — an event, not a cadence — and a section in the
generated packet would be a stale copy of a file whose
whole point is to be read fresh at the moment of the
signal. The `gates:` key is declared in the config
schema so the path has one named home.

An entry may also carry an `**Override:**` field: the
Author's word releasing that one gate for one signal,
recorded on the entry — the signal gate's only
override path, below. An override that cites nothing
(no date, no source) is a fourth named defect,
**uncited-override**: her word stands on a record, or
it does not stand.

## The dispatch-time consultation: `gameright status gate-check`

`gates-check` verifies the registry; `dispatch-check`
compares a dispatch entry's named gates against it.
Neither answers the question a dispatcher stands on
before an entry exists: does a registered gate cover
the act about to be dispatched? `gate-check` is that
consultation (issue #1043) — the same registry, read
fresh through the same parser, judged against one act.

The act is stated in stated scope terms
(`--term`, repeatable; `--act` names it for the
record), and a gate states its scope the same
way, with an optional `**Scope:**` field on its entry:
a comma-separated list of terms. Terms normalize
identically on both sides — case-folded, whitespace
squeezed — and matching is exact equality over the
normalized terms: no substring, no stemming. A gate
that means wider coverage states more terms. An act
stating no terms is refused: coverage stated
from nothing would be a vacuous clearance.

The verdict's states are four. **blocked** — a
standing gate (WAITING or PARKED) whose Scope terms
meet the act's covers it: the run fails, naming each
covering gate with its release condition (its
`**Releases on:**` field where carried, else its
`**Gate:**` text). **clear** — no standing gate
covers the act on the stated terms and no
residue stands: the dispatch proceeds. **residue** —
no gate covers the act deterministically, but a
candidate stands whose coverage the terms cannot
settle, named for a person's call; the run reports
INFO with `state=residue`, neither a block nor a
clearance. **unverified** — the registry could not
be read, or parsed to no entries at all: never a
pass.

The residue is stated, not hidden: matching a
novel act to a gate's prose is judgment, and the
check names where it sits instead of automating it
away. A standing gate is a residue candidate when it
carries no Scope field (its coverage is its prose),
when it covers the act but carries a cited Override
(whether this act is the override's one signal is a
person's call against the override's text), when its
state cannot be consulted (a word outside the
vocabulary, or an entry out of shape), or when it
reads RELEASED over the act's ground but cites no
releasing event. A gate whose stated scope
shares no term with the act is settled out, whatever
its state; a RELEASED gate with its citation
standing whose scope covers the act is named as a
fact and blocks nothing; an uncited override does
not stand, so a covering gate carrying one still
blocks, with the fact named.

```
gameright status gate-check --registry gates.md --act "print the festival poster" --term print
```

The check's boundaries are the point: it never
releases a gate, never edits the registry, and never
dispatches anything itself. The registry path
resolves exactly as `gates-check`'s does, and with
`--registry` the config is not loaded at all.

## The figures: `gameright status figures-check`

The checks above face boards and registries; this one
faces the counts a filing claims about its own record
files. Verification work repeatedly turns on figures
an agent extracted by reading files by eye, and the
errors live exactly there — a filing claiming 20
mechanism-fired pairs where its own registry held 19
entries with 50 receipts in all, a headline count whose
parenthesized components summed to 2 less than the
headline, both caught by hand-counting at
agent-attention prices. The extraction is fully
deterministic; only the pricing of a disagreement is
judgment, and that stays with the agent reading the
output. This check is the extraction, mechanized: it
reports counts, it does not price them (issue #1046).

The run is handed its inputs directly — `--source
PATH`, repeatable, and no config is loaded:

```
gameright status figures-check --source registry.json --claims filing-claims.txt
```

From each source it extracts the counts the record
actually contains, each printed with its file and the
line or key path it came from. A JSON registry yields
every list's count and every numeric leaf, named by
key path, plus — over a list of record objects — each
field's total over the entries carrying it
(`entries[].receipts`: the sum of the per-entry
receipt counts). A markdown table yields its data-row
count and the sum of each column whose data cells all
parse as numbers. A stated verdict line — a line
whose whole content is `Label: 19`, bulleted or with
the label in bold — yields its labelled count; a
headline carrying its components (`Label: 20 (12 +
8)`) is checked against itself, and components that
do not sum to the headline stand as a
**self-disagreement** on the line they stand on.

`--claims PATH` names the filing's claimed figures,
one per line: `<name> = <figure>`, or `<file> :: <name>
= <figure>` to name the figure in one source file. A
line in neither form is a **malformed claim**, named
with its line. Each claim is printed beside the
extracted figure it names: a differing figure is a
**claim-mismatch**, a name no source carries an
**unmatched claim**, a name standing more than once
across the sources an **ambiguous claim**. The state
is `agree` when every supplied claim matches,
`extracted` when none were supplied, `disagreed` when
any disagreement stands, and `unverified` when a
source could not be read — or yielded no figures at
all in the shapes the check reads, since a named
record that reads as nothing may be a drifted format,
and a vacuous agreement over it would be no agreement
at all. The run passes on `agree` and `extracted` and
fails otherwise. Like receipts-check and gates-check
it is standalone and read-only: the sources are
re-read fresh on every run and nothing is written.

## The sources: `gameright status source-check`

The figures check faces the counts a filing claims
about its own record files; this one faces the claims
a decision document makes about the world outside
the tree — and both of its type cases were caught by
hand, in review, after the document was written: a
cost ledger's file count of 768 that a re-read under
its stated method corrected to 1,515, and a candidate
name's .com reported clear on a DNS-delegation read
where an RDAP read showed the domain registered. The
delegation read and the registration read answer
different questions; the check's discipline is to
spend each claim's own read, never a neighbouring
one (issue #1042).

The run is handed its claims directly — `--claims
PATH`, one claim per line in its class's stated
form, and no config is loaded:

```
gameright status source-check --claims decision-claims.txt --document decision.md
```

Free-text extraction from the document's prose is
not the check's act: the checkable claims are
presented in the stated forms, exactly as
figures-check's claims are handed to it. `--document`
names the decision document the claims were drawn
from; it stands in the run's provenance and is not
itself read for claims. A line in no stated
form is a **malformed claim**, named with its line —
never guessed into a claim. The classes, and the
live read that decides each:

- `pypi: package = <name>, version = <v>` — the
  package's existence on PyPI, and its current
  version when one is claimed, read from PyPI's own
  JSON record. `pypi-family: stem = <stem>, members
  = <name> ...` reads the family under a stem: each
  member must stand under the stem (the stem itself,
  or the stem followed by `-`) and exist on PyPI.
- `domain: name = <domain>, state = registered` —
  the registration state read by RDAP, the
  registration read; a DNS-delegation read is never
  spent as this one.
- `github-handle: handle = <login>, kind = user` —
  the account's existence, read from the GitHub
  account record itself, distinct from a repository
  name search; the kind, when claimed, is the
  record's own type.
- `count: value = <n>, roots = <path> ..., include
  = <glob> ..., exclude = <glob> ..., kind = files`
  — a count re-run under the method the claim itself
  states: the roots walked (a relative root reads
  against the claims file's own directory, as a
  quote's source does), the globs applied, and files
  counted, their lines summed (`kind = lines`), or
  the `match` literal's occurrences counted (`kind =
  matches`). A count claim naming no roots states no
  method.
- `quote: source = <path>, text = <span>` — the
  quotation read at its source file and compared,
  whitespace runs collapsed on both sides.

Each claim is reported at its stated strength:
**verified** (the live read carries what the claim
states), **refuted** (the live read carries
otherwise — the deciding read is named on the
claim's line), or **unverifiable**, with its reason:
no source named, no method stated, or the source
unreachable or answering in a form the check does
not spend — a refused or rate-limited read is
unverifiable, never a refutation. The state is
`verified` when every claim verified, `refuted`
when any claim stands refuted or malformed, and
`unverifiable` otherwise; a claims file that cannot
be read, or one carrying no claims at all, is
unverifiable — the check does not certify an empty
universe. The run passes only on `verified`. The
check judges no argument and repairs nothing: its
output is a per-claim stated form, not a verdict
on the document. Like figures-check it is
standalone and read-only: the live sources are
re-read fresh on every run — one read per source,
no retries — and nothing is written.

## The signal gate: `gameright status signal`

The check above verifies the registry; this command
puts the check on the path of the act it guards. A
go-signal — settled-build, release, shoot, send,
publish, the kinds the registry's own header names —
was a prose message the coordinating chat composed,
and consulting the registry was a step it had to
remember to take. `gameright status signal` runs the
gates read fresh and **prints the signal text
itself**, so the text that goes out is the text the
checked path produced:

```
gameright status signal --kind shoot --work "reveal trailer" --root ~/workspace/coordination
```

The named work is matched against every gate's title
and held work (a case-insensitive substring match over
the entry's own words — the registry is small and
hand-kept, and a match a reader cannot predict from
the entry would be a trap, not a gate). Every matching
gate must stand RELEASED with its releasing event
cited, or carry the Author's word as a cited
`**Override:**` on its entry. A matching WAITING or
PARKED gate refuses, in plain words naming the gate,
its state, and what releases it — and a refusal prints
no signal text, so there is nothing to relay. A
defective registry refuses outright, and an unreadable
one refuses as unverified: a board that cannot be read
in its own shape cannot be consulted. No matching gate
is a pass, stated on the signal's face — the registry
was read and names nothing against the work. (The
honest remainder stands: a gate never entered in the
registry is invisible to every check; the registry's
completeness is the coordinating chat's discipline,
and the signal says what it read.)

**The override has no caller side.** The command takes
no override argument and grants none; it reads the
`Override:` field the entry carries. The end-state is
the one the programme's verdict settled: no override
except the Author's word, recorded on the entry.

**Modes are a declared state, not a code edit.** The
gate's mode is declared in `design/status.yaml` under
`signal:` (`mode: shadow` or `mode: binding`, layered
top-level / profile like `gates:`), or named for one
run with `--mode`. Undeclared, the mode is **shadow**:
the run prints what it would print or refuse, framed
as advice, and passes either way — the coordinator
invokes it, compares its verdict against the signal it
was about to send, and the disagreement is visible in
the open. In **binding** mode the printed text is the
signal and a refusal fails the run. The landing
discipline rides on the declaration: two false
refusals in shadow send the mode back to shadow by
editing the config line, never the code. Like the
checks it stands on, the run reads only — it writes
nothing and moves no watermark.

## The row cache: `gameright status rows-check`

The house's triage adoption derives an issue's row from
its derivation record — the record is the source — and
desks filter boards by the `row:` labels, which are a
cache of that derivation, fixed on sight. Nothing
compared the cache against the source: a wrong slug
stood on eight DepthDriver issues through a whole
migration pass until it was corrected by hand. This
check is the comparison, made mechanical and complete.

For every open issue on a watched board, the row is
derived from the issue's derivation record and compared
with the issue's `row:` label. The record's grammar and
precedence are the derivation family's own: a record
whose first line reads `Row (predicted): <slug>`
(satellites may follow; they are not judged — the cache
holds the primary alone), or `Row: none — <reason>` for
an issue deliberately outside every row; the body's
record governs, and where the body carries none, the
first record-carrying comment in board order does. A
§3 claim comment is not a derivation record: its
`Row: <slug> — batch: …` line belongs to the claims
ledger, and this check never reads it as one.

Every mismatch is named, with the issue and the remedy:

- **disagreement** — the record and the label name
  different rows, or the record reads `Row: none` and a
  label stands anyway;
- **record-without-label** — the record names a row and
  no label stands: the cache is missing;
- **label-without-record** — a label stands and no
  record exists anywhere on the issue: a cache entry
  with no source;
- **multi-label** — two or more `row:` labels on one
  issue, a shape the family's evidence read has no rule
  for, named as its own class rather than resolved by
  an invented precedence;
- **undeclared** — the record, or a label, names a row
  the board's own `design/code-map.md` does not declare
  among its systems (the vocabulary is read from that
  board, in the same run). Cache and source agreeing on
  an undeclared row earns both findings: agreement is
  not innocence. A board whose code-map cannot be read
  keeps its agreement verdicts and names its vocabulary
  state; undeclared is not judged for it.

An issue with neither a record nor a label is outside
the triage system — counted, not named. A board that
cannot be read is **unverified**, never clean, and the
run fails on any state but clean:

```
gameright status rows-check --root ~/workspace/coordination
```

The check reads only — it never writes a label; fixing
on sight stays the desks' act, and the gate's job is to
make the sighting mechanical and complete. Standalone,
like receipts-check and gates-check: the consumers are
desks at intake and claim time and hygiene sweeps, the
verdict is a per-issue named list rather than a report
figure, and the packet's claims read already covers the
same boards for live-work purposes.

## The dispatch records: `gameright status dispatch` and `gameright status dispatch-check`

A dispatch that carries the owner's direction used to
leave the coordinator's head as prose: her words quoted
from memory, the gloss fused with them, and nothing
downstream able to tell where her sentence ended and
the coordinator's began — the relay-widening failure the
house's records doctrine exists to prevent. The dispatch
record is the artefact that carries the dispatch
instead: one changelog-shaped entry per
direction-carrying dispatch, in the watching tree's
dispatch store (`dispatch.d` at its root, or the path
design/status.yaml declares under `dispatch:`, layered
top-level / profile exactly like `gates:`).

Each entry carries the fields on its face: an
`Authority` citation and, under it, her words verbatim
as a blockquote; the `Target`; the `Date`; the `Gates`
consulted, each with its state at dispatch time; and
the scope under its own `## Scope` heading — the
coordinator's gloss, labelled as the coordinator's,
never fused with the quote. Records cover
direction-carrying dispatches only, for new programmes
only — the store is never retrofitted onto dispatch
history.

**Quote resolution is the gate.** `gameright status
dispatch --entry <file>` renders the brief from one
entry, and renders it only after the entry's quote is
found in its cited source **character for character, in
that run**: a GitHub issue, pull, or comment URL (read
through `gh`), or a `file:PATH[#L<a>[-L<b>]]` citation
resolved against the watching tree. On a pass the brief
prints her words first, under their citation, then the
gloss under its own label. On any failure — the quote
not carried by the source, the citation unresolvable,
the entry defective, the source unreadable — the render
**refuses in plain words and no brief exists**: the
refusal happens before any brief, so no dispatch goes
out carrying words attributed to her that are not hers.
An entry recorded as the coordinator's own direction
(`Authority: none — main's own direction`, no quote)
renders with that fact labelled on the brief's face; a
quote is never manufactured for it.

`gameright status dispatch-check` verifies the whole
store in the same shape: every entry's grammar, every
quote's resolution, and the gates half — each gate an
entry names is compared with the approval-gates
registry (resolved exactly as gates-check resolves it).
The named classes:

- **malformed** — the entry is missing its title,
  Authority, Target, Date, or Scope section, carries a
  date that is not YYYY-MM-DD, carries a quote under an
  authority of none, names a gate in a state word
  outside the registry's vocabulary, or shares its name
  with another entry;
- **missing-quote** — a citation stands and no quote
  does;
- **uncited-quote** — a quote stands and its citation
  is not one of the resolvable forms;
- **unresolvable-citation** — an authority that is
  neither a resolvable citation nor the own-direction
  record, with no quote to judge;
- **unresolved-quote** — the cited source does not
  carry the quote character for character;
- **gate-unknown** — the entry names a gate the
  registry does not carry;
- **gate-state-conflict** — the entry claims a gate
  stood RELEASED and the registry reads it otherwise:
  the entry asserts a release the record does not hold.
  (A gate the entry recorded WAITING that the registry
  has since released is a **note**, `gate-released-since`
  — the ordinary order of events, named so the entry is
  not mistaken for stale.)

A store or source that cannot be read makes the run
**unverified**, never a pass — the family's rule. A
store directory carrying its declaration (a README
naming it the dispatch store) and no entries yet is
**sound at zero**, and the run says plainly that no
entry was verified: the store's honest birth state,
stated rather than passed over. An empty directory
without the declaration is defective — format drift,
not a pass. One honest limit, named: the check
verifies the store side only. That a sent dispatch
matches its entry is not mechanically compared — the
sent side lives in the coordinator runtime's own
submission records, which no status-family check reads,
and coupling the harness to that store is refused; the
gate that stands is the render's: no brief exists
without a resolving entry behind it.

Both runs read only — the brief prints to output and
nothing is written, no watermark moves. Standalone,
like gates-check: the consumer is the coordinator at
dispatch time, and the verdict is a per-entry named
list rather than a report figure.

## The verification evidence: `gameright status verify-check`

A claim that moves the map — *the pool is drained,
the gate stands verified, the fix has landed* — used
to rest on the word of whoever relayed it: a desk's
"verified" relayed as a board read, a lane judgement
relayed as a measurement, and nothing downstream able
to tell a rendered-state witness from a flag someone
glanced at. The verification-evidence record is the
artefact that carries the claim's grounds instead:
every map-moving claim carries, in the same unit that
asserts it, an evidence block naming three things —
the **substrate** it read (the board, the diff, the
store, the queue, the deployed build), the **evidence
kind** (a rendered-state witness, or a flag/property
read), and the **provenance** (who read it, through
what, when). Records are written for claims as they
are made, in the channels the house already keeps —
a receipts batch, the driver checkpoint — never
retrofitted onto old claims.

`gameright status verify-check` reads the claims in
the named sources — `--claims <path>`, repeatable,
which skips the config entirely; or the `claims:`
list design/status.yaml declares, layered top-level /
profile exactly like `gates:` (a profile's non-empty
list replaces the top-level one); or, with neither,
the configured checkpoint, the standing claims
surface. With no source named anywhere the run
refuses in plain words before reading anything. A
unit of a source — a top-level bullet, or a paragraph
standing on its own — is a claim when it asserts a
state in the check's vocabulary (verified, live,
passing, drained, landed, merged, closed, shipped,
published, released, green, complete, and their
kin), and its evidence block is the field lines the
unit itself carries (`substrate:`, `evidence:`,
`provenance:`, and an optional `figure:` — the state
the claim asserts of its substrate), in plain or
bold dress.

**The re-read is the gate.** A substrate this machine
can re-read — a GitHub issue, pull or comment URL, a
file in the watching tree — is re-read in the run,
and an asserted figure is compared where the
substrate yields one (an issue's or pull's state):
agreement is named on the claim's line, and a
disagreement is a named defect. The classes the run
names: **unrecorded** (a map-moving claim with no
evidence block), **malformed** (a partial block, or
an evidence kind outside the two the grammar
carries), **disagrees** (the figure against the
re-read state), **unresolved** (the substrate could
not be read in the run, or the provenance carries no
instant — it does not resolve), and **unreached** (a
substrate in no form this machine can re-read — the
honest remainder, named rather than passed over).

**The asymmetry is permanent.** A claim resting on a
flag read, where the substrate stands in a form a
rendered read could witness, is **weak**: accepted,
and labelled the weaker kind on the record — the
label derived from the record's own declared kind on
every run, so it is never silently upgraded; the only
upgrade is re-making the record on a rendered read.
Where no rendered read exists to be had, the kind
stands labelled and the weakness rule does not bite.
The section's states run defective over unverified
over weakened over sound; the run passes on sound and
weakened, and fails otherwise — and a set of sources
carrying no map-moving claims at all is unverified,
never a vacuous pass over an empty universe. The run
reads only: no packet is generated, no watermark
moves, and the verdict is a per-claim named list
rather than a report figure.

## The decisions register: `gameright status decisions-check`

The coordinating chat keeps the house's open-decisions
register — what awaits the Author's ruling, and what
she has decided — in `open-decisions.md`. The register
exists because of a failure: on 2026-12-11, five of
thirteen cards in a decision deck presented to the
Author were already decided, because the deck was
built from issue titles. This check is the register's
gate, in the incorporation programme's slice 5 (issue
#534). It is advisory-output by design: it names; the
coordinator and the Author judge.

The register's grammar: `## Open` and `## Decided…`
sections; an entry is a bullet, a numbered line, or a
line opening `DECIDED`, with its continuation lines.
An entry inherits its section heading's date when it
carries none. A subject is a GitHub issue or pull URL,
an `owner/repo#N` reference, or a bare `#N` — a bare
`#N`, or a desk-word reference like `DD #N`, names a
subject but is no citation this check can resolve:
three boards share the number space, and the check
names the ambiguity rather than guessing a repo.

Every Decided entry must carry its citation — a date,
and the ruling's verbatim or a pointer that resolves:
a GitHub issue, pull or comment URL, a `file:`
citation into the watching tree, or a comment id whose
repo the entry names. An entry missing the date or
any source is an **uncited-decision** defect; a
pointer in no resolvable form is an
**unresolvable-citation** defect. Where an entry
carries a verbatim quote and a pointer both, the
quote is tested against the fetched source (whitespace
folded — the register wraps its lines, its sources do
not): a quote the source does not hold is an
**unresolved-quote** defect. A Decided entry carrying
a date and an attributed verbatim quote, with no
pointer to fetch, is **cited-in-register** — the
register is the record of chat rulings — and the
verdict line says so rather than dressing it as a
fetched source. A pointer that cannot be read in the
run leaves its entry **unverified** when nothing else
carries the citation: a claimed ruling that does not
resolve is never passed over, and never upgraded.

Every Open entry is checked against the record. An
entry whose subject already stands in a Decided entry
is an **already-decided** defect — the re-ask, caught
on the register before any deck is built from it. An
entry whose cited issue stands closed is a
**stale-decided** defect. Thread activity after an
entry that no resolvable ruling explains is a note
(`thread-moved`), not a defect: a ruling standing only
on a thread, nowhere on the register, is not
mechanically distinguishable from discussion, and the
check names that limit instead of inventing a ruling
detector. A register this grammar reads no entries
from is defective — format drift, not a pass.

The deck-preparation use is the same command with
`--issue owner/repo#N` (repeatable): for one proposed
card it answers **already-decided** (the register's
entry — its citation named — or the issue's closure),
**registered-open** (the card already stands open on
the register; presenting it as new would duplicate),
**undecided** (no ruling this run could resolve
stands), or **unverified** (the register claims a
ruling whose citation does not resolve — the card is
neither passed as open nor taken as decided). The run
fails on any card but undecided / registered-open.

The register path resolves in order: `--register
PATH` (the config is not loaded at all, the gates-check
rule), then the `decisions:` path in
`design/status.yaml` (layered top-level / profile
exactly like `gates:`), then `open-decisions.md` at
the watching tree's root. `file:` citations resolve
against the tree that holds the register. The run
reads only and fails on any state but sound.

## The ruling records: `gameright status scripture-check`

The house's ruling records — the approval-gates
registry, the open-decisions register, and
`MEMORY.md`'s ruling sections — lead with the Author's
verbatim sentences, each carrying its citation.
gates-check verifies the registry's shape and
decisions-check verifies that a Decided entry's
citation resolves; neither reads the quoted sentence
against the source it cites. That comparison was the
2026-12-14 scripture repair's work, done by hand over
104 records, and the defect class re-enters with every
new record written. This check is that comparison,
mechanized (issue #675). The corpus is the house's
ruling records only, per the Author's scope split: the
theoviralogy corpus is the Holy Office's, and this
tool neither runs over it nor cites it as an
acceptance case.

Each surface is parsed in its own grammar — a gates
surface's `## G-N · title` entries and its
removed-gates entries, a decisions surface's `##
Decided` entries (a section heading's date is the
fallback citation for an entry carrying none), a
memory surface's top-level bullets. Every quoted span
is paired with the citation its record carries: a
file citation (`file:~/memory/….md`, a
`memory/<date>.md#L<line>` path) resolves to that
file — against the citing surface's tree, then the
`--sources` roots, then the home directory — and a
date citation resolves to that date's daily note,
`memory/<date>.md`. The test is exact presence: the
only normalization is whitespace layout, applied to
both sides alike, because hand-kept markdown wraps a
quote across lines. Every wording character, every
punctuation mark, every transmission mark must match
as written, so no normalization can launder a cut
quote into a match.

The reports are mechanical **candidates**, never
verdicts:

- **not-found** — the span does not stand in the
  source it cites, or stands far from the line its
  citation names: a candidate misquote, or a
  candidate wrong citation.
- **truncated** — the span stands in the source as
  only part of the source's quoted sentence; the
  check prints what the source carries beyond the
  span, after it or before it. A span standing
  unquoted in its source is verified on presence
  alone — with no quoted sentence to compare against,
  the check claims no truncation.
- **gloss-only** — a ruling record carrying no cited
  quoted span at all. A record that declares itself
  on its face (`house gloss only`, `no verbatim
  preserved` — the repair's own honest mark) is named
  as **declared**, not counted a candidate.
- **unresolved-source** — the cited source could not
  be read, so the span cannot be verified against it;
  named with its path, never passed over.

Whether a gloss's word is load-bearing, and whether
two rulings were fused into one record, stay agentic
judgements — the check emits the verbatim-fidelity
candidates those judgements start from, and claims
nothing about them. The state is `sound` when no
candidate stands, `defective` when any does, and
`unverified` when a surface could not be read — never
an empty pass over a surface the run did not read.

The surfaces resolve in order: `--surface PATH`
(repeatable) names them directly and the config is
not loaded at all (the gates-check rule); otherwise
the gates registry (the `gates:` path, or `gates.md`
at the root), the decisions register (the
`decisions:` path, or `open-decisions.md` at the
root), and `MEMORY.md` at the home directory. The run
reads only and fails on any state but sound.

## The closure sweep: `gameright status closure-sweep`

A close is a two-key act (the waste audit's R3):
the landing evidence is one key, and this sweep is
the second — the outstanding-items enumeration a
close must turn before it counts as a close rather
than a waiver. The failure record is long and
specific: a corrections programme closed with ten
store instances carved out as "documented
limitations", was re-opened on the Author's order,
then closed again with a 28-subject ingest
outstanding — caught by her again; issues reported
"queue drained" while buildable defects stood open;
builds that landed while their issues never
auto-closed, lingering as false open work until
closed by hand with evidence. Closes were
hand-verified, and the hand kept missing what the
record already carried. This sweep (issue #638) is
the enumeration, produced from the same run's data.

`gameright status closure-sweep --repo owner/name
--issue N` reads, in one run, the named issue's
record (its title, body, comments, labels and
state, through `gh issue view`), the items that
cross-reference it (from its timeline — only the
numbers are taken; no state is trusted from an
event's embedded copy), and the live state of
every linked number (one `gh api` read each). The
board is named with `--repo`, always: a sweep's
target is never guessed from the configured pool.
The sweep enumerates:

- **open linked issues and PRs** — every `#NNN`
  the issue's body or comments name, and every
  item that cross-references it, standing open (a
  PR open and unmerged). A merged PR is landing
  evidence and counts as landed, not outstanding;
  a closed issue or a closed-unmerged PR is a
  disposition that stands, counted settled. The
  sweep reads at most fifty linked states in one
  run; a record linking more names the rest as a
  gap rather than passing over them.
- **declared un-ingested sets and un-presented
  cases** — lines in the issue's own record that
  declare them, in the record's state-asserting
  forms (not ingested, not yet ingested, ingest
  outstanding, awaiting or pending ingest; not
  presented, not yet presented, never presented,
  presentation outstanding). Each item quotes its
  declaring line and names where it stands — the
  body, or a comment with its author and date —
  so the closer judges the declaration itself,
  never the sweep's paraphrase of it.
- **carved-out limitations** — a line declaring a
  limitation as the disposition of work, in a
  declaration form: a documented or known
  limitation, a `limitation:` label, a carve-out
  standing as a limitation. A line that negates
  one ("no limitations stand", "limitations:
  none") declares nothing and is not an item;
  that negation guard is the grammar's named
  limit, and every other declaring line is the
  closer's to judge from its quote.

  The grammar names declarations, not mentions:
  a line that merely lists the sweep's own
  categories (an issue specifying this very tool
  is the type case) declares nothing, and a bare
  adjective ("un-ingested sets" in a list) is a
  mention until a form asserts its state. That
  tightness is deliberate — a gate that names a
  waiver over mentions teaches its closers to
  ignore it.

The verdict gates the close the way gates-check
gates the registry. The state is `clean` when
nothing stands outstanding and every source was
read — the close's second key turns, and a close
from there is a clean close. It is `outstanding`
when any item stands: closing over the named
items is a **waiver**, and the run says so on its
face — the close would record the waiver, not a
clean close. It is `unverified` when a source the
sweep needs could not be read (the issue itself,
its cross-references, or a linked item's state,
each standing as a named gap) and nothing else
stands outstanding: a close must not stand on a
sweep the run did not finish. An issue that
already stands closed is named as such, and its
sweep reads as a post-close audit. The run reads
only — it writes nothing and closes nothing; the
gate is consulted at close time, like the
registry's — and fails on any state but clean.

## Continuity lag stamps: `gameright status lag-check`

The house's hand-kept surfaces — the memory and
continuity class the coordination project's code map
labels hand-kept — drift silently: nothing names when
one was last reconciled against its source. The lag
stamp (the programme's design §4) is the surface's own
answer, one machine-readable line:

```
<!-- lag-stamp: reconciled 2026-12-13T18:00:00Z against the live board; bound 2d -->
```

The stamp names when the surface was last reconciled,
against what source, and the freshness bound the
surface declares for itself (`<N>` minutes, hours or
days). `gameright status lag-check --surface PATH`
(repeatable — the caller names the surfaces; the stamp
duty itself is declared per surface in the
coordination project's code map) reads each one and
reports its stamp's age against its own declared
bound: **fresh**, or the defects **stale** (past the
bound), **unstamped** (no stamp line stands) and
**malformed-stamp** (a stamp line that does not parse,
two stamp lines, or an instant in the future). A
surface that cannot be read is **unverified**, never
fresh, and a run naming no surface is a plain-words
refusal — a lag check over nothing would be a vacuous
pass. The run reads only and fails on any state but
sound.

## The done-before-open gate: `gameright status landing-check`

The landing-discipline checks a repo's CI runs —
changelog, prove, file-cap, roadmap derivation, demo
freshness — are deterministic and knowable before a
PR opens, yet the build loop kept running open → red
→ fix → green on exactly that family (measured on
DepthDriver, 2026-12-13: 4 of the 8 PRs the triage
waves opened that night were red on it, and PR
#1980's four reds before them were the same).
`gameright status landing-check` is the protocol
generalized into the base harness (issue #538):
done-before-open as a rendered verdict at the point
of action, not a paragraph a worker remembers.

The gate runs the checks **the tree itself declares**
and renders the verdict: **PASS**, or **MISS with each
miss's exact remediation printed**. The declaration
is a file of the tree's own, in the routes subset:

```yaml
checks:
  changelog:
    run: gameright doc changelog check
    fix: Add the entry this change owes under changelog/unreleased/, in the pool's shape.
    timeout: 120
```

Its path resolves in order: `--config PATH` (named
directly — and then the status config is not loaded
at all, the gates-check discipline), the `landing:`
path in `design/status.yaml` (layered top-level /
profile exactly like `gates:`), or
`design/landing.yaml` at the tree root. A tree with
no declaration anywhere is refused in plain words:
the gate renders no verdict over a set it did not
read, and an empty or undeclared set is never a pass.

Each entry declares `run:` (the command) and `fix:`
(the remediation its miss prints — required: a check
whose miss prints no remediation is the paragraph
this replaces, in data form), and may declare
`timeout:` in seconds (the default is 600). Unknown
keys at either level, a missing `run:`/`fix:`, or a
`timeout:` that is not a positive whole number are
config problems in plain words, and a malformed
declaration runs nothing.

A declaration may also carry a `direct:` section —
the steps the repo runs **outside** the gate, named
in the declaration itself:

```yaml
direct:
  code-map: runs as its own CI job; the gate does not repeat it
```

Each entry is a step name with a single-line note
saying why it runs direct (or no note at all). The
section is optional — absent means empty, never an
error, so declarations written before it existed
keep working — and a name may stand in only one of
the two sections: a step both declared and named
direct is a contradiction the parse refuses.

The section exists because every run also performs
a **coverage read** (issue #659). The harness
generates a tree's CI workflows (`setup ci`), so it
knows the check set CI carries for the tree — yet a
declaration could name a partial preventable set
with no surface naming what it did not cover, and
the gap stayed silent until a PR passed the gate
and failed CI on a check nobody had named anywhere
(the DepthDriver testbed hit exactly this: its CI
ran the code-map check as its own job while its
declaration named neither the check nor the direct
steps, which lived in a programme record elsewhere).
So the gate reads the tree's workflow files under
`.github/workflows/`, collects the harness check
jobs they carry, and prints the **uncovered set**:
the CI checks named neither under `checks:` nor
under `direct:`. The line rides every verdict as a
warning class, never a failure — a check may run
outside the gate deliberately, but it is named
somewhere: declared, listed direct, or printed
uncovered. A workflow file whose shape has drifted
past the read (no `jobs:` section, a line under it
that is not a job entry, bytes that are not UTF-8)
is named as unread with its problem, never guessed
at; a tree with no workflow files names that
absence the same way. The verdict over the declared
set is unchanged either way.

The same refusal of silence extends to the build
itself (issue #722). The coverage read asks whether
CI's checks are covered by the declaration; it
cannot ask whether **the build's own issue** is
covered by the roadmap — and the roadmap check
cannot ask it either, since it compares the
roadmap's stored state against its derived state,
and an issue absent from both sides of that
comparison is invisible to it (the absence #713's
and #663's missing roadmap lines stood in, while
every check on their landings passed). So when a
run names the build's issue (`--issue N`), the gate
also reads the tree's roadmap
(`design/roadmap.yaml`) for that issue's coverage:
the item whose `issue:` field cites it, or whose
prose cites it in the "also cites #N" form the
derivation reads. An issue cited by no item prints
an **uncovered** warning naming the remedy — add
the item through the roadmap's own machinery
(`gameright doc roadmap add`) in the same landing,
or record the exemption — and a citing item whose
stored status is `planned` (not started) prints a
**disagreement** warning over a build that is
landing: the record denies work the build's
existence proves. Both ride the verdict as warning
class, like the coverage line; the verdict over the
declared set stands unchanged, covered or not. The
read is local and narrow — the stored record
against the build's existence, no board reads, no
derivation; the full derivation stays
`doc roadmap check`'s. A tree with no roadmap, or a
roadmap whose items the scan cannot take, names
that state instead of guessing, and a run that
names no issue runs no such read and renders
exactly the verdict it rendered before.

Entries run in declaration order — **all of them**,
even past a miss, because stopping at the first would
rebuild the open → red → fix loop inside the gate.
Each `run:` is split with `shlex` and run **without a
shell**, in the tree root as the working directory,
the environment inherited, stdin closed; no shell
means no pipes or redirection in a declaration — a
declaration is an argv, which is a safety property,
not a limitation. Exit 0 is a pass (one line per
entry: its name, exit and duration). A non-zero exit
is a **miss**: the verdict prints the entry's `fix:`
text **verbatim** first, then the tail of its
captured output (the last 10 lines, labelled with the
full count) as the evidence — the remediation leads
because it is the payload the stdout budget must
never truncate away. An entry that cannot run — its
command cannot be started, does not split into an
argv, or times out (a timed-out entry is killed; a
timeout is not a miss, because the check did not
answer) — is **unrunnable**, its own named class:
never silently skipped, never a pass, and it makes
the run's state **defective**. The states are
`clear` (PASS), `missed` (MISS), `defective` and
`unverified` (the declaration could not be read), and
the run fails on any state but clear. Provenance
rides on the verdict's face: the declaration's path,
the tree, the read instant, and every entry's
declared command beside its outcome. The gate itself
writes nothing; a declared check's own writes are
that check's business.

Genuine test failures are signal, not discipline —
excluded by design, and the verdict says so on its
face, on every run: *this gate runs the preventable
checks the declaration names; test suites are not
landing checks, and this verdict says nothing about
tests.* Enforcement is declaration-shape only, stated
plainly: nothing in a declaration says whether the
command it names is a landing check or a test suite,
and the gate does not pretend to detect intent — no
name-matching, no command sniffing, which would be
intent theatre and would false-fire on legitimate
wrappers. What a repo declares is its own call.

The command is a local CLI surface. It is classified
**write** in the MCP access table — the honest class,
since the call executes the tree's declared commands
and a declared check may itself write — and MCP
dispatch refuses it outright, in the `doc mcp`
shape: a caller who could name a tree and its config
through the server would hold arbitrary code
execution by declaration.

```
gameright status landing-check --root ~/workspace/GameRight
```

## The orientation bundle: `gameright status orient`

A worker briefed onto a tree it has never seen grounds
itself the same way every time: what version is this,
what must the next changelog entry be named against,
which checks gate a landing here, and which prove
rules are in force. Left to explore, it spends its
first stretch of the run on `head`/`ls`/`cat` chains
re-deriving facts the tree already declares — and the
flow family's measurement (issue #552) is that a
packet-fed agent runs zero exploratory reads beyond
its packet. `gameright status orient` is the read that
serves those facts as one bundle, derived fresh at
brief time from the tree's own declared sources, each
fact naming the source it stands on — the status
packet's provenance discipline applied to the tree
itself. The bundle is a read, never a file: it is
derived at the run that asks, so it cannot freeze the
way a hand-maintained copy does.

The bundle carries four sections, each in one of
three states. A section is **read** when its declared
source stands and parses; **undeclared** when the
tree declares no such source — a named absence, never
an invented fact and never a failure on its own; and
**unreadable** when a source the tree does declare
cannot be read or parsed, its problems named. The
run's own state follows: **served** (at least one
section read, none unreadable) passes; **defective**
(any declared source unreadable) fails; and a tree
declaring none of the four sources is **refused**
outright — there is no orientation to serve, and an
empty bundle never passes vacuously.

- **The version line and changelog state**, from the
  changelog toolset's own machinery over the tree's
  declared changelog: the current version (the newest
  tag the changelog's base derivation accepts), the
  declared mode (pooled or sequential), the pending
  pool's count, and the label the pool derives —
  which is the label the next entry must be named
  against. The derivation's scope line prints with
  it, so a label derived over fewer entries than the
  pool holds says so on its face. Entry problems, or
  a mode line that does not parse, withhold the
  derived label: no derivation is served over a
  partial pool.
- **The landing declaration's check set**, resolved
  exactly as `landing-check` resolves it — a
  `--config` path first, then the `landing:` path in
  `design/status.yaml`, then `design/landing.yaml` —
  and parsed by the gate's own declaration parser.
  The bundle serves each check's name and declared
  command, in declaration order; the checks' fix
  text is the gate's business, not the bundle's.
  GameRight's own tree declares no landing set, so
  its bundle names that absence rather than
  inventing one.
- **The prove rules in force**, from
  `design/prove_rules.yaml` read by the prove
  family's own ruleset reader: the declared checks
  in declaration order, each with its enabled state
  and classes; the docs-size limit and its per-kind
  tiers; and the two standing baselines'
  banked-entry counts — `design/file-cap-baseline.json`
  (under the file cap the found module declares) and
  `design/docs-baseline.json` — plus the declared
  prove cases' count from `design/prove_cases.yaml`
  when it stands. A tree with no declared ruleset
  names the built-in defaults' home instead: the
  rules in force are the prove package's own, cited
  to their module, never copied into the bundle —
  a copy would drift from the rules it cites.
- **The rulings governing the point of work**, from
  the tree's decision record at
  `design/rulings.jsonl` (issue #743): one JSON
  record per ruling, each stated with its text,
  its author, the date it was recorded and the
  source it was recorded at, standing in a lifecycle
  — standing, proposed, retired (with its why kept),
  or superseded (by the chain the records name).
  Records scope by path glob and by surface
  (`issue:<n>`, `command:<words>`, `skill:<name>`).
  The section serves the standing rulings governing
  the paths and surfaces the caller names with
  `--path` / `--surface` — the whole tree's governing
  set when it names none — ranked most specific
  scope first, newest first within a tie (the one
  straight borrow from Atlas ADE, whose hook briefing
  proved the order). There is no count cap: a
  briefing budget in bytes holds what the ranking
  puts first, and the overflow is named by id, never
  silently cut. Proposed, retired and superseded
  rulings govern nothing and are counted, not served
  as rules. A ruling due for review is named beside
  the set: due when its governed files have moved
  since its last review (read from the tree's git
  history at the run) or when a review date it
  carries has passed — and where git cannot be read,
  the movement read is named unavailable rather than
  read as stillness.

`--json` prints the bundle itself as JSON instead of
the prose rendering, for a brief or a packet to carry
verbatim. The command is classified **read** in the
MCP access table: it executes nothing the tree
declares, writes nothing anywhere, and is safe to
serve to any briefed worker.

```
gameright status orient --root ~/workspace/GameRight
```

## The friction scrape: `gameright status friction-scrape`

DepthDriver's desks append friction entries to a house
pool file the moment they hit GameRight friction, and
the GameRight desk's scrape converts what holds up
into issues. The scrape ran on a 4-hourly cadence and
nothing fired on the append itself, so every entry
waited up to four hours for conversion. This command
is the machinery the append trigger and the cadence
now share (issue #639), in three parts:

- **The pending read** (the bare run): the pool's
  entries — the `### ` headings under its
  `## Entries` section, in file order — against the
  consumed set, naming every entry no scrape has
  dispositioned as a `Friction pending:` line. The
  consumed set is the headings the state file's
  scrape-run sections record, matched against the
  pool's own headings: a heading may itself contain
  ` — ` (a desk's name can — "Video B — Backup"), and
  one heading may stand as another's prefix, so the
  match is the pool's to make, never a split on the
  separator. Items under the state file's
  `## Not consumed` section do not count — that
  section lists what a scrape deliberately left
  open — and a later run section recording the same
  heading supersedes it. This one computation is
  both paths' read: the append hook fires on it, and
  the cadence run reads it as its worklist.
- **The consume act** (`--record HEADING — NOTE`,
  repeatable, with `--run LABEL`): a scrape records
  its dispositions in the state file through the
  act, in the file's own form — one `## <run>`
  section, one `- <heading> — <note>` line per
  entry, the state file created with its standing
  header when absent. The act validates before it
  writes: a heading the pool does not carry is
  refused by name and nothing is written, and a
  heading already consumed is named as
  already-consumed and never recorded twice. That
  is the dedupe law made mechanical: whichever path
  consumes an entry first, the other's pending read
  no longer offers it, and a second recording is a
  named no-op, not a duplicate.
- **The fired set** (`--fired PATH`, `--record-fired`):
  the append hook's own state, a JSON list of the
  headings it has already fired on. The read names
  the fire set — pending entries not yet fired on —
  as `Friction fire:` lines beside the pending set,
  and `--record-fired` writes the fired set back
  with the fire headings added. The hook's real runs
  pass it; its dry runs never do, so a dry run
  consumes no detection. An entry whose wake was
  lost stands fired-but-unconsumed and is not
  re-fired: the cadence backstop is its guarantee.
  The line shapes are a contract the hook reads by:
  a `Friction fire:` line names exactly one fired
  entry's heading, and the fired-set record the
  `--record-fired` write leaves rides its own
  `Friction fired set:` line at every fire count,
  zero included — a summary under the entry prefix
  would read to the hook as an entry (issue #775,
  where the record line did exactly that and the
  hook woke on the sentence while the check read
  fire=0). The hook's wake condition is the check's
  own RESULT stated form (fire>0); the entry lines
  are the wake's payload, never its trigger.

The hook itself ships in the tree at
`tools/friction-append-hook.sh` — a thin shell over
this command, following the house hook protocol (one
terminal wake or silent decision; the wake payload
names the fired entries, and the scrape the wake
carries runs for exactly those). The desk installs
it beside the house's other hooks; the 4-hourly
scrape cadence remains as backstop, its role changed
from the only route to the guarantee behind the
trigger.

The scrape's reporting carries the same discipline
on both routes: a run that consumed entries appends
exactly one note to the desk's receipts pool,
stating what it consumed and filed; a run that
consumed nothing and filed nothing appends nothing
— silence is a lawful scrape output, and a
paragraph whose whole content is that nothing
happened is a defect (issue #775: the woken runs'
unconditional self-receipt taxed three consecutive
receipts batches with copies of the zero-entry
paragraph). The rule stands in both routes'
instructions — the hook definition's prompt and
the backstop cadence's body — beside this
stated form.

The run's states: `sound` (both files read, the pool
in its shape), `defective` (the pool carries no
entries in its shape — the format drifted, and a
"nothing pending" over a drifted pool would be a
vacuous pass), and `unverified` (a file that had to
be read could not be — a missing pool among them). A
missing state or fired file reads as its empty set:
the files are created by their first write, so
absence is a state, not a gap. The run fails on any
state but sound. The command is classified **by its
arguments** in the MCP access table: the bare run
reads and writes nothing; `--record` and
`--record-fired` write, so those runs write.

```
gameright status friction-scrape --pool ~/workspace/coordination/gameright-friction-pool.md --state ~/workspace/gameright-chat/friction-scrape-state.md
gameright status friction-scrape --pool POOL --state STATE --record "2026-12-15 · Desk · \`surface\` — holds up; filed as #000." --run "2026-12-15 scrape (append trigger)"
```

## The coordination project: the watching tree as a declared project

The checks above all run from a watching tree — the
house's coordination tree, where the status config, the
gates registry and the report's inputs live. Under the
incorporation programme (issue #526) that tree is itself
a declared GameRight project, in place, under a
local-only git home (it carries house-internal record;
no public remote exists for it): its `design/routes.yaml`
names six doors — status, gates, decisions, dispatch,
receipts, programmes — each declaring the surfaces
behind it and the check that guards it, and its
`design/code-map.md` is the surface registry: one row
per surface the coordinating chat produces or trusts,
each with its source, its renderer or check, and its
verdict — gated, or hand-kept and labelled hand-kept.

The declaration is proved the way any project's is, by
the doc family's own checks over the tree as it stands:

```
gameright prove load-graph --root ~/workspace/coordination
gameright doc code-map check --root ~/workspace/coordination
```

Load-graph passes: every design doc the tree carries is
routed, and every routed doc exists. The code-map check
verifies every ticked data file stands where its row
claims (a missing one is named, and fails) and reports
its other half honestly: the tree holds no code files,
so the unmapped half examined nothing and the verdict
is INFO, not a dressed-up PASS. Surfaces whose sources
live outside the tree — the boards, the memory system,
the desks' workspaces — carry rows that name the path
in prose; a tick is a claim about a file in the tree
itself, and the map does not make false ones.

Two non-adoptions are recorded with the declaration,
both knowing decisions: the roadmap machinery is not
adopted for the house's programmes (the driver
checkpoint already carries that record; a second
derivation of the same state is the species the
programme exists to kill), and the status report's
format file carries its hand-kept label in the map and
the routes rather than in the file — the format is the
Author's own words, and the label does not edit them.

## The bot worklist: `gameright status bot-status`

The status group's other command faces the other direction:
not the watched repos' progress, but the tree's own standing
Refactorer work. A tree that adopted the starter carries a
constitution at `protocol/refactorer.md` whose job table —
size-sweep, extract, relocate, docs-sweep, warnscan — is stated
as goal statements, in prose and in a parseable data block.
`gameright status bot-status` reads that table from the tree's
own file (never a built-in copy), measures every job's punch
list with the checks the table names, and prints the loop's
answer:

- **The wake line.** The run records the HEAD commit it
  measured at in `design/bot-status.json`. The next run says
  whether main moved since (and by how much), whether it
  stands where the last measurement stood, or that this run
  is the baseline. A cutter booting against a moved main is
  told the ground shifted instead of trusting stale numbers.
- **The next job.** The first job in the table's order with
  work standing, its goal quoted from the table, and its
  first punch item — one job, one change, on a branch named
  `refactorer/<job-id>`, then stop and report.
- **Every job's list.** Over-floor files and the sweep band
  from `prove file-cap` (plus `prove script-cap` where the
  Godot toolset is installed), unconfessed duplicate groups
  from the `prove dupes` gate, UNMAPPED / MISSING rows from
  `doc code-map check` plus stray scripts, over-budget docs
  from `prove docs-size` at the tree's declared prove-rules
  limit — under its declared tiers, where it declares them —
  and the warnscan baseline's state
  (`design/warnscan-baseline.json`: a Godot tree with none
  saved has that saving as its first punch item).
- **The task queue.** Beside the jobs, the tree's open tasks
  (`design/tasks/`, the `gameright doc task` surface): the
  standing count by status and the first tasks in the
  surface's own index order, each naming its owner, status,
  title and what it needs. The queue is not routed to —
  routing is the job table's — but standing tasks hold the
  report at INFO: a worklist that called a tree quiet while
  handed-over work stood in its queue would be hiding half
  the punch list. A tree with no `design/tasks/` folder has
  not adopted the surface and is told so plainly (a fact
  about the tree, not missing work — it does not hold the
  verdict); an adopted queue with no task files says it is
  empty; a queue the doc toolset's absence leaves unread is
  **not measured**, like a job's missing surface.

A job whose measurement surface the tree does not carry — no
Godot toolset, no code map, no Godot project — is reported
**not measured**, naming what is missing, never as an empty
list; the report only PASSes when every job was measured,
every list is empty, and the task queue stands empty (or was
never adopted). `--dry-run` measures and reports without
recording the wake state. Over MCP the command classifies as
a **write** (it records the wake state), except `--dry-run`.
The command is provided by the gameright-prove package,
where its measurements live; a core-only install's status
group carries `packet` alone.

## The cluster report: `gameright status cluster-report`

The job loop's other half is the report a finished job closes
with. The constitution prescribes the same six fields for
every cluster — the change itself (its link or branch) and
the job id; every file cut with its bytes before and after;
the changelog entry's path; what still stands over the floor,
named; the next job the punch list names; the rough edges —
and `gameright status cluster-report` carries that format as
data, so a report is produced in it rather than remembered
in it:

- **Emit** (the default): print the report skeleton — the
  six fields in the constitution's order, each placeholder
  saying what the field carries. `--job <id>` stamps a job
  id from the tree's own constitution table into the
  skeleton; an id the table does not carry is refused in
  plain words, and so is a tree with no constitution (the
  format is the constitution's).
- **Check** (`--check <file>`): validate a filled report.
  Every field must be present, in order, and answered — an
  explicit "none" is an answer; silence and a leftover
  template placeholder are not. Every Files-cut row must
  carry a path and its bytes before and after, the
  changelog path must stand in the tree, and the job and
  next-job ids must stand in the tree's own job table.
  Every problem is named, all of them; a tree with no usable
  constitution leaves the ids unverified and caps the
  verdict at INFO, saying so. The checker validates the
  format and the references it can stand on — it does not
  re-measure the byte counts, whose provenance (the read
  that produced them) is the reporter's discipline.

Neither mode writes anything; over MCP the command
classifies as a **read**. It is provided by the
gameright-prove package, beside `bot-status`.

## The merge verdict: `gameright status pr-verify`

The verify-and-merge loop used to run as agent prose:
one named probe, a verdict derived by fixed rules, a
merge made or refused on that read. The shape audit
stated the procedure mechanical — the agent was
the careful executor of a deterministic read protocol
at token prices — and issue #729 mechanized it, in the
disposition shape of the attach-and-verify type case
(#717). The command derives the verdict; the skill
that carried the prose is reduced to invoking it and
keeping the judgement residue (conflict resolution on
the branch, which no verdict derives).

The reads are the connector's, saved as files — the
connector call is the caller's, and the command judges
what it is handed. Check state is one read: the GitHub
connector's `pull_request_read` method `get_check_runs`
for the PR (`--check-runs <file>`), beside the same
connector's read of the pull request itself
(`--pr-read <file>`). A read saved straight from the
connector's CLI judges the same as the bare payload —
the envelope is unwrapped one level. The legacy
combined-status route stands refused on this surface,
as it stood in the skill: its payload shape (a `state`
and a `statuses` list, no `check_runs`) is refused on
its face, with the artifact named — total_count 0 /
"pending" forever is an instrument artifact, never
evidence about a PR. An unreadable or misshapen read
refuses in plain words; no verdict is fabricated over
a read the command cannot parse.

The derivation is the skill's fixed rules, unchanged.
Runs repeat across pushes: dedupe by name keeping the
latest `started_at`, and read every run standing in
the newest cluster — two workflow families can carry
one name in the same second. Only settled runs count
as verdicts; a run in progress, including the glitch
shape (a conclusion standing on an uncompleted
status), is a wait, not a colour. An empty read is not
a state: it concludes nothing — unless the PR read
explains it, zero runs beside a conflicting PR being
the conflict's own shape, named as one. Mergeability
is stated as its own half, never folded into the
check colour: the verdict is the conjunction, settled
green AND mergeable, or NOT MERGEABLE with every
reason named — red (the failing runs named),
unsettled, conflicting, draft, or an unread half,
which certifies nothing.

On a red verdict the console also names why (issue
#1842), on its own line beside the per-check table.
For each failing judged check — a settled run whose
conclusion is not success, skipped, or neutral — the
line carries the check's name, its conclusion, and
the fail reason the source read states. The file
form reads that reason from the handed check-runs
payload and does not fetch another page: the run's
output title and summary, then its failure and
warning annotations, and where those are absent a
short tail of the run's output text. A run whose
payload carries none of those states an explicit
reason-unavailable line. The lines print only when
the verdict's state is red. A green verdict, an
unsettled read, an empty read, a partial read, a
conflict, and a draft print none, and the verdict's
own rules are unchanged.

Every run in the payload is accounted for (issue
#898). The lift from the raw payload is an explicit
projection, and a run it cannot attribute is named
on the verdict as a loss, with its reason: a record
that is not a check-run object, or carries no name,
is misshapen; a run carrying a head that is not the
PR read's head is a head mismatch — evidence about
another head, neither judged as this one's nor
dropped in silence (the lifted `head_sha` is spent
on this attribution); a run with no readable
`started_at` the cluster rule cannot place beside
the stamped runs of its name is unseparable. A
superseded run is no loss — its cluster's standing
run represents it, by the dedupe rule above. A
verdict computed over losses states the partial
read on its face and does not certify: the state
reads `partial-read`, NOT MERGEABLE, with the
remedy (re-read the check state for the PR's head
and re-run) — the read never reads cleaner than
its evidence. The sweep's per-head read inherits
the accounting: a head whose runs could not be
attributed reads `partial`, never `empty`, so no
cure is named over an unattributed read.

The verdict also carries a body scan (issue #787)
over the PR read's own text — the body, and the
comments where the read carries them. Twice on the
pack programme a body stating an issue's
non-closure in prose closed that issue on merge:
GitHub's auto-close parser reads a closing keyword
beside an issue reference and cannot read the
negation around it. The scan applies the parser's
own grammar — a closing keyword (close, closes,
closed, fix, fixes, fixed, resolve, resolves,
resolved) beside a `#N` reference, in either order,
with nothing but whitespace between — and flags any
hit on the verdict as a named section, naming the
matched text and the issue it would close. The scan
flags; it does not block: a deliberate close is
legitimate, and the flag is its record. Where the
close is not intended, the convention's form is the
remedy — the standalone Refs line carries the
reference, and the prose states that the programme
continues with no closing keyword beside any issue
number. Where the read carries no body, the scan
states itself unrun rather than passing
silently. The scan never moves the verdict's state.

After the merge — which stays a `gh` act, the
connector's surface not covering it — the same
command judges the landing from fresh reads: a PR
read standing closed with a merge instant is the PR
merged, and with `--issue-read <file>` the closing
issue's state is judged beside it (standing open, it
names the remedy: auto-close can miss; close it by
hand, with the landing note). The remote branch's
deletion is no connector read's field; the verdict
names it as the one remaining read, taken through
`gh`. The command reads only; over MCP it classifies
as a **read**.

The serve form (issue #1698) asks the signal serve
for the same verdict instead of handing reads:
`gameright status pr-verify --serve <URL> --repo
OWNER/REPO --pr N [--issue M]`. The Author's ruling
stands at its head — "PR watchers shouldn't be
polling at all... That's not how a signal system
works." The serve composes the verdict from the
journal (see the signal manual's pr-verdict read):
the PR's own movements, judged through this same
judge, in this same output form — so the two forms
cannot differ by door, and the seat spends no GitHub
API on the asking. The landing half rides the same
composition: a merged record dispatches to the
landing verdict, and a named closing issue's state
reads from the journal's issue movements; the
branch-deletion line stands as the judge words it,
deletion being the repo setting's mechanical
consequence of the merge the journal already
carries. Two states are the serve form's own,
because the journal states them positively: a head
with no settlement in the record reads `unsettled`
(the wait is the verdict — not an empty read, which
is a handed-read shape), and a PR the journal
carries no movement for reads `unknown`, never a
silent green. The file form stands untouched beside
it — the watcher's reconcile fallback hands reads
to the same judge through it.

The reason lines are the door's own read of the
source it already holds (issue #1842). The journal's
run set carries the reduced facts — name, status,
conclusion, suite — and no check output, so the
reason does not ride the composition, and the serve
form does not poll GitHub to fetch one. The verdict
stays the one judge's. Where the answer carries a
`reasons` list, each failing judged check the table
names prints the reason that list states for it
(name, conclusion, and text); where the answer
carries none, each such check prints an explicit
reason-unavailable line. The asking still spends no
GitHub API.

The derived form (issue #1812) removes the seat's
door choice itself. The Author's direction stands at
its head: the watcher "should dynamically change how
it reads depending on whether or not the operating
surface is opted in to the signal chain." With no
door named — no `--serve`, and the ask carrying the
serve form's target (`--repo`/`--pr`) or nothing at
all — the command derives the door from the surface's
own standing state: a signal deployment in the
surface's discovery place (the directory
`$GAMERIGHT_SIGNAL_DEPLOYMENT` names, else the guided
form's default `~/signal-deployment`) whose
`deployment.json` declares the serve's endpoint, and
whose serve answers its health route at the read's
moment. Enrolled, the verdict is the chain's
composition, asked at the derived endpoint through
the serve form itself; not enrolled — no deployment
stands, or its serve does not answer — the verdict
is the file form's over the handed reads, its
refusals unchanged. The derivation runs fresh on
every invocation and keeps no state, so a surface
crossing enrollment — a deployment laid down, a
serve started or stopped — changes its next read's
door with no restart and no configuration act; the
verdict's fields carry the outcome as `enrollment`
(`enrolled` / `not-enrolled`) whenever the door was
derived. A door the caller names itself — `--serve`,
or reads handed with no chain target named — stands
as the caller's own act and is judged exactly as
before, unmarked: the reconcile fallback's handed
reads are evidence handed to the judge, not a
selection the command second-guesses.

The refused-route guard moved with the payload
(issue #672, amended by #729): the skills store still
refuses any bundled skill that names the legacy read
except to refuse it, and now judges the new shape —
verify-and-merge must stand bundled, naming the
command and the canonical read, and the refusal with
its symptom must stand on the command's own surface,
so neither surface can retire it by deletion.

## The landing receipt: `gameright status landing-receipt`

Where `pr-verify` judges handed reads, the landing
receipt (issue #1041) takes the reads itself and
assembles the standard landing report from them.
Every desk reports a landing in the same shape —
the PR's link, its verification, its CI state,
what still needs confirming — and gathered each
fact by hand, per receipt. The gathering is
determined entirely by the PR's record, so it is
mechanized: the command judges nothing of its own
and writes nothing, and the residue the facts do
not cover (a blocker, a collision, the prose
around them) stays the caller's.

The reads are `gh`'s — the fallback `pr-verify`
always named for what the connector's surface
does not cover. Per PR (`--pr NNN` with `--repo
OWNER/REPO`, or `--pr OWNER/REPO#NNN`, repeatable
for a set): the pull request itself (`gh api
repos/<repo>/pulls/<n>`, the same REST shape the
connector's `pull_request_read` returns); its
head's check runs (`.../commits/<head>/check-runs`,
the canonical `get_check_runs` shape, paged
whole); one read per issue the PR's record links;
and the head branch's standing on its home repo.

The issues a PR links are stated as the ones
its own record names, in the two forms the record
carries: a closing keyword beside a reference —
the phrases GitHub's parser acts on, read by the
body scan's grammar — and the standalone `Refs`
line, the convention that carries a reference
without closing it. Each linked issue's closure
state is read from its own read; on a merged PR,
an issue standing open earns the landing
verdict's own remedy beside it (auto-close can
miss; close it by hand, with the landing note).

The receipt's verification half is `pr-verify`'s
verdict over the same reads, printed in its own
words: the settled/green conjunction or the
landing, with contested clusters and projection
losses standing exactly as the verdict names
them — the receipt never re-derives a colour the
judge already derived. The branch line answers
the one read the verdict names as remaining:
standing, deleted (the read answers 404), or —
where the PR read carries no head repository —
deleted with the repository itself.

Every fact in the receipt traces to a read taken
in the run. A fact no read could settle is named
unsettled in the receipt, never smoothed over: a
check read that stops short of its own total
count, an issue read that could not be taken, a
branch read that answers neither standing nor
gone. A PR whose own read cannot be taken earns
no receipt — a plain-words refusal stands in its
place, and the run fails on it. Over MCP the
command classifies as a **read**.

## The dated-entry append: `gameright status record-append`

Every agent desk keeps dated record files — intake
logs, session notes, memory files — and the filing
mechanics are identical everywhere: take the entry's
text, stamp it, append it in the file's standing
format, index it. This command (issue #1049) is
those mechanics as a tool; the Design Inbox desk's
own instance, bound to its chat's memory format,
stays local, and this is the general form:

```
gameright status record-append --file log.md --title "First entry" --entry "Body." --at 2026-12-17T21:05:00-06:00
```

An entry is its `--title` under the calendar date
of its `--at` timestamp (an ISO 8601 instant; the
date is read in the timestamp's own offset, as
written; no `--at` stands on the current UTC
instant). That pair — date and title — is the
entry's whole identity, derived from the inputs on
every run; no ledger is kept, so a re-run of the
same entry appends nothing and says so. The block
is the heading rendered from the format's `heading`
template, a blank line, and the entry text exactly
as handed (taken line-wise, its edge blank lines
trimmed, written in the stated LF form).
Blocks are separated by exactly one blank line; a
block stands when its heading line stands in the
file, and a standing block is never rewritten, even
when the handed text has moved on — append-only
means the first writing stands.

The index line is rendered from the `index_line`
template. The index is a separate file
(`index_file`, relative to the record file's
directory; the default is `INDEX.md` beside it)
whose lines append at its end, or a section of the
record file itself, under `index_heading`, whose
lines append at the section's end — and under an
in-file index the blocks append immediately before
the index heading: entries above, index last. A
line in the index region belongs to the entry when
it carries both the entry's date and its title:
byte-equal to the rendered line, it stands;
different, it is refreshed in place, at its own
position; absent, the line is appended.

The format is configuration (`--config`, a TOML
file): the two templates — each naming `{date}` and
`{title}`, either naming `{timestamp}`, no other
placeholder — and at most one index placement. A
target whose standing form the configuration
cannot match is refused in plain words, its bytes
untouched: a record or index file carrying CRLF
line endings, an in-file index whose heading a
non-empty record file does not carry, a template or
config defect, an empty entry, an unparseable
timestamp. A missing record or index file is
created. The judgment around an entry — what earns
one, how it is tagged — stays with the agent; the
tool files what it is handed. Over MCP the command
classifies as a **write**.

## The sweep: `gameright status pr-sweep`

Where `pr-verify` judges one PR from handed reads, the
sweep (issue #838) walks a repo's open PRs itself and
acts on the ones that cannot verify themselves. It is
the in-repo successor to DepthDriver's local
`tools/pr_sweep.py` — one of the placeholders the
homebrew census stated — shipped in coupled
form: the command, plus the generated workflow that
runs it (a tree carrying the sweep's settings file,
`.github/pr-sweep.yml`, earns
`.github/workflows/gameright-pr-sweep.yml` from
`setup ci`: an hourly schedule and manual dispatch —
triggers no commit message can suppress).

Two legs, and a second axis beside them, carried over
from the placeholder's proven design. A non-draft
head at **zero check runs past the grace window**
blocks, whatever the cause: a suppression directive
in a head commit's message suppresses every workflow
run for the push, and the suppressed PR still reads
MERGEABLE/CLEAN. The second leg names the cause when
the message is it: the head commit's message is
scanned for a CI-suppression directive, matched
structurally — the directive forms are assembled
from fragments at runtime, so the literal directive
stands nowhere in the tool, its tests, or any tree
carrying the guard. A finding posts a named block
comment and applies the block label (a hard stop for
merging); the block lifts when a later head's check
runs judge settled and green under the same union
verdict `pr-verify` derives (issue #865) — each
head's whole check-run read is judged per check
suite, a settled failure dominating a disagreeing
green, so a green run set aside beside a failure
never lifts the block, and a judged run still in
flight holds it as a wait. The cure axis reads head
movement: a conflicted (or zero-runs past grace)
non-draft head that has not moved within the cure
window is named **cure-ready** — its head's last
movement time on its face, the cure label on the PR —
for a cure worker under the standing claim machinery;
the sweep states and dispatches nothing itself,
and the naming lifts when the head moves or the
stall clears.

State lives on the PR itself: the labels, and hidden
markers inside the sweep's own comments — only its
own (bot) comments count, so a repeat pass over an
unchanged head changes nothing, and a label standing
without the sweep's comment under it is a person's
act, never the sweep's to lift. Settings stand in
`.github/pr-sweep.yml` (the block and cure labels,
the grace and cure windows); a tree without the file
sweeps under the defaults. The sweep reads and acts
through the GitHub API with the run's token
(`GITHUB_TOKEN`, else `GH_TOKEN`); the repo is
`--repo` or `GITHUB_REPOSITORY`. `--dry-run` prints
the pass and changes nothing. Over MCP it classifies
as a **write**.

## The seat spans: `gameright status seat-span` and `gameright status seat-table`

The hours of a build live before its PR opens, and
for a long time nothing measured them: the board
knew a PR's eighteen minutes, not the seat's three
hours. Issue #1480's instrument is a per-seat cycle
record — one small file per seat in a store the
deployment declares under **`seat_spans:`** in
`design/status.yaml` (layered like `dispatch:`: a
profile's key wins over the top level; `--store`
bypasses the config entirely) — appended by the
seat itself at its landing, in the landing act:

```
gameright status seat-span --seat 4d3a610c --repo GameRight --issue 1480 --size small --setup-s 145 --build-s 1500 --prove-cheap-s 300 --prove-heavy-local-s 0 --ci-wait-s 600 --landing-s 240 --regates 1 --contention "sole seat under a stand-down"
```

A record carries the seat's id, repo, issue, date,
and size class (`small` or `large` — the filing's
bar is stated on small builds), the contention the
seat ran under in its own words, a re-gate count,
and the phase spans in seconds, cheap-gate time
and heavy-suite time separate by design: `setup`,
`survey`, `build`, `prove_cheap`, `prove_heavy_local`,
`ci_wait`, `landing`. The total is derived, never
stored. One record stands per seat: a second append
under the same seat id is refused — the first
writing stands, as everywhere in this house.

`gameright status seat-table` reads the store back
as the filing's phase table: one markdown row per
seat, then the medians — overall, and the
small-build median against the 1800-second bar the
issue states, with the accrual count standing on
its face (`n of 50`), so a reader can see whether
the median is a verdict or a first specimen. A
malformed record fails the read and names its
file; an absent store refuses in plain words. Over
MCP, `seat-span` classifies as a **write** and
`seat-table` as a **read**.
