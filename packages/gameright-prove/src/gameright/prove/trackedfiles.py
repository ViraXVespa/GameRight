"""The repository's own files — the universe the size checks measure.

Only files the repository carries count: the tracked files plus
new files not yet added, and never an ignored file. Build copies
under ``packages/*/build/lib`` are ignored, so they are never
measured and a baseline record naming one is not a standing
entry (issue #1942). A tree git cannot list (no git, or not a
repository) falls back to the caller's own walk.
"""
from __future__ import annotations

import subprocess
from pathlib import Path


def _git(root: Path, *args: str, stdin: str | None = None) -> tuple[int, str]:
    try:
        done = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            input=stdin,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return done.returncode, done.stdout


def repo_files(root: Path) -> set[str] | None:
    """Root-relative paths (forward slashes) of the files the
    repository carries, or None when git cannot list them."""
    code, out = _git(
        root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"
    )
    if code != 0:
        return None
    top_code, top = _git(root, "rev-parse", "--show-prefix")
    prefix = top.strip() if top_code == 0 else ""
    files: set[str] = set()
    for rel in out.split("\0"):
        if not rel:
            continue
        if prefix and rel.startswith(prefix):
            rel = rel[len(prefix):]
        files.add(rel)
    return files


def untracked_records(root: Path, paths) -> set[str]:
    """Recorded baseline paths the repository does not carry:
    ignored paths (build copies), whether or not they stand on
    disk. A recorded path that is simply gone is not one of
    these — its discharge is an ordinary shrink."""
    listed = repo_files(root)
    if listed is None:
        return set()
    candidates = sorted(p for p in paths if p not in listed)
    if not candidates:
        return set()
    code, out = _git(
        root, "check-ignore", "-z", "--stdin", stdin="\0".join(candidates) + "\0"
    )
    if code not in (0, 1):
        return set()
    return {p for p in out.split("\0") if p}


def drop_uncarried(root: Path, payload):
    """A baseline payload without the entries naming files the
    repository does not carry (ignored build copies), and with
    each component total less the recorded bytes of those
    entries. The records themselves stay as written; only the
    reading leaves them out."""
    if not isinstance(payload, list):
        return payload
    paths = [
        e["path"] for e in payload
        if isinstance(e, dict) and isinstance(e.get("path"), str)
    ]
    dropped = untracked_records(root, paths)
    if not dropped:
        return payload
    import fnmatch

    gone = [
        e for e in payload
        if isinstance(e, dict) and e.get("path") in dropped
    ]
    out = []
    for entry in payload:
        if isinstance(entry, dict) and entry.get("path") in dropped:
            continue
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("component"), str)
            and isinstance(entry.get("bytes"), int)
        ):
            patterns = _component_patterns(root).get(entry["component"], ())
            less = sum(
                e["bytes"] for e in gone
                if isinstance(e.get("bytes"), int)
                and any(fnmatch.fnmatchcase(e["path"], pat) for pat in patterns)
            )
            if less:
                entry = {**entry, "bytes": entry["bytes"] - less}
        out.append(entry)
    return out


def _component_patterns(root: Path) -> dict:
    """{component: patterns} from the tree's declarations: the
    file-cap components in routes.yaml and the docs-size
    components in the prove ruleset."""
    found: dict = {}
    try:
        from gameright.core.found import file_components

        comps, problem = file_components(root)
        if not problem:
            for comp in comps:
                found[comp.name] = tuple(comp.patterns)
    except Exception:
        pass
    try:
        from .ruleset import prove_ruleset

        rules, problem = prove_ruleset(root)
        if rules and not problem:
            for name, patterns in rules.get("docs-size", {}).get("components", ()):
                found[name] = tuple(patterns)
    except Exception:
        pass
    return found
