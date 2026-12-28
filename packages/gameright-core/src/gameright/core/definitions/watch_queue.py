"""Core's watch command definitions, from ``watch queue`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_watch_queue(registry: Registry) -> None:
    registry.register(
        Command(
            name="queue",
            group="watch",
            help="The landing queue (issue #745): state the order the repo's registered PRs land in, from saved reads — one check-runs read per PR in --reads DIR (named pr-<N>-check-runs.json, an optional saved PR read beside it as pr-<N>-read.json, the Actions form's names) and the base branch's own check-runs read at --main-read FILE. Ready landings (settled green, mergeable clean) are taken one at a time in registration order: exactly one is named next, and every standing behind it is provisional, re-read after that landing lands, because a landing moves the base the later standings were earned against. A PR that is not ready is named with its standing and its remedy and blocks nothing. A red is attributed before it is taxed: a failing run that also fails on the base branch's settled head is red on main too, and is carried to the repo's one standing residuals item in the watch state instead of being taxed to the PR that met it; a carried run clears from the item when a later settled read of the base branch no longer fails it — the fix landed forward. The reads are judged through the same verdict core as the reconciler, so the settled events they fire are the watcher's own. The queue merges and pushes nothing: it states the order and the attribution. Writes the watch state (--state) and the sink (--sink).",
            handler="gameright.core.watchqueue:queue",
            args=(
                Arg("repo", help="The repo whose landing queue to state, as OWNER/REPO."),
                Arg("reads", help="A directory holding one saved check-runs read per registered PR (pr-<N>-check-runs.json) and, where the desk saved one, its PR read (pr-<N>-read.json). A PR with no read in the directory stands unknown, named as such."),
                Arg("main-read", help="A file holding the base branch's check-runs read (the get_check_runs shape) at its current head: its settled standing attributes the PRs' reds and folds into the residuals item. Without it, the last settled main standing on record is used and named as such."),
                Arg("destination", help="Where the residuals transitions go (default: the earliest registered destination for the repo)."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append settled events to (JSON lines)."),
            ),
            access="write",
            posture=stand_down("The watch queue surface", "its watch-state writes"),
        )
    )
    registry.register(
        Command(
            name="serve",
            group="watch",
            help="Run the PR watcher's webhook endpoint until stopped: a stdlib HTTP service (--host, --port) that verifies each delivery's signature against the watch secret ($GAMERIGHT_WATCH_SECRET, or --secret-file outside the repo — never the state file, never printed, and the service refuses to start without one), folds check_run/check_suite payloads into the watch state (--state) — pull_request payloads fold their mergeable fact beside the verdict, and a settled-green PR standing conflicting fires its own named transition, as does a conflicting PR no verdict stands fired for (the waiting-conflicted transition) — and appends each settled transition's event record to the sink (--sink, default watch-events.jsonl beside the state). Expose it through a public HTTPS front door (Tailscale Funnel in the documented setup, docs/watch.md) and point the repo's GitHub webhook at it. Local only: it executes a server and writes state and sink, and MCP refuses it.",
            handler="gameright.core.watchserve:serve",
            args=(
                Arg("host", help="Interface to bind (default: 127.0.0.1 — the front door is the public face)."),
                Arg("port", type="int", default=8765, help="Port to listen on (default: 8765)."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file (default: watch-events.jsonl beside the state file)."),
                Arg("secret-file", help="A file holding the webhook secret, read when $GAMERIGHT_WATCH_SECRET is unset. Keep it outside the repo."),
            ),
            access="write",
            posture=stand_down(
        "The watch serve surface", "its server and watch-state writes"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_watch_queue
