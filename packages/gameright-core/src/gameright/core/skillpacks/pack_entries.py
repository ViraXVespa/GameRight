from __future__ import annotations
from importlib import resources
from gameright.core.skills import ROUTES, Skill, SkillError, resolve_form
from .header_keys import MemberConfig, Pack, _SKILL_HEADER_KEYS, _STEP_LINE, _fail
from .parse_pack import parse_pack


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
    """A configuration's modifications, in words, stated form order."""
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
