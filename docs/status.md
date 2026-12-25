# Status packets: progress reports without the manual tracking

Part of [GameRight](../README.md). `gameright status packet`
polls a pool of watched GitHub repos and writes one tight JSON
packet holding everything a status report needs: per repo, the
issues created and closed since the last run, the issues still
open, the PRs merged since the last run, the PRs currently open,
and — where the repo carries a GameRight roadmap — its progress.
The coordinator (or the timer job) runs the tool; the report is
written from the packet, not from memory and re-derivation.

## Topic pages

| Page | What it answers |
| --- | --- |
| [the-loop.md](status/the-loop.md) | The loop |
| [configuring-the-watch.md](status/configuring-the-watch.md) | Configuring the watch |
| [watermarks-whose-window-is-it.md](status/watermarks-whose-window-is-it.md) | Watermarks: whose window is it? |
| [output-modes-rolling-or-archive.md](status/output-modes-rolling-or-archive.md) | Output modes: rolling or archive |
| [the-packet-field-by-field.md](status/the-packet-field-by-field.md) | The packet, field by field |
| [the-roadmap-read.md](status/the-roadmap-read.md) | The roadmap read |
| [the-door-axis.md](status/the-door-axis.md) | The door axis |
| [honest-degradations-and-the-mcp-note.md](status/honest-degradations-and-the-mcp-note.md) | Honest degradations, and the MCP note |
| [report.md](status/report.md) | The wired report: gameright status report |
| [populate.md](status/populate.md) | The Status Update flow: gameright status populate and gameright status generate |
| [bullets-gather.md](status/bullets-gather.md) | The bullets gather: gameright status bullets-gather |
| [active-check.md](status/active-check.md) | The Active Work cross-check: gameright status active-check |
| [mechanism-check.md](status/mechanism-check.md) | The checkpoint mechanism gate: gameright status mechanism-check |
| [claims-check.md](status/claims-check.md) | The claims ledger: gameright status claims-check |
| [claim.md](status/claim.md) | The claim act: gameright status claim |
| [claims-sweep.md](status/claims-sweep.md) | The claims sweep: gameright status claims-sweep and gameright status claims-event |
| [issue-sort.md](status/issue-sort.md) | The board-organization actors: gameright status issue-sort, gameright status issue-event and gameright status issue-route |
| [gauges-check.md](status/gauges-check.md) | The roadmap gauges: gameright status gauges-check |
| [receipts-check.md](status/receipts-check.md) | Receipts completeness: gameright status receipts-check |
| [receipts-draft.md](status/receipts-draft.md) | Drafting the batch: gameright status receipts-draft |
| [gates-check.md](status/gates-check.md) | The approval gates: gameright status gates-check |
| [gate-check.md](status/gate-check.md) | The dispatch-time consultation: gameright status gate-check |
| [figures-check.md](status/figures-check.md) | The figures: gameright status figures-check |
| [source-check.md](status/source-check.md) | The sources: gameright status source-check |
| [signal.md](status/signal.md) | The signal gate: gameright status signal |
| [rows-check.md](status/rows-check.md) | The row cache: gameright status rows-check |
| [dispatch.md](status/dispatch.md) | The dispatch records: gameright status dispatch and gameright status dispatch-check |
| [verify-check.md](status/verify-check.md) | The verification evidence: gameright status verify-check |
| [decisions-check.md](status/decisions-check.md) | The decisions register: gameright status decisions-check |
| [scripture-check.md](status/scripture-check.md) | The ruling records: gameright status scripture-check |
| [closure-sweep.md](status/closure-sweep.md) | The closure sweep: gameright status closure-sweep |
| [lag-check.md](status/lag-check.md) | Continuity lag stamps: gameright status lag-check |
| [landing-check.md](status/landing-check.md) | The done-before-open gate: gameright status landing-check |
| [orient.md](status/orient.md) | The orientation bundle: gameright status orient |
| [friction-scrape.md](status/friction-scrape.md) | The friction scrape: gameright status friction-scrape |
| [coordination-project.md](status/coordination-project.md) | The coordination project: the watching tree as a declared project |
| [bot-status.md](status/bot-status.md) | The bot worklist: gameright status bot-status |
| [cluster-report.md](status/cluster-report.md) | The cluster report: gameright status cluster-report |
| [pr-verify.md](status/pr-verify.md) | The merge verdict: gameright status pr-verify |
| [landing-receipt.md](status/landing-receipt.md) | The landing receipt: gameright status landing-receipt |
| [record-append.md](status/record-append.md) | The dated-entry append: gameright status record-append |
| [pr-sweep.md](status/pr-sweep.md) | The sweep: gameright status pr-sweep |
| [seat-span.md](status/seat-span.md) | The seat spans: gameright status seat-span and gameright status seat-table |
