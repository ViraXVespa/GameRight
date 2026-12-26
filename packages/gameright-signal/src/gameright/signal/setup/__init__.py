"""Setup: the shipped setup surface (the Author's addition 1,
2026-12-17).

The system stands up from this package's own routes alone — no
house knowledge, no chat context. `gameright signal setup` performs
the whole stand-up:

1. lays down a deployment directory: the token file, the signal
   inbox, and a `deployment.json` carrying the deployment's own
   configuration (repos watched, endpoint host/port, the webhook
   secret, and the deployment's database — the domain layer's
   home, a Postgres DSN recorded under "domain");
2. issues the deployment's one publish token — shown once, in this
   command's output, and stored only as a hash;
3. generates the deployment's webhook secret;
4. proves the deployment's database answers — a plain connect
   and close, standing no schema and landing no corpus — before
   anything is laid down: a database that does not answer is a
   named refusal with nothing written.

The domain layer (`--domain-init`, GR #1772) is the one
deployment form that stands (GR #2037): the journal deployment
form stands archived with its stores, and a stand-up that does
not declare the domain layer is refused in contract form (the
guided form declares it itself). The stand-up names one more
setup step (GR #1834): the initialization — the domain schema
stood on the deployment's Postgres database, each watched repo
populated where it stands unpopulated, the read layer applied —
performed by the operator's `signal populate` command at
stand-up, in the form the new-server case takes. Population is
the one-time setup of a new server's data and stands in the
setup act, on the operator's side of the line; no serve start
performs any part of it, and a declaration this act cannot
honour (a deployment whose database is not Postgres) is refused
here in plain words, before anything is laid down.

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
from .standup import (
    load_deployment,  # noqa: F401
    run_setup,  # noqa: F401
)
from .steps import SETUP_STEPS  # noqa: F401
from .vocabulary import (
    DSN_ENV,  # noqa: F401
    GUIDED_LOCAL_AGENT,  # noqa: F401
    GUIDED_ROOT_NAME,  # noqa: F401
    ONE_TOKEN_REASON,  # noqa: F401
    guided_root,  # noqa: F401
    mask_dsn,  # noqa: F401
)
