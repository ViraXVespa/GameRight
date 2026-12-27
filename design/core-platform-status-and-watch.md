# Status, watch, and sweep

Status: current plan  
Read when: the standing reads' design — the status packet family, the PR watcher, and the public-surface sweep

The standing reads are how the system reports its own state. Their shared design rule: **a read reports the record; it does not re-derive it.** Each read below consumes a record another part of the system keeps, and states its degradations honestly rather than filling gaps from memory.

## The status packet

`gameright status packet` polls a pool of watched GitHub repos and writes one JSON packet: per repo, the issues created and closed since the last run, the open issues, the PRs merged since the last run, the PRs currently open, and — where the repo carries a GameRight roadmap — its progress, read on the roadmap's door axis. Watermarks bound the window: a packet states what changed since the last packet, and the window's ownership is part of the record, not a parameter guessed at read time. The report (`gameright status report`) is written from the packet; a report composed from memory and re-derivation instead is the defect this design exists to prevent.

Around the packet stand its family, each a check on one part of the record: **claims** (the claim and release acts, their ledger and sweep, closure), **receipts** (completeness, the draft, landing receipts), **pr-verify** (the verify-and-merge verdict, read through the watcher), **landing** (the landing check and its citations), **board actors** (issue sort, seat spans, dispatch records, friction), **gates** (the approval-gates registry and its check), **cross-checks** (active work, decisions, figures, gauges — the packet's claims read against their sources), and **orient** (the repo-orientation bundle a cold reader starts from).

## The watcher

`gameright watch` is the PR watcher: it reads the board's standing state — PRs, their checks, their reconciliation against a moving main — and renders verdicts from that record. It does not poll GitHub as a query surface; GitHub is a signal source, and the watcher's reads populate from it on the standing cadence. The reconciliation course (merge-up, regeneration, bank) is machinery the watcher drives on the default path, unattended end to end; an agent's response is needed only when a genuine issue exists to be addressed.

## The sweep

`gameright sweep` is the public-surface sweep: it reads the surfaces a tree publishes — its docs, its generated surfaces, its standing claims — against their expectations, and performs safe retirement of what the record shows is dead. Its verdicts name the surface and the expectation, in the shared RESULT grammar; a surface that cannot be read is named as unread, never passed over in silence.
