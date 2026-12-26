from __future__ import annotations
import json
import os
import secrets
from pathlib import Path
from gameright.core.found import Found
from ..envelope import configure_display_tz
from ..journal import journal_backend_for
from ..tokens import TokenStore
from .vocabulary import DSN_ENV, GUIDED_LOCAL_AGENT, ONE_TOKEN_REASON, mask_dsn
from .record import _deployment_config
from .report import _setup_report


class _DomainProbeUnavailable(RuntimeError):
    """The Postgres driver the domain probe needs is absent."""


def _probe_domain_database(dsn: str) -> None:
    """Prove the deployment's database answers, before anything
    is laid down: a plain connect and close, standing no schema
    and landing no corpus (GR #1834)."""
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - the extra is the cure
        raise _DomainProbeUnavailable(
            "the domain deployment's database probe needs the "
            "psycopg driver — install the postgres extra: "
            "pip install 'gameright-signal[postgres]'"
        ) from exc
    probe = psycopg.connect(dsn, connect_timeout=10)
    probe.close()


def run_setup(
    root: str,
    repos: list[str],
    agents: list[str],
    *,
    port: int = 8790,
    host: str = "127.0.0.1",
    display_tz: str = "UTC",
    flag_receiver: str = "flag-desk",
    journal_dsn: str = "",
    guided: bool = False,
    domain_init: bool = False,
) -> Found:
    """Lay a domain deployment down (GR #2037): the deployment
    record (the Postgres DSN under "domain"), the token file,
    the command inbox — after the deployment's database has
    answered a plain probe. The journal deployment form stands
    archived with its stores: a stand-up that does not declare
    the domain layer is refused in contract form, before
    anything is laid down, and a standing "journal" record is
    refused by the serve and the journal commands in the same
    form. The guided form declares the domain layer itself —
    it is the guide's one standing form.

    The stand-up stands no schema and lands no corpus
    (GR #1834): initialization is the operator's populate act,
    named in the report as the remaining setup step."""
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
    tokens_path = base / "tokens.json"
    inbox_path = base / "inbox.jsonl"
    config_path = base / "deployment.json"

    if config_path.is_file():
        return Found(
            lines=[f"A deployment already stands at {base} — setup is not re-run over it."],
            status="FAIL",
            fields={"ok": False, "reason": "deployment exists"})

    domain_init = bool(domain_init or guided)
    if not domain_init:
        return Found(
            lines=[
                "refused: the stand-up stands domain deployments "
                "only — the journal deployment form stands "
                "archived (GR #2037). Declare the domain layer "
                "(--domain-init) with the deployment's Postgres "
                "DSN (--journal-dsn, or the "
                f"{DSN_ENV} environment variable).",
            ],
            status="FAIL",
            fields={"ok": False, "reason": "domain layer not declared"})

    dsn = journal_dsn or os.environ.get(DSN_ENV, "")
    if not dsn:
        return Found(
            lines=[
                "refused: the domain deployment needs its Postgres "
                "DSN: --journal-dsn, or the "
                f"{DSN_ENV} environment variable.",
            ],
            status="FAIL",
            fields={"ok": False,
                    "reason": "domain deployment without a DSN"})

    # The domain declaration's eligibility, stated at the act
    # that would carry it out (GR #1834): the domain layer's
    # home is the deployment's Postgres database, and a
    # reference naming a file names a store that stands
    # archived (GR #2037). Setup refuses in plain words before
    # anything is laid down.
    if journal_backend_for(dsn) != "postgres":
        return Found(
            lines=[
                "refused: this deployment's database is not "
                "Postgres — the domain layer stands on "
                "PostgreSQL, and a file reference names a store "
                "that stands archived (GR #2037); setup does not "
                "lay down a declaration it cannot honour. Name "
                "the Postgres DSN (--journal-dsn), or drop "
                "--domain-init.",
            ],
            status="FAIL",
            fields={"ok": False,
                    "reason": "domain_init on a non-Postgres deployment"})

    # A domain deployment proves its database answers before
    # anything is laid down: an unreachable server is a named
    # refusal with nothing written, never a half-laid deployment
    # the deployment-exists guard would then make sticky.
    try:
        _probe_domain_database(dsn)
    except _DomainProbeUnavailable as exc:
        return Found(
            lines=[f"refused: {exc}"],
            status="FAIL",
            fields={"ok": False, "reason": "psycopg not installed"})
    except Exception as exc:
        return Found(
            lines=[f"refused: the deployment's database did not "
                   f"answer at {mask_dsn(dsn)}: {exc}"],
            status="FAIL",
            fields={"ok": False,
                    "reason": "domain database did not answer"})

    base.mkdir(parents=True, exist_ok=True)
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

    inbox_path.write_text("", encoding="utf-8")
    webhook_secret = secrets.token_urlsafe(32)
    config = _deployment_config(
        dsn=dsn, tokens_path=tokens_path,
        inbox_path=inbox_path, repos=repos, display_tz=display_tz,
        flag_receiver=flag_receiver, host=host, port=port,
        webhook_secret=webhook_secret,
    )
    config_path.write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")

    lines: list[str] = []
    _setup_report(
        lines, base=base, dsn=dsn,
        tokens_path=tokens_path, inbox_path=inbox_path,
        config_path=config_path, host=host, port=port, repos=repos,
        issued=issued, placed=placed, webhook_secret=webhook_secret,
        guided=guided,
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={"ok": True, "agents": sorted(issued),
                "root": str(base), "guided": guided,
                "domain_init": True},
    )


def load_deployment(root: str) -> dict:
    config_path = Path(root) / "deployment.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    # Loading a deployment applies its declared display timezone:
    # every rendered signal time from here reads in the
    # deployment's own zone (UTC when it declares none).
    configure_display_tz(config.get("display_tz") or "UTC")
    return config
