from __future__ import annotations
import json
import re
from pathlib import Path
from ..found import Found, _root


FLOW_DIR_REL = "status-flow"


STAGING_KIND = "gameright-status-staging"


PR_REPORT_KIND = "gameright-status-pr-report"


FLOW_VERSION = 1


_SLUG_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _slug(name: str) -> str:
    """A requester or repo name as a file-name part: the
    name itself where it is already file-safe, its unsafe
    characters folded to dashes where it is not."""
    return _SLUG_RE.sub("-", name).strip("-") or "default"


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def staging_path(root: Path, requester: str) -> Path:
    return root / FLOW_DIR_REL / f"staging-{_slug(requester)}.json"


def pr_report_path(root: Path, requester: str, repo: str) -> Path:
    return (
        root / FLOW_DIR_REL
        / f"prs-{_slug(requester)}-{_slug(_display(repo))}.json"
    )


def report_path(root: Path, requester: str) -> Path:
    return root / FLOW_DIR_REL / f"report-{_slug(requester)}.md"


def _write_json(path: Path, data: dict) -> str:
    """Write one JSON file; "" on success, else the problem
    in plain words."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        return f"the file could not be written to {path} ({exc.strerror or exc})"
    return ""


def _refusal(requester: str, error: str, line: str) -> tuple[Found, None]:
    return Found(
        lines=[line], status="FAIL",
        fields={"requester": requester, "error": error},
    ), None
