"""Setup: the shipped setup surface (the Author's addition 1,
2026-12-17).

The system stands up from this package's own routes alone — no
house knowledge, no chat context. `gameright signal setup` performs
the whole stand-up:

1. lays down a deployment directory: the surfaces file, the signal
   inbox, and a `deployment.json` carrying the deployment's own
   configuration (repos watched, endpoint host/port, the webhook
   secret, and the deployment's database — the domain layer's
   home, a Postgres DSN recorded under "domain");
2. names the surfaces the deployment stands rows for — each
   declares its row by configuration and enrols at its first
   verified presentation, verified by its own credential
   (GR #2322, GR #2406);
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

**The guided form (GR #1556).** ``--guided`` is the form that
walks a new operator through the stand-up: a single-machine
deployment whole, with the guided form's choices made by
the act — the deployment directory
(:func:`guided_root`) when none is named, the local surface
named by its standing name (:data:`GUIDED_LOCAL_AGENT`)
when no agents are named, and the walk's next steps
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
    DEPLOYMENT_ENV_FILE,  # noqa: F401
    DSN_ENV,  # noqa: F401
    GUIDED_LOCAL_AGENT,  # noqa: F401
    GUIDED_ROOT_NAME,  # noqa: F401
    deployment_dirs,  # noqa: F401
    discovered_dsn,  # noqa: F401
    env_file_dsn,  # noqa: F401
    guided_root,  # noqa: F401
    mask_dsn,  # noqa: F401
)
