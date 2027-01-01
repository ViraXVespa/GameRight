from __future__ import annotations
import base64
from pathlib import Path
from ..found import (
    ROUTES_FRAGMENT_DIR,
    _gh_json,
    compose_door_fragments,
    parse_routes,
    read_routes,
    routes_jobs,
)
from ..found.codemaprows import (
    ROWS_FRAGMENTS_REL,
    compose_rows_fragments,
    read_codemap_rows,
)
from .maps import CODEMAP_REPO_PATH, CODEMAP_ROWS_REPO_PATH, DoorMap, ROUTES_REPO_PATH, parse_codemap


def _github_file(repo: str, path: str) -> tuple[str | None, str | None, bool]:
    """(text, sha, answered) for one file on the repo's
    default branch through the contents API: text None
    when the call answered without a usable body (a 404
    answers None at the seam, as a failure does — the
    caller proves absence from a listing, never from this
    silence)."""
    blob = _gh_json("api", f"repos/{repo}/contents/{path}")
    if not isinstance(blob, dict):
        return None, None, blob is not None
    content = blob.get("content")
    if not isinstance(content, str) or (not content and blob.get("size")):
        return None, None, True
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, None, True
    sha = blob.get("sha")
    return text, sha if isinstance(sha, str) and sha else None, True


def _github_design_listing(repo: str) -> list[str] | None:
    """The names in the repo's design/ listing, or None
    when no listing answered — absence is only ever
    claimed from a listing that DID answer."""
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        return [
            str(e.get("name")) for e in listing
            if isinstance(e, dict) and e.get("name")
        ]
    root_listing = _gh_json("api", f"repos/{repo}/contents")
    if isinstance(root_listing, list):
        if all(
            not (isinstance(e, dict) and e.get("name") == "design")
            for e in root_listing
        ):
            return []
    return None


def _github_fragments(
    repo: str, routes: dict
) -> tuple[dict | None, str]:
    """(routes, note) with the repo's door fragments composed in
    (GR #2474), read through the contents API: the design/
    listing says whether design/routes.d stands; when it
    stands, the folder's listing and each fragment are
    fetched and composed through the same helper the
    checkout read's loader uses. A listing that does not
    answer fails the read in plain words — whether the tree
    declares fragment doors is a fact this read stands on,
    never a silence it reads as absence. (routes, "") when
    the composition stands; (None, note) when it does not."""
    names = _github_design_listing(repo)
    if names is None:
        return None, (
            f"door axis not read for {repo}: the GitHub read of "
            "design/ did not answer, so whether the tree declares "
            f"door fragments under design/{ROUTES_FRAGMENT_DIR} is "
            "unknown — the read is not stood on an unanswered listing"
        )
    if ROUTES_FRAGMENT_DIR not in names:
        return routes, ""
    listing = _gh_json(
        "api", f"repos/{repo}/contents/design/{ROUTES_FRAGMENT_DIR}"
    )
    if not isinstance(listing, list):
        return None, (
            f"door axis not read for {repo}: the GitHub read of "
            f"design/{ROUTES_FRAGMENT_DIR}/ did not answer, so the "
            "tree's door fragments cannot be composed"
        )
    fragments = []
    for entry in listing:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        if entry.get("type") != "file" or not isinstance(name, str):
            continue
        if not name.endswith(".yaml"):
            continue
        text, _sha, _answered = _github_file(
            repo, f"design/{ROUTES_FRAGMENT_DIR}/{name}"
        )
        if text is None:
            return None, (
                f"door axis not read for {repo}: the GitHub read "
                f"of design/{ROUTES_FRAGMENT_DIR}/{name} failed, "
                "so the tree's door fragments cannot be composed"
            )
        fragments.append((Path(name).stem, text))
    composed, problem = compose_door_fragments(routes, fragments)
    if problem:
        return None, f"door axis not read for {repo}: {problem}"
    return composed, ""


def _github_codemap_fragments(
    repo: str, head_text: str
) -> tuple[str | None, str]:
    """(text, note) with the repo's code-map row fragments
    composed into the rows head (GR #2493), read through the
    contents API in the door fragments' form: the design/
    listing says whether design/code-map-rows.d stands; when
    it stands, the folder's listing and each fragment are
    fetched and composed through the same helper the checkout
    read uses. A listing that does not answer fails the read
    in plain words — whether the tree declares row fragments
    is a fact this read stands on, never a silence it reads
    as absence. (head_text, "") when no fragments stand;
    (composed, "") when the composition stands; (None, note)
    when it does not."""
    names = _github_design_listing(repo)
    if names is None:
        return None, (
            f"door axis not read for {repo}: the GitHub read of "
            "design/ did not answer, so whether the tree declares "
            f"row fragments under {ROWS_FRAGMENTS_REL} is "
            "unknown — the read is not stood on an unanswered listing"
        )
    if "code-map-rows.d" not in names:
        return head_text, ""
    listing = _gh_json(
        "api", f"repos/{repo}/contents/{ROWS_FRAGMENTS_REL}"
    )
    if not isinstance(listing, list):
        return None, (
            f"door axis not read for {repo}: the GitHub read of "
            f"{ROWS_FRAGMENTS_REL}/ did not answer, so the "
            "tree's row fragments cannot be composed"
        )
    fragments = []
    for entry in listing:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        if entry.get("type") != "file" or not isinstance(name, str):
            continue
        if not name.endswith(".md"):
            continue
        text, _sha, _answered = _github_file(
            repo, f"{ROWS_FRAGMENTS_REL}/{name}"
        )
        if text is None:
            return None, (
                f"door axis not read for {repo}: the GitHub read "
                f"of {ROWS_FRAGMENTS_REL}/{name} failed, "
                "so the tree's row fragments cannot be composed"
            )
        fragments.append((Path(name).stem, text))
    composed, problem = compose_rows_fragments(head_text, fragments)
    if problem:
        return None, f"door axis not read for {repo}: {problem}"
    return composed, ""


def read_map_github(repo: str) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from GitHub: the map and its provenance when the read
    stands; (None, None, "") when the repo carries no
    routes.yaml — proven from a listing that answered, so
    the axis's absence is a fact, not a silence; (None,
    None, note) when the read failed or the routes cannot
    be parsed, the note naming why in plain words."""
    routes_text, routes_sha, _answered = _github_file(repo, ROUTES_REPO_PATH)
    if routes_text is None:
        names = _github_design_listing(repo)
        if names is not None and "routes.yaml" not in names:
            return None, None, ""
        return None, None, (
            f"door axis not read for {repo}: the GitHub read of "
            f"{ROUTES_REPO_PATH} failed (no network, or `gh` is "
            "not signed in)"
        )
    routes = parse_routes(routes_text)
    if not isinstance(routes, dict) or not routes:
        return None, None, (
            f"door axis not read for {repo}: {ROUTES_REPO_PATH} "
            "could not be parsed as routes"
        )
    routes, note = _github_fragments(repo, routes)
    if routes is None:
        return None, None, note
    codemap_text, codemap_sha, _a = _github_file(
        repo, CODEMAP_ROWS_REPO_PATH
    )
    if codemap_text is not None:
        codemap_text, note = _github_codemap_fragments(repo, codemap_text)
        if codemap_text is None:
            return None, None, note
    if codemap_text is None:
        codemap_text, codemap_sha, _a = _github_file(
            repo, CODEMAP_REPO_PATH
        )
    rows = parse_codemap(codemap_text) if codemap_text is not None else None
    info = _gh_json("api", f"repos/{repo}")
    ref = None
    if isinstance(info, dict) and isinstance(info.get("default_branch"), str):
        ref = info["default_branch"]
    provenance = {
        "source": "github",
        "ref": ref,
        "routes_sha": routes_sha,
        "codemap_sha": codemap_sha,
    }
    return DoorMap(routes, rows), provenance, ""


#: The repo the standing design database serves. Each
#: project that uses GameRight carries its own design
#: instance (statement 133); the instance standing in
#: this deployment is GameRight's — its corpus is
#: GameRight's design corpus, and its routes family is
#: GameRight's doors. The database-form reads below
#: answer for this repo alone: another repo's map is its
#: own project's, read through the standing transports
#: until its instance stands (DepthDriver's is
#: DD #3146's act, unseated). The identity stands
#: stated here because no record in the database or the
#: status config names it — a second instance's seating
#: is the act that generalizes this constant.
DESIGN_INSTANCE_REPO = "ViraXVespa/GameRight"


#: The routes piece's path in its corpus — the piece
#: whose fact records carry the map's sections.
ROUTES_PIECE_PATH = "design/routes.yaml"


def _designdb_layer():
    """(routes module, store module, problem) for the
    design database's read layer, reached under a
    guarded import (the guarded federation of GR #2937's
    settlement, on statuspacket/dbrecords.py's
    precedent): core never requires gameright-doc, and
    where the layer is not installed the problem names
    it in plain words. The import reaches the layer's
    stated read surface only — ``read_routes``,
    ``read_snapshot``, ``resolve_dsn``, ``connect`` —
    never its tables."""
    try:
        from gameright.doc.designdb import routes as db_routes
        from gameright.doc.designdb import store as db_store
    except ImportError:
        return None, None, (
            "the design database read layer (gameright-doc) "
            "is not installed"
        )
    return db_routes, db_store, ""


def _designdb_codemap_layer():
    """(codemap module, store module, problem) for the
    design database's codemap read surface (GR #3065),
    reached under the same guarded import as the routes
    layer: the read surface is ``composed_text`` — the
    rows rendered from the typed tables — never the
    tables themselves."""
    try:
        from gameright.doc.designdb import codemaprows as db_codemap
        from gameright.doc.designdb import store as db_store
    except ImportError:
        return None, None, (
            "the design database read layer (gameright-doc) "
            "is not installed"
        )
    return db_codemap, db_store, ""


def read_codemap_database(repo: str) -> tuple[str | None, str]:
    """(text, note): one repo's code-map rows composed
    from the design database's typed codemap tables
    (GR #3065) — the head piece's text plus the current
    rows, in the standing composition's form, ready for
    :func:`gameright.core.statusdoors.maps.parse_codemap`.
    The read answers only for the repo the standing
    design database serves; where the codemap family
    does not stand populated — the crossing not yet run
    for the instance — it carries no text, (None, \"\"),
    and the caller's standing transport answers: the
    interim form, stated here, not a silent second
    source."""
    if repo != DESIGN_INSTANCE_REPO:
        return None, ""
    db_codemap, db_store, problem = _designdb_codemap_layer()
    if db_codemap is None:
        return None, ""
    try:
        dsn = db_store.resolve_dsn()
    except db_store.DesignDbError:
        return None, ""
    try:
        conn = db_store.connect(dsn)
    except Exception:
        return None, ""
    try:
        return db_codemap.composed_text(conn), ""
    except Exception:
        return None, ""
    finally:
        conn.close()


def read_routes_database(
    repo: str,
) -> tuple[dict | None, str]:
    """(routes, note): one repo's routes as a parsed-form
    dict, composed from the design database (GR #3064,
    statement 115's consumption form) — the typed rows
    for the doors, the one typed section this read's
    consumers consume, and the database's own current
    fact records for the sections that stay fact-only
    (``doorless_systems`` among them): the typed/fact
    split is the database's internal stratum, not two
    sources, and no file is parsed on either leg.

    The read answers only for the repo the standing
    design database serves (:data:`DESIGN_INSTANCE_REPO`);
    for any other repo it carries no map — (None, "") —
    and the caller's standing transport answers. For the
    instance's repo, the database stands when the triple
    stands: the design DSN resolves (designdb's own
    resolution), the database answers, and the routes
    family stands populated. Where any leg fails the
    read is (None, note), the note naming why in plain
    words — a database that answers but stands
    unpopulated composes nothing, so a half-map never
    answers silently."""
    if repo != DESIGN_INSTANCE_REPO:
        return None, ""
    db_routes, db_store, problem = _designdb_layer()
    if db_routes is None:
        return None, (
            f"door axis not read for {repo}: {problem}, so "
            "no design database stands for it"
        )
    try:
        dsn = db_store.resolve_dsn()
    except db_store.DesignDbError as exc:
        return None, f"door axis not read for {repo}: {exc}"
    try:
        conn = db_store.connect(dsn)
    except Exception:
        return None, (
            f"door axis not read for {repo}: the design "
            "database did not open"
        )
    try:
        family = db_routes.read_routes(conn)
        snapshot = db_store.read_snapshot(conn)
    except Exception:
        return None, (
            f"door axis not read for {repo}: the design "
            "database did not answer"
        )
    finally:
        conn.close()
    doors_rows = family.get("doors") or []
    if not doors_rows:
        return None, (
            f"door axis not read for {repo}: the design "
            "database's routes family stands unpopulated, "
            "so no map composes from it"
        )
    paths = {
        piece.get("id"): piece.get("path")
        for piece in snapshot.get("pieces") or []
    }
    routes: dict = {}
    for fact in snapshot.get("facts") or []:
        if paths.get(fact.get("piece_id")) != ROUTES_PIECE_PATH:
            continue
        routes[str(fact.get("key"))] = fact.get("record")
    doors: dict[str, dict] = {}
    for row in doors_rows:
        doors[str(row.get("door"))] = {
            "file": str(row.get("file") or ""),
            "read_when": str(row.get("read_when") or ""),
            "systems": [
                str(s) for s in row.get("systems") or []
            ],
            "jobs": {
                str(job.get("job")): str(job.get("path") or "")
                for job in row.get("jobs") or []
            },
        }
    routes["doors"] = doors
    return routes, ""


def read_map_database(
    repo: str,
) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from the design database (GR #3064): the composed
    routes of :func:`read_routes_database`, with the
    code-map's rows composed from the database's typed
    codemap tables where that family stands populated
    (GR #3065) — the provenance then names the database
    as the rows' source whole, and no GitHub read rides
    the leg. Where the codemap family does not stand
    populated, the rows ride the standing GitHub leg —
    the fragments composed through it — and the
    provenance carries the rows' blob sha beside the
    database source: the interim form for an instance
    whose crossing has not run, stated here. (None,
    None, "") when this transport carries no map for
    the repo; (None, None, note) when the database form
    was the repo's to read and did not stand."""
    routes, note = read_routes_database(repo)
    if routes is None:
        return None, None, note
    codemap_text, _note = read_codemap_database(repo)
    if codemap_text is not None:
        rows = parse_codemap(codemap_text)
        return DoorMap(routes, rows), {"source": "database"}, ""
    codemap_text, codemap_sha, _a = _github_file(
        repo, CODEMAP_ROWS_REPO_PATH
    )
    if codemap_text is not None:
        codemap_text, note = _github_codemap_fragments(repo, codemap_text)
        if codemap_text is None:
            return None, None, note
    if codemap_text is None:
        codemap_text, codemap_sha, _a = _github_file(
            repo, CODEMAP_REPO_PATH
        )
    rows = parse_codemap(codemap_text) if codemap_text is not None else None
    provenance = {"source": "database", "codemap_sha": codemap_sha}
    return DoorMap(routes, rows), provenance, ""

def read_map_checkout(checkout: Path) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from a configured local checkout: (None, None, "")
    when the checkout carries no design/routes.yaml — the
    repo simply has no map; a note when a file stands but
    cannot be read or parsed."""
    routes_path = checkout / ROUTES_REPO_PATH
    if not routes_path.exists():
        return None, None, ""
    routes, problem = read_routes(routes_path)
    if routes is None:
        return None, None, (
            f"door axis not read: {problem}"
        )
    if not routes:
        return None, None, (
            f"door axis not read: {routes_path} could not be "
            "parsed as routes"
        )
    rows = None
    codemap_path = checkout / CODEMAP_ROWS_REPO_PATH
    if codemap_path.exists():
        # The rows may stand as fragments (GR #2493): the
        # composed text is the read, through the found layer's
        # composition, as every reader of the rows reads it.
        composed, _problem = read_codemap_rows(checkout)
        if composed is not None:
            rows = parse_codemap(composed)
    else:
        codemap_path = checkout / CODEMAP_REPO_PATH
        if codemap_path.exists():
            try:
                rows = parse_codemap(
                    codemap_path.read_text(encoding="utf-8-sig")
                )
            except (OSError, UnicodeDecodeError):
                rows = None
    provenance = {"source": "checkout", "checkout": str(checkout)}
    return DoorMap(routes, rows), provenance, ""
