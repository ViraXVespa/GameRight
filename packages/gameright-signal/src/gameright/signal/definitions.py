"""The signal group's command definitions.

This package registers through the ``gameright.commands`` entry
point (see this package's pyproject) — core discovers and merges
these definitions with every other installed provider; nothing here
is imported by core, and an install without this distribution has
no signal group. That is the module's excludability, in the
registry's own mechanism.
"""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry

HANDLERS = "gameright.signal.commands"


def _cmd(name: str, help_text: str, handler: str, args: tuple = ()) -> Command:
    return Command(name=name, group="signal", help=help_text, handler=f"{HANDLERS}:{handler}", args=args)


def register(registry: Registry) -> None:
    register_about(registry, "signal")
    registry.register(_cmd(
        "setup",
        "Stand up a signaling deployment from the package's own routes (with no --root and no --guided: print the steps).",
        "setup_cmd",
        args=(
            Arg("root", help="Deployment directory to lay down."),
            Arg("guided", kind="flag", help="The guided form (issue #1556), the one the guide (docs/signal-setup-guide.md) walks: a single-machine deployment whole — the standing default directory (~/signal-deployment) when --root names none, the local surface enrolled as 'muse' when --agents names none, the one publish token placed beside the deployment where its readers read it, and the walk's next steps printed in order."),
            Arg("repos", help="Comma-separated repos to watch, e.g. owner/repo,owner/repo."),
            Arg("agents", help="The deployment's one publish-token name (default: orchestrator; guided, with none named: muse). More than one name is refused: one token per deployment, and a surface names itself with --desk and --worker."),
            Arg("port", type="int", default=8790, help="Endpoint port (default 8790)."),
            Arg("host", help="Endpoint host (default 127.0.0.1)."),
            Arg("tz", help="The deployment's display timezone, an IANA name (default: UTC; signal times render in it)."),
            Arg("flag-receiver", help="The receiver flag signals route to — the deployment's flag-owning desk (default: flag-desk)."),
            Arg("journal-backend", help="Journal store: postgres, the flagship store (issue #1091), or sqlite, the afterthought backend for a small standalone deployment."),
            Arg("journal-dsn", help="The Postgres DSN (with --journal-backend postgres); may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Written to deployment.json; never printed."),
            Arg("domain-init", kind="flag", help="Declare the domain layer (issue #1772): the deployment serves on the domain layer, its data stood by the setup act's initialization — the operator's populate command at stand-up, which setup's output names; the serve's startup takes no part in it — it polls the state and the page is ready (issue #1834). Recorded as deployment.json's domain_init; a deployment whose database is not Postgres cannot honour it and setup refuses in plain words."),
        ),
    ))
    registry.register(_cmd(
        "populate",
        "Corpus population at signal server initialization (issue #1772): the GitHub ingress's initialization act — one pass over the repository's two paginated endpoints (issues in all states, pull requests among them; issue comments whole), landing the corpus on the domain tables through the write side's own forms, with a manifest stating the measured cost. The boundary law's two cases are its whole charter: populate a new server (the default act, where the repo stands unpopulated), or catch up after an outage (--catch-up, the watermark form: only the records updated since the standing corpus's newest updated_at, GR #1802). The full re-pull (--full) stands inside the outage case as its reconciliation of last resort — the only form that sees a hard deletion. No per-question queries stand anywhere on the path, and no schedule repeats the pull.",
        "populate_cmd",
        args=(
            Arg("repo", help="The repo to populate, owner/name (without --deployment: the one repo; with --deployment and none named: every watched repo that stands unpopulated)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home, and its claim boards judge the population's claim movements."),
            Arg("catch-up", kind="flag", help="Catch up after an outage — the watermark form (issue #1802): pull only the records updated at or after the standing corpus's newest updated_at (the gap), landing them through the write side's own forms; the manifest states the bound it pulled under. The operator's explicit act. Where no watermark stands (a corpus landed before the tables carried updated_at), the act refuses in plain words and names the full re-pull as the cure."),
            Arg("full", kind="flag", help="Pull the corpus whole even where the repo stands populated — the full re-pull, the reconciliation of last resort: the only form that sees a hard deletion, and the cure where no watermark stands. The operator's explicit act; not the catch-up's shape."),
            Arg("out", help="Write the manifest as JSON to this path (the lines print either way)."),
        ),
    ))
    registry.register(_cmd(
        "relay-ask",
        "The relay (issue #1821): a worker that hits something it cannot understand to continue asks instead of despawning. One call, one transaction — the entry written to the relay table, the worker's own row flagged with the entry's id (direction_requested in the read layer), the notice fired at commit — and then the call's second half: it LISTENs and hangs until the answer's write wakes it, prints the answer as its own return, and clears its flag in the act of resuming. No polling stands in the path. The wait is re-enterable: the state lives in the row, not the call — a cut call re-fires the ask against the same entry (--relay-id, or the standing flag itself), and an answer that landed meanwhile returns immediately. --no-wait writes the ask and returns with the entry standing; --timeout bounds the wait at the caller's bound, the platform's, never the machinery's.",
        "relay_ask_cmd",
        args=(
            Arg("worker", required=True, help="The asking worker's name — the row the flag stands on."),
            Arg("target", required=True, help="The worker the entry targets: a desk root, or the worker the question is for."),
            Arg("message", help="The question, stated (a fresh ask refuses without one; a re-attach reads the standing entry's)."),
            Arg("relay-id", type="int", help="Re-attach to a standing entry by its id: the entry returns as it stands, answered or waiting."),
            Arg("no-wait", kind="flag", help="Write the ask and return with the entry standing — the wait re-enters by re-firing the ask."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound). Reaching it cuts the call, never the wait: the entry and the flag stand."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ),
    ))
    registry.register(_cmd(
        "relay-answer",
        "The relay's desk side (issue #1821): write the answer to a standing entry's own row — the answer, the answerer, and the moment in one act, its notice the write the waiter hangs on. The authority is enforced by the answering worker's row: the entry's target, its target's desk root, and main; anyone else's answer is refused in plain words. --close is the desk closing an entry by hand: the same write, the closing words standing as the answer the waiter reads.",
        "relay_answer_cmd",
        args=(
            Arg("worker", required=True, help="The answering worker's name — the row the authority reads."),
            Arg("entry", type="int", required=True, help="The relay entry's id."),
            Arg("answer", help="The answer, stated (with --close: the closing words the waiter reads as its answer)."),
            Arg("close", kind="flag", help="Close the entry by hand instead of answering it: an answer-shaped write, never a silent end."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ),
    ))
    registry.register(_cmd(
        "assignment-record",
        "The assignment record's read (issue #1187, slice S1 under issue #1925): the refill loop's outcomes and the shadow record together, read off the domain layer's tables — the seatings the loop took (the outbox's seat.refilled rows) and the seats it left standing with their reasons (seat.unfilled), beside the shadow's computations: at every finish the loop answers, the standing experiment's would-be seating stands computed through the draw's own acts under a savepoint that always rolls back — never a claim, a worktree, a Job, or a delivery — and recorded, graded against the next seating that stands for the desk under the design's divergence classes (agreement; chose-differently; shadow-unfilled; actual-over-leg; stale-face). Read-class, and its MCP op with it (issue #1191's gap 3, no exception entry): the read the record's evidence stands on, the flip's record included.",
        "assignment_record_cmd",
        args=(
            Arg("desk", help="Narrow the record to one desk (its name as the assignments table states it)."),
            Arg("limit", type="int", default=50, help="Max rows of each half to print, newest first (default 50)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ),
    ))
    registry.register(_cmd(
        "serve",
        "Run a deployment's publish endpoint and GitHub webhook receiver.",
        "serve_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its deployment.json)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("tokens", help="Token file path (without --deployment)."),
            Arg("webhook-secret", help="GitHub webhook secret (without --deployment)."),
            Arg("port", type="int", default=8790, help="Endpoint port (default 8790)."),
            Arg("host", help="Endpoint host (default 127.0.0.1)."),
        ),
    ))
    registry.register(_cmd(
        "publish",
        "Publish one movement event — to a deployment endpoint (--url + --token) or straight into a journal.",
        "publish_cmd",
        args=(
            Arg("type", kind="positional", help="Event type, e.g. worker.started."),
            Arg("summary", help="One-line summary of the movement."),
            Arg("line", help="The worker's own viewer line: plain language for an outside viewer, at most 15 words, written by the worker doing the work at the moment of movement (issue #951). Over the limit the line is refused, never trimmed."),
            Arg("repo", help="Repo the movement belongs to, owner/name."),
            Arg("issue", type="int", help="Issue number the movement references."),
            Arg("pr", type="int", help="PR number the movement references."),
            Arg("issue-ref", help="The work's reference in the desks' form, e.g. GameRight#951 (carried as the record's issue_ref)."),
            Arg("desk", help="The desk the movement names (the envelope's sub_contact) — for a direction event (type principal.directed, issue #1082), the desk the Author directed."),
            Arg("worker", help="The worker the movement names — for a direction event, the worker the Author directed, where the direction was aimed at one."),
            Arg("source-key", help="The source record's identity (default: a CLI-stamped key)."),
            Arg("ingress", help="Ingress name for a direct journal publish (default: cli)."),
            Arg("url", help="Deployment endpoint base URL (with --token)."),
            Arg("token", help="The deployment's one publish token (with --url). Surfaces share it and name themselves with --desk and --worker."),
            Arg("deployment", help="Deployment directory (for a direct journal publish)."),
            Arg("journal", help="Journal path (for a direct journal publish)."),
        ),
    ))
    registry.register(_cmd(
        "emit",
        "The dispatch/finish wrapper: append one worker emission record to a deployment's emissions file, for the runtime adapter's intake.",
        "emit_cmd",
        args=(
            Arg("kind", kind="positional", help="started | finished | flag-stopped | flag-cleared — the wrapper act being reported."),
            Arg("worker", help="The worker's id."),
            Arg("issue", help="The work's anchor, e.g. GameRight#951 (carried as the record's issue_ref)."),
            Arg("desk", help="The emitting desk's board name (the envelope's sub_contact)."),
            Arg("line", help="The worker's own viewer line: plain language, at most 15 words, required — refused without one, never trimmed."),
            Arg("label", help="The worker's work label, its own words for the work in its hands (started only)."),
            Arg("phase", help="The worker's GUIP phase, stated by the worker itself: gather | understand | implement | prove (issue #1079)."),
            Arg("door", help="The worker's door: a door of the carried map (design/routes.yaml) — the door the work's address resolves to — stated as the door's name or as the door.job address the work was dispatched under; the wrapper resolves it against the standing tree's map and carries the door alone (issues #1157, #1229)."),
            Arg("parent", help="The worker that spawned this one, where the record knows it."),
            Arg("readonly", kind="flag", help="The worker's read-only standing (started only): a read/measure/report-only worker, excluded from the pool-staffing comparison's counted set (issue #1453)."),
            Arg("proof", help="The finish's proof reference (finished only)."),
            Arg("species", help="The flag's species (flag-stopped only, issue #1693): review-checkpoint | approval — the kind of stop the flag made, never the notice's text or the flagged content."),
            Arg("act-blocked", help="The act the flag blocked, in plain words (flag-stopped only): the read, the push, the install it stopped."),
            Arg("tree", help="The tree the stopped seat stood in (flag-stopped only)."),
            Arg("clearance", help="The clearance's form (flag-cleared only, issue #1693): author-word | re-seat | review-pass."),
            Arg("started-at", type="float", help="The start's epoch moment (finished: the start it closes; default: now)."),
            Arg("finished-at", type="float", help="The finish's epoch moment (finished only; default: now)."),
            Arg("file", help="The emissions file to append to."),
            Arg("deployment", help="Deployment directory (the emissions file is its emissions.jsonl)."),
            Arg("root", help="The tree whose carried map (design/routes.yaml) the stated door resolves against (default: the nearest tree carrying the map over the working directory)."),
        ),
    ))
    registry.register(_cmd(
        "tail",
        "Read the journal: events in order, dead letters named, the chain verified.",
        "tail_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("from-seq", type="int", default=1, help="First sequence to read (default 1)."),
            Arg("limit", type="int", default=50, help="Max events to print (default 50)."),
        ),
    ))
    registry.register(_cmd(
        "adapter",
        "One cycle of a surface's Surface Adapter process (issue #1723): poll the surface's input into the journal through its drivers, and print the notices its realization derives from the cycle's own events.",
        "adapter_cmd",
        args=(
            Arg("surface", default="muse", help="The surface whose Adapter runs (default muse). A surface is added by registering its drivers, never by forking the app."),
            Arg("root", help="The surface's input root (the driver's default if unnamed; for Muse, the agents root)."),
            Arg("journal", help="Journal path to append the cycle's events to (without one, events are derived, not appended)."),
            Arg("state", help="Cursor state file, kept across cycles and restarts."),
        ),
    ))
    registry.register(_cmd(
        "worktrees",
        "The worktree assignment pool (issue #1731, staged against #1506): prepared worktrees assigned to seats as the system's own act, the assignment standing in the journal — prepare the pool to its configured size, assign a tree to a seating worker on its own branch under a lease, release it by the reset act, run one cycle (reap the expired leases, stand the pool back up), or list the pool's standing state read off the journal's derivation, never git's registry.",
        "worktrees_cmd",
        args=(
            Arg("action", kind="positional", default="list", help="The act: prepare | assign | release | cycle | list (default list)."),
            Arg("repo", help="The repo whose pool the act serves (every act but list names one)."),
            Arg("worker", help="The seating worker an assignment hands the tree to (assign), or whose tree a release returns."),
            Arg("branch", help="The seat's own branch, created in the tree at the assignment (assign)."),
            Arg("desk", help="The desk the assignment stands under, carried on its record."),
            Arg("door", help="The door the assignment stands under, carried on its record."),
            Arg("path", help="The tree a release returns (release; the worker names it instead when the path is unnamed)."),
            Arg("config", help="Pool config file (JSON: repos -> clone, pool_root, size, lease_seconds). Without one, the standing shape: every repo cloned at the workspace root pools under worktrees/<repo>."),
            Arg("workspace", help="Workspace root the default config shape reads (default ~/workspace)."),
            Arg("size", type="int", help="The named repo's standing pool size, overriding the config for this act."),
            Arg("lease-seconds", type="float", help="The lease an assignment carries, in seconds, overriding the config for this act (default: the claims system's two hours)."),
            Arg("deployment", help="Deployment directory (its journal carries the pool's record)."),
            Arg("journal", help="Journal path (without --deployment)."),
        ),
    ))
    registry.register(_cmd(
        "census",
        "The lost-waits census over the named repos' live boards.",
        "census_cmd",
        args=(Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),),
    ))
    registry.register(_cmd(
        "privacy",
        "Derive the per-repo privacy marks from GitHub (issue #1471): read each repo's own visibility and write the marks file the serve layer censors private repos by — the census rhythm's refresh act, never a hand-kept list.",
        "privacy_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the repos are its config's own, and the marks file lands beside it under its standing name."),
            Arg("out", help="The marks file to write (default with --deployment: privacy-marks.json beside it)."),
        ),
    ))
    registry.register(_cmd(
        "gh-access",
        "The GitHub access token's standing read (issue #1586): the token component's verification act — the host's access classified from gh auth status plus one bounded read per watched repo: standing (account named, watched repos read back), absent (no gh, or no authentication standing), rejected (GitHub refuses the read), or cannot-read naming the repo. Read-only; the token's value is never read — the account login is the most it names.",
        "gh_access_cmd",
        args=(
            Arg("repos", help="Comma-separated watched repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the watched repos are its config's own."),
        ),
    ))
    registry.register(_cmd(
        "board-reconcile",
        "The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted. Under --apply with a journal named, the flags are also emitted into the journal as events and routed (issue #1183), and the grouping axis's flags are journal-carried, not posted (issue #1368).",
        "board_reconcile_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),
            Arg("grace-hours", type="float", help="The untriaged-filing grace window in hours (default 24)."),
            Arg("apply", kind="flag", help="Act the plan: remove the discharged blocked labels, record the acts, post the flags — and, with a journal named, emit the flags as journal events (the grouping flags journal-carried, not posted). Without it the run only reports."),
            Arg("face-exception", help="Comma-separated grouping flags that must reach a human, each in the form owner/repo#number:form — the named exception to the grouping flags' journal carry (issue #1368): each posts once on its face and stands."),
            Arg("deployment", help="Deployment directory (for the emission's journal, inbox, and board_desks record)."),
            Arg("journal", help="Journal path for the emission (without --deployment)."),
            Arg("desks", help="Board-desks record file (JSON: repo -> the owning desk's name); default: the deployment's board_desks."),
            Arg("state", help="Flag latch state file (default: board-flag-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL for the routed flags (default: the deployment's)."),
        ),
    ))
    registry.register(_cmd(
        "figcheck",
        "The standing figure reconciliation pass (issues #1539-#1542): one run comparing the served record's figures against their primaries — the runtime's live seats, the queue's own snapshot, the journal's own count — reported; under --apply, the cycle's emission lands in the journal (the queue figures' corrections, one reconcile.diverged per standing divergence, and the queue read's standing; the pass writes no receipt for its own cycle).",
        "figcheck_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("runtime-root", help="The runtime's agents root (the live seat record's home); default: the deployment's agents_root, else ~/agents. An unreadable root leaves the workers figure uncompared, named in the report."),
            Arg("queue-state", help="Queue-state document (the live read's snapshot shape): the queue figures' primary, read from the document instead of the live queue."),
            Arg("queue-host", help="The queue host for the live queue read (default: the deployment's declared queue host)."),
            Arg("queue-dir", help="The queue directory on its host (default: the deployment's declared queue directory)."),
            Arg("queue-ssh-config", help="The ssh client config for the live queue read."),
            Arg("apply", kind="flag", help="Append the cycle's emission to the journal. Without it the run only reports."),
        ),
    ))
    registry.register(_cmd(
        "merge-regen",
        "The merge-event regeneration trigger (issue #1591): one run over the journal's new pr.merged events — each merge into a configured target branch fires the standing render act (gameright setup generate's remake) on the target's managed checkout, so generated surfaces regenerate because the merge happened, not because a seat paid a merge-up. Reported; under --apply, each fire's outcome lands in the journal: regen.rendered (committed to the branch), regen.current (the read fired, the tree already stood current), or regen.failed (the failure in plain words — a failed fire lags surfaces, never breaks sources).",
        "merge_regen_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal and regen_targets)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("targets", help="Regen targets record file (JSON: repo -> {branches, checkout, remote, identity_name, identity_email}); default: the deployment's regen_targets."),
            Arg("state", help="Cursor state file (default: merge-regen-state.json beside the deployment or journal). The cursor is a reading bound only — outcomes stand in the journal and re-derive their own stand-downs."),
            Arg("apply", kind="flag", help="Fire the acts and append the outcomes. Without it the run only reports the fires standing due."),
        ),
    ))
    registry.register(_cmd(
        "metrics",
        "The four measures over a deployment's journal and signal record (latency, lost waits, coverage, cost per landing).",
        "metrics_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
            Arg("repos", help="Comma-separated repos — when given, the lost-waits census joins the measures."),
        ),
    ))
    registry.register(_cmd(
        "gpu-account",
        "The GPU lane's productive account over a stated window (issue #1330): the fold over the journal's gpu.* events — who held the card and for how long, what completed, the productive/background split, and waiting with its causes. The queue's records (a --queue-state document, the live read's shape) are the lane's second source.",
        "gpu_account_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("from", help="Window start: epoch seconds or an ISO stamp (naive read as UTC). Default: 24 hours before --to."),
            Arg("to", help="Window end: epoch seconds or an ISO stamp (naive read as UTC). Default: now."),
            Arg("queue-state", help="Queue-state document (the live read's snapshot shape): the lane's second source — without it the account names the lane gap."),
        ),
    ))
    registry.register(_cmd(
        "staffing",
        "The pool-staffing signal (issue #1056): one evaluation — fire when a pool's open worker set stands below its standing order with buildable work unstaffed.",
        "staffing_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal, inbox, and staffing_pools)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("pools", help="Pools record file (JSON); default: the deployment's staffing_pools."),
            Arg("state", help="Episode state file (default: staffing-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
            Arg("board", help="Board source: journal (the typed store — the evaluation derives from the chain's own record at zero GitHub calls; the default, or the deployment's staffing_board) or live (the boards read fresh through the CLI source)."),
        ),
    ))
    registry.register(_cmd(
        "wake-script",
        "Print the generic event-to-chat wake hook for one desk (issue #1565): the platform hook's script and worker instruction, generated from the desk's registry entry — the script asks the serve for the desk's undelivered delivery rows and wakes with them; delivery state stands in the store, never in a cursor file.",
        "wake_script_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal for the desk registry, and its endpoint)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("desk", help="The desk to generate the wake hook for."),
            Arg("endpoint", help="The serve's base URL (default: the deployment's, else http://127.0.0.1:18790)."),
            Arg("token-file", help="The token file the script reads its publish token from (default: the deployment's orchestrator token)."),
        ),
    ))
    registry.register(_cmd(
        "handover",
        "Generate a seat's handover brief from the records alone.",
        "handover_cmd",
        args=(
            Arg("repos", help="Comma-separated repos to read."),
            Arg("deployment", help="Deployment directory (for the journal)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("sub-contact", help="The desk/sub-contact the brief is for."),
            Arg("worker", help="The worker the brief is for."),
            Arg("gates", help="Gates registry file to read gates from."),
        ),
    ))
    registry.register(Command(
        name="capture-review", group="signal",
        help="Capture the signaling page's review set: its named views — the scene at its three depths, a worker's flyout, the panel standing, every trigger's card, the panel expanded — photographed in one run at the Author's screen target (720x1600 device px), stamped with the build they are of, filed as one set with its manifest (issue #1238).",
        handler="gameright.signal.capturereview:capture_review",
        args=(
            Arg("set", required=True, help="The set's name: its folder under --out, swapped in whole when the run completes."),
            Arg("build", required=True, help="The build head (or state name) the captures are of: stamped on every capture and the set's manifest. With --root, a head given as a sha must match the tree's HEAD."),
            Arg("url", help="The page to capture (default: the published signaling page)."),
            Arg("root", help="A local build tree instead of a URL: its site/ is served on a loopback port and its signaling page captured, against the same live feed the page itself reads."),
            Arg("out", help="The review folder the sets land in (default: ~/workspace/gameright-chat, the desk's standing capture folder)."),
            Arg("target", default="720x1600", help="The capture target in device pixels, WxH (default: 720x1600, the Author's screen target)."),
            Arg("dpr", type="int", default=2, help="The device pixel ratio the target is photographed at (default: 2); the target must divide by it exactly."),
            Arg("wait", type="int", default=700, help="Milliseconds to let the page settle after each state change before its capture (default: 700)."),
        ),
    ))
    registry.register(_cmd(
        "token",
        "List or revoke the deployment's one publish token. issue refuses: one token per deployment; surfaces share that bearer and name themselves with --desk and --worker.",
        "token_cmd",
        args=(
            Arg("action", kind="positional", help="issue | revoke | list."),
            Arg("agent", help="Agent name (for issue/revoke)."),
            Arg("tokens", help="Token file path."),
            Arg("deployment", help="Deployment directory (reads its token file)."),
        ),
    ))
    registry.register(_cmd(
        "queue-resources",
        "List the resource queue system's config entries (issue #1726): each resource, its cap, its setting, and the classes it accepts.",
        "queue_resources_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries — the GPU and heavy-CPU resources)."),
        ),
    ))
    registry.register(_cmd(
        "queue-submit",
        "Submit one job to a resource's queue (issue #1726). The payload stands complete at entry or the submit refuses, naming the bad value; --wait waits on the job and reports its outcome.",
        "queue_submit_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name, e.g. gpu or heavy-cpu."),
            Arg("title", required=True, help="The job's title — the work the queue is holding."),
            Arg("by", required=True, help="The submitter the record names."),
            Arg("job-class", required=True, help="The job's declared class; the entry's config names the classes it accepts."),
            Arg("job-command", help="The job's command, run through the platform shell. (Named job-command: the CLI's own grammar holds the bare word.)"),
            Arg("cwd", help="The job's working directory; it must stand at submit."),
            Arg("issue", help="The issue the job serves, e.g. DepthDriver#2340."),
            Arg("door", help="The door the job serves — the job's address is its door.job."),
            Arg("priority", type="int", default=0, help="A higher number admits ahead of lower ones (default 0: strict submission order)."),
            Arg("wait", kind="flag", help="Admit and wait on the job, reporting its outcome and exit code."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound)."),
        ),
    ))
    registry.register(_cmd(
        "queue-status",
        "A resource queue's face (issue #1726): its setting stated, its tenant and waiting named — or, with --job, one job's record.",
        "queue_status_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("job", help="One job id: read its record instead of the queue's face."),
        ),
    ))
    registry.register(_cmd(
        "queue-wait",
        "Wait on one job in a resource's queue (issue #1726) and report its outcome; the fields carry the wait's exit code in the laptop queue's discipline (0 succeeded, the job's own code on failure, 3 refused, 2 timeout or unknown).",
        "queue_wait_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("job", required=True, help="The job id to wait on."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound)."),
            Arg("tail", type="int", default=0, help="Lines of the job's log to print at the end (default 0)."),
        ),
    ))
    registry.register(_cmd(
        "queue-run",
        "One runner pass over a resource's queue (issue #1726): admit queued jobs while the entry's cap leaves room. --serve keeps the runner standing, passing on its interval.",
        "queue_run_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("serve", kind="flag", help="Keep passing until interrupted."),
            Arg("interval", type="float", default=2.0, help="Seconds between passes under --serve (default 2)."),
        ),
    ))
    registry.register(_cmd(
        "queue-monitor",
        "The Resource Monitor's read (issue #1726): the fold over the journal's resource.* events — each resource's tenant, waiting, and last outcome, as a prepared view.",
        "queue_monitor_cmd",
        args=(
            Arg("deployment", help="Deployment directory (for the journal)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("resource", help="One resource to read (default: every resource the fold holds)."),
        ),
    ))
