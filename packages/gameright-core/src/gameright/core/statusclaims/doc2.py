"""The check runs inside ``status report``'s code path — the
packet build computes the section from its own repo read
plus one claims read per repo, after the report's input
validation — and standalone as ``gameright status
claims-check``, which reads the same boards, writes
nothing, moves no watermark (the state file is never
opened), and exits non-zero on a collision or on a board
it could not read. A lapse alone never fails it. The
packet section is the structured record (per-repo,
per-issue, per-claim verdicts and the read's provenance);
the rendered report prints the section's plain-words lines
in its Active Work area. The boards are read through the
same ``gh`` seam step 1 uses — no new network surface.

**The per-repo claims mode (issue #680).** The status
config's ``claims_mode:`` setting declares, per repo,
whether the ledger reads the board at all: ``read`` (the
default, and the standing behaviour when nothing is
declared) reads and gates it; ``off`` skips it — neither
the packet's ledger nor the standalone check reads the
board — and the section names it off, a verdict of its own
beside ``read`` and ``unverified``: an off board is a
declaration, an unread board is an unknown, and the two
never stand in for each other. The mode governs the
house's reading, never the act of claiming: a §3 claim
comment on an off board is still a comment, and only the
protocol's own discipline governs the act — the ledger
simply does not read there.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status claims-check`` is a **read** — it writes nothing
and moves no watermark. ``status claim`` is a **write** —
it posts to the board. ``status claims-sweep`` and
``status claims-event`` are **writes** — they post the
sweep's act records and reconcile the claim label.
"""
