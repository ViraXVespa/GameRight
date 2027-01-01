from __future__ import annotations
from datetime import date, datetime, timezone
from pathlib import Path
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    compose_door_fragments,
    parse_routes,
)
from .dbrecords import DbReadError, _db_moment_problem, _load_db_records
from .watch import Watch
from .configkeys import _iso
from .roadmapread import _section_from_records
from .roadmaprefusal import _summary_or_problem


def _db_board_records(
    issues: list, prs: list
) -> tuple[list[dict], list[dict]]:
    """View rows in the shape the window counter and the door
    axis already read from a GitHub list."""
    issue_records = []
    for row in issues:
        state = str(row.get("state") or "").lower()
        issue_records.append({
            "number": int(row["number"]),
            "title": str(row.get("title") or ""),
            "state": "OPEN" if state == "open" else "CLOSED",
            "createdAt": row.get("opened_at") or "",
            "closedAt": row.get("closed_at"),
            "body": str(row.get("body") or ""),
        })
    pr_records = []
    for row in prs:
        state = str(row.get("state") or "").lower()
        if state == "merged":
            gh_state = "MERGED"
        elif state == "closed":
            gh_state = "CLOSED"
        else:
            gh_state = "OPEN"
        pr_records.append({
            "number": int(row["number"]),
            "title": str(row.get("title") or ""),
            "state": gh_state,
            "createdAt": row.get("opened_at") or "",
            "mergedAt": row.get("merged_at"),
            "files": [
                {"path": str(path)} for path in (row.get("files") or [])
            ],
        })
    return issue_records, pr_records


def _db_axis(repo: str, documents: list, records: dict, section: dict):
    """(axis, problem) from the document view. Where a
    design database stands for the repo, the axis composes
    from the database's routes family (GR #3064) and the
    documents below are not consulted for the map; the
    rows leg stays on the landed code-map document either
    way. Otherwise the db read reads a landing, not a
    source: routes absent from the standing documents
    names the landing's absence, never
    "no map" — the silent case belongs to the source
    transports, whose reads establish absence (an answered
    listing, the checkout itself). A routes file that does
    not parse cannot answer the door counts, and that is a
    problem the same way."""
    from ..statusdoors import (
        DoorMap,
        build_axis,
        parse_codemap,
        read_routes_database,
    )

    by_path = {str(item.get("path")): item for item in documents}
    # The database form first (GR #3064): where a design
    # database stands for the repo, the axis composes from
    # the database's routes family — the rows leg stays on
    # the landed code-map document below, as it stands
    # today — and the provenance names the database. Where
    # none stands, the documents composition answers as it
    # always has, under this read's own provenance.
    db_routes, _db_note = read_routes_database(repo)
    if db_routes is not None:
        codemap = by_path.get("design/code-map.md")
        rows = (
            parse_codemap(str(codemap.get("body") or ""))
            if codemap is not None else None
        )
        axis, issue_addresses, pr_addresses = build_axis(
            DoorMap(db_routes, rows),
            {"source": "database"},
            records.get("issues") or [],
            records.get("prs") or [],
            section,
        )
        for entry in section["issues"]["new"] + section["issues"]["closed"]:
            entry["address"] = issue_addresses.get(entry["number"], "")
        for entry in section["prs"]["merged"] + section["prs"]["open"]:
            entry["address"] = pr_addresses.get(entry["number"], "")
        return axis, ""
    if "design/routes.yaml" not in by_path:
        return None, (
            f"db read for {repo}: design/routes.yaml has not "
            "landed in standing_status_documents, so the door "
            "counts cannot be read"
        )
    routes = parse_routes(str(by_path["design/routes.yaml"].get("body") or ""))
    if not isinstance(routes, dict) or not routes:
        return None, (
            f"db read for {repo}: design/routes.yaml in "
            "standing_status_documents could not be parsed, so "
            "the door counts cannot be read"
        )
    # The door fragments compose at this read too (GR #2474):
    # a landing's documents carry the fragments beside the
    # routes file, and the composition is the same helper the
    # source transports use. A landing carrying no fragment
    # documents reads exactly as it read before — the db read
    # reads a landing, and a fragment that has not landed is
    # the landing's state, named by the routes read above.
    fragments = [
        (
            Path(path).stem,
            str(item.get("body") or ""),
        )
        for path, item in sorted(by_path.items())
        if path.startswith("design/routes.d/") and path.endswith(".yaml")
    ]
    if fragments:
        routes, problem = compose_door_fragments(routes, fragments)
        if problem:
            return None, (
                f"db read for {repo}: {problem}, so the door "
                "counts cannot be read"
            )
    codemap = by_path.get("design/code-map.md")
    rows = (
        parse_codemap(str(codemap.get("body") or ""))
        if codemap is not None else None
    )
    axis, issue_addresses, pr_addresses = build_axis(
        DoorMap(routes, rows),
        {"source": "db"},
        records.get("issues") or [],
        records.get("prs") or [],
        section,
    )
    for entry in section["issues"]["new"] + section["issues"]["closed"]:
        entry["address"] = issue_addresses.get(entry["number"], "")
    for entry in section["prs"]["merged"] + section["prs"]["open"]:
        entry["address"] = pr_addresses.get(entry["number"], "")
    return axis, ""


def _db_roadmap(
    repo: str, documents: list, today: date,
    issue_states: dict[int, str], provenance: dict,
):
    """(section, note, read_failed) for the roadmap text in
    the document view. A listing that answered without
    design/roadmap.yaml omits the section. Empty text, or a
    text outside the summary subset, is a named failure of
    the roadmap read."""
    by_path = {str(item.get("path")): item for item in documents}
    if "design/roadmap.yaml" not in by_path:
        return None, "", False
    doc = by_path["design/roadmap.yaml"]
    text = str(doc.get("body") or "")
    if not text.strip():
        return None, (
            f"roadmap not read for {repo}: standing_status_documents "
            "carries design/roadmap.yaml with no text"
        ), True
    sha = doc.get("sha")
    head = {
        "source": "db",
        "database": provenance.get("database"),
        "read_at": provenance.get("read_at"),
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    section, note = _summary_or_problem(
        repo, text, today, issue_states, head=head
    )
    if note:
        return None, note, True
    assert section is not None
    section["db"] = {
        "database": provenance.get("database"),
        "read_at": provenance.get("read_at"),
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    return section, "", False


def _db_repo_section(
    watch: Watch, repo: str, since: datetime | None, moment: datetime,
):
    """(section, problem, issue_states, notes, roadmap_failed).

    The db transport never consults ``gh`` and never reuses a
    stamp. A view that cannot answer is a problem, and the
    caller keeps the watermark where it stands."""
    try:
        loaded = _load_db_records(watch, repo)
    except DbReadError as exc:
        return {}, str(exc), {}, [], False
    issues = loaded.get("issues") or []
    prs = loaded.get("prs") or []
    documents = loaded.get("documents") or []
    if not isinstance(issues, list) or not isinstance(prs, list) or not isinstance(documents, list):
        return {}, (
            f"db read for {repo}: the prepared views did not "
            "answer with issue, pull request, and document lists"
        ), {}, [], False
    if not documents:
        return {}, (
            f"db read for {repo}: standing_status_documents carries "
            "no design documents, so the roadmap and the door "
            "counts cannot be read"
        ), {}, [], False
    problem = _db_moment_problem(repo, issues, prs)
    if problem:
        return {}, problem, {}, [], False
    provenance = {
        "database": str(loaded.get("database") or ""),
        "read_at": str(loaded.get("read_at") or ""),
    }
    if not provenance["database"] or not provenance["read_at"]:
        return {}, (
            f"db read for {repo}: the domain database did not name "
            "itself and the time it was read"
        ), {}, [], False
    issue_records, pr_records = _db_board_records(issues, prs)
    section, issue_states = _section_from_records(
        repo, issue_records, pr_records, since
    )
    records = {"issues": issue_records, "prs": pr_records}
    axis, door_problem = _db_axis(repo, documents, records, section)
    if door_problem:
        return {}, door_problem, {}, [], False
    notes: list[str] = []
    roadmap, note, roadmap_failed = _db_roadmap(
        repo, documents, moment.date(), issue_states, provenance
    )
    section["read"] = "ok"
    section["db"] = dict(provenance)
    section["window"] = {
        "since": _iso(since) if since is not None else None,
        "until": _iso(moment),
        "baseline": since is None,
    }
    if axis is not None:
        section["doors"] = axis
    if roadmap is not None:
        section["roadmap"] = roadmap
    if note:
        notes.append(note)
    return section, "", issue_states, notes, roadmap_failed
