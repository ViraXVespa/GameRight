from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import _subset_scan_problem, parse_routes
from gameright.core.doclayout import tree_path
from .constants import CM_MAP_FILE, CODE_MAP_FILE, Case, PROVE_CASES_FILE, _CM_ID_RE, _cases_problem
from .case import _case_entry


def prove_cases(root: Path) -> tuple[list[Case] | None, str]:
    """(cases, problem) for a tree's design/prove_cases.yaml.

    The cases in declaration order (declaration order is run
    order). cases is None when the tree carries no cases file —
    the reads then say so plainly. A present but unreadable or
    malformed file gives cases None and a plain-words problem:
    the reads refuse over it rather than judge a declaration
    the tree did not make."""
    path = tree_path(root, PROVE_CASES_FILE)
    if not path.exists():
        return None, ""
    if not path.is_file():
        return None, f"{PROVE_CASES_FILE} is a directory, not a file: no cases were read"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{PROVE_CASES_FILE} cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{PROVE_CASES_FILE} is not readable UTF-8 text"
    problem = _cases_problem(text)
    if problem:
        return None, f"{PROVE_CASES_FILE} is not readable prove cases: {problem}"
    data = parse_routes(text)
    for key in data:
        if key != "cases":
            return None, (
                f"{PROVE_CASES_FILE}: the top level declares "
                f"{key!r} — the only top-level key is 'cases', "
                "the mapping of case names to their settings"
            )
    declared = data.get("cases")
    if not isinstance(declared, dict):
        return None, (
            f"{PROVE_CASES_FILE}: 'cases' is {declared!r}, not a "
            "mapping of case names to settings"
            if "cases" in data
            else f"{PROVE_CASES_FILE}: no 'cases' mapping — the "
            "declaration declares its cases under a top-level "
            "'cases:' mapping of case names to their settings"
        )
    cases: list[Case] = []
    for case_id, spec in declared.items():
        case, problem = _case_entry(case_id, spec)
        if problem:
            return None, problem
        cases.append(case)
    return cases, ""


def _slugify(system: str) -> str:
    """A code-map system name in slug form: the name before
    any ` — ` description, lowercased, every run of
    non-alphanumerics collapsed to one hyphen — the form
    roadmap_rows.slugify derives (read here because
    gameright-prove carries no gameright-doc dependency;
    core's statusrows reads the same vocabulary the same
    way)."""
    name = system.split(" — ", 1)[0].strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def _cm_vocabulary(root: Path) -> tuple[list[str] | None, bool]:
    """(slugs, map_present): the CM- codemap's vocabulary —
    the row IDs of design/codemap.md's table (header
    ``| ID | Area | ...``), in the map's own order, slug
    form being the IDs' own form. The second declared form
    of the code map (issue #1473): a game tree carries its
    map in the CM- grammar, and the coverage read consumes
    it — the rows design docs cite by ID are the areas a
    case can stand for. Read in this module's light form,
    like the carried grammar's read below: rows whose
    first cell is no CM- ID are not rows of the map."""
    path = tree_path(root, CM_MAP_FILE)
    if not path.is_file():
        return None, False
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return None, True
    slugs: list[str] = []
    seen_header = False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            if seen_header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        if (
            not seen_header
            and cells[0].lower() == "id"
            and cells[1].lower() == "area"
        ):
            seen_header = True
            continue
        if not seen_header:
            continue
        slug = _slugify(cells[0])
        if _CM_ID_RE.match(cells[0]) and slug not in slugs:
            slugs.append(slug)
    return (slugs or None), True


def code_map_vocabulary(root: Path) -> tuple[list[str] | None, bool]:
    """(slugs, map_present): the code-map areas a tree
    declares, in the map's own order — the systems table's
    first cells, in slug form. slugs is None when no
    vocabulary can be read: no design/code-map.md
    (map_present False), or a map carrying no systems table
    a vocabulary can be read from (map_present True). A
    tree carrying its map in the CM- grammar instead
    (design/codemap.md, issue #1473) reads its vocabulary
    from that table's row IDs."""
    path = tree_path(root, CODE_MAP_FILE)
    if not path.is_file():
        return _cm_vocabulary(root)
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return None, True
    slugs: list[str] = []
    seen_header = False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        left, right = cells[0], cells[1]
        if left.lower() == "system" and "live" in right.lower():
            seen_header = True
            continue
        if not seen_header:
            continue
        if not left or set(left.replace("-", "")) == set():
            continue
        slug = _slugify(left)
        if slug and slug not in slugs:
            slugs.append(slug)
    return (slugs or None), True


def cases_map_problem(cases: list[Case], vocabulary: list[str]) -> str:
    """The first case whose covers names an area the tree's
    code map does not declare, as a plain-words problem, or
    ''. A case standing for an area that does not exist is a
    drift defect in the declaration, refused here rather
    than credited by the coverage read."""
    known = set(vocabulary)
    for case in cases:
        for slug in case.covers:
            if slug not in known:
                return (
                    f"{PROVE_CASES_FILE}: case {case.id!r} covers "
                    f"{slug!r}, which {CODE_MAP_FILE} does not "
                    "declare — the areas are "
                    f"{', '.join(vocabulary)}; name the area the "
                    "case stands for, or add its row to the map"
                )
    return ""
