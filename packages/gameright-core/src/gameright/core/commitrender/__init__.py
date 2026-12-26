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
  same render dispatch the merge resolver and the verify
  read run; no second render implementation stands in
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
``--no-verify``) lands with its surfaces as they stood;
the catch for that is the verify-only read over every
surface (:func:`verify_generated`, ``gameright setup
verify``, issue #1307): each declared surface rendered
twice in a scratch worktree of the committed tree and the
committed files compared against the settled render, in
CI's generated-surfaces job and by hand alike. The read
authors nothing — the judged tree is never written, and
the scratch worktrees are removed in the act.

The read also takes a change set (``--diff``, issue
#1399): handed the pull request's diff, it renders only
the surfaces the change triggers — the hook's own
triggering discipline, the same declarations read the
same way — and names every surface it did not render as
not triggered, with the rule stated. A change can only
stale a surface whose declared inputs or outputs it
touches, so the scoped read judges everything the change
could have moved; the surfaces it skips stand exactly as
their last triggered verification left them, and the
unscoped read stands unchanged as the form a push, a
manual run, and any caller without a diff receives.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
from pathlib import Path

from . import __version__, contract, mergeregen
from .ciform import CoupledForm, detect_ci_form
from .cisetup import (
    ABSENT_DIGEST,
    BASELINE_RELS,
    COMMIT_EMAIL,
    COMMIT_NAME,
    RENDER_COMMANDS,
    render_invocation,
    render_toolset,
)
from .changelog import parse_diff
from .found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .mergeregen import GeneratedSurface, _pattern_matches, surface_generated

__all__ = [
    "commit_render_run",
    "hook_script",
    "hooks",
    "install_hook",
    "main",
    "verify",
    "verify_generated",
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
    merge resolver and the verify read share, through the
    installed registry (``cli.main``)."""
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
    board_captured: bool = False,
) -> tuple[int, str]:
    """One surface's render over the tree: (exit code,
    output). The roadmap and baselines surfaces take their
    own forms (the board snapshot; the landing derivation's
    ref), in their own argv forms; every other surface
    dispatches through the merge resolver's per-surface
    render — the standing dispatch, restated for one
    surface at a time."""
    if key == "roadmap":
        argv = ["doc", "roadmap", "render", "--root", str(root)]
        if board_snapshot is not None:
            if board_pass == 2 or board_captured:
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
            "--render",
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
            f"{claims_ref or 'HEAD'} --render"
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
    # The staging set is the surfaces this act owns, never
    # the tree's ignored derived outputs (issue #1800): a
    # derived output standing unversioned under issue
    # #1747's settled form is not named into the add,
    # because git refuses an add that names an ignored
    # path, and the refusal would fail a commit whose
    # regeneration stands.
    ignored = _ignored_paths(top, candidates)
    addable = [
        rel
        for rel in candidates
        if rel not in ignored
        and ((top / rel).is_file() or rel in index_paths)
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


def _triggered_surfaces(
    top: Path, declared: dict[str, GeneratedSurface], changed: list[str]
) -> list[str]:
    """The surfaces a change set triggers, by the hook's
    own discipline (issue #1399): a surface stands
    triggered when a changed path stands in its declared
    inputs or outputs — the baselines surface by its own
    rule, as in :func:`commit_render_run`. The verify
    read's scoping reads the declarations exactly as the
    commit-time act does, so the two never disagree about
    what a change touches."""
    triggered: list[str] = []
    for key, surface in declared.items():
        if key == "baselines":
            if _baselines_triggered(top, changed):
                triggered.append(key)
        elif any(_touches(surface, rel) for rel in changed):
            triggered.append(key)
    return triggered


def verify_generated(root: Path, changed: list[str] | None = None) -> Found:
    """The verify-only read over every generated surface
    (issue #1307): the committed files, checked against
    their sources, authoring nothing.

    With ``changed`` — a change set's paths, the scoped
    form (issue #1399) — the read renders only the
    surfaces the change triggers (:func:`_triggered_surfaces`)
    and names the rest as not triggered: a change can only
    stale a surface whose declared inputs or outputs it
    touches, so what the scoped read skips stands exactly
    as its last triggered verification left it. Without a
    change set the read stands as it always has, over
    every declared surface.

    For each surface the merge driver declares — the
    hook's own set, read through
    :func:`mergeregen.surface_generated` — the read stands
    a scratch worktree of the committed tree (HEAD), one
    per surface so each surface is judged against the
    judged tree alone and never against another surface's
    fresh render, renders the surface twice through the
    hook's own dispatch (the two passes standing on one
    board snapshot, the #1257 discipline), and compares
    the committed files against the settled render. The
    judged tree is never written; each scratch worktree is
    removed in the act.

    Each surface is judged in its own adjudicated form —
    the per-surface catches' forms, carried into the one
    read. A tree-input surface (the registry, the code
    map, the baselines, the workflows, the showcase)
    standing behind its render fails the read, naming the
    surface and its stale paths; a declared output that
    does not stand in the judged tree at all is judged as
    a materialization, not a staleness (issue #1747): the
    unversioned instances — a baseline's folded JSON, the
    MCP catalogue, the rendered site — carry no committed
    copy to keep fresh, so the render's settle is their
    whole judgement, and the read names them materialized.
    A render that does not settle fails likewise, as a
    render defect; a render
    that refuses (the baselines derivation's beyond-claim
    refusal among them) fails with the refusal's own
    words — except the baselines derivation under a
    stood-down gate (issue #1943), whose render form
    reports the growth as a measurement and stands the
    surface as committed. The roadmap's render takes the live board, an
    input outside the tree: standing behind the board
    this read rendered against is a regeneration note,
    never a failure — ``doc roadmap check``'s standing
    discipline — and a roadmap render that cannot
    complete (the board unreadable) leaves the surface
    named unverified, the check's degrade in the same
    form. In a coupled tree, a surface whose render an
    unconsumed toolset registers is not verified and is
    named (issue #826, the auto-render's rule carried to
    the read): the coupled install does not carry its
    command, so the read would judge the install, not
    the tree.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to verify the generated surfaces of")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no committed state for the read to "
                "judge. Nothing was verified."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    code, _out, _err = _git(top, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return Found(
            lines=[
                "This tree has no committed state (HEAD does "
                "not resolve), so there are no committed files "
                "for the read to judge. Nothing was verified."
            ],
            status="FAIL",
            fields={"error": "no-committed-state"},
        )
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was verified:"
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
                "render, so there is nothing to verify."
            ],
            status="PASS",
            fields={"verified": 0, "surfaces": "", "stale": ""},
        )

    # The coupled form's earning rule stands at the read
    # too (issue #826): a CLI render dispatches through
    # the installed registry, so a render whose command an
    # unconsumed toolset registers cannot run in the
    # coupled install — it is named not verified, never
    # failed on as though the tree were broken.
    form, _form_guards, _form_problems = detect_ci_form(top)
    skipped: list[str] = []
    if isinstance(form, CoupledForm):
        kept: dict[str, GeneratedSurface] = {}
        for key, surface in declared.items():
            if (
                key in RENDER_COMMANDS
                and render_toolset(key) not in form.packages
            ):
                skipped.append(key)
            else:
                kept[key] = surface
        declared = kept

    # The scoped form (issue #1399): handed a change set,
    # the read renders only the surfaces the change
    # triggers and names the rest as not triggered — a
    # surface the change cannot have staled stands as its
    # last triggered verification left it, and the read
    # says so rather than passing over it in silence.
    untriggered: list[str] = []
    if changed is not None:
        triggered = _triggered_surfaces(top, declared, changed)
        untriggered = [key for key in declared if key not in triggered]
        declared = {key: declared[key] for key in triggered}

    board_dir = tempfile.TemporaryDirectory(prefix="gameright-verify-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in declared else None
    )
    report: list[str] = []
    stale: dict[str, list[str]] = {}
    try:
        for key, surface in declared.items():
            scratch_dir = tempfile.TemporaryDirectory(prefix="gameright-verify-")
            scratch = Path(scratch_dir.name) / "tree"
            code, _out, err = _git(
                top, "worktree", "add", "--detach", str(scratch), "HEAD",
                timeout=300,
            )
            if code != 0:
                scratch_dir.cleanup()
                return Found(
                    lines=[
                        "git could not stand a scratch worktree "
                        f"of HEAD, so the {key} surface was not "
                        f"verified: {err.strip()}",
                        "Nothing was verified and nothing was written.",
                    ],
                    status="FAIL",
                    fields={"error": "worktree-failed", "surface": key},
                )
            try:
                standing = mergeregen._surface_digests(scratch, surface)
                digests: list[dict[str, str]] = []
                failed_output: str | None = None
                for board_pass in (1, 2):
                    code, output = _render_surface(
                        scratch,
                        key,
                        board_snapshot=board_snapshot,
                        board_pass=board_pass,
                        claims_ref=None,
                    )
                    if code != 0:
                        failed_output = output
                        break
                    digests.append(mergeregen._surface_digests(scratch, surface))
            finally:
                _git(top, "worktree", "remove", "--force", str(scratch), timeout=300)
                scratch_dir.cleanup()
            if failed_output is not None:
                tail = [
                    line for line in failed_output.splitlines() if line.strip()
                ]
                if key == "roadmap":
                    report.append(
                        "unverified: the roadmap render did not "
                        "complete, so its committed copy stands "
                        "unjudged by this read. Its output ended:"
                    )
                    report += [f"  {line}" for line in tail[-5:]]
                    continue
                lines = [
                    f"`{_invocation(key, None)}` did not succeed, "
                    f"so the {key} surface cannot be verified. "
                    "Its output ended:"
                ]
                lines += [f"  {line}" for line in tail[-5:]]
                lines.append(
                    "Nothing was written to the judged tree; "
                    "the scratch worktree was removed."
                )
                return Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-failed",
                        "surface": key,
                        "surfaces": ",".join(declared),
                    },
                )
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines = [
                    f"The {key} surface's regeneration did not "
                    "settle: a second render pass over the tree "
                    "the first produced changed its files again:"
                ]
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then verify again. Nothing was written "
                    "to the judged tree."
                )
                return Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                        "surfaces": ",".join(declared),
                    },
                )
            moved = sorted(
                path
                for path in set(standing) | set(digests[0])
                if standing.get(path) != digests[0].get(path)
            )
            # The unversioned-instance judgement (issue
            # #1747): a declared output that does not stand
            # in the judged tree cannot be stale — there is
            # no committed copy to stand behind its render.
            # The render materializes it, and the settle
            # above is its whole judgement; only an output
            # that stands committed and differs from its
            # settled render is stale.
            materialized = [
                path
                for path in moved
                if standing.get(path) in (None, ABSENT_DIGEST)
            ]
            changed = [
                path
                for path in moved
                if standing.get(path) not in (None, ABSENT_DIGEST)
            ]
            if not moved:
                report.append(
                    f"fresh: the {key} surface — every committed "
                    "file matches its settled render."
                )
            elif key == "roadmap":
                report.append(
                    "note: the roadmap's committed render stands "
                    "behind the board this read rendered against "
                    "— a regeneration note, not a failure (the "
                    "roadmap check's standing discipline): the "
                    "next roadmap render refreshes it:"
                )
                report += [f"  behind: {path}" for path in moved]
            else:
                if materialized:
                    report.append(
                        f"materialized: the {key} surface — "
                        "declared outputs stand unversioned in "
                        "the judged tree, and the settled render "
                        "materializes them:"
                    )
                    report += [
                        f"  materialized: {path}" for path in materialized
                    ]
                if changed:
                    stale[key] = changed
    finally:
        board_dir.cleanup()

    lines = list(report)
    for key in skipped:
        lines.append(
            f"not verified: the {key} surface — the tree's "
            f"coupling declaration does not consume "
            f"{render_toolset(key)}, the toolset that registers "
            f"`{render_invocation(key)}`, so the coupled install "
            "does not carry the command (issue #826). Its "
            "committed copy stands as it was."
        )
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the verified "
            "set (its retirement is graded on issue #1231) and "
            "was not rendered."
        )
    for key in untriggered:
        lines.append(
            f"not triggered: the {key} surface — this change "
            "touches none of its declared inputs or outputs, "
            "so the scoped read did not render it (issue "
            "#1399); its committed copy stands as its last "
            "triggered verification left it."
        )
    verified = [key for key in declared if key not in stale]
    if stale:
        for key, paths in stale.items():
            lines.append(
                f"stale: the {key} surface — its committed "
                "files stand behind their render:"
            )
            lines += [f"  stale: {path}" for path in paths]
        lines.append(
            "CI authors nothing: regenerate at commit time "
            "(the pre-commit hook, `gameright setup hooks`) or "
            "run each surface's render and commit the result, "
            "then verify again. Nothing was written to the "
            "judged tree."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "error": "surfaces-stale",
                "surfaces": ",".join(verified),
                "stale": ",".join(stale),
                "files": ",".join(
                    path for paths in stale.values() for path in paths
                ),
                "untriggered": ",".join(untriggered),
            },
        )
    if changed is not None:
        lines.append(
            "Every generated surface this change touches has "
            "its committed files matching its settled render; "
            "the surfaces it does not touch stand named above "
            "as not triggered, unverified by this read by "
            "rule. Nothing was written to the judged tree; "
            "the scratch worktrees were removed."
        )
    else:
        lines.append(
            "Every declared generated surface's committed files "
            "match their settled render. Nothing was written to "
            "the judged tree; the scratch worktrees were removed."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "verified": len(verified),
            "surfaces": ",".join(verified),
            "stale": "",
            "untriggered": ",".join(untriggered),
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


def _diff_paths(diff: str) -> tuple[list[str], Found | None]:
    """The change set a ``--diff`` file names: (paths,
    problem). The file holds ``git diff --name-status``
    output — the dialect the changelog check consumes,
    parsed by its parser, so a rename names both its
    paths. A file that cannot be read, or one that names
    no path, is a refusal in plain words, never a scoped
    read over nothing: a scoped verification that judged
    no surface because its diff was empty would pass in
    silence (issue #1399)."""
    try:
        text = Path(diff).read_text(encoding="utf-8-sig")
    except OSError as exc:
        return [], Found(
            lines=[
                f"The diff file {diff} could not be read "
                f"({exc}), so no change set stands for the "
                "scoped read to judge against. Nothing was "
                "verified."
            ],
            status="FAIL",
            fields={"error": "diff-unreadable", "diff": diff},
        )
    paths = sorted({path for _status, path in parse_diff(text)})
    if not paths:
        return [], Found(
            lines=[
                f"The diff file {diff} names no changed "
                "path, so a scoped read over it would judge "
                "nothing and pass in silence. Nothing was "
                "verified: name the change set the read "
                "scopes to, or run the unscoped read."
            ],
            status="FAIL",
            fields={"error": "diff-names-nothing", "diff": diff},
        )
    return paths, None


def verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup verify``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The generated-surface verification",
        "the verify-only read over the committed tree — "
        "there is no committed state for it to judge",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    changed: list[str] | None = None
    diff = getattr(ctx.args, "diff", None) or None
    if diff is not None:
        changed, problem = _diff_paths(diff)
        if problem is not None:
            ctx.out.extend(problem.lines)
            return problem.status, dict(problem.fields)
    found = verify_generated(root, changed)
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
