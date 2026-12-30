"""Discovery: which installed toolsets declare an MCP provider.

The walk is the registry's own, as ``prove deps`` walks it
(issue #96's form): importlib.metadata over the
``gameright.commands`` entry-point group — whatever toolsets are
installed are the universe — and each provider module's package
is searched for the bundled ``data/mcp-providers.toml``, the
module's dotted prefixes longest first. A toolset bundling no
declaration declares no provider, and discovery is silent about
it: absence is the ordinary case, named only by the surfaces
that report declarations (``gameright doc mcp-providers list``).
"""
from __future__ import annotations

from pathlib import Path

from .mcpdecl import CORE_OWNER, DECLARATION_NAME, Provider, parse_declaration


def _anchor_declaration(module: str) -> Path | None:
    """The bundled declaration of the toolset a provider module
    belongs to, or None when that toolset bundles none."""
    from importlib.resources import files

    parts = module.split(".")
    for cut in range(len(parts), 0, -1):
        package = ".".join(parts[:cut])
        try:
            candidate = files(package) / "data" / DECLARATION_NAME
            if candidate.is_file():
                return Path(str(candidate))
        except (AttributeError, ImportError, TypeError, ValueError):
            # A module that cannot be anchored to a package
            # directory — a spec-less stub standing in for a
            # toolset, say — bundles no declaration; the walk
            # passes it by rather than failing the registry.
            continue
    return None


def declaration_sources() -> list[tuple[str, Path]]:
    """(owner, declaration path) for every installed toolset
    bundling one, core's own bundle first when it carries the
    file, then the providers' in owner order. Several entry
    points from one distribution resolve to the same file and
    are read once.

    The coupled tree's providers stand behind the installed
    ones (GR #2924): where the running core stands in a coupled
    source tree, a provider no installed entry point carries
    anchors its declaration by its module's place in the tree,
    owned by the distribution name its own pyproject declares.
    """
    from importlib.metadata import entry_points

    from .registry import ENTRY_POINT_GROUP
    from .registry import pathfind

    found: dict[str, tuple[str, Path]] = {}
    own = Path(__file__).resolve().parent / "data" / DECLARATION_NAME
    if own.is_file():
        found[str(own)] = (CORE_OWNER, own)
    installed = list(entry_points(group=ENTRY_POINT_GROUP))
    for ep in installed:
        path = _anchor_declaration(ep.module)
        if path is None:
            continue
        owner = ep.dist.name if ep.dist is not None else ep.name
        found.setdefault(str(path), (owner, path))
    tree = pathfind.coupled_tree()
    if tree is not None:
        carried = {ep.name for ep in installed}
        for entry in pathfind.tree_entry_points(tree):
            if entry.name in carried:
                continue
            path = pathfind.declaration_for(entry, DECLARATION_NAME)
            if path is not None:
                found.setdefault(str(path), (entry.dist, path))
    return [found[key] for key in sorted(found, key=lambda k: found[k][0])]


def load_declarations(
    sources: list[tuple[str, Path]] | None = None,
) -> list[Provider]:
    """Every declared provider, from the discovered declarations."""
    if sources is None:
        sources = declaration_sources()
    providers: list[Provider] = []
    for owner, path in sources:
        providers += parse_declaration(
            path.read_text(encoding="utf-8"), owner, path
        )
    return providers
