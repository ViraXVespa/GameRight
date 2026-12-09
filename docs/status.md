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
   up.

## Configuring the watch

`design/status.yaml` is written in the routes.yaml subset — block
style, two-space indents, no YAML library involved:

```yaml
mode: rolling
repos:
  - acme/widgets
  - acme/gadgets
requesters:
  hub:
    mode: archive
    repos:
      - acme/widgets
      - acme/gadgets
      - acme/sprockets
  gadget-watch:
    repos:
      - acme/gadgets
checkouts:
  acme/widgets: ~/workspace/widgets
  acme/gadgets: ~/workspace/gadgets
```

This is the same example `gameright status about` prints, from
the one copy the tool itself carries; a test runs it through the
config parser, so the block cannot drift from the shape the tool
accepts. (Write pools in block style, as here — the subset
parser does not carry a flow list folded over two lines.)

- `--requester <name>` selects a profile. A name with no saved
  profile still works: it watches the default pool, under its
  own watermarks. `--repo owner/name` (repeatable) overrides the
  pool for one run; `--mode` overrides the output mode.
- A malformed config is a plain-words refusal before anything is
  written, and an empty pool refuses too — the tool never reports
  success over an empty universe.

## Watermarks: whose window is it?

The tool's only state is `design/status-watermarks.json`: for
each (requester, repo), the instant that requester's last
successful run began. The packet's per-repo `window` names the
`since`/`until` its deltas cover.

- **Per requester.** One agent's pull never consumes another
  agent's delta: the hub's report, a timer job, and a repo chat's
  own check each track their own window.
- **Anti-silent-loss.** A repo whose GitHub read fails does not
  advance its watermark — the next run re-covers the gap — and
  its packet section says `read: failed` with the problem in
  plain words. It never carries fabricated zero counts.
- **First runs are baselines.** A requester's first packet for a
  repo reports the snapshot (open issues, open PRs, roadmap) with
  empty delta lists; deltas count from that run on.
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

Top level: `requester`, `mode`, `generated_at`, and `repos` —
one section per watched repo:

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
- `notes`: plain-words notes (e.g. why a roadmap was not read).
- A failed repo's section is `{repo, read: "failed", problem}` —
  and nothing else.

## The roadmap read

The roadmap half reads the repo's own `design/roadmap.yaml` —
from the local checkout named in `checkouts:`, never from a
remote guess. No checkout configured: the section is omitted
and a note says so. A checkout with no roadmap file: the section
is omitted, silently — the repo has no roadmap, and the packet
carries no placeholder for one. The summary mirrors the roadmap
model's counting (the plan counts; stretch joins only in the
stretch phase; the pen never counts), computed by a small
summary reader in core; a source outside its subset degrades to
a note, never a guessed count.

## Honest degradations, and the MCP note

Reads go through the `gh` CLI. No `gh`, no network, or an
unreadable repo degrades that repo's section only; if every repo
fails, the run's status is INFO (the packet still records the
failures) — never a PASS over nothing. `gh` is an optional dep
for exactly this reason (`gameright prove deps` reports it).

Over MCP, `status packet` classifies as a **write** — it writes
the packet file and moves watermarks — except `--dry-run`,
which writes nothing and classifies as a read. See
[core.md](core.md) for core's other commands.
