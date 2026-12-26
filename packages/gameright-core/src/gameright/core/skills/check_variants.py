from __future__ import annotations
from .max_skill_bytes import MAX_SKILL_BYTES, MAX_SKILL_LINES, OPERATORS, OPERATOR_PREFACE, ROUTES, Skill, SkillError, operator_text
from .parse_skill import load_skills, load_variants
from .governed_skills import posture_heading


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
    from ..found import _root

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
        from .. import skillsettings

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
        from .. import skillsettings

        fields["settings"] = skillsettings.render_record(root, applied)
    if route:
        fields["route"] = route
        fields["form"] = "variant" if form.form_route else "base"
    if human:
        fields["operator"] = "human"
    return "PASS", fields
