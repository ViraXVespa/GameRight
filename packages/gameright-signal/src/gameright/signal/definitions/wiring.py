from __future__ import annotations
from gameright.core.registry import Arg, Registry, stand_down, value
from .standup import _cmd


def _register_10(registry: Registry) -> None:
    registry.register(_cmd(
        "trigger-arm",
        "The wiring arming act (issue #2045): state one wiring condition on its trigger row — a watch (a panel: issues, pull_requests or workers; its row, by repo and number or by name; a field, and the standing it must hold) and a delivery (the desk the firing announces to, its kind, its summary) — through the write side, judged before anything is written and refused in plain words where it stands malformed; the armed state reads back from the row itself. Re-arming a condition in its standing form keeps its fired standing; a changed watch or delivery states a new condition. With no --panel named, the command reads the trigger population's standing back instead: every row's condition or bare standing, one line each.",
        "trigger_arm_cmd",
        args=(
            Arg("name", help="The trigger row's name — the condition's own name, unique in the table."),
            Arg("panel", help="The watch's panel: issues, pull_requests or workers. Without it, the command reads the population's standing back and arms nothing."),
            Arg("repo", help="The watched row's repo, owner/name (the board panels' key form)."),
            Arg("number", type="int", help="The watched row's issue or pull request number."),
            Arg("watch-name", help="The watched row's name (the workers panel's key form) — one key form per watch."),
            Arg("field", help="The field of the watched row whose standing the condition reads."),
            Arg("equals", help="The standing the field must hold for the condition to stand met — a JSON scalar (true, false, a number, null) stands as that value; any other text stands as itself."),
            Arg("desk", help="The desk the firing announces to, in the outbox."),
            Arg("kind", help="The delivery's kind (default: wiring.fired)."),
            Arg("summary", help="The delivery's summary line — the firing stated in plain words."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access=lambda a: value(a, "panel") != "", posture=stand_down(
        "The wiring arming surface", "its trigger-row condition writes",
        specimens=({"panel": "issues"}, {})),
    ))


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_10
