from __future__ import annotations
import json
import shutil
import subprocess


# ---------------------------------------------------------------------------
# the gh seam — one `gh` call's stdout, or None on any failure; callers
# degrade, never crash. The roadmap drift read's discipline, held in
# exactly one place (issue #288): the status packet used to mirror
# these three functions by hand.
# ---------------------------------------------------------------------------


def _gh_on_path() -> bool:
    return shutil.which("gh") is not None


def _gh(*args: str) -> str | None:
    """One `gh` call's stdout, or None when the call fails for any
    reason — readers degrade to a plain-words INFO, never a crash
    and never a stack trace. Output is decoded with replacement,
    on the same never-raises contract as ``_git`` (issue #832):
    non-text bytes in a response must not raise UnicodeDecodeError
    inside the subprocess call."""
    try:
        result = subprocess.run(
            ["gh", *args], capture_output=True, text=True,
            errors="replace", timeout=60,
        )
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def _gh_json(*args: str) -> object | None:
    # Looked up on the facade, where callers and tests patch the
    # ``found._gh`` seam.
    from gameright.core import found

    out = found._gh(*args)
    if out is None:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None
