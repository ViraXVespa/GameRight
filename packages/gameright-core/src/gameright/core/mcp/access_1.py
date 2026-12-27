from __future__ import annotations
from .protocol_version import _flag, _value


_ACCESS_1: dict[str, object] = {
    # mcp-fresh reads the serve. --refresh fast-forwards the checkout
    # the serve named; without that flag the call only reads.
    "doc mcp-fresh": lambda a: _flag(a, "refresh"),
    # mcp-providers: list and check only read (the declarations, the
    # live lists); enumerate writes the record into the declaration
    # file, so it classifies by its action.
    "doc mcp-providers": lambda a: _value(a, "action") == "enumerate",
    "doc new": lambda a: not _flag(a, "dry_run"),
    "doc patch": lambda a: not _flag(a, "dry_run"),
    "doc prune": lambda a: _flag(a, "apply"),
    "doc roadmap": lambda a: _value(a, "action")
    in ("init", "pillar", "milestone", "add", "set", "render")
    or (_value(a, "action") == "sync" and not _flag(a, "dry_run"))
    or (_value(a, "action") == "milestones" and not _flag(a, "dry_run"))
    or (_value(a, "action") == "diagnose" and _flag(a, "fix")),
    "doc routes": "read",
    "doc skills": "read",
    "doc task": lambda a: _value(a, "action") in ("new", "update", "done", "index")
    and not _flag(a, "dry_run"),
    "doc tunable": lambda a: _value(a, "action") in ("set", "add")
    and not _flag(a, "dry_run"),
    # setup — the bootstrap group: `about` reads; `ci` writes the
    # workflow file, except a --check run, which is a pure drift read.
    # `proof` reads the record, except a --record run, which runs the
    # owed checks and rewrites the block, and a --run run, which runs
    # the closing set whole.
    "setup about": "read",
    "setup ci": lambda a: not _flag(a, "check"),
    # `consolidate` aligns the stamps and renders every
    # surface in the tree — every form writes, the
    # uncommitted form included (the stamps and the renders
    # stand in the working tree).
    "setup consolidate": "write",
    # `generate` pulls, remakes the generated surfaces in the
    # tree and stages what they change — every form writes,
    # --no-pull included (the remake and the staging stand).
    "setup generate": "write",
    # `hooks` installs and uninstalls — both write — except
    # a --check run, which only reads the hook back.
    "setup hooks": lambda a: not _flag(a, "check"),
    "setup install-check": "read",  # reads the install back; writes nothing
    # `merge-driver` resolves and installs — both write — except
    # a --list run, which only prints the declarations.
    "setup merge-driver": lambda a: not _flag(a, "list"),
    # `merge-render` is the on-demand render (GR #2027): it
    # renders the publish-rendered surfaces on the tree — every form
    # writes, the uncommitted form included (the renders
    # stand in the working tree), and --commit commits them.
    "setup merge-render": "write",
    "setup pretool": lambda a: not _flag(a, "check"),
    "setup proof": lambda a: _flag(a, "record") or _flag(a, "run"),
    "setup starter": lambda a: not _flag(a, "classify"),
    # `verify` is the verify-only read over the generated
    # surfaces: it renders in scratch worktrees it removes and
    # writes nothing to the judged tree.
    "setup verify": "read",
    # status — the packet run reads GitHub and local roadmaps, but
    # writes the packet file and moves the requester's watermarks;
    # a --dry-run run writes nothing. The report run generates a
    # packet, so it writes as the packet does. The active-check
    # and mechanism-check runs read the checkpoint, the boards
    # and the declared substrates and write nothing; the
    # claims-check run reads the boards alone, and writes
    # nothing either. The claim run is the family's acting
    # half: it posts the §3 grammar block and the board's
    # claim label to one issue, so it writes. The gauges-check run reads the boards,
    # the committed badges and the configured checkouts, and
    # writes nothing either. The receipts-check run reads
    # the named boards and the batch it is handed, and
    # writes nothing either. The receipts-draft run reads
    # the named boards — their merged PRs, their linked
    # issues and their heads' check-runs — and prints the
    # batch's skeleton to the caller's output, and
    # writes nothing either. The gates-check run reads
    # the approval-gates registry it is pointed at, and
    # writes nothing either. The figures-check run reads
    # the record files it is handed — the sources and,
    # when named, the claims file — and writes nothing
    # either. The source-check run reads the claims
    # file it is handed and the live sources the
    # claims name — PyPI, RDAP, the GitHub account
    # read, the count's roots, the quotation's source
    # — and writes nothing either. The rows-check run reads
    # the boards and their code-maps, and writes
    # nothing either. The dispatch run renders one
    # entry's brief to the caller's output and writes
    # nothing; the dispatch-check run reads the store,
    # the registry and the cited sources, and writes
    # nothing either. The signal run reads the same
    # registry and prints its verdict or the signal
    # text; printing is not a write to any surface the
    # house keeps, and no watermark moves. The
    # verify-check run reads the named claims sources
    # and the substrates they name, and writes
    # nothing either. The decisions-check run reads
    # the decisions register, the sources its entries
    # cite and the boards its cards name, and writes
    # nothing either. The scripture-check run reads
    # the ruling records and the sources their quoted
    # spans cite, and writes nothing either. The
    # closure-sweep run reads the named issue's board
    # record, its cross-references and every linked
    # item's state, and writes nothing either — the
    # gate is consulted, the close is not performed.
    # The lag-check run reads the
    # surfaces it is named and writes nothing either.
    # The orient run reads the tree's declared sources
    # (its changelog, its landing declaration, its prove
    # records) and writes nothing either — the bundle is
    # served, not stored.
    # The friction-scrape run reads the friction pool
    # and the consumed set and writes nothing; its
    # --record act writes the consumed set and its
    # --record-fired act the append hook's fired set,
    # so it classifies by its arguments, like the
    # packet.
    # The landing-check run is the family's one
    # execution surface: it runs the commands the
    # tree's own declaration names, and a declared
    # check may itself write — so it classifies as
    # writing here, and dispatch refuses it outright
    # below, as it refuses the server itself: executing
    # config-declared commands is a local CLI act, not
    # a call a server caller may make by naming a tree.
    "status about": "read",
    "status active-check": "read",
    "status bullets-gather": "read",
    "status bot-status": lambda a: not _flag(a, "dry_run"),
    "status claims-check": "read",
    "status claim": "write",
    "status claims-sweep": "write",  # acts on the swept repo: comments and the claim label
    "status claims-event": "write",  # the sweep's acts, aimed by one event
    "status issue-sort": "write",  # acts on the sorted repo: comments and the row:/desk: labels
}
