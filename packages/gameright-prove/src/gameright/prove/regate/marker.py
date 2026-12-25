from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from gameright.core.found import Found, _git, _root
from ..diffprove import _changed_paths, prove_diff


MARKER_NAME = "gameright-regates.json"


def _marker_path(root: Path) -> Path | None:
    code, out, _err = _git(root, "rev-parse", "--git-path", MARKER_NAME)
    if code != 0:
        return None
    path = Path(out.strip())
    return path if path.is_absolute() else root / path


def _read_marker(root: Path) -> tuple[str, str, str]:
    """(ref, main, problem) for the tree's re-gate marker.
    An absent marker is empty points and no problem; a
    present one that cannot be read is a problem in
    plain words — never a silent reset. A marker written
    before the main point was recorded carries an empty
    main: readable, but its span cannot be separated."""
    path = _marker_path(root)
    if path is None or not path.is_file():
        return "", "", ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return "", "", (
            f"the re-gate marker at {path} cannot be read as its "
            "written shape (a JSON object carrying a ref). Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    if not isinstance(data, dict) or not str(data.get("ref") or ""):
        return "", "", (
            f"the re-gate marker at {path} carries no ref. Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    return str(data["ref"]), str(data.get("main") or ""), ""


def _write_marker(root: Path, head: str, main: str, range_spec: str) -> bool:
    """Advance the marker to a green verdict's head, with
    the main point the verdict was gated against. A failed
    write returns False and the caller says so — the
    verdict stands, the next run simply re-earns the
    scoping."""
    marker = _marker_path(root)
    if marker is None:
        return False
    try:
        marker.write_text(
            json.dumps(
                {
                    "ref": head,
                    "main": main,
                    "at": datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    "range": range_spec,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    except OSError:
        return False
    return True


SHARED_PREFIXES = ("changelog/unreleased/", "design/baseline-growth.d/")


SHARED_FILES = ("design/baseline-growth.json",)


def _is_shared(path: str) -> bool:
    """A gate-sensitive shared surface (issue #1544): a
    surface every change writes into the same pool — the
    changelog fragments and the growth ledgers — so a
    main advance that touches one intersects every
    standing branch, whatever its own change names."""
    return path in SHARED_FILES or path.startswith(SHARED_PREFIXES)


def separate(
    delta: list[str], main_paths: list[str], branch_paths: list[str]
) -> tuple[list[str], list[str], list[str]]:
    """The delta's separation (issue #1544), from the three
    path sets alone: (the branch's own advance, the
    intersection, the shared surfaces main's advance
    touched). The branch's advance is what the delta
    holds that main's advance does not explain; the
    intersection is what main's advance shares with the
    branch's own change — its standing span against
    current main — plus every shared surface main
    touched, which intersects by construction."""
    main_set = set(main_paths)
    shared = sorted(path for path in main_set if _is_shared(path))
    intersection = sorted((main_set & set(branch_paths)) | set(shared))
    advance = sorted(set(delta) - main_set)
    return advance, intersection, shared


def _resolve(root: Path, ref: str) -> str:
    if not ref:
        return ""
    code, out, _err = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return out.strip() if code == 0 else ""


def _is_ancestor(root: Path, ancestor: str, head: str) -> bool:
    code, _out, _err = _git(root, "merge-base", "--is-ancestor", ancestor, head)
    return code == 0


def _ref_resolves(root: Path, ref: str) -> bool:
    code, _out, _err = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return code == 0


def _separation(
    root: Path,
    since: str,
    marker_main: str,
    main_ref: str,
    head: str,
) -> tuple[list[str], list[str], list[str], list[str]] | None:
    """The delta's separation, or None when it cannot
    stand: the marker's main point must resolve and
    descend into the current main, the current main must
    stand merged into HEAD, and every path set must
    read. Returns (delta, advance, intersection, shared)
    — see `separate` for the sets' meanings."""
    main_sha = _resolve(root, main_ref)
    if not marker_main or not main_sha:
        return None
    if not _is_ancestor(root, marker_main, main_sha):
        return None
    if not _is_ancestor(root, main_sha, head):
        return None
    if not _is_ancestor(root, since, head):
        return None
    delta = _changed_paths(root, f"{since}...HEAD")
    main_paths = _changed_paths(root, f"{marker_main}..{main_sha}")
    branch_paths = _changed_paths(root, f"{main_ref}...HEAD")
    if delta is None or main_paths is None or branch_paths is None:
        return None
    advance, intersection, shared = separate(delta, main_paths, branch_paths)
    return delta, advance, intersection, shared
