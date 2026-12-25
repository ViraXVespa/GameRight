from __future__ import annotations
import json
import time
from pathlib import Path
from gameright.core.found import Found
from ..setup import (
    ONE_TOKEN_REASON, SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from ..resourcequeue import QueueConfig, QueueRefusal, ResourceQueue
from .common import _emit, _journal_for, _split


def gh_access_cmd(ctx) -> tuple[str, dict]:
    """The GitHub access token's standing read (GR #1586,
    ghaccess.py): the setup route's verification act for the
    token component — the host's access classified from
    `gh auth status` plus one bounded read per watched repo
    (the deployment's declared repos, or --repos). The named
    state stands in the output whatever the host's standing;
    the token's value is never read — the account login is
    the most the read names."""
    from ..ghaccess import read_access, render_access

    deployment = getattr(ctx.args, "deployment", None)
    if deployment:
        config = load_deployment(deployment)
        repos = [str(repo) for repo in config.get("repos", [])]
    else:
        repos = _split(getattr(ctx.args, "repos", ""))
    read = read_access(repos)
    return _emit(ctx, Found(
        lines=render_access(read),
        status="PASS" if read.state == "standing" else "FAIL",
        fields={
            "state": read.state,
            "account": read.account,
            "repos_read": list(read.read_back),
            "repos_unreadable": list(read.unreadable),
            "ok": read.state == "standing",
        },
    ))


def figcheck_cmd(ctx) -> tuple[str, dict]:
    """One run of the standing figure reconciliation pass
    (GR #1539–#1542, figcheck.py): the served record's figures
    compared against their primaries — the runtime's live seat
    record, the queue's own snapshot, the journal's own count.
    A report run appends nothing; under --apply the cycle's
    emission lands in the journal: the queue figures'
    corrections, one reconcile.diverged per standing
    divergence, and the queue read's own standing. The pass
    writes no receipt for its own cycle (GR #1728)."""
    from .. import statefold
    from ..figcheck import evaluate_figcheck, figcheck_events
    from ..queue_model import QueueConfig
    from ..queue_source import DictQueueSource, LiveQueueSource
    from ..runtime_source import SessionFilesSource

    journal, config = _journal_for(ctx)
    now = time.time()
    try:
        pairs = journal.read_window(now - 86400.0).events
        journal_total = journal.count()
    except Exception as exc:  # the journal itself unreadable: named, never a zero
        journal.close()
        return _emit(ctx, Found(
            lines=[f"the journal cannot be read: {exc}"],
            status="FAIL", fields={"ok": False}))
    if hasattr(journal, "state_record"):
        _latest, record = journal.state_record(now)
    else:
        record = statefold.build_record(
            pairs, now=now, samples=[], journal_total=journal_total)
    runtime_root = getattr(ctx.args, "runtime_root", None) \
        or config.get("agents_root") or str(Path.home() / "agents")
    runtime_records = None
    if Path(runtime_root).is_dir():
        try:
            runtime_records = SessionFilesSource(runtime_root).workers()
        except Exception:
            runtime_records = None
    queue_facts = config.get("queue") if isinstance(
        config.get("queue"), dict) else {}
    queue_source = None
    queue_config = QueueConfig()
    queue_state_path = getattr(ctx.args, "queue_state", None)
    if queue_state_path:
        try:
            queue_source = DictQueueSource(json.loads(
                Path(queue_state_path).read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            journal.close()
            return _emit(ctx, Found(
                lines=[f"the queue-state document at {queue_state_path} "
                       f"cannot be read: {exc}"],
                status="FAIL", fields={"ok": False}))
    else:
        queue_config = QueueConfig(
            host=getattr(ctx.args, "queue_host", None)
            or queue_facts.get("host", ""),
            queue_dir=getattr(ctx.args, "queue_dir", None)
            or queue_facts.get("queue_dir", ""),
            ssh_config=getattr(ctx.args, "queue_ssh_config", None)
            or queue_facts.get("ssh_config", ""),
            queue_repo=queue_facts.get("queue_repo", ""),
            sub_contacts=dict(queue_facts.get("sub_contacts") or {}),
            staging_owner=queue_facts.get("staging_owner", ""),
            watch_lock_path=queue_facts.get("watch_lock_path", ""),
        )
        if queue_config.host and queue_config.queue_dir:
            queue_source = LiveQueueSource(queue_config)
        else:
            queue_config = QueueConfig()
    evaluation = evaluate_figcheck(
        record=record, journal_total=journal_total,
        journal_window=len(pairs), runtime_records=runtime_records,
        queue_source=queue_source, now=now, config=queue_config)
    lines = [f"{d.figure}: {d.detail}" for d in evaluation.divergences]
    lines += [f"correction: {ev.type} — {ev.summary}"
              for ev in evaluation.corrections]
    if runtime_records is None:
        lines.append(f"workers: the runtime record at {runtime_root} "
                     f"is unreadable — the figure stands uncompared "
                     f"this cycle")
    lines.append(f"queue read: {evaluation.queue_state}"
                 + (f" ({evaluation.queue_error})"
                    if evaluation.queue_error else ""))
    lines.append(f"figure reconciler: {evaluation.outcome} — "
                 f"{len(evaluation.divergences)} divergence(s), "
                 f"{len(evaluation.corrections)} correction(s)")
    fields = {"divergences": len(evaluation.divergences),
              "corrections": len(evaluation.corrections),
              "queue_state": evaluation.queue_state,
              "applied": False, "appended": 0}
    if getattr(ctx.args, "apply", False):
        previous = ((record.get("gpu") or {}).get("queueRead") or {})
        appended = 0
        for event in figcheck_events(
                evaluation, now=now,
                previous_queue_state=previous.get("state")):
            if journal.append(event).inserted:
                appended += 1
        fields["applied"] = True
        fields["appended"] = appended
        lines.append(f"appended {appended} event(s) to the journal")
    journal.close()
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def merge_regen_cmd(ctx) -> tuple[str, dict]:
    """One run of the merge-event regeneration trigger
    (GR #1591, mergeregen.py): read the journal forward
    from the run's cursor for merges on the configured
    target branches and fire the standing render act on
    each, on its target's managed checkout. A report run
    names the fires standing due and fires nothing; under
    --apply each fire's outcome lands in the journal
    (rendered, already current, or failed in plain words)
    and the cursor advances. The targets stand in the
    --targets record or the deployment's regen_targets;
    the state stands beside the deployment or journal, as
    the latch records do."""
    from ..mergeregen import parse_targets, run_regen

    journal, config = _journal_for(ctx)
    targets_record = None
    targets_path = getattr(ctx.args, "targets", None)
    if targets_path:
        try:
            targets_record = json.loads(
                Path(targets_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            journal.close()
            return _emit(ctx, Found(
                lines=[f"the regen targets record at "
                       f"{targets_path} cannot be read: {exc}"],
                status="FAIL", fields={"ok": False}))
    elif isinstance(config.get("regen_targets"), dict):
        targets_record = config["regen_targets"]
    if targets_record is None:
        journal.close()
        return _emit(ctx, Found(
            lines=["no regen targets: name --targets FILE or "
                   "declare regen_targets in the deployment"],
            status="FAIL", fields={"ok": False}))
    try:
        targets = parse_targets(targets_record)
    except ValueError as exc:
        journal.close()
        return _emit(ctx, Found(lines=[str(exc)], status="FAIL",
                                fields={"ok": False}))
    deployment = getattr(ctx.args, "deployment", None)
    state_path = getattr(ctx.args, "state", None)
    if not state_path and deployment:
        state_path = str(Path(deployment) / "merge-regen-state.json")
    if not state_path:
        state_path = str(Path(getattr(ctx.args, "journal"))
                         .with_suffix(".merge-regen-state.json"))
    state: dict = {}
    if Path(state_path).is_file():
        try:
            state = json.loads(
                Path(state_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}  # a lost cursor re-derives its stand-downs from the journal
    run = run_regen(journal, targets, state,
                    apply=bool(getattr(ctx.args, "apply", False)))
    if run.next_state != state:
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(
            json.dumps(run.next_state, indent=1, sort_keys=True),
            encoding="utf-8")
    journal.close()
    return _emit(ctx, run.found)
