from __future__ import annotations
import json
import os
from pathlib import Path
from ..found import GhLedgerError, github_stand_down, read_only_stand_down
from .client import SortClient
from .route import IssueRoute
from .sorter import IssueSort
from .config import CONFIG_REL, STATES, load_config
from .tables import Tables, load_tables


def _prepare(ctx, what: str, disables: str, acting: bool = True):
    """The handlers' shared ground: (refusal, cfg,
    repo, gh) — exactly one of the pair stands.
    Every refusal is plain words before any act:
    unreadable settings, no repo, no token. The tree's
    posture gates first (issue #944): under a non-GitHub
    source-control posture the surface stands down by
    name, and under the read-only posture an acting run
    stands down by name — the read (dry-run) form still
    prepares."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    for gate in (
        github_stand_down(root, what, disables),
        read_only_stand_down(root, what, "its acts on the board")
        if acting else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return (
                (gate.status, {"state": state, **gate.fields}),
                None, None, None,
            )
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"Issue sort refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was sorted.")
        return (("FAIL", {"state": "refused", "error": "bad-config"}), None, None, None)
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Issue sort refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}), None, None, None)
    try:
        gh = SortClient(repo)
    except GhLedgerError:
        ctx.out.line(
            "Issue sort refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the actors read and act "
            "through the GitHub API. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}), None, None, None)
    return (None, cfg, repo, gh)


def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read
    from the event payload the runner hands the
    command — the claims sweep's proven route for
    the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def _summary(lines: list[str], repo: str, mode: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(f"## Issue {mode} ({repo})\n\n")
            handle.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _tables_line(tables: Tables) -> str | None:
    if tables.vocabulary is None:
        return (
            "the board's code-map vocabulary could not be read, so "
            "no row acts were taken — the board's row organization "
            "is unverified, never clean."
        )
    return None


def issue_sort(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-sort``:
    walk the repo's open issues once, act and report
    per issue, and print the pass's record. The
    actors' own failures refuse in plain words; the
    acts are the report, never the command's
    failure."""
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue sort",
        "the sort of the repo's open issues",
        acting=not dry_run,
    )
    if refusal is not None:
        return refusal
    try:
        tables = load_tables(gh)
        results = IssueSort(gh, cfg, tables).sweep(dry_run=dry_run)
    except RuntimeError as exc:
        ctx.out.line(f"Issue sort failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    note = _tables_line(tables)
    if note:
        ctx.out.line(f"Issue sort over {repo}: {note}")
    acted: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        if what not in ("clean", "sorted"):
            acted.append(f"- #{number}: {what}")
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"Issue sort over {repo}: {len(results)} open issue(s); "
        f"{len(acted)} acted on{mode}."
    )
    _summary(
        [f"{len(results)} open issue(s); {len(acted)} acted on{mode}."]
        + ([""] + acted if acted else []),
        repo, "sort",
    )
    return "PASS", {
        "state": "sorted",
        "repo": repo,
        "issues": len(results),
        "acted": len(acted),
        "dry_run": dry_run,
    }


def issue_event(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-event``:
    handle the one event the runner hands the
    command. Without an event payload there is
    nothing to handle, and the run refuses in plain
    words."""
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue event",
        "the handling of the runner's event",
        acting=not _event_dry_run(),
    )
    if refusal is not None:
        return refusal
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    event_name = os.environ.get("GITHUB_EVENT_NAME") or ""
    if not path or not event_name:
        ctx.out.line(
            "Issue event refused: no event stands in the environment "
            "(GITHUB_EVENT_PATH and GITHUB_EVENT_NAME name it) — the "
            "handler runs on a runner's event, and there is nothing "
            "to handle without one."
        )
        return "FAIL", {"state": "refused", "error": "no-event"}
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        ctx.out.line(f"Issue event refused: the event payload cannot be read ({exc}). Nothing was handled.")
        return "FAIL", {"state": "refused", "error": "bad-event"}
    try:
        tables = load_tables(gh)
        number, outcome = IssueSort(gh, cfg, tables).handle_event(event_name, event)
    except RuntimeError as exc:
        ctx.out.line(f"Issue event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    where = f"#{number}" if number else "the event"
    ctx.out.line(f"Issue event ({event_name}) on {repo}: {where}: {outcome}.")
    _summary([f"{where}: {outcome}."], repo, "event")
    return "PASS", {
        "state": "handled",
        "repo": repo,
        "issue": number or 0,
        "outcome": outcome,
    }


def issue_route(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-route``:
    select a batch on the derived axes and route it
    to a desk. A dry run is the default posture —
    the membership is printed and nothing is
    posted; --execute performs the route."""
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue route",
        "the routing of the repo's open issues",
        acting=bool(getattr(ctx.args, "execute", False)),
    )
    if refusal is not None:
        return refusal
    dest = str(getattr(ctx.args, "to_desk", "") or "").strip()
    if not dest:
        ctx.out.line(
            "Issue route refused: no destination desk is named — "
            "pass --to-desk <desk>. Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "no-destination"}
    if cfg["desks"] and dest not in cfg["desks"]:
        ctx.out.line(
            f"Issue route refused: desk {dest!r} is not one of the "
            f"desks .github/issue-sort.yml declares "
            f"({', '.join(cfg['desks'])}). Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "unknown-desk"}
    sel = {
        "row": str(getattr(ctx.args, "row", "") or "").strip(),
        "door": str(getattr(ctx.args, "door", "") or "").strip(),
        "state": str(getattr(ctx.args, "state", "") or "").strip(),
        "desk": str(getattr(ctx.args, "desk", "") or "").strip(),
        "needs": str(getattr(ctx.args, "needs", "") or "").strip(),
    }
    if not any(sel.values()):
        ctx.out.line(
            "Issue route refused: the selection names no dimension — "
            "pass at least one of --row, --door, --state, --desk, "
            "--needs. Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "no-selection"}
    if sel["state"] and sel["state"] not in STATES:
        ctx.out.line(
            f"Issue route refused: state {sel['state']!r} is not in "
            f"the consolidated vocabulary ({', '.join(STATES)}). "
            "Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "unknown-state"}
    execute = bool(getattr(ctx.args, "execute", False))
    try:
        tables = load_tables(gh)
        if sel["row"] and tables.vocabulary is not None and sel["row"] not in tables.vocabulary:
            ctx.out.line(
                f"Issue route refused: row {sel['row']!r} names no "
                "row in the board's code-map rows. Nothing "
                "was routed."
            )
            return "FAIL", {"state": "refused", "error": "unknown-row"}
        members, named = IssueRoute(gh, cfg, tables).route(
            sel, dest, execute, emit=ctx.out.line
        )
    except RuntimeError as exc:
        ctx.out.line(f"Issue route failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    return "PASS", {
        "state": "routed" if execute else "dry-run",
        "repo": repo,
        "dest": dest,
        "members": len(members),
        "named": len(named),
    }
