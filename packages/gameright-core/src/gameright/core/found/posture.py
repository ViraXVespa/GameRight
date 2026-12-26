from __future__ import annotations
from pathlib import Path
from .roots import Found, _fail


# ---------------------------------------------------------------------------
# the posture stand-downs (issue #944): a governed surface whose tree's
# scenario block stands its act down answers with a named non-verdict —
# a first line stating the posture and what it disables, fields carrying
# the posture — never a failure, a silent skip, or a fabricated local
# answer. Each helper returns the stand-down Found, or None when the
# surface may proceed. A block the reader cannot read past (a posture
# value outside its states) refuses with the problem's own words.
# ---------------------------------------------------------------------------


def _posture_refusal(problem: str) -> Found:
    return _fail([problem], posture_problem=True)


def github_stand_down(root: Path, what: str, disables: str) -> Found | None:
    """The stand-down for a surface that reads or writes
    GitHub, under the ``local-git`` and ``none`` postures.
    ``what`` names the surface; ``disables`` names, in plain
    words, the act that does not run."""
    from .. import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if posture.source_control == "github":
        return None
    if posture.source_control == "local-git":
        line = (
            f"{what} stands down: this tree's source-control posture "
            f"is local-git — its board lives outside GitHub, so "
            f"{disables} does not run. Nothing was read from or "
            "written to a board."
        )
    else:
        line = (
            f"{what} stands down: this tree's source-control posture "
            f"is none — source control is off for this tree, so "
            f"{disables} does not run. Nothing was read from or "
            "written to a board."
        )
    return Found(
        lines=[line], status="INFO",
        fields={"posture": posture.source_control, "stood_down": True},
    )


def git_stand_down(root: Path, what: str, disables: str) -> Found | None:
    """The stand-down for a git-purpose surface under the
    ``none`` posture (under ``local-git`` and ``github``
    the surface works as it always has)."""
    from .. import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if posture.source_control != "none":
        return None
    line = (
        f"{what} stands down: this tree's source-control posture "
        f"is none — source control is off for this tree, so "
        f"{disables} does not run. The act needs git; local "
        "surfaces that do not are unaffected."
    )
    return Found(
        lines=[line], status="INFO",
        fields={"posture": posture.source_control, "stood_down": True},
    )


def read_only_stand_down(root: Path, what: str, act: str) -> Found | None:
    """The stand-down for an acting surface under the
    tree's read-only posture: the act is a write, and the
    tree is read-only."""
    from .. import scenarioprofile

    posture, problem = scenarioprofile.recorded_posture(root)
    if problem is not None:
        return _posture_refusal(problem)
    if not posture.read_only:
        return None
    line = (
        f"{what} stands down: this tree is read-only (the "
        f"scenario block records read_only: true), so {act} "
        "does not run. The surface's read form is unaffected; "
        "lift the setting in the block to act."
    )
    return Found(
        lines=[line], status="INFO",
        fields={"read_only": True, "stood_down": True},
    )
