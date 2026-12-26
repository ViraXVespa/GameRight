from __future__ import annotations
import fnmatch
from pathlib import Path
from typing import NamedTuple
from .. import generate
from ..cisetup import (
    BASELINE_RELS,
    RENDER_COMMANDS,
    SCRIPT_RENDER_COMMANDS,
    SWEEP_WORKFLOW_REL,
    WORKFLOW_REL,
    _file_digest,
    detect_surfaces,
    renderable_surfaces,
    run_tree_workflows,
)
from ..found import Found, _git, _missing_root, _root, code_roots, git_stand_down


DRIVER_NAME = "gameright-regen"


ATTRIBUTES_REL = ".gitattributes"


BLOCK_BEGIN = "# gameright-regen:begin"


BLOCK_END = "# gameright-regen:end"


BLOCK_HEADER = (
    "# Generated files: merge by regeneration, never as text.\n"
    "# This block is written by `gameright setup merge-driver\n"
    "# --install` and refreshed on every install; the driver\n"
    "# it names is wired per clone in git config, which is\n"
    "# not committed."
)


GENERATED_DIR_REL = "generated"


ROADMAP_DOC_REL = "ROADMAP.md"


ROADMAP_BADGE_REL = "roadmap-badge.json"


CODE_MAP_REL = "design/code-map.md"


ROADMAP_SOURCE_REL = "design/roadmap.yaml"


ROUTES_REL = "design/routes.yaml"


SHOWCASE_DIR_REL = "site"


SHOWCASE_SCRIPT_REL = "tools/showcase.py"


class GeneratedSurface(NamedTuple):
    """One renderable surface's generated-file declaration.

    ``paths`` are the concrete tree-relative outputs the
    resolver digests and stages; ``patterns`` are the
    .gitattributes patterns ``--install`` writes (the same set,
    in pattern form — a directory's outputs are one pattern);
    ``sources`` are the patterns the resolver refuses over
    while any of them stands conflicted (a prefix pattern ends
    in ``/``); ``tree_wide`` marks the baselines surface, whose
    derivation measures the whole merged tree, so any other
    standing conflict refuses it. ``gate_sources`` names the
    generate gate's pricing set where it differs from the
    conflict set (issue #1956): the baselines derivation's
    caution is tree-wide, but what it reads is its checks'
    sweep — the code roots, design/, docs/ and the skill
    docs, with the docs sweep's root-level markdown priced
    by the gate's own rule beside them — so the gate
    prices that set, and a change outside it (a
    regenerated catalog, a workflow) leaves the surface
    standing.
    """

    key: str
    paths: tuple[str, ...]
    patterns: tuple[str, ...]
    sources: tuple[str, ...]
    tree_wide: bool = False
    gate_sources: tuple[str, ...] | None = None


def _showcase_paths(root: Path) -> tuple[str, ...]:
    """Every file standing under the showcase site directory."""
    site = root / SHOWCASE_DIR_REL
    if not site.is_dir():
        return ()
    return tuple(
        sorted(
            path.relative_to(root).as_posix()
            for path in site.rglob("*")
            if path.is_file()
        )
    )


def surface_generated(root: Path) -> tuple[dict[str, GeneratedSurface], list[str]]:
    """The tree's generated-file declarations, by surface key.

    Read from the same declarations the commit-time hook
    reads — detect_surfaces plus the renderable set — so
    the set of files this machinery owns is the set the
    commit-time renders keep fresh, never a second registry
    kept by hand. Returns
    (the declarations, problems): a tree whose surfaces cannot
    be read declares nothing, and the problems say why in
    plain words.
    """
    surfaces, problems = detect_surfaces(root)
    if problems:
        return {}, problems
    declared: dict[str, GeneratedSurface] = {}
    for key in renderable_surfaces(surfaces):
        if key == "registry":
            paths = (
                f"{GENERATED_DIR_REL}/{generate.CATALOG_FILE}",
                f"{GENERATED_DIR_REL}/{generate.MCP_FILE}",
            )
            declared[key] = GeneratedSurface(key, paths, paths, ("packages/",))
        elif key == "roadmap":
            paths = (ROADMAP_DOC_REL, ROADMAP_BADGE_REL)
            declared[key] = GeneratedSurface(
                key, paths, paths, (ROADMAP_SOURCE_REL,)
            )
        elif key == "code-map":
            roots, _problem = code_roots(root)
            sources = tuple(f"{rel}/" for rel in roots) + (ROUTES_REL,)
            declared[key] = GeneratedSurface(
                key, (CODE_MAP_REL,), (CODE_MAP_REL,), sources
            )
        elif key == "baselines":
            roots, roots_problem = code_roots(root)
            if roots_problem:
                # The derivation's read set cannot be
                # named, so the gate prices the whole
                # tree, as the surface always stood.
                declared[key] = GeneratedSurface(
                    key, BASELINE_RELS, BASELINE_RELS, (), tree_wide=True
                )
            else:
                gate_sources = tuple(f"{rel}/" for rel in roots) + (
                    "design/",
                    "docs/",
                    ".grok/skills/",
                )
                declared[key] = GeneratedSurface(
                    key,
                    BASELINE_RELS,
                    BASELINE_RELS,
                    (),
                    tree_wide=True,
                    gate_sources=gate_sources,
                )
        elif key == "workflows":
            paths = (WORKFLOW_REL, SWEEP_WORKFLOW_REL)
            declared[key] = GeneratedSurface(
                key,
                paths,
                paths,
                (
                    "design/",
                    "coupling.toml",
                    "deps.toml",
                    "SETUP_NOTES.md",
                    ".github/pr-sweep.yml",
                ),
            )
        elif key == "showcase":
            declared[key] = GeneratedSurface(
                key,
                _showcase_paths(root),
                (f"{SHOWCASE_DIR_REL}/**",),
                (SHOWCASE_SCRIPT_REL, "packages/"),
            )
    return declared, []


def _pattern_matches(pattern: str, rel: str) -> bool:
    """One attribute/source pattern against a tree-relative
    path: a trailing ``/**`` or ``/`` is a directory prefix,
    anything else is a glob (an exact path is its own glob)."""
    if pattern.endswith("/**"):
        return rel.startswith(pattern[:-2])
    if pattern.endswith("/"):
        return rel.startswith(pattern)
    return fnmatch.fnmatchcase(rel, pattern)


def surface_for_path(
    declared: dict[str, GeneratedSurface], rel: str
) -> str | None:
    """The surface owning a tree-relative path, or None."""
    for key, surface in declared.items():
        if rel in surface.paths:
            return key
        if any(_pattern_matches(pattern, rel) for pattern in surface.patterns):
            return key
    return None


def conflicted_paths(root: Path) -> dict[str, tuple[int, ...]] | None:
    """The merge's standing conflicts: path -> the index
    stages standing for it (1 ancestor, 2 ours, 3 theirs).

    None when git cannot say — the caller degrades on that,
    never invents a conflict set.
    """
    code, out, _err = _git(root, "ls-files", "-u", "-z")
    if code != 0:
        return None
    conflicts: dict[str, list[int]] = {}
    for token in out.split("\0"):
        if not token.strip():
            continue
        meta, _, path = token.partition("\t")
        parts = meta.split()
        if len(parts) < 3 or not path:
            continue
        conflicts.setdefault(path, []).append(int(parts[2]))
    return {path: tuple(stages) for path, stages in conflicts.items()}


def _merge_head(root: Path) -> str | None:
    """The incoming ref of the merge in progress, or None."""
    code, out, _err = _git(root, "rev-parse", "--verify", "MERGE_HEAD")
    if code != 0:
        return None
    return out.strip() or None
