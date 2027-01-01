from __future__ import annotations
from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_11(registry: Registry) -> None:
    registry.register(_cmd(
        "suite",
        "The live suite (GR #3028): one continuous real-world scenario run from a single surface on the live db through the standing routes — every NOTIFY channel fired through its real sender and verified at its outcome, the run's specimens standing as ordinary workers on the signal page as the legs run. run performs the whole scenario (or the --legs subset, the scoped form a failure narrows to, always closing with the cleanup leg); a failed leg files its own mechanically written repro carrying the required command line and enrolls the suite in its own notify for that issue's closure through the wiring form. wait stands on that enrollment's delivery for one repro issue. The suite is a surface type's setup verification act and, after setup, the diagnostic for a lost message: a full clean run is its done condition.",
        "suite_cmd",
        args=(
            Arg("action", kind="positional", default="run", help="The act: run | wait (default run)."),
            Arg("legs", help="The scoped form: a comma-separated subset of the legs to run (surface, domain, claims, wake, relay, presentation, design, protocol, wiring, queue) — the cleanup leg always closes a scoped run."),
            Arg("worker", help="The worker the run enrolls as (its started/finished pair is the run's own record; default: a run-named worker)."),
            Arg("issue", type="int", help="The repro issue whose closure delivery the wait act stands on (wait only)."),
            Arg("timeout", type="float", help="The wait act's bound in seconds (wait only; default: no bound)."),
            Arg("pace", type="float", default=3.0, help="Seconds between legs — the run paces its acts at a watchable rate (default 3)."),
            Arg("bound", type="float", default=300.0, help="The per-leg verification bound in seconds for the ingress legs (default 300)."),
            Arg("fold-bound", type="float", default=240.0, help="The protocol leg's bound in seconds, waiting on the DocumentConsumer's fold (default 240)."),
            Arg("wiring-bound", type="float", default=420.0, help="The wiring leg's bound in seconds, waiting on the specimen PR's settling and its delivery (default 420)."),
            Arg("no-file-repros", kind="flag", help="File no repro issues for failed legs; the run's account alone carries the holes."),
            Arg("root", help="The checkout the run's GitHub and git acts stand in (default: the current directory)."),
            Arg("serve-url", help="The serve the page reads from (default: the running surface's configuration)."),
            Arg("surface", help="The surface whose credential signs the run's emissions (default: the configuration the surface store resolves)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "action") == "run", posture=stand_down(
            "The live suite's run surface", "its scenario's standing-route acts",
            specimens=({"action": "run"}, {"action": "wait"})),
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_11
