from __future__ import annotations
from gameright.core.registry import Arg, Registry
from .standup import _cmd


def _register_6(registry: Registry) -> None:
    registry.register(_cmd(
        "read",
        "Read one named thing from the domain layer's standing state in one read (issue #2006): a panel of the prepared state (--panel NAME, bounded by --limit), one pull request's standing row (--repo OWNER/NAME --pr N: its state and its merged fact), or one issue's standing row (--issue N, --repo narrowing it where the number stands in more than one repo). The surface's own route onto the layer, in place of polling the board or scraping the page.",
        "signal_read_cmd",
        args=(
            Arg("panel", help="A panel of the prepared state to read (the panels the prepared state carries)."),
            Arg("repo", help="The repo as OWNER/NAME, for the --pr and --issue reads."),
            Arg("pr", type="int", help="One pull request's number: read its standing row."),
            Arg("issue", type="int", help="One issue's number: read its standing row."),
            Arg("limit", type="int", default=100, help="The panel read's bound in rows (default 100)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="read",
    ))
    registry.register(_cmd(
        "wait",
        "Wait on the domain layer's standing state (issue #2006) and report the outcome: LISTEN on the read layer's notify channel first, read second, and hang until a committed write naming the waited table wakes the re-read — no polling stands in the path. The waits: a pull request merged (--repo OWNER/NAME --pr N), its verdict settled green or red (--pr-ci), an issue closed (--issue N), or one panel row's field standing at a value (--panel NAME --key K --field F --equals V). --timeout bounds the wait at the caller's bound. The fields carry the wait's exit code in the queue-wait discipline (0 met, 2 timeout, 3 refused).",
        "signal_wait_cmd",
        args=(
            Arg("repo", help="The repo as OWNER/NAME, for the --pr and --issue waits."),
            Arg("pr", type="int", help="One pull request's number: wait on it."),
            Arg("pr-ci", kind="flag", help="Wait on the pull request's verdict settling (green or red) instead of its merge."),
            Arg("issue", type="int", help="One issue's number: wait on its close."),
            Arg("panel", help="A panel of the prepared state: wait on one of its rows."),
            Arg("key", help="The panel wait's row: the value of the panel's key column naming the row."),
            Arg("field", help="The panel wait's field: the row's field to watch."),
            Arg("equals", help="The panel wait's value: the field's standing value that ends the wait."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="read",
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_6
