from __future__ import annotations
import base64
from pathlib import Path
from ..found import _gh_json, parse_routes, routes_jobs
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
    codemap_text, codemap_sha, _a = _github_file(
        repo, CODEMAP_ROWS_REPO_PATH
    )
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


def read_map_checkout(checkout: Path) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from a configured local checkout: (None, None, "")
    when the checkout carries no design/routes.yaml — the
    repo simply has no map; a note when a file stands but
    cannot be read or parsed."""
    routes_path = checkout / ROUTES_REPO_PATH
    if not routes_path.exists():
        return None, None, ""
    try:
        routes_text = routes_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, None, (
            f"door axis not read: {routes_path} cannot be read "
            "as UTF-8 text"
        )
    routes = parse_routes(routes_text)
    if not isinstance(routes, dict) or not routes:
        return None, None, (
            f"door axis not read: {routes_path} could not be "
            "parsed as routes"
        )
    rows = None
    codemap_path = checkout / CODEMAP_ROWS_REPO_PATH
    if not codemap_path.exists():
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
