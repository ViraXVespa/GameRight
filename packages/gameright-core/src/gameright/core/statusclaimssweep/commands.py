from __future__ import annotations
import json
import os
from pathlib import Path
from .. import statusactive, statusclaimboard, statusclaimdomain
from .. import statusclaims, statuspacket
from ..found import github_stand_down, read_only_stand_down
from .config import CONFIG_REL, load_config
from .sweep import ClaimsSweep
from .gh import Gh


def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read from the
    event payload the runner hands the command — the PR
    sweep's proven route for the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def _prepare(ctx, what: str, disables: str, acting: bool = True):
    """The two handlers' shared ground: (refusal, cfg,
    repo, gh, form, domain_read) — exactly one of the pair
    stands. Every
    refusal is plain words before any act: unreadable
    settings, no repo, no token, a broken status
    config, an off board. The tree's posture gates first
    (issue #944): under a non-GitHub source-control
    posture the surface stands down by name, and under
    the read-only posture an acting run stands down by
    name — the read (dry-run) form still prepares."""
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
                None, None, None, None, None,
            )
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"Claims sweep refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was swept.")
        return (("FAIL", {"state": "refused", "error": "bad-config"}), None, None, None, None, None)
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Claims sweep refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}), None, None, None, None, None)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "Claims sweep refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the sweep reads and acts "
            "through the GitHub API. Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}), None, None, None, None, None)
    config, problems = statuspacket.load_config(root)
    if problems:
        ctx.out.line(
            "Claims sweep refused: the status config cannot be read ("
            + "; ".join(problems) + "). Nothing was swept."
        )
        return (("FAIL", {"state": "refused", "error": "bad-status-config"}), None, None, None, None, None)
    watch = statuspacket.resolve_watch(config, statuspacket.DEFAULT_REQUESTER, [repo], "", "")
    if watch.claims_mode_for(repo) == "off":
        ctx.out.line(
            f"Claims check: {repo}'s claims mode is off in the status "
            "config, so the claims sweep does not act there — it stands "
            "named off here, and nothing was swept."
        )
        return (("PASS", {"state": "off", "repo": repo}), None, None, None, None, None)
    form = watch.claims_form_for(repo)
    domain_read = None
    if form == "assignment":
        # An assignment-form board is reconciled against
        # the domain layer's claim derivation or not at
        # all: a claims read that cannot open refuses the
        # run by name before any act — the sweep never
        # reconciles blind (issue #1460).
        try:
            domain_read = statusclaimdomain.open_read(watch.claims_domain)
        except statusclaimdomain.ReadProblem as exc:
            ctx.out.line(
                f"Claims sweep refused: the domain claims read cannot run ({exc}). "
                "Nothing was swept."
            )
            return (("FAIL", {"state": "refused", "error": "claims-unreadable"}), None, None, None, None, None)
        if domain_read is None:
            ctx.out.line(
                "Claims sweep refused: "
                f"{repo}'s claims form is assignment, and no domain claims "
                "leg is declared (`claims_domain:` in design/status.yaml) — "
                "the domain layer's claim derivation is the holder record the "
                "sweep reconciles against, so nothing was swept."
            )
            return (("FAIL", {"state": "refused", "error": "no-claims-leg"}), None, None, None, None, None)
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    return (None, cfg, repo, gh, form, domain_read)


def _summary(lines: list[str], repo: str, mode: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(f"## Claims {mode} ({repo})\n\n")
            handle.write("\n".join(lines) + "\n")
    except OSError:
        pass


def claims_sweep(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-sweep``:
    walk the repo's claim-carrying issues once, act and
    report per issue, and print the pass's record. The
    sweep's own failures refuse in plain words; the
    acts are the report, never the command's failure."""
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    refusal, cfg, repo, gh, form, domain_read = _prepare(
        ctx, "The claims sweep",
        "the sweep of the repo's claim-carrying issues",
        acting=not dry_run,
    )
    if refusal is not None:
        return refusal
    try:
        results = ClaimsSweep(
            gh, cfg, form=form, domain_read=domain_read, repo=repo
        ).sweep(dry_run=dry_run)
    except statusclaimdomain.ReadProblem as exc:
        ctx.out.line(f"Claims sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "claims-unreadable"}
    except RuntimeError as exc:
        ctx.out.line(f"Claims sweep failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    counts: dict[str, int] = {}
    acted: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        for part in what.split("+"):
            counts[part] = counts.get(part, 0) + 1
        if what not in ("clean", "held", "already-named"):
            acted.append(f"- #{number}: {what}")
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"Claims sweep over {repo}: {len(results)} claim-carrying "
        f"issue(s); {len(acted)} acted on{mode}."
    )
    _summary(
        [f"{len(results)} claim-carrying issue(s); {len(acted)} acted on{mode}."]
        + ([""] + acted if acted else []),
        repo, "sweep",
    )
    return "PASS", {
        "state": "swept",
        "repo": repo,
        "issues": len(results),
        "acted": len(acted),
        "dry_run": dry_run,
    }


def claims_event(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-event``:
    handle the one event the runner hands the command.
    Without an event payload there is nothing to
    handle, and the run refuses in plain words."""
    refusal, cfg, repo, gh, form, domain_read = _prepare(
        ctx, "The claims event",
        "the handling of the runner's event",
        acting=not _event_dry_run(),
    )
    if refusal is not None:
        return refusal
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    event_name = os.environ.get("GITHUB_EVENT_NAME") or ""
    if not path or not event_name:
        ctx.out.line(
            "Claims event refused: no event stands in the environment "
            "(GITHUB_EVENT_PATH and GITHUB_EVENT_NAME name it) — the "
            "handler runs on a runner's event, and there is nothing "
            "to handle without one."
        )
        return "FAIL", {"state": "refused", "error": "no-event"}
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        ctx.out.line(f"Claims event refused: the event payload cannot be read ({exc}). Nothing was handled.")
        return "FAIL", {"state": "refused", "error": "bad-event"}
    try:
        number, outcome = ClaimsSweep(
            gh, cfg, form=form, domain_read=domain_read, repo=repo
        ).handle_event(event_name, event)
    except statusclaimdomain.ReadProblem as exc:
        ctx.out.line(f"Claims event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "claims-unreadable"}
    except RuntimeError as exc:
        ctx.out.line(f"Claims event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    where = f"#{number}" if number else "the event"
    ctx.out.line(f"Claims event ({event_name}) on {repo}: {where}: {outcome}.")
    _summary([f"{where}: {outcome}."], repo, "event")
    return "PASS", {
        "state": "handled",
        "repo": repo,
        "issue": number or 0,
        "outcome": outcome,
    }
