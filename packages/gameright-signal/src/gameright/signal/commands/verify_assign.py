from __future__ import annotations
import subprocess
from gameright.core.found import Found
from .common import _emit
from .verify import _fields, _repo_id, _refuse


def _run(argv, *, timeout=120):
    """One standing-tool invocation, answered whole —
    the platform acts' runner for a desk's hand, in
    the owner-notes consumer's form."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


_ASSIGNMENT = ("id", "entry_id", "repo", "number",
               "act", "acted_at", "address")
_CANDIDATE = ("entry_id", "issue_id", "repository_id",
              "repo", "number", "partial", "remainder",
              "outcome", "outcome_by", "outcome_note",
              "pull_request")


def _assignment_line(row):
    f = _fields(_ASSIGNMENT, row)
    return (f"{f['repo']}#{f['number']}"
            f" [{f['act']}] — {f['address']}")


def assign_cmd(ctx, action, db, repo) -> tuple[str, dict]:
    """The verification assignment (issue #1579,
    slice 4): `assign` cranks the standing
    candidates once — each issue whose newest entry
    carries an outcome no assignment stands for
    takes the platform act its outcome determines —
    and `assignments` reads the assignment record
    and the candidates standing unacted. The other
    acts stand in verify.py and the pools module;
    the split is the file cap's, the surface is
    one. The crank's platform acts run through the
    house's standing GitHub access from this
    process, as the assignment consumer's do from
    its runner."""
    from ..domainwrite import (
        verification_assignment, verification_assignments)

    repo_id = None
    if repo:
        repo_id = _repo_id(db, repo)
        if repo_id is None:
            return _refuse(
                ctx, f"no repository row stands "
                     f"for {repo}")
    try:
        if action == "assign":
            assigned, refused = (
                verification_assignment.assign_standing(
                    db, _run, repository_id=repo_id))
            lines = [
                f"{subject} [{act}] — {address}"
                for subject, act, address in assigned]
            lines += [f"refused: {line}"
                      for line in refused]
            if not lines:
                lines = ["no candidate stands unassigned"]
            return _emit(ctx, Found(
                lines=lines,
                status="FAIL" if refused else "PASS",
                fields={"ok": not refused,
                        "assigned": [
                            {"subject": s, "act": a,
                             "address": addr}
                            for s, a, addr in assigned],
                        "refused": refused}))
        rows = verification_assignments.assignments(
            db, repo_id)
        standing = verification_assignments.unassigned(
            db, repo_id)
        lines = [_assignment_line(r) for r in rows] or [
            "no assignment stands recorded"]
        lines.append(
            f"candidates standing unassigned:"
            f" {len(standing)}")
        for r in standing:
            f = _fields(_CANDIDATE, r)
            lines.append(
                f"  {f['repo']}#{f['number']} —"
                f" outcome {f['outcome']} by"
                f" {f['outcome_by']}")
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True,
                    "rows": [_fields(_ASSIGNMENT, r)
                             for r in rows],
                    "unassigned": len(standing)}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the verification act failed: {exc}"],
            status="FAIL", fields={"ok": False}))
