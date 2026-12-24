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

from .boardstate import (
    JOURNAL_FLAG_FORMS, BlockerRef, apply_plan, plan_lines, read_board,
    reconcile_board,
)
from .census import run_census
from .envelope import DIRECTED_TYPE, make_event
from .finish import generate_handover
from .githubadapter import AdapterConfig
from .journal import open_journal
from .tokens import TokenStore
from .gpuaccount import compute_account, render_account
from .metrics import compute_measures, render_measures
from .privacy import MARKS_FILENAME, derive_marks, write_marks
from .publish import publish_event, serve, serve_domain
from .setup import (
    ONE_TOKEN_REASON, SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from .sources import FileGates
from .resourcequeue import QueueConfig, QueueRefusal, ResourceQueue
from .resourcemonitor import monitor_snapshot, render_snapshot
from .staffing import evaluate, parse_pools
from .sources_live import GhBoardActs, GhGitHubSource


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
        journal_ref = config.get("journal")
        if not journal_ref:
            # A domain-declared deployment declares no
            # journal (GR #1837): the journal commands
            # refuse it in plain words rather than reach
            # for a key that does not stand.
            raise ValueError(
                "this deployment declares no journal — it stands "
                "on the domain layer; its database is read by "
                "the domain commands")
        return open_journal(journal_ref), config
    journal_path = getattr(ctx.args, "journal", None)
    if not journal_path:
        raise ValueError("name a deployment (--deployment DIR) or a journal (--journal PATH)")
    return open_journal(journal_path), config


def setup_cmd(ctx) -> tuple[str, dict]:
    root = getattr(ctx.args, "root", None)
    guided = bool(getattr(ctx.args, "guided", False))
    if not root and not guided:
        return _emit(ctx, Found(lines=list(SETUP_STEPS), status="INFO", fields={"steps": len(SETUP_STEPS)}))
    if not root:
        # The guided form's stated default (GR #1556): the
        # deployment directory the guide names, in the
        # operator's own home.
        root = str(guided_root())
    found = run_setup(
        root,
        _split(getattr(ctx.args, "repos", "")),
        _split(getattr(ctx.args, "agents", "")),
        port=int(getattr(ctx.args, "port", 8790) or 8790),
        host=getattr(ctx.args, "host", None) or "127.0.0.1",
        display_tz=getattr(ctx.args, "tz", None) or "UTC",
        flag_receiver=getattr(ctx.args, "flag_receiver", None) or "flag-desk",
        journal_backend=getattr(ctx.args, "journal_backend", None) or "sqlite",
        journal_dsn=getattr(ctx.args, "journal_dsn", None) or "",
        guided=guided,
        domain_init=bool(getattr(ctx.args, "domain_init", False)),
    )
    return _emit(ctx, found)


def _privacy_marks_path(deployment: str, config: dict) -> str | None:
    """The deployment's privacy marks file (GR #1471): the
    path its config declares (``privacy_marks``, absolute or
    beside the deployment), else the standing filename
    beside the deployment — standing only when the file
    itself stands, so a deployment the census has not
    derived marks for serves uncensored, as it did before."""
    declared = config.get("privacy_marks")
    if declared:
        path = Path(declared)
        if not path.is_absolute():
            path = Path(deployment) / path
        return str(path) if path.exists() else None
    standing = Path(deployment) / MARKS_FILENAME
    return str(standing) if standing.exists() else None


def privacy_cmd(ctx) -> tuple[str, dict]:
    """The privacy marks derivation (GR #1471): read each
    named repo's own visibility from GitHub and write the
    marks file the serve layer censors by — the census
    rhythm's refresh act, never a hand-kept list. With
    --deployment, the repos are the deployment config's own
    and the file lands beside it under its standing name."""
    deployment = getattr(ctx.args, "deployment", None)
    out = getattr(ctx.args, "out", None)
    if deployment:
        config = load_deployment(deployment)
        repos = [str(repo) for repo in config.get("repos", [])]
        out = out or str(Path(deployment) / MARKS_FILENAME)
    else:
        repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(
            lines=["name the repos to derive marks for "
                   "(--repos owner/repo,...) or a deployment "
                   "(--deployment DIR)"],
            status="FAIL", fields={"ok": False}))
    if not out:
        return _emit(ctx, Found(
            lines=["name the marks file to write (--out PATH), "
                   "or a deployment to write it beside"],
            status="FAIL", fields={"ok": False}))
    marks = derive_marks(repos)
    write_marks(out, marks, read_at=time.time())
    private = sorted(repo for repo, is_private in marks.items()
                     if is_private)
    lines = [f"{repo}: {'private' if is_private else 'public'}"
             for repo, is_private in sorted(marks.items())]
    lines.append(
        f"marks written to {out}: {len(private)} of "
        f"{len(marks)} repos private")
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"repos": len(marks), "private": len(private),
                "out": out}))


def serve_cmd(ctx) -> tuple[str, dict]:
    deployment = getattr(ctx.args, "deployment", None)
    if deployment:
        config = load_deployment(deployment)
        adapter_config = AdapterConfig(
            repos=tuple(config.get("repos", [])),
            principal_login=config.get("principal_login", ""),
            claim_boards=dict(config.get("claim_boards", {})),
        )
        # The settled-red derivation's live read (GR #1479):
        # a deployment's serve judges check-run deliveries
        # against the head's whole check set, read through
        # the live source. The bare serve below wires none —
        # no deployment stands behind it, so no GitHub read
        # is configured and its deliveries derive nothing.
        # The settled-green wake's holder read (GR #1538)
        # rides the same source through the same seam: the
        # claims record's live answer to who holds a PR's
        # work, without which a settled green derives no
        # wake.
        from .github_live import GhCliSource

        live = GhCliSource()
        if config.get("domain_init"):
            # The domain serve (GR #1769; the separate
            # composition is GR #1813's cure): the
            # declaration stands this deployment on the
            # settled tables, in a process that opens no
            # journal — the domain layer's home is the
            # deployment's own Postgres database, and the
            # journal form is not a mode inside it.
            # Initialization is not a step of this start
            # (GR #1834): the schema and the corpus are
            # the setup act's — stood at the deployment's
            # stand-up or by the operator's populate
            # command since — and this start takes no
            # step beyond the state poll the serve
            # answers from. The declaration chooses the
            # composition; it commissions no work here.
            serve_domain(config["domain"], config["tokens"],
                         config["webhook_secret"], config["host"],
                         int(config["port"]), adapter_config,
                         view_scope=tuple(config.get("view_scope") or ()) or None,
                         privacy_marks_path=_privacy_marks_path(deployment, config))
        else:
            serve(config["journal"], config["tokens"], config["webhook_secret"], config["host"],
                  int(config["port"]), adapter_config,
                  view_scope=tuple(config.get("view_scope") or ()) or None,
                  privacy_marks_path=_privacy_marks_path(deployment, config),
                  checks_reader=live.checks_for, holder_reader=live.holder_for)
    else:
        serve(
            getattr(ctx.args, "journal"),
            getattr(ctx.args, "tokens"),
            getattr(ctx.args, "webhook_secret") or "",
            getattr(ctx.args, "host", None) or "127.0.0.1",
            int(getattr(ctx.args, "port", 8790) or 8790),
        )
    return _emit(ctx, Found(lines=["server stopped"], status="INFO", fields={}))


def populate_cmd(ctx) -> tuple[str, dict]:
    """Corpus population (GR #1772): the setup act's
    initialization as an operator's command — the form
    that completes a new server's setup after stand-up,
    and the catch-up's home. Initialize the named repos
    on the domain layer's Postgres database; under
    --catch-up, close a standing repo's outage gap in
    the watermark form (GR #1802); under --full, re-pull
    a standing repo whole, the reconciliation of last
    resort. The DSN comes from --dsn, from a deployment
    that declares the domain layer (its declared
    database is the domain layer's home), or from the
    DSN environment variable; it is never printed."""
    import os

    from .domaininit import (
        DomainInitError, GhCorpusFetcher, initialize,
        names_domain_database, render_manifest,
    )
    from .setup import DSN_ENV, mask_dsn

    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    adapter_config = AdapterConfig()
    dsn = getattr(ctx.args, "dsn", None) or ""
    repos = _split(getattr(ctx.args, "repo", None) or "")
    if deployment:
        config = load_deployment(deployment)
        adapter_config = AdapterConfig(
            repos=tuple(config.get("repos", [])),
            principal_login=config.get("principal_login", ""),
            claim_boards=dict(config.get("claim_boards", {})),
        )
        if not repos:
            repos = [str(repo) for repo in config.get("repos", [])]
        # The deployment's declared database is the
        # domain layer's home where the deployment
        # declares the domain layer (GR #1834): the
        # declaration is the eligibility, stated in the
        # domain layer's own terms — an undeclared
        # deployment names no domain home here, whatever
        # store its own layer stands on.
        if not dsn and config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    if not repos:
        return _emit(ctx, Found(
            lines=["name the repo to populate (--repo owner/name), "
                   "or a deployment (--deployment DIR) whose watched "
                   "repos populate"],
            status="FAIL", fields={"ok": False}))
    try:
        import psycopg
    except ImportError:
        return _emit(ctx, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False}))
    if not dsn or not names_domain_database(dsn):
        return _emit(ctx, Found(
            lines=["the domain layer stands on PostgreSQL: name its "
                   "DSN (--dsn, a deployment declaring the domain "
                   f"layer, or the {DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False}))
    catch_up = bool(getattr(ctx.args, "catch_up", False))
    full = bool(getattr(ctx.args, "full", False))
    if catch_up and full:
        return _emit(ctx, Found(
            lines=["name one act, not both: --catch-up is the "
                   "watermark form (the outage gap, bounded by "
                   "the standing corpus's newest updated_at) and "
                   "--full the re-pull of last resort (the corpus "
                   "whole)"],
            status="FAIL", fields={"ok": False}))
    lines: list[str] = []
    manifests: list[dict] = []
    db = psycopg.connect(dsn)
    try:
        for repo in repos:
            try:
                manifest = initialize(
                    db, repo, GhCorpusFetcher(), config=adapter_config,
                    catch_up=catch_up, full=full)
            except DomainInitError as refusal:
                return _emit(ctx, Found(
                    lines=[str(refusal)], status="FAIL",
                    fields={"ok": False, "repo": repo}))
            manifests.append(manifest)
            lines.extend(render_manifest(manifest))
        # The read layer stands as the act's last step
        # (domaininit.apply_read_layer_or_refuse): the
        # prepared presentation state is what the
        # serve's state poll answers from, and an act
        # that populates without standing it leaves the
        # server half-initialized.
        from .domaininit import apply_read_layer_or_refuse

        try:
            apply_read_layer_or_refuse(db)
        except DomainInitError as refusal:
            return _emit(ctx, Found(
                lines=[*lines, str(refusal)], status="FAIL",
                fields={"ok": False, "reason": "read layer refused"}))
        lines.append("read layer: standing views and prepared "
                     "presentation state applied")
    finally:
        db.close()
    out = getattr(ctx.args, "out", None)
    if out:
        Path(out).write_text(
            json.dumps(manifests, indent=2) + "\n", encoding="utf-8")
        lines.append(f"manifest written to {out}")
    fields = {
        "repos": len(manifests),
        "acts": [m["act"] for m in manifests],
        "requests_issued": sum(
            m["cost"]["requests_issued"] for m in manifests
            if m["act"] != "already-populated"),
        "dsn": mask_dsn(dsn),
    }
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def _relay_dsn(ctx) -> str:
    """The relay commands' DSN resolution, in populate's
    form: a deployment declaring the domain layer names
    its declared database first, then --dsn, then the
    domain DSN's environment variable. The value is
    never printed."""
    import os

    from .setup import DSN_ENV

    deployment = getattr(ctx.args, "deployment", None)
    dsn = getattr(ctx.args, "dsn", None) or ""
    if deployment and not dsn:
        config = load_deployment(deployment)
        if config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    return dsn


def _relay_connect(ctx):
    """Open the relay's acting connection, or the
    plain-words refusal the command answers with:
    (connection, None) or (None, Found)."""
    from .domaininit import names_domain_database
    from .setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the relay stands on the domain layer's "
                   "PostgreSQL: name its DSN (--dsn, a deployment "
                   "declaring the domain layer, or the "
                   f"{DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def relay_ask_cmd(ctx) -> tuple[str, dict]:
    """The relay's ask (issue #1821): one call — the
    entry written and the worker flagged in one
    transaction, then the wait as the call's second
    half, the answer printed as the call's own return.
    The wait is re-enterable: --relay-id (or the
    standing flag) re-attaches, --no-wait returns with
    the entry standing, and a --timeout cut leaves the
    entry and the flag exactly as they stood."""
    from .domainrelay import (
        RelayRefusal, RelayTimeout, RelayWriter, settle_answered,
        wait_for_answer,
    )

    worker = str(getattr(ctx.args, "worker", "") or "")
    target = str(getattr(ctx.args, "target", "") or "")
    message = str(getattr(ctx.args, "message", "") or "")
    relay_id = getattr(ctx.args, "relay_id", None)
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    writer = RelayWriter(db)
    try:
        entry = writer.ask(worker, target, message,
                           relay_id=relay_id)
    except RelayRefusal as refused:
        db.close()
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False}))
    if not entry.open:
        # A re-attach onto an answered entry: the answer
        # returns at once, and the resume's flag-clear
        # lands in the same act — the settle the wait's
        # own wake performs.
        settled = settle_answered(writer, worker, entry)
        db.close()
        return _emit(ctx, Found(
            lines=[str(settled.answer)], status="PASS",
            fields={"ok": True, "relay_id": settled.id,
                    "answered_by": settled.answered_by_name}))
    if bool(getattr(ctx.args, "no_wait", False)):
        db.close()
        return _emit(ctx, Found(
            lines=[f"relay entry {entry.id} stands open — "
                   f"{worker} stands parked, flagged "
                   "direction_requested; the wait re-enters "
                   "by re-firing the ask"],
            status="PASS",
            fields={"ok": True, "relay_id": entry.id,
                    "parked": True}))
    import psycopg

    listen_db = psycopg.connect(_relay_dsn(ctx))
    try:
        answered = wait_for_answer(
            listen_db, db, entry.id, worker,
            timeout=getattr(ctx.args, "timeout", None))
    except RelayTimeout as cut:
        return _emit(ctx, Found(
            lines=[str(cut)], status="INFO",
            fields={"ok": True, "relay_id": entry.id,
                    "waiting": True}))
    except RelayRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False, "relay_id": entry.id}))
    finally:
        listen_db.close()
        db.close()
    return _emit(ctx, Found(
        lines=[str(answered.answer)], status="PASS",
        fields={"ok": True, "relay_id": answered.id,
                "answered_by": answered.answered_by_name}))


def relay_answer_cmd(ctx) -> tuple[str, dict]:
    """The relay's desk side (issue #1821): the answer
    written to the entry's own row — or, under --close,
    the desk's closing words standing as the answer.
    The write's notice is the waiter's wake."""
    from .domainrelay import RelayRefusal, RelayWriter

    worker = str(getattr(ctx.args, "worker", "") or "")
    entry_id = int(getattr(ctx.args, "entry", 0) or 0)
    answer = str(getattr(ctx.args, "answer", "") or "")
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    writer = RelayWriter(db)
    try:
        if bool(getattr(ctx.args, "close", False)):
            entry = writer.close(entry_id, worker, answer)
            verb = "closed"
        else:
            entry = writer.answer(entry_id, worker, answer)
            verb = "answered"
    except RelayRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False}))
    finally:
        db.close()
    return _emit(ctx, Found(
        lines=[f"relay entry {entry.id} {verb} by {worker} — "
               "the waiter wakes on the write"],
        status="PASS",
        fields={"ok": True, "relay_id": entry.id,
                "answered_by": entry.answered_by_name}))


def _record_connect(ctx):
    """Open the assignment record's read connection, in
    populate's DSN form (a deployment declaring the
    domain layer first, then --dsn, then the domain
    DSN's environment variable; the value is never
    printed), or the plain-words refusal the command
    answers with: (connection, None) or (None, Found)."""
    from .domaininit import names_domain_database
    from .setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the assignment record stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, or the "
                   f"{DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def assignment_record_cmd(ctx) -> tuple[str, dict]:
    """The assignment record's read (GR #1187, slice
    S1): the refill outcomes and the shadow record
    together — the would-be assignments the shadow
    computed, the gradings they stand under, and the
    seatings the loop actually took, read off the
    domain layer's tables. Read-class: the command
    writes nothing, and its MCP op is classified read
    with it (GR #1191's gap 3)."""
    from .domainshadow import read_record

    desk = str(getattr(ctx.args, "desk", "") or "") or None
    limit = int(getattr(ctx.args, "limit", 50) or 50)
    db, refusal = _record_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        record = read_record(db, desk=desk, limit=limit)
    finally:
        db.close()
    lines: list[str] = []
    for row in record["shadow"]:
        pick = row["pick"]
        if pick is not None:
            members = ", ".join(
                f"issue {member['issue_id']}"
                f" (tree {member['worktree_name']})"
                for member in pick.get("members", ()))
            head = (f"shadow {row['id']} [{row['experiment']}] "
                    f"{row['desk']}: would seat grouping issue "
                    f"{row['grouping_issue_id']} — {members}")
        else:
            head = (f"shadow {row['id']} [{row['experiment']}] "
                    f"{row['desk']}: stood on the leg {row['leg']}")
            if row["member_issue_id"] is not None:
                head += f" (member issue {row['member_issue_id']})"
        lines.append(head)
        if row["grade"] is not None:
            lines.append(
                f"  graded {row['grade']}: {row['grade_detail']}")
        else:
            lines.append("  ungraded — no seating stands against it yet")
    for row in record["outcomes"]:
        lines.append(
            f"{row['kind']} [{row['desk']}]: {row['summary']}")
    if not lines:
        lines.append("the assignment record stands empty")
    fields = {
        "ok": True,
        "shadow_rows": len(record["shadow"]),
        "outcomes": len(record["outcomes"]),
        "ungraded": sum(
            1 for row in record["shadow"] if row["grade"] is None),
    }
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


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
        from .direction import direction_event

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
    from .emit import run_emit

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
    from .surfaceadapter import _load_cursor, _save_cursor, adapter_for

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


def _pool_connect(ctx):
    """Open the worktree pool's acting connection, in
    populate's DSN form (a deployment declaring the
    domain layer first, then --dsn, then the domain
    DSN's environment variable; the value is never
    printed), or the plain-words refusal the command
    answers with: (connection, None) or (None, Found)."""
    from .domaininit import names_domain_database
    from .setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the worktree pool stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, or the "
                   f"{DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def worktrees_cmd(ctx) -> tuple[str, dict]:
    """The worktree assignment pool (issues #1731,
    #1958): one act of the pool's fill — prepare,
    release, cycle — or its standing state read off the
    domain layer's worktree_queue. The acts run the git
    substrate and write what stands through the write
    side's bridge; the assignment itself is the draw's
    act (domainassign), not this command's. The list
    reads rows and touches nothing."""
    from dataclasses import replace as _replace

    from .domainpool import DomainPool
    from .worktreepool import PoolRefusal, load_config

    args = ctx.args
    action = getattr(args, "action", None) or "list"
    db, refusal = _pool_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        workspace = getattr(args, "workspace", None) \
            or str(Path.home() / "workspace")
        config = load_config(getattr(args, "config", None),
                             workspace)
        repo = getattr(args, "repo", None) or ""
        if repo and getattr(args, "size", None):
            pool_repo = config.repo(repo)
            config.repos[repo] = _replace(
                pool_repo,
                size=int(getattr(args, "size", None)
                         or pool_repo.size),
            )
        pool = DomainPool(config, db)
        now = time.time()
        if action == "list":
            repos = [repo] if repo else sorted(config.repos)
            lines = []
            total_free = 0
            total_held = 0
            for name in repos:
                for row in pool.state(name):
                    if row["state"] == "taken":
                        total_held += 1
                        lines.append(
                            f"{row['repo']} {row['path']} — "
                            f"taken by {row['worker'] or 'a Job'}"
                            f" (job {row['job_id']})")
                    else:
                        total_free += 1
                        lines.append(
                            f"{row['repo']} {row['path']} — "
                            f"prepped, standing free")
            if not lines:
                lines = ["the pool's queue stands empty"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "trees": total_free + total_held,
                    "free": total_free,
                    "held": total_held,
                }))
        if not repo:
            return _emit(ctx, Found(
                lines=[f"the {action} act names its repo "
                       f"(--repo, the domain's full name)"],
                status="FAIL", fields={"ok": False}))
        if action == "prepare":
            acts = pool.prepare(repo, now)
            lines = [
                f"{a['action']}: {a['path']}" for a in acts
            ] or [f"{repo}'s pool already stands at its "
                  f"configured size"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"acts": acts}))
        if action == "release":
            result = pool.release(
                repo, now,
                worker=getattr(args, "worker", None) or "",
                path=getattr(args, "path", None) or "",
            )
            return _emit(ctx, Found(
                lines=[
                    f"released {result['path']} — reset, "
                    f"verified, standing prepared",
                ],
                status="PASS", fields=result))
        if action == "cycle":
            result = pool.cycle(repo, now)
            lines = [
                f"reaped {len(result['reaped'])} finished "
                f"take(s); prepared "
                f"{len(result['prepared'])} tree(s); "
                f"{len(result['standing'])} standing",
            ]
            lines += [
                f"refused: {r['path']} — {r['refusal']}"
                for r in result["refused"]
            ]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "reaped": len(result["reaped"]),
                    "prepared": len(result["prepared"]),
                    "refused": len(result["refused"]),
                    "standing": len(result["standing"]),
                }))
        return _emit(ctx, Found(
            lines=[
                f"no pool act is named {action!r}: the acts "
                f"are prepare, release, cycle, list — the "
                f"assignment itself is the draw's act "
                f"(domainassign), not the pool's",
            ],
            status="FAIL", fields={"ok": False}))
    except PoolRefusal as refusal:
        return _emit(ctx, Found(
            lines=[str(refusal)], status="FAIL",
            fields={"ok": False}))
    finally:
        db.close()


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


def board_reconcile_cmd(ctx) -> tuple[str, dict]:
    """One run of the board-state reconciler (issue #1140): read
    the named repos' boards, compute the reconcile set and the
    flag set, and report them. Under --apply the reconcile set
    is acted and the flags posted — the separate, stated
    act boardstate.py states. Under --apply with a journal
    named (--deployment or --journal), the run also emits its
    flags into the journal as events and routes their signals
    (issue #1183, flagemit.py's stated form): emission is an
    act of the apply run, so a report run raises nothing
    anywhere. With a journal named, the grouping axis's flags
    are journal-carried and not posted (issue #1368), and the
    filing axis's flags ride the same carriage (issue #1413;
    the declarations forms, issues #1517 and #1564);
    a journal-carried flag named under --face-exception posts
    once as the human exception. Without a journal the faces
    carry every flag, as they did before the move."""
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to reconcile (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    grace_hours = getattr(ctx.args, "grace_hours", None)
    grace = (float(grace_hours) if grace_hours is not None else 24.0) * 3600.0
    acts = GhBoardActs()

    def blocked_by_of(repo: str, number: int):
        try:
            return tuple(BlockerRef(n, s) for n, s in acts.blocked_by(repo, number))
        except Exception:
            return None  # an unread reading for this one issue, never a guessed empty

    def parent_of(repo: str, number: int):
        try:
            return acts.parent(repo, number)
        except Exception:
            return None  # an unread parent: the grouping axis claims no parentage

    def door_of(repo: str, record):
        try:
            return acts.door_reading(repo, record)
        except Exception:
            return None  # an unread door read: the grouping axis judges no door fact

    try:
        issues = read_board(GhGitHubSource(repos), blocked_by_of, repos,
                            parent_of, door_of)
    except Exception as exc:  # a board that cannot be read is a named unknown, never a zero
        return _emit(ctx, Found(lines=[f"a board read failed: {exc}"],
                                status="FAIL", fields={"ok": False}))
    plan = reconcile_board(issues, time.time(), grace)
    lines = plan_lines(plan)
    for repo in repos:
        note = acts.map_notes.get(repo)
        if note:
            lines.append(f"the grouping axis's door read did not stand "
                         f"for {repo}: {note}")
    fields = {
        "reconciled": len(plan.reconcile), "flagged": len(plan.flags),
        "standing": len(plan.standing), "skipped": len(plan.skipped),
        "applied": False, "emitted": 0,
    }
    if getattr(ctx.args, "apply", False):
        journal_named = (getattr(ctx.args, "deployment", None)
                         or getattr(ctx.args, "journal", None))
        exceptions = frozenset(
            part.strip() for part in
            (getattr(ctx.args, "face_exception", "") or "").split(",")
            if part.strip())
        lines.extend(apply_plan(
            plan, acts,
            journal_forms=(JOURNAL_FLAG_FORMS if journal_named
                           else frozenset()),
            face_exceptions=exceptions))
        fields["applied"] = True
        if journal_named:
            outcome = _emit_flag_events(ctx, plan)
            if isinstance(outcome, Found):
                return _emit(ctx, outcome)
            emit_lines, emit_fields = outcome
            lines.extend(emit_lines)
            fields.update(emit_fields)
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def gh_access_cmd(ctx) -> tuple[str, dict]:
    """The GitHub access token's standing read (GR #1586,
    ghaccess.py): the setup route's verification act for the
    token component — the host's access classified from
    `gh auth status` plus one bounded read per watched repo
    (the deployment's declared repos, or --repos). The named
    state stands in the output whatever the host's standing;
    the token's value is never read — the account login is
    the most the read names."""
    from .ghaccess import read_access, render_access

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
    from . import statefold
    from .figcheck import evaluate_figcheck, figcheck_events
    from .queue_model import QueueConfig
    from .queue_source import DictQueueSource, LiveQueueSource
    from .runtime_source import SessionFilesSource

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
    from .mergeregen import parse_targets, run_regen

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


def _emit_flag_events(ctx, plan) -> tuple[list[str], dict] | Found:
    """The apply run's emission half (issue #1183): append each
    newly raised flag's journal event and route its signals to
    the deployment's inbox, under the latch record. Returns the
    report lines and fields, or a Found refusal — a journal,
    desks record, or state the run cannot read is a named
    defect that refuses the emission, never a guessed one."""
    from .flagemit import emit_flags, parse_board_desks
    from .router import ListSink

    try:
        journal, config = _journal_for(ctx)
    except Exception as exc:
        return Found(lines=[f"the emission's journal cannot be opened: {exc}"],
                     status="FAIL", fields={"ok": False})
    desks: dict = {}
    desks_path = getattr(ctx.args, "desks", None)
    desks_record = None
    if desks_path:
        try:
            desks_record = json.loads(Path(desks_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            journal.close()
            return Found(lines=[f"the board-desks record at {desks_path} cannot be read: {exc}"],
                         status="FAIL", fields={"ok": False})
    elif isinstance(config.get("board_desks"), dict):
        desks_record = config["board_desks"]
    if desks_record is not None:
        try:
            desks = parse_board_desks(desks_record)
        except ValueError as exc:
            journal.close()
            return Found(lines=[f"the board-desks record does not parse: {exc}"],
                         status="FAIL", fields={"ok": False})
    deployment = getattr(ctx.args, "deployment", None)
    state_path = getattr(ctx.args, "state", None)
    if not state_path and deployment:
        state_path = str(Path(deployment) / "board-flag-state.json")
    if not state_path:
        state_path = str(Path(getattr(ctx.args, "journal")).with_suffix(".board-flag-state.json"))
    state: dict = {}
    if Path(state_path).is_file():
        try:
            state = json.loads(Path(state_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}  # a lost latch record re-opens episodes (flagemit.py's stated term)
    emission, next_state = emit_flags(plan, state, time.time(), desks)
    for event in emission.events:
        journal.append(event)
    inbox = getattr(ctx.args, "inbox", None) or config.get("inbox")
    if emission.signals and inbox:
        sink = ListSink(inbox)
        for signal in emission.signals:
            sink.emit(signal)
    Path(state_path).parent.mkdir(parents=True, exist_ok=True)
    Path(state_path).write_text(json.dumps(next_state, indent=1, sort_keys=True),
                                encoding="utf-8")
    journal.close()
    lines = []
    for key in emission.fired:
        lines.append(f"flag event fired: {key} — journaled and routed")
    for key in emission.latched:
        lines.append(f"flag latched: {key} — standing, silent this episode")
    for key in emission.cleared:
        lines.append(f"flag episode cleared: {key}")
    unnamed = sorted({flag.issue.repo for flag in plan.flags} - set(desks))
    for repo in unnamed:
        lines.append(f"board {repo} names no owning desk in the record — "
                     "its flags journal and route to the orchestrator alone")
    fields = {
        "emitted": len(emission.events), "latched": len(emission.latched),
        "episodes_cleared": len(emission.cleared),
        "signals": len(emission.signals), "flag_state": state_path,
    }
    return lines, fields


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
    from .queue_source import snapshot_from_state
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
    from .typedstore import StoreBoard, open_typed_store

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
        from .router import ListSink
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


def wake_script_cmd(ctx) -> tuple[str, dict]:
    """Generate one desk's wake hook (GR #1565): the generic
    script and the worker instruction, from the desk's
    registry entry in the typed store. The desk must stand
    registered with its chat — the hook's delivery field
    addresses that chat, and a hook for an unregistered desk
    would wake nobody, so the command refuses rather than
    generating a silent one."""
    from .deliveries import wake_prompt, wake_script
    from .typedstore import open_typed_store

    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    if not desk:
        return _emit(ctx, Found(lines=["name the desk (--desk)"],
                                status="FAIL", fields={"ok": False}))
    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    journal_ref = getattr(ctx.args, "journal", None)
    if deployment:
        config = load_deployment(deployment)
        journal_ref = config.get("journal")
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


# ------------------------------------------------------------------
# The resource queue system (GR #1726): the front doors over
# resourcequeue.py — submit / wait / status / run, the config
# entries, and the monitor's fold.
# ------------------------------------------------------------------

def _queue_config(ctx) -> QueueConfig:
    config = getattr(ctx.args, "config", None)
    return QueueConfig.load(config) if config else QueueConfig.packaged()


def _queue(ctx) -> ResourceQueue:
    config = _queue_config(ctx)
    return ResourceQueue(config.entry(getattr(ctx.args, "resource")))


def queue_resources_cmd(ctx) -> tuple[str, dict]:
    config = _queue_config(ctx)
    lines = []
    for entry in config.entries.values():
        classes = ", ".join(
            rule.name + ("" if rule.counts_against_cap else " (off-cap)")
            for rule in entry.classes) or "none"
        lines.append(
            f"{entry.name}: cap {entry.cap}, enforcement {entry.enforcement}, "
            f"classes {classes} — state {entry.state_dir}, "
            f"journal {entry.journal or 'no carriage declared'}")
    lines.append(f"config: {config.source}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"resources": sorted(config.entries)}))


def queue_submit_cmd(ctx) -> tuple[str, dict]:
    args = ctx.args
    try:
        queue = _queue(ctx)
        record = queue.submit(
            title=args.title, submitted_by=args.by, job_class=args.job_class,
            command=getattr(args, "job_command", "") or "",
            cwd=getattr(args, "cwd", "") or "",
            issue=getattr(args, "issue", "") or "",
            door=getattr(args, "door", "") or "",
            priority=int(getattr(args, "priority", 0) or 0))
    except QueueRefusal as refusal:
        return _emit(ctx, Found(lines=[f"refused: {refusal}"], status="FAIL",
                                fields={"ok": False, "refusal": str(refusal)}))
    lines = [f"submitted {record['id']} to {queue.entry.name} ({record['status']})"]
    fields = {"ok": True, "job": record["id"], "resource": queue.entry.name}
    started = queue.admit()
    if started:
        lines.append(f"admitted: {', '.join(started)}")
    if getattr(args, "wait", False):
        code = queue.wait(record["id"], timeout=getattr(args, "timeout", None))
        outcome = (queue.record(record["id"]) or {}).get("status", "unknown")
        lines.append(f"wait: {outcome} (exit {code})")
        fields.update({"outcome": outcome, "exit_code": code})
        return _emit(ctx, Found(lines=lines, status="PASS" if code == 0 else "FAIL",
                                fields=fields))
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def queue_status_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    job = getattr(ctx.args, "job", "") or ""
    face = queue.status(job)
    if job:
        record = face.get("job")
        if record is None:
            return _emit(ctx, Found(lines=[face.get("unknown", "unknown job")],
                                    status="FAIL", fields={"ok": False}))
        lines = [f"{record['id']}: {record['status']} — {record['title']} "
                 f"(class {record['class']}, by {record['submitted_by']})"]
        if record.get("exit_code") is not None:
            lines.append(f"exit {record['exit_code']}")
        if record.get("reason"):
            lines.append(f"reason: {record['reason']}")
        return _emit(ctx, Found(lines=lines, status="PASS",
                                fields={"job": record["id"], "outcome": record["status"]}))
    counts = ", ".join(f"{k} {v}" for k, v in sorted(face["counts"].items())) or "no jobs"
    lines = [
        f"{face['resource']}: enforcement {face['enforcement']}, cap {face['cap']} — {counts}",
        f"running: {', '.join(face['running']) or 'none'}",
        f"waiting: {', '.join(face['waiting']) or 'none'}",
        f"journal: {face['journal']}",
    ]
    if face["carriage_error"]:
        lines.append(f"carriage error: {face['carriage_error']}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"resource": face["resource"], "counts": face["counts"]}))


def queue_wait_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    job = ctx.args.job
    code = queue.wait(job, timeout=getattr(ctx.args, "timeout", None))
    record = queue.record(job)
    if record is None:
        return _emit(ctx, Found(lines=[f"unknown job {job} in the {queue.entry.name} queue"],
                                status="FAIL", fields={"ok": False, "exit_code": 2}))
    lines = [f"{job}: {record['status']} (exit {code})"]
    tail = int(getattr(ctx.args, "tail", 0) or 0)
    if tail:
        from pathlib import Path as _Path

        log = _Path(queue.entry.state_dir) / "logs" / f"{job}.log"
        if log.is_file():
            lines.extend(log.read_text(encoding="utf-8", errors="replace")
                         .splitlines()[-tail:])
    return _emit(ctx, Found(lines=lines, status="PASS" if code == 0 else "FAIL",
                            fields={"ok": code == 0, "job": job,
                                    "outcome": record["status"], "exit_code": code}))


def queue_run_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    if not getattr(ctx.args, "serve", False):
        started = queue.admit()
        lines = [f"admitted: {', '.join(started)}" if started else "no jobs admitted"]
        return _emit(ctx, Found(lines=lines, status="PASS",
                                fields={"admitted": started}))
    interval = float(getattr(ctx.args, "interval", 2.0) or 2.0)
    ctx.out.append(f"runner standing on {queue.entry.name} (interval {interval}s)")
    try:
        while True:
            queue.admit()
            time.sleep(interval)
    except KeyboardInterrupt:
        return _emit(ctx, Found(lines=["runner stood down"], status="PASS", fields={}))


def queue_monitor_cmd(ctx) -> tuple[str, dict]:
    journal, _config = _journal_for(ctx)
    snapshot = monitor_snapshot(journal, getattr(ctx.args, "resource", "") or "")
    journal.close()
    return _emit(ctx, Found(lines=render_snapshot(snapshot), status="PASS",
                            fields={"resources": snapshot["resources"],
                                    "events_folded": snapshot["events_folded"]}))
