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
