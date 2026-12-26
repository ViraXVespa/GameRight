"""Bundled agent skills: the procedures GameRight ships with itself.

A skill is a short Markdown procedure an agent loads whole and
follows start to finish — the handling that belongs with a
mechanism the checks only measure (issue #543). The first is
``oversized-files``: ``prove file-cap`` names a file over its
floor; the skill says what to do about it.

The files live in this package's data (``data/skills/*.md``,
declared as package data beside ``data/deps.toml``), so every
install carries them — core is the one distribution every
install includes. This module is the reader and the
``gameright doc skills`` handler: with no argument it lists
the bundled skills; with a name it prints that skill whole.
The list is derived from the packaged files at run time —
there is no hand-kept index to drift.

A skill file opens with a title and a header of plain
``Key: value`` lines (no YAML enters core, the routes-subset
discipline):

    # <Title>
    Skill: <name — must equal the filename stem>
    Version: <integer — bumped whenever the text changes>
    Applies when: <one line — the trigger, in plain words>
    Summary: <one line>
    Routes: <optional — the routes this skill serves>

then the procedure. The budgets below are the mechanism's
own rules, pinned by the tests: a skill is loaded whole, so
its size is its floor cost — at most ``MAX_SKILL_BYTES``
bytes and at most ``MAX_SKILL_LINES`` lines, the line cap
being the contract's stdout budget, so ``doc skills <name>``
always prints the skill entire, never truncated to a detail
file. A future skill joins by adding one file in the header
shape; a malformed or oversized file fails the suite, not a
reviewer's memory. A settings-governed text (issues #1439,
#1441) is the one exception in form, not in discipline: its
stored text carries every form its settings can shape and
is never itself served, so the budgets judge its struck
form at parse (every passage removed — the spine every
render shares) and every render at the store's load, held
by ``skillsettings.check_store_texts``.

The route dimension (issue #557, slice S4) rides the same
shape. A route is one of the three capability classes —
``local``, ``cloud``, ``web`` — and the store speaks routes,
never agent brands. The optional ``Routes:`` line declares
the routes a skill serves; absent, it serves all three. A
procedure that genuinely differs on one route ships a whole
variant file beside the base, ``<name>.<route>.md``, under
the same budgets: its ``Skill:`` line names the base skill
and its ``Routes:`` line names only its own route, while the
base's ``Routes:`` line names every route the skill serves,
variants included. Asking for a skill for a route resolves
deterministically — that route's variant where one stands,
else the base form — and says which form it served; asking
with no route named returns the base form, exactly as a
route-blind caller has always been served.

One law of the store is not about shape but about a route
no skill may take (issue #672): check state has exactly
one canonical read, and the connector's legacy
combined-status method is a refused route beside it. The
law and its enforcement live with the guard in
``gameright.core.skillguard``; ``load_store`` applies it
beside the variant laws below. Since issue #729 the
verify-and-merge payload stands mechanized in
``gameright status pr-verify`` and the skill is its
reduced prose door: the guard's carrier half judges the
new shape — the skill must name the command and the
read, and the refusal with its symptom must stand on
the command's own surface.

Skills also load in conjunction, as packs (issue #713): a
pack file in ``data/skill-packs/`` names its members and
may carry a configuration that modifies a member at load —
a route selection, steps disabled, steps replaced. The
declaration and grammar live in
``gameright.core.skillpacks``; the assembly and the
``--pack`` half of this command live in
``gameright.core.skillpackload``.

The print also carries an operator voice (issue #950):
``--operator human`` renders the same skill for a person
working by hand. The skill files are never edited or
forked for it — the package data stays the one text of
record. The human rendering is generated at print time and
changes only the framing (the list's head line, and a
preface line on a named print stating the reader runs the
steps themselves) and the phrases that address an agent as
such, through OPERATOR_SUBSTITUTIONS — an explicit table,
applied only under human. A future agent-addressed phrase
joins the table deliberately or prints as written; there
is no general prose rewriting. ``--operator agent`` (the
default) prints exactly what the command has always
printed.

A text may also be governed by a tree's settings (issue
#1439): a passage delimited by ``gameright-setting``
markers, resolved at every serve by
``gameright.core.skillsettings`` against the serving
tree's recorded values — the passage standing in its on
form, or removed whole with the steps renumbered — so
the text an agent reads is the one unconditional form
its tree's settings shape, never a branch the reader
evaluates. The print's fields carry the render record
when a render applied.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import resources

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


def parse_skill(text: str, stem: str) -> Skill:
    """Parse one skill file's text, or raise SkillError naming why.

    ``stem`` is the filename without ``.md``: the header's
    ``Skill:`` line must equal it, so a file can never answer
    to a name its own header does not declare. A variant stem
    (``<name>.<route>``) declares the base skill instead: its
    ``Skill:`` line names ``<name>`` and its ``Routes:`` line
    must name exactly its own route.
    """
    # A settings-governed text is judged on its renders,
    # not its stored form (issue #1441): the load's
    # check_store_texts holds every render to the budgets
    # below. What parse judges for a governed text is its
    # struck form — every governed passage removed, the
    # spine every render shares — so a governed text
    # whose spine alone stands over the budgets refuses
    # here, as an ungoverned text (whose stored form is
    # its only form) always has.
    judged = text
    if "gameright-setting:" in text:
        from gameright.core.skillsettings import (
            SettingError,
            render_text,
            setting_blocks,
        )

        try:
            struck_values = {
                block.name: (
                    None
                    if block.value is not None
                    else False
                )
                for block in setting_blocks(text, stem)
            }
            judged, _applied = render_text(text, struck_values)
        except SettingError:
            judged = text
    if len(judged.encode("utf-8")) > MAX_SKILL_BYTES:
        raise SkillError(
            f"{stem}: {len(judged.encode('utf-8'))} bytes is over the "
            f"{MAX_SKILL_BYTES}-byte skill budget — a skill is loaded "
            "whole, so its size is its floor cost; cut it"
        )
    if len(judged.splitlines()) > MAX_SKILL_LINES:
        raise SkillError(
            f"{stem}: {len(judged.splitlines())} lines is over the "
            f"{MAX_SKILL_LINES}-line "
            "skill budget — the contract's stdout budget, so the skill "
            "always prints entire; cut it"
        )
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise SkillError(f"{stem}: the first line must be the title ('# ...')")
    header: dict[str, str] = {}
    for line in lines[1:]:
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in _KNOWN_KEYS:
            break
        header[key.strip()] = value.strip()
    missing = [key for key in _HEADER_KEYS if not header.get(key)]
    if missing:
        raise SkillError(
            f"{stem}: header is missing {', '.join(missing)} — a skill "
            "carries Skill, Version, Applies when and Summary lines "
            "under its title"
        )
    variant_route = _variant_route(stem)
    name = stem.rpartition(".")[0] if variant_route else stem
    if header["Skill"] != name:
        raise SkillError(
            f"{stem}: the header names the skill {header['Skill']!r}, "
            "which is not the filename — the two must agree"
            if not variant_route
            else f"{stem}: the header names the skill {header['Skill']!r} — "
            f"a variant file names its base skill, {name!r}"
        )
    try:
        version = int(header["Version"])
    except ValueError:
        raise SkillError(
            f"{stem}: Version must be an integer, got {header['Version']!r}"
        ) from None
    if variant_route:
        if "Routes" not in header:
            raise SkillError(
                f"{stem}: a variant file carries a Routes line naming "
                f"only its own route — this one names none; add "
                f"'Routes: {variant_route}'"
            )
        routes = _parse_routes(header["Routes"], stem)
        if routes != (variant_route,):
            raise SkillError(
                f"{stem}: a variant's Routes line names only its own "
                f"route, {variant_route!r} — this one names "
                f"{header['Routes']!r}"
            )
    elif "Routes" in header:
        routes = _parse_routes(header["Routes"], stem)
    else:
        routes = ROUTES
    return Skill(
        name=name,
        version=version,
        applies_when=header["Applies when"],
        summary=header["Summary"],
        text=text,
        routes=routes,
        form_route=variant_route,
    )


def _skill_entries() -> list:
    data = resources.files("gameright.core").joinpath("data", "skills")
    return sorted(
        (entry for entry in data.iterdir() if entry.name.endswith(".md")),
        key=lambda entry: entry.name,
    )


def load_skills() -> list[Skill]:
    """Every bundled base skill, in name order, from the package data."""
    found = []
    for entry in _skill_entries():
        stem = entry.name[:-3]
        if "." in stem:
            continue
        found.append(parse_skill(entry.read_text(encoding="utf-8"), stem))
    return found


def load_variants() -> dict[tuple[str, str], Skill]:
    """Every bundled route variant, keyed by (base name, route)."""
    found = {}
    for entry in _skill_entries():
        stem = entry.name[:-3]
        if "." not in stem:
            continue
        skill = parse_skill(entry.read_text(encoding="utf-8"), stem)
        found[(skill.name, skill.form_route)] = skill
    return found


def check_variants(
    skills: list[Skill], variants: dict[tuple[str, str], Skill]
) -> None:
    """The cross-file laws of the variant convention, or SkillError.

    A variant stands only for a bundled base skill, and only
    for a route the base claims — the base's Routes line names
    every route the skill serves, variants included.
    """
    by_name = {skill.name: skill for skill in skills}
    for name, route in sorted(variants):
        base = by_name.get(name)
        if base is None:
            raise SkillError(
                f"{name}.{route}: a variant for a skill that is not "
                f"bundled — the base file data/skills/{name}.md is absent"
            )
        if route not in base.routes:
            raise SkillError(
                f"{name}.{route}: the variant serves {route}, which the "
                f"base skill does not claim — its Routes line names "
                f"{', '.join(base.routes)}, and the base names every "
                "route the skill serves, variants included"
            )


def load_store() -> tuple[list[Skill], dict[tuple[str, str], Skill]]:
    """The whole store: base skills and their route variants, checked."""
    from gameright.core.skillguard import check_refused_routes
    from gameright.core.skillsettings import check_store_texts

    skills = load_skills()
    variants = load_variants()
    check_variants(skills, variants)
    check_refused_routes(skills, variants)
    check_store_texts(skills, variants, MAX_SKILL_BYTES, MAX_SKILL_LINES)
    return skills, variants


# The governed instruction surfaces (issue #944, from the
# census on that issue): the shipped skills whose steps
# direct source-control or GitHub acts, and what stands
# down. The instruction text stays canonical — the
# posture is applied here, at the serving surface, as a
# heading over the served text, so a stood-down act is
# never directed under a posture that disables it.
# kind "github": the named acts do not run under
# local-git or none. kind "git": the named act does not
# run under none.
GOVERNED_SKILLS: dict[str, tuple[str, str]] = {
    "verify-and-merge": (
        "github",
        "the merge-and-verify cycle it directs — the pull "
        "request it opens, reads and merges on GitHub",
    ),
    "scope-work-item": (
        "github",
        "its board step — the issue it reads and claims "
        "on GitHub",
    ),
    "write-changelog-entry": (
        "git",
        "its landing step — `doc changelog land`, which "
        "reads the chain through git",
    ),
}

# The packs governed through a member (issue #944): the
# heading names the member whose acts stand down.
GOVERNED_PACKS: dict[str, str] = {
    "landing": "verify-and-merge",
    "full-flow": "verify-and-merge",
}


def posture_heading(name: str, root) -> list[str]:
    """The stand-down heading for one governed skill
    served whole from a tree at ``root`` (issue #944):
    the lines to print ahead of the skill's text, or an
    empty list when the tree's posture leaves the skill's
    acts standing (or the skill is not governed)."""
    from . import scenarioprofile

    entry = GOVERNED_SKILLS.get(name)
    if entry is None:
        return []
    kind, what = entry
    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return []
    down = (
        posture.source_control != "github"
        if kind == "github"
        else posture.source_control == "none"
    )
    if not down:
        return []
    return [
        f"posture notice (issue #944): this tree's source-control "
        f"posture is {posture.source_control} (recorded in "
        f"SETUP_NOTES.md), and under it {what} does not run — "
        "that part of the skill below stands down by name. The "
        "rest of the skill stands as written.",
        "",
    ]


def resolve_form(
    name: str,
    route: str | None,
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
) -> Skill | None:
    """The form of ``name`` to serve for ``route``, or None if unbundled.

    Deterministic: the route's variant where one stands, else
    the base form; no route named serves the base form.
    """
    base = next((skill for skill in skills if skill.name == name), None)
    if base is None:
        return None
    if route is not None and (name, route) in variants:
        return variants[(name, route)]
    return base


def skills(ctx) -> tuple[str, dict]:
    """``gameright doc skills``: list the bundled skills, or print one whole."""
    operator = str(getattr(ctx.args, "operator", "") or "")
    if operator and operator not in OPERATORS:
        ctx.out.line(
            f"{operator!r} is not an operator. The operators are "
            "agent and human — agent prints a skill as it is "
            "stored, for an agent to load; human renders it for "
            "a person working by hand."
        )
        return "FAIL", {"error": "unknown-operator", "operator": operator}
    human = operator == "human"
    pack = str(getattr(ctx.args, "pack", "") or "")
    if pack:
        from gameright.core.skillpackload import pack_skills

        return pack_skills(ctx, pack)
    try:
        found, variants = load_store()
    except SkillError as exc:
        ctx.out.line(f"The bundled skills are unreadable: {exc}")
        return "FAIL", {"error": "skills-unreadable"}
    name = str(getattr(ctx.args, "name", "") or "")
    route = str(getattr(ctx.args, "route", "") or "")
    if route and route not in ROUTES:
        ctx.out.line(
            f"{route!r} is not a route. The routes are local, cloud and "
            "web — a skill declares the ones it serves on its Routes line."
        )
        return "FAIL", {"error": "unknown-route", "route": route}
    if not name:
        if human:
            ctx.out.line(
                "Bundled skills — procedures you run yourself, "
                "printed whole: gameright doc skills <name> "
                "--operator human"
            )
        else:
            ctx.out.line(
                "Bundled agent skills — load one whole: gameright doc skills <name>"
            )
        shown = [
            skill for skill in found if not route or route in skill.routes
        ]
        for skill in shown:
            line = (
                f"{skill.name} (v{skill.version}) — routes: "
                f"{', '.join(skill.routes)} — {skill.summary}"
            )
            if route and (skill.name, route) in variants:
                line += f" (the {route} form is a variant file)"
            ctx.out.line(line)
            ctx.out.line(f"  applies when: {skill.applies_when}")
        fields: dict = {"skills": len(shown)}
        if route:
            fields["route"] = route
        if human:
            fields["operator"] = "human"
        return "PASS", fields
    base = next((skill for skill in found if skill.name == name), None)
    if base is None:
        names = ", ".join(skill.name for skill in found) or "none"
        ctx.out.line(
            f"No bundled skill is named {name!r}. The bundled skills are: {names}."
        )
        return "FAIL", {"error": "unknown-skill", "skill": name}
    if route and route not in base.routes:
        ctx.out.line(
            f"{name} does not serve the {route} route — it serves "
            f"{', '.join(base.routes)}. Ask without --route for its base "
            f"form, or pick a skill that serves {route}."
        )
        return "FAIL", {
            "error": "route-not-served",
            "skill": name,
            "route": route,
        }
    form = resolve_form(name, route or None, found, variants)
    from .found import _root

    root = _root(ctx)
    ctx.out.extend(posture_heading(form.name, root))
    # The settings render (issue #1439): a governed text
    # is served in the one unconditional form the tree's
    # recorded settings shape — the render resolves
    # before the operator voice, as it resolves before
    # every serve. An ungoverned text renders as itself
    # and never reaches for the tree's record.
    text = form.text
    applied: list = []
    if "gameright-setting:" in text:
        from . import skillsettings

        values, problem = skillsettings.setting_values(root)
        if problem is not None:
            ctx.out.line(problem)
            return "FAIL", {"error": "settings-unreadable", "skill": name}
        text, applied = skillsettings.render_text(text, values)
    if human:
        ctx.out.line(OPERATOR_PREFACE)
        ctx.out.line("")
        ctx.out.extend(operator_text(text).splitlines())
    else:
        ctx.out.extend(text.splitlines())
    fields = {"skill": form.name, "version": form.version}
    if applied:
        from . import skillsettings

        fields["settings"] = skillsettings.render_record(root, applied)
    if route:
        fields["route"] = route
        fields["form"] = "variant" if form.form_route else "base"
    if human:
        fields["operator"] = "human"
    return "PASS", fields
