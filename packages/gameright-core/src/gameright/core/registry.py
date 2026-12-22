"""The command registry: every GameRight command is defined exactly once.

A definition carries the command's name, phase group, one-line help, its
arguments, and a handler path (``"module:function"``, resolved lazily at
dispatch time). The CLI parser, the MCP tool list, the catalog, and the
job index are all generated from these definitions — see ``generate.py``
— so the surfaces can never drift apart.

The registry is *federated*: core registers its own definitions (see
``definitions.py``) and then discovers every other provider through the
``gameright.commands`` entry-point group — each installed toolset
distribution declares a ``register(registry)`` callable there, exactly
the way a third-party toolset would. Core never imports a toolset.

Handlers are referenced by path, not imported, so importing this module (as
the generators do) never pulls in handler dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Phase groups, in display order: (name, one-line purpose). From the tools
# audit's reorganization sketch — group by workflow phase, not by audience.
GROUPS: tuple[tuple[str, str], ...] = (
    ("look", "Find things: lookups, summaries, route cards (read-only)."),
    ("prove", "Verify changes: gates, checks, smokes."),
    ("lint", "Code hygiene writers: split, move, requal, blanks — they rewrite GDScript."),
    ("shot", "Produce evidence: screenshots, flow captures, bake checks."),
    ("media", "Media utilities: ffmpeg clip edits, placeholder SFX."),
    ("img", "Image operations on the imglib package: chroma keying, matte checks, image diffs."),
    ("ship", "Release: exports and publishing."),
    ("doc", "Docs and numbers: documentation, tunables, catalogs."),
    ("setup", "Set up a tree: generated wiring that puts the tools' checks to work."),
    ("status", "Report progress from watched-repo packets, and the Refactorer's worklist."),
    ("flow", "The declared job cycle: GUIP steps as data — declare, toggle, and check the pipeline before it runs."),
    ("watch", "The PR watcher: register a PR and receive one event when its CI settles green or red, instead of polling."),
    ("sweep", "Sweep a repo's public surfaces for a banned text class: enumerate the hits, excise the blocks that stand alone, queue the rest for judgement."),
    ("signal", "Movement signaling: the append-only journal over the systems of record, its adapters, router, reconciler and measures. An excludable module — adopted per repo, never required by core."),
    ("slice", "The worker protocol: a slice's session-plan card seeded from the carried map, its tool-maintained context index, and the packet built from the index."),
)

GROUP_NAMES: tuple[str, ...] = tuple(name for name, _ in GROUPS)

#: Which distributions provide each phase group, in install-suggestion
#: order: the first entry is the distribution the CLI names when a
#: group has no installed commands (a partial install — pick-and-choose
#: is a supported configuration, so an absent group must say what
#: would add it, in plain words). The table is core's one declaration
#: of the federation's shape; the federation tests pin it against
#: entry-point discovery (each provider is loaded alone and the
#: groups it registers must name its distribution here), so a toolset
#: that starts or stops serving a group fails a test rather than
#: quietly drifting the hint. Deriving the table from that discovery
#: was evaluated (issue #298) and refused: discovery sees only
#: *installed* distributions, and the table exists for the opposite
#: case — naming what to install for a group a partial install does
#: not carry, where a derived table would have no entry at all; and
#: the order is a preference judgement discovery cannot express
#: (gameright-look and gameright-godot both serve "look"; which one
#: the CLI recommends is a choice, not a fact). Hand-kept, then, with
#: the two-direction pin as the accepted guard.
GROUP_PROVIDERS: dict[str, tuple[str, ...]] = {
    "look": ("gameright-look", "gameright-godot"),
    "prove": ("gameright-core", "gameright-prove", "gameright-godot"),
    "lint": ("gameright-godot",),
    "shot": ("gameright-godot-shot",),
    "media": ("gameright-media",),
    "img": ("gameright-img",),
    "ship": ("gameright-godot",),
    "doc": ("gameright-core", "gameright-doc"),
    "setup": ("gameright-core",),
    "status": ("gameright-core", "gameright-prove"),
    "flow": ("gameright-core",),
    "watch": ("gameright-core",),
    "sweep": ("gameright-core",),
    "signal": ("gameright-signal",),
    "slice": ("gameright-core",),
}


def group_provider(group: str) -> str:
    """The distribution to install for a group with no commands."""
    return GROUP_PROVIDERS[group][0]

ARG_KINDS = ("positional", "option", "flag")
ARG_TYPES = ("str", "int", "float")


@dataclass(frozen=True)
class Arg:
    """One command argument.

    ``name`` is the bare word for a positional (``target``) or the long
    option name without dashes for an option/flag (``root`` -> ``--root``).
    """

    name: str
    kind: str = "option"
    type: str = "str"
    required: bool = False
    default: object = None
    help: str = ""
    choices: tuple[str, ...] = ()
    many: bool = False  # positional: one or more values; option: repeatable
    # positional only: the caller may omit it (argparse nargs="?"). Every
    # positional before issue #543 was required by position; the field
    # defaults to False so existing definitions keep that behaviour, in
    # the CLI and in the generated MCP schema alike.
    optional: bool = False

    def __post_init__(self) -> None:
        if self.kind not in ARG_KINDS:
            raise ValueError(f"arg {self.name!r}: kind must be one of {ARG_KINDS}")
        if self.kind == "flag" and self.type != "str":
            raise ValueError(f"arg {self.name!r}: flags are booleans; type must be 'str'")
        if self.type not in ARG_TYPES:
            raise ValueError(f"arg {self.name!r}: type must be one of {ARG_TYPES}")
        if self.many and self.kind == "flag":
            raise ValueError(f"arg {self.name!r}: flags cannot be many")
        if self.optional and (self.kind != "positional" or self.many):
            raise ValueError(
                f"arg {self.name!r}: optional is for a single positional only"
            )


@dataclass(frozen=True)
class Command:
    """One command definition: the single source for every surface."""

    name: str
    group: str
    help: str
    handler: str  # "module:function", resolved at dispatch time
    args: tuple[Arg, ...] = field(default_factory=tuple)

    @property
    def id(self) -> str:
        return f"{self.group} {self.name}"

    @property
    def tool_name(self) -> str:
        """The generated MCP tool name for this command."""
        return f"gameright_{self.group}_{self.name}".replace("-", "_")


class Registry:
    """An ordered, validated collection of command definitions."""

    def __init__(self) -> None:
        self._commands: dict[tuple[str, str], Command] = {}

    def register(self, command: Command) -> Command:
        if command.group not in GROUP_NAMES:
            raise ValueError(
                f"command {command.name!r}: unknown group {command.group!r}; "
                f"expected one of {GROUP_NAMES}"
            )
        key = (command.group, command.name)
        if key in self._commands:
            raise ValueError(f"duplicate command definition: {command.id}")
        self._commands[key] = command
        return command

    def get(self, group: str, name: str) -> Command:
        try:
            return self._commands[(group, name)]
        except KeyError:
            raise KeyError(f"no such command: {group} {name}") from None

    def commands(self, group: str | None = None) -> list[Command]:
        """All commands, in group order then name order — deterministic."""
        order = {name: i for i, name in enumerate(GROUP_NAMES)}
        result = [c for c in self._commands.values() if group is None or c.group == group]
        return sorted(result, key=lambda c: (order[c.group], c.name))

    def groups(self) -> list[tuple[str, str]]:
        return list(GROUPS)


class Context:
    """What a handler receives: parsed args, the reporter, the registry."""

    def __init__(self, command: Command, args, out, registry: Registry) -> None:
        self.command = command
        self.args = args
        self.out = out
        self.registry = registry


#: The entry-point group command providers register through. A toolset
#: distribution declares, in its pyproject:
#:
#:     [project.entry-points."gameright.commands"]
#:     look = "my_package.definitions.look:register"
#:
#: naming a callable that takes the registry and registers its commands.
ENTRY_POINT_GROUP = "gameright.commands"


def _provider_registrars() -> list:
    """Every discovered provider's ``register`` callable, in name order.

    Discovery is importlib.metadata over the *installed* distributions —
    whatever toolsets are installed are the surface. A provider whose
    module cannot be imported is a broken install, so its error
    propagates rather than silently shrinking the surface.
    """
    from importlib.metadata import entry_points

    providers = entry_points(group=ENTRY_POINT_GROUP)
    return [ep.load() for ep in sorted(providers, key=lambda ep: ep.name)]


def load_registry() -> Registry:
    """Build the registry: core's own definitions plus every provider.

    Core's own commands (``doc changelog``, ``prove deps``) register
    first; then each ``gameright.commands`` entry point registers its
    toolset's commands. Duplicate command ids across providers are a
    hard error (``Registry.register`` raises), so two toolsets can
    never silently shadow each other.
    """
    from . import definitions, mcpdecl

    registry = Registry()
    definitions.register(registry)
    for register in _provider_registrars():
        register(registry)
    # Declared MCP providers fold in last (issue #998).
    mcpdecl.fold_into(registry)
    return registry
