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

then the procedure. The budgets below are the mechanism's
own rules, pinned by the tests: a skill is loaded whole, so
its size is its floor cost — at most ``MAX_SKILL_BYTES``
bytes and at most ``MAX_SKILL_LINES`` lines, the line cap
being the contract's stdout budget, so ``doc skills <name>``
always prints the skill entire, never truncated to a detail
file. A future skill joins by adding one file in the header
shape; a malformed or oversized file fails the suite, not a
reviewer's memory.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import resources

MAX_SKILL_BYTES = 4000
MAX_SKILL_LINES = 30

_HEADER_KEYS = ("Skill", "Version", "Applies when", "Summary")


class SkillError(ValueError):
    """A bundled skill file does not carry the declared shape."""


@dataclass(frozen=True)
class Skill:
    name: str
    version: int
    applies_when: str
    summary: str
    text: str


def parse_skill(text: str, stem: str) -> Skill:
    """Parse one skill file's text, or raise SkillError naming why.

    ``stem`` is the filename without ``.md``: the header's
    ``Skill:`` line must equal it, so a file can never answer
    to a name its own header does not declare.
    """
    if len(text.encode("utf-8")) > MAX_SKILL_BYTES:
        raise SkillError(
            f"{stem}: {len(text.encode('utf-8'))} bytes is over the "
            f"{MAX_SKILL_BYTES}-byte skill budget — a skill is loaded "
            "whole, so its size is its floor cost; cut it"
        )
    lines = text.splitlines()
    if len(lines) > MAX_SKILL_LINES:
        raise SkillError(
            f"{stem}: {len(lines)} lines is over the {MAX_SKILL_LINES}-line "
            "skill budget — the contract's stdout budget, so the skill "
            "always prints entire; cut it"
        )
    if not lines or not lines[0].startswith("# "):
        raise SkillError(f"{stem}: the first line must be the title ('# ...')")
    header: dict[str, str] = {}
    for line in lines[1:]:
        key, sep, value = line.partition(":")
        if not sep or key.strip() not in _HEADER_KEYS:
            break
        header[key.strip()] = value.strip()
    missing = [key for key in _HEADER_KEYS if not header.get(key)]
    if missing:
        raise SkillError(
            f"{stem}: header is missing {', '.join(missing)} — a skill "
            "carries Skill, Version, Applies when and Summary lines "
            "under its title"
        )
    if header["Skill"] != stem:
        raise SkillError(
            f"{stem}: the header names the skill {header['Skill']!r}, "
            "which is not the filename — the two must agree"
        )
    try:
        version = int(header["Version"])
    except ValueError:
        raise SkillError(
            f"{stem}: Version must be an integer, got {header['Version']!r}"
        ) from None
    return Skill(
        name=stem,
        version=version,
        applies_when=header["Applies when"],
        summary=header["Summary"],
        text=text,
    )


def load_skills() -> list[Skill]:
    """Every bundled skill, in name order, parsed from the package data."""
    data = resources.files("gameright.core").joinpath("data", "skills")
    found = []
    for entry in sorted(data.iterdir(), key=lambda e: e.name):
        if entry.name.endswith(".md"):
            found.append(
                parse_skill(entry.read_text(encoding="utf-8"), entry.name[:-3])
            )
    return found


def skills(ctx) -> tuple[str, dict]:
    """``gameright doc skills``: list the bundled skills, or print one whole."""
    try:
        found = load_skills()
    except SkillError as exc:
        ctx.out.line(f"The bundled skills are unreadable: {exc}")
        return "FAIL", {"error": "skills-unreadable"}
    name = str(getattr(ctx.args, "name", "") or "")
    if not name:
        ctx.out.line(
            "Bundled agent skills — load one whole: gameright doc skills <name>"
        )
        for skill in found:
            ctx.out.line(f"{skill.name} (v{skill.version}) — {skill.summary}")
            ctx.out.line(f"  applies when: {skill.applies_when}")
        return "PASS", {"skills": len(found)}
    for skill in found:
        if skill.name == name:
            ctx.out.extend(skill.text.splitlines())
            return "PASS", {"skill": skill.name, "version": skill.version}
    names = ", ".join(skill.name for skill in found) or "none"
    ctx.out.line(
        f"No bundled skill is named {name!r}. The bundled skills are: {names}."
    )
    return "FAIL", {"error": "unknown-skill", "skill": name}
