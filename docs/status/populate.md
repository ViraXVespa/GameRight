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
