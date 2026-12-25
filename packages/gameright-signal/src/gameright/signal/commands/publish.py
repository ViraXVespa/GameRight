from __future__ import annotations
import json
import time
from gameright.core.found import Found
from ..envelope import DIRECTED_TYPE, make_event
from ..journal import open_journal
from ..tokens import TokenStore
from ..publish import publish_event, serve, serve_domain
from ..setup import (
    ONE_TOKEN_REASON, SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from .common import _emit, _journal_for


def _remote_publish_found(result: dict):
    """The report of one endpoint answer (issue #1853).

    A journal serve answers with a seq and an inserted flag.
    A domain serve answers with the writes it performed and
    any type that has no domain home, and that answer carries
    no seq. An answer in neither shape is named and refused.
    The client used to read ``seq`` unconditionally and die
    after the serve had already accepted the write."""
    if isinstance(result, dict) and "seq" in result:
        return Found(
            lines=[f"published at seq {result['seq']} "
                   f"(inserted: {result['inserted']})"],
            status="PASS",
            fields={"seq": result["seq"], "inserted": result["inserted"]},
        )
    if isinstance(result, dict) and "writes" in result:
        writes = [str(item) for item in result.get("writes") or []]
        unmapped = [str(item) for item in result.get("unmapped") or []]
        line = ("published: " + ", ".join(writes)) if writes \
            else "published: no domain write"
        if unmapped:
            line += "; unmapped: " + ", ".join(unmapped)
        fields = {"writes": ", ".join(writes)}
        if unmapped:
            fields["unmapped"] = ", ".join(unmapped)
        return Found(lines=[line], status="PASS", fields=fields)
    keys = ", ".join(sorted(result)) if isinstance(result, dict) \
        else type(result).__name__
    return Found(
        lines=["refused: the publish answer is neither a journal seq "
               f"nor a domain write ({keys})"],
        status="FAIL",
        fields={"ok": False, "reason": "unreadable publish answer"},
    )


def publish_cmd(ctx) -> tuple[str, dict]:
    event_type = str(getattr(ctx.args, "type", "") or "")
    refs: dict = {}
    if getattr(ctx.args, "issue", None):
        refs["issue"] = int(ctx.args.issue)
    if getattr(ctx.args, "pr", None):
        refs["pr"] = int(ctx.args.pr)
    if getattr(ctx.args, "issue_ref", None):
        refs["issue_ref"] = str(ctx.args.issue_ref)
    now = time.time()
    url = getattr(ctx.args, "url", None)
    desk = getattr(ctx.args, "desk", "") or ""
    worker = getattr(ctx.args, "worker", "") or ""
    if event_type == DIRECTED_TYPE:
        # A direction event (issue #1082) builds through its
        # deriver, so its key and record line take the
        # stated form, and the envelope's refusal of a
        # malformed one is named here in plain words rather
        # than raised through the dispatch.
        from ..direction import direction_event

        try:
            event = direction_event(
                desk=desk, worker=worker, refs=refs,
                repo=getattr(ctx.args, "repo", "") or "",
                line=getattr(ctx.args, "line", "") or "",
                summary=getattr(ctx.args, "summary", "") or "",
                now=now, ingress=getattr(ctx.args, "ingress", "") or "cli",
                source_key=getattr(ctx.args, "source_key") or "",
            )
        except ValueError as exc:
            return _emit(ctx, Found(
                lines=[f"refused: {exc}"],
                status="FAIL", fields={"ok": False, "reason": "direction refused"},
            ))
        if url:
            result = publish_event(url, getattr(ctx.args, "token") or "",
                                   event.to_dict())
            return _emit(ctx, _remote_publish_found(result))
        journal, _config = _journal_for(ctx)
        result = journal.append(event)
        journal.close()
        return _emit(ctx, Found(
            lines=[f"journaled at seq {result.seq} (inserted: {result.inserted})"],
            status="PASS", fields={"seq": result.seq, "inserted": result.inserted},
        ))
    if url:
        result = publish_event(url, getattr(ctx.args, "token") or "", {
            "type": event_type, "occurred_at": now, "provenance": "reported",
            "source_key": getattr(ctx.args, "source_key") or f"cli:{event_type}:{now}",
            "source_hash": "", "repo": getattr(ctx.args, "repo", "") or "",
            "sub_contact": desk, "worker": worker,
            "refs": refs, "summary": getattr(ctx.args, "summary", "") or "",
            "line": getattr(ctx.args, "line", "") or "",
        })
        return _emit(ctx, _remote_publish_found(result))
    journal, _config = _journal_for(ctx)
    event = make_event(
        event_type, occurred_at=now, observed_at=now, provenance="reported",
        source_key=getattr(ctx.args, "source_key") or f"cli:{event_type}:{now}",
        ingress=getattr(ctx.args, "ingress", "") or "cli",
        sub_contact=desk, worker=worker,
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
    """The dispatch/finish wrapper (§3.3; issue #1018): append
    one emission record to the deployment's emissions file.
    The wrapper's own module (``emit``) carries the act."""
    from ..emit import run_emit

    return _emit(ctx, run_emit(ctx.args))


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


def adapter_cmd(ctx) -> tuple[str, dict]:
    """One cycle of a surface's Surface Adapter (issue #1723):
    the app's process form, run once — poll the surface into
    the journal through its registered drivers, and print the
    notices its realization derives from the cycle's events.
    The cursor state file is the process's kept frontier."""
    from ..surfaceadapter import _load_cursor, _save_cursor, adapter_for

    args = ctx.args
    journal = open_journal(args.journal) if getattr(args, "journal", None) else None
    notices: list = []
    try:
        adapter = adapter_for(
            getattr(args, "surface", None) or "muse",
            root=getattr(args, "root", None), journal=journal,
            deliver=notices.append,
            cursor=_load_cursor(getattr(args, "state", None)))
        events, _ = adapter.cycle(time.time())
        _save_cursor(getattr(args, "state", None), adapter.cursor)
    finally:
        if journal is not None:
            journal.close()
    lines = [json.dumps(notice.to_dict(), sort_keys=True) for notice in notices]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"surface": getattr(args, "surface", None) or "muse",
                "ingested": len(events), "notified": len(notices)}))


def token_cmd(ctx) -> tuple[str, dict]:
    action = str(getattr(ctx.args, "action", "") or "")
    # The per-agent issue path is refused (GR #1659). Setup
    # issued the deployment's one token. A later name is not
    # a second bearer, and the running serve would not load
    # it until it read the table again.
    if action == "issue":
        return _emit(ctx, Found(
            lines=[ONE_TOKEN_REASON],
            status="FAIL",
            fields={"ok": False, "reason": "one publish token per deployment"},
        ))
    tokens_path = getattr(ctx.args, "tokens", None)
    deployment = getattr(ctx.args, "deployment", None)
    if deployment and not tokens_path:
        tokens_path = load_deployment(deployment)["tokens"]
    if not tokens_path:
        return _emit(ctx, Found(lines=["name the token file (--tokens PATH or --deployment DIR)"],
                                status="FAIL", fields={"ok": False}))
    store = TokenStore(tokens_path)
    agent = getattr(ctx.args, "agent", "") or ""
    if action == "revoke":
        revoked = store.revoke(agent)
        return _emit(ctx, Found(lines=[f"revoked {agent}: {revoked}"],
                                status="PASS" if revoked else "FAIL", fields={"revoked": revoked}))
    return _emit(ctx, Found(lines=[f"agents on file: {', '.join(store.agents()) or '(none)'}"],
                            status="INFO", fields={"agents": store.agents()}))
