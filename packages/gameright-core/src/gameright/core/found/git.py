from __future__ import annotations
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path


def _git(
    root: Path, *argv: str, timeout: int = 60
) -> tuple[int, str, str]:
    """Run one git command in ``root``: (exit code, stdout, stderr).

    The one git runner every GameRight module shares (issue #288 —
    the changelog, cisetup and status packet each carried a private
    copy with its own contract). It never raises: a spawn failure
    (no git on the path, a timeout) reads as exit code 1 with empty
    output, so callers degrade on the code instead of catching.
    Output is decoded with replacement (issue #832): a command
    whose output carries non-text bytes — a ``git show`` of a
    binary blob is the type case — must not escape this contract
    by raising UnicodeDecodeError inside the subprocess call.
    Callers that need to distinguish binary content from text
    read the bytes themselves and decode strictly.
    Callers whose copies measured with a shorter fuse pass
    ``timeout`` explicitly — the changelog's and the packet's
    read-only probes keep their 30 seconds that way.

    A tree whose scenario block states the source-control
    posture ``none`` (issue #944) refuses here, on the same
    degrade-on-the-code contract: git plumbing under that
    posture degrades exactly as it does on an unversioned tree.
    Git-purpose surfaces do not rely on this refusal — they
    stand down by name at their own surface (see
    ``git_stand_down`` below); this gate is the plumbing's
    line of defence, keyed on the called root's own block.
    """
    from .. import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is None and posture.source_control == "none":
        return (
            1,
            "",
            "git does not run under this tree's source-control "
            "posture (none, recorded in SETUP_NOTES.md)",
        )
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *argv],
            capture_output=True, text=True, errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return 1, "", ""
    return proc.returncode, proc.stdout, proc.stderr


def _ignored_paths(root: Path, rels: Iterable[str]) -> set[str]:
    """The paths among ``rels`` the tree's ignore rules keep
    out of the index (issue #1800).

    Read through ``git check-ignore`` in its index-aware
    form: a tracked path is never reported, however its name
    matches a pattern — the ignore rules bind the untracked
    alone — so the set this returns is exactly the set a
    ``git add`` naming every path at once would refuse over:
    a derived output standing unversioned under issue #1747's
    settled form (the baselines' JSON fold, the registry's
    machine-read catalogue, the showcase site) is reported,
    and every tracked surface beside it is not. A read git
    cannot give degrades to the empty set on the runner's
    standing contract: the caller stages as it staged before
    this read existed, and a refusal there reports itself as
    it always has.
    """
    rels = sorted(set(rels))
    if not rels:
        return set()
    _code, out, _err = _git(root, "check-ignore", "--", *rels)
    return {line for line in out.splitlines() if line}
