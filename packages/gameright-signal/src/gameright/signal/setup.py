"""Setup: the shipped setup surface (the Author's addition 1,
2026-12-17).

The system stands up from this package's own routes alone — no
house knowledge, no chat context. `gameright signal setup` performs
the whole stand-up:

1. lays down a deployment directory: the journal (Postgres, the
   flagship store of GR #1091, where the deployment declares
   it — or SQLite, the afterthought store for a small
   standalone deployment), the token file,
   the signal inbox, and a `deployment.json` carrying the
   deployment's own configuration (repos watched, endpoint
   host/port, the webhook secret, the journal's declared store);
2. issues the deployment's one publish token — shown once, in this
   command's output, and stored only as a hash;
3. generates the deployment's webhook secret;
4. proves the stand-up against itself: appends a
   `deployment.started` event, reads it back, and verifies the
   journal's chain — a setup that cannot do this has not stood up.

Where the deployment declares the domain layer (`--domain-init`,
GR #1772), the stand-up names one more setup step (GR #1834):
the initialization — the domain schema stood on the deployment's
Postgres database, each watched repo populated where it stands
unpopulated, the read layer applied — performed by the
operator's `signal populate` command at stand-up, in the form
the new-server case takes. Population is the one-time setup of
a new server's data and stands in the setup act, on the
operator's side of the line; no serve start performs any part
of it, and a declaration this act cannot honour (a deployment
whose database is not Postgres) is refused here in plain
words, before anything is laid down.

What setup does not do: choose your transport (the endpoint is
transport-agnostic; the house reaches it through a Tailscale
Funnel, a hosted deployment fronts it its own way), or register the
GitHub webhook (a step only the repo's owner can perform — the
output names the exact URL, secret and event set to register).

**The guided form (GR #1556).** ``--guided`` is the form the
guide (``protocol/signal-setup-guide.md``) walks a new operator
through: a single-machine deployment whole, with the choices
the guide states made by the act — the deployment directory
(:func:`guided_root`) when none is named, the local surface
enrolled under its standing name (:data:`GUIDED_LOCAL_AGENT`)
when no agents are named, the one publish token placed
beside the deployment in a file its readers read (the hash
store stays the verification record; the placed file is the
deployment's copy, mode 0600), and the walk's next steps
printed in order at the end of the output, so the command
and the guide read as one walk.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from gameright.core.found import Found

from .envelope import configure_display_tz, make_event
from .journal import journal_backend_for, open_journal
from .tokens import TokenStore

#: The environment variable a deployment may name its Postgres
#: DSN through, so the value need not ride a command line
#: (GR #1091). The DSN names the deployment's database — on a
#: domain-declared deployment, the domain layer's home — so
#: the variable carries the domain name (GR #1837); it carried
#: the journal's name while the domain layer's database stood
#: declared as a journal. Setup reads it only when no
#: --journal-dsn is given.
DSN_ENV = "GAMERIGHT_DOMAIN_DSN"

#: The guided form's standing defaults (GR #1556), stated in
#: the guide the form is walked by: the directory a guided
#: stand-up lays the deployment down in when the operator
#: names none — a single-machine deployment in the operator's
#: own home — and the name the local surface (the operator's
#: own Muse, the deployment's first agent) is enrolled under
#: when the operator names no agents. An operator's own
#: --root / --agents always displace them; they are the
#: guide's stated defaults, not hidden ones.
GUIDED_ROOT_NAME = "signal-deployment"
GUIDED_LOCAL_AGENT = "muse"

#: One publish token per deployment (GR #1659). Surfaces share
#: that bearer and name themselves with --desk and --worker.
#: The server stamps ingress from the bearer. Setup issues the
#: one token; the token command's issue path refuses with this
#: reason, and names it in the answer.
ONE_TOKEN_REASON = (
    "one publish token per deployment: surfaces share that bearer "
    "and name themselves with --desk and --worker; the server stamps "
    "ingress from the bearer. This command does not mint a token per surface."
)


def guided_root() -> Path:
    """The guided form's default deployment directory."""
    return Path.home() / GUIDED_ROOT_NAME


_CONNINFO_PASSWORD = re.compile(r"(?i)(password\s*=\s*)('[^']*'|\"[^\"]*\"|\S+)")


def mask_dsn(dsn: str) -> str:
    """A DSN with its password removed, for display: the host and
    database a reader needs, never the credential. Both of the
    DSN's forms are masked — the URI form drops its userinfo
    password; a keyword conninfo's ``password=`` value (quoted or
    bare) is redacted where it stands."""
    text = str(dsn)
    if journal_backend_for(text) == "postgres" and not text.startswith(
        ("postgres://", "postgresql://")
    ):
        return _CONNINFO_PASSWORD.sub(r"\1***", text)
    parts = urlsplit(text)
    netloc = parts.hostname or ""
    if parts.username:
        netloc = f"{parts.username}@{netloc}"
    if parts.port:
        netloc = f"{netloc}:{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, "", ""))

SETUP_STEPS = [
    "1. Lay down a deployment:\n"
    "     gameright signal setup --root <deployment-dir> --repos owner/repo[,owner/repo...]\n"
    "       [--agents NAME] [--port 8790] [--tz America/Chicago]\n"
    "       [--journal-backend postgres --journal-dsn postgres://...]\n"
    "   Writes the journal, the token file (hashes only), the command inbox and\n"
    "   deployment.json; prints the one publish token ONCE; and verifies the\n"
    "   journal against itself (a deployment.started event, read back, chain checked).\n"
    "   The journal store is Postgres where the deployment declares it\n"
    "   (--journal-backend postgres, the flagship store of issue #1091;\n"
    "   SQLite — the afterthought backend — stands where it declares nothing;\n"
    "   its DSN from --journal-dsn or the GAMERIGHT_DOMAIN_DSN environment\n"
    "   variable — written to deployment.json like the webhook secret, and\n"
    "   never printed; needs the package's postgres extra installed).\n"
    "   deployment.json also carries the deployment's own declarations: display_tz\n"
    "   (the timezone signal times render in; UTC until declared) and flag_receiver\n"
    "   (the desk flag signals route to; the role name flag-desk until the\n"
    "   deployment names its holder — set either with --tz / --flag-receiver at\n"
    "   setup, or by editing deployment.json).\n"
    "   New operators take the guided form instead: --guided makes the choices\n"
    "   the guide (protocol/signal-setup-guide.md) states — a single-machine\n"
    "   deployment in ~/signal-deployment when --root names none, the local\n"
    "   surface enrolled as 'muse' when --agents names none, the one publish\n"
    "   token placed beside the deployment for its readers — and prints the\n"
    "   walk's next steps in order at the end of the lay-down.",
    "2. Serve the endpoint (it runs in the foreground — background it with your\n"
    "   service manager or shell job control):\n"
    "     gameright signal serve --deployment <deployment-dir>\n"
    "   Host and port come from deployment.json. Check it is up:\n"
    "     GET /health  ->  {\"events\": N, \"chain_ok\": true}   (no token needed)",
    "3. Publish movement with the deployment's one token — the outside form.\n"
    "   Surfaces share that bearer and name themselves with --desk and --worker.\n"
    "   The server stamps the event's ingress from the token it accepted:\n"
    "   - CLI (builds the full envelope for you):\n"
    "       gameright signal publish <type> --summary \"...\" --url http://<host>:<port>\n"
    "         --desk <desk> --worker <id> --token <the deployment's publish token>\n"
    "   - Raw HTTP: POST /events with 'Authorization: Bearer <token>' and a JSON\n"
    "     body carrying at least {\"type\": ..., \"source_key\": ...}. source_key is\n"
    "     the event's dedupe identity (the dedupe key is type|source_key) — one\n"
    "     stable key per source record. Optional: occurred_at (epoch seconds;\n"
    "     default: server time), provenance (default: reported), summary, repo,\n"
    "     refs, source_hash. The server stamps ingress from the token.\n"
    "   - An ingress with no readable runtime record — an outside agent on\n"
    "     its own machine — declares the reported-path-only mode in\n"
    "     deployment.json's ingress_modes (agent -> {mode: reported-only,\n"
    "     desk: <its desk name>}): the declaration's text is 'no readable\n"
    "     substrate; reported path plus GitHub observed', and under it a\n"
    "     missing finish reads as an observed stall at the stall timer\n"
    "     (1800s unless the declaration states its own), never as a death.",
    "4. Stand the worker-runtime path up (the dispatch/finish wrappers, \u00a73.3):\n"
    "   The emit wrapper is deployment-local — it appends to a file beside\n"
    "   the deployment, so it serves desks sharing a disk with the\n"
    "   deployment. An agent on another machine does not use it; its door\n"
    "   is step 3's publish.\n"
    "   - Desks report worker movement by appending to the deployment's\n"
    "     emissions file \u2014 one record per act, written by the shipped wrapper:\n"
    "       gameright signal emit started --worker <id> --issue <Repo#NNN>\n"
    "         --desk <board name> --line \"<the worker's own line, at most 15 words>\"\n"
    "         [--label \"<the work in its hands>\"] [--parent <spawner>]\n"
    "         --deployment <deployment-dir>\n"
    "       gameright signal emit finished --worker <id> --issue <Repo#NNN>\n"
    "         --desk <board name> --line \"<the worker's own line>\" [--proof <ref>]\n"
    "         --deployment <deployment-dir>\n"
    "     The line is part of the act: refused without one, refused over\n"
    "     the limit, never trimmed.\n"
    "   - A poller the deployment drives on its own cadence carries the file\n"
    "     into the journal through the adapter of record, cross-checked by\n"
    "     the live session-file source:\n"
    "       from gameright.signal.runtimeadapter import RuntimeAdapter\n"
    "       from gameright.signal.runtime_source import SessionFilesSource\n"
    "       adapter = RuntimeAdapter(\n"
    "           source=SessionFilesSource(<agents root>, sub_contacts={<root id>: <desk>}),\n"
    "           emissions_path=<deployment-dir>/emissions.jsonl, sink=<journal>)\n"
    "       adapter.poll(now)  # on the deployment's cadence\n"
    "5. Read the journal back:\n"
    "   - CLI: gameright signal tail --deployment <deployment-dir>\n"
    "   - HTTP (what live pages fetch): GET /tail?from=<seq> with the deployment's\n"
    "     one publish token. The reply carries the events plus the latest seq, so\n"
    "     a reader polls incrementally. The serve loaded its token table at start:\n"
    "     a name issued after that start is refused until the process loads the\n"
    "     table again. signal token issue refuses — one token per deployment.",
    "6. For live GitHub intake only, register a webhook on each watched repo:\n"
    "   payload URL = your endpoint's /webhooks/github, secret = the deployment's\n"
    "   webhook_secret (printed at setup), content type application/json, events:\n"
    "   issues, issue_comment, pull_request, pull_request_review_comment, check_run,\n"
    "   issue_dependencies, sub_issues, push (push carries the design documents'\n"
    "   currency, GR #1883).\n"
    "   A local publish/read proof needs no webhook.",
    "7. Stand the GitHub access token up as its own component (GR #1586):\n"
    "   the chain reads out to GitHub through one access — the deployment's\n"
    "   GitHub token, held on the journal's host, never carried in a repo, a\n"
    "   chat, or a seat's environment. This step is the webhook step's other\n"
    "   direction: the webhook is GitHub calling in, authenticated by the\n"
    "   webhook secret; the token is the chain reading out. Its scope is the\n"
    "   watched repos; what reads through it is setup, catch-up after\n"
    "   shutdowns, and the hooks' direct-through-host form. Provision it as\n"
    "   the owner's act on the host (the login the host's gh stands under),\n"
    "   then verify the standing:\n"
    "     gameright signal gh-access --deployment <deployment-dir>\n"
    "   Rotation and revocation are stated acts on the host; after either,\n"
    "   re-run the standing read. An absent, expired, or over-scoped token\n"
    "   is a named state in that read — never a silent degradation of the\n"
    "   legs that route through it.",
]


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
    config = {
        # The deployment's declared store, under its own
        # layer's name (GR #1837): a journal deployment's
        # journal reference under "journal" (a path, or a
        # DSN where its journal stands on Postgres); a
        # domain-declared deployment's database under
        # "domain" — the domain layer's home named as the
        # domain's, and no journal declared beside it: on
        # such a deployment there is no journal for a key
        # to name, and the domain serve reads its home
        # from "domain" alone.
        **({"domain": journal_ref} if domain_init
           else {"journal": journal_ref}),
        "tokens": str(tokens_path),
        "inbox": str(inbox_path),
        "repos": repos,
        # Which boards carry claims as the `claimed` label (the
        # GitHub adapter's claim_boards): a deployment declares
        # them here — "label", "comment" or "assignment" per
        # repo; an absent repo is read by comment, the §4.0
        # default. An "assignment" board (issue #1460) carries
        # its claims in the issue's assignment field, its
        # holders in the journal's claim events, and derives
        # no claim events in the adapter.
        "claim_boards": {},
        # The domain layer's declaration (issue #1772):
        # where a deployment declares this, it serves on
        # the domain layer. Its data stands by the setup
        # act's initialization — the operator's populate
        # command at stand-up, named in this act's output
        # below — and the serve's startup carries none of
        # it (GR #1834): the serve polls the state the
        # initialization stood, and the page is ready.
        # Undeclared (the default), the deployment serves
        # on the journal layer exactly as it did before
        # the domain layer.
        "domain_init": bool(domain_init),
        # The deployment's own declarations (the house-ism sweep's
        # cure, #951): the display timezone signal times render in
        # (UTC until a deployment declares its own), and the
        # receiver flag signals route to — the desk that owns flag
        # ingestion for this deployment, named by its role until
        # the deployment names its holder.
        "display_tz": display_tz,
        "flag_receiver": flag_receiver,
        # Per-agent ingress modes (issue #1389): an agent
        # whose environment the deployment cannot read —
        # an outside agent on its own machine — declares
        # the reported-path-only mode here, in the form
        # ingressmodes.py reads:
        #   {"<agent>": {"mode": "reported-only",
        #                 "desk": "<its desk name>",
        #                 "declaration": "no readable substrate;
        #                  reported path plus GitHub observed",
        #                 "stall_after": 1800}}
        # An agent with no entry stands in the default
        # substrate mode, its reads unchanged.
        "ingress_modes": {},
        "host": host,
        "port": port,
        "webhook_secret": webhook_secret,
    }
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
