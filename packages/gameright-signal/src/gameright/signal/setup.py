"""Setup: the shipped setup surface (the Author's addition 1,
2026-12-17).

The system stands up from this package's own routes alone — no
house knowledge, no chat context. `gameright signal setup` performs
the whole stand-up:

1. lays down a deployment directory: the journal (SQLite, the
   settled store), the token file, the signal inbox, and a
   `deployment.json` carrying the deployment's own configuration
   (repos watched, endpoint host/port, the webhook secret);
2. issues the first per-agent publish tokens — shown once, in this
   command's output, and stored only as hashes;
3. generates the deployment's webhook secret;
4. proves the stand-up against itself: appends a
   `deployment.started` event, reads it back, and verifies the
   journal's chain — a setup that cannot do this has not stood up.

What setup does not do: choose your transport (the endpoint is
transport-agnostic; the house reaches it through a Tailscale
Funnel, a hosted deployment fronts it its own way), or register the
GitHub webhook (a step only the repo's owner can perform — the
output names the exact URL, secret and event set to register).
"""

from __future__ import annotations

import json
import secrets
import time
from pathlib import Path

from gameright.core.found import Found

from .envelope import make_event
from .journal import SqliteJournal
from .tokens import TokenStore

SETUP_STEPS = [
    "gameright signal setup --root <deployment-dir> --repos owner/repo[,owner/repo...] [--agent NAME ...]",
    "  lays down the deployment (journal, tokens, inbox, deployment.json), issues the",
    "  first publish tokens (shown once — store them where the named agent reads them),",
    "  and verifies the journal against itself.",
    "gameright signal serve --deployment <deployment-dir>",
    "  runs the publish endpoint + GitHub webhook receiver from the deployment's config.",
    "Register a GitHub webhook on each watched repo: the payload URL is your endpoint's",
    "  /webhooks/github, the secret is the deployment's webhook_secret, content type",
    "  application/json, events: issues, issue comments, pull requests, pull request",
    "  review comments, and check runs.",
    "Publish movement with a token: POST /events with 'Authorization: Bearer <token>';",
    "  read the journal with `gameright signal tail --deployment <deployment-dir>`.",
]


def run_setup(
    root: str,
    repos: list[str],
    agents: list[str],
    *,
    port: int = 8790,
    host: str = "127.0.0.1",
) -> Found:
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

    tokens = TokenStore(tokens_path)
    issued: dict[str, str] = {}
    for agent in agents or ["main"]:
        issued[agent] = tokens.issue(agent)

    webhook_secret = secrets.token_urlsafe(32)
    config = {
        "journal": str(journal_path),
        "tokens": str(tokens_path),
        "inbox": str(inbox_path),
        "repos": repos,
        # Which boards carry claims as the `claimed` label (the
        # GitHub adapter's claim_boards): a deployment declares
        # them here — "label" or "comment" per repo; an absent
        # repo is read by comment, the §4.0 default.
        "claim_boards": {},
        "host": host,
        "port": port,
        "webhook_secret": webhook_secret,
    }
    config_path.write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")

    journal = SqliteJournal(journal_path)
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

    lines.append(f"Deployment laid down at {base}:")
    lines.append(f"  journal:  {journal_path} (SQLite, append-only, hash-chained)")
    lines.append(f"  tokens:   {tokens_path} (hashes only, mode 0600)")
    lines.append(f"  inbox:    {inbox_path}")
    lines.append(f"  config:   {config_path}")
    lines.append(f"  repos watched: {', '.join(repos) if repos else '(none declared)'}")
    lines.append("")
    lines.append("Publish tokens — shown ONCE, now; store each where its agent reads it:")
    for agent, token in issued.items():
        lines.append(f"  {agent}: {token}")
    lines.append(f"GitHub webhook secret (register it on each watched repo): {webhook_secret}")
    lines.append(f"Webhook events: issues, issue_comment, pull_request, pull_request_review_comment, check_run")
    lines.append(f"Self-test: deployment.started appended at seq {seq}, read back, chain verifies: {proven}")
    lines.append("Next: gameright signal serve --deployment " + str(base))
    return Found(
        lines=lines,
        status="PASS" if proven else "FAIL",
        fields={"ok": proven, "seq": seq, "agents": sorted(issued), "root": str(base)},
    )


def load_deployment(root: str) -> dict:
    config_path = Path(root) / "deployment.json"
    return json.loads(config_path.read_text(encoding="utf-8"))
