"""Shared lookup helpers: the ``Found`` result type and tree walking.

These began life inside ``wdbtools.look`` and were imported by every
other toolset module — the de-facto shared library. Step 4.0 of the
reorganization moves them here, into core, so no toolset ever imports
a sibling toolset for them: ``Found`` (the result every lookup-style
builder returns), the root/relative-path/walk helpers, the ``git``
and ``gh`` runners, and the routes.yaml subset parser (consumers on
both the generic and the Godot side of the toolsets). The
``gameright look`` builders themselves stay with the look toolset;
only the shared machinery moved.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple
from .doclayout import tree_path

# Directories no lookup ever descends into: VCS internals, generated or
# cached output, and run logs. The demo skipped its archives the same way.
PRUNE_DIRS = {
    ".git",
    ".godot",
    "__pycache__",
    "_cache",
    "_logs",
    "_out",
    ".archive_worktrees",
    "archives",
    "node_modules",
}

MAX_LINE_CHARS = 200


@dataclass
class Found:
    """One lookup's printable lines plus its result fields."""

    lines: list[str] = field(default_factory=list)
    status: str = "INFO"
    fields: dict = field(default_factory=dict)


def _clip(text: str, limit: int = MAX_LINE_CHARS) -> str:
    text = text.rstrip()
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


class RootRefusal(Exception):
    """No --root was given and no project tree could be found from the
    working directory: a plain-words refusal, raised before anything
    is read or written.

    The CLI and MCP dispatch catch it and turn it into a FAIL result.
    It exists because the alternative — inventing a root — is worse:
    the old default walked up from the code's own file and fell back
    to a counted parent, which for a pip-installed package is the
    venv's site-packages, so commands read (and ``init`` even wrote)
    a phantom tree there, and one check PASSed over it (issue #137,
    found by the #131 verification). generate.repo_root got the same
    treatment in the round-19 audit (F6); this is that fix applied
    to the shared resolver."""


def _tree_root_from(start: Path) -> Path | None:
    """The nearest ancestor of ``start`` (itself included) carrying a
    project marker, or None when no ancestor does.

    The markers are what makes a directory a project tree for these
    tools — the sets the house's resolvers already walked for, now
    walked from the working directory instead of from the code: a
    ``.git`` entry (the tree is a checkout), a ``design/`` folder
    (the design system's home — roadmap, code-map, routes and
    tunables all live under it), a ``project.godot`` file (a Godot
    project, with or without git), or the changelog layout
    (``CHANGELOG.md`` beside a ``changelog/`` folder — the marker
    pair changelog's own resolver used).

    The F6 pattern (generate.repo_root): a marker walk with NO
    fallback. No markers found means no tree — the caller refuses
    plainly rather than inventing a root."""
    for parent in (start, *start.parents):
        if (
            (parent / ".git").exists()
            or (parent / "design").is_dir()
            or (parent / "documentation" / "design").is_dir()
            or (parent / "project.godot").is_file()
            or (
                (parent / "CHANGELOG.md").is_file()
                and (parent / "changelog").is_dir()
            )
        ):
            return parent
    return None


def _tree_root_or_refuse(start: Path) -> Path:
    """_tree_root_from, refusing plainly when there is no tree."""
    root = _tree_root_from(start)
    if root is None:
        raise RootRefusal(
            "No project root found: no --root was given, and no "
            f"ancestor of the working directory ({start}) carries a "
            "project marker (a .git entry, a design/ folder, a "
            "project.godot file, or a CHANGELOG.md beside a "
            "changelog/ folder). Run the command from inside your "
            "project tree, or pass --root with the tree's path. "
            "Nothing was read or written."
        )
    return root


def _root(ctx) -> Path:
    arg = getattr(ctx.args, "root", None)
    if arg:
        # Resolved to an absolute path: consumers hand the root to
        # subprocesses as both cwd and a path argument (the Godot
        # gates' --path), or join it onto paths derived from it
        # (ship notes' site) — an unresolved relative root is applied
        # twice by the first shape and doubled by the second, so a
        # relative --root must behave identically to the same root
        # given absolutely, everywhere.
        return Path(str(arg)).expanduser().resolve()
    # Default: the project tree the working directory stands in,
    # found by the marker walk. The walk used to start from this
    # file instead — the checkout holding the code — and fall back
    # to a counted parent when no .git ancestor existed; for a
    # pip-installed package that invented the venv's site-packages
    # as the root (issue #137). Where the code lives no longer
    # matters; where the caller stands does.
    return _tree_root_or_refuse(Path.cwd().resolve())


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _walk(root: Path):
    """(dirpath, filenames) under root, pruned and deterministically sorted."""
    import os

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in PRUNE_DIRS)
        yield Path(dirpath), sorted(filenames)


def _missing_root(root: Path, what: str) -> Found:
    return Found(
        lines=[
            f"Root not found: {root} is not a directory.",
            f"Nothing was searched for {what}. Pass --root with the tree to look in.",
        ],
        status="INFO",
        fields={"root": str(root), "found": 0},
    )


def _fail(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="FAIL", fields=fields)


def _pass(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="PASS", fields=fields)


def _action_result(ctx, build, names, aliases=None) -> tuple[str, dict]:
    """The registry-adapter shape the action handlers share: pull
    the named options off the parsed args, run the builder on the
    caller's root, mirror its lines to the output, and answer its
    status with the action name ahead of its fields. ``aliases``
    maps an option name to the differently named arg it is read
    from (roadmap's ``group`` option is the CLI's --subgroup)."""
    args = ctx.args
    opts = {name: getattr(args, name, None) for name in names}
    for opt, arg in (aliases or {}).items():
        opts[opt] = getattr(args, arg, None)
    action = str(getattr(args, "action", "") or "")
    found = build(_root(ctx), action, opts)
    ctx.out.extend(found.lines)
    return found.status, {"action": action, **found.fields}


def _git(
    root: Path, *argv: str, timeout: int = 60
) -> tuple[int, str, str]:
    """Run one git command in ``root``: (exit code, stdout, stderr).

    The one git runner every GameRight module shares (issue #288 —
    the changelog, cisetup and status packet each carried a private
    copy with its own contract). It never raises: a spawn failure
    (no git on the path, a timeout) reads as exit code 1 with empty
    output, so callers degrade on the code instead of catching.
    Output is decoded with replacement (issue #832): a command
    whose output carries non-text bytes — a ``git show`` of a
    binary blob is the type case — must not escape this contract
    by raising UnicodeDecodeError inside the subprocess call.
    Callers that need to distinguish binary content from text
    read the bytes themselves and decode strictly.
    Callers whose copies measured with a shorter fuse pass
    ``timeout`` explicitly — the changelog's and the packet's
    read-only probes keep their 30 seconds that way.

    A tree whose scenario block states the source-control
    posture ``none`` (issue #944) refuses here, on the same
    degrade-on-the-code contract: git plumbing under that
    posture degrades exactly as it does on an unversioned tree.
    Git-purpose surfaces do not rely on this refusal — they
    stand down by name at their own surface (see
    ``git_stand_down`` below); this gate is the plumbing's
    line of defence, keyed on the called root's own block.
    """
    from . import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is None and posture.source_control == "none":
        return (
            1,
            "",
            "git does not run under this tree's source-control "
            "posture (none, recorded in SETUP_NOTES.md)",
        )
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *argv],
            capture_output=True, text=True, errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return 1, "", ""
    return proc.returncode, proc.stdout, proc.stderr


def _ignored_paths(root: Path, rels: Iterable[str]) -> set[str]:
    """The paths among ``rels`` the tree's ignore rules keep
    out of the index (issue #1800).

    Read through ``git check-ignore`` in its index-aware
    form: a tracked path is never reported, however its name
    matches a pattern — the ignore rules bind the untracked
    alone — so the set this returns is exactly the set a
    ``git add`` naming every path at once would refuse over:
    a derived output standing unversioned under issue #1747's
    settled form (the baselines' JSON fold, the registry's
    machine-read catalogue, the showcase site) is reported,
    and every tracked surface beside it is not. A read git
    cannot give degrades to the empty set on the runner's
    standing contract: the caller stages as it staged before
    this read existed, and a refusal there reports itself as
    it always has.
    """
    rels = sorted(set(rels))
    if not rels:
        return set()
    _code, out, _err = _git(root, "check-ignore", "--", *rels)
    return {line for line in out.splitlines() if line}


# ---------------------------------------------------------------------------
# the gh seam — one `gh` call's stdout, or None on any failure; callers
# degrade, never crash. The roadmap drift read's discipline, held in
# exactly one place (issue #288): the status packet used to mirror
# these three functions by hand.
# ---------------------------------------------------------------------------


def _gh_on_path() -> bool:
    return shutil.which("gh") is not None


def _gh(*args: str) -> str | None:
    """One `gh` call's stdout, or None when the call fails for any
    reason — readers degrade to a plain-words INFO, never a crash
    and never a stack trace. Output is decoded with replacement,
    on the same never-raises contract as ``_git`` (issue #832):
    non-text bytes in a response must not raise UnicodeDecodeError
    inside the subprocess call."""
    try:
        result = subprocess.run(
            ["gh", *args], capture_output=True, text=True,
            errors="replace", timeout=60,
        )
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def _gh_json(*args: str) -> object | None:
    out = _gh(*args)
    if out is None:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# the posture stand-downs (issue #944): a governed surface whose tree's
# scenario block stands its act down answers with a named non-verdict —
# a first line stating the posture and what it disables, fields carrying
# the posture — never a failure, a silent skip, or a fabricated local
# answer. Each helper returns the stand-down Found, or None when the
# surface may proceed. A block the reader cannot read past (a posture
# value outside its states) refuses with the problem's own words.
# ---------------------------------------------------------------------------


def _posture_refusal(problem: str) -> Found:
    return _fail([problem], posture_problem=True)


def github_stand_down(root: Path, what: str, disables: str) -> Found | None:
    """The stand-down for a surface that reads or writes
    GitHub, under the ``local-git`` and ``none`` postures.
    ``what`` names the surface; ``disables`` names, in plain
    words, the act that does not run."""
    from . import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if posture.source_control == "github":
        return None
    if posture.source_control == "local-git":
        line = (
            f"{what} stands down: this tree's source-control posture "
            f"is local-git — its board lives outside GitHub, so "
            f"{disables} does not run. Nothing was read from or "
            "written to a board."
        )
    else:
        line = (
            f"{what} stands down: this tree's source-control posture "
            f"is none — source control is off for this tree, so "
            f"{disables} does not run. Nothing was read from or "
            "written to a board."
        )
    return Found(
        lines=[line], status="INFO",
        fields={"posture": posture.source_control, "stood_down": True},
    )


def git_stand_down(root: Path, what: str, disables: str) -> Found | None:
    """The stand-down for a git-purpose surface under the
    ``none`` posture (under ``local-git`` and ``github``
    the surface works as it always has)."""
    from . import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if posture.source_control != "none":
        return None
    line = (
        f"{what} stands down: this tree's source-control posture "
        f"is none — source control is off for this tree, so "
        f"{disables} does not run. The act needs git; local "
        "surfaces that do not are unaffected."
    )
    return Found(
        lines=[line], status="INFO",
        fields={"posture": posture.source_control, "stood_down": True},
    )


def read_only_stand_down(root: Path, what: str, act: str) -> Found | None:
    """The stand-down for an acting surface under the
    tree's read-only posture: the act is a write, and the
    tree is read-only."""
    from . import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if not posture.read_only:
        return None
    line = (
        f"{what} stands down: this tree is read-only (the "
        f"scenario block records read_only: true), so {act} "
        "does not run. The surface's read form is unaffected; "
        "lift the setting in the block to act."
    )
    return Found(
        lines=[line], status="INFO",
        fields={"read_only": True, "stood_down": True},
    )


# --------------------------------------------------------------------------
# routes.yaml — the subset parser the route cards need
# --------------------------------------------------------------------------


# The escape sequences YAML defines for a double-quoted
# scalar (YAML 1.2 §5.7): the single-letter forms, beside
# the \x## / \u#### / \U######## code-point forms the
# decoder handles inline. A double-quoted scalar's text
# is its escapes decoded — a reader that strips only the
# outer quotes hands its consumers a string the author
# never wrote (issue #925: a prove case's run: declared
# with \" escapes reached the executor carrying literal
# backslashes, and the shell grammar mangled the argv).
_DOUBLE_QUOTED_ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    '"': '"',
    "/": "/",
    "\\": "\\",
    " ": " ",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}


def _double_quoted_text(inner: str) -> str:
    """A double-quoted scalar's inner text with its YAML
    escape sequences decoded. An escape the table does
    not name, or a code-point form whose digits are not
    hex, keeps its literal characters — the subset reader
    is lenient where YAML would refuse, and the text it
    returns is still the text that stands in the file,
    never a silent invention."""
    out: list[str] = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch != "\\" or i + 1 >= len(inner):
            out.append(ch)
            i += 1
            continue
        nxt = inner[i + 1]
        if nxt in ("x", "u", "U"):
            width = {"x": 2, "u": 4, "U": 8}[nxt]
            digits = inner[i + 2 : i + 2 + width]
            try:
                out.append(chr(int(digits, 16)))
            except ValueError:
                out.append(ch)
                i += 1
                continue
            i += 2 + width
            continue
        if nxt in _DOUBLE_QUOTED_ESCAPES:
            out.append(_DOUBLE_QUOTED_ESCAPES[nxt])
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _without_trailing_comment(text: str) -> str:
    """Drop a trailing `` #`` comment outside quotes (issue #1254).

    A ``#`` inside quotes stays, and so does a ``#`` with no space
    before it. The release marker stays on the source line as well."""
    quote = ""
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote == "'":
            if ch == "'" and i + 1 < n and text[i + 1] == "'":
                i += 2
                continue
            if ch == "'":
                quote = ""
        elif quote == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif i and ch == "#" and text[i - 1] == " ":
            return text[:i].rstrip()
        i += 1
    return text


def _yaml_scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        inner = raw[1:-1]
        return _double_quoted_text(inner) if raw[0] == '"' else inner
    return raw


def parse_routes(text: str) -> dict:
    """Parse the routes.yaml subset the cards need: nested string maps.

    routes.yaml is written in a regular block style (two-space indents,
    scalar values, ``{}`` / ``[]`` for empties, no anchors), so a small
    indentation parser covers it without a YAML dependency. Inline maps
    like ``{a: 1}`` are kept as their literal text — the cards never
    need their insides. List shapes (flow ``[a, b]`` and block ``- a``)
    parse to real lists, never to their literal text: a consumer that
    needs a mapping (see routes_jobs) can then see the shape and refuse
    it plainly, instead of iterating a string per character or dropping
    the entries in silence.
    """
    root_node: dict = {}
    # Stack entries are [indent, node, parent, key]: parent/key name the
    # slot node lives in, so a block list item can find its owner.
    stack: list[list] = [[-1, root_node, None, None]]
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        stripped = _without_trailing_comment(stripped)
        if stripped == "-" or stripped.startswith("- "):
            item = _yaml_scalar(stripped[1:])
            for entry in reversed(stack):
                if entry[0] >= indent or entry[2] is None:
                    continue
                node, parent, key = entry[1], entry[2], entry[3]
                if isinstance(node, dict) and not node:
                    node = parent[key] = []
                    entry[1] = node
                if isinstance(node, list):
                    node.append(item)
                break
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = _yaml_scalar(key)
        value = value.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if not isinstance(parent, dict):
            continue  # a key cannot hang on a list; mixed shapes keep the list
        if value in ("", "|", ">"):
            child: dict = {}
            parent[key] = child
            stack.append([indent, child, parent, key])
        elif value == "{}":
            parent[key] = {}
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            parent[key] = [_yaml_scalar(part) for part in inner.split(",")] if inner else []
        else:
            parent[key] = _yaml_scalar(value)
    return root_node


def _subset_scan_problem(
    text: str, noun: str, clip: Callable[[str], str], remedy: str = ""
) -> str:
    """The first line of subset text the parser cannot use, or ''.

    routes.yaml and prove_rules.yaml share this scan, so the two
    readers cannot drift. parse_routes skips lines it cannot use;
    this scan names that line. A ``|`` / ``>`` block's interior is
    literal and is skipped. ``noun`` names the file's kind, ``clip``
    shortens a line, and ``remedy`` appends to the no-'key:'-shape
    refusal when a reader passes one."""
    content = 0
    keys = 0
    block_indent: int | None = None
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if block_indent is not None:
            if indent > block_indent:
                continue
            block_indent = None
        stripped = _without_trailing_comment(raw.strip())
        if not stripped or stripped.startswith("#"):
            continue
        content += 1
        if stripped == "-" or stripped.startswith("- "):
            continue
        keys += 1
        _key, sep, value = stripped.partition(":")
        if not sep:
            problem = (
                f"line {number} is not a {noun} entry: "
                f"{clip(stripped)!r} has no 'key:' shape"
            )
            if remedy:
                problem += f"; {remedy}"
            return problem
        value = value.strip()
        if value in ("|", ">"):
            block_indent = indent
        elif value.startswith("[") and not value.endswith("]"):
            return f"line {number} opens a '[' list it never closes: {clip(stripped)!r}"
        elif value.startswith("{") and value != "{}" and not value.endswith("}"):
            return f"line {number} opens a '{{' map it never closes: {clip(stripped)!r}"
    if not content:
        return f"the file holds no {noun} entries (it is empty, or comments only)"
    if not keys:
        return f"the file holds no 'key:' entries (it is a list, not a {noun} mapping)"
    return ""


def _routes_problem(text: str) -> str:
    """The first line of routes text the subset parser cannot use, or ''.

    The shared subset scan (``_subset_scan_problem``) under routes'
    own noun and clipping."""
    return _subset_scan_problem(text, "routes", lambda line: _clip(line, 80))


def read_routes(path: Path) -> tuple[dict | None, str]:
    """(data, problem) for a routes.yaml file.

    data is the parsed routes mapping when the file read and parsed
    cleanly; otherwise data is None and problem names why, in plain
    words, so a consumer reports the unreadable file itself instead
    of an empty map. Callers handle the absent file themselves (that
    case is an honest "not carried", not a problem)."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"design/routes.yaml cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "design/routes.yaml is not readable UTF-8 text"
    problem = _routes_problem(text)
    if problem:
        return None, f"design/routes.yaml is not readable routes: {problem}"
    return parse_routes(text), ""


def _routes_data(root: Path) -> tuple[dict | None, str]:
    """(data, problem) for the tree's design/routes.yaml.

    (None, "") when the tree has no routes file: each consumer
    maps that to its own undeclared answer (a default, an empty
    list, a None section), so the mapping stays at the consumer.
    A present-but-broken file comes back as the problem
    read_routes names — reported by the consumer, never silently
    defaulted past."""
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not routes_path.exists():
        return None, ""
    return read_routes(routes_path)


def _content_line(raw: str) -> tuple[str, int] | None:
    """(stripped, indent) for one content line of subset-YAML text.

    None for a blank or comment line — the lines every subset
    reader skips. indent counts leading spaces. The one home for
    this classification: the routes parser, the roadmap parser
    and its summary mirror all read the same subset, so what
    counts as content is decided here, once."""
    stripped = raw.strip()
    if not stripped or stripped.startswith("#"):
        return None
    return stripped, len(raw) - len(raw.lstrip(" "))


def _folded_block(lines: list[str], i: int, indent: int) -> tuple[str, int]:
    """(text, next line) for a folded block (``>`` / ``>-``) whose
    header line is ``i``: the following lines that are blank or
    indented past ``indent`` fold to one string with single
    spaces, the way YAML folds prose. Shared by the roadmap
    parser and the status packet's summary mirror, which read
    the same folded shape."""
    parts: list[str] = []
    j = i + 1
    last = i
    while j < len(lines):
        line = lines[j]
        if not line.strip():
            j += 1
            continue
        if len(line) - len(line.lstrip(" ")) <= indent:
            break
        parts.append(line.strip())
        last = j
        j += 1
    return " ".join(parts), last + 1


def routes_jobs(spec: object) -> tuple[dict, str]:
    """A door spec's jobs mapping, plus a problem line ('' when fine).

    The canonical jobs shape is a mapping of job name to doc. A list
    (flow ``[a, b]`` or block ``- a``) or a bare scalar is not: counted
    as a mapping it either iterates per character or vanishes, and its
    docs escape every routed-doc check — so consumers refuse the shape
    plainly instead. An empty list is the sanctioned empty (``[]``),
    read as no jobs.
    """
    if not isinstance(spec, dict) or "jobs" not in spec:
        return {}, ""
    jobs = spec["jobs"]
    if isinstance(jobs, dict):
        return jobs, ""
    if isinstance(jobs, list) and not jobs:
        return {}, ""
    return {}, '"jobs" must be a mapping of job name to doc, not a list or a single value'


# --------------------------------------------------------------------------
# code roots — the project's declared live-code directories
# --------------------------------------------------------------------------

# The demo's live set (its gd_lib.live_gd): where a tree's own scripts
# live when the tree declares nothing else.
DEFAULT_CODE_ROOTS = ("scripts", "tools/data")


def code_roots(root: Path) -> tuple[list[str], str]:
    """(roots, problem) for a tree's effective code roots.

    A project declares where its own code lives with a top-level
    ``code_roots`` list in design/routes.yaml — the file that already
    declares the tree's layout to the tools (its doors route the
    design docs). Every consumer whose verdicts run over the project's
    scripts reads the declaration through here, so they all see the
    same universe: doc code-map check's live set, prove script-cap's
    stray homes, the lint group's live set. Undeclared — no routes
    file, or no code_roots key in it — the roots are the demo's live
    set (DEFAULT_CODE_ROOTS) and existing projects behave exactly as
    before.

    A routes.yaml that is present but unreadable, or a code_roots
    value that is not a list of tree-relative directory names, comes
    back as a problem in plain words: the declaration is the one input
    those verdicts stand on, so a broken one is reported by the
    verdict consumers, never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "code_roots" not in data:
        return list(DEFAULT_CODE_ROOTS), ""
    raw = data["code_roots"]
    if not isinstance(raw, list) or not raw:
        return [], (
            "design/routes.yaml code_roots must be a list of one or more "
            "tree-relative directories, e.g. code_roots: [src]"
        )
    roots: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            return [], (
                "design/routes.yaml code_roots entries must be directory "
                f"names, got {entry!r}"
            )
        rel = entry.strip().replace("\\", "/").rstrip("/")
        if rel.startswith("/") or rel == "." or ".." in rel.split("/"):
            return [], (
                "design/routes.yaml code_roots entries must be directories "
                f"inside the tree, got {entry!r}"
            )
        if rel not in roots:
            roots.append(rel)
    return roots, ""


# --------------------------------------------------------------------------
# stray-ok folders — the project's declared fixture-script homes
# --------------------------------------------------------------------------


def stray_ok(root: Path) -> tuple[list[str], str]:
    """(folders, problem) for a tree's declared stray-ok folders.

    prove script-cap's stray rule judges a script outside the
    tree's code roots as a stray; the demo carried a hard-coded
    STRAY_OK set for the folders whose scripts legitimately live
    elsewhere. A tree restores that set as its own data with a
    top-level ``stray_ok`` list in design/routes.yaml (issue
    #283): the top-level folders whose scripts are fixture code —
    a benchmark's subject trees, a sample project — not live
    scripts in the wrong home. The declaration acquits only the
    stray rule: the size cap and the duplicate-basename rule
    still judge those files exactly as before. Undeclared — no
    routes file, or no stray_ok key in it — the list is empty
    and script-cap behaves exactly as it always has.

    A routes.yaml that is present but unreadable, or a stray_ok
    value that is not a list of single top-level folder names,
    comes back as a problem in plain words: the declaration is
    an input the stray verdict stands on, so a broken one is
    reported by the verdict's consumer, never silently
    defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "stray_ok" not in data:
        return [], ""
    raw = data["stray_ok"]
    if not isinstance(raw, list) or not raw:
        return [], (
            "design/routes.yaml stray_ok must be a list of one or more "
            "top-level folder names, e.g. stray_ok: [examples]"
        )
    folders: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            return [], (
                "design/routes.yaml stray_ok entries must be folder "
                f"names, got {entry!r}"
            )
        rel = entry.strip().replace("\\", "/").rstrip("/")
        if rel.startswith("/") or "/" in rel or rel in (".", ".."):
            return [], (
                "design/routes.yaml stray_ok entries must be single "
                "top-level folder names inside the tree, got "
                f"{entry!r}"
            )
        if rel not in folders:
            folders.append(rel)
    return folders, ""


# --------------------------------------------------------------------------
# task owners — the project's declared task-file owners
# --------------------------------------------------------------------------

# An owner name is a lowercase kebab name — the task id shape. The
# shape is all the tool itself ever demands of an owner (issue #163);
# which names a project uses is the project's own business.
OWNER_NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


def task_owners(root: Path) -> tuple[list[str] | None, str]:
    """(owners, problem) for a tree's declared task owners.

    A project declares who its task files may name with a top-level
    ``task_owners`` list in design/routes.yaml — the file that
    already declares the tree's layout to the tools (its doors, its
    code roots). doc task reads the declaration through here: when a
    tree declares owners, ``new`` refuses any other name and
    ``check`` flags any task file naming one. The declaration also
    orders doc task's generated index — declared owners list in
    declaration order, any other owner after them alphabetically
    (issue #203). Undeclared — no
    routes file, or no task_owners key in it — owners is None and
    any well-shaped owner name is accepted: the vocabulary is the
    project's to choose, never the tool's (the closed build/web/bot
    set this replaces was the origin project's own org chart,
    issue #163).

    A routes.yaml that is present but unreadable, or a task_owners
    value that is not a list of owner names, comes back as a problem
    in plain words: the declaration is the one input those verdicts
    stand on, so a broken one is reported by the verdict consumers,
    never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or "task_owners" not in data:
        return None, ""
    raw = data["task_owners"]
    if not isinstance(raw, list) or not raw:
        return None, (
            "design/routes.yaml task_owners must be a list of one or more "
            "owner names, e.g. task_owners: [library, docs]"
        )
    owners: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not OWNER_NAME_RE.match(entry.strip()):
            return None, (
                "design/routes.yaml task_owners entries must be lowercase "
                f"kebab owner names, got {entry!r}"
            )
        name = entry.strip()
        if name not in owners:
            owners.append(name)
    return owners, ""


# --------------------------------------------------------------------------
# routes buckets — conflicts_with / boot_max / fetch_ban / boot_budgets
# --------------------------------------------------------------------------


def _str_list_bucket(root: Path, key: str) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for one ``{name: [string, ...]}`` routes bucket.

    The three enforcement buckets of design/routes.yaml —
    ``conflicts_with``, ``boot_max`` and ``fetch_ban`` — share one
    shape: a mapping of name to list of strings. A tree declares a
    bucket only when it means it: no routes file, no key, or an
    empty ``{}`` all come back as None (undeclared), and the
    consumers judge nothing by an undeclared bucket — the surfaces
    are à la carte, like every other routes declaration. A declared
    bucket whose shape is broken (the bucket is not a mapping, an
    entry is not a list, an item is not a plain string) comes back
    as a problem in plain words instead: the declaration is the one
    input the verdicts stand on, so a broken one is reported, never
    silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or key not in data:
        return None, ""
    raw = data[key]
    if not isinstance(raw, dict):
        return None, (
            f"design/routes.yaml {key} must be a mapping of name to "
            f"list, e.g. {key}: with one entry per name — got a single "
            "value instead"
        )
    if not raw:
        return None, ""
    entries: dict[str, list[str]] = {}
    for name, value in raw.items():
        if not isinstance(value, list) or not value:
            return None, (
                f"design/routes.yaml {key} entry {name!r} must be a "
                "list of one or more entries"
            )
        items: list[str] = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                return None, (
                    f"design/routes.yaml {key} entry {name!r} must "
                    f"list plain names or paths, got {item!r}"
                )
            items.append(item.strip())
        entries[str(name)] = items
    return entries, ""


def conflicts_with(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``conflicts_with``.

    conflicts_with names routed things — doors, jobs, gates, docs —
    that must never be read together because their triggers overlap
    in meaning: ``{source: [target, ...]}``. Undeclared (see
    _str_list_bucket) comes back None.
    """
    return _str_list_bucket(root, "conflicts_with")


def boot_max(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``boot_max``.

    boot_max caps what one boot path may send a reader to:
    ``{boot path name: [doc, ...]}`` — the maximal read set for
    that path, the boot doc and the tree's agents file included.
    Undeclared (see _str_list_bucket) comes back None.
    """
    return _str_list_bucket(root, "boot_max")


def fetch_ban(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``fetch_ban``.

    fetch_ban bans phrases in one named doc: ``{doc: [phrase,
    ...]}`` — the phrases an agent following that doc would act on
    wrongly (the demo's bans were fetch instructions its own boot
    docs must never carry). Undeclared (see _str_list_bucket)
    comes back None.
    """
    return _str_list_bucket(root, "fetch_ban")


class BootBudgets(NamedTuple):
    """A tree's declared boot byte budgets (issue #187).

    ``files`` caps one boot file's on-disk size; ``sets`` caps the
    summed size of a group of files read together, as
    ``name -> (byte budget, files)``; ``unbudgeted`` names boot
    files deliberately left without a per-file budget. The demo
    kept these numbers in a separate bot-only data file
    (tools/data/bot_budgets.json); GameRight declares them in
    design/routes.yaml beside the boot_max they govern, in a
    top-level ``boot_budgets`` section, so the declaration travels
    with the routing it constrains and every load-graph run — not
    only a bot-mode one — enforces it.
    """

    files: dict[str, int]
    sets: dict[str, tuple[int, tuple[str, ...]]]
    unbudgeted: tuple[str, ...]


def _budget_bytes(raw: object, where: str) -> tuple[int, str]:
    """(bytes, problem) for one declared budget value."""
    if isinstance(raw, str) and raw.strip().isdigit():
        return int(raw.strip()), ""
    return 0, f"design/routes.yaml boot_budgets {where} must be a whole number of bytes, got {raw!r}"


def boot_budgets(root: Path) -> tuple[BootBudgets | None, str]:
    """(budgets, problem) for the tree's declared ``boot_budgets``.

    Undeclared — no routes file, no boot_budgets key, or an empty
    ``{}`` — comes back None and no budget is enforced: a tree
    opts into byte budgets by declaring them. A declared section
    with an unknown key, a non-numeric budget, or a set without
    its bytes/files pair comes back as a problem in plain words.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or "boot_budgets" not in data:
        return None, ""
    raw = data["boot_budgets"]
    if not isinstance(raw, dict):
        return None, (
            "design/routes.yaml boot_budgets must be a mapping with "
            "files, sets and unbudgeted sections"
        )
    if not raw:
        return None, ""
    for key in raw:
        if key not in ("files", "sets", "unbudgeted"):
            return None, (
                f"design/routes.yaml boot_budgets has an unknown section "
                f"{key!r}: the sections are files, sets and unbudgeted"
            )
    files: dict[str, int] = {}
    raw_files = raw.get("files") or {}
    if not isinstance(raw_files, dict):
        return None, "design/routes.yaml boot_budgets files must be a mapping of doc to byte budget"
    for posix, value in raw_files.items():
        cap, problem = _budget_bytes(value, f"files entry {posix!r}")
        if problem:
            return None, problem
        files[str(posix)] = cap
    sets: dict[str, tuple[int, tuple[str, ...]]] = {}
    raw_sets = raw.get("sets") or {}
    if not isinstance(raw_sets, dict):
        return None, "design/routes.yaml boot_budgets sets must be a mapping of set name to its bytes and files"
    for name, spec in raw_sets.items():
        if not isinstance(spec, dict) or "bytes" not in spec or "files" not in spec:
            return None, (
                f"design/routes.yaml boot_budgets set {name!r} must declare "
                "both bytes and files"
            )
        cap, problem = _budget_bytes(spec["bytes"], f"set {name!r} bytes")
        if problem:
            return None, problem
        members = spec["files"]
        if not isinstance(members, list) or not members or not all(
            isinstance(member, str) and member.strip() for member in members
        ):
            return None, (
                f"design/routes.yaml boot_budgets set {name!r} files must "
                "be a list of one or more docs"
            )
        sets[str(name)] = (cap, tuple(member.strip() for member in members))
    unbudgeted = raw.get("unbudgeted") or []
    if not isinstance(unbudgeted, list) or not all(
        isinstance(entry, str) and entry.strip() for entry in unbudgeted
    ):
        return None, "design/routes.yaml boot_budgets unbudgeted must be a list of docs"
    return (
        BootBudgets(
            files=files,
            sets=sets,
            unbudgeted=tuple(entry.strip() for entry in unbudgeted),
        ),
        "",
    )


# --------------------------------------------------------------------------
# file types — the project's declared cap-checked file types
# --------------------------------------------------------------------------

# The default cap for one file type, in bytes (issue #101, Vira's
# call): 10 KB is the default limit for any type, not a special case
# for one language — the same floor the Godot script-cap started from.
FILE_CAP_BYTES = 10_000

# The default type set, in order: (name, extensions). A tree that
# declares no file_types is capped on these; declaring the section
# replaces the set wholesale.
DEFAULT_FILE_TYPES = (
    ("python", (".py",)),
    ("gdscript", (".gd",)),
)

# The duplicate-basename scopes a type's dupe rule can take
# (issue #165): "roots" counts a basename across the type's whole
# code-root set, "package" counts it within one directory only,
# "off" does not check dupes for the type at all.
DUPE_SCOPES = ("roots", "package", "off")


class FileType(NamedTuple):
    """One cap-checked file type: its name, its extensions, its
    byte limit, its duplicate-basename scope (one of DUPE_SCOPES),
    the basenames its dupe rule allows anyway, and its sweep-band
    floor — the size at which a file under the limit becomes
    sweep pressure (the demo's second tier, issue #278). None
    means undeclared: the band floor derives from the limit at
    check time (half of it), so a limit override moves the band
    with it; a declared band is an absolute byte count and stays
    where the tree put it."""

    name: str
    extensions: tuple[str, ...]
    limit: int
    dupes: str = "roots"
    dupe_allow: tuple[str, ...] = ()
    band: int | None = None


def band_floor(entry: FileType) -> int:
    """The sweep-band floor for one file type: its declared band,
    or half its (effective) limit when it declares none."""
    return entry.band if entry.band is not None else entry.limit // 2


def _default_dupe_scope(exts: tuple[str, ...]) -> str:
    """The dupe scope a type gets when it declares none.

    The right scope is a fact about how the language resolves
    names, so it follows the type's extensions. GDScript
    registers ``class_name`` values project-wide, so two
    same-named scripts anywhere in the roots are one hazard:
    "roots". Python resolves modules by dotted path —
    ``attr.converters`` and ``attrs.converters`` are different
    modules — so a basename can only collide inside one
    directory: "package". Any other type keeps "roots", the
    conservative scope the check shipped with; a mixed type
    carrying .gd takes "roots" too, the name-global language
    governing the default.
    """
    if ".gd" in exts:
        return "roots"
    if ".py" in exts:
        return "package"
    return "roots"


def default_file_types() -> list[FileType]:
    """The default type set as FileType rows."""
    return [
        FileType(name, tuple(exts), FILE_CAP_BYTES, _default_dupe_scope(tuple(exts)))
        for name, exts in DEFAULT_FILE_TYPES
    ]


_FILE_TYPE_KEYS = ("extensions", "limit", "dupes", "dupe_allow", "band")


def _duplicate_section_names(text: str, section: str) -> list[str]:
    """Entry names declared twice in one top-level section, or [].

    parse_routes builds a mapping, so a repeated entry name silently
    overwrites its first declaration — the one shape the parser
    cannot report. This scan reads the section's own lines: the
    entry names are the keys at the section's shallowest indent."""
    names: list[str] = []
    in_section = False
    section_indent = 0
    entry_indent: int | None = None
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if stripped == "-" or stripped.startswith("- "):
            continue
        key, sep, _value = stripped.partition(":")
        if not sep:
            continue
        if not in_section:
            if indent == 0 and _yaml_scalar(key) == section:
                in_section = True
                section_indent = indent
            continue
        if indent <= section_indent:
            break
        if entry_indent is None:
            entry_indent = indent
        if indent == entry_indent:
            names.append(_yaml_scalar(key))
    seen: set[str] = set()
    dupes: list[str] = []
    for name in names:
        if name in seen and name not in dupes:
            dupes.append(name)
        seen.add(name)
    return dupes


def _duplicate_file_type_names(text: str) -> list[str]:
    """Type names declared twice in the file_types section, or []."""
    return _duplicate_section_names(text, "file_types")


def file_types(root: Path) -> tuple[list[FileType], str]:
    """(types, problem) for a tree's effective cap-checked file types.

    Each type is a FileType (name, extensions, limit in bytes,
    dupe scope, allowed duplicate basenames). A project declares
    the languages it runs with a top-level ``file_types`` section
    in design/routes.yaml — the file that already declares the
    tree's code_roots to the tools:

        file_types:
          python:
            extensions: [.py]
            limit: 10000
            dupes: package
            dupe_allow: [converters.py]
            band: 5000

    Declaring the section replaces the default set (python +
    gdscript, 10,000 bytes each) wholesale; a declared type with
    no limit gets the default 10,000. A type may also declare
    ``dupes`` — the scope its duplicate-basename rule counts in
    (``roots``, ``package`` or ``off``; ``false`` spells ``off``
    and ``true`` spells the default scope) — and ``dupe_allow``,
    a list of basenames the rule allows anyway. Undeclared, the
    scope follows the type's extensions (see
    ``_default_dupe_scope``). A type may declare ``band`` — the
    sweep-band floor in bytes (issue #278): a file at or over the
    band and under the limit is sweep pressure, reported by the
    cap checks as a BAND row, never a failure. Undeclared, the
    band floor is half the type's limit — the demo's two tiers
    (10,000 ship floor, 5,000 sweep band). Undeclared file_types
    — no routes file, or no file_types key in it — the defaults
    apply and existing projects behave as the Godot cap always
    did.

    A routes.yaml that is present but unreadable, or a file_types
    value that is malformed (a type that is not a mapping, unknown
    keys, a missing or non-list extensions, an extension without
    its dot, a non-numeric or negative limit, an unknown dupe
    scope, a dupe_allow that is not a list of plain basenames, a
    non-numeric, negative or at-or-over-the-limit band, a
    duplicate type name), comes back as a problem in plain words:
    the declaration is the one input the cap verdicts stand on,
    so a broken one is reported by the verdict consumers, never
    silently defaulted past.
    """
    defaults = default_file_types()
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "file_types" not in data:
        return defaults, ""
    try:
        text = (tree_path(root, 'design') / "routes.yaml").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return [], "design/routes.yaml cannot be read for its file_types"
    dupes = _duplicate_file_type_names(text)
    if dupes:
        return [], (
            "design/routes.yaml file_types declares the type "
            + ", ".join(repr(name) for name in dupes)
            + " more than once; each type may be declared once "
            "(the later declaration would silently replace the first)"
        )
    raw = data["file_types"]
    if not isinstance(raw, dict) or not raw:
        return [], (
            "design/routes.yaml file_types must be a mapping of type "
            "name to its extensions and limit, e.g. file_types: "
            "{python: {extensions: [.py], limit: 10000}} written in "
            "block style"
        )
    types: list[FileType] = []
    for name, spec in raw.items():
        if not isinstance(spec, dict):
            return [], (
                f"design/routes.yaml file_types type {name!r} must be a "
                "mapping with extensions and an optional limit, got "
                f"{spec!r}"
            )
        unknown = [key for key in spec if key not in _FILE_TYPE_KEYS]
        if unknown:
            return [], (
                f"design/routes.yaml file_types type {name!r} names "
                f"unknown key(s): {', '.join(unknown)} — a type "
                "declares only extensions, limit, dupes, dupe_allow "
                "and band"
            )
        exts_raw = spec.get("extensions")
        if not isinstance(exts_raw, list) or not exts_raw:
            return [], (
                f"design/routes.yaml file_types type {name!r} must "
                "declare extensions as a list of one or more file "
                "extensions, e.g. extensions: [.py]"
            )
        exts: list[str] = []
        for entry in exts_raw:
            if not isinstance(entry, str) or not entry.strip().startswith("."):
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"extension {entry!r} does not start with a dot — "
                    "extensions are written with their dot, e.g. .py"
                )
            ext = entry.strip().lower()
            if ext not in exts:
                exts.append(ext)
        limit_raw = spec.get("limit", FILE_CAP_BYTES)
        if isinstance(limit_raw, str) and limit_raw.strip().lstrip("-").isdigit():
            limit = int(limit_raw.strip())
        elif isinstance(limit_raw, int) and not isinstance(limit_raw, bool):
            limit = limit_raw
        else:
            return [], (
                f"design/routes.yaml file_types type {name!r} limit "
                f"{limit_raw!r} is not a number of bytes — write the "
                f"cap as a plain number, e.g. limit: {FILE_CAP_BYTES}"
            )
        if limit < 0:
            return [], (
                f"design/routes.yaml file_types type {name!r} limit "
                f"{limit} is negative — a cap is 0 bytes or more"
            )
        band: int | None = None
        if "band" in spec:
            band_raw = spec["band"]
            if isinstance(band_raw, str) and band_raw.strip().lstrip("-").isdigit():
                band = int(band_raw.strip())
            elif isinstance(band_raw, int) and not isinstance(band_raw, bool):
                band = band_raw
            else:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band_raw!r} is not a number of bytes — write the "
                    "band floor as a plain number, e.g. band: 5000"
                )
            if band < 0:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band} is negative — a band floor is 0 bytes or more"
                )
            if band >= limit:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band} is at or over its limit {limit} — the band "
                    "is the range under the limit (files at or over the "
                    "band and under the limit are sweep pressure), so a "
                    "band floor at or over the limit names no files; "
                    "write a band under the limit or drop the band key "
                    "for the default, half the limit"
                )
        dupes_raw = spec.get("dupes")
        if dupes_raw is None:
            dupes = _default_dupe_scope(tuple(exts))
        elif isinstance(dupes_raw, str):
            word = dupes_raw.strip().lower()
            if word in DUPE_SCOPES:
                dupes = word
            elif word == "false":
                dupes = "off"
            elif word == "true":
                dupes = _default_dupe_scope(tuple(exts))
            else:
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"dupes {dupes_raw!r} is not a scope — write "
                    "roots (a basename counts across the whole code "
                    "roots), package (it counts within one directory "
                    "only), off, or false for off"
                )
        else:
            return [], (
                f"design/routes.yaml file_types type {name!r} dupes "
                f"must be one word — roots, package or off — got "
                f"{dupes_raw!r}"
            )
        allow_raw = spec.get("dupe_allow", [])
        if not isinstance(allow_raw, list):
            return [], (
                f"design/routes.yaml file_types type {name!r} must "
                "declare dupe_allow as a list of basenames the dupe "
                "rule allows, e.g. dupe_allow: [converters.py]"
            )
        allow: list[str] = []
        for entry in allow_raw:
            if (
                not isinstance(entry, str)
                or not entry.strip()
                or "/" in entry
                or "\\" in entry
            ):
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"dupe_allow entry {entry!r} is not a plain file "
                    "name — entries are basenames the dupe rule "
                    "allows, e.g. dupe_allow: [converters.py]"
                )
            base = entry.strip().lower()
            if base not in allow:
                allow.append(base)
        types.append(
            FileType(str(name), tuple(exts), limit, dupes, tuple(allow), band)
        )
    return types, ""


class FileComponent(NamedTuple):
    """One declared component for file-cap's component tier
    (issue #748): a named subsystem — a package or directory
    set — whose files' total size the size checks judge as a
    whole. ``patterns`` are fnmatch patterns over tree-relative
    paths; a cap-checked file whose path matches any of them
    counts toward the component's total. Components are
    independent totals: a file may stand in several, and each
    is judged against its own banked total."""

    name: str
    patterns: tuple[str, ...]


_COMPONENT_KEYS = ("paths",)


def file_components(root: Path) -> tuple[list[FileComponent], str]:
    """(components, problem) for a tree's declared file-cap
    components.

    A project declares the subsystems whose growth it wants
    judged as a whole with a top-level ``file_components``
    section in design/routes.yaml, beside ``file_types``:

        file_components:
          prove:
            paths: [packages/gameright-prove/*]

    Each component names the cap-checked files that are its
    subsystem, as fnmatch patterns over tree-relative paths
    (the docs-size tiers' matching, over the cap checks' own
    file set). A component carries no limit of its own: its
    budget is the total banked in the size baseline, under
    the baseline's own raise discipline (issue #748) — there
    is no absolute cap to declare, by design. Undeclared —
    no routes file, or no file_components key in it — the
    component tier simply does not engage, and the cap check
    behaves exactly as it did before the tier existed.

    A routes.yaml that is present but unreadable, or a
    file_components value that is malformed (a component that
    is not a mapping, unknown keys, a missing or empty or
    non-list paths, a duplicate component name), comes back
    as a problem in plain words, on the file_types rule: the
    declaration is an input the cap verdicts stand on, so a
    broken one is reported, never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "file_components" not in data:
        return [], ""
    try:
        text = (tree_path(root, 'design') / "routes.yaml").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return [], "design/routes.yaml cannot be read for its file_components"
    dupes = _duplicate_section_names(text, "file_components")
    if dupes:
        return [], (
            "design/routes.yaml file_components declares the "
            "component "
            + ", ".join(repr(name) for name in dupes)
            + " more than once; each component may be declared "
            "once (the later declaration would silently replace "
            "the first)"
        )
    raw = data["file_components"]
    if not isinstance(raw, dict) or not raw:
        return [], (
            "design/routes.yaml file_components must be a mapping "
            "of component name to its path patterns, e.g. "
            "file_components: {prove: {paths: "
            "[packages/gameright-prove/*]}} written in block style"
        )
    components: list[FileComponent] = []
    for name, spec in raw.items():
        if not isinstance(name, str) or not name.strip():
            return [], (
                "design/routes.yaml file_components declares a "
                f"component named {name!r} — write each "
                "component's name as a plain word (e.g. prove, "
                "core, docs)"
            )
        name = name.strip()
        if not isinstance(spec, dict):
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} must be a mapping with paths, got {spec!r}"
            )
        unknown = [key for key in spec if key not in _COMPONENT_KEYS]
        if unknown:
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} names unknown key(s): "
                f"{', '.join(unknown)} — a component declares "
                "only paths (its budget is the total banked in "
                "the size baseline, not a number declared here)"
            )
        paths_raw = spec.get("paths")
        if not isinstance(paths_raw, list) or not paths_raw:
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} must declare paths as a list of one or "
                "more path patterns naming its files, e.g. "
                "paths: [packages/gameright-prove/*]; a component "
                "that names no paths totals no files"
            )
        patterns: list[str] = []
        for entry in paths_raw:
            if not isinstance(entry, str) or not entry.strip():
                return [], (
                    f"design/routes.yaml file_components component "
                    f"{name!r} path pattern {entry!r} is not a "
                    "pattern — write fnmatch patterns over "
                    "tree-relative paths, e.g. "
                    "paths: [packages/gameright-prove/*]"
                )
            pattern = entry.strip()
            if pattern not in patterns:
                patterns.append(pattern)
        components.append(FileComponent(name, tuple(patterns)))
    return components, ""


# --------------------------------------------------------------------------
# ship target — the project's declared release target
# --------------------------------------------------------------------------

# The release targets the ship group knows (issue #112). "pages" is
# the demo-era default — a Godot Web export plus a Pages site — and
# "itch" is platform builds for itch.io channels. A target the tools
# do not know is refused, never guessed at: the export path a target
# selects is the whole behaviour of the ship commands.
SHIP_TARGETS = ("pages", "itch")

# The pages target's preset when a tree declares none: the Web
# preset the demo's pipeline always exported.
SHIP_DEFAULT_PRESET = "Web"

_SHIP_KEYS = ("target", "preset", "channel", "source", "music", "mip_dirs")

# The ship section's scalar keys (single string values); music and
# mip_dirs are the list keys, validated by _ship_path_list.
_SHIP_SCALAR_KEYS = ("target", "preset", "channel", "source")


def _ship_path_list(raw: dict, key: str, kind: str) -> tuple[tuple[str, ...] | None, str]:
    """(paths, problem) for one of the ship section's list keys.

    ``kind`` is "file" for music (each entry names a file the tree
    carries) or "folder" for mip_dirs (each entry names a folder).
    An absent key is (None, "") — undeclared, which the consumers
    read their own way (no music; the default mip folders). A
    declared list comes back as a tuple of tree-relative paths,
    backslashes normalized and trailing slashes stripped,
    duplicates dropped in declaration order. Anything else — not
    a list, an entry that is not a path inside the tree — is a
    problem in plain words.
    """
    if key not in raw:
        return None, ""
    value = raw[key]
    example = (
        "music: [assets/audio/theme.mp3]"
        if kind == "file"
        else "mip_dirs: [assets/sprites, assets/tiles]"
    )
    if not isinstance(value, list):
        return None, (
            f"design/routes.yaml ship {key} must be a list of "
            f"{kind} paths inside the tree, e.g. {example} — "
            f"got {value!r}"
        )
    paths: list[str] = []
    for entry in value:
        if not isinstance(entry, str) or not entry.strip():
            return None, (
                f"design/routes.yaml ship {key} entry {entry!r} is "
                f"not a {kind} path — entries are {kind} paths "
                "inside the tree, written one per line or in a "
                "[...] list"
            )
        path = entry.strip().replace("\\", "/").rstrip("/")
        if path.startswith("/") or path == "." or ".." in path.split("/"):
            return None, (
                f"design/routes.yaml ship {key} entry {entry!r} is "
                f"not a {kind} path inside the tree — write it "
                "relative to the tree root, with no '..'"
            )
        if path not in paths:
            paths.append(path)
    return tuple(paths), ""


def ship_config(root: Path) -> tuple[dict, str]:
    """(config, problem) for a tree's declared ship target.

    The config always carries the six keys, with defaults filled:

        target   "pages" (the default) or "itch"
        preset   the export preset name for the target
                 ("Web" when a pages tree declares none)
        channel  the itch channel / platform label ("" when a tree
                 declares none; an itch tree must declare one)
        source   the pages target's content source: a tree-relative
                 folder holding a static site (an index.html at its
                 top) that the export assembles as-is instead of
                 building a Godot Web export ("" when a tree
                 declares none — the pages target then means the
                 Web build it has always meant; a site folder merely
                 existing in the tree declares nothing)
        music    the streamed music the pages stamp copies next to
                 a Web export: a tuple of tree-relative file paths,
                 or None when the tree declares none — an undeclared
                 tree stamps with no streamed music (the stamp says
                 so), it does not owe any particular files
        mip_dirs the folders whose texture imports `ship mips`
                 flips: a tuple of tree-relative folder paths, or
                 None when the tree declares none — an undeclared
                 tree gets the default folders the command names
                 (assets/sprites, assets/tiles, assets/props,
                 assets/fx); a declaration replaces them wholesale

    A project declares its release target with a top-level ``ship``
    section in design/routes.yaml — the file that already declares
    the tree's layout to the tools (code_roots, file_types):

        ship:
          target: itch
          preset: "Windows Desktop"
          channel: windows

    A content site declares its folder instead of a preset:

        ship:
          target: pages
          source: site

    A pages game declares its streamed music and, when its texture
    imports live outside the default folders, its mip folders:

        ship:
          target: pages
          music:
            - assets/audio/music_dungeon.mp3
            - assets/audio/music_hub.wav
          mip_dirs: [assets/sprites, assets/tiles]

    Undeclared — no routes file, or no ship section in it — the
    config is the pages default and demo-era trees behave exactly
    as they did before targets existed.

    A routes.yaml that is present but unreadable, or a ship section
    that is malformed (not a mapping, unknown keys, a scalar value
    that is not a single string, a list value that is not a list of
    paths inside the tree, an unknown target, an itch target with
    no preset or no channel, a source that is not a folder inside
    the tree, a source declared for the itch target, or a source
    and a preset declared together), comes back as a problem in
    plain words alongside the best-effort config: the declaration
    is the one input the ship verdicts stand on, so a broken one
    is reported by the consumers, never silently defaulted past.
    The config returned with a problem carries what could be read,
    so a check can list the problem and still report on the rest
    of the tree.
    """
    config = {
        "target": "pages",
        "preset": SHIP_DEFAULT_PRESET,
        "channel": "",
        "source": "",
        "music": None,
        "mip_dirs": None,
    }
    data, problem = _routes_data(root)
    if problem:
        return config, problem
    if not isinstance(data, dict) or "ship" not in data:
        return config, ""
    raw = data["ship"]
    if not isinstance(raw, dict):
        return config, (
            "design/routes.yaml ship must be a mapping with target, "
            "preset, channel, source, music and mip_dirs, e.g. "
            "ship: {target: itch, "
            'preset: "Windows Desktop", channel: windows} written '
            "in block style"
        )
    if not raw:
        return config, ""
    unknown = [key for key in raw if key not in _SHIP_KEYS]
    if unknown:
        return config, (
            f"design/routes.yaml ship names unknown key(s): "
            f"{', '.join(unknown)} — a ship section declares only "
            "target, preset, channel, source, music and mip_dirs"
        )
    for key in _SHIP_SCALAR_KEYS:
        if key not in raw:
            continue
        value = raw[key]
        if not isinstance(value, str) or not value.strip():
            return config, (
                f"design/routes.yaml ship {key} must be a single "
                f"value, got {value!r}"
            )
        config[key] = value.strip()
    for key, kind in (("music", "file"), ("mip_dirs", "folder")):
        paths, list_problem = _ship_path_list(raw, key, kind)
        if list_problem:
            return config, list_problem
        config[key] = paths
    if config["target"] not in SHIP_TARGETS:
        return config, (
            f"design/routes.yaml ship target {config['target']!r} is "
            f"not a target the ship tools know — the targets are "
            f"{' and '.join(SHIP_TARGETS)}"
        )
    if "source" in raw:
        source = config["source"].replace("\\", "/").rstrip("/")
        config["source"] = source
        if (
            source.startswith("/")
            or source == "."
            or ".." in source.split("/")
        ):
            return config, (
                "design/routes.yaml ship source must be a folder "
                f"inside the tree, got {raw['source']!r} — name the "
                "folder holding the site, e.g. source: site"
            )
        if config["target"] == "itch":
            return config, (
                "design/routes.yaml ship declares a content source "
                f"({source}) but its target is itch — a source is a "
                "pages-target declaration: the itch target builds "
                "an export preset, and a content site is not built. "
                "Remove source, or declare target: pages"
            )
        if "preset" in raw:
            return config, (
                "design/routes.yaml ship declares both a content "
                f"source ({source}) and an export preset "
                f"({config['preset']!r}) — a content site has no "
                "preset: the export assembles the source as it "
                "stands. Remove preset, or remove source to go "
                "back to the Web build"
            )
    if config["target"] == "itch":
        if "preset" not in raw:
            config["preset"] = ""
            return config, (
                "design/routes.yaml ship declares the itch target "
                "but no preset — name the export preset the target "
                "builds, e.g. preset: \"Windows Desktop\""
            )
        if not config["channel"]:
            return config, (
                "design/routes.yaml ship declares the itch target "
                "but no channel — name the itch channel the build "
                "uploads to, e.g. channel: windows"
            )
    return config, ""
