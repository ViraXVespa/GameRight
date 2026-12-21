"""Freshness of an attached GameRight MCP serve (issue #1665).

``server_info`` carries, in one call, the version the serve is
running and its distance from landed main. A checkout is that
checkout's HEAD against ``origin/main`` (the read does not fetch).
No checkout behind the running file means the installed build's
provenance. ``gameright doc mcp-fresh`` is the setup and walk form:
a stale serve is refused, or fast-forwarded when ``--refresh`` is
set, and the line names which. An unread version or distance is a
refusal. A refresh leaves the attached process on the code it
started with until it is started again and read again.

``serve_checkout`` is the measured checkout. Tests replace it.
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from . import __version__
from .found import _git

_FORMS = ("setup", "walk")
_DIST = "gameright-core"


def serve_checkout() -> Path | None:
    code, out, _err = _git(
        Path(__file__).resolve().parent, "rev-parse", "--show-toplevel"
    )
    text = out.strip()
    return Path(text) if code == 0 and text else None


def _prov(dist="", version="", via="absent", url="", commit="") -> dict:
    return {
        "dist": dist,
        "version": version or __version__,
        "via": via,
        "direct_url": url,
        "vcs_commit": commit,
    }


def _blank(version: str = "", error: str = "") -> dict:
    return {
        "version": version,
        "read": bool(version),
        "basis": "unread",
        "stale": None,
        "head": None,
        "origin_main": None,
        "behind": None,
        "ahead": None,
        "checkout": None,
        "provenance": _prov(version=version),
        "distance": "unread",
        "error": error,
    }


def _sha(text: object) -> str | None:
    if not isinstance(text, str):
        return None
    text = text.strip()
    if 7 <= len(text) <= 64 and all(c in "0123456789abcdefABCDEF" for c in text):
        return text
    return None


def _one(text: str) -> str:
    line = next((raw.strip() for raw in reversed(text.splitlines()) if raw.strip()), "")
    lowered = line.lower()
    if not line or "token" in lowered or "ghp_" in line or "github_pat" in line:
        return ""
    return line[:200]


def _rev(root: Path, ref: str) -> str | None:
    code, out, _err = _git(root, "rev-parse", "--verify", "--end-of-options", ref)
    return _sha(out) if code == 0 else None


def _count(root: Path, spec: str) -> int | None:
    code, out, _err = _git(root, "rev-list", "--count", spec)
    text = out.strip()
    return int(text) if code == 0 and text.isdigit() else None


def _public_url(url: str) -> str:
    if not url or len(url) > 500:
        return ""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.port:
        host = f"{host}:{parts.port}"
    netloc = host if parts.username or parts.password else parts.netloc
    return urlunsplit((parts.scheme, netloc, parts.path, "", ""))


def _provenance() -> dict:
    from importlib import metadata

    from .judge import _norm

    found = _prov()
    seen = False
    for dist in metadata.distributions():
        if _norm(str(dist.metadata.get("Name") or "")) != _DIST:
            continue
        try:
            raw = dist.read_text("direct_url.json") or ""
            data = json.loads(raw) if raw else {}
        except (OSError, UnicodeDecodeError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        seen = True
        if found["via"] == "absent":
            found["version"] = str(dist.version or "") or __version__
        url = str(data.get("url") or "")
        commit = _sha(str((data.get("vcs_info") or {}).get("commit_id") or ""))
        if url and not found["direct_url"]:
            found["direct_url"] = _public_url(url)
        if commit and not found["vcs_commit"]:
            found["vcs_commit"] = commit
        if (data.get("dir_info") or {}).get("editable"):
            found["via"] = "editable"
        elif found["via"] == "absent":
            found["via"] = "installed"
    if seen:
        found["dist"] = _DIST
    return found


def read_serve() -> dict:
    """The running serve's version and its distance from landed main."""
    version = __version__
    prov = _provenance()
    checkout = serve_checkout()
    record = _blank(version)
    record["read"] = True
    record["provenance"] = prov
    record["error"] = ""
    if checkout is None:
        record["basis"] = "install"
        record["stale"] = False
        record["distance"] = "provenance"
        return record
    record["basis"] = "checkout"
    record["checkout"] = str(checkout)
    head, main = _rev(checkout, "HEAD"), _rev(checkout, "origin/main")
    record["head"], record["origin_main"] = head, main
    if head is None or main is None:
        record["error"] = "the checkout's head or origin/main could not be read"
        return record
    behind, ahead = _count(checkout, f"{head}..{main}"), _count(checkout, f"{main}..{head}")
    if behind is None or ahead is None:
        record["error"] = "the distance from origin/main could not be read"
        return record
    record.update(behind=behind, ahead=ahead, stale=behind > 0, distance="commits")
    return record


def _fields(form: str, act: str, proceed: bool, record: dict) -> dict:
    stale = record.get("stale")
    behind = record.get("behind")
    return {
        "form": form,
        "act": act,
        "proceed": "true" if proceed else "false",
        "version": record.get("version") or "unread",
        "stale": {True: "true", False: "false"}.get(stale, "unread"),
        "behind": behind if isinstance(behind, int) else "unread",
    }


def _fact(record: dict) -> str:
    version = record.get("version")
    if record.get("basis") == "checkout" and record.get("distance") == "commits":
        return (
            f"version {version}, checkout, head {record.get('head')} "
            f"against origin/main {record.get('origin_main')}, "
            f"behind {record.get('behind')}, ahead {record.get('ahead')}"
        )
    prov = record.get("provenance") or {}
    return (
        f"version {version}, install, via {prov.get('via') or 'absent'}, "
        f"dist {prov.get('dist') or 'none'}, "
        f"provenance version {prov.get('version') or 'none'}, "
        f"commit {prov.get('vcs_commit') or 'none'}"
    )


def fast_forward(record: dict) -> tuple[bool, str]:
    """Fast-forward the checkout the serve named. A merge that does not move HEAD is not a refresh."""
    raw = record.get("checkout")
    if not isinstance(raw, str) or not raw or raw[:1] == "-":
        return False, "no checkout stands behind the serve, so nothing was fast-forwarded"
    root = Path(raw).expanduser()
    if not root.is_absolute() or not root.is_dir():
        return False, "the checkout the serve named is not a directory"
    code, out, err = _git(root, "-c", "core.editor=true", "merge", "--ff-only", "origin/main")
    if code != 0:
        return False, _one(err or out) or "the fast-forward did not land"
    head = _rev(root, "HEAD")
    if head is None or head == record.get("head"):
        return False, "origin/main was not fast-forwarded onto the checkout"
    return True, head


def apply_form(record, form, refresh=False, refresher=None):
    """Return ``(status, lines, fields)`` for one setup or walk read."""
    form = str(form or "")
    if form not in _FORMS:
        name = form or "form"
        return "FAIL", [f"{name}: refused", "the form is setup or walk"], _fields(name, "refused", False, record)
    if not record.get("read") or not record.get("version"):
        lines = [f"{form}: refused", "the version was not read, so the surface does not proceed"]
        if record.get("error"):
            lines.append(str(record["error"]))
        return "FAIL", lines, _fields(form, "refused", False, record)
    if record.get("distance") == "unread" or record.get("stale") is None:
        lines = [
            f"{form}: refused",
            f"version {record['version']} was read, and its distance from origin/main was not",
            "the surface does not proceed on a distance it has not read",
        ]
        if record.get("error"):
            lines.append(str(record["error"]))
        return "FAIL", lines, _fields(form, "refused", False, record)
    fact = _fact(record)
    if record.get("stale") and refresh and refresher is not None:
        ok, detail = refresher(record)
        if ok:
            lines = [
                f"{form}: refreshed",
                fact,
                "the checkout was fast-forwarded to origin/main",
                f"the checkout head is now {detail}",
                "the attached serve still carries the version it started with; "
                "start it again from the refreshed tree and read it again before proceeding",
            ]
            return "INFO", lines, _fields(form, "refreshed", False, record)
        return "FAIL", [f"{form}: refused", fact, "the refresh did not land", str(detail)], _fields(form, "refused", False, record)
    if record.get("stale"):
        lines = [f"{form}: refused", fact, "the serve is behind origin/main, so the surface does not proceed"]
        return "FAIL", lines, _fields(form, "refused", False, record)
    return "PASS", [f"{form}: read", fact, "the surface may proceed on the version it read"], _fields(form, "read", True, record)
