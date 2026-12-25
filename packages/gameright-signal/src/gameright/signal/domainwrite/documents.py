from __future__ import annotations

"""**The flow law's record** — every writer in the shipped
signal system classified against the three ingress
points, in this layer's terms — stands on GR #1765's
face, as GR #1727's maintained record re-stated. This
module is the classification's built half; the writers
it names with no domain home (the staffing evaluation's
events, the question defaults, the figure pass's
corrections) stand named there with their ground, not
assumed away.

The draft's four open questions stand open: no writer
here builds a raw intake (the first question) — a
delivery is processed into domain rows in its own
transaction and not retained — and none of the other
three is touched.
"""


#: The design documents the status packet's db read
#: draws on (GR #1883): the roadmap text, the routes the
#: door counts derive from, and the code map the axis
#: reads beside them — the set the read names, stated
#: once here, where the writer that lands them stands.
#: The population leg lands the set whole; the push
#: trigger lands the members a delivery moves.
DESIGN_DOCUMENTS = (
    "design/roadmap.yaml",
    "design/routes.yaml",
    "design/code-map.md",
)


def upsert_repo_document(db, repository_id: int, path: str, body: str, *,
                         sha: str = "") -> int:
    """One design document for a repository, on its
    (repository, path) natural key (GR #1845). The body
    replaces the standing text, and ``read_at`` moves to
    the write. The status packet's db read draws the
    roadmap and the door map from the view over these
    rows."""
    row = db.execute(
        "INSERT INTO repo_documents (repository_id, path, body, sha)"
        " VALUES (%s, %s, %s, %s)"
        " ON CONFLICT (repository_id, path) DO UPDATE SET"
        " body = EXCLUDED.body, sha = EXCLUDED.sha, read_at = now()"
        " RETURNING id",
        (repository_id, str(path), str(body), str(sha or "")),
    ).fetchone()
    return int(row[0])


def remove_repo_document(db, repository_id: int, path: str) -> int | None:
    """A design document's removal (GR #1883): the row
    leaves the table, so the read over the view states
    the document absent — the form the read modes give a
    repository carrying no such document. Returns the
    removed row's id, or None where no row stood."""
    row = db.execute(
        "DELETE FROM repo_documents"
        " WHERE repository_id = %s AND path = %s RETURNING id",
        (repository_id, str(path)),
    ).fetchone()
    return int(row[0]) if row is not None else None


def design_paths_changed(payload: dict) -> tuple[list[str], list[str]]:
    """The design documents one push delivery moves, as
    (landed, removed) path lists (GR #1883): the union
    over the delivery's commits of their added and
    modified files, against its removed — a path both
    moved and removed in one push stands removed, the
    push's final word on it. Only a push to the
    repository's default branch carries the documents'
    standing form (the read modes read the default
    branch); a push to any other ref moves nothing here.
    A delivery naming no default branch states nothing
    this function can judge, and moves nothing."""
    repo = payload.get("repository") or {}
    default = str(repo.get("default_branch") or "")
    if not default or str(payload.get("ref") or "") != f"refs/heads/{default}":
        return [], []
    landed: set[str] = set()
    removed: set[str] = set()
    for commit in payload.get("commits") or []:
        if not isinstance(commit, dict):
            continue
        for key, acc in (("added", landed), ("modified", landed),
                         ("removed", removed)):
            for path in commit.get(key) or []:
                if str(path) in DESIGN_DOCUMENTS:
                    acc.add(str(path))
    landed -= removed
    return sorted(landed), sorted(removed)


def ensure_pull_request(db, repository_id: int, number: int) -> int:
    """The pull request row for a number, standing or
    created bare: the check write's ensure, which states
    nothing about the PR beyond its standing."""
    row = db.execute(
        "INSERT INTO pull_requests (repository_id, number) VALUES (%s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE"
        " SET number = EXCLUDED.number"
        " RETURNING id",
        (repository_id, int(number)),
    ).fetchone()
    return int(row[0])


def issue_id_for(db, repository_id: int, number: int) -> int | None:
    row = db.execute(
        "SELECT id FROM issues WHERE repository_id = %s AND number = %s",
        (repository_id, int(number)),
    ).fetchone()
    return int(row[0]) if row is not None else None
