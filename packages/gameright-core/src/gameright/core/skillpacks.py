"""Skill packs: a pack's declaration and its configuration
grammar (issue #713).

A pack is a named bundle of skills a job loads together —
its membership is a design act, recorded on the pack's
file. #663's programme denominates a pack's configuration
as a measured variable, but until this build the product
had no machinery that applies a configuration: no overlay,
no variant selection, no parameter binding. This module is
the declaration half — the pack parser and its validation
against the store; ``gameright.core.skillpackload`` is the
load half (assembly under a configuration, and the
``--pack`` half of ``gameright doc skills``).

A pack file lives in the package's data beside the skills
(``data/skill-packs/<pack>.md``, declared as package data),
in the skills' plain-header discipline — no YAML enters
core:

    # <Title>
    Pack: <name — must equal the filename stem>
    Version: <integer>
    Summary: <one line>
    Members: <skill names, comma-separated, load order>

then member blocks. A block opens with ``Member: <name>``
and carries directive lines in the header's style:

    Member: verify-and-merge
    Route: local
    Disable: 5
    Replace: 3
    <the replacement text, up to the next directive line>

The modification forms v1 supports: **route selection**
(the member loads in that route's form — its variant file
where one stands, else the base form, by the store's
standing resolution); **step disable** (the step stands in
the assembled text as its number plus a line stating it is
disabled by the pack's configuration; its own text does
not carry); **step replace** (the step's text is the
configuration's, verbatim). Steps are a skill's numbered
paragraphs; the preamble before step 1 is never addressable.

The forms v1 refuses, each in plain words with nothing
applied — a configuration applies whole or not at all:
threshold / parameter binding (a skill declares no named
parameters, so a threshold has nothing to bind to; an
unknown directive line refuses, naming the supported
forms); a step both disabled and replaced; a step the
member does not have; an empty replacement; a member that
is not bundled; a second Route line or a second block for
one member; a block for a skill the pack does not list.

Typed members (issue #1003): a member carries a type —
skill, hook, agent or mcp — and a type stands in the
grammar only with its denomination written (docs/
skills.md, *Typed members*). The header's ``Members:``
line names the skill members; three further lines name
the typed members — ``Hooks:``, ``Agents:``, ``Mcp:`` —
each comma-separated, in load order. A name stands on
exactly one membership line: a member has one type. The
artefact stores are ``gameright.core.memberstore``; the
cross-file check for typed members is
``check_typed_members`` below. The configuration forms
split by anatomy: membership, placement and whole-member
Disable (``Disable: all``, which stands alone in its
block) are type-general; the step-shaped forms — Route,
Disable by step, Replace — are a skill's anatomy and
refuse, in plain words, when a block addresses one to a
hook, agent or mcp member.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from importlib import resources

from gameright.core.skills import ROUTES, Skill, SkillError, resolve_form

_HEADER_KEYS = ("Pack", "Version", "Summary", "Members", "Hooks", "Agents", "Mcp")
_REQUIRED_HEADER_KEYS = ("Pack", "Version", "Summary", "Members")
_TYPED_HEADER_KEYS = {"Hooks": "hook", "Agents": "agent", "Mcp": "mcp"}
MEMBER_TYPES = ("skill", "hook", "agent", "mcp")
_SKILL_HEADER_KEYS = ("Skill", "Version", "Applies when", "Summary", "Routes")
_DIRECTIVE_LINE = re.compile(r"^(Member|Route|Disable|Replace):\s*(.*)$")
_STEP_LINE = re.compile(r"^(\d+)\.\s")


@dataclass(frozen=True)
class MemberConfig:
    """One member's configuration: the directives its block declares."""

    route: str | None = None
    disabled: tuple[int, ...] = ()
    replaced: tuple[tuple[int, str], ...] = ()
    whole_disabled: bool = False

    @property
    def modifies(self) -> bool:
        return bool(
            self.route or self.disabled or self.replaced or self.whole_disabled
        )


@dataclass(frozen=True)
class Pack:
    name: str
    version: int
    summary: str
    members: tuple[str, ...]
    configs: dict[str, MemberConfig] = field(default_factory=dict)
    text: str = ""
    typed_members: tuple[tuple[str, str], ...] = ()

    def member_type(self, name: str) -> str | None:
        """A member's type, or None when the pack does not
        list the name as a member of any type."""
        if name in self.members:
            return "skill"
        for member_type, member_name in self.typed_members:
            if member_name == name:
                return member_type
        return None

    def all_member_names(self) -> tuple[str, ...]:
        """Every member's name: the skill members in load
        order, then the typed members in declaration order."""
        return self.members + tuple(name for _type, name in self.typed_members)


def _fail(stem: str, why: str) -> SkillError:
    return SkillError(f"{stem}: {why}")


def _parse_members(value: str, stem: str) -> tuple[str, ...]:
    members = tuple(part.strip() for part in value.split(","))
    if any(not member for member in members):
        raise _fail(
            stem,
            "the Members line names an empty entry — name the member "
            "skills, comma-separated, in load order",
        )
    if len(set(members)) != len(members):
        raise _fail(stem, "the Members line names a skill twice")
    return members


def _parse_typed_line(
    value: str, stem: str, line_key: str, member_type: str
) -> tuple[str, ...]:
    names = tuple(part.strip() for part in value.split(","))
    if any(not name for name in names):
        raise _fail(
            stem,
            f"the {line_key} line names an empty entry — name the "
            f"member {member_type}s, comma-separated, in load order",
        )
    if len(set(names)) != len(names):
        raise _fail(stem, f"the {line_key} line names a {member_type} twice")
    return names


def _step_form_refusal(stem: str, member: str, member_type: str, form: str) -> SkillError:
    """The plain-words refusal of a step-shaped form addressed
    to a non-skill member: the forms are a skill's anatomy."""
    article = "an" if member_type == "agent" else "a"
    return _fail(
        stem,
        f"member {member!r} is {article} {member_type} member — "
        f"{form} is one of the step-shaped forms (Route, Disable "
        "by step, Replace), which are a skill's anatomy and stay "
        f"skills-only; a {member_type} member takes membership, "
        "placement and whole-member Disable (Disable: all). A "
        f"{member_type} has no steps, and the grammar will not "
        "pretend one",
    )


def _parse_steps(value: str, stem: str, member: str) -> tuple[int, ...]:
    steps = []
    for part in value.split(","):
        part = part.strip()
        try:
            step = int(part)
        except ValueError:
            raise _fail(
                stem,
                f"member {member!r}: Disable names {part!r}, which is "
                "not a step number — name the steps to disable as "
                "numbers, comma-separated",
            ) from None
        if step < 1:
            raise _fail(
                stem,
                f"member {member!r}: Disable names step {step} — a "
                "skill's steps are numbered from 1",
            )
        steps.append(step)
    if len(set(steps)) != len(steps):
        raise _fail(stem, f"member {member!r}: Disable names a step twice")
    return tuple(sorted(steps))


def parse_pack(text: str, stem: str) -> Pack:
    """Parse one pack file's text, or raise SkillError naming why.

    ``stem`` is the filename without ``.md``: the header's
    ``Pack:`` line must equal it, as a skill's must.
    """
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise _fail(stem, "the first line must be the title ('# ...')")
    header: dict[str, str] = {}
    index = 1
    while index < len(lines):
        key, sep, value = lines[index].partition(":")
        if not sep or key.strip() not in _HEADER_KEYS:
            break
        header[key.strip()] = value.strip()
        index += 1
    missing = [key for key in _REQUIRED_HEADER_KEYS if not header.get(key)]
    if missing:
        raise _fail(
            stem,
            f"header is missing {', '.join(missing)} — a pack carries "
            "Pack, Version, Summary and Members lines under its title",
        )
    if header["Pack"] != stem:
        raise _fail(
            stem,
            f"the header names the pack {header['Pack']!r}, which is "
            "not the filename — the two must agree",
        )
    try:
        version = int(header["Version"])
    except ValueError:
        raise _fail(
            stem, f"Version must be an integer, got {header['Version']!r}"
        ) from None
    members = _parse_members(header["Members"], stem)
    typed_members: list[tuple[str, str]] = []
    member_types: dict[str, str] = {name: "skill" for name in members}
    for line_key, member_type in _TYPED_HEADER_KEYS.items():
        if not header.get(line_key):
            continue
        for name in _parse_typed_line(header[line_key], stem, line_key, member_type):
            if name in member_types:
                raise _fail(
                    stem,
                    f"{name!r} is named as both a "
                    f"{member_types[name]} member and a {member_type} "
                    "member — a member has one type, and its name "
                    "stands on exactly one membership line",
                )
            member_types[name] = member_type
            typed_members.append((member_type, name))
    configs: dict[str, MemberConfig] = {}
    member: str | None = None
    member_kind: str | None = None
    route: str | None = None
    disabled: tuple[int, ...] = ()
    whole_disabled = False
    disable_seen = False
    replaced: list[tuple[int, str]] = []
    seen: set[str] = set()
    capture: list[str] | None = None
    capture_step = 0

    def close_replace() -> None:
        nonlocal capture
        if capture is not None:
            body = "\n".join(capture).strip("\n")
            if not body.strip():
                raise _fail(
                    stem,
                    f"member {member!r}: the Replace text is empty — a "
                    "replacement carries the step's new text, or the "
                    "directive does not stand",
                )
            replaced.append((capture_step, body))
            capture = None

    def close_block() -> None:
        if member is None:
            return
        close_replace()
        if route is None and not disabled and not replaced and not whole_disabled:
            raise _fail(
                stem,
                f"member {member!r}: the block names no directive — a "
                "block exists to configure its member; omit it for a "
                "member that loads unmodified",
            )
        if whole_disabled and (route is not None or disabled or replaced):
            raise _fail(
                stem,
                f"member {member!r}: the block disables the member "
                "whole (Disable: all) and also carries another "
                "directive — a member out of service whole is not "
                "also re-formed in part; Disable: all stands alone "
                "in its block",
            )
        both = sorted(set(disabled) & {step for step, _ in replaced})
        if both:
            raise _fail(
                stem,
                f"member {member!r}: step {both[0]} is both disabled "
                "and replaced — a step is out of service or carries "
                "new text, never both",
            )
        configs[member] = MemberConfig(
            route, disabled, tuple(replaced), whole_disabled
        )

    for line in lines[index:]:
        match = _DIRECTIVE_LINE.match(line)
        if match is None:
            if capture is not None:
                capture.append(line)
            elif line.strip():
                raise _fail(
                    stem,
                    f"this line stands outside any Replace text: "
                    f"{line.strip()!r} — a pack file is its header, then "
                    "member blocks of Route, Disable and Replace "
                    "directives; no other text stands in it",
                )
            continue
        key, value = match.group(1), match.group(2).strip()
        if key == "Member":
            close_block()
            member = value
            route, disabled, replaced = None, (), []
            whole_disabled = False
            disable_seen = False
            if member not in member_types:
                raise _fail(
                    stem,
                    f"a block configures {member!r}, which the pack "
                    "does not list as a member — a block stands only "
                    "for a member named on one of the pack's "
                    "membership lines (Members, Hooks, Agents, Mcp)",
                )
            member_kind = member_types[member]
            if member in seen:
                raise _fail(
                    stem,
                    f"member {member!r} carries two blocks — one block "
                    "per member carries its whole configuration",
                )
            seen.add(member)
            continue
        if member is None:
            raise _fail(
                stem,
                f"a {key} directive stands before any Member block — "
                "directives configure a member, inside its block",
            )
        close_replace()
        if key == "Route":
            if member_kind != "skill":
                raise _step_form_refusal(stem, member, member_kind or "", "Route")
            if route is not None:
                raise _fail(
                    stem,
                    f"member {member!r}: two Route lines — a member "
                    "loads in one route's form; name it once",
                )
            if value not in ROUTES:
                raise _fail(
                    stem,
                    f"member {member!r}: Route names {value!r}, which "
                    "is not a route — the routes are local, cloud and "
                    "web, and the store speaks routes, never agent brands",
                )
            route = value
        elif key == "Disable":
            if disable_seen:
                raise _fail(
                    stem,
                    f"member {member!r}: two Disable lines — name the "
                    "steps to disable on one line, comma-separated, "
                    "or Disable: all alone",
                )
            disable_seen = True
            if value == "all":
                whole_disabled = True
            elif member_kind != "skill":
                raise _step_form_refusal(
                    stem, member, member_kind or "", "Disable by step"
                )
            else:
                disabled = _parse_steps(value, stem, member)
        else:  # Replace
            if member_kind != "skill":
                raise _step_form_refusal(stem, member, member_kind or "", "Replace")
            try:
                step = int(value)
            except ValueError:
                raise _fail(
                    stem,
                    f"member {member!r}: Replace names {value!r}, "
                    "which is not a step number",
                ) from None
            if step < 1:
                raise _fail(
                    stem,
                    f"member {member!r}: Replace names step {step} — "
                    "a skill's steps are numbered from 1",
                )
            if any(step == done for done, _ in replaced):
                raise _fail(
                    stem,
                    f"member {member!r}: step {step} is replaced "
                    "twice — one replacement text per step",
                )
            capture = []
            capture_step = step
    close_block()
    return Pack(
        stem,
        version,
        header["Summary"],
        members,
        configs,
        text,
        typed_members=tuple(typed_members),
    )


def _pack_entries() -> list:
    data = resources.files("gameright.core").joinpath("data", "skill-packs")
    if not data.is_dir():
        return []
    return sorted(
        (entry for entry in data.iterdir() if entry.name.endswith(".md")),
        key=lambda entry: entry.name,
    )


def load_packs() -> list[Pack]:
    """Every bundled pack, in name order, from the package data."""
    return [
        parse_pack(entry.read_text(encoding="utf-8"), entry.name[:-3])
        for entry in _pack_entries()
    ]


def split_steps(text: str) -> tuple[list[str], list[str], list[list[str]]]:
    """A skill text as (head lines, preamble lines, step line-blocks).

    The head is the title and header lines; a step's block runs
    from its ``N. `` line to the line before the next step's.
    """
    lines = text.splitlines()
    index = 1
    while index < len(lines):
        key, sep, _ = lines[index].partition(":")
        if not sep or key.strip() not in _SKILL_HEADER_KEYS:
            break
        index += 1
    head, rest = lines[:index], lines[index:]
    preamble: list[str] = []
    steps: list[list[str]] = []
    for line in rest:
        if _STEP_LINE.match(line):
            steps.append([line])
        elif steps:
            steps[-1].append(line)
        else:
            preamble.append(line)
    return head, preamble, steps


def check_packs(
    packs: list[Pack],
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
) -> None:
    """The cross-file laws of the pack convention, or SkillError.

    Every member is a bundled skill; a configuration's route
    is one the member serves; its steps stand in the form the
    configuration resolves the member to.
    """
    by_name = {skill.name: skill for skill in skills}
    for pack in packs:
        for member in pack.members:
            if member not in by_name:
                raise _fail(
                    pack.name,
                    f"member {member!r} is not a bundled skill — a "
                    "pack configures the store's own skills; the "
                    "bundled skills are: "
                    + ", ".join(sorted(by_name) or ["none"]),
                )
        for member, config in sorted(pack.configs.items()):
            if member not in pack.members:
                # A typed member's configuration: the only form
                # that reaches it is whole-member Disable, which
                # the grammar itself governs — there is no form
                # or step set here to check it against.
                continue
            base = by_name[member]
            if config.route is not None and config.route not in base.routes:
                raise _fail(
                    pack.name,
                    f"member {member!r}: the configuration selects "
                    f"the {config.route} route, which the skill does "
                    f"not serve — it serves {', '.join(base.routes)}",
                )
            form = resolve_form(member, config.route, skills, variants)
            _, _, steps = split_steps(form.text)
            named = list(config.disabled) + [step for step, _ in config.replaced]
            for step in named:
                if step > len(steps):
                    raise _fail(
                        pack.name,
                        f"member {member!r}: the configuration names "
                        f"step {step}, which the skill does not have "
                        f"— its resolved form carries {len(steps)} steps",
                    )


def check_typed_members(packs: list[Pack], artefacts: list) -> None:
    """The typed half of the pack convention's cross-file
    laws, or SkillError: every typed member a pack names is
    a bundled artefact of its type (the stores are
    ``gameright.core.memberstore``'s; ``artefacts`` is its
    enumerated list)."""
    by_type: dict[str, dict[str, object]] = {}
    for artefact in artefacts:
        by_type.setdefault(artefact.type, {})[artefact.name] = artefact
    for pack in packs:
        for member_type, name in pack.typed_members:
            store = by_type.get(member_type, {})
            if name not in store:
                raise _fail(
                    pack.name,
                    f"member {name!r} is not a bundled {member_type} "
                    f"— a pack's {member_type} members are the "
                    f"bundled {member_type} store's own artefacts; "
                    f"the bundled {member_type}s are: "
                    + ", ".join(sorted(store) or ["none"]),
                )


def config_words(config: MemberConfig | None) -> list[str]:
    """A configuration's modifications, in words, denomination order."""
    if config is None or not config.modifies:
        return []
    if config.whole_disabled:
        return ["member disabled"]
    words = []
    if config.route:
        words.append(f"route {config.route}")
    words += [f"step {step} disabled" for step in config.disabled]
    words += [f"step {step} replaced" for step, _ in sorted(config.replaced)]
    return words
