from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down, value
from .standup import _cmd


def _register_2(registry: Registry) -> None:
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
            Arg("course", help="The dispatch's course (started only, issue #2246): the course's branch (seat/<course>) and tree (worktrees/<repo>/<course>) stand created in the act, and the queue row records the take — a dispatch that names no course emits exactly as before."),
            Arg("repo", help="The repo the course serves (started with --course; default: the repo the issue ref carries)."),
            Arg("root", help="The tree whose carried map (design/routes.yaml) the stated door resolves against (default: the nearest tree carrying the map over the working directory)."),
        ), access="write", posture=stand_down(
        "The signal emit surface", "its append to the emissions file"
    ),
    ))
    registry.register(_cmd(
        "adapter",
        "One cycle of a surface's Surface Adapter process (issue #1723): poll the surface's input through its drivers, and print the notices its realization derives from the cycle's own events.",
        "adapter_cmd",
        args=(
            Arg("surface", default="muse", help="The surface whose Adapter runs (default muse). A surface is added by registering its drivers, never by forking the app."),
            Arg("root", help="The surface's input root (the driver's default if unnamed; for Muse, the agents root)."),
            Arg("state", help="Cursor state file, kept across cycles and restarts."),
        ), access="write", posture=stand_down(
        "The signal adapter surface", "its cursor-state writes"
    ),
    ))
    registry.register(_cmd(
        "worktrees",
        "The worktree queue's standing rows, read off the domain layer — never git's registry (issues #1731, #1958). The pool's fill retired at issue #2246: no prepared tenancy stands — a course's branch and tree are born at its dispatch (signal emit --course), and the queue records the take. The list is the command's whole surface now.",
        "worktrees_cmd",
        args=(
            Arg("action", kind="positional", default="list", help="The act: list (default). The retired acts (prepare | release | cycle) refuse by name — the fill they ran is retired, issue #2246."),
            Arg("repo", help="The repo whose rows the list reads, in the domain's full name (owner/name)."),
            Arg("worker", help="The retired release act's worker; the list ignores it."),
            Arg("path", help="The retired release act's tree; the list ignores it."),
            Arg("config", help="Pool config file (JSON: repos -> clone, pool_root, size). Without one, the standing shape: every repo cloned at the workspace root pools under worktrees/<repo>."),
            Arg("workspace", help="Workspace root the default config shape reads (default ~/workspace)."),
            Arg("size", type="int", help="The retired fill's pool size; the list ignores it."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") != "list", posture=stand_down(
        "The signal worktrees surface", "its pool acts' domain and tree writes", specimens=({"action": "assign"}, {"action": "list"})),
    ))
    registry.register(_cmd(
        "census",
        "The lost-waits census over the named repos' live boards.",
        "census_cmd",
        args=(Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),), access="read",
    ))
    registry.register(_cmd(
        "privacy",
        "Derive the per-repo privacy marks from GitHub (issue #1471): read each repo's own visibility and write the marks file the serve layer censors private repos by — the census rhythm's refresh act, never a hand-kept list.",
        "privacy_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the repos are its config's own, and the marks file lands beside it under its standing name."),
            Arg("out", help="The marks file to write (default with --deployment: privacy-marks.json beside it)."),
        ), access="write", posture=stand_down(
        "The signal privacy surface", "its marks-file write"
    ),
    ))
