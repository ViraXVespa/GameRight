"""The deployment state's command definitions (GR #2983): the
crossing and the verification leg, in the doc group's registry,
as siblings of the design database's and the gates registry's
routes."""
from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, stand_down

root_arg = Arg(
    "root",
    help="Deployment tree root to look in (default: the working directory) — the root its state files stand at.",
)


def register_deploydb(registry: Registry) -> None:
    registry.register(
        Command(
            name="deployment-cross",
            group="doc",
            help="The deployment crossing: load a deployment tree's classified state population (design §12.2) into the deployment tables on the shared PostgreSQL (GAMERIGHT_DEPLOYMENT_DSN, or the domain layer's DSN — the same shared server) — state files as typed rows with their documents whole, the per-entity maps row-per-key, the JSONL populations row-per-record.",
            handler="gameright.doc.deploydb:deployment_cross",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The deployment crossing",
                "its state, map-entry and record row writes",
            ),
        )
    )

    registry.register(
        Command(
            name="deployment-verify",
            group="doc",
            help="The deployment verification leg: read the deployment tables back and prove deep-equality of parsed content against the tree's standing files, per class — state documents, watch states, the monitor cursor's maps, the reconciler's maps, every record population. Writes nothing.",
            handler="gameright.doc.deploydb:deployment_verify",
            args=(root_arg,),
            access="read",
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_deploydb
