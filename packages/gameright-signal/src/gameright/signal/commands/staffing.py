from __future__ import annotations
import json
import time
from pathlib import Path
from gameright.core.found import Found
from ..staffing import evaluate, parse_pools
from ..sources_live import GhBoardActs, GhGitHubSource
from .common import _emit, _journal_for


def staffing_cmd(ctx) -> tuple[str, dict]:
    """One evaluation of the pool-staffing signal (issue #1056):
    the deterministic comparison, run by whatever cadence the
    deployment states. A firing appends its journal event
    and emits its signals to the deployment's inbox; the episode
    state persists beside the journal (or where --state names)."""
    journal, config = _journal_for(ctx)
    pools_record = None
    pools_path = getattr(ctx.args, "pools", None)
    if pools_path:
        try:
            pools_record = json.loads(Path(pools_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            journal.close()
            return _emit(ctx, Found(lines=[f"the pools record at {pools_path} cannot be read: {exc}"],
                                    status="FAIL", fields={"ok": False}))
    elif isinstance(config.get("staffing_pools"), list):
        pools_record = config["staffing_pools"]
    if pools_record is None:
        journal.close()
        return _emit(ctx, Found(
            lines=["no pools record: name --pools FILE or declare staffing_pools in the deployment"],
            status="FAIL", fields={"ok": False}))
    try:
        pools = parse_pools(pools_record)
    except ValueError as exc:
        journal.close()
        return _emit(ctx, Found(lines=[f"the pools record does not parse: {exc}"],
                                status="FAIL", fields={"ok": False}))
    # The board the evaluation reads (GR #1565): the typed
    # store is the re-derived form — the boards' facts stand
    # tabled at the boundary from the movements the chain
    # already carried, and the evaluation derives from them
    # at exactly zero GitHub calls. The live form stands as
    # the named alternative: the boards read fresh, at the
    # census's measured price. The deployment declares its
    # form (staffing_board); the flag overrides it.
    from ..typedstore import StoreBoard, open_typed_store

    journal_ref = config.get("journal") or getattr(ctx.args, "journal", None)
    board = getattr(ctx.args, "board", None) or config.get("staffing_board") or "journal"
    store = None
    if journal_ref:
        try:
            store = open_typed_store(journal_ref)
        except Exception as exc:
            if board == "journal":
                journal.close()
                return _emit(ctx, Found(
                    lines=[f"the typed store cannot be opened: {exc}"],
                    status="FAIL", fields={"ok": False, "board": board}))
    read = journal.read()
    if read.dead_letters:
        if store is not None:
            # The refusal itself is a named, counted state in
            # the store (GR #1562's carried need): an
            # evaluation that cannot read its journal is a
            # signal, not a silence.
            store.record_evaluation(
                "staffing", at=time.time(), outcome="refused",
                detail=(f"the journal read carries {len(read.dead_letters)} "
                        "dead letter(s); the evaluation refused"),
                dead_letters=len(read.dead_letters))
            store.close()
        journal.close()
        return _emit(ctx, Found(
            lines=[f"the journal read carries {len(read.dead_letters)} dead letter(s) — "
                   "a torn lifecycle read refuses the evaluation rather than manufacturing a gap"],
            status="FAIL", fields={"ok": False, "dead_letters": len(read.dead_letters),
                                    "board": board}))
    events = [event for _seq, event in read.events]
    deployment = getattr(ctx.args, "deployment", None)
    state_path = getattr(ctx.args, "state", None)
    if not state_path and deployment:
        state_path = str(Path(deployment) / "staffing-state.json")
    if not state_path:
        state_path = str(Path(getattr(ctx.args, "journal")).with_suffix(".staffing-state.json"))
    state: dict = {}
    if Path(state_path).is_file():
        try:
            state = json.loads(Path(state_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}  # a lost latch record re-opens episodes (staffing.py's stated term)
    repos = sorted({repo for pool in pools for repo in pool.repos})
    now = time.time()
    if board == "journal":
        if store is None:
            journal.close()
            return _emit(ctx, Found(
                lines=["the journal board form names no typed store — "
                       "the journal reference is unknown to this command"],
                status="FAIL", fields={"ok": False, "board": board}))
        unseeded = [repo for repo in repos if store.issues_table_empty(repo)]
        if len(unseeded) == len(repos):
            store.record_evaluation(
                "staffing", at=now, outcome="failed",
                detail=("the store's board stands unseeded for every pool board — "
                        "the boundary's poll baseline seeds it"))
            store.close()
            journal.close()
            return _emit(ctx, Found(
                lines=["the store's board stands unseeded — no issue rows tabled for "
                       + ", ".join(repos)
                       + "; the boundary's poll baseline seeds the store, and an "
                         "evaluation over an unseeded board would read an empty "
                         "board as no buildable work, the silence this form refuses"],
                status="FAIL", fields={"ok": False, "board": board,
                                        "unseeded": unseeded}))
        source = StoreBoard(store)
    else:
        source = GhGitHubSource(repos)
        unseeded = []
    try:
        report, next_state = evaluate(
            pools, events, source, state, now,
            claim_boards=dict(config.get("claim_boards", {})),
        )
    except Exception as exc:  # a board that cannot be read is a named unknown, never a zero
        if store is not None:
            store.record_evaluation(
                "staffing", at=now, outcome="failed",
                detail=f"a board read failed: {exc}")
            store.close()
        journal.close()
        return _emit(ctx, Found(lines=[f"a board read failed: {exc}"],
                                status="FAIL", fields={"ok": False, "board": board}))
    for event in report.events:
        journal.append(event)
    inbox = getattr(ctx.args, "inbox", None) or config.get("inbox")
    if report.signals and inbox:
        from ..router import ListSink
        sink = ListSink(inbox)
        for signal in report.signals:
            sink.emit(signal)
    # Delivery as rows (GR #1565): a firing's signals also
    # stand as delivery rows — the wake's carrier in the
    # re-derived form. The row is the delivery fact; the
    # chat the platform addresses stands on it where the
    # desk registry names one, and the inbox file stands
    # beside the rows as the carrier for any receiver the
    # registry has not yet addressed.
    deliveries = 0
    if store is not None:
        for signal in report.signals:
            store.add_delivery(
                desk=signal.receiver, kind=signal.kind,
                summary=signal.summary, refs=dict(signal.refs), at=now)
            deliveries += 1
    Path(state_path).parent.mkdir(parents=True, exist_ok=True)
    Path(state_path).write_text(json.dumps(next_state, indent=1, sort_keys=True), encoding="utf-8")
    fired = sum(1 for r in report.readings if r.action == "fired")
    if store is not None:
        store.record_evaluation(
            "staffing", at=now, outcome="ok",
            detail=(f"{len(report.readings)} pool(s), {fired} fired, "
                    f"board read from {board}"))
        store.close()
    journal.close()
    lines = []
    if board == "journal":
        lines.append("board: the typed store — zero GitHub calls this evaluation")
        for repo in unseeded:
            lines.append(f"the store's board stands unseeded for {repo} — "
                         "its heads read as the store carries them, stated, not assumed")
    for reading in report.readings:
        pool = reading.pool
        base = (f"{pool.name}: {reading.open_count} of {pool.order} standing, "
                f"{len(reading.heads)} buildable unstaffed")
        if reading.action == "fired":
            lines.append(f"{base} — FIRED to {pool.desk} and the orchestrator, naming: "
                         + ", ".join(reading.head_refs))
        elif reading.action == "holding":
            lines.append(f"{base} — holding (episode open, hold {pool.hold_seconds:.0f}s)")
        elif reading.action == "latched":
            lines.append(f"{base} — latched (fired this episode, silent until the condition clears)")
        else:
            lines.append(f"{base} — silent")
    fields = {"pools": len(report.readings), "fired": fired,
              "signals": len(report.signals), "state": state_path,
              "board": board, "deliveries": deliveries}
    if board == "journal":
        fields["github_calls"] = 0
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))
