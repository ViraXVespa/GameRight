from __future__ import annotations
import json
import time
from pathlib import Path
from gameright.core.found import Found
from ..census import run_census
from ..finish import generate_handover
from ..gpuaccount import compute_account, render_account
from ..metrics import compute_measures, render_measures
from ..setup import (
    ONE_TOKEN_REASON, SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from ..sources import FileGates
from ..sources_live import GhBoardActs, GhGitHubSource
from .common import _emit, _journal_for, _split


def metrics_cmd(ctx) -> tuple[str, dict]:
    journal, config = _journal_for(ctx)
    signals: list[dict] = []
    inbox = getattr(ctx.args, "inbox", None) or config.get("inbox")
    if inbox and Path(inbox).is_file():
        for line in Path(inbox).read_text(encoding="utf-8").splitlines():
            if line.strip():
                signals.append(json.loads(line))
    census_result = None
    repos = _split(getattr(ctx.args, "repos", ""))
    if repos:
        census_result = run_census(GhGitHubSource(repos), repos)
    measures = compute_measures(journal, signals, census_result)
    journal.close()
    return _emit(ctx, Found(lines=render_measures(measures), status="PASS",
                            fields={"landings": measures["coordination_cost_per_landing"]["totals"]["landings"]}))


def _when(value, default: float) -> float:
    """A window bound: epoch seconds, or an ISO stamp (a naive
    stamp read as UTC)."""
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        from datetime import datetime, timezone
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.timestamp()


def gpu_account_cmd(ctx) -> tuple[str, dict]:
    """The GPU lane's account over a stated window (issue #1330):
    the fold over the journal's gpu.* events, with the queue's
    records as the lane's second source when a queue-state
    document (the live read's shape) is named."""
    from ..queue_source import snapshot_from_state
    journal, _config = _journal_for(ctx)
    events = [event for _seq, event in journal.read().events]
    journal.close()
    now = time.time()
    window_to = _when(getattr(ctx.args, "to", None), now)
    window_from = _when(getattr(ctx.args, "from", None),
                        window_to - 24 * 3600.0)
    queue_jobs = queue_results = standing_queued = None
    state_path = getattr(ctx.args, "queue_state", None)
    if state_path:
        snap = snapshot_from_state(
            json.loads(Path(state_path).read_text(encoding="utf-8")), now)
        queue_jobs, queue_results = snap.jobs, snap.done
        standing_queued = {entry.id for entry in snap.staged.values()} \
            | {job.id for job in snap.pending.values()}
    account = compute_account(events, window_from, window_to, now,
                              queue_jobs, queue_results, standing_queued)
    return _emit(ctx, Found(
        lines=render_account(account), status="PASS",
        fields={"window_seconds": account["card"]["seconds"],
                "productive_seconds": account["card"]["productive"],
                "background_seconds": account["card"]["background"],
                "waiting_seconds": account["waiting_seconds"]}))


def handover_cmd(ctx) -> tuple[str, dict]:
    repos = _split(getattr(ctx.args, "repos", ""))
    journal, _config = _journal_for(ctx)
    read = journal.read()
    gates = []
    gates_file = getattr(ctx.args, "gates", None)
    if gates_file:
        gates = FileGates(gates_file).gates()
    brief = generate_handover(
        GhGitHubSource(repos), repos, journal_events=read.events, gates=gates,
        sub_contact=getattr(ctx.args, "sub_contact", "") or "",
        worker=getattr(ctx.args, "worker", "") or "", now=time.time(),
    )
    journal.close()
    return _emit(ctx, Found(lines=brief.splitlines(), status="PASS", fields={"repos": len(repos)}))


def wake_script_cmd(ctx) -> tuple[str, dict]:
    """Generate one desk's wake hook (GR #1565): the generic
    script and the worker instruction, from the desk's
    registry entry in the typed store. The desk must stand
    registered with its chat — the hook's delivery field
    addresses that chat, and a hook for an unregistered desk
    would wake nobody, so the command refuses rather than
    generating a silent one."""
    from ..deliveries import wake_prompt, wake_script
    from ..typedstore import open_typed_store

    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    if not desk:
        return _emit(ctx, Found(lines=["name the desk (--desk)"],
                                status="FAIL", fields={"ok": False}))
    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    journal_ref = getattr(ctx.args, "journal", None)
    if deployment:
        config = load_deployment(deployment)
        # The store's home is the deployment's database: a
        # domain record names it under "domain" (GR #2037);
        # a journal-form record's reference names a file the
        # store's Postgres-only open refuses in contract form.
        journal_ref = config.get("journal") or config.get("domain")
    if not journal_ref:
        return _emit(ctx, Found(
            lines=["name a deployment (--deployment DIR) or a journal (--journal PATH)"],
            status="FAIL", fields={"ok": False}))
    store = open_typed_store(journal_ref)
    chat_id = store.desk_chat(desk)
    store.close()
    if not chat_id:
        return _emit(ctx, Found(
            lines=[f"the desk registry names no chat for {desk} — register the desk "
                   "in the typed store (typed_desks) before generating its wake hook"],
            status="FAIL", fields={"ok": False, "desk": desk}))
    endpoint = (getattr(ctx.args, "endpoint", None)
                or config.get("wake_endpoint")
                or "http://127.0.0.1:18790")
    token_file = getattr(ctx.args, "token_file", None)
    if not token_file and deployment:
        token_file = str(Path(deployment) / "orchestrator.token")
    if not token_file:
        return _emit(ctx, Found(
            lines=["name the token file the script reads (--token-file)"],
            status="FAIL", fields={"ok": False, "desk": desk}))
    script = wake_script(desk, endpoint, token_file)
    prompt = wake_prompt(desk)
    lines = [
        f"wake hook for {desk}: delivery addressed to chat {chat_id}",
        "--- hook script (the hook's script field) ---",
        *script.splitlines(),
        "--- worker instruction (the hook's prompt field) ---",
        prompt,
    ]
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"desk": desk, "chat_id": chat_id,
                                    "endpoint": endpoint}))
