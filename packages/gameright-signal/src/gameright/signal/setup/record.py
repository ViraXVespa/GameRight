from __future__ import annotations
from pathlib import Path


def _deployment_config(
    *,
    domain_init: bool,
    journal_ref: str,
    tokens_path: Path,
    inbox_path: Path,
    repos: list[str],
    display_tz: str,
    flag_receiver: str,
    host: str,
    port: int,
    webhook_secret: str,
) -> dict:
    """The deployment.json record setup writes."""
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
    return config
