from __future__ import annotations
from dataclasses import dataclass


MAX_SKILL_BYTES = 4000


MAX_SKILL_LINES = 30


# The closed route vocabulary: the three capability classes
# of issue #557. The store validates Routes lines against
# exactly these — never agent brands, never tree-local names.
ROUTES = ("local", "cloud", "web")


# The closed operator vocabulary for the print (issue #950):
# who the rendering addresses. `agent` is the default and
# prints the stored text untouched.
OPERATORS = ("agent", "human")


# The phrases that address an agent as such, and their
# operator-voice forms — the whole of what the human
# rendering changes inside a skill's text (see the module
# record). Today exactly one phrase stands in the store:
# the machinery summaries' "The agent's part is …".
OPERATOR_SUBSTITUTIONS: tuple[tuple[str, str], ...] = (
    ("The agent's part is", "Your part is"),
)


# The generated preface a named print carries under
# --operator human: framing, generated at print time,
# never stored in a skill file.
OPERATOR_PREFACE = (
    "Rendered for a human operator: you run these steps "
    "yourself — where a step names a command, run it in "
    "your own environment."
)


def operator_text(text: str) -> str:
    """A skill's text in operator voice (issue #950): the
    stored text with OPERATOR_SUBSTITUTIONS applied — the
    defined, tested whole of the change; every other line
    prints as written."""
    for agent_form, human_form in OPERATOR_SUBSTITUTIONS:
        text = text.replace(agent_form, human_form)
    return text


_HEADER_KEYS = ("Skill", "Version", "Applies when", "Summary")


_KNOWN_KEYS = _HEADER_KEYS + ("Routes",)


class SkillError(ValueError):
    """A bundled skill file does not carry the declared shape."""


@dataclass(frozen=True)
class Skill:
    name: str
    version: int
    applies_when: str
    summary: str
    text: str
    routes: tuple[str, ...] = ROUTES
    # None on a base form; the route on a variant form loaded
    # from ``<name>.<route>.md``.
    form_route: str | None = None


def _variant_route(stem: str) -> str | None:
    """The route a dotted stem names, or None for a plain stem.

    A stem with a dot is a variant stem by convention; a
    suffix that is not a route makes the file malformed, not
    a skill with an unusual name.
    """
    if "." not in stem:
        return None
    suffix = stem.rpartition(".")[2]
    if suffix not in ROUTES:
        raise SkillError(
            f"{stem}: the suffix '.{suffix}' is not a route — a dotted "
            "skill filename is a route variant (<name>.<route>.md), "
            "and the routes are local, cloud and web"
        )
    return suffix


def _parse_routes(value: str, stem: str) -> tuple[str, ...]:
    """Parse a Routes line's value against the closed vocabulary."""
    routes = tuple(part.strip() for part in value.split(","))
    if any(not route for route in routes):
        raise SkillError(
            f"{stem}: the Routes line names an empty entry — name the "
            "routes the skill serves, comma-separated, or omit the line "
            "to serve all three"
        )
    unknown = [route for route in routes if route not in ROUTES]
    if unknown:
        raise SkillError(
            f"{stem}: Routes names {', '.join(repr(r) for r in unknown)}, "
            "which is not a route — the routes are local, cloud and web, "
            "and the store speaks routes, never agent brands"
        )
    if len(set(routes)) != len(routes):
        raise SkillError(
            f"{stem}: the Routes line names a route twice — name each "
            "route the skill serves once"
        )
    return routes
