from __future__ import annotations
from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, flag, stand_down


HANDLERS = "gameright.signal.commands"


def _cmd(
    name: str,
    help_text: str,
    handler: str,
    args: tuple = (),
    access: object = None,
    posture=None,
) -> Command:
    return Command(
        name=name,
        group="signal",
        help=help_text,
        handler=f"{HANDLERS}:{handler}",
        args=args,
        access=access,
        posture=posture,
    )


def _register_0(registry: Registry) -> None:
    register_about(registry, "signal")
    registry.register(_cmd(
        "setup",
        "Stand up a signaling deployment from the package's own routes (with no --root and no --guided: print the steps).",
        "setup_cmd",
        args=(
            Arg("root", help="Deployment directory to lay down."),
            Arg("guided", kind="flag", help="The guided form (issue #1556): a single-machine deployment whole — the standing default directory (~/signal-deployment) when --root names none, the local surface named 'muse' when --agents names none, and the walk's next steps printed in order."),
            Arg("repos", help="Comma-separated repos to watch, e.g. owner/repo,owner/repo."),
            Arg("agents", help="Comma-separated surface keys to prepare for enrolment (guided, with none named: muse)."),
            Arg("port", type="int", default=8790, help="Endpoint port (default 8790)."),
            Arg("host", help="Endpoint host (default 127.0.0.1)."),
            Arg("tz", help="The deployment's display timezone, an IANA name (default: UTC; signal times render in it)."),
            Arg("flag-receiver", help="The receiver flag signals route to — the deployment's flag-owning desk (default: flag-desk)."),
            Arg("domain-dsn", help="The deployment's Postgres DSN — the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Written to deployment.json under \"domain\"; never printed."),
            Arg("domain-init", kind="flag", help="Declare the domain layer (issue #1772) — the one deployment form that stands (GR #2037): the deployment serves on the domain layer, its data stood by the setup act's initialization — the operator's populate command at stand-up, which setup's output names; the serve's startup takes no part in it — it polls the state and the page is ready (issue #1834). Recorded as deployment.json's domain_init; a deployment whose database is not Postgres cannot honour it and setup refuses in plain words. The guided form declares the layer itself."),
        ), access="write", posture=stand_down(
        "The signal setup surface", "its deployment lay-down"
    ),
    ))
    registry.register(_cmd(
        "populate",
        "Corpus population at signal server initialization (issue #1772): the GitHub ingress's initialization act — one pass over the repository's two paginated endpoints (issues in all states, pull requests among them; issue comments whole), landing the corpus on the domain tables through the write side's own forms, with a manifest stating the measured cost. The boundary law's two cases are its whole charter: populate a new server (the default act, where the repo stands unpopulated), or catch up after an outage (--catch-up, the watermark form: only the records updated since the standing corpus's newest updated_at, GR #1802). The full re-pull (--full) stands inside the outage case as its reconciliation of last resort — the only form that sees a hard deletion. No per-question queries stand anywhere on the path, and no schedule repeats the pull.",
        "populate_cmd",
        args=(
            Arg("repo", help="The repo to populate, owner/name (without --deployment: the one repo; with --deployment and none named: every watched repo that stands unpopulated)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home, and its claim boards judge the population's claim movements."),
            Arg("catch-up", kind="flag", help="Catch up after an outage — the watermark form (issue #1802): pull only the records updated at or after the standing corpus's newest updated_at (the gap), landing them through the write side's own forms; the manifest states the bound it pulled under. The operator's explicit act; the deployment also fires it on a standing cadence (issue #2488) — the same command unbidden every ten minutes, its runs standing in the deployment's record with their divergence counts. Where no watermark stands (a corpus landed before the tables carried updated_at), the act refuses in plain words and names the full re-pull as the cure."),
            Arg("full", kind="flag", help="Pull the corpus whole even where the repo stands populated — the full re-pull, the reconciliation of last resort: the only form that sees a hard deletion, and the cure where no watermark stands. The operator's explicit act; not the catch-up's shape."),
            Arg("out", help="Write the manifest as JSON to this path (the lines print either way)."),
        ), access="write", posture=stand_down(
        "The signal populate surface",
        "its corpus pull's writes to the domain tables",
    ),
    ))
    registry.register(_cmd(
        "adopt-schema",
        "The schema adoption act (issue #2048): the adoption course as one command — the landed schema applied to the domain layer's database and the read layer stood over it, in the course's order, with the schema's standing record read back as the act's evidence. The deployment update fires this step on a code-changed cycle, between the install and the restart, so a schema-carrying landing carries its adoption with it and no desk's hand stands in the path; run by hand it is the course's rehearsal form and the named failure's cure. A database the read layer cannot stand on is refused in plain words, the schema it landed standing landed. The DSN is never printed.",
        "adopt_schema_cmd",
        args=(
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The signal schema-adoption surface",
        "its schema application and schema_standings write",
    ),
    ))
    registry.register(_cmd(
        "advance",
        "The deployment advance as one act (issue #3036): pull the deployment's checkout to the named ref, re-apply the schema and read layer, restart the serve, and prove the advance by the running processes. One queue job (the --command form, class cpu — the standing route to the laptop, never a script job) carries the laptop side in the adoption course's order: origin fetched and the ref resolved in the serve's checkout (a dirty tree or a non-fast-forward target refused in plain words — the act never cleans and never forces), the schema adoption run from the pulled tree against the deployment the serve runs (signal adopt-schema, between the pull and the restart; its failure stops the act, and the serve is not restarted onto an unapplied schema), then the restart in its mature hand form (the serve's scheduled task stopped, a listener still standing on the port killed by its owning process, the task started). The proof is the running process, never the checkout's head — GR #3013's lesson, that a checkout can stand advanced while its serve predates it and a reported restart never took effect: the listener's pid and start time are read from the machine and judged against the act's own start (a listener predating the act refuses the proof), the head is read back equal to the target, and /state is read live on the serve's own host, its code, bytes and elapsed the closing figures. The verdict carries the proof's figures, or names the step that did not stand; an advance onto the standing head re-applies and re-proves, the re-advance being the named cure for a serve standing behind its checkout. The act's evidence is the job's own log, read from the queue host in the byte-safe form GR #1706 established (the client's own log-tail read decodes strictly and dies on a byte outside its page — the wait therefore carries no tail, and the verdict line is the client's while the figures are the log's). The laptop's coordinates stand as arguments whose defaults are the standing deployment's shape, so another deployment re-points them without a code change. No credential is read or printed, and the DSN never leaves the deployment's own declaration.",
        "advance_cmd",
        args=(
            Arg("ref", required=True, help="The ref the deployment's checkout advances to: a commit sha or a branch name, resolved against origin in the checkout itself."),
            Arg("queue-client", help="The laptop queue client's path (default: the first standing of the house's standing paths — the implementation, the role name, the plain name)."),
            Arg("queue-host", help="The queue host's SSH name, where the finished job's log is read (default: vira-laptop)."),
            Arg("queue-dir", help="The queue directory on its host (default: C:\\Users\\Vira\\Muse\\queue)."),
            Arg("ssh-config", help="The SSH client config the log read rides (default: /home/hatch/.ssh/config)."),
            Arg("by", help="The queue job's submitter name (default: gameright-signal-advance)."),
            Arg("remote-repo", help="The serve's checkout on the laptop (default: the standing deployment's, C:\\Users\\Vira\\GameRight\\signal\\repo)."),
            Arg("remote-deployment", help="The deployment directory the serve runs on the laptop (default: the standing deployment's, C:\\Users\\Vira\\GameRight\\signal\\deployment)."),
            Arg("task", help="The serve's scheduled task name on the laptop (default: GameRight Signal Serve)."),
            Arg("port", type="int", default=8790, help="The serve's listener port (default 8790)."),
            Arg("wait-timeout", type="int", default=780, help="The bound on the queue wait, in seconds (default 780)."),
        ), access="write", posture=stand_down(
        "The signal deployment-advance surface",
        "its checkout pull, schema adoption, and serve restart",
    ),
    ))
    registry.register(_cmd(
        "server-config",
        "The server-administration act (issue #2420, slice 5): the deployment's declared server lines — its PostgreSQL server-level settings and extensions, standing as declared lines in server-config.json in the deployment directory, beside deployment.json — applied idempotently through the deployment's own admin credential (the dedicated admin role's drop in the deployment's credential store, read in-process and never printed), the service restart taken in the same act where a postmaster-context line changed and the deployment's declared restart route stands, and the standing state read back as the act's evidence: the running settings, the extensions with their versions, the grants held. A setting is set only where the pending line differs, an extension created only where it does not stand, a grant given only where the membership is not held, so a deployment whose lines already stand changes nothing and passes naming no change. Where a restart is owed and no route stands, the act refuses in plain words naming the owed restart — the applied lines stand applied, and the refusal says exactly that, so no half-applied state stands silent. This is the step the deployment update fires on a code-changed cycle beside the schema adoption step, so a server line a window act declares stands carried by the deployment's own machinery thereafter; run by hand it is the rehearsal form. Until this leg stood, the deployment had no standing non-admin route to its own database server's configuration, and installing one extension took a bootstrap window and the Author's hand at a credential prompt (issue #2420). A deployment carrying no admin credential is refused in plain words naming the bootstrap window as the cure.",
        "server_config_cmd",
        args=(
            Arg("deployment", required=True, help="Deployment directory: its server-config.json declares the server lines, its credential store carries the admin credential, and its declared domain database is the extensions' home."),
        ), access="write", posture=stand_down(
        "The signal server-administration surface",
        "its server settings, extensions, and service restart",
    ),
    ))
    registry.register(_cmd(
        "blocked",
        "The waiting desk's record (issue #2316): a desk that is blocked on a card records the wait — the blocked card, the blocker, and the desk — and the blocker's close, or the block's clearing, writes a delivery to that desk so its egress inboxes the resume. A close with no recorded desk writes no delivery. The cards must already stand in the domain layer; a card that does not is refused and nothing is written. The DSN is never printed.",
        "blocked_cmd",
        args=(
            Arg("issue", required=True, help="The card the desk is blocked on, as OWNER/REPO#N."),
            Arg("by", required=True, help="The card blocking it, as OWNER/REPO#N."),
            Arg("desk", required=True, help="The desk the close should wake — the name its egress pending set reads by (e.g. Grok Build)."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The signal blocked-wait surface",
        "its blocked-by write and its blocker-card wake",
    ),
    ))
    registry.register(_cmd(
        "deliver",
        "The addressed delivery's standing write (issue #2269): a surface addresses one delivery to an enrolled surface or persona key — one row in the deliveries table, in the consumers' own shape, its desk the address's routing resolution, standing in the resolved desk's pending set until its listener's ack marks it delivered, the read layer's presentation trigger waking the listener on the insert. Until this write stood, the table's only writers were consumers deriving their own rows, and a desk with a notice for another desk had no machinery route: the charges to the Grok desks stood hand-written into the table by a desk's hand, a hand in a mechanical path in a configuration the Author ruled fully supported. --kind defaults to desk.notice, the addressed notice's kind; --refs carries the row's refs as JSON, the form the rows stand in. The row carries its sender (issue #2271, slice 1) where the caller stands configured as a surface: the configuration's own key, a surfaces-table key resolved against the layer by the write and refused whole when it does not stand enrolled, never free text. The row carries its addressee (issue #2271, slice 2) where the caller names one with --to: the enrolled surface or persona key the delivery addresses — reachability a property of enrollment, not of the relay member that enrolled the addressee — resolved by the write to the addressed row's desk, the routing resolution its listener reads by, and refused whole when the key does not stand enrolled. The desk-addressed write form stands retired at the crossing's end (issue #2271, slice 4): the write names its address with --to, or derives it from the delivery it answers with --reply-to, and refuses with neither. --ask carries what the delivery asks its addressed surface to take up, in plain words (issue #2448), standing in the row beside the summary: a delivery whose substance requires the surface's uptake carries its ask, and a delivery with no --ask stands in the notice form — it asks for nothing and is filed quietly by design. --reply-to carries the reply form (issue #2271, slice 3): the id of the delivery this one answers — the write derives the reply's address from the original row's sender (its addressee the surface that spoke, its desk that row's desk) and stands the original's id in the reply's refs under the reply_to key, so the answer stands as its own delivery in the addressed surface's pending set, the card post the public record of the exchange and no longer its channel; an original standing as no row, an original standing sender-less, and an address named beside the reply that disagrees with the derived address each refuse the write whole. The write's answer names the form the row stands in. The route the write takes (issue #2759): a DSN standing takes the direct form; with no DSN standing, a serve URL named — by --serve-url, or by the surface configuration --surface names — takes the signed route instead, the write travelling as a signed POST to the serve's /deliveries with no sender in the body, the serve taking the sender from the verified presentation; on that route --persona names a persona the presenting surface hosts as the delivery's sender (issue #2759, defect 2), the serve verifying the name against the registry's host relation — a persona the presenter does not host refuses the write whole — while the direct form takes no persona and refuses one named; with neither standing, the write answers with the DSN refusal. The DSN is never printed.",
        "deliver_cmd",
        args=(
            Arg("to", help="The address (issue #2271, slice 2): the enrolled surface or persona key the delivery addresses — a surfaces-table key, a persona's stamp standing by its host surface's presentation — resolved by the write to the addressed row's desk, which stands in the row as its routing resolution beside the addressee itself; a key the layer does not hold enrolled refuses the write whole."),
            Arg("reply-to", help="The reply form (issue #2271, slice 3): the id of the delivery this one answers. The write derives the reply's address from the original row's sender — the surface that spoke — and stands the original's id in the reply's refs; an original standing as no row or standing sender-less refuses the write whole, as does an address named beside the reply that disagrees with the derived one. A write naming --reply-to needs no --to."),
            Arg("summary", required=True, help="The notice itself, in plain words: the whole charge or fact the delivery carries."),
            Arg("kind", help="The delivery's kind (default: desk.notice)."),
            Arg("refs", help="The row's refs as JSON text — an object or a list, the form the deliveries rows stand in (default: {}). Unparseable text is refused whole."),
            Arg("ask", help="What the delivery asks its addressed surface to take up, in plain words (issue #2448). No --ask stands the delivery in the notice form: it asks for nothing and is filed quietly by design."),
            Arg("surface", help="The surface configuration to sign with (default: the one configured). Its key stands in the row as the delivery's sender (issue #2271, slice 1) — the caller's enrolled identity from its own configuration, never a name typed as the sender; a key the layer does not hold enrolled refuses the write whole. Where no configuration stands, the write stands sender-less. With no DSN standing, the named configuration's serve URL names the signed route's base (issue #2759)."),
            Arg("serve-url", help="Base URL of the GameRight domain serve: with no DSN standing, the write takes the signed route through the serve at this base (issue #2759) — the serve takes the sender from the verified presentation, and the body carries none. Default: the surface configuration's serve URL, when --surface names one."),
            Arg("persona", help="The persona sender (issue #2759, defect 2): the key of a persona the presenting surface hosts, standing in the row as the delivery's sender in the host's place. Serve route only: the serve verifies the name against the registry's host relation for the surface its presentation verified — a persona the presenter does not host refuses the write whole — and the direct form takes no persona, refusing one named."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The signal delivery-write surface",
        "its addressed deliveries row write",
    ),
    ))
    registry.register(_cmd(
        "receive",
        "The Author's ingress route's caller (issue #2422, slice A): her message and the ref of the entry it was generated upon, run through the route (issue #1730) over the deployment's connection — screen in, the ambiguous-case check over the input, the gist — landing as one row in sanitized_texts with its flags, the domain channel noticed inside the transaction and the read layer's presentation trigger waking on the row, so the act that relays her word for the livestream puts it through the route in the same act. The raw text stands whole at its origin (her GitHub comment or chat message, named by --source-ref) and is never stored here; the stored body is the route's processed rendering, and a credential-shaped string in the text is screened on the way in and again on the way out, carried nowhere. The gist (issue #2422, slice B) stands in the route's extractive clause form — one line, length-capped — unless --gist-model names a small local model, which the route then calls once for the message in the design's constrained form (the fixed prompt, one line out, length-capped); a named model that cannot load fails the receive loudly, and no silent fallback stands in the route. The flag check stands on the input, by the Author's ruling on issue #2422: it reads the message as it arrives, before the gist touches it, so nothing a condensation does can un-land a flag. A redelivery of an entry whose row already stands writes nothing and fires nothing: the standing row is the record of that entry's processing. Until this caller stood, the route stood as a proved library with no caller feeding it — the census on issue #2422 found no caller of AuthorIngress.receive anywhere in the code, and the store stood empty on the live layer. The DSN is never printed.",
        "receive_cmd",
        args=(
            Arg("source-ref", required=True, help="The ref of the entry the text was generated upon — the ledger entry's own address at its origin (e.g. a GitHub comment's or chat message's standing ref), carried on the row as its source_ref."),
            Arg("text", required=True, help="Her message itself, whole as it stands at its origin; the route's processing (the screen, the check on the input, the gist) is what lands, never the raw text."),
            Arg("gist-model", help="A small local model for the gist — a local directory, or a name the local cache carries. Named, the route calls the model once for the message in the design's constrained form; unnamed, the gist stands in the route's extractive clause form. A named model that cannot load fails the receive loudly."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The signal author-ingress surface",
        "its sanitized_texts row write",
    ),
    ))
    registry.register(_cmd(
        "relay-ask",
        "The relay (issue #1821): a worker that hits something it cannot understand to continue asks instead of despawning. One call, one transaction — the entry written to the relay table, the worker's own row flagged with the entry's id (direction_requested in the read layer), the notice fired at commit — and then the call's second half: it LISTENs and hangs until the answer's write wakes it, prints the answer as its own return, and clears its flag in the act of resuming. No polling stands in the path. The wait is re-enterable: the state lives in the row, not the call — a cut call re-fires the ask against the same entry (--relay-id, or the standing flag itself), and an answer that landed meanwhile returns immediately. --no-wait writes the ask and returns with the entry standing; --timeout bounds the wait at the caller's bound, the platform's, never the machinery's.",
        "relay_ask_cmd",
        args=(
            Arg("worker", required=True, help="The asking worker's name — the row the flag stands on."),
            Arg("target", required=True, help="The worker the entry targets: a desk root, or the worker the question is for."),
            Arg("message", help="The question, stated (a fresh ask refuses without one; a re-attach reads the standing entry's)."),
            Arg("relay-id", type="int", help="Re-attach to a standing entry by its id: the entry returns as it stands, answered or waiting."),
            Arg("no-wait", kind="flag", help="Write the ask and return with the entry standing — the wait re-enters by re-firing the ask."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound). Reaching it cuts the call, never the wait: the entry and the flag stand."),
            Arg("dsn", help="The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed."),
            Arg("deployment", help="Deployment directory: where it declares the domain layer, its declared database is the domain layer's home."),
        ), access="write", posture=stand_down(
        "The signal relay-ask surface",
        "its entry write and its flag writes on the asker's row",
    ),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_0
