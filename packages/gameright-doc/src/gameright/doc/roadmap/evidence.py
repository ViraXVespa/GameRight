from __future__ import annotations
from pathlib import Path
from .. import codemap
from .. import roadmap_doors
from .. import roadmap_rows
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from gameright.core.doclayout import tree_path
from gameright.core.found.codemaprows import ROWS_REL, read_codemap_rows
from .constants import ROUTES_REL
from .model import Item
from .board_read import _read_concurrently


def _load_codemap(root: Path) -> list[codemap.Row] | None:
    """The tree's code-map rows, or None when the tree carries
    no code-map rows — the row axis's own absence, which
    degrades the axis (named on the output) rather than the
    derivation. The rows stand on the map's source (GR
    #2027): the authored rows file where the tree carries
    the source/render split, else the map file itself —
    the codemap package's own keying names the file."""
    path = codemap.map_source_path(root)
    if not path.is_file():
        return None
    if codemap.map_source_rel(root) == ROWS_REL:
        # The rows may stand as fragments (GR #2493): the
        # composed text is the read. A composition the found
        # layer refuses degrades this axis as an unreadable
        # map does — the refusal itself is the code-map
        # check's to name, on its own board line.
        text, problem = read_codemap_rows(root)
        if problem or text is None:
            return None
        return codemap.parse_rows(text)
    try:
        return codemap.parse_rows(path.read_text(encoding="utf-8"))
    except OSError:
        return None


def _load_doors(
    root: Path,
) -> tuple[
    list[roadmap_doors.Door],
    tuple[str, ...],
    tuple[roadmap_doors.ExternalSystem, ...],
    list[str],
    str,
]:
    """(doors, doorless systems, external systems, declaration
    problems, reason) — the tree's doors from
    design/routes.yaml, read through core's routes reader
    (the one subset parser every routes consumer shares).
    The reason is "" when the file parsed; when it is absent
    or unreadable the doors come back empty and the reason
    names why, in plain words — the door axis degrades on it
    the way the row axis degrades on a missing code-map."""
    path = tree_path(root, ROUTES_REL)
    if not path.is_file():
        return [], (), (), [], f"no {ROUTES_REL} in this tree"
    data, problem = read_routes(path)
    if data is None:
        return [], (), (), [], problem
    doors, problems = roadmap_doors.parse_doors(data)
    doorless, doorless_problems = roadmap_doors.parse_doorless(data)
    external, external_problems = roadmap_doors.parse_external(data)
    return (
        doors,
        doorless,
        external,
        problems + doorless_problems + external_problems,
        "",
    )


def _load_join(
    root: Path,
) -> tuple[roadmap_doors.Join | None, list[roadmap_doors.Door]]:
    """(join, doors) for the tree's declared row→door join:
    the join built from the routes data and the code-map, or
    None when either record is missing or the routes file
    cannot be read — a tree without the records has no join
    to consult, which is a different fact from a declared
    join with problems (the Join object carries those)."""
    map_rows = _load_codemap(root)
    if not map_rows:
        return None, []
    doors, doorless, external, problems, reason = _load_doors(root)
    if reason:
        return None, []
    return (
        roadmap_doors.build_join(
            doors, doorless, map_rows, problems, external
        ),
        doors,
    )


def _read_closing_prs(
    repo: str,
) -> dict[int, tuple[int, list[str]]] | None:
    """issue number → (PR number, its file paths) for every
    merged PR that closes an issue, in ONE read — the measured
    half of the row axis. None when the read cannot run (the
    axis degrades to predicted-only, named on the output)."""
    try:
        raw = _gh_json(
            "pr", "list", "--repo", repo, "--state", "merged",
            "--limit", "1000", "--json",
            "number,files,closingIssuesReferences",
        )
    except Exception:
        return None
    if not isinstance(raw, list):
        return None
    out: dict[int, tuple[int, list[str]]] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        files = [
            f["path"] for f in entry.get("files") or []
            if isinstance(f, dict) and f.get("path")
        ]
        for ref in entry.get("closingIssuesReferences") or []:
            if isinstance(ref, dict) and isinstance(ref.get("number"), int):
                out[ref["number"]] = (entry.get("number") or 0, files)
    return out


def _row_evidence(
    repo: str,
    nums: list[int],
    records: dict[int, dict],
    map_rows: list[codemap.Row] | None,
    prs: dict[int, tuple[int, list[str]]] | None,
    *,
    predictions: dict[int, "roadmap_rows.Prediction | None"] | None = None,
) -> dict[int, roadmap_rows.IssueRow]:
    """Each cited issue's row evidence: its `row:` cache label
    (from the board record), its recorded prediction (one view
    read per issue — body plus comments), and its measured row
    (from its closing PR's files, when the PR read ran, the
    issue has one, and a code-map stands to measure against).
    A view that cannot be read leaves the prediction absent —
    the miss report never calls an unreadable record a
    missing one.

    The views fetch concurrently, keyed by number (issue
    #1676). When `predictions` stands — the derivation is
    standing on a board snapshot — the recorded predictions
    come from the snapshot instead and no view is read at
    all: the snapshot is the one board read, whole."""
    views: dict[int, object] = {}
    if predictions is None:
        def _view(num):
            return _gh_json(
                "issue", "view", str(num), "--repo", repo,
                "--json", "body,comments",
            )

        views = {
            num: raw
            for num, raw in zip(nums, _read_concurrently(_view, nums))
        }
    out: dict[int, roadmap_rows.IssueRow] = {}
    for num in nums:
        ev = roadmap_rows.IssueRow(num=num)
        for name in records.get(num, {}).get("labels", set()):
            if name.startswith("row:") and len(name) > 4:
                ev.label_slug = name[4:]
        if predictions is not None:
            ev.prediction = predictions.get(num)
        else:
            view = views.get(num)
            if isinstance(view, dict):
                comments = [
                    c.get("body") or ""
                    for c in view.get("comments") or []
                    if isinstance(c, dict)
                ]
                ev.prediction = roadmap_rows.find_prediction(
                    view.get("body") or "", comments
                )
        if prs is not None and num in prs and map_rows:
            pr_num, files = prs[num]
            ev.pr = pr_num
            slug, sats = roadmap_rows.measured_row(files, map_rows)
            ev.measured_slug = slug
            ev.measured_satellites = sats
        out[num] = ev
    return out


def _cite_label(it: Item) -> str:
    """An item's citation as a short label for read reports:
    `issue 12, 13` for a field citation, `cites #728` for an
    item that cites only in prose."""
    if it.issue:
        return f"issue {it.issue}"
    return "cites " + ", ".join(f"#{n}" for n in it.cited_issues)


def _door_evidence(
    repo: str,
    cited: list[int],
    evidence: dict[int, roadmap_rows.IssueRow],
    prs: dict[int, tuple[int, list[str]]] | None,
    doors: list[roadmap_doors.Door],
) -> dict[int, roadmap_doors.IssueDoor]:
    """Each cited issue's door evidence, from the same two
    witnesses the row evidence already read: its closing PR's
    files (the measured door — the door whose design doc the
    diff amended) and its recorded prediction (the predicted
    door, from the record's `door:` exception line; any other
    exception line is the issue's exception class, not a
    door). No second read: the PR list and the issue views
    are the row axis's own."""
    out: dict[int, roadmap_doors.IssueDoor] = {}
    for num in cited:
        ev = roadmap_doors.IssueDoor(num=num)
        if prs is not None and num in prs:
            name, sats = roadmap_doors.measured_door(prs[num][1], doors)
            ev.measured_door = name
            ev.measured_satellites = sats
        pred = evidence[num].prediction
        if pred is not None and pred.kind == "none":
            ev.predicted = roadmap_doors.predicted_door(pred.reason)
            if ev.predicted is None:
                ev.exception = pred.reason
        out[num] = ev
    return out
