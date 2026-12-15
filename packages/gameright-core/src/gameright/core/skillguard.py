"""The bundled skills' refused-route guard (issue #672;
the carrier half moved by issue #729).

Check state has exactly one canonical read — the GitHub
connector's ``pull_request_read`` method ``get_check_runs``
— and the same connector's ``get_status`` method reads
the legacy combined commit status, which check-run CI
never feeds: on the house's repos it answers total_count
0 / "pending" forever, for merged fully green PRs
included — a plausible-looking non-answer that stalls a
landing on an instrument artifact.

The refusal of that route began as prose in the
verify-and-merge skill. Issue #672 made it a law of
the skills store, enforced wherever the store loads
(``gameright.core.skills.load_store`` applies it beside
the variant laws), so nothing mechanical is left to a
reviewer's memory: a bundled skill may name
``get_status`` only on a line that refuses it. The same
per-text law (``check_text_refused_routes``) guards the
pack configuration's assembled texts (issue #713): a
configuration's replacement text is a store-served
surface, and it may name the method only to refuse it,
exactly as a bundled skill may.

Issue #729 mechanized the skill's payload: the verdict
derivation moved into ``gameright status pr-verify``,
and the skill was reduced to invoking the command and
keeping the judgement residue. The guard's terms moved
with the payload. The carrier law now judges the new
shape in two halves: verify-and-merge must still be
bundled — it is the command's prose door — and must
name the command and the canonical read the command
judges; and the refusal, with its symptom, must stand
on the command's own surface (the ``statusprverify``
module's standing text), where a reader of the verdict
meets it. Neither half can pass vacuously: a store
without the skill, a skill that stops naming the
command or the read, or a command surface that drops
the refusal or its symptom each fail the load — a
future revision cannot switch the read or retire the
refusal by deleting it from either surface.
"""
from __future__ import annotations

from gameright.core.skills import Skill, SkillError

# The refused route: the connector method a bundled skill
# may name only to refuse it, and the canonical read it is
# refused in favour of. A line refuses the method when it
# carries one of the refusal markers beside the name; a
# refusal states the symptom when it names what the legacy
# read answers — its total_count 0 and its permanent
# "pending" — so a reader can recognise the artifact on
# sight.
REFUSED_METHOD = "get_status"
CANONICAL_METHOD = "get_check_runs"
# The command the reduced skill invokes: the verdict
# derivation's mechanized home (issue #729). The
# carrier law names it so a skill revision cannot
# quietly re-prose the payload or point at another
# surface.
COMMAND_NAME = "status pr-verify"
_REFUSAL_MARKERS = ("not part of the route", "refused", "never evidence")
_SYMPTOM_MARKERS = ("total_count 0", "pending")


def _form_name(skill: Skill) -> str:
    """A loaded form's name as its file names it, variants included."""
    if skill.form_route:
        return f"{skill.name}.{skill.form_route}"
    return skill.name


def _refusal_lines(text: str) -> list[str]:
    """The lines of ``text`` that name the refused method in refusal."""
    return [
        line
        for line in text.splitlines()
        if REFUSED_METHOD in line
        and any(marker in line for marker in _REFUSAL_MARKERS)
    ]


def _command_surface_text() -> str:
    """The command surface's standing text: the
    ``statusprverify`` module's docstring, where the
    canonical read, the refusal, and the symptom stand
    on the mechanized surface. Imported here, at call
    time, so the guard's module never widens the
    store's import graph."""
    from gameright.core import statusprverify

    return statusprverify.SURFACE_TEXT


def check_text_refused_routes(text: str, name: str) -> None:
    """The refused-route law for one text, or SkillError.

    Any line of ``text`` naming ``get_status`` must refuse
    it; a mention standing as a read, an option, or a step
    fails. ``name`` is the text's denomination in the refusal
    (a skill's file name, or an assembled text's load).
    """
    for line in text.splitlines():
        if REFUSED_METHOD in line and not any(
            marker in line for marker in _REFUSAL_MARKERS
        ):
            raise SkillError(
                f"{name}: this line names "
                f"{REFUSED_METHOD} without refusing it: "
                f"{line.strip()!r} — the legacy combined-status "
                "read is a refused route for check state (it "
                "answers total_count 0 / \"pending\" forever "
                "where CI reports as check-runs); name it only "
                "to refuse it, as the refusal stands on the "
                "status pr-verify command's surface"
            )


def check_command_surface(text: str) -> None:
    """The command-surface half of the law, or
    SkillError: the surface must name the canonical
    read, and refuse ``get_status`` on a line that
    also states the symptom — the refusal moved with
    the payload (issue #729), and this half keeps it
    from being retired there."""
    if CANONICAL_METHOD not in text:
        raise SkillError(
            "status pr-verify: its surface no longer names "
            f"{CANONICAL_METHOD} — the canonical check-state read "
            "is the one route the command exists to judge; "
            "restore the read's name on its surface"
        )
    if not any(
        all(marker in line for marker in _SYMPTOM_MARKERS)
        for line in _refusal_lines(text)
    ):
        raise SkillError(
            "status pr-verify: no line on its surface refuses "
            f"{REFUSED_METHOD} with its symptom — the refusal "
            "must state what the legacy read answers "
            "(total_count 0, \"pending\" forever) so a reader "
            "can recognise the artifact on sight; restore the "
            "refusal's symptom on the command's surface"
        )


def check_refused_routes(
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
    command_text: str | None = None,
) -> None:
    """The refused-route law of the store, or SkillError.

    Three halves. Every bundled skill, base or variant,
    may name ``get_status`` only on a line that refuses
    it — a mention standing as a read, an option, or a
    step fails the store (the same per-text law guards
    the pack configurations' assembled texts, through
    ``check_text_refused_routes``). Verify-and-merge, the reduced
    skill that is the mechanized verdict's prose door,
    must still be bundled, and must name the command
    (``status pr-verify``) and the canonical read it
    judges. And the command's own surface must carry
    the refusal with its symptom — the half that moved
    with the payload in issue #729, judged over
    ``command_text`` when a caller hands one, else the
    standing surface itself.
    """
    forms = list(skills) + [variants[key] for key in sorted(variants)]
    for skill in forms:
        check_text_refused_routes(skill.text, _form_name(skill))
    carrier = next(
        (skill for skill in skills if skill.name == "verify-and-merge"),
        None,
    )
    if carrier is None:
        raise SkillError(
            "verify-and-merge: the skill that carries the canonical "
            "check-state read is not bundled — the store carries no "
            f"{CANONICAL_METHOD} route; restore "
            "data/skills/verify-and-merge.md"
        )
    if COMMAND_NAME not in carrier.text:
        raise SkillError(
            "verify-and-merge: its text no longer names "
            f"{COMMAND_NAME} — the command is the verdict "
            "derivation's mechanized home, and the reduced skill "
            "exists to invoke it; restore the command's name"
        )
    if CANONICAL_METHOD not in carrier.text:
        raise SkillError(
            "verify-and-merge: its text no longer names "
            f"{CANONICAL_METHOD} — the canonical check-state read "
            "is the one read the skill hands the command; restore "
            "the read's name"
        )
    check_command_surface(
        _command_surface_text() if command_text is None else command_text
    )
