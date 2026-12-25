"""diff-drift / diff-claim / diff-stale — the diff-semantic prove checks.

Issue #546: the demo's prove (WhatDwellsBelow-demo,
``tools/lib/checks/check_prove.py`` over ``prove_graph.py``)
judged the diff itself, beyond running checks, in three failure
classes — and only the class *names* migrated (issue #277, as
verdict vocabulary on the load-graph / contracts / catalogs
checks). These three checks are the detectors themselves,
generalized to any tree: each reads its evidence from the diff
and the tree — never from the change's prose about itself — and
reports findings under its own class:

    diff-drift  (class drift) the diff removed a nameable thing
                — a path, a function, an argparse flag, a JSON
                data key — that a surviving file still names.
    diff-claim  (class claim) a new comment or docstring line in
                a changed code file names a module this diff did
                not touch: the comment claims a relationship the
                change does not have.
    diff-stale  (class stale) a changed module's docstring or
                help text changed, and an untouched dependent
                that describes it repeats a token of the new
                prose: the dependent's description may now be
                stale, and the diff did not update it.

Generalized, not ported — the demo's detectors ride its own
project surface, and what is *that surface* stays behind: the
entry-table subcommand kind (the demo's tools declare COMMANDS
tables; a GameRight tree's command surface is its registry, and
the catalogs check already judges it), the GDScript node /
group / member kinds (scene-tree names, not a general tree's
vocabulary), and the signature kind (the demo itself carries it
as REVIEW — advisory, never a failure — so it is not a detector
here). What migrates is the three judgements and their evidence
shapes, in this package's idiom: plain functions over a tree,
selected by the prove umbrella like every other check, their
triggers and classes the ruleset's to tune (issue #277).

The scan scope is the tree's text files, minus the historical
record: files under a ``changelog`` or ``archives`` directory
are not scanned for surviving names — a changelog entry naming
a removed thing is the record doing its job, not drift (the
demo's skip list, generalized from its two paths to the shape).
The baselines' machinery record stands outside the judged
text by the same shape (issue #1873): files under a
``baseline-records`` directory are the ratchet's own record —
their raise reasons quote the tokens of the growth they bank,
by design — judged by the baselines judge's own currency,
never prose standing for a reader, so a token they quote is
not a dependent repeating it.
A drift hit the tree knows is deliberate — a test fixture that
must name the old form to reject it — is confessed per tree in
the ruleset: the diff-drift entry's ``allow`` list carries
``file|symbol`` pairs, and a hit on an allowed pair is not
reported (the demo's ``drift_allow`` in prove_rules.json, in
this tree's ruleset idiom).

A generated surface's declared output is never a removal
(issue #1747): a change set that untracks one — a baseline's
folded JSON, the MCP catalogue, the rendered site — changes
its form from committed copy to materialized instance, and
the tree goes on naming it because the machinery goes on
producing it. The generated-surfaces verify read judges
that form; this check judges removals, and a declared
output's untracking is not one. The exemption reads the
new tree's own declarations, and a tree whose surfaces
cannot be read keeps every removal judged, as before.

The diff read is the umbrella's own change set: the working
tree against HEAD by default, or the caller's range
(``A..B`` / ``A...B`` / a single rev against the working tree),
exactly as ``prove_diff`` resolves changed paths. Untracked
files count as pure additions. Each check re-reads the diff it
judges; the reads are git plumbing over the change set only,
and the survivor scan touches text files only.
"""
from __future__ import annotations

import ast
import functools
import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import Found, _git, _missing_root
from gameright.core.mergeregen import _pattern_matches, surface_generated


_TEXT_EXTS = (
    ".md", ".py", ".gd", ".json", ".yaml", ".yml", ".toml",
    ".txt", ".sh", ".cfg", ".html", ".tscn", ".tres", ".gdshader",
)
_SKIP_PARTS = ("changelog", "archives", "baseline-records")


def _in_scope(path: str) -> bool:
    """Whether a file is read for drift: a text file outside the
    history folders (changelog, archives) and the baseline
    records. The root CHANGELOG.md is history too, like the
    changelog/ folder, so it is out of scope."""
    if path == "CHANGELOG.md":
        return False
    return path.endswith(_TEXT_EXTS) and not any(
        part in _SKIP_PARTS for part in path.split("/")
    )


class _DiffProblem(Exception):
    """The change set could not be read; the message says why."""


@dataclass
class _Change:
    path: str
    status: str  # A M D R
    old: str = ""
    added: list = field(default_factory=list)    # [(new line no, text)]
    removed: list = field(default_factory=list)  # [(old line no, text)]


class _Diff:
    """One reading of a change set: its changes, and the old and
    new text of the files it touches, plus the new tree's file
    list and texts for the survivor scan. ``head`` None is the
    working tree; ``base`` is the rev the diff is taken against."""

    def __init__(self, root: Path, range_spec: str | None):
        self.root = root
        self.base, self.head = self._resolve(range_spec)
        self.changes = self._read_changes()
        self._old: dict[str, str | None] = {}
        self._new: dict[str, str | None] = {}
        self._files: list[str] | None = None
        if self.head is not None:
            self._preload(self.head, self._new)

    def _preload(self, rev: str, store: dict) -> None:
        """Read every in-scope file of a revision in one
        cat-file batch (the demo's preload): the survivor scan
        touches the whole tree, and a git-show per file would
        make a range run on a real tree take minutes. Working-
        tree texts need no preload — they read from disk."""
        import subprocess

        want = [p for p in self.files if _in_scope(p)]
        if not want:
            return
        data = "".join(f"{rev}:{p}\n" for p in want).encode()
        out = subprocess.run(
            ["git", "cat-file", "--batch"],
            cwd=self.root,
            input=data,
            capture_output=True,
        ).stdout
        i = 0
        for path in want:
            nl = out.index(b"\n", i)
            header = out[i:nl].split()
            if header[-1:] == [b"missing"]:
                store[path] = None
                i = nl + 1
                continue
            size = int(header[2])
            store[path] = out[nl + 1 : nl + 1 + size].decode(
                "utf-8", "replace"
            )
            i = nl + 1 + size + 1

    def _resolve(self, range_spec: str | None) -> tuple[str, str | None]:
        if not range_spec:
            return "HEAD", None
        if "..." in range_spec:
            left, right = range_spec.split("...", 1)
            code, out, _ = _git(self.root, "merge-base", left, right)
            return (out.strip() if code == 0 and out.strip() else left), right
        if ".." in range_spec:
            left, right = range_spec.split("..", 1)
            return left, right
        return range_spec, None

    def _args(self) -> list[str]:
        return [self.base, self.head] if self.head else [self.base]

    def _read_changes(self) -> list[_Change]:
        code, out, _ = _git(
            self.root, "diff", "--name-status", "-M", *self._args()
        )
        if code != 0:
            raise _DiffProblem(
                f"git could not read the change set against {self.base!r} "
                f"in {self.root}: the diff the detectors judge could "
                "not be taken."
            )
        by_path: dict[str, _Change] = {}
        for line in out.splitlines():
            parts = line.split("\t")
            status = parts[0][0]
            change = _Change(
                parts[-1], status, parts[1] if status == "R" else parts[-1]
            )
            by_path[change.path] = change
        code, out, _ = _git(self.root, "diff", "-U0", "-M", *self._args())
        if code != 0:
            raise _DiffProblem(
                f"git could not read the diff against {self.base!r} "
                f"in {self.root}: the diff the detectors judge could "
                "not be taken."
            )
        current: _Change | None = None
        new_no = old_no = 0
        for line in out.splitlines():
            if line.startswith("+++ "):
                current = by_path.get(line[6:]) if line[4:6] == "b/" else None
            elif line.startswith("@@"):
                match = re.match(r"@@ -(\d+)\S* \+(\d+)", line)
                if match:
                    old_no, new_no = int(match.group(1)), int(match.group(2))
            elif current is not None and line.startswith("+"):
                current.added.append((new_no, line[1:]))
                new_no += 1
            elif current is not None and line.startswith("-"):
                current.removed.append((old_no, line[1:]))
                old_no += 1
        if self.head is None:
            code, out, _ = _git(
                self.root, "ls-files", "--others", "--exclude-standard"
            )
            if code == 0:
                for path in out.splitlines():
                    if path and path not in by_path:
                        change = _Change(path, "A", path)
                        text = self._worktree_text(path)
                        if text is not None:
                            change.added = list(
                                enumerate(text.splitlines(), 1)
                            )
                        by_path[path] = change
        return sorted(by_path.values(), key=lambda c: c.path)

    def _worktree_text(self, path: str) -> str | None:
        target = self.root / path
        if not target.is_file():
            return None
        try:
            return target.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return None

    def _show(self, rev: str, path: str) -> str | None:
        try:
            code, out, _ = _git(self.root, "show", f"{rev}:{path}")
        except UnicodeDecodeError:
            # A blob that is not UTF-8 text (a font, an image)
            # has no nameable text content: the detectors judge
            # the change set on the text it does carry, so the
            # read stands down instead of raising (issue #830).
            return None
        return out if code == 0 else None

    def old_text(self, path: str) -> str | None:
        if path not in self._old:
            self._old[path] = self._show(self.base, path)
        return self._old[path]

    def new_text(self, path: str) -> str | None:
        if path not in self._new:
            if self.head is not None:
                self._new[path] = self._show(self.head, path)
            else:
                self._new[path] = self._worktree_text(path)
        return self._new[path]

    @property
    def files(self) -> list[str]:
        """The new tree's files (the survivors a name can live in)."""
        if self._files is None:
            if self.head is not None:
                code, out, _ = _git(
                    self.root, "ls-tree", "-r", "--name-only", self.head
                )
                self._files = (
                    [p for p in out.splitlines() if p] if code == 0 else []
                )
            else:
                code, out, _ = _git(
                    self.root,
                    "ls-files", "--cached", "--others", "--exclude-standard",
                )
                listed = out.splitlines() if code == 0 else []
                self._files = [
                    p for p in dict.fromkeys(listed)
                    if p and (self.root / p).is_file()
                ]
        return self._files

    @property
    def changed_paths(self) -> set[str]:
        return {c.path for c in self.changes} | {c.old for c in self.changes}


def _load_diff(root: Path, range_spec: str | None, check: str) -> _Diff | Found:
    """The change set for a check, or its plain-words refusal."""
    if not root.is_dir():
        return _missing_root(root, "a change set")
    code, _, _ = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                f"{check} reads the change set from git; pass --root "
                "with a repo checkout.",
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree", "findings": 0},
        )
    try:
        return _Diff(root, range_spec)
    except _DiffProblem as problem:
        return Found(
            lines=[str(problem)],
            status="FAIL",
            fields={"error": "diff-unreadable", "findings": 0},
        )


# --------------------------------------------------------------------------
# shared reads — dependents, prose, docstrings
# --------------------------------------------------------------------------


def _module_stems(diff: _Diff) -> dict[str, str]:
    """Module stem -> path for every .py file in the new tree."""
    out: dict[str, str] = {}
    for path in diff.files:
        if path.endswith(".py"):
            out.setdefault(Path(path).stem, path)
    return out


def _dependents(diff: _Diff, owner: str) -> set[str]:
    """Surviving files that name `owner`: by its path, by an
    import of its module, or — in a doc — by its ``stem.py`` or,
    for an underscore stem distinctive enough to be a name and
    not a word, the stem itself. The demo's reference graph,
    reduced to the namings a general tree makes."""
    stem = Path(owner).stem
    out: set[str] = set()
    for path in diff.files:
        if path == owner or not _in_scope(path):
            continue
        text = diff.new_text(path) or ""
        if not text:
            continue
        if owner in text or f"{stem}.py" in text:
            out.add(path)
        elif path.endswith(".py") and re.search(
            rf"^\s*(?:import\s+[\w.]*\b{re.escape(stem)}\b"
            rf"|from\s+[\w.]*\b{re.escape(stem)}\s+import\b)",
            text,
            re.M,
        ):
            out.add(path)
        elif (
            path.endswith(".md")
            and "_" in stem
            and re.search(rf"\b{re.escape(stem)}\b", text)
        ):
            out.add(path)
    return out


@functools.lru_cache(maxsize=64)
def _doc_spans(src: str) -> tuple:
    """(first, last) line spans of the docstrings in a .py source."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return ()
    out = []
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(getattr(first, "value", None), ast.Constant)
                and isinstance(first.value.value, str)
            ):
                out.append((first.lineno, first.end_lineno or first.lineno))
    return tuple(out)


def _is_prose(change_path: str, line_no: int, line: str, new_src: str) -> bool:
    """An added line is prose: a comment, or inside a docstring of
    the new file (the demo's test, ast spans and all)."""
    if line.strip().startswith("#"):
        return True
    if not change_path.endswith(".py"):
        return False
    return any(a <= line_no <= b for a, b in _doc_spans(new_src))


# --------------------------------------------------------------------------
# diff-drift — what the diff removed that a file still names
# --------------------------------------------------------------------------

_PY_DEF = re.compile(r"^\s*def\s+(\w+)\s*\(", re.M)
_GD_DEF = re.compile(r"^\s*(?:static\s+)?func\s+(\w+)\s*\(", re.M)
_FLAG = re.compile(r"add_argument\(\s*[\"'](--[\w-]+)")
_SKIP_DEFS = ("main", "selftest")
_GONE_LABELS = {
    "path": "removed path",
    "flag": "removed flag",
    "def": "removed function",
    "key": "removed data key",
}


def _resolves_beside(
    files: set[str], folders: set[str], mention_file: str, symbol: str
) -> bool:
    """Whether `symbol`, read as a path relative to the folder of
    `mention_file`, names a file or folder in the new tree. A
    relative link to a moved file is not a naming of the old path."""
    folder = posixpath.dirname(mention_file)
    target = posixpath.normpath(posixpath.join(folder, symbol))
    if target in (".", "..") or target.startswith("../"):
        return False
    return target in files or target.rstrip("/") in folders


def _folders(files: set[str]) -> set[str]:
    """Every folder of the new tree, from its file paths."""
    out: set[str] = set()
    for f in files:
        parts = f.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            out.add("/".join(parts[:i]))
    return out


@dataclass
class _Gone:
    what: str
    symbol: str
    owner: str
    ctx: tuple = ()  # flag: a hit line must also name one of these


def _json_keys(src: str) -> set[str]:
    try:
        data = json.loads(src)
    except ValueError:
        return set()
    out: set[str] = set()
    if isinstance(data, dict):
        for key, value in data.items():
            out.add(key)
            if isinstance(value, dict):
                out |= set(value)
    return {key for key in out if len(key) >= 4}


def _head_defs(diff: _Diff, rx: re.Pattern, ext: str) -> set[str]:
    """Function names the new tree still defines in any `ext`
    file: a def that moved is not removed."""
    out: set[str] = set()
    for path in diff.files:
        if path.endswith(ext) and _in_scope(path):
            out |= set(rx.findall(diff.new_text(path) or ""))
    return out


def _gones(diff: _Diff) -> list[_Gone]:
    """The nameable things the change set removed."""
    out: list[_Gone] = []
    head_defs: dict[str, set[str]] = {}
    basenames = {p.rsplit("/", 1)[-1] for p in diff.files}
    for change in diff.changes:
        old = diff.old_text(change.old) or ""
        new = "" if change.status == "D" else (diff.new_text(change.path) or "")
        if change.status in ("D", "R"):
            out.append(_Gone("path", change.old, change.path))
            base = change.old.rsplit("/", 1)[-1]
            if base not in basenames and len(base) >= 9:
                out.append(_Gone("path", base, change.path))
        if change.status == "D":
            continue
        if change.path.endswith(".py"):
            for flag in sorted(
                set(_FLAG.findall(old))
                - set(_FLAG.findall(new))
                - set(re.findall(r"--[\w-]+", new))
            ):
                out.append(
                    _Gone("flag", flag, change.path, (change.path, Path(change.path).stem))
                )
        for rx, ext in ((_PY_DEF, ".py"), (_GD_DEF, ".gd")):
            if change.path.endswith(ext):
                if ext not in head_defs:
                    head_defs[ext] = _head_defs(diff, rx, ext)
                removed = (
                    set(rx.findall(old)) - set(rx.findall(new)) - head_defs[ext]
                )
                for name in sorted(removed):
                    if (
                        len(name) >= 4
                        and not name.startswith("_")
                        and name not in _SKIP_DEFS
                    ):
                        out.append(_Gone("def", name, change.path))
        if change.path.endswith(".json"):
            for key in sorted(_json_keys(old) - _json_keys(new)):
                if f'"{key}"' not in new:
                    out.append(_Gone("key", key, change.path))
    return out


def _drift_hits(diff: _Diff, gone: _Gone, allow: set) -> list[str]:
    """The surviving namings of one removed thing, as finding lines."""
    owner, symbol = gone.owner, gone.symbol
    hits: list[str] = []

    def record(path: str, no: int, line: str) -> None:
        if f"{path}|{symbol}" in allow:
            return
        hits.append(
            f"DRIFT\t{_GONE_LABELS[gone.what]} {symbol} ({owner}) "
            f"still named at {path}:{no}: {line.strip()[:90]}"
        )

    if gone.what == "path":
        if symbol in diff.files:
            return []
        rx = re.compile(
            rf"(?<![\w.-])(?<![\w.-]/){re.escape(symbol)}(?![\w-])"
        )
        files = set(diff.files)
        folders = _folders(files)
        for path in diff.files:
            if path == owner or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and rx.search(line):
                    if _resolves_beside(files, folders, path, symbol):
                        continue
                    record(path, no, line)
    elif gone.what == "flag":
        for path in diff.files:
            if path == owner or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and any(ctx in line for ctx in gone.ctx):
                    record(path, no, line)
    elif gone.what == "def":
        call = re.compile(rf"(?<![\w])(?:[\w]+\.)?{re.escape(symbol)}\s*\(")
        tick = re.compile(rf"`(?:[\w.]+\.)?{re.escape(symbol)}\b")
        for path in sorted(_dependents(diff, owner)):
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and call.search(line):
                    record(path, no, line)
        for path in diff.files:
            if path == owner or not path.endswith(".md") or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and tick.search(line):
                    record(path, no, line)
    elif gone.what == "key":
        quoted = f'"{symbol}"'
        for path in sorted(_dependents(diff, owner)):
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if quoted in line:
                    record(path, no, line)
    return hits


def diff_drift(
    root: Path, *, range_spec: str | None = None, allow: tuple = ()
) -> Found:
    """Removed names a surviving file still names (class: drift).

    Judges the change set's removals — paths, functions,
    argparse flags, JSON data keys — against the new tree: a
    removal nothing names is a clean removal; a removal a
    surviving file goes on naming is drift, and each finding
    cites the naming site and its line. ``allow`` carries the
    ruleset's confessed ``file|symbol`` pairs, which are not
    reported. A change set that removed nothing nameable is a
    PASS that says so."""
    diff = _load_diff(root, range_spec, "diff-drift")
    if isinstance(diff, Found):
        return diff
    gones = _gones(diff)
    # The generated outputs' exemption (issue #1747, see the
    # module head): a removed path the new tree's declared
    # surfaces own — by declared path or by pattern — was
    # untracked, not removed, and its surviving namings are
    # the producing machinery's own vocabulary. A tree whose
    # surfaces cannot be read declares nothing, and every
    # removal stands judged as before.
    declared, surface_problems = surface_generated(root)
    if not surface_problems and declared:
        owned = [
            (surface.paths, surface.patterns) for surface in declared.values()
        ]

        def _is_generated(path: str) -> bool:
            return any(
                path in paths
                or any(_pattern_matches(pattern, path) for pattern in patterns)
                for paths, patterns in owned
            )

        gones = [
            gone
            for gone in gones
            if not (gone.what == "path" and _is_generated(gone.owner))
        ]
    allowed = set(allow)
    hits: list[str] = []
    for gone in gones:
        hits += _drift_hits(diff, gone, allowed)
    hits = sorted(dict.fromkeys(hits))
    lines = [
        f"diff-drift: {len(diff.changes)} changed path(s), "
        f"{len(gones)} removed name(s) judged"
    ]
    if hits:
        lines += hits
    else:
        lines.append("nothing the diff removed is still named in the tree")
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={
            "changed": len(diff.changes),
            "removed": len(gones),
            "findings": len(hits),
        },
    )


# --------------------------------------------------------------------------
# diff-claim — a new comment names a module the diff did not touch
# --------------------------------------------------------------------------

_CLAIM_TOKEN = re.compile(r"\b([a-z][a-z0-9]*_[a-z0-9_]+)\b(?!\.(?!py\b)\w)")


def diff_claim(root: Path, *, range_spec: str | None = None) -> Found:
    """New prose naming an untouched module (class: claim).

    A comment or docstring line this change set adds, in a code
    file, that names a module (a snake_case stem of a .py file
    in the tree) the diff did not touch claims a relationship
    the change does not have — the demo's CLAIM, with the module
    population generalized from its tools/ folder to the tree's
    .py files. Code lines are not prose and never claim; a
    module the same diff touched is the diff's own business and
    never claims either."""
    diff = _load_diff(root, range_spec, "diff-claim")
    if isinstance(diff, Found):
        return diff
    stems = _module_stems(diff)
    changed = diff.changed_paths
    hits: list[str] = []
    for change in diff.changes:
        if change.status == "D" or not change.path.endswith((".py", ".gd")):
            continue
        src = diff.new_text(change.path) or ""
        for no, line in change.added:
            if not _is_prose(change.path, no, line, src):
                continue
            for token in sorted(set(_CLAIM_TOKEN.findall(line))):
                target = stems.get(token)
                if target and target != change.path and target not in changed:
                    hits.append(
                        f"CLAIM\t{change.path}:{no} new comment names "
                        f"{token} ({target}), untouched here: check the "
                        f"claim: {line.strip()[:80]}"
                    )
    hits = sorted(dict.fromkeys(hits))
    lines = [f"diff-claim: {len(diff.changes)} changed path(s) judged"]
    if hits:
        lines += hits
    else:
        lines.append("no new comment names a module this diff did not touch")
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={"changed": len(diff.changes), "findings": len(hits)},
    )


# --------------------------------------------------------------------------
# diff-stale — an untouched dependent repeats a changed docstring's token
# --------------------------------------------------------------------------

_STALE_TOKEN = re.compile(r"[A-Za-z][\w{}-]*_[\w{}-]+")


def _doc_changed(change: _Change, old_src: str, new_src: str) -> int:
    """New line number of the first changed docstring/help line
    when the change both removed and added prose; else 0 (the
    demo's test)."""
    if change.status != "M" or not change.path.endswith(".py"):
        return 0
    spans = _doc_spans(old_src)
    gone_prose = any(
        any(a <= no <= b for a, b in spans) or "help=" in text
        for no, text in change.removed
    )
    new_prose = [
        no
        for no, text in change.added
        if _is_prose(change.path, no, text, new_src) or "help=" in text
    ]
    return new_prose[0] if gone_prose and new_prose else 0


def _stale_lines(
    owner: str, prose: list, dep: str, text: str, skip: set
) -> list:
    """Lines of an untouched dependent that sit in a paragraph
    naming `owner` and repeat a distinctive token of the owner's
    changed prose (the demo's stale_lines, its token rule and
    paragraph rule intact)."""
    stem, dep_stem = Path(owner).stem, Path(dep).stem
    prose = [
        " ".join(re.findall(r"help=[\"']([^\"']*)[\"']", line))
        if "help=" in line
        else line
        for line in prose
    ]
    toks = {
        token
        for line in prose
        for token in _STALE_TOKEN.findall(line)
        if len(token) >= 6 and token not in skip | {stem, dep_stem}
    }
    if not toks:
        return []
    names = [owner, f"{stem}.py"] + ([stem] if "_" in stem else [])
    out, para = [], []
    for no, line in enumerate(text.splitlines() + [""], 1):
        if line.strip():
            para.append((no, line))
            continue
        if para and any(name in ln for _, ln in para for name in names):
            out += [
                (n, ln.strip())
                for n, ln in para
                if set(_STALE_TOKEN.findall(ln)) & toks
            ]
        para = []
    return out


def diff_stale(root: Path, *, range_spec: str | None = None) -> Found:
    """Untouched dependents repeating changed prose (class: stale).

    When a changed module's docstring or help text changes, the
    dependents that describe it but were not touched may go on
    repeating the old description's words against the new prose:
    a dependent line in a paragraph naming the module that
    repeats a distinctive token of the module's *new* prose is
    reported, so the diff's author can judge whether the
    dependent's sentence still stands. Dependents the same diff
    touched are its own business and are never reported."""
    diff = _load_diff(root, range_spec, "diff-stale")
    if isinstance(diff, Found):
        return diff
    stems = set(_module_stems(diff))
    changed = diff.changed_paths
    hits: list[str] = []
    for change in diff.changes:
        if change.status != "M" or not change.path.endswith(".py"):
            continue
        old = diff.old_text(change.old) or ""
        new = diff.new_text(change.path) or ""
        at = _doc_changed(change, old, new)
        if not at:
            continue
        prose = [
            text
            for no, text in change.added
            if _is_prose(change.path, no, text, new) or "help=" in text
        ]
        for dep in sorted(_dependents(diff, change.path) - changed):
            for no, line in _stale_lines(
                change.path, prose, dep, diff.new_text(dep) or "", stems
            ):
                hits.append(
                    f"STALE\t{change.path} docstring/help changed "
                    f"(line {at}); {dep}:{no} (untouched) repeats it: "
                    f"{line[:90]}"
                )
    hits = sorted(dict.fromkeys(hits))
    lines = [f"diff-stale: {len(diff.changes)} changed path(s) judged"]
    if hits:
        lines += hits
    else:
        lines.append(
            "no untouched dependent repeats a changed docstring's words"
        )
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={"changed": len(diff.changes), "findings": len(hits)},
    )
