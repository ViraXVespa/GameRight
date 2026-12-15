"""The sweep's committed-file read (issue #676).

GitHub code search is blind to committed files — it
answered 0 for a class a clone+grep then found in four
files — so this read never goes near it: it greps a
local clone, the tip first and then every commit the
clone carries. History hits are reported, never
excised: rewriting history is its own governed act,
not this tool's.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .found import _git
from .sweepcore import Pattern




@dataclass
class FileHit:
    where: str  # "tip" or a commit sha
    path: str
    line: int
    pattern: Pattern
    content: str


def grep_clone(clone: Path, patterns: list[Pattern], history: bool) -> tuple[list[FileHit], str]:
    """(hits, problem): grep the clone's tip, and with
    ``history`` every commit in it, for every pattern.
    One git grep per ref carries all patterns at once;
    the pattern each line is attributed to is the first
    the line contains."""
    code, _, _ = _git(clone, "rev-parse", "--git-dir")
    if code != 0:
        return [], f"{clone} is not a git clone. --history reads a local clone of the repo."
    args = ["grep", "-n", "-F"]
    for pattern in patterns:
        args += ["-e", pattern.text]
    hits: list[FileHit] = []

    def collect(ref: str, where: str) -> str:
        code, out, _ = _git(clone, *args, ref, "--", timeout=300)
        if code not in (0, 1):  # 1 is grep's no-matches
            return f"git grep failed at {where} in {clone}"
        for raw in out.splitlines():
            # ref:path:line:content — the ref itself may
            # carry no colon (HEAD, a sha), the path may.
            rest = raw[len(ref) + 1:] if raw.startswith(ref + ":") else raw
            path, _, tail = rest.partition(":")
            lineno, _, content = tail.partition(":")
            for pattern in patterns:
                if pattern.text in content:
                    try:
                        hits.append(FileHit(where, path, int(lineno), pattern, content))
                    except ValueError:
                        pass
                    break
        return ""

    problem = collect("HEAD", "tip")
    if problem:
        return [], problem
    if history:
        code, out, _ = _git(clone, "rev-list", "--all", timeout=300)
        if code != 0:
            return [], f"git rev-list failed in {clone}"
        for sha in out.split():
            if sha == _tip_sha(clone):
                continue
            problem = collect(sha, sha)
            if problem:
                return [], problem
    return hits, ""


def _tip_sha(clone: Path) -> str:
    code, out, _ = _git(clone, "rev-parse", "HEAD")
    return out.strip() if code == 0 else ""
