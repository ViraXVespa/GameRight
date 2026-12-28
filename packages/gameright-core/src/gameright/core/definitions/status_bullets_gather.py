"""Core's status command definitions, from ``status bullets-gather`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_status_bullets_gather(registry: Registry) -> None:
    registry.register(
        Command(
            name="bullets-gather",
            group="status",
            help="Assemble the draft brief for the report's Notable Work bullets from the last packet's lists, the config's receipts batches, and the checkpoint's Completed Work block — each item sourced, an unreadable source a named gap. Reads only.",
            handler="gameright.core.statusbullets:bullets_gather",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, the watermark state, and the packet output the gather reads (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path and its receipts: batch sources — and its own last packet. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Gather for this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="active-check",
            group="status",
            help="Cross-check the driver checkpoint's Active Work block against the watched repos' live boards: every stream the block names must have live work, and every stream with live work must be named. Reads only; the run fails on a mismatch.",
            handler="gameright.core.statusactive:active_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and its checkpoint path. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="dispatch",
            group="status",
            help="Render the brief for one dispatch record (--entry PATH): its authority quote resolves verbatim against its cited source before the brief prints. An own-direction entry renders labelled; an unresolved quote refuses — no brief exists. Reads only.",
            handler="gameright.core.statusdispatch:dispatch_render",
            args=(
                Arg(
                    "entry",
                    help="The dispatch entry file to render (its path, as given). File citations in the entry resolve against the tree that holds its store.",
                ),
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Used for file citations when the entry does not stand in a dispatch.d store.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="dispatch-check",
            group="status",
            help="Verify the dispatch store (--store, the dispatch: path, or dispatch.d at the root): every entry's authority quote resolves verbatim; the gates half compares each entry's named gates with the registry. An unread store or source is unverified, never a pass. Reads only.",
            handler="gameright.core.statusdispatch:dispatch_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly; the config still resolves the registry path unless --registry is given.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its dispatch: and gates: paths win over the top-level ones.",
                ),
                Arg(
                    "store",
                    help="The dispatch store directory to verify, named directly: overrides the configured dispatch: path and the dispatch.d default.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry the gates half compares against, named directly: overrides the configured gates: path and the gates.md default.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="verify-check",
            group="status",
            help="Verify the evidence records behind map-moving claims in the named sources: each claim must carry its evidence block; a re-readable substrate is re-read and compared, an unreadable one leaves it unresolved. No claims: unverified, never a vacuous pass. Reads only.",
            handler="gameright.core.statusverify:verify_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the sources when --claims names them directly; file substrates still resolve against it.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims: list wins over the top-level one. Unused when --claims names the sources directly.",
                ),
                Arg(
                    "claims",
                    many=True,
                    help="A claims source to verify, named directly (a receipts batch, the checkpoint, any file carrying claims); repeatable. Overrides the configured claims: list, and the config is not loaded at all.",
                ),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_bullets_gather
