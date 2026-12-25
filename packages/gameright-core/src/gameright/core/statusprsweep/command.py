from __future__ import annotations
import json
import os
from pathlib import Path
from ..found import github_stand_down, read_only_stand_down
from .config import CONFIG_REL, load_config
from .gh import Gh
from .sweep import PrSweep


def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read from the
    event payload the runner hands the command — the
    placeholder's proven route for the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def pr_sweep(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-sweep``: walk the
    repo's open PRs once, act and report per PR, and print
    the pass's record. The sweep's own failures (no repo,
    no token, unreadable settings, an API error) refuse
    in plain words; findings are the report, never the
    command's failure."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    for gate in (
        github_stand_down(
            root, "The PR sweep",
            "the sweep of the repo's open pull requests"),
        read_only_stand_down(
            root, "The PR sweep", "its acts on the board")
        if not dry_run else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return gate.status, {"state": state, **gate.fields}
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"PR sweep refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was swept.")
        return "FAIL", {"state": "refused", "error": "bad-config"}
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "PR sweep refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was swept."
        )
        return "FAIL", {"state": "refused", "error": "no-repo"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "PR sweep refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the sweep reads and acts "
            "through the GitHub API. Nothing was swept."
        )
        return "FAIL", {"state": "refused", "error": "no-token"}
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    try:
        results = PrSweep(gh, cfg).sweep(dry_run=dry_run)
    except RuntimeError as exc:
        ctx.out.line(f"PR sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    counts: dict[str, int] = {}
    findings: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        for part in what.split("+"):
            counts[part] = counts.get(part, 0) + 1
        if what != "clean":
            findings.append(f"- #{number}: {what}")
    blocked = (counts.get("blocked", 0) + counts.get("already-blocked", 0)
               + counts.get("block-held", 0))
    cure = counts.get("cure-ready", 0) + counts.get("already-cure-ready", 0)
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"PR sweep over {repo}: {len(results)} open PR(s); "
        f"{blocked} blocked, {cure} cure-ready{mode}."
    )
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as handle:
                handle.write(f"## PR sweep ({repo})\n\n")
                handle.write(
                    f"{len(results)} open PR(s); {blocked} blocked, "
                    f"{cure} cure-ready{mode}.\n"
                )
                if findings:
                    handle.write("\n" + "\n".join(findings) + "\n")
        except OSError:
            pass
    return "PASS", {
        "state": "swept",
        "repo": repo,
        "prs": len(results),
        "blocked": blocked,
        "cure_ready": cure,
        "dry_run": dry_run,
    }
