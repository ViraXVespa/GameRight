"""Native skill placement: the bundled skills, laid where
each agent's harness loads them (issue #947).

The bundled store (``gameright.core.skills``) is the text
of record — a canonical, versioned, budgeted procedure
library. A library is not a delivery mechanism: an agent
uses a skill as a skill only when its harness discovers
it, and harnesses discover skills in their own native
places. This module is the rendering half of the delivery:
for each profile that declares a skills placement (the
``skills`` fact in ``gameright.core.routedecl``), it
renders every bundled skill the placement's route serves
into that agent's native skill location and format,
generated from the one package-data source — placement is
a rendering of the store, under the same generation
discipline as every other rendered surface, never a
second copy kept by hand.

The form vocabulary is the declaration's
(``routedecl.SKILLS_FORMS``); its one member today is
``folder``, the Agent Skills standard's shape, which
every agent the shipped profiles name documents as its
own convention:

- Claude Code — ``.claude/skills/<name>/SKILL.md``
  (Anthropic's skills documentation: project skills live
  at that path, and the frontmatter ``description`` is
  what the model matches requests against);
- Grok's terminal — ``./.grok/skills/`` (docs.grok.com,
  "Skills, plugins & marketplaces": skills are folders
  holding ``SKILL.md`` whose frontmatter carries ``name``
  and ``description``);
- Grok Build's hosted surface — ``.agents/skills/``
  (docs.grok.com, "Agent skills": the project-level
  location that surface reads);
- OpenCode — ``.opencode/skills/<name>/SKILL.md``
  (opencode.ai/docs/skills: frontmatter ``name`` matching
  the directory, ``description`` the trigger text).

A placed ``SKILL.md`` carries the standard's frontmatter
— ``name``, and ``description`` composed from the source
skill's own two stated lines: its Summary (what it
does) followed by its Applies when (when it applies), the
trigger text the harness matches. Below it, a provenance
comment names the bundled skill, its version, the form
placed and the profile — the claim of origin the drift
check's leftover scan reads, the same office the
incorporation frames' claim performs — and then the
source skill's title and procedure. The source format's
own header block does not ride into the placement; it is
the library's furniture, not the agent's.

Variants: one folder holds one ``SKILL.md`` per skill
name, so a placement states exactly one route's
forms — the profile's own route, the placement fact's
``route`` override where one is named, or the base forms
for a profile with neither. The form placed for a route
is the form ``doc skills`` itself resolves for that route
(``skills.resolve_form``: the route's variant where one
stands, else the base), and the provenance line names the
form it carries. A skill that does not serve the
placement's route is not placed for it — the store
refuses that route for the skill, and the placement does
not overrule the store.
"""
from __future__ import annotations

from dataclasses import replace

from . import skillsettings
from .routedecl import Profile
from .skills import Skill, load_store, resolve_form


class PlacementError(ValueError):
    """Two profiles' placements claim one path with
    different renderings."""


def _description(skill: Skill) -> str:
    """The placed frontmatter's trigger text: the source
    skill's Summary and Applies when, composed — what the
    skill does, and when it applies, in the one field the
    harness matches requests against."""
    summary = skill.summary.strip()
    if not summary.endswith("."):
        summary += "."
    applies = skill.applies_when.strip().rstrip(".")
    return f"{summary} Applies when: {applies}."


_HEADER_KEYS = ("Skill", "Version", "Applies when", "Summary", "Routes")


def _body(skill: Skill) -> str:
    """The placed body: the source skill's title and
    procedure, its own header block stripped — the header
    is the library format's furniture; the placement's
    frontmatter carries what an agent's harness reads."""
    lines = skill.text.splitlines()
    index = 1
    while index < len(lines):
        key, sep, _value = lines[index].partition(":")
        if not sep or key.strip() not in _HEADER_KEYS:
            break
        index += 1
    rest = lines[index:]
    while rest and not rest[0].strip():
        rest.pop(0)
    return "\n".join([lines[0], "", *rest]).rstrip()


def render_placement(
    form_skill: Skill,
    profile_name: str,
    values: dict[str, bool | str] | None = None,
) -> str:
    """One placed SKILL.md, rendered from one form of one
    bundled skill for one profile. Under a tree's
    recorded setting ``values`` (issue #1439), a governed
    skill's placed text is the settings render of its
    form — the placed file carries the one unconditional
    text its tree's values shape, as every serve does."""
    if values is not None:
        rendered, _applied = skillsettings.render_text(
            form_skill.text, values
        )
        if rendered != form_skill.text:
            form_skill = replace(form_skill, text=rendered)
    form_word = form_skill.form_route or "base"
    provenance = (
        f"<!-- Placed by `gameright setup starter` from the "
        f"bundled skill `{form_skill.name}` (v{form_skill.version}, "
        f"the {form_word} form) for the `{profile_name}` profile. "
        "Generated from the bundled store: the text of record is "
        f"the bundled skill (`gameright doc skills {form_skill.name}`); "
        "do not edit this file — change the source and re-run "
        "the starter. -->"
    )
    return (
        "---\n"
        f"name: {form_skill.name}\n"
        f"description: {_description(form_skill)}\n"
        "---\n"
        "\n"
        f"{provenance}\n"
        "\n"
        f"{_body(form_skill)}\n"
    )


def placement_route(profile: Profile) -> str | None:
    """The route whose forms a profile's placement takes:
    the placement fact's override where one is named, else
    the profile's own route, else None (the base forms)."""
    if profile.skills is None:
        return None
    return profile.skills.route or profile.route


def placements_for(
    profile: Profile,
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
    values: dict[str, bool | str] | None = None,
) -> dict[str, str]:
    """Every placement one profile's declaration renders:
    ``<dir>/<skill>/SKILL.md`` for each bundled skill
    serving the placement's route, in that route's form.
    A profile with no skills fact renders none."""
    if profile.skills is None:
        return {}
    route = placement_route(profile)
    placed: dict[str, str] = {}
    for base in skills:
        if route is not None and route not in base.routes:
            continue
        form = (
            resolve_form(base.name, route, skills, variants)
            if route is not None
            else base
        )
        rel = f"{profile.skills.dir}/{base.name}/SKILL.md"
        placed[rel] = render_placement(form, profile.name, values)
    return placed


def _merged(
    profiles: list[Profile],
    values: dict[str, bool | str] | None = None,
) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    """All profiles' placements, merged, with each path's
    origin (profile, skill). Two profiles rendering one
    path identically share the file truthfully; different
    renderings at one path are a PlacementError — the
    lay-down never lets one profile's placement silently
    stand in for another's."""
    skills, variants = load_store()
    merged: dict[str, str] = {}
    origins: dict[str, tuple[str, str]] = {}
    for profile in profiles:
        for rel, text in placements_for(
            profile, skills, variants, values
        ).items():
            if rel in merged and merged[rel] != text:
                raise PlacementError(
                    f"the {origins[rel][0]} and {profile.name} "
                    f"profiles both place a skill at {rel}, and "
                    "their placements differ (their routes' "
                    "forms are not the same rendering). One "
                    "path carries one placement: give the "
                    "profiles different skills directories in "
                    "design/routes.yaml, or align the routes "
                    "their placements take."
                )
            merged[rel] = text
            origins.setdefault(rel, (profile.name, rel.split("/")[-2]))
    return merged, origins


def all_placements(
    profiles: list[Profile],
    values: dict[str, bool | str] | None = None,
) -> dict[str, str]:
    """Every placement the given profiles render, merged —
    the starter's rendered set. Raises SkillError when the
    bundled store is unreadable, PlacementError on a
    conflicting path."""
    merged, _origins = _merged(profiles, values)
    return merged


def placement_origins(
    profiles: list[Profile],
    values: dict[str, bool | str] | None = None,
) -> dict[str, tuple[str, str]]:
    """Each placement path's origin — (profile, skill) —
    for the drift check's account of what renders it."""
    _merged_placements, origins = _merged(profiles, values)
    return origins
