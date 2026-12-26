from __future__ import annotations
from gameright.core.skills import ROUTES, Skill, SkillError, resolve_form
from .header_keys import MemberConfig, Pack, _DIRECTIVE_LINE, _HEADER_KEYS, _REQUIRED_HEADER_KEYS, _TYPED_HEADER_KEYS, _fail, _parse_members, _parse_steps, _parse_typed_line, _step_form_refusal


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
