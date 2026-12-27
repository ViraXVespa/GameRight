from __future__ import annotations
from .protocol_version import _flag


_ACCESS_2: dict[str, object] = {
    "status issue-event": "write",  # the sorter's acts, aimed by one event
    "status issue-route": "write",  # posts the /route statement and moves the desk: label
    "status closure-sweep": "read",
    "status decisions-check": "read",
    "status scripture-check": "read",
    "status dispatch": "read",
    "status dispatch-check": "read",
    "status gates-check": "read",
    "status gate-check": "read",
    "status figures-check": "read",
    "status source-check": "read",
    "status lag-check": "read",
    "status landing-check": "write",  # executes declared commands; dispatch refuses it outright
    "status signal": "read",
    "status cluster-report": "read",
    "status gauges-check": "read",
    "status mechanism-check": "read",
    "status receipts-check": "read",
    "status receipts-draft": "read",
    "status rows-check": "read",
    "status orient": "read",
    "status friction-scrape": lambda a: bool(a.get("record")) or _flag(a, "record_fired"),
    "status verify-check": "read",
    "status pr-verify": "read",  # judges saved connector reads; writes nothing
    "status landing-receipt": "read",  # assembles receipts from live gh reads; writes nothing
    "status record-append": "write",  # appends the dated block and maintains the record's index
    "status seat-span": "write",  # appends one seat's phase-span record to the store
    "status seat-table": "read",  # renders the store's records; writes nothing
    "status pr-sweep": "write",  # acts on the swept repo: comments and labels
    "status packet": lambda a: not _flag(a, "dry_run"),
    "status report": "write",
    "status populate": lambda a: not _flag(a, "dry_run"),  # fixes the window: writes the flow files and moves the watermarks
    "status generate": "write",  # writes the composed report file; moves no watermark
    # flow — the declaration reads: flow check reads the tree's
    # design/flow.yaml and renders its coherence verdict, flow
    # steps renders the same read as the pipeline view; neither
    # executes a step and neither writes. flow gather executes
    # the gather step and writes the run record — a write, and
    # MCP refuses it like the other executing surfaces. flow
    # understand and flow implement execute their steps the
    # same way — writes both. flow prove executes the prove
    # step — it runs the tree's cases, writes their verdicts
    # to the ledger and the record — a write the same way.
    # flow review executes the review act and writes the run
    # record — a write the same way.
    "flow about": "read",
    "flow check": "read",
    "flow steps": "read",
    "flow gather": "write",
    "flow understand": "write",
    "flow implement": "write",
    "flow prove": "write",
    "flow review": "write",
    # watch — the PR watcher: list and verdict read (verdict
    # judges a recorded payload over a throwaway state and
    # writes nothing); register and unregister write the
    # watch state; reconcile writes state and sink; land
    # merges the PR itself and writes state and sink; serve
    # executes a server and writes both — a write, refused
    # by a read-only server like the other executing
    # surfaces.
    "watch about": "read",
    "watch list": "read",
    "watch verdict": "read",
    "watch register": "write",
    "watch unregister": "write",
    "watch reconcile": "write",
    "watch reconcile-act": "write",
    "watch reconcile-course": "write",
    "watch label-check": "write",
    "watch queue": "write",
    "watch land": "write",
    "watch serve": "write",
    # slice — the worker protocol: about reads; open creates
    # a worktree and seeds its card, start and plan write the
    # card, adjust writes the card and its delta log, expand
    # writes the packet when --out names a file and is a
    # write for the same safe-direction reason as sweep
    # surface (its --check mode writes nothing, but the
    # command's standing form writes). All writes.
    "slice about": "read",
    "slice open": "write",
    "slice start": "write",
    "slice plan": "write",
    "slice adjust": "write",
    "slice commit": "write",
    "slice py": "write",
    "slice gather-pick": "write",
    "slice references": "write",
    "slice expand": "write",
    # sweep — the public-surface sweep: about reads; surface
    # edits public surfaces when it applies an excision, so
    # it is a write even though its queue classes are never
    # touched and a --dry-run writes nothing — the safe
    # direction for a read-only default.
    "sweep about": "read",
    "sweep surface": "write",
    # retire-verify reads everything it judges and writes
    # nothing to a candidate's working tree, but its origin
    # ref fetch updates the candidate repo's refs — a write,
    # as with surface; --no-fetch stands the fetch down.
    "sweep retire-verify": "write",
    # retire-act moves directories into the trash store and
    # fetches origin refs like the verifier; retire-restore
    # moves a directory back out of the store. Both write.
    "sweep retire-act": "write",
    "sweep retire-restore": "write",
    # The expectation checks (issue #1044) fetch the
    # surfaces the caller names and report; they edit
    # nothing and write nothing — reads.
    "sweep read-back": "read",
    "sweep stale": "read",
    # signal — the movement-signaling module: the reads (about,
    # tail, census, metrics, handover, gh-access) resolve live or read the
    # journal and write nothing; setup lays down a deployment,
    # publish appends to a journal (or posts to an endpoint),
    # emit appends one record to an emissions file,
    # serve executes the intake server, staffing persists its
    # episode state on every evaluation and appends its firing
    # to the journal, board-reconcile reads the boards and
    # writes only under --apply (the discharged labels and the
    # face records), merge-regen reads the journal and writes
    # only under --apply (the outcome events, and the render
    # commits it pushes to the target branches), and token
    # writes when it issues or revokes — list only reads.
    "signal about": "read",
    # adapter appends its cycle's events to the journal and
    # persists its cursor state beside it.
    "signal adapter": "write",
    "signal adopt-schema": "write",
    "signal board-reconcile": lambda a: _flag(a, "apply"),
    # capture-review writes its capture set (the view
    # PNGs and the set's manifest).
    "signal capture-review": "write",
    "signal census": "read",
    "signal figcheck": lambda a: _flag(a, "apply"),
    "signal gh-access": "read",
    "signal gpu-account": "read",
    "signal queue-monitor": "read",
    "signal queue-resources": "read",
    "signal queue-status": "read",
    "signal queue-wait": "read",
    # queue-run admits and starts jobs; queue-submit writes
    # the job's record and journals its lifecycle.
    "signal queue-run": "write",
    "signal queue-submit": "write",
    "signal handover": "read",
    "signal merge-regen": lambda a: _flag(a, "apply"),
    "signal metrics": "read",
}
