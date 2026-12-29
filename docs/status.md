# Status packets: progress reports without the manual tracking

Status: current
Read when: status packets or watched-repo polling

Part of [GameRight](../README.md). `gameright status packet`
polls a pool of watched GitHub repos and writes one tight JSON
packet holding everything a status report needs: per repo, the
issues created and closed since the last run, the issues still
open, the PRs merged since the last run, the PRs currently open,
and — where the repo carries a GameRight roadmap — its progress.
The coordinator (or the timer job) runs the tool; the report is
written from the packet, not from memory and re-derivation.

| Job | Open |
| --- | --- |
| The loop and the packet: the watch, its watermarks and output modes, the packet field by field, the roadmap read, the door axis, and the honest degradations | [the-loop.md](status/the-loop.md), [configuring-the-watch.md](status/configuring-the-watch.md), [watermarks-whose-window-is-it.md](status/watermarks-whose-window-is-it.md), [output-modes-rolling-or-archive.md](status/output-modes-rolling-or-archive.md), [the-packet-field-by-field.md](status/the-packet-field-by-field.md), [the-roadmap-read.md](status/the-roadmap-read.md), [the-door-axis.md](status/the-door-axis.md), [honest-degradations-and-the-mcp-note.md](status/honest-degradations-and-the-mcp-note.md) |
| The wired report and the Status Update flow, and the bullets gather | [report.md](status/report.md), [populate.md](status/populate.md), [bullets-gather.md](status/bullets-gather.md) |
| The cross-checks: active work, the checkpoint mechanism, figures, sources, the signal gate, the row cache, verification evidence, decisions, and the ruling records | [active-check.md](status/active-check.md), [mechanism-check.md](status/mechanism-check.md), [figures-check.md](status/figures-check.md), [source-check.md](status/source-check.md), [signal.md](status/signal.md), [rows-check.md](status/rows-check.md), [verify-check.md](status/verify-check.md), [decisions-check.md](status/decisions-check.md), [scripture-check.md](status/scripture-check.md) |
| Claims: the ledger, the claim act, and the claims sweep | [claims-check.md](status/claims-check.md), [claim.md](status/claim.md), [claims-sweep.md](status/claims-sweep.md) |
| The board actors and the dispatch records, and the seat spans | [issue-sort.md](status/issue-sort.md), [dispatch.md](status/dispatch.md), [seat-span.md](status/seat-span.md) |
| Receipts: completeness, the draft, and the dated-entry append | [receipts-check.md](status/receipts-check.md), [receipts-draft.md](status/receipts-draft.md), [record-append.md](status/record-append.md) |
| The gates: the approval gates, the dispatch-time consultation, and the stop check | [gates-check.md](status/gates-check.md), [gate-check.md](status/gate-check.md), [stop-check.md](status/stop-check.md) |
| The roadmap gauges | [gauges-check.md](status/gauges-check.md) |
| Landing and closure: the done-before-open gate, the landing receipt, the closure sweep, continuity lag, and the orientation bundle | [landing-check.md](status/landing-check.md), [landing-receipt.md](status/landing-receipt.md), [closure-sweep.md](status/closure-sweep.md), [lag-check.md](status/lag-check.md), [orient.md](status/orient.md) |
| The merge verdict | [pr-verify.md](status/pr-verify.md) |
| The sweeps and standing reads: the PR sweep, the friction scrape, the cluster report, the bot worklist, and the coordination project | [pr-sweep.md](status/pr-sweep.md), [friction-scrape.md](status/friction-scrape.md), [cluster-report.md](status/cluster-report.md), [bot-status.md](status/bot-status.md), [coordination-project.md](status/coordination-project.md) |
