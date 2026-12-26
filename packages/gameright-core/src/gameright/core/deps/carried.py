"""Piece of the split module."""
from __future__ import annotations
from dataclasses import dataclass, replace
from pathlib import Path
from .manifests import CARRIED_OWNER, Dep, MANIFEST_NAME, parse_manifest


def _carried_source(
    ctx, sources: list[tuple[str, Path]]
) -> tuple[str, Path] | None:
    """The (owner, path) of the carried manifest of the tree the
    command runs in, or None when that tree declares none the
    aggregate does not already carry.

    The tree is the one ``--root`` names when it is given — the
    neighbouring prove commands' convention, resolved the way
    ``found._root`` resolves it — and otherwise the tree found by
    walking up from the working directory for the nearest
    ``deps.toml``: the same upward walk that finds core's own
    manifest, so the directory the command is run in (or the
    nearest ancestor carrying a declaration) is the tree whose
    declaration is judged. A ``--root`` that names no directory
    refuses in plain words — a named tree that is not there is a
    mistake to surface, not a declaration to skip silently.

    A candidate that resolves to a manifest already among
    ``sources`` — core's own manifest, when the command runs
    inside a gameright checkout, is the standing case — is not a
    second source: it is already judged, under its own owner.
    """
    arg = getattr(getattr(ctx, "args", None), "root", None)
    candidate: Path | None = None
    if arg:
        root = Path(str(arg)).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(
                f"--root names {root}, which is not a directory — "
                "name the tree whose carried deps.toml is to be judged"
            )
        if (root / MANIFEST_NAME).is_file():
            candidate = root / MANIFEST_NAME
    else:
        here = Path.cwd().resolve()
        for parent in (here, *here.parents):
            if (parent / MANIFEST_NAME).is_file():
                candidate = parent / MANIFEST_NAME
                break
    if candidate is None:
        return None
    resolved = candidate.resolve()
    for _owner, path in sources:
        if path.resolve() == resolved:
            return None
    return CARRIED_OWNER, candidate


def deps_sources(ctx) -> list[tuple[str, Path]]:
    """Every manifest source the ``prove deps`` command judges.

    The installed toolsets' aggregate (``manifest_sources``), plus
    the carried manifest of the tree the command runs in when it
    declares one the aggregate does not already carry
    (``_carried_source``). The carried manifest merges under the
    standing agreement rules, so a tree's stricter declaration of
    a shared dep (required where the toolsets call it optional)
    holds, and a structural disagreement refuses by name.
    """
    # Looked up on the facade, where tests patch these seams.
    from gameright.core import deps

    sources = deps.manifest_sources()
    carried = deps._carried_source(ctx, sources)
    if carried is not None:
        sources = [*sources, carried]
    return sources


#: The fields two declarations of one dep must agree on. They say how
#: the dep is found and judged, so a disagreement is two toolsets
#: meaning different things by one name — refused, never averaged.
_STRUCTURAL_FIELDS = (
    "kind", "find", "env", "home_glob", "version_args", "module",
    "min_version",
)


def _join_prose(texts) -> str:
    """Distinct prose texts, in declaration order, as one string."""
    seen: list[str] = []
    for text in texts:
        if text and text not in seen:
            seen.append(text)
    return " ".join(seen)


def merge_manifests(named: list[tuple[str, list[Dep]]]) -> list[Dep]:
    """Merge (owner, deps) manifests into the aggregate check universe.

    A dep declared by several toolsets (git, Godot) merges into one
    entry: the structural fields must agree across the declarations
    or the merge refuses in plain words; the merged dep is required
    when *any* declaring toolset requires it — scoping by install is
    not softening — and the prose fields join the distinct texts, so
    the report names every installed command that needs the dep.
    """
    by_name: dict[str, list[tuple[str, Dep]]] = {}
    for owner, deps in named:
        for dep in deps:
            by_name.setdefault(dep.name, []).append((owner, dep))
    merged: list[Dep] = []
    for name in sorted(by_name):
        declarations = by_name[name]
        first_owner, first = declarations[0]
        for owner, dep in declarations[1:]:
            for field_name in _STRUCTURAL_FIELDS:
                if getattr(dep, field_name) != getattr(first, field_name):
                    raise ValueError(
                        f"dep {name!r}: {owner} declares {field_name} as "
                        f"{getattr(dep, field_name)!r} but {first_owner} "
                        f"declares {getattr(first, field_name)!r} — the "
                        "toolsets' manifests disagree on how the dep is "
                        "found; align the declarations"
                    )
        merged.append(
            replace(
                first,
                required=any(dep.required for _, dep in declarations),
                needed_by=_join_prose(dep.needed_by for _, dep in declarations),
                get=_join_prose(dep.get for _, dep in declarations),
                owners=tuple(owner for owner, _ in declarations),
            )
        )
    return merged


def load_manifests(
    sources: list[tuple[str, Path]] | None = None,
) -> list[Dep]:
    """The aggregated manifest: every installed toolset's declarations.

    ``sources`` is the discovery seam (tests fixture it); by default
    the real discovery runs (``manifest_sources``). A manifest that
    cannot be read or does not parse fails the whole aggregate with
    the owning toolset and the path named — a broken declaration is
    reported, never silently dropped from the universe.
    """
    # Looked up on the facade, where tests patch these seams.
    from gameright.core import deps

    if sources is None:
        sources = deps.manifest_sources()
    named: list[tuple[str, list[Dep]]] = []
    for owner, path in sources:
        try:
            deps = parse_manifest(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"{owner}'s deps manifest ({path}): {exc}"
            ) from exc
        named.append((owner, deps))
    return merge_manifests(named)
