"""Generated files, merged by regeneration: the merge driver
and the resolver that finishes what it stops (issue #840).

The house discipline on conflicted landings was manual for every
desk: take the landed side of a generated file whole, regenerate
it on the merged tree, never hand-merge the markers out.
DepthDriver's local merge trio was the placeholder for the
coupled form; this module is that form, with the trio's
hand-kept registry replaced by the surface declarations
the commit-time hook and the verify read read
(:mod:`gameright.core.cisetup`'s surface detection and
renderable set), so a surface that joins the commit-time
renders joins this machinery by the same act.

Three parts, one command (``gameright setup merge-driver``):

- **The driver proper** — a git merge driver, wired once per
  clone by ``--install``: ``.gitattributes`` routes each
  declared generated path to it (``merge=gameright-regen``),
  and the clone's git config names the command git runs
  (``python3 -m gameright.core.mergeregen %O %A %B %L %P``).
  Invoked mid-merge, the driver never merges and never
  regenerates: a merge is still being computed when a driver
  runs, so the tree holds pre-merge sources and anything
  regenerated there would bake one side in and call it the
  merge — worse than a conflict. It leaves the file exactly
  as it was, exits non-zero so the file stands conflicted,
  and says on stderr — which git passes through, so the words
  land where the person running the merge will see them —
  which surface owns the file and what to run once the merge
  has stopped.
- **The resolver** (the default act) — run in a tree where a
  merge has stopped on conflicts. Every conflicted file a
  surface owns is regenerated from the merged tree through
  the same render dispatch the commit-time hook runs, verified
  convergent (the render runs twice; the file must settle —
  the double-render idempotence law the landing checks), and
  staged. What it refuses, it refuses in plain words and
  leaves conflicted: a file one side deleted while the other
  changed it (whether the file should exist is a person's
  decision, not the generator's); a file whose surface's
  sources are themselves still conflicted (regenerating from
  a half-merged source would bake the conflict in); a
  generator that cannot run or whose render fails; a
  regeneration that does not converge. Files no surface owns
  are listed as the person's to resolve and never touched.
- **The declarations** — :func:`surface_generated` below: per
  renderable surface, the output paths it owns, the attribute
  patterns ``--install`` writes for them, and the source
  patterns the resolver watches. The baselines surface is
  derived under its own flow: the resolver renders it with
  ``--landing-with`` naming the merge's incoming ref
  (MERGE_HEAD), the incoming side a landing derivation takes.
"""
from __future__ import annotations

import fnmatch
import io
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

from . import generate
from .cisetup import (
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
from .found import Found, _git, _missing_root, _root, code_roots, git_stand_down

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


def run_surface_render(root: Path, key: str) -> tuple[int, str]:
    """One surface's render over the tree: (exit code, output).

    The standing render dispatch, restated for one surface
    at a time — the resolver renders the surface that
    owns the conflicted file, not the whole tree's set. The
    baselines surface is the one form of its own: its render
    is the landing derivation, and in a stopped merge the
    incoming ref it names is MERGE_HEAD; with no merge in
    progress the render refuses in its own words (the caller
    surfaces them), never a guessed ref.
    """
    if key == "registry":
        ok, lines = generate.run_tree_generate(root)
        return (0 if ok else 1), "\n".join(lines)
    if key == "workflows":
        ok, lines = run_tree_workflows(root)
        return (0 if ok else 1), "\n".join(lines)
    if key in SCRIPT_RENDER_COMMANDS:
        proc = subprocess.run(
            [
                sys.executable,
                str(root / SCRIPT_RENDER_COMMANDS[key]),
                "--root",
                str(root),
            ],
            capture_output=True,
            text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr
    argv = [*RENDER_COMMANDS[key]]
    if key == "baselines":
        merge_head = _merge_head(root)
        if merge_head is None:
            return 1, (
                "the baselines derivation names the incoming "
                "ref of a merge, and no merge is in progress in "
                "this tree (no MERGE_HEAD), so there is no "
                "incoming side to derive against"
            )
        argv = [
            "prove",
            "baselines",
            "--save",
            "--landing-with",
            merge_head,
            "--render",
        ]
    argv += ["--root", str(root)]
    from . import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix="gameright-mergeregen-") as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    return code, buffer.getvalue()


def _surface_digests(
    root: Path, surface: GeneratedSurface
) -> dict[str, str]:
    """The surface's standing outputs, digested — the
    convergence read: a render that settles leaves the second
    pass's digests equal to the first's."""
    paths = list(surface.paths)
    if surface.key == "showcase":
        paths = list(_showcase_paths(root))
    return {rel: _file_digest(root, rel) for rel in paths}


def _stageable_paths(root: Path, surface: GeneratedSurface) -> list[str]:
    """The surface's declared paths git can stage: a path
    standing in the tree, or standing in the index (a
    deletion the render owns, staged as its removal). A
    declared path absent from both — a surface file this
    tree never carried, as a baseline exists only where
    its check runs — has nothing to stage, and naming it
    in the add would fail the whole staging on its
    pathspec (issue #1567)."""
    code, out, _err = _git(root, "ls-files", "-z")
    indexed = set(out.split("\0")) if code == 0 else set()
    return [
        rel
        for rel in _surface_digests(root, surface)
        if (root / rel).exists() or rel in indexed
    ]


def _source_blockers(
    surface: GeneratedSurface,
    conflicts: dict[str, tuple[int, ...]],
    own: set[str],
) -> list[str]:
    """The standing conflicts that refuse this surface's
    regeneration: anything under its sources, or — for the
    tree-wide baselines derivation — anything at all outside
    the surface's own files."""
    blockers: list[str] = []
    for rel in sorted(conflicts):
        if rel in own:
            continue
        if surface.tree_wide or any(
            _pattern_matches(pattern, rel) for pattern in surface.sources
        ):
            blockers.append(rel)
    return blockers


def resolve_merges(root: Path) -> Found:
    """Regenerate every conflicted generated file from the
    merged tree and stage the results (the resolver's act).

    The refusals are the discipline, each named on the file it
    leaves conflicted: a delete against a change, a source
    still conflicted, a render that fails, a regeneration
    that does not settle. Nothing is staged for a refused
    file, and a file no surface owns is never touched.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to resolve generated files in")
    code, out, _err = _git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0 or out.strip() != "true":
        return Found(
            lines=[
                f"{root} is not a git working tree, so there is no "
                "merge in it for the resolver to finish. Nothing "
                "was regenerated or staged."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    conflicts = conflicted_paths(root)
    if conflicts is None:
        return Found(
            lines=[
                "git could not report this tree's conflicts, so "
                "the resolver cannot promise it regenerated the "
                "right files. Nothing was regenerated or staged."
            ],
            status="FAIL",
            fields={"error": "git-status-failed"},
        )
    if not conflicts:
        return Found(
            lines=[
                "No merge conflicts stand in this tree, so there "
                "is nothing to resolve by regeneration."
            ],
            status="PASS",
            fields={"resolved": 0, "refused": 0, "hand": 0},
        )
    declared, problems = surface_generated(root)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, so "
            "no conflict can be named generated or not:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was regenerated or staged.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable"},
        )

    by_surface: dict[str, list[str]] = {}
    hand: list[str] = []
    for rel in sorted(conflicts):
        key = surface_for_path(declared, rel)
        if key is None:
            hand.append(rel)
        else:
            by_surface.setdefault(key, []).append(rel)

    lines: list[str] = []
    resolved: list[str] = []
    refused: list[str] = []

    def refuse(rel: str, reason: str) -> None:
        refused.append(rel)
        lines.append(f"  refused: {rel} — {reason}")

    # The baselines derivation measures the whole merged tree,
    # so it resolves last, over whatever the other surfaces
    # and the person's own resolutions have settled.
    order = sorted(by_surface, key=lambda key: (key == "baselines", key))
    for key in order:
        surface = declared[key]
        files = by_surface[key]
        # A delete against a change refuses the whole surface:
        # its render rewrites every file it owns, so staging it
        # would silently resurrect the deleted file.
        deleted = [
            rel
            for rel in files
            if 1 in conflicts[rel]
            and (2 in conflicts[rel]) != (3 in conflicts[rel])
        ]
        if deleted:
            for rel in files:
                refuse(
                    rel,
                    "one side of the merge deleted a file of the "
                    f"{key} surface the other side changed "
                    f"({', '.join(deleted)}); whether those files "
                    "should exist is a person's decision, not the "
                    "generator's. Resolve the deletion by hand, "
                    "then run the resolver again.",
                )
            continue
        standing = conflicted_paths(root)
        if standing is None:
            for rel in files:
                refuse(rel, "git stopped reporting the tree's conflicts mid-resolution.")
            continue
        blockers = _source_blockers(surface, standing, set(files))
        if blockers:
            for rel in files:
                refuse(
                    rel,
                    "a source this surface renders from is itself "
                    f"still conflicted ({', '.join(blockers)}); "
                    "regenerating now would bake the half-merged "
                    "source in. Resolve the source by hand, then "
                    "run the resolver again.",
                )
            continue
        code, output = run_surface_render(root, key)
        if code != 0:
            tail = [line for line in output.splitlines() if line.strip()][-3:]
            for rel in files:
                refuse(
                    rel,
                    f"the {key} surface's render failed, so the "
                    "file cannot be regenerated: "
                    + ("; ".join(tail) if tail else "the render said nothing."),
                )
            continue
        first = _surface_digests(root, surface)
        code, output = run_surface_render(root, key)
        second = _surface_digests(root, surface)
        if code != 0 or first != second:
            moved = sorted(
                rel for rel in set(first) | set(second) if first.get(rel) != second.get(rel)
            )
            for rel in files:
                refuse(
                    rel,
                    "the regeneration did not converge — a second "
                    f"render moved {', '.join(moved) or 'the surface'} "
                    "again, so no output of it can be trusted as "
                    "the merged file. The conflict stands.",
                )
            continue
        stage_paths = _stageable_paths(root, surface)
        if stage_paths:
            code, _out, err = _git(root, "add", "-A", "--", *stage_paths)
        else:
            code, err = 0, ""
        if code != 0:
            for rel in files:
                refuse(rel, f"git would not stage the regenerated file: {err.strip()}")
            continue
        settled = conflicted_paths(root) or {}
        for rel in files:
            if rel in settled:
                refuse(rel, "the regenerated file was staged but the conflict stands in the index.")
            else:
                resolved.append(rel)
                lines.append(
                    f"  resolved: {rel} — regenerated from the "
                    f"merged tree (the {key} surface) and staged."
                )

    for rel in hand:
        lines.append(
            f"  by hand: {rel} — no generated surface owns it; "
            "the resolver never touches it."
        )
    fields = {
        "resolved": len(resolved),
        "refused": len(refused),
        "hand": len(hand),
        "resolved_files": ",".join(resolved),
        "refused_files": ",".join(refused),
        "hand_files": ",".join(hand),
    }
    if refused:
        lines.append(
            "The merge still stands stopped on the refused "
            "files above; each names what it waits on."
        )
        return Found(lines=lines, status="FAIL", fields=fields)
    if hand:
        lines.append(
            "Every generated conflict is resolved; the files "
            "listed by hand are the merge's remainder."
        )
        return Found(lines=lines, status="INFO", fields=fields)
    lines.append(
        "Every conflicted file was generated, and every one "
        "is resolved: the merge is ready to commit."
    )
    return Found(lines=lines, status="PASS", fields=fields)


def _attributes_block(declared: dict[str, GeneratedSurface]) -> str:
    """The .gitattributes block the install maintains: one
    line per declared pattern, surfaces in name order."""
    lines = [BLOCK_BEGIN, BLOCK_HEADER]
    for key in sorted(declared):
        for pattern in declared[key].patterns:
            lines.append(f"{pattern} merge={DRIVER_NAME}")
    lines.append(BLOCK_END)
    return "\n".join(lines) + "\n"


def _splice_block(existing: str | None, block: str | None) -> str:
    """A .gitattributes text with the driver's block replaced
    (or, when block is None, removed); every other line stands
    as it was."""
    if existing is None:
        return block or ""
    kept: list[str] = []
    lines = existing.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        if lines[i].rstrip("\n") == BLOCK_BEGIN:
            while i < len(lines) and lines[i].rstrip("\n") != BLOCK_END:
                i += 1
            i += 1  # the end marker itself
            continue
        kept.append(lines[i])
        i += 1
    text = "".join(kept)
    if block is None:
        return text
    if text and not text.endswith("\n"):
        text += "\n"
    if text:
        text += "\n"
    return text + block


def _driver_command() -> str:
    """The merge-driver command the clone's config records:
    this interpreter, this module, git's substitutions."""
    return f'"{sys.executable}" -m gameright.core.mergeregen %O %A %B %L %P'


def install_driver(root: Path, *, uninstall: bool = False) -> Found:
    """Wire (or unwire) this clone's generated-file merge
    driver: the .gitattributes block for the tree's declared
    generated paths, and the git config naming the driver.

    The attributes are committed state — they travel with the
    tree and name the driver every clone must wire; the config
    is the clone's own, written here once per clone and never
    committed. Re-running rewrites the same values.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to wire the merge driver in")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no clone here to wire the merge driver "
                "into. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    declared, problems = surface_generated(top)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    attributes = top / ATTRIBUTES_REL
    existing = (
        attributes.read_text(encoding="utf-8") if attributes.is_file() else None
    )
    if uninstall:
        text = _splice_block(existing, None)
        if existing is not None:
            if text.strip():
                attributes.write_text(text, encoding="utf-8")
            else:
                attributes.unlink()
        for key in (f"merge.{DRIVER_NAME}.driver", f"merge.{DRIVER_NAME}.name"):
            _git(top, "config", "--unset", key)
        return Found(
            lines=[
                "The merge driver's block is out of .gitattributes "
                "and its command is out of this clone's git "
                "config; generated files merge as text again "
                "until it is installed afresh."
            ],
            status="PASS",
            fields={"driver": DRIVER_NAME, "installed": 0},
        )
    if not declared:
        return Found(
            lines=[
                "This tree declares no generated surface with a "
                "render — no roadmap, registry, code map, "
                "baselines, workflows or showcase stand in it "
                "— so there is no generated "
                "file for a merge driver to own. Nothing was "
                "written."
            ],
            status="FAIL",
            fields={"error": "nothing-to-wire"},
        )
    block = _attributes_block(declared)
    attributes.write_text(_splice_block(existing, block), encoding="utf-8")
    for key, value in (
        (f"merge.{DRIVER_NAME}.name", "generated files: regenerate on the merged tree"),
        (f"merge.{DRIVER_NAME}.driver", _driver_command()),
    ):
        code, _out, err = _git(top, "config", key, value)
        if code != 0:
            return Found(
                lines=[
                    f"git config {key} failed: {err.strip()} The "
                    ".gitattributes block stands written; wire "
                    "the config by hand or run the install again."
                ],
                status="FAIL",
                fields={"error": "config-failed"},
            )
    patterns = sum(len(surface.patterns) for surface in declared.values())
    lines = [
        f".gitattributes now routes {patterns} generated "
        f"pattern(s) across {len(declared)} surface(s) "
        f"({', '.join(sorted(declared))}) to the {DRIVER_NAME} "
        "merge driver, and this clone's git config names its "
        "command:",
        f"  merge.{DRIVER_NAME}.driver = {_driver_command()}",
        "A merge that touches a routed file stops on it with "
        "the reason said out loud; "
        "`gameright setup merge-driver --resolve` then "
        "regenerates every conflicted generated file from the "
        "merged sources and stages it.",
    ]
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "driver": DRIVER_NAME,
            "installed": 1,
            "surfaces": ",".join(sorted(declared)),
            "patterns": patterns,
        },
    )


def list_generated(root: Path) -> Found:
    """Print the tree's declared generated paths and the
    surfaces owning them (the --list read)."""
    if not root.is_dir():
        return _missing_root(root, "a tree to list generated files for")
    declared, problems = surface_generated(root)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    if not declared:
        return Found(
            lines=["This tree declares no generated surface with a render."],
            status="INFO",
            fields={"surfaces": 0},
        )
    lines: list[str] = []
    for key in sorted(declared):
        surface = declared[key]
        for pattern in surface.patterns:
            lines.append(f"{pattern} — the {key} surface")
    return Found(
        lines=lines,
        status="PASS",
        fields={"surfaces": len(declared)},
    )


def drive(argv: list[str]) -> int:
    """The merge driver git invokes: ``%O %A %B %L %P``.

    Never merges, never regenerates (see the module
    docstring): the file stands conflicted and the finding
    stands on stderr, where git passes it through to the
    person running the merge. Exit 1 in every case — a file
    routed here that no surface declares is a stale routing,
    named as such, and it stands conflicted too.
    """
    path = argv[4] if len(argv) > 4 else "this file"
    root = Path.cwd()
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    declared: dict[str, GeneratedSurface] = {}
    if code == 0:
        root = Path(out.strip())
        declared, _problems = surface_generated(root)
    key = surface_for_path(declared, path) if declared else None
    if key is None:
        print(
            f"merge driver: {path} was routed to the {DRIVER_NAME} "
            "merge driver, but no generated surface in this tree "
            "declares it — the routing in .gitattributes is stale "
            "for this tree. The file stands conflicted; resolve "
            "it by hand, or refresh the routing with "
            "`gameright setup merge-driver --install`.",
            file=sys.stderr,
        )
        return 1
    print(
        f"merge driver: {path} is a generated file (the {key} "
        "surface) and will not be merged as text.",
        file=sys.stderr,
    )
    print(
        "Regenerating it now is not safe: the merge is still "
        "being computed, so the tree holds pre-merge sources "
        "and a regeneration would bake one side in.",
        file=sys.stderr,
    )
    print(
        "Let the merge stop, resolve any source conflicts by "
        "hand, then run:",
        file=sys.stderr,
    )
    print("    gameright setup merge-driver --resolve", file=sys.stderr)
    print(
        "which regenerates every conflicted generated file "
        "from the merged sources and stages it.",
        file=sys.stderr,
    )
    return 1


def merge_driver(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup merge-driver``."""
    root = _root(ctx)
    down = git_stand_down(
        root, "The merge driver",
        "the driver's install and its resolution of merges — "
        "there is no git configuration to hold it and no "
        "merge for it to resolve",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    modes = [
        bool(getattr(ctx.args, "install", False)),
        bool(getattr(ctx.args, "uninstall", False)),
        bool(getattr(ctx.args, "list", False)),
    ]
    if sum(modes) > 1:
        found = Found(
            lines=[
                "The install, uninstall and list acts do not "
                "combine; name one, or none for the resolver."
            ],
            status="FAIL",
            fields={"error": "modes-combined"},
        )
    elif modes[0]:
        found = install_driver(root)
    elif modes[1]:
        found = install_driver(root, uninstall=True)
    elif modes[2]:
        found = list_generated(root)
    else:
        found = resolve_merges(root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.mergeregen %O %A %B %L %P``:
    the merge-driver invocation git's config records. The
    arguments are git's own substitutions, taken as they come.
    """
    return drive(list(sys.argv[1:] if argv is None else argv))


if __name__ == "__main__":
    sys.exit(main())
