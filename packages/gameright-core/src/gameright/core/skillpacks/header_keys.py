from __future__ import annotations
import re
from dataclasses import dataclass, field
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
