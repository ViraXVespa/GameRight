from __future__ import annotations
from pathlib import Path
from .vocabulary import GUIDED_LOCAL_AGENT, mask_dsn


def _setup_report(
    lines: list[str],
    *,
    base: Path,
    backend: str,
    domain_init: bool,
    dsn: str,
    journal_path: Path,
    tokens_path: Path,
    inbox_path: Path,
    config_path: Path,
    host: str,
    port: int,
    repos: list[str],
    issued: dict[str, str],
    placed: dict[str, Path],
    webhook_secret: str,
    seq: int,
    proven: bool,
    guided: bool,
) -> None:
    """Append the stand-up report, and the guided walk, to the setup lines."""
    lines.append(f"Deployment laid down at {base}:")
    if backend == "postgres" and domain_init:
        # A domain-declared deployment's database is the
        # domain layer's home, and the report names it as
        # the domain's (GR #1837) — not as the journal it
        # does not stand as on such a deployment.
        lines.append(f"  domain:   {mask_dsn(dsn)} (PostgreSQL — the domain layer's database, the record itself)")
    elif backend == "postgres":
        lines.append(f"  journal:  {mask_dsn(dsn)} (Postgres, append-only, hash-chained, NOTIFY on append)")
    else:
        lines.append(f"  journal:  {journal_path} (SQLite, append-only, hash-chained)")
    lines.append(f"  tokens:   {tokens_path} (hashes only, mode 0600)")
    lines.append(f"  inbox:    {inbox_path}")
    lines.append(f"  config:   {config_path}")
    lines.append(f"  endpoint: http://{host}:{port} — serve reads host/port from deployment.json")
    lines.append(f"  repos watched: {', '.join(repos) if repos else '(none declared)'}")
    lines.append("")
    lines.append("Publish token — shown ONCE, now; store it where its readers read it:")
    for agent, token in issued.items():
        lines.append(f"  {agent}: {token}")
    for agent, path in placed.items():
        lines.append(f"  {agent}'s token is placed at {path} (mode 0600), where its reader reads it.")
    lines.append(f"GitHub webhook secret (register it on each watched repo): {webhook_secret}")
    lines.append(f"Webhook events: issues, issue_comment, pull_request, pull_request_review_comment, check_run, issue_dependencies, sub_issues, push")
    lines.append(f"Self-test: deployment.started appended at seq {seq}, read back, chain verifies: {proven}")
    if domain_init:
        # The declaration's remaining setup step, named
        # in the act (GR #1834): the initialization —
        # the domain schema stood on the deployment's
        # Postgres database, each watched repo populated
        # where it stands unpopulated, the read layer
        # applied — is the setup act's, performed by
        # the operator's populate command at stand-up,
        # in the form the new-server case takes. No
        # serve start performs any part of it: the serve
        # that follows polls the state the initialization
        # stood, and a database it has not reached is the
        # setup act's unfinished business, met by the
        # populate command's own refusal or readiness —
        # never by the serve quietly populating it.
        lines.append("")
        lines.append("Domain layer: this deployment serves on the domain layer.")
        lines.append("Its data stands by the setup act's initialization, not by")
        lines.append("any serve start — run it once, at stand-up:")
        lines.append(f"  gameright signal populate --deployment {base}")
        lines.append("The serve then polls the state the initialization stood.")
    if guided:
        first = GUIDED_LOCAL_AGENT if GUIDED_LOCAL_AGENT in issued else sorted(issued)[0]
        lines.append("")
        lines.append("Guided stand-up — the walk's next steps, in order")
        lines.append("(protocol/signal-setup-guide.md walks each of these):")
        lines.append(f"  1. Serve the deployment (foreground — background it with your shell")
        lines.append("     or service manager):")
        lines.append(f"       gameright signal serve --deployment {base}")
        lines.append(f"     Check it answers:  GET http://{host}:{port}/health")
        lines.append('       ->  {"events": N, "chain_ok": true}')
        lines.append(f"  2. Enroll your Muse: '{first}' is this deployment's first agent, and")
        lines.append(f"     its publish token stands in {placed[first]} — your Muse reads")
        lines.append("     it there. Its first movement, published under its own name:")
        lines.append(f"       gameright signal publish worker.started --summary \"Standing up the chain\"")
        lines.append(f"         --line \"<its own line, at most 15 words>\" --desk {first}")
        lines.append(f"         --worker {first}-setup --url http://{host}:{port} --token <{first}'s token>")
        lines.append("     and its finish, when the work is done:")
        lines.append(f"       gameright signal publish worker.finished --summary \"The chain stands\"")
        lines.append(f"         --line \"<its own line>\" --desk {first} --worker {first}-setup")
        lines.append(f"         --url http://{host}:{port} --token <{first}'s token>")
        lines.append("  3. Read the movement back:")
        lines.append(f"       gameright signal tail --deployment {base}")
        lines.append(f"  4. See the chain on its page:  http://{host}:{port}/")
        lines.append("Next: gameright signal serve --deployment " + str(base))
    else:
        lines.append("Next: gameright signal serve --deployment " + str(base))
