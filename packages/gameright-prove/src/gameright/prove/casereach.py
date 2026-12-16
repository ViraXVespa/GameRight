"""prove selection — the reached set, derived from the
tree's code map over the change set (issue #747).

The run discipline this family borrows from Atlas ADE's
test stage, rebuilt over GameRight's own derivations (the
issue names the borrowable core: the discipline, not ADE's
hand-kept header graph): an always-run set denominated per
tree, a reached set derived from the code map over the
diff, one identical rerun of a failure with a pass on
rerun recorded as flaky, and reds that are red on the
base too carried rather than taxed. The always-run half
lives in the ruleset (``ruleset``: a check's `always`
denomination; a case's `when: ["*"]` route is its always
class) and the rerun / carried half in the runner
(``caserunner``); this module is the reached half.

A case declares the code-map areas it stands for
(``covers``); until now those areas earned it coverage
credit but selected nothing — selection was the case's
own hand-written route alone. The reached set closes
that: the code map says which area each path in the tree
belongs to, so a change set's paths name their areas,
and every case covering a reached area is selected
beside the routed ones. ADE's graph climbs callers a
fixed number of steps; the map-derived set needs no
climb and no step count — the map's rows already say
what stands where, and a change answers to the areas it
touches, whole. Where a tree carries no readable map,
nothing is reached: the map's own check names that
defect on its own surface, and selection here derives
nothing from a map it cannot read rather than guess.

The coverage read below mirrors the code map's own
resolution (gameright-doc's codemap module): a row's
file ticks resolved exactly — a bare tick inherits the
folder of the last full file tick before it, a folder
tick claims every path under it — never the spelling
tolerance the row lookups allow. It is read here, in
this package's own hand, because gameright-prove
carries no gameright-doc dependency (the same rule the
cases module's slug form already follows).
"""
from __future__ import annotations

import re
from pathlib import Path

from .cases import CODE_MAP_FILE, Case, _slugify


_TICK_RE = re.compile(r"`([^`]+)`")

# The suffixes a tick names a checkable file by — the
# code map's own list, mirrored (see the module
# docstring): a resolved tick with none of these names
# no file the coverage can claim a path for.
_FILE_SUFFIXES = (
    ".gd",
    ".tscn",
    ".json",
    ".py",
    ".html",
    ".cfg",
    ".yml",
    ".yaml",
)


def _posix(rel: str) -> str:
    p = rel.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _row_coverage(live: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """(files, folders) one map row's Live files cell
    claims: the resolved file ticks — a bare tick
    inherits the folder of the last full file tick
    before it, a bare tick before any full tick names
    nothing checkable, and a folder tick neither yields
    a file nor sets that folder context (the code map's
    listed-paths reading) — and the folder ticks, each
    claiming every path under it."""
    files: set[str] = set()
    folders: list[str] = []
    last_dir = ""
    for raw in _TICK_RE.findall(live):
        token = _posix(raw)
        if not token:
            continue
        if token.endswith("/"):
            folders.append(token)
            continue
        if "/" in token:
            last_dir = token.rsplit("/", 1)[0]
            resolved = token
        elif last_dir:
            resolved = f"{last_dir}/{token}"
        else:
            continue
        if resolved.endswith(_FILE_SUFFIXES):
            files.add(resolved)
    return frozenset(files), tuple(folders)


def code_map_coverage(
    root: Path,
) -> tuple[dict[str, tuple[frozenset[str], tuple[str, ...]]] | None, bool]:
    """(coverage, map_present): per code-map area, in the
    map's own order and slug form, the (files, folders)
    its row claims. coverage is None when no coverage can
    be read — no design/code-map.md (map_present False),
    or a map carrying no systems table a coverage can be
    read from (map_present True) — the vocabulary read's
    contract (cases.code_map_vocabulary), extended from
    the areas' names to the coverage the names stand
    for."""
    path = root / CODE_MAP_FILE
    if not path.is_file():
        return None, False
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return None, True
    coverage: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {}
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
        if slug and slug not in coverage:
            coverage[slug] = _row_coverage(right)
    return (coverage or None), True


def reached_areas(
    coverage: dict[str, tuple[frozenset[str], tuple[str, ...]]],
    changed: list[str],
) -> list[str]:
    """The areas a change set reaches, in the map's
    order: an area is reached when a changed path is one
    its row lists, or stands under one of its folder
    ticks. Coverage is by path, never by existence — a
    deleted file's path still names its area, which is
    the point: the cases standing for the area a change
    removed code from are exactly the ones the change
    must answer to."""
    return [
        slug
        for slug, (files, folders) in coverage.items()
        if any(
            path in files or any(path.startswith(d) for d in folders)
            for path in changed
        )
    ]


def reached_cases(
    cases: list[Case],
    coverage: dict[str, tuple[frozenset[str], tuple[str, ...]]],
    changed: list[str],
) -> tuple[list[Case], list[str]]:
    """(reached, areas): the cases the code map reaches
    from this change set — the ones whose covers name a
    reached area — in the universe's own order, with
    the areas that reached them. A derived case covers
    no area (casederive: which area a flow belongs to
    is what derivation cannot know), so derivation's
    cases are never reached this way: their route is
    their registry file, as it has always been."""
    areas = reached_areas(coverage, changed)
    area_set = set(areas)
    return [case for case in cases if area_set & set(case.covers)], areas
