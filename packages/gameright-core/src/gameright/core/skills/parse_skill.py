from __future__ import annotations
from importlib import resources
from .max_skill_bytes import MAX_SKILL_BYTES, MAX_SKILL_LINES, ROUTES, Skill, SkillError, _HEADER_KEYS, _KNOWN_KEYS, _parse_routes, _variant_route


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
