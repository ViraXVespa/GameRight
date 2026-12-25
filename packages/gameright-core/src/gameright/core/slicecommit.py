"""Generalized gameright slice commit: enforces a fresh passing gate and never pushes."""
from __future__ import annotations

from pathlib import Path

from .found import Found, _fail, _git, _pass, _root

FORBIDDEN_STAGED = ("_logs/", "session-plan.md", "session-context.md")
PROTECTED_BRANCHES = ("main", "master")


def _latest_edit_mtime(root: Path) -> float:
    """Newest mtime among modified or staged tracked files (excluding _logs/ and session cards)."""
    code, out, _ = _git(root, "status", "--porcelain")
    if code != 0:
        return 0.0
    newest = 0.0
    for raw in out.splitlines():
        if len(raw) < 4:
            continue
        rel = raw[3:].strip().split(" -> ")[-1].strip('"')
        if rel.startswith(FORBIDDEN_STAGED):
            continue
        p = root / rel
        if p.is_file():
            try:
                newest = max(newest, p.stat().st_mtime)
            except OSError:
                pass
    return newest


def _latest_passing_gate_mtime(root: Path) -> tuple[float, str]:
    """Return (mtime, job_name) of the newest PASS run recorded in _logs/*/index.txt."""
    logs_dir = root / "_logs"
    if not logs_dir.is_dir():
        return 0.0, ""
    best_mtime = 0.0
    best_job = ""
    for idx_file in logs_dir.glob("*/index.txt"):
        try:
            lines = idx_file.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        if not lines:
            continue
        parts = lines[0].split("\t")
        if len(parts) >= 2 and parts[1].strip().upper() == "PASS":
            try:
                mt = idx_file.stat().st_mtime
            except OSError:
                continue
            if mt > best_mtime:
                best_mtime = mt
                best_job = idx_file.parent.name
    return best_mtime, best_job


def build_commit(
    root: Path,
    message: str,
    message_file: str,
    gate_skipped: str,
    red_gate: str,
) -> Found:
    code, branch_out, _ = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if code != 0:
        return _fail(["slice commit: not inside a git worktree."], error="not-a-git-tree")
    branch = branch_out.strip()
    if branch in PROTECTED_BRANCHES:
        return _fail([f"slice commit: refusing to commit on protected branch {branch}."], error="protected-branch")

    code_s, staged_out, _ = _git(root, "diff", "--cached", "--name-only")
    if code_s != 0:
        return _fail(["slice commit: could not inspect staged files."], error="git-error")
    staged = [ln.strip() for ln in staged_out.splitlines() if ln.strip()]
    if not staged:
        return _fail(["slice commit: nothing staged to commit. Stage your changes with `git add` first."], error="nothing-staged")
    bad_staged = [s for s in staged if s.startswith(FORBIDDEN_STAGED)]
    if bad_staged:
        return _fail(
            ["slice commit: refusing to commit forbidden files: " + ", ".join(bad_staged)],
            error="forbidden-staged",
        )

    if not gate_skipped and not red_gate:
        edit_mt = _latest_edit_mtime(root)
        gate_mt, gate_job = _latest_passing_gate_mtime(root)
        if gate_mt <= 0.0:
            return _fail([
                "slice commit: no passing gate recorded in _logs/*/index.txt.",
                "Run `gameright prove` first, or pass --gate-skipped WHY or --red-gate LOGPATH to record an unverified/red commit honestly.",
            ], error="no-passing-gate")
        if edit_mt > gate_mt:
            return _fail([
                f"slice commit: edits are newer than the last passing gate ({gate_job}).",
                "Re-run `gameright prove` after your edits, or pass --gate-skipped WHY / --red-gate LOGPATH.",
            ], error="stale-gate")

    body = message.strip()
    if not body and message_file:
        mp = Path(message_file)
        mp = mp if mp.is_absolute() else (root / mp)
        if not mp.is_file():
            return _fail([f"slice commit: message file not found: {mp}"], error="missing-message-file")
        body = mp.read_text(encoding="utf-8-sig", errors="replace").strip()
    if not body:
        return _fail(["slice commit: pass --message TEXT or --message-file PATH."], error="no-message")

    trailers: list[str] = []
    if gate_skipped:
        trailers.append(f"Gate-Skipped: {gate_skipped.strip()}")
    if red_gate:
        trailers.append(f"Red-Gate: {red_gate.strip()}")
    if trailers:
        body = body + "\n\n" + "\n".join(trailers)

    c_code, c_out, c_err = _git(root, "commit", "-m", body)
    if c_code != 0:
        return _fail([f"slice commit: git commit failed: {(c_err or c_out).strip()}"], error="commit-failed")
    _, sha, _ = _git(root, "rev-parse", "--short", "HEAD")
    lines = [
        f"committed {sha.strip()} on {branch} ({len(staged)} file(s)).",
        "slice commit never pushes; run plain `git push` when authorized.",
    ]
    return _pass(lines, commit=sha.strip(), branch=branch, files=len(staged))


def commit_slice(ctx) -> tuple[str, dict]:
    """Handler for gameright slice commit."""
    args = ctx.args
    found = build_commit(
        _root(ctx),
        str(getattr(args, "message", "") or ""),
        str(getattr(args, "message_file", "") or ""),
        str(getattr(args, "gate_skipped", "") or ""),
        str(getattr(args, "red_gate", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
