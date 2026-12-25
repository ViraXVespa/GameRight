from __future__ import annotations
from .. import watchverdict
from .state import load_state, save_state, state_path


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    for line in lines:
        ctx.out.line(line)
    return "FAIL", {"error": error}


def _repo_pr(ctx) -> tuple[str, int, str]:
    """(repo, pr, problem) from the run's arguments."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    raw = getattr(ctx.args, "pr", 0) or 0
    try:
        pr = int(raw)
    except (TypeError, ValueError):
        return repo, 0, f"--pr {raw!r} is not a PR number."
    if not repo or "/" not in repo:
        return repo, pr, "the watch commands name a repo as OWNER/REPO (--repo)."
    if pr <= 0:
        return repo, pr, "the watch commands name a PR number (--pr)."
    return repo, pr, ""


def register(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch register``."""
    repo, pr, problem = _repo_pr(ctx)
    destination = str(getattr(ctx.args, "destination", "") or "").strip()
    if not problem and not destination:
        problem = "registration names where the settled event goes (--destination)."
    if problem:
        return _refusal(ctx, [f"watch register: {problem} Nothing was written."], "bad-registration")
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch register: {problem} Nothing was written."], "bad-state")
    branch = str(getattr(ctx.args, "branch", "") or "").strip()
    watchverdict.register(state, repo, pr, destination, branch)
    save_state(path, state)
    ctx.out.line(
        f"watching {repo} #{pr}: its settled CI event goes to {destination} "
        f"(state: {path})."
    )
    return "PASS", {"repo": repo, "pr": pr, "destination": destination}


def unregister(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch unregister``."""
    repo, pr, problem = _repo_pr(ctx)
    if problem:
        return _refusal(ctx, [f"watch unregister: {problem} Nothing was written."], "bad-registration")
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch unregister: {problem} Nothing was written."], "bad-state")
    if not watchverdict.unregister(state, repo, pr):
        return _refusal(
            ctx,
            [f"watch unregister: no registration stands for {repo} #{pr}; nothing was removed."],
            "not-registered",
        )
    save_state(path, state)
    ctx.out.line(f"no longer watching {repo} #{pr} (state: {path}).")
    return "PASS", {"repo": repo, "pr": pr}


def registrations(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch list``: the standing
    registrations and what has fired, read from the state
    file. Reads only."""
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch list: {problem}"], "bad-state")
    regs = state["registrations"]
    if not regs:
        ctx.out.line(f"no PRs are registered (state: {path}).")
    for entry in regs:
        branch = f" (branch {entry['branch']})" if entry.get("branch") else ""
        ctx.out.line(f"{entry['repo']} #{entry['pr']} -> {entry['destination']}{branch}")
    ctx.out.line(f"fired transitions on record: {len(state['fired'])}")
    return "INFO", {"registrations": len(regs), "fired": len(state["fired"])}
