from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down
from .standup import _cmd


def _register_1(registry: Registry) -> None:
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
        ), access="write", posture=stand_down(
        "The signal relay-answer surface", "its answer write to the entry's row"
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
        ), access="read",
    ))
    registry.register(_cmd(
        "serve",
        "Run a deployment's publish endpoint and GitHub webhook receiver.",
        "serve_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its deployment.json)."),
            Arg("webhook-secret", help="GitHub webhook secret (without --deployment)."),
            Arg("port", type="int", default=8790, help="Endpoint port (default 8790)."),
            Arg("host", help="Endpoint host (default 127.0.0.1)."),
        ), access="write", posture=stand_down(
        "The signal serve surface", "its server writes"
    ),
    ))
    registry.register(_cmd(
        "publish",
        "Publish one movement event to a deployment endpoint under the configured surface's credential: the serve writes it to the domain layer and answers with the writes it performed.",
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
            Arg("ingress", help="Ingress name the event carries (default: cli)."),
            Arg("url", help="Deployment endpoint base URL (default: the surface configuration's)."),
            Arg("surface", help="The surface configuration to sign with (default: the one configured)."),
        ), access="write", posture=stand_down(
        "The signal publish surface", "its event publish to the deployment's endpoint"
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_1
