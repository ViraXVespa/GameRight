"""The signal group's command handlers.

Every handler is a thin front door: the library modules
(journal, router, reconciler, census, metrics, setup, publish) do
the work; these translate arguments in and a ``Found`` out, in the
house's command form — short lines, one machine-readable result.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from gameright.core.found import Found

from .census import run_census
from .envelope import make_event
from .finish import generate_handover
from .githubadapter import AdapterConfig
from .journal import open_journal
from .tokens import TokenStore
from .metrics import compute_measures, render_measures
from .publish import publish_event, serve
from .setup import SETUP_STEPS, load_deployment, run_setup
from .sources import FileGates
from .sources_live import GhGitHubSource


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _split(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def _journal_for(ctx) -> tuple[object, dict]:
    """Resolve the deployment/journal arguments every read command
    shares. Returns (journal, config)."""
    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    if deployment:
        config = load_deployment(deployment)
        return open_journal(config["journal"]), config
    journal_path = getattr(ctx.args, "journal", None)
    if not journal_path:
        raise ValueError("name a deployment (--deployment DIR) or a journal (--journal PATH)")
    return open_journal(journal_path), config


def setup_cmd(ctx) -> tuple[str, dict]:
    root = getattr(ctx.args, "root", None)
    if not root:
        return _emit(ctx, Found(lines=list(SETUP_STEPS), status="INFO", fields={"steps": len(SETUP_STEPS)}))
    found = run_setup(
        root,
        _split(getattr(ctx.args, "repos", "")),
        _split(getattr(ctx.args, "agents", "")),
        port=int(getattr(ctx.args, "port", 8790) or 8790),
        host=getattr(ctx.args, "host", None) or "127.0.0.1",
        display_tz=getattr(ctx.args, "tz", None) or "UTC",
        flag_receiver=getattr(ctx.args, "flag_receiver", None) or "flag-desk",
    )
    return _emit(ctx, found)


def serve_cmd(ctx) -> tuple[str, dict]:
    deployment = getattr(ctx.args, "deployment", None)
    if deployment:
        config = load_deployment(deployment)
        adapter_config = AdapterConfig(
            repos=tuple(config.get("repos", [])),
            principal_login=config.get("principal_login", ""),
            claim_boards=dict(config.get("claim_boards", {})),
        )
        serve(config["journal"], config["tokens"], config["webhook_secret"], config["host"],
              int(config["port"]), adapter_config)
    else:
        serve(
            getattr(ctx.args, "journal"),
            getattr(ctx.args, "tokens"),
            getattr(ctx.args, "webhook_secret") or "",
            getattr(ctx.args, "host", None) or "127.0.0.1",
            int(getattr(ctx.args, "port", 8790) or 8790),
        )
    return _emit(ctx, Found(lines=["server stopped"], status="INFO", fields={}))


def publish_cmd(ctx) -> tuple[str, dict]:
    event_type = str(getattr(ctx.args, "type", "") or "")
    refs: dict = {}
    if getattr(ctx.args, "issue", None):
        refs["issue"] = int(ctx.args.issue)
    if getattr(ctx.args, "pr", None):
        refs["pr"] = int(ctx.args.pr)
    now = time.time()
    url = getattr(ctx.args, "url", None)
    if url:
        result = publish_event(url, getattr(ctx.args, "token") or "", {
            "type": event_type, "occurred_at": now, "provenance": "reported",
            "source_key": getattr(ctx.args, "source_key") or f"cli:{event_type}:{now}",
            "source_hash": "", "repo": getattr(ctx.args, "repo", "") or "",
            "refs": refs, "summary": getattr(ctx.args, "summary", "") or "",
            "line": getattr(ctx.args, "line", "") or "",
        })
        return _emit(ctx, Found(
            lines=[f"published at seq {result['seq']} (inserted: {result['inserted']})"],
            status="PASS", fields={"seq": result["seq"], "inserted": result["inserted"]},
        ))
    journal, _config = _journal_for(ctx)
    event = make_event(
        event_type, occurred_at=now, observed_at=now, provenance="reported",
        source_key=getattr(ctx.args, "source_key") or f"cli:{event_type}:{now}",
        ingress=getattr(ctx.args, "ingress", "") or "cli",
        repo=getattr(ctx.args, "repo", "") or "", refs=refs,
        summary=getattr(ctx.args, "summary", "") or "",
        line=getattr(ctx.args, "line", "") or "",
    )
    result = journal.append(event)
    journal.close()
    return _emit(ctx, Found(
        lines=[f"journaled at seq {result.seq} (inserted: {result.inserted})"],
        status="PASS", fields={"seq": result.seq, "inserted": result.inserted},
    ))


def emit_cmd(ctx) -> tuple[str, dict]:
    """The dispatch/finish wrapper as a shipped command (§3.3;
    issue #1018): append one emission record, in the runtime
    adapter's contract shape, to the deployment's emissions
    file — the file the adapter's emissions intake tails. The
    worker's own viewer line is part of the act, as the
    deployment form denominated it under #951: required on both
    acts, at most the envelope's limit, refused over it and
    never trimmed."""
    from .envelope import LINE_WORD_LIMIT, line_word_count
    from .sources import WorkerRecord

    kind = str(getattr(ctx.args, "kind", "") or "")
    if kind not in ("started", "finished"):
        return _emit(ctx, Found(
            lines=[f"name the act: started or finished (got {kind!r})"],
            status="FAIL", fields={"ok": False}))
    worker_id = str(getattr(ctx.args, "worker", "") or "")
    if not worker_id:
        return _emit(ctx, Found(
            lines=["name the worker (--worker ID)"],
            status="FAIL", fields={"ok": False}))
    line = str(getattr(ctx.args, "line", "") or "")
    if not line.strip():
        return _emit(ctx, Found(
            lines=["refused: this emission carries no viewer line — a wrapper "
                   "emission without its line is incomplete (#951). Write the "
                   "line in plain words (at most "
                   f"{LINE_WORD_LIMIT}) and emit again."],
            status="FAIL", fields={"ok": False, "reason": "no viewer line"}))
    words = line_word_count(line)
    if words > LINE_WORD_LIMIT:
        return _emit(ctx, Found(
            lines=[f"refused: a viewer line is at most {LINE_WORD_LIMIT} words; "
                   f"this one carries {words}. Shorten it in your own words — "
                   "the line is never trimmed for you."],
            status="FAIL", fields={"ok": False, "reason": "line over limit", "words": words}))

    path = getattr(ctx.args, "file", None)
    deployment = getattr(ctx.args, "deployment", None)
    if not path and deployment:
        path = str(Path(deployment) / "emissions.jsonl")
    if not path:
        return _emit(ctx, Found(
            lines=["name the emissions file (--file PATH or --deployment DIR)"],
            status="FAIL", fields={"ok": False}))

    now = time.time()
    started_at = float(getattr(ctx.args, "started_at", 0.0) or now)
    finished_at = None
    if kind == "finished":
        finished_at = float(getattr(ctx.args, "finished_at", 0.0) or now)
    worker = WorkerRecord(
        worker_id=worker_id,
        sub_contact=str(getattr(ctx.args, "desk", "") or ""),
        issue_ref=str(getattr(ctx.args, "issue", "") or ""),
        state="finished" if kind == "finished" else "running",
        started_at=started_at,
        last_heartbeat=started_at,
        finished_at=finished_at,
        line=line,
        label=str(getattr(ctx.args, "label", "") or "") if kind == "started" else "",
        parent=str(getattr(ctx.args, "parent", "") or ""),
    )
    record = {"act": kind, "worker": worker.record_dict(),
              "proof_ref": str(getattr(ctx.args, "proof", "") or "") if kind == "finished" else ""}
    target = Path(path)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
        fh.flush()
        import os
        os.fsync(fh.fileno())
    return _emit(ctx, Found(
        lines=[f"emitted {kind}: {worker_id} ({worker.issue_ref}) -> {target}"],
        status="PASS", fields={"ok": True, "kind": kind, "worker": worker_id, "file": str(target)},
    ))


def tail_cmd(ctx) -> tuple[str, dict]:
    journal, _config = _journal_for(ctx)
    from_seq = int(getattr(ctx.args, "from_seq", 1) or 1)
    limit = int(getattr(ctx.args, "limit", 50) or 50)
    read = journal.read(from_seq=from_seq, limit=limit)
    lines = [
        f"{seq}\t{ev.type}\t{ev.summary} [{ev.provenance} via {ev.ingress}]"
        for seq, ev in read.events
    ]
    for seq, detail in read.dead_letters:
        lines.append(f"{seq}\tDEAD LETTER: {detail}")
    verdict = journal.verify()
    lines.append(f"chain verifies: {verdict.ok} over {verdict.checked} events; total {journal.count()}")
    journal.close()
    return _emit(ctx, Found(lines=lines, status="PASS" if verdict.ok else "FAIL",
                            fields={"events": len(read.events), "chain_ok": verdict.ok}))


def census_cmd(ctx) -> tuple[str, dict]:
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to census (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    source = GhGitHubSource(repos)
    results = run_census(source, repos)
    lines = ["# Lost-waits census (the reconciler's standing measurement)"]
    total_lost = 0
    for repo, data in results.items():
        total_lost += data["lost"]
        lines.append(f"{repo}: {data['lost']} lost of {data['open']} open ({data['carried']} carried)")
        for number, why in data["lost_detail"].items():
            lines.append(f"  #{number}: {why}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"lost_total": total_lost, "repos": len(repos)}))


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


def token_cmd(ctx) -> tuple[str, dict]:
    action = str(getattr(ctx.args, "action", "") or "")
    tokens_path = getattr(ctx.args, "tokens", None)
    deployment = getattr(ctx.args, "deployment", None)
    if deployment and not tokens_path:
        tokens_path = load_deployment(deployment)["tokens"]
    if not tokens_path:
        return _emit(ctx, Found(lines=["name the token file (--tokens PATH or --deployment DIR)"],
                                status="FAIL", fields={"ok": False}))
    store = TokenStore(tokens_path)
    agent = getattr(ctx.args, "agent", "") or ""
    if action == "issue":
        token = store.issue(agent)
        return _emit(ctx, Found(
            lines=[f"token for {agent} — shown once: {token}"],
            status="PASS", fields={"agent": agent, "token": token},
        ))
    if action == "revoke":
        revoked = store.revoke(agent)
        return _emit(ctx, Found(lines=[f"revoked {agent}: {revoked}"],
                                status="PASS" if revoked else "FAIL", fields={"revoked": revoked}))
    return _emit(ctx, Found(lines=[f"agents on file: {', '.join(store.agents()) or '(none)'}"],
                            status="INFO", fields={"agents": store.agents()}))
