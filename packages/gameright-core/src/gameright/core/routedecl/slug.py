from __future__ import annotations
import re
from dataclasses import dataclass
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESETS,
    RouteError,
    validate_vector,
    vector_text,
)


_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Route:
    name: str
    vector: dict[str, str]
    preset: str | None  # the preset name when the entry IS a preset


# The closed vocabulary of skills placement forms (issue
# #947): the shapes skillplace renders a bundled skill into
# at a profile's declared skills directory. One member
# today — the Agent Skills standard's folder form, which
# every agent the shipped profiles name documents as its
# own convention. A future agent whose documented
# convention genuinely differs joins the vocabulary as a
# second form; an unknown form is refused below, in plain
# words.
SKILLS_FORMS = ("folder",)


@dataclass(frozen=True)
class SkillsPlacement:
    """A profile's skills placement declaration (issue
    #947): where the starter lays the bundled skills for
    this profile's agent, in what form, and — where it
    differs from the profile's own route — which route's
    forms are placed."""

    dir: str
    form: str = "folder"
    route: str | None = None


# The closed operator vocabulary (issue #950): who a
# profile's generated files address. `agent` is the default —
# a profile that declares no operator is an agent profile,
# exactly as every declaration read before the value existed.
OPERATORS = ("agent", "human")


# The closed vocabularies of typed-member placement forms
# (issue #1003): the shapes memberplace renders a bundled
# hook, agent or mcp artefact into at a profile's declared
# directory for that type. One member each today — the
# folder form: one file per artefact under the directory
# (a JSON record per hook or server, an agent file per
# agent). A future shape whose convention genuinely
# differs joins the vocabulary as a second form; an
# unknown form is refused below, in plain words.
HOOK_FORMS = ("folder",)


AGENT_FORMS = ("folder",)


MCP_FORMS = ("folder",)


# The typed placement facts: fact key -> (member type, the
# forms its placement may name, the words its refusals use).
TYPED_PLACEMENT_FACTS = {
    "hooks": ("hook", HOOK_FORMS),
    "agents": ("agent", AGENT_FORMS),
    "mcp": ("mcp", MCP_FORMS),
}


@dataclass(frozen=True)
class TypedPlacement:
    """A profile's placement declaration for one typed
    member type (issue #1003): where the starter lays the
    bundled artefacts of that type for this profile's
    agent, and in what form."""

    dir: str
    form: str = "folder"


@dataclass(frozen=True)
class Profile:
    name: str
    route: str | None  # the named route/preset it rides, if any
    vector: dict[str, str]
    # The generation facts (slice S2): what the starter renders
    # from. All optional — a profile that declares none is the
    # S1 shape, a route and nothing else.
    boot: str | None = None
    files: tuple[tuple[str, str], ...] = ()
    allow: tuple[str, ...] = ()
    ask: tuple[str, ...] = ()
    addendum: str | None = None
    # The skills placement (issue #947): where the starter
    # lays the bundled skills for this profile's agent, or
    # None — a profile receives placements only when its
    # declaration carries the fact.
    skills: SkillsPlacement | None = None
    # Who the profile's files address (issue #950): "agent"
    # or "human" — see OPERATORS. Last, so the facts tuple
    # _profile_facts returns keeps its S2 order before it.
    operator: str = "agent"
    # The typed-member placements (issue #1003): where the
    # starter lays the bundled hooks, agents and mcp
    # artefacts for this profile, or None per type — a
    # profile receives a type's placements only when its
    # declaration carries that type's fact.
    hooks: TypedPlacement | None = None
    agents: TypedPlacement | None = None
    mcp: TypedPlacement | None = None

    @property
    def human(self) -> bool:
        """The profile is a human operator's, not an agent's."""
        return self.operator == "human"


# The profile keys that are facts, not routing: everything a
# profile entry may carry beside `route` and the four axes.
FACT_KEYS = (
    "boot", "files", "allow", "ask", "addendum", "skills", "operator",
    "hooks", "agents", "mcp",
)


def _check_file_path(profile: str, path: str) -> None:
    """An incorporation file's path: tree-relative, a file (not
    a folder), and free of the characters the subset grammar
    cannot carry as a mapping key."""
    bad = (
        not path
        or path.startswith("/")
        or path.endswith("/")
        or ".." in path.split("/")
        or ":" in path
        or "\\" in path
        or "//" in path
        or path[0] in "[{'\"#"
    )
    if bad:
        raise RouteError(
            f"profile {profile!r} declares the incorporation "
            f"file {path!r}, which is not a plain tree-relative "
            "file path (no leading slash, no '..', no drive "
            "tricks) — it is written at exactly this path"
        )


def _check_skills_dir(profile: str, path: str) -> None:
    """A skills placement directory: tree-relative, a
    directory (not a file), and free of the characters the
    subset grammar cannot carry as a mapping value."""
    bad = (
        not path
        or path.startswith("/")
        or path.endswith("/")
        or ".." in path.split("/")
        or ":" in path
        or "\\" in path
        or "//" in path
        or path[0] in "[{'\"#"
    )
    if bad:
        raise RouteError(
            f"profile {profile!r} declares the skills "
            f"placement directory {path!r}, which is not a "
            "plain tree-relative directory path (no leading "
            "slash, no trailing slash, no '..', no drive "
            "tricks) — placements are written under exactly "
            "this directory"
        )
