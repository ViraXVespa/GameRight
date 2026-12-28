from __future__ import annotations
from pathlib import Path
from .vocabulary import GUIDED_LOCAL_AGENT, mask_dsn


def _setup_report(
    lines: list[str],
    *,
    base: Path,
    dsn: str,
    surfaces_path: Path,
    inbox_path: Path,
    config_path: Path,
    host: str,
    port: int,
    repos: list[str],
    agents: list[str],
    webhook_secret: str,
    guided: bool,
) -> None:
    """Append the stand-up report, and the guided walk, to the setup lines."""
    lines.append(f"Deployment laid down at {base}:")
    # A domain deployment's database is the domain layer's
    # home, and the report names it as the domain's
    # (GR #1837) — not as the journal it does not stand as.
    lines.append(f"  domain:   {mask_dsn(dsn)} (PostgreSQL — the domain layer's database, the record itself)")
    lines.append(f"  surfaces: {surfaces_path} (mode 0600)")
    lines.append(f"  inbox:    {inbox_path}")
    lines.append(f"  config:   {config_path}")
    lines.append(f"  endpoint: http://{host}:{port} — serve reads host/port from deployment.json")
    lines.append(f"  repos watched: {', '.join(repos) if repos else '(none declared)'}")
    lines.append("")
    lines.append("Surfaces: enrol each one before it writes (GR #2322):")
    from ..surfaceadapter import driver_setup

    for agent in agents or ["<surface>"]:
        try:
            method = driver_setup(agent)["credential"]
        except ValueError:
            method = "github-device"
        if method == "github-device":
            lines.append(f"  gameright signal surface app --surface {agent}")
        lines.append(f"  gameright signal surface enroll --deployment {base} --surface {agent} ...")
    lines.append(f"GitHub webhook secret (register it on each watched repo): {webhook_secret}")
    lines.append(f"Webhook events: issues, issue_comment, pull_request, pull_request_review_comment, check_run, issue_dependencies, sub_issues, push")
    lines.append(f"Self-test: the deployment's database answered at {mask_dsn(dsn)} "
                 "(PostgreSQL — the domain layer's home); the stand-up stood "
                 "no schema and landed no corpus.")
    # The declaration's remaining setup step, named in the
    # act (GR #1834): the initialization — the domain schema
    # stood on the deployment's Postgres database, each
    # watched repo populated where it stands unpopulated,
    # the read layer applied — is the setup act's, performed
    # by the operator's populate command at stand-up, in the
    # form the new-server case takes. No serve start performs
    # any part of it: the serve that follows polls the state
    # the initialization stood, and a database it has not
    # reached is the setup act's unfinished business, met by
    # the populate command's own refusal or readiness — never
    # by the serve quietly populating it.
    lines.append("")
    lines.append("Domain layer: this deployment serves on the domain layer.")
    lines.append("Its data stands by the setup act's initialization, not by")
    lines.append("any serve start — run it once, at stand-up:")
    lines.append(f"  gameright signal populate --deployment {base}")
    lines.append("The serve then polls the state the initialization stood.")
    if guided:
        first = GUIDED_LOCAL_AGENT if GUIDED_LOCAL_AGENT in agents else agents[0]
        lines.append("")
        lines.append("Guided stand-up — the walk's next steps, in order")
        lines.append("(docs/signal-setup-guide.md walks each of these):")
        lines.append("  1. Stand the domain layer's data up (the initialization above):")
        lines.append(f"       gameright signal populate --deployment {base}")
        lines.append("  2. Serve the deployment (foreground — background it with your shell")
        lines.append("     or service manager):")
        lines.append(f"       gameright signal serve --deployment {base}")
        lines.append(f"     Check it answers:  GET http://{host}:{port}/health")
        lines.append('       ->  {"tables_standing": N, "presentation_generation": N}')
        lines.append(f"  3. Enrol your Muse: register '{first}'s GitHub App, enrol it here,")
        lines.append("     and sign the surface in:")
        lines.append(f"       gameright signal surface app --surface {first}")
        lines.append(f"       gameright signal surface enroll --deployment {base} --surface {first}")
        lines.append("         --client-id <id> --client-secret-file <file> --owner <your GitHub login>")
        lines.append(f"       gameright signal surface-setup --surface {first} --serve-url http://{host}:{port}")
        lines.append("         --client-id <id>")
        lines.append("     Its first movement, published under its own name:")
        lines.append(f"       gameright signal publish worker.started --summary \"Standing up the chain\"")
        lines.append(f"         --line \"<its own line, at most 15 words>\" --worker {first}-setup --surface {first}")
        lines.append("     and its finish, when the work is done:")
        lines.append(f"       gameright signal publish worker.finished --summary \"The chain stands\"")
        lines.append(f"         --line \"<its own line>\" --worker {first}-setup --surface {first}")
        lines.append(f"  4. See the chain on its page:  http://{host}:{port}/")
        lines.append("Next: gameright signal serve --deployment " + str(base))
    else:
        lines.append("Next: gameright signal serve --deployment " + str(base))
