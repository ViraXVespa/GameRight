from __future__ import annotations
from dataclasses import dataclass, field
from .groups import GROUPS, GROUP_NAMES
from .posture import Entry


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
    """One command definition: the single source for every surface.

    The definition also carries the command's posture, declared
    once here (issue #2237; the vocabulary is registry.posture's):
    ``access`` is the MCP door's rule — ``"read"``, ``"write"``,
    or a predicate over the call's arguments; ``posture`` is the
    read-only posture's Entry for an acting command. Both default
    to undeclared, and undeclared counts as writing at every
    door. ``whole_body`` marks the whole-body serving form both
    dispatchers honour (issue #2126).
    """

    name: str
    group: str
    help: str
    handler: str  # "module:function", resolved at dispatch time
    args: tuple[Arg, ...] = field(default_factory=tuple)
    access: object = None  # "read" | "write" | predicate(arguments) -> bool
    posture: Entry | None = None
    whole_body: bool = False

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


def _guarded(name: str, registrar):
    """A provider registrar wrapped so a module its register
    walk cannot import refuses the composition in plain words
    (GR #2924): the missing module named, the provider named,
    the remedy stated — where a bare interpreter consuming
    the surface (an install, or a tree by path) meets the
    refusal as a sentence instead of a traceback out of the
    provider's own definition modules. The refusal still
    propagates: the surface never silently shrinks."""

    def register(registry):
        try:
            return registrar(registry)
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                f"provider {name}'s register walk cannot load "
                f"in this interpreter: no module named "
                f"{exc.name!r}. The interpreter consuming the "
                "surface carries the providers' load-time "
                "dependencies itself — install the missing "
                "module, or the declared dependencies "
                "(gameright prove deps judges them), and the "
                "composition stands whole."
            ) from exc

    return register


def _provider_registrars() -> list:
    """Every discovered provider's ``register`` callable, in name order.

    Discovery is importlib.metadata over the *installed* distributions —
    whatever toolsets are installed are the surface. A provider whose
    module cannot be imported is a broken install, so its error
    propagates rather than silently shrinking the surface.

    The coupled tree's providers stand behind the installed ones
    (GR #2924): where the running core stands in a coupled source
    tree, the tree's own declarations (registry.pathfind) name
    providers no installed entry point carries, and those load by
    path — a distribution standing in both forms registers once,
    from its install. No tree standing is the ordinary case, and
    the installed form stands alone.
    """
    from importlib.metadata import entry_points

    providers = sorted(
        entry_points(group=ENTRY_POINT_GROUP), key=lambda ep: ep.name
    )
    registrars = [_guarded(ep.name, ep.load()) for ep in providers]
    from . import pathfind

    tree = pathfind.coupled_tree()
    if tree is not None:
        carried = {ep.name for ep in providers}
        for entry in pathfind.tree_entry_points(tree):
            if entry.name not in carried:
                registrars.append(
                    _guarded(entry.name, pathfind.load_tree_registrar(entry))
                )
    return registrars


def module_registrars(package: str, *, prefix: str = "", skip: tuple = ()) -> list:
    """Every ``register`` callable a definitions package's modules
    expose, in module-name order.

    The definitions-chain composition (GR #2207's ledger, entry 7;
    built by GR #2460): a package's definitions entry composes its
    folder's modules at register time — every module exposing
    ``register(registry)`` is called, a module without one is
    skipped by that rule alone, and a landing that adds a module
    edits no other file. ``prefix`` narrows the member names
    (media's ``definitions_*`` siblings in its package root);
    ``skip`` names the composition module itself where it lives in
    the folder it composes. Sorting states the order, as it does
    for the providers above; duplicate command ids hard-error at
    register, so the composed set is judged whole.
    """
    import importlib
    import pkgutil

    pkg = importlib.import_module(package)
    found = []
    for info in pkgutil.iter_modules(pkg.__path__):
        if info.name in skip or not info.name.startswith(prefix):
            continue
        module = importlib.import_module(f".{info.name}", package)
        register = getattr(module, "register", None)
        if callable(register):
            found.append((info.name, register))
    return [register for _name, register in sorted(found)]


def load_registry() -> Registry:
    """Build the registry: core's own definitions plus every provider.

    Core's own commands (``doc changelog``, ``prove deps``) register
    first; then each ``gameright.commands`` entry point registers its
    toolset's commands. Duplicate command ids across providers are a
    hard error (``Registry.register`` raises), so two toolsets can
    never silently shadow each other.
    """
    from .. import definitions, mcpdecl

    registry = Registry()
    definitions.register(registry)
    # Looked up on the facade, where tests patch _provider_registrars.
    from gameright.core import registry as registry_facade

    for register in registry_facade._provider_registrars():
        register(registry)
    # Declared MCP providers fold in last (issue #998).
    mcpdecl.fold_into(registry)
    return registry
