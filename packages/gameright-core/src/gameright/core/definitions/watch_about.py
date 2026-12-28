"""Core's watch command definitions, from ``watch about`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down

from .about import register_about


def register_watch_about(registry: Registry) -> None:
    register_about(registry, "watch")
    registry.register(
        Command(
            name="register",
            group="watch",
            help="Register a PR with the PR watcher: repo (--repo OWNER/REPO), PR number (--pr) and the event's destination (--destination — the desk, chat or queue that will act on the settled event); --branch records the PR's head branch, the fallback the watcher resolves a delivery by when its payload names no PR. Registration is part of the flow: an agent that opens or takes up a PR registers its watch, and the settled event — green, or red naming the failing runs — goes to the destination exactly once per settled transition. Writes the watch state (--state, or $GAMERIGHT_WATCH_STATE, or the default under the user's state directory).",
            handler="gameright.core.watch:register",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to watch."),
                Arg("destination", help="Where the settled event goes: the owning desk, chat or queue, named as the destination's consumer names it."),
                Arg("branch", help="The PR's head branch: the fallback resolution when a delivery's payload names no PR."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
            access="write",
            posture=stand_down(
        "The watch register surface", "its watch registration"
    ),
        )
    )
    registry.register(
        Command(
            name="unregister",
            group="watch",
            help="Remove a PR's registration from the PR watcher (--repo, --pr): no further events fire for it. A PR that was never registered refuses in plain words. Writes the watch state (--state).",
            handler="gameright.core.watch:unregister",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to stop watching."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
            access="write",
            posture=stand_down(
        "The watch unregister surface", "its watch-state writes"
    ),
        )
    )
    registry.register(
        Command(
            name="list",
            group="watch",
            help="List the PR watcher's standing registrations and how many settled transitions stand fired on record, read from the watch state (--state). Reads only.",
            handler="gameright.core.watch:registrations",
            args=(
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="verdict",
            group="watch",
            help="Replay one recorded webhook payload (--payload FILE, --event check_run|check_suite) at the watcher's verdict core over a throwaway state seeded from --repo/--pr, and print what it settles: held, or the event record it fires. The debugging door the fixture tests use; a single delivery rarely carries a whole settled state, so replay a sequence to see the fire. With --signature (the delivery's X-Hub-Signature-256 value), the payload's raw bytes are verified against $GAMERIGHT_WATCH_SECRET first. Writes nothing.",
            handler="gameright.core.watchserve:verdict",
            args=(
                Arg("payload", help="A file holding one recorded webhook payload (JSON)."),
                Arg("event", help="The delivery's event type: check_run or check_suite."),
                Arg("repo", help="The repo to seed the throwaway registration with, as OWNER/REPO."),
                Arg("pr", type="int", help="The PR number to seed the throwaway registration with."),
                Arg("destination", help="The seeded registration's destination (default: 'verdict')."),
                Arg("signature", help="The delivery's X-Hub-Signature-256 header value; when given, the payload is verified against $GAMERIGHT_WATCH_SECRET before it is judged."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="reconcile",
            group="watch",
            help="The watcher's fallback: judge one saved check-runs read (--check-runs FILE, the canonical get_check_runs output) for one registered PR (--repo, --pr) through the same verdict core the webhook path uses, and append any settled event to the sink (--sink). For a missed delivery or a down endpoint, on the desk's own slow cadence — no part of the watcher polls. With --pr-read FILE (a saved pull-request read for the same PR), the read's mergeable state rides the event record beside the verdict, and a settled-green PR standing conflicting fires its own named transition — 'green, unmergeable: main moved' — the reconciler's trigger (watch reconcile-act), with the remedy on the event. With --base-fact FILE (a saved base fact for the same PR: {head_sha, base_head, merge_base}, the host's compare read in the watcher's own shape), a settled red whose only failing check is the generated-surfaces job fires its own named transition — 'red, generated stale: main moved' — when the fact shows the base moved under the head, the same trigger in its generated form. The PR read's mergeable state also completes the waiting-conflicted condition for its head: a conflicting PR whose checks have not settled fires its own named transition — 'waiting, conflicted: main moved' — the same trigger in its waiting form, judged whether the read settles or not. A read that settles nothing new (unsettled, or its verdict already fired) fires nothing and says so. Writes the watch state (--state) and the sink.",
            handler="gameright.core.watch:reconcile",
            args=(
                Arg("repo", help="The repo, as OWNER/REPO."),
                Arg("pr", type="int", help="The registered PR the read belongs to."),
                Arg("check-runs", help="A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list)."),
                Arg("pr-read", help="A file holding the pull-request read (JSON, the pull_request_read shape) whose mergeable_state judges the event's mergeable field; without it the field stands unknown."),
                Arg("base-fact", help="A file holding the base fact (JSON: {head_sha, base_head, merge_base} — the head's standing sha, the base branch's standing head, and the head's merge-base with the base, from the host's compare read); without it the generated-stale condition cannot complete."),
                Arg("state", help="The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory)."),
                Arg("sink", help="The event sink file to append settled events to (JSON lines)."),
            ),
            access="write",
            posture=stand_down(
        "The watch reconcile surface", "its watch-state writes"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_watch_about
