"""Generated files, regenerated at commit time: the pre-commit
hook `gameright setup hooks` installs, and the act the hook
runs (issue #1213).

The settled principle this build carries: generated files
regenerate at commit time and ride the same commit — no one
thinks about them, and no one thinks about committing them
either; CI checks that committed generated files match their
sources, and never authors. Until this build, the freshness
of the tree's generated surfaces was kept by the auto-render
workflow: a bot re-rendering on every push to the default
branch and committing back — a commit every checkout then has
to pull to stay synced, so the arrangement manufactured the
staleness it cured. The regeneration itself was never the
problem; its home was. This module moves the authoring to
the commit that causes it.

Two parts, one command (``gameright setup hooks``):

- **The install** (the default act) — writes the pre-commit
  hook into this clone's hooks directory, in the setup form
  the merge driver set: generated content, stamped with the
  version that wrote it, refreshed on every install, removed
  by ``--uninstall``, read for drift by ``--check``. A hook
  is the clone's own (git hooks are never committed), and an
  existing hook this tool did not write is never overwritten
  — the install refuses in plain words and names the file
  standing in the way. The hook itself is a shim: it names
  the interpreter that installed it and invokes this module
  (``python3 -m gameright.core.commitrender pre-commit``),
  the merge driver's command form.

- **The hook's act** (:func:`commit_render_run`) — runs
  inside ``git commit``, before the commit is made. It reads
  the surfaces the merge driver declares (the same
  declarations, from :func:`mergeregen.surface_generated`:
  the registry surfaces, the roadmap render, the code-map
  sync, the size baselines, the CI workflows, a carried
  showcase site) and regenerates the ones whose inputs this
  commit touches — a surface's inputs are its declared
  sources and its own outputs. The benchmark summaries stand
  outside the set: that component is graded for retirement
  on its own issue (#1231), and a record under that grade is
  not re-rendered here either. Each triggered surface
  renders twice and must settle — the double-render
  idempotence law the landing checks stand on — through the
  same render dispatch the auto-render and the merge
  resolver run; no second render implementation stands in
  this module. What the renders change is staged, so the
  regenerated files ride the commit being made. A commit
  touching no generated input passes on one read.

  The renders read the working tree, so the act refuses —
  the commit does not happen, in plain words — when a
  triggered surface's inputs or outputs carry changes
  standing outside the commit (unstaged or untracked):
  regenerating from them would bake uncommitted state into
  the commit's surfaces. The baselines derivation measures
  the whole tree, so when it stands triggered the refusal
  covers every change outside the commit. Commit or stash
  them first — the auto-render's own tree-dirty refusal,
  scoped to what the commit's renders would read.

  Two surfaces carry their own forms, as they do everywhere
  this machinery renders them. The roadmap render derives
  from the live board, so its two passes stand on one board:
  the first captures the board it read (the render's
  ``--board-records-out`` snapshot) and the second renders
  against it — the one-board discipline (issue #1257), in
  the auto-render's own form. The baselines render is the
  landing derivation: with a merge in progress it names
  MERGE_HEAD, the merge resolver's form; on an ordinary
  commit the incoming side is the commit being formed, which
  has no ref, so the act writes the staged tree as a commit
  object — an unreachable claims commit, never a branch —
  and names it, and the derivation reads the change's own
  recorded claims from the staged baseline files beside
  HEAD's standing file, judging the tree being committed
  against their union exactly as it judges a landing.
  Growth beyond every claim refuses the render, and so
  refuses the commit, in the derivation's own words: a
  raise still takes its recorded, deliberate act before the
  commit, never a silent banking by the hook. The shared
  baseline's declarations ride their own commits this way —
  the one append-target every parallel branch banked
  against becomes a file each commit re-derives for its own
  tree, and the merge driver's regeneration settles what
  two landings' derivations meet as a conflict.

What this module never does: it never commits, never
pushes, and never renders on a schedule or a push — the
commit in progress is the only trigger. A commit made
without the hook (never installed, or git's own
``--no-verify``) lands with its surfaces as they stood; the
catches for that stand where they stand today (the roadmap
check in the checks workflow, ``setup ci --check`` for the
workflows), and the one verify-only read over every surface
is the plan's next step, not this build's.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
from pathlib import Path

from . import __version__, contract, mergeregen
from .cisetup import (
    BASELINE_RELS,
    COMMIT_EMAIL,
    COMMIT_NAME,
    render_invocation,
)
from .found import Found, _git, _missing_root, _root, git_stand_down
from .mergeregen import GeneratedSurface, _pattern_matches, surface_generated

__all__ = [
    "commit_render_run",
    "hook_script",
    "hooks",
    "install_hook",
    "main",
]

HOOK_FILE = "pre-commit"
HOOK_MARKER = "gameright-hooks"
README_REL = "README.md"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

# The surfaces the commit-time set leaves out, with the
# reason standing in the open: the benchmark summaries are
# graded for retirement on their own issue (#1231) — a
# record under the Author's poison verdict does not get
# re-rendered, at commit time any more than at landing.
EXCLUDED_SURFACES = ("benchmark-summaries",)


def hook_script() -> str:
    """The pre-commit hook's text, as a fresh install writes
    it: a generated shim, stamped with the writing version,
    invoking this module through the interpreter that
    installed it (the merge driver's command form)."""
    return (
        "#!/bin/sh\n"
        f"# Generated by `gameright setup hooks` (gameright {__version__}):\n"
        "# the commit-time regeneration hook (issue #1213). It\n"
        "# regenerates the generated surfaces a commit touches\n"
        "# and stages what they change into the commit being\n"
        "# made. Refreshed on every install; read for drift by\n"
        "# `gameright setup hooks --check`, removed by\n"
        "# `gameright setup hooks --uninstall`.\n"
        f"# {HOOK_MARKER}:commit-render\n"
        f'exec "{sys.executable}" -m gameright.core.commitrender pre-commit\n'
    )


def _repo_root(root: Path) -> Path | None:
    """The tree root standing over `root`: the first directory
    at or above it carrying a .git, read from the filesystem."""
    here = root
    while True:
        if (here / ".git").exists():
            return here
        if here.parent == here:
            return None
        here = here.parent


def _git_dir(top: Path) -> tuple[Path, str]:
    """(the clone's common git directory, problem): read from
    the tree's own files — a worktree's .git file names its
    git dir, whose commondir file names the common one the
    hooks directory hangs off."""
    dot = top / ".git"
    if dot.is_dir():
        gitdir = dot
    elif dot.is_file():
        target = ""
        for line in dot.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("gitdir:"):
                target = line.split(":", 1)[1].strip()
                break
        if not target:
            return Path(), f"{dot} does not name a git directory"
        gitdir = Path(target)
        if not gitdir.is_absolute():
            gitdir = top / gitdir
    else:
        return Path(), f"no .git stands at {top}"
    commondir = gitdir / "commondir"
    if commondir.is_file():
        rel = commondir.read_text(encoding="utf-8", errors="replace").strip()
        if rel:
            named = Path(rel)
            gitdir = named if named.is_absolute() else gitdir / named
    return gitdir, ""


def _configured_hooks_path(gitdir: Path) -> Path | None:
    """The hooks directory the clone's own config names
    (core.hooksPath), read from the config file's bytes: an
    absolute or home-relative directory is honored; anything
    else falls back to the git directory's own hooks, which
    is where git reads when no configuration stands."""
    config = gitdir / "config"
    if not config.is_file():
        return None
    section = ""
    for raw in config.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("["):
            inner = line.strip("[]").strip()
            section = inner.split()[0].lower() if inner else ""
            continue
        if section == "core" and "=" in line:
            key, _, value = line.partition("=")
            if key.strip().lower() == "hookspath":
                named = Path(value.strip().strip('"')).expanduser()
                if named.is_absolute() and named.is_dir():
                    return named
    return None


def _hook_file(root: Path) -> tuple[Path, Path] | Found:
    """(the tree's top, its pre-commit hook's path), or the
    refusal. The resolution runs no git command: a guarded
    git — this house's VM wrapper is one — moves a hooks
    directory holding a real hook aside before git starts,
    so a resolver that shelled git first would exile the
    very hook a check came to read. The hooks directory is
    the configuration's where the clone names one, else the
    common git directory's own."""
    top = _repo_root(root)
    if top is None:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no clone here to hold a hook. "
                "Nothing was written."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    gitdir, problem = _git_dir(top)
    if problem:
        return Found(
            lines=[
                "The clone's git directory could not be read "
                f"({problem}), so there is nowhere to write "
                "the hook. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "hooks-dir-unreadable"},
        )
    hooks_dir = _configured_hooks_path(gitdir) or gitdir / "hooks"
    return top, hooks_dir / HOOK_FILE


def _exile_note(hook_path: Path) -> str:
    """The guarded-git note, when the evidence stands: a
    hooks.untrusted.* directory beside the git directory is
    this house's VM git wrapper's mark — it moves a hooks
    directory holding a real hook aside before git starts,
    so on this machine the hook stands as the install's
    record and fires where git reads hooks in the ordinary
    way (the wrapper preserves a caller-named hooks path as
    the caller's own choice)."""
    gitdir = hook_path.parent.parent
    if gitdir.exists() and any(gitdir.glob("hooks.untrusted.*")):
        return (
            "Note: a hooks.untrusted.* directory stands beside "
            "the git directory — this environment's git wrapper "
            "moves repository hooks aside before git starts, so "
            "here the hook stands as the install's record; it "
            "fires where git reads hooks in the ordinary way."
        )
    return ""


def _is_ours(path: Path) -> bool:
    """Whether a standing hook file is this tool's own: its
    generated marker stands in it."""
    try:
        return HOOK_MARKER in path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def install_hook(
    root: Path, *, uninstall: bool = False, check: bool = False
) -> Found:
    """Write (or unwire, or read) this clone's commit-time
    regeneration hook.

    The install writes the generated shim into the clone's
    hooks directory and makes it executable; re-running
    rewrites the same text. A hook this tool did not write
    is never overwritten or removed — the acts refuse in
    plain words and leave it exactly as it stands. The check
    writes nothing: it reads the installed hook against a
    fresh generation and names it current, missing, drifted
    or foreign.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to wire the commit-time hook in")
    resolved = _hook_file(root)
    if isinstance(resolved, Found):
        return resolved
    top, path = resolved
    fresh = hook_script()
    standing = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    ours = standing is not None and HOOK_MARKER in standing
    if check:
        if standing is None:
            lines = [
                "No pre-commit hook stands in this clone's "
                f"hooks directory ({path.parent}), so "
                "generated surfaces do not regenerate at "
                "commit time here. `gameright setup hooks` "
                "writes it."
            ]
            note = _exile_note(path)
            if note:
                lines.append(note)
            return Found(
                lines=lines,
                status="FAIL",
                fields={"error": "hook-missing", "installed": 0},
            )
        if not ours:
            return Found(
                lines=[
                    f"A pre-commit hook stands at {path} that "
                    "this tool did not write; it is left exactly "
                    "as it stands, and no commit-time hook is "
                    "installed over it."
                ],
                status="FAIL",
                fields={"error": "hook-foreign", "installed": 0},
            )
        if standing != fresh:
            return Found(
                lines=[
                    f"The pre-commit hook at {path} differs "
                    "from what this gameright would write — an "
                    "older version wrote it, or it was edited "
                    "after the install. `gameright setup hooks` "
                    "refreshes it."
                ],
                status="FAIL",
                fields={"error": "hook-drifted", "installed": 1},
            )
        lines = [
            "The installed pre-commit hook is what this "
            "gameright would write; no drift."
        ]
        note = _exile_note(path)
        if note:
            lines.append(note)
        return Found(
            lines=lines,
            status="PASS",
            fields={"installed": 1},
        )
    if uninstall:
        if standing is None:
            return Found(
                lines=[
                    "No pre-commit hook stands in this clone, "
                    "so there is nothing of this tool's to "
                    "remove."
                ],
                status="PASS",
                fields={"installed": 0},
            )
        if not ours:
            return Found(
                lines=[
                    f"A pre-commit hook stands at {path} that "
                    "this tool did not write; it is left exactly "
                    "as it stands."
                ],
                status="PASS",
                fields={"installed": 0},
            )
        path.unlink()
        return Found(
            lines=[
                "The commit-time regeneration hook is out of "
                "this clone's hooks directory; generated "
                "surfaces no longer regenerate at commit time "
                "here until it is installed afresh."
            ],
            status="PASS",
            fields={"installed": 0},
        )
    if standing is not None and not ours:
        return Found(
            lines=[
                f"A pre-commit hook already stands at {path} "
                "that this tool did not write, and it is never "
                "overwritten. Move it aside, or fold its act "
                "into a hook of your own that also runs "
                "`gameright setup hooks`' command, then run "
                "the install again. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "hook-foreign", "installed": 0},
        )
    declared, problems = surface_generated(top)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(fresh, encoding="utf-8")
    path.chmod(0o755)
    covered = sorted(key for key in declared if key not in EXCLUDED_SURFACES)
    lines = [
        f"The pre-commit hook stands at {path}: a commit in "
        "this clone regenerates the generated surfaces it "
        "touches and stages what they change into the commit "
        "being made. Its command:",
        f'  "{sys.executable}" -m gameright.core.commitrender pre-commit',
    ]
    if covered:
        lines.append(
            "The surfaces standing in this tree: " + ", ".join(covered) + "."
        )
    else:
        lines.append(
            "No generated surface stands in this tree today; "
            "the hook passes each commit in one read until one "
            "does."
        )
    if any(key in declared for key in EXCLUDED_SURFACES):
        lines.append(
            "The benchmark summaries stand outside the "
            "commit-time set: that component's retirement is "
            "graded on its own issue (#1231), and it is not "
            "re-rendered here."
        )
    note = _exile_note(path)
    if note:
        lines.append(note)
    return Found(
        lines=lines,
        status="PASS",
        fields={"installed": 1, "surfaces": ",".join(covered)},
    )


def _staged_paths(root: Path) -> list[str] | None:
    """The paths the commit being formed carries: the index
    against HEAD, or against the empty tree on a first
    commit. Rename/copy entries contribute both their paths.
    None when git cannot say."""
    code, _out, _err = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    base = "HEAD" if code == 0 else EMPTY_TREE
    code, out, _err = _git(
        root, "diff", "--cached", "--name-status", "-z", base
    )
    if code != 0:
        return None
    tokens = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if not status:
            continue
        if status[0] in "RC":
            if i + 1 < len(tokens):
                paths += [tokens[i], tokens[i + 1]]
            i += 2
        else:
            if i < len(tokens) and tokens[i]:
                paths.append(tokens[i])
            i += 1
    return paths


def _outside_paths(root: Path) -> tuple[list[str], list[str]] | None:
    """(unstaged, untracked): the changes standing outside
    the commit being formed. None when git cannot say."""
    code, out, _err = _git(root, "diff", "--name-only", "-z")
    if code != 0:
        return None
    unstaged = [token for token in out.split("\0") if token]
    code, out, _err = _git(
        root, "ls-files", "--others", "--exclude-standard", "-z"
    )
    if code != 0:
        return None
    untracked = [token for token in out.split("\0") if token]
    return unstaged, untracked


def _recorded_baseline_paths(root: Path) -> set[str]:
    """Every path a standing size baseline records: the
    entries the baselines derivation re-derives, read out of
    the baseline files themselves (best-effort — an
    unreadable file records nothing here, and the derivation
    itself will refuse on it in its own words)."""
    recorded: set[str] = set()

    def collect(node: object) -> None:
        if isinstance(node, dict):
            path = node.get("path")
            if isinstance(path, str):
                recorded.add(path)
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    for rel in BASELINE_RELS:
        file = root / rel
        if not file.is_file():
            continue
        try:
            collect(json.loads(file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return recorded


def _touches(surface: GeneratedSurface, rel: str) -> bool:
    """Whether a path stands in a surface's inputs or
    outputs: its declared paths, its patterns, or its
    sources."""
    if rel in surface.paths:
        return True
    return any(
        _pattern_matches(pattern, rel)
        for pattern in (*surface.patterns, *surface.sources)
    )


def _baselines_triggered(root: Path, staged: list[str]) -> bool:
    """Whether the commit touches the baselines surface's
    inputs: a baseline file itself, a path a standing
    baseline records, or the docs territory the docs-size
    components aggregate (docs/, design/)."""
    recorded = _recorded_baseline_paths(root)
    for rel in staged:
        if rel in BASELINE_RELS or rel in recorded:
            return True
        if rel.startswith(("docs/", "design/")):
            return True
    return False


def _run_cli(root: Path, argv: list[str], prefix: str) -> tuple[int, str]:
    """One CLI render over the tree: the dispatch the
    auto-render's runner and the merge resolver share,
    through the installed registry (``cli.main``)."""
    from . import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix=prefix) as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    return code, buffer.getvalue()


def _claims_ref(root: Path) -> tuple[str | None, str]:
    """The incoming ref the baselines derivation names for
    this commit: MERGE_HEAD while a merge stands in
    progress; otherwise a commit object written from the
    staged tree — the commit being formed, named so the
    derivation can read its recorded claims. The object is
    unreachable on purpose: it is a reading, never a branch.
    ("", a problem) when git cannot write it."""
    code, out, _err = _git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")
    if code == 0 and out.strip():
        return "MERGE_HEAD", ""
    code, _out, _err = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return "HEAD", ""
    code, tree, err = _git(root, "write-tree")
    if code != 0 or not tree.strip():
        return None, (
            "git could not write the staged tree, so the "
            f"baselines derivation has no incoming side to read: {err.strip()}"
        )
    code, sha, err = _git(
        root,
        "-c",
        f"user.name={COMMIT_NAME}",
        "-c",
        f"user.email={COMMIT_EMAIL}",
        "commit-tree",
        tree.strip(),
        "-p",
        "HEAD",
        "-m",
        "The commit being formed, named so the baselines "
        "derivation can read its claims (gameright setup hooks).",
    )
    if code != 0 or not sha.strip():
        return None, (
            "git could not name the commit being formed, so "
            "the baselines derivation has no incoming side to "
            f"read: {err.strip()}"
        )
    return sha.strip(), ""


def _render_surface(
    root: Path,
    key: str,
    *,
    board_snapshot: Path | None,
    board_pass: int,
    claims_ref: str | None,
) -> tuple[int, str]:
    """One surface's render over the tree: (exit code,
    output). The roadmap and baselines surfaces take their
    own forms (the board snapshot; the landing derivation's
    ref), in the auto-render's own argv; every other surface
    dispatches through the merge resolver's per-surface
    render, which is the auto-render's dispatch restated for
    one surface at a time."""
    if key == "roadmap":
        argv = ["doc", "roadmap", "render", "--root", str(root)]
        if board_snapshot is not None:
            if board_pass == 2:
                argv += ["--board-records", str(board_snapshot)]
            else:
                argv += ["--board-records-out", str(board_snapshot)]
        return _run_cli(root, argv, "gameright-commitrender-")
    if key == "baselines":
        argv = [
            "prove",
            "baselines",
            "--save",
            "--landing-with",
            claims_ref or "HEAD",
            "--root",
            str(root),
        ]
        return _run_cli(root, argv, "gameright-commitrender-")
    return mergeregen.run_surface_render(root, key)


def _invocation(key: str, claims_ref: str | None) -> str:
    """The render's name for the failure lines: the standing
    invocation, with the baselines derivation naming the ref
    it actually derived against."""
    if key == "baselines":
        return (
            "gameright prove baselines --save --landing-with "
            f"{claims_ref or 'HEAD'}"
        )
    return f"gameright {render_invocation(key)}"


def commit_render_run(root: Path) -> Found:
    """The pre-commit hook's act: regenerate the surfaces
    this commit touches and stage what the renders change
    into the commit being made.

    Refuses — and the commit does not happen — when the
    surfaces cannot be read, when a triggered surface's
    inputs or outputs carry changes standing outside the
    commit, when a render fails (the baselines derivation's
    refusal of beyond-claim growth among them), or when a
    regeneration does not settle. On success the regenerated
    files stand staged beside the author's own; the hook
    makes no commit of its own.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to regenerate at commit time")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no commit for the regeneration to "
                "ride. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered and the commit does not "
            "stand:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(
            lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"}
        )
    excluded = [key for key in EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    if not declared:
        return Found(
            lines=[
                "This tree carries no generated surface with a "
                "render, so there is nothing to regenerate at "
                "commit time."
            ],
            status="PASS",
            fields={"triggered": 0, "surfaces": "", "files": ""},
        )
    staged = _staged_paths(top)
    outside = _outside_paths(top)
    if staged is None or outside is None:
        return Found(
            lines=[
                "git could not report this tree's state, so "
                "the hook cannot promise the commit's surfaces "
                "are the ones its sources derive. Nothing was "
                "rendered and the commit does not stand."
            ],
            status="FAIL",
            fields={"error": "git-status-failed"},
        )
    unstaged, untracked = outside
    outside_all = unstaged + untracked
    triggered: list[str] = []
    for key, surface in declared.items():
        if key == "baselines":
            if _baselines_triggered(top, staged):
                triggered.append(key)
        elif any(_touches(surface, rel) for rel in staged):
            triggered.append(key)
    if not triggered:
        return Found(
            lines=[
                "No generated surface's inputs stand in this "
                "commit; nothing to regenerate."
            ],
            status="PASS",
            fields={"triggered": 0, "surfaces": "", "files": ""},
        )
    blockers: dict[str, list[str]] = {}
    for key in triggered:
        surface = declared[key]
        if surface.tree_wide:
            bad = sorted(outside_all)
        else:
            bad = sorted(
                rel for rel in outside_all if _touches(surface, rel)
            )
        if bad:
            blockers[key] = bad
    if blockers:
        lines = [
            "This commit touches generated surfaces whose "
            "renders read the working tree, and these changes "
            "stand outside the commit:"
        ]
        for key in triggered:
            for rel in blockers.get(key, []):
                lines.append(f"  outside: {rel} (the {key} surface reads it)")
        lines.append(
            "Regenerating now would bake uncommitted state "
            "into the commit's generated files. Commit or "
            "stash them first, then commit again."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "inputs-outside-the-commit", "surfaces": ",".join(triggered)},
        )
    claims_ref: str | None = None
    if "baselines" in triggered:
        claims_ref, problem = _claims_ref(top)
        if claims_ref is None:
            return Found(
                lines=[problem, "Nothing was rendered and the commit does not stand."],
                status="FAIL",
                fields={"error": "claims-unreadable", "surfaces": ",".join(triggered)},
            )
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-commitrender-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in triggered else None
    )
    try:
        for key in triggered:
            surface = declared[key]
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = _render_surface(
                    top,
                    key,
                    board_snapshot=board_snapshot,
                    board_pass=board_pass,
                    claims_ref=claims_ref,
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    lines = [
                        f"`{_invocation(key, claims_ref)}` did not "
                        "succeed, so the commit does not stand. "
                        "Its output ended:"
                    ]
                    lines += [f"  {line}" for line in tail[-5:]]
                    lines.append(
                        "Nothing was staged by the hook; the "
                        "working tree holds whatever the renders "
                        "wrote before the failure."
                    )
                    return Found(
                        lines=lines,
                        status="FAIL",
                        fields={
                            "error": "render-failed",
                            "surface": key,
                            "surfaces": ",".join(triggered),
                        },
                    )
                digests.append(mergeregen._surface_digests(top, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines = [
                    "The regeneration did not settle: a second "
                    f"render pass over the tree the first produced "
                    f"changed the {key} surface's files again, so "
                    "the commit does not stand:"
                ]
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then commit again."
                )
                return Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                    },
                )
    finally:
        board_dir.cleanup()
    candidates: list[str] = []
    for key in triggered:
        candidates += list(declared[key].paths)
        if key == "showcase":
            candidates += list(mergeregen._showcase_paths(top))
        if key == "roadmap":
            candidates.append(README_REL)
    candidates = sorted(set(candidates))
    index_paths = set(staged)
    addable = [
        rel
        for rel in candidates
        if (top / rel).is_file() or rel in index_paths
    ]
    if addable:
        code, _out, err = _git(top, "add", "--", *addable)
        if code != 0:
            return Found(
                lines=[
                    "The renders settled, but staging their "
                    f"output did not succeed: {err.strip()} "
                    "The regenerated files stand in the working "
                    "tree, unstaged; the commit does not stand."
                ],
                status="FAIL",
                fields={"error": "staging-failed", "surfaces": ",".join(triggered)},
            )
    after = _staged_paths(top)
    rode = sorted(set(after or []) - set(staged))
    lines = [
        "Regenerated at commit time: "
        + ", ".join(triggered)
        + ". The regenerated files ride this commit:"
    ]
    lines += [f"  rides this commit: {path}" for path in rode]
    if not rode:
        lines = [
            "Regenerated at commit time: "
            + ", ".join(triggered)
            + ". Every generated surface was already fresh; "
            "nothing further rides."
        ]
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the commit-time "
            "set (its retirement is graded on issue #1231) and "
            "was not rendered."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "triggered": len(triggered),
            "surfaces": ",".join(triggered),
            "files": ",".join(rode),
        },
    )


def hooks(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup hooks``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The commit-time generation hook",
        "the hook's install and its act — there is no git "
        "configuration to hold it and no commit for it to ride",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    modes = [
        bool(getattr(ctx.args, "uninstall", False)),
        bool(getattr(ctx.args, "check", False)),
    ]
    if sum(modes) > 1:
        found = Found(
            lines=[
                "The uninstall and check acts do not combine; "
                "name one, or none for the install."
            ],
            status="FAIL",
            fields={"error": "modes-combined"},
        )
    elif modes[0]:
        found = install_hook(root, uninstall=True)
    elif modes[1]:
        found = install_hook(root, check=True)
    else:
        found = install_hook(root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.commitrender``: the module
    as a script — the pre-commit invocation the installed
    hook's shim names. The act runs on the tree the working
    directory stands in, as git invokes it."""
    parser = argparse.ArgumentParser(
        prog="gameright.core.commitrender",
        description="The scripted half of `gameright setup hooks`.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser(
        "pre-commit",
        help="Regenerate the surfaces the commit being made "
        "touches and stage what they change into it (the "
        "installed hook's act).",
    )
    run.add_argument(
        "--root",
        default=None,
        help="Tree to act on (default: the git tree the "
        "working directory stands in).",
    )
    args = parser.parse_args(argv)

    def body(out: contract.Reporter) -> tuple[str, dict]:
        if args.root:
            top = Path(args.root)
        else:
            code, text, _err = _git(Path.cwd(), "rev-parse", "--show-toplevel")
            top = Path(text.strip()) if code == 0 and text.strip() else Path.cwd()
        found = commit_render_run(top)
        for line in found.lines:
            out.line(line)
        return found.status, dict(found.fields)

    return contract.run(body)


if __name__ == "__main__":
    sys.exit(main())
