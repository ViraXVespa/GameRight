from __future__ import annotations
import json
import os
import secrets
import time
from pathlib import Path
from gameright.core.found import Found
from ..envelope import configure_display_tz, make_event
from ..journal import journal_backend_for, open_journal
from ..tokens import TokenStore
from .vocabulary import DSN_ENV, GUIDED_LOCAL_AGENT, ONE_TOKEN_REASON, mask_dsn
from .record import _deployment_config
from .report import _setup_report


def run_setup(
    root: str,
    repos: list[str],
    agents: list[str],
    *,
    port: int = 8790,
    host: str = "127.0.0.1",
    display_tz: str = "UTC",
    flag_receiver: str = "flag-desk",
    journal_backend: str = "sqlite",
    journal_dsn: str = "",
    guided: bool = False,
    domain_init: bool = False,
) -> Found:
    # One publish token per deployment (GR #1659). Naming more
    # than one agent is the per-surface issue path: refuse it
    # before anything is laid down, and name the reason.
    if len(agents) > 1:
        return Found(
            lines=[ONE_TOKEN_REASON],
            status="FAIL",
            fields={"ok": False, "reason": "one publish token per deployment"},
        )
    bearer = agents[0] if agents else (
        GUIDED_LOCAL_AGENT if guided else "orchestrator"
    )
    base = Path(root)
    base.mkdir(parents=True, exist_ok=True)
    journal_path = base / "journal.db"
    tokens_path = base / "tokens.json"
    inbox_path = base / "inbox.jsonl"
    config_path = base / "deployment.json"

    lines: list[str] = []
    if config_path.is_file():
        lines.append(f"A deployment already stands at {base} — setup is not re-run over it.")
        return Found(lines=lines, status="FAIL", fields={"ok": False, "reason": "deployment exists"})

    # The journal's declared store (GR #1091): Postgres is the
    # flagship store, the deployment's declared form, its
    # DSN named on the command line or through the environment,
    # and carried in deployment.json like the webhook secret —
    # the deployment's own secret-keeping, never printed here.
    # SQLite stands as the afterthought backend where a
    # deployment declares nothing.
    backend = (journal_backend or "sqlite").strip().lower()
    if backend not in ("sqlite", "postgres"):
        lines.append(f"Unknown journal backend {journal_backend!r} — sqlite or postgres.")
        return Found(lines=lines, status="FAIL", fields={"ok": False, "reason": "unknown journal backend"})
    dsn = journal_dsn or os.environ.get(DSN_ENV, "")
    if backend == "postgres" and not dsn:
        lines.append(
            "The postgres journal backend needs its DSN: --journal-dsn, or the "
            f"{DSN_ENV} environment variable."
        )
        return Found(lines=lines, status="FAIL", fields={"ok": False, "reason": "postgres backend without a DSN"})
    journal_ref: str = dsn if backend == "postgres" else str(journal_path)

    # The domain declaration's eligibility, stated at
    # the act that would carry it out (GR #1834): the
    # domain layer's home is the deployment's Postgres
    # database, and a deployment on another store has
    # no such home. Setup refuses the declaration in
    # plain words before anything is laid down — the
    # refusal stands here, in the setup act, never at
    # a serve start: the serve's startup takes no step
    # the declaration could be refused over.
    if domain_init and backend != "postgres":
        lines.append(
            "domain_init is declared but this deployment's database "
            "is not Postgres — the domain layer stands on "
            "PostgreSQL, and this deployment has no such home; "
            "setup does not lay down a declaration it cannot "
            "honour. Declare --journal-backend postgres with its "
            "DSN, or drop --domain-init."
        )
        return Found(lines=lines, status="FAIL", fields={"ok": False, "reason": "domain_init on a non-Postgres deployment"})

    # A Postgres deployment proves its journal opens before
    # anything is laid down: an unreachable server is a named
    # refusal with nothing written, never a half-laid deployment
    # the deployment-exists guard would then make sticky.
    journal = None
    if backend == "postgres":
        try:
            journal = open_journal(journal_ref)
        except Exception as exc:
            lines.append(f"The Postgres journal did not open at {mask_dsn(dsn)}: {exc}")
            return Found(lines=lines, status="FAIL", fields={"ok": False, "reason": "postgres journal did not open"})

    tokens = TokenStore(tokens_path)
    # The one bearer (GR #1659). Unnamed, the standing form
    # uses orchestrator and the guided form uses muse — the
    # name the serve stamps as ingress, not a surface. A
    # surface names itself with --desk and --worker.
    issued = {bearer: tokens.issue(bearer)}

    # The guided form places that one token beside the
    # deployment, in a file its readers read (GR #1556): the
    # hash store above stays the verification record, and the
    # placed file is the deployment's copy — the shape the
    # house's deployments already keep — so no operator
    # transcribes a token out of this output by hand.
    placed: dict[str, Path] = {}
    if guided:
        for agent, token in issued.items():
            token_path = base / f"{agent}.token"
            token_path.write_text(token + "\n", encoding="utf-8")
            token_path.chmod(0o600)
            placed[agent] = token_path

    webhook_secret = secrets.token_urlsafe(32)
    config = _deployment_config(
        domain_init=domain_init, journal_ref=journal_ref, tokens_path=tokens_path,
        inbox_path=inbox_path, repos=repos, display_tz=display_tz,
        flag_receiver=flag_receiver, host=host, port=port, webhook_secret=webhook_secret,
    )
    config_path.write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")

    if journal is None:
        journal = open_journal(journal_ref)
    event = make_event(
        "deployment.started", occurred_at=time.time(), observed_at=time.time(),
        provenance="reported", source_key=f"deployment:{base.name}:started",
        source_record={"repos": repos, "agents": sorted(issued)},
        ingress="setup", summary=f"Signaling deployment stood up at {base}",
    )
    result = journal.append(event)
    seq = result.seq
    read = journal.read(from_seq=seq)
    verdict = journal.verify()
    journal.close()
    proven = len(read.events) == 1 and read.events[0][1].event_id == event.event_id and verdict.ok

    _setup_report(
        lines, base=base, backend=backend, domain_init=domain_init, dsn=dsn,
        journal_path=journal_path, tokens_path=tokens_path, inbox_path=inbox_path,
        config_path=config_path, host=host, port=port, repos=repos, issued=issued,
        placed=placed, webhook_secret=webhook_secret, seq=seq, proven=proven, guided=guided,
    )
    return Found(
        lines=lines,
        status="PASS" if proven else "FAIL",
        fields={"ok": proven, "seq": seq, "agents": sorted(issued), "root": str(base),
                "journal_backend": backend, "guided": guided,
                "domain_init": bool(domain_init)},
    )


def load_deployment(root: str) -> dict:
    config_path = Path(root) / "deployment.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    # Loading a deployment applies its declared display timezone:
    # every rendered signal time from here reads in the
    # deployment's own zone (UTC when it declares none).
    configure_display_tz(config.get("display_tz") or "UTC")
    return config
