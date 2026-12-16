"""``gameright doc drift``: the restated-fact drift guard.

A fact stated in more than one place is a fact that can drift: one
document's truth becomes another's stale claim, and nothing notices
until a reader trips over the disagreement. DepthDriver guarded its
own copies with a local script (``tools/docs_check.py``) whose checks
were each hand-built for one fact — the starter-type counts in the
prose against the templates on disk, the catalog's model families
against the license rows, the telemetry kinds in the code against
the privacy doc's list, a shipped file against its fixture copy,
relative links against the tracked tree. Those fact classes are the
census evidence for this guard's shape (issue #842): the classes are
one mechanism, restated four ways, and the mechanism is what ships
here in coupled form.

The adopter declares the classes in ``design/drift.toml``; the guard
extracts every declared statement and raises when the statements of
one fact disagree, naming both statements and their homes. Four
kinds, one per census shape:

- ``value`` — a scalar (a version, a count, a name, a date) restated
  across documents. Each source is a file plus a regex whose first
  group is the statement, or a ``count`` glob whose statement is how
  many files it matches (the way a template folder owns a count the
  prose restates). Every statement must be identical.
- ``set`` — a membership restated across homes: each source extracts
  a set (a regex's first group over a file, or the files a glob
  matches, by path or by stem) and the sets must be equal; a member
  held by only some homes is named with the homes that hold it and
  the homes that do not.
- ``copy`` — two files that are one fact (a shipped file and the
  fixture tests judge against): their bytes must be identical.
- ``links`` — relative Markdown links in the named files must
  resolve to tracked files (or folders holding tracked files), the
  set a reader on GitHub can actually land on.

A source may name a ``section`` (a heading line): extraction then
reads only that heading's section, the shape of a list that lives
inside one section of a longer doc. One source in a value class may
be marked ``owner``: the home that owns the fact, named first when
the restatements disagree. A class may declare ``normalize =
"casefold"`` when its statements are names whose case is not part of
the fact.

Two anti-vacuity rules, both paid for by the census: a source that
extracts nothing is a problem, never a pass (a home that silently
stops stating the fact would otherwise unguard it), and a class with
fewer than two homes is refused at declaration time (one statement
cannot drift). A tree that declares no classes has nothing guarded
and reads as plain-words INFO, like a tree with no logs to prune.

The builder is pure (tree in, lines out); the handler is a thin
registry adapter. Nothing here writes.
"""
from __future__ import annotations

import posixpath
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk

DECLARATIONS = "design/drift.toml"
MAX_NAMED = 12

_LINK_RE = re.compile(r"\]\(([^)]+)\)")
_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
_HEADING_RE = re.compile(r"^(#{1,6})\s")


class _Statement:
    """One extraction of a fact: its value and its home."""

    def __init__(self, value: str, home: str, line: int | None) -> None:
        self.value = value
        self.home = home
        self.line = line

    def where(self) -> str:
        return f"{self.home}:{self.line}" if self.line else self.home


def _normalize(value: str, casefold: bool) -> str:
    value = value.strip()
    return value.casefold() if casefold else value


def _section_span(lines: list[str], heading: str) -> tuple[int, int] | None:
    """(start, end) line indexes of the section a heading opens, or
    None when the heading is absent. The section runs to the next
    heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = None
    for i, line in enumerate(lines):
        if start is None:
            if line.strip() == heading.strip():
                start = i
            continue
        match = _HEADING_RE.match(line)
        if match and len(match.group(1)) <= level:
            return start, i
    return (start, len(lines)) if start is not None else None


def _read_lines(root: Path, rel: str) -> list[str] | None:
    path = root / rel
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _glob_files(root: Path, glob: str) -> list[str]:
    """Root-relative posix paths of the files a glob matches, sorted."""
    return sorted(
        p.relative_to(root).as_posix()
        for p in root.glob(glob)
        if p.is_file()
    )


def _pattern_statements(
    root: Path,
    source: dict,
    regex: re.Pattern[str],
    casefold: bool,
    problems: list[str],
    class_name: str,
) -> list[_Statement]:
    """Every statement one pattern source states, or a problem named
    for each way the source cannot state the fact at all."""
    rel = source["file"]
    lines = _read_lines(root, rel)
    if lines is None:
        problems.append(
            f"class {class_name!r}: source file {rel} is missing; "
            "a declared home that is gone cannot state the fact")
        return []
    first, last = 0, len(lines)
    if source.get("section"):
        span = _section_span(lines, str(source["section"]))
        if span is None:
            problems.append(
                f"class {class_name!r}: {rel} has no section headed "
                f"{source['section']!r}; the source states nothing")
            return []
        first, last = span
    statements: list[_Statement] = []
    for i in range(first, last):
        for match in regex.finditer(lines[i]):
            statements.append(
                _Statement(_normalize(match.group(1), casefold), rel, i + 1))
    if not statements:
        problems.append(
            f"class {class_name!r}: {rel} states nothing matching "
            f"{source['pattern']!r}; a home that stops stating the fact "
            "would silently unguard it")
    return statements


def _compile(source: dict, problems: list[str], class_name: str) -> re.Pattern[str] | None:
    try:
        regex = re.compile(str(source["pattern"]))
    except re.error as exc:
        problems.append(
            f"class {class_name!r}: pattern {source['pattern']!r} does "
            f"not compile ({exc})")
        return None
    if regex.groups < 1:
        problems.append(
            f"class {class_name!r}: pattern {source['pattern']!r} "
            "captures no group; the first group is the statement")
        return None
    return regex


def _check_value(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """(statements read, agreement lines). All statements of the fact
    must be one value; the owner's statement leads a disagreement."""
    name = cls["name"]
    casefold = cls.get("normalize") == "casefold"
    statements: list[_Statement] = []
    owner_values: list[str] = []
    for source in cls["source"]:
        if "count" in source:
            found = _glob_files(root, str(source["count"]))
            statements.append(
                _Statement(str(len(found)), f"count of {source['count']}", None))
            if source.get("owner"):
                owner_values.append(str(len(found)))
            continue
        regex = _compile(source, problems, name)
        if regex is None:
            continue
        got = _pattern_statements(root, source, regex, casefold, problems, name)
        statements.extend(got)
        if source.get("owner"):
            owner_values.extend(s.value for s in got)
    distinct: dict[str, list[_Statement]] = {}
    for statement in statements:
        distinct.setdefault(statement.value, []).append(statement)
    if len(distinct) <= 1:
        if statements:
            return len(statements), [
                f"class {name!r} (value): {len(statements)} statement(s) "
                f"agree — {statements[0].value!r}"]
        return 0, []
    problems.append(
        f"class {name!r}: {len(distinct)} different statements of one "
        "fact stand in the tree")
    ordered = sorted(distinct, key=lambda v: (v not in owner_values, v))
    for value in ordered:
        homes = ", ".join(s.where() for s in distinct[value][:MAX_NAMED])
        if len(distinct[value]) > MAX_NAMED:
            homes += f", and {len(distinct[value]) - MAX_NAMED} more"
        owned = " (the owner's statement)" if value in owner_values else ""
        problems.append(
            f"class {name!r}: the fact is stated as {value!r}{owned} "
            f"at {homes}")
    return len(statements), []


def _source_set(
    root: Path,
    source: dict,
    casefold: bool,
    problems: list[str],
    class_name: str,
) -> tuple[str, set[str]]:
    """(the source's home label, the set it states)."""
    if "glob" in source:
        files = _glob_files(root, str(source["glob"]))
        if str(source.get("take", "path")) == "stem":
            members = {Path(f).stem for f in files}
        else:
            members = set(files)
        members = {_normalize(m, casefold) for m in members}
        if not members:
            problems.append(
                f"class {class_name!r}: glob {source['glob']!r} matches "
                "nothing; a home that states an empty set would "
                "silently unguard the fact")
        return f"glob {source['glob']}", members
    regex = _compile(source, problems, class_name)
    if regex is None:
        return str(source.get("file", "?")), set()
    statements = _pattern_statements(
        root, source, regex, casefold, problems, class_name)
    return str(source["file"]), {s.value for s in statements}


def _check_set(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """(members read, agreement lines). Every home's set must be the
    same set; a member held by only some homes is named with both."""
    name = cls["name"]
    casefold = cls.get("normalize") == "casefold"
    homes: list[tuple[str, set[str]]] = []
    for source in cls["source"]:
        label, members = _source_set(root, source, casefold, problems, name)
        homes.append((label, members))
    total = sum(len(members) for _label, members in homes)
    if all(members == homes[0][1] for _label, members in homes):
        if homes and homes[0][1]:
            return total, [
                f"class {name!r} (set): {len(homes[0][1])} member(s) "
                f"agree across {len(homes)} home(s)"]
        return total, []
    union: set[str] = set().union(*(m for _l, m in homes)) if homes else set()
    common: set[str] = set.intersection(*(m for _l, m in homes)) if homes else set()
    drifted = sorted(union - common)
    for member in drifted[:MAX_NAMED]:
        held = [label for label, members in homes if member in members]
        unheld = [label for label, members in homes if member not in members]
        problems.append(
            f"class {name!r}: {member!r} is stated at {', '.join(held)} "
            f"but not at {', '.join(unheld)}; the homes of one fact "
            "must name the same members")
    if len(drifted) > MAX_NAMED:
        problems.append(
            f"class {name!r}: and {len(drifted) - MAX_NAMED} more "
            "member(s) held by only some homes")
    return total, []


def _check_copy(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """Two files that are one fact must stay byte-identical."""
    name = cls["name"]
    first_rel, second_rel = cls["files"]
    first, second = root / first_rel, root / second_rel
    for rel, path in ((first_rel, first), (second_rel, second)):
        if not path.is_file():
            problems.append(
                f"class {name!r}: {rel} is missing; a copy fact needs "
                "both of its files")
            return 0, []
    a, b = first.read_bytes(), second.read_bytes()
    if a == b:
        return 2, [
            f"class {name!r} (copy): {first_rel} and {second_rel} are "
            f"byte-identical ({len(a)} bytes)"]
    offset = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y),
                  min(len(a), len(b)))
    problems.append(
        f"class {name!r}: {second_rel} has drifted from {first_rel} "
        f"(first difference at byte {offset}; {len(a)} bytes against "
        f"{len(b)}); the two files are one fact — change one and copy "
        "it over the other")
    return 2, []


def _tracked_files(root: Path) -> set[str]:
    """Every tracked path, root-relative and posix — the set a link
    can actually land on. Falls back to the files on disk when git
    cannot answer (an exported tree still gets guarded)."""
    code, out, _err = _git(root, "ls-files", timeout=30)
    if code == 0 and out.strip():
        return {line.strip() for line in out.splitlines() if line.strip()}
    tracked: set[str] = set()
    for dirpath, filenames in _walk(root):
        for filename in filenames:
            tracked.add((dirpath / filename).relative_to(root).as_posix())
    return tracked


def _check_links(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """Relative Markdown links must resolve to tracked files."""
    name = cls["name"]
    tracked = _tracked_files(root)
    files: list[str] = []
    for glob in cls["files"]:
        files.extend(_glob_files(root, str(glob)))
    read = 0
    for rel in sorted(set(files)):
        lines = _read_lines(root, rel)
        if lines is None:
            continue
        for lineno, line in enumerate(lines, 1):
            for raw in _LINK_RE.findall(line):
                target = raw.strip().strip("<>").split(" ")[0].split("\t")[0]
                target = target.split("#")[0].split("?")[0]
                if not target or _SCHEME_RE.match(target) or target.startswith("//"):
                    continue
                read += 1
                resolved = posixpath.normpath(
                    posixpath.join(posixpath.dirname(rel), unquote(target)))
                if resolved in tracked or any(
                        t.startswith(resolved + "/") for t in tracked):
                    continue
                problems.append(
                    f"class {name!r}: {rel}:{lineno}: link ({raw.strip()}) "
                    f"resolves to {resolved}, which is not a tracked file")
    return read, [
        f"class {name!r} (links): {read} relative link(s) in "
        f"{len(set(files))} file(s) resolve to tracked files"]


_CHECKS = {"value": _check_value, "set": _check_set, "copy": _check_copy,
           "links": _check_links}


def _declaration_problems(raw: object) -> tuple[list[dict], list[str]]:
    """Validate the parsed declarations: (usable classes, problems).
    A class that cannot be judged is refused here, in plain words,
    rather than silently passing."""
    if not isinstance(raw, dict) or not isinstance(raw.get("class"), list):
        return [], ["the declarations name no [[class]] tables; "
                    "nothing is declared in a shape the guard can judge"]
    classes: list[dict] = []
    problems: list[str] = []
    for i, cls in enumerate(raw["class"]):
        label = f"class #{i + 1}"
        if not isinstance(cls, dict):
            problems.append(f"{label}: not a table; the class is not judged")
            continue
        name = cls.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append(f"{label}: no name; the class is not judged")
            continue
        label = f"class {name!r}"
        kind = cls.get("kind")
        if kind not in _CHECKS:
            problems.append(
                f"{label}: kind {kind!r} is not one of "
                f"{', '.join(sorted(_CHECKS))}; the class is not judged")
            continue
        if kind in ("value", "set"):
            sources = cls.get("source")
            if not isinstance(sources, list) or len(sources) < 2:
                problems.append(
                    f"{label}: a restated fact needs at least two "
                    "[[class.source]] homes; the class is not judged")
                continue
            bad = False
            for source in sources:
                if not isinstance(source, dict):
                    problems.append(f"{label}: a source is not a table")
                    bad = True
                    continue
                if kind == "value":
                    forms = [k for k in ("pattern", "count") if k in source]
                    if len(forms) != 1 or (forms == ["pattern"] and "file" not in source):
                        problems.append(
                            f"{label}: each value source names exactly "
                            "one of pattern (with file) or count")
                        bad = True
                else:
                    forms = [k for k in ("pattern", "glob") if k in source]
                    if len(forms) != 1 or (forms == ["pattern"] and "file" not in source):
                        problems.append(
                            f"{label}: each set source names exactly "
                            "one of pattern (with file) or glob")
                        bad = True
            if bad:
                continue
        if kind == "copy":
            files = cls.get("files")
            if not isinstance(files, list) or len(files) != 2:
                problems.append(
                    f"{label}: a copy class names exactly two files; "
                    "the class is not judged")
                continue
        if kind == "links":
            files = cls.get("files")
            if not isinstance(files, list) or not files:
                problems.append(
                    f"{label}: a links class names the files or globs "
                    "whose links it judges; the class is not judged")
                continue
        classes.append(cls)
    return classes, problems


def build_drift(root: Path, *, declarations: str = DECLARATIONS) -> Found:
    """Judge every restated fact the tree declares in its drift file."""
    if not root.is_dir():
        return _missing_root(root, "drift checking")
    decl_path = root / declarations
    if not decl_path.is_file():
        return Found(
            lines=[
                f"No drift declarations at {declarations} under {root}.",
                "The drift guard judges the restated facts a tree "
                "declares: a fact stated in more than one document, "
                "whose restatements must agree. This tree declares "
                "none, so nothing is guarded.",
                f"Declare the classes in {declarations} ([[class]] "
                "tables: kind value, set, copy or links, each naming "
                "its homes) and the guard will judge them.",
            ],
            status="INFO",
            fields={"declarations": declarations, "classes": 0, "drifted": 0},
        )
    try:
        raw = tomllib.loads(decl_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return Found(
            lines=[
                f"{declarations}: the declarations do not parse ({exc}); "
                "nothing was judged — a broken declaration must not "
                "read as a pass.",
            ],
            status="FAIL",
            fields={"declarations": declarations, "classes": 0, "drifted": 1},
        )
    classes, problems = _declaration_problems(raw)
    lines = [
        "# drift: restated facts",
        f"root: {root}",
        f"declarations: {declarations} ({len(classes)} class(es) judged"
        + (f", {len(problems)} refused at declaration" if problems else "")
        + ")",
    ]
    statements = 0
    for cls in classes:
        before = len(problems)
        read, agreed = _CHECKS[cls["kind"]](root, cls, problems)
        statements += read
        if len(problems) == before:
            lines.extend(agreed)
    for problem in problems:
        lines.append(f"DRIFT {problem}")
    lines.append(
        f"classes: {len(classes)}; statements read: {statements}; "
        f"drifted: {len(problems)}")
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "declarations": declarations,
            "classes": len(classes),
            "statements": statements,
            "drifted": len(problems),
        },
    )


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def drift(ctx) -> tuple[str, dict]:
    declared = getattr(ctx.args, "file", None)
    found = build_drift(
        _root(ctx),
        declarations=str(declared) if declared else DECLARATIONS,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
