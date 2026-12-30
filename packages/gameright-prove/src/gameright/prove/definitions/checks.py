"""The prove command definitions: contracts, catalogs, mcp-parity, load-graph."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_checks(registry: Registry) -> None:
    registry.register(
        Command(
            name="contracts",
            group="prove",
            help="Check the command contract: every registered handler resolves, the CLI parser carries every command, and command ids and MCP tool names are unique.",
            handler="gameright.prove.prove:contracts",
            args=(),
            access="read",
        )
    )
    registry.register(
        Command(
            name="catalogs",
            group="prove",
            help="Check a tree's generated surfaces against the registry and its docs' gameright references against the command list.",
            handler="gameright.prove.prove:catalogs",
            args=(prove_root,),
            access="read",
        )
    )
    registry.register(
        Command(
            name="conditional-deps",
            group="prove",
            help="Judge the declared conditional dependency sets (issue #2121): every conditional import in the product carries a declared dep — each distribution's third-party imports attributed to a distribution it declares in base or in an extra, the sets enumerated from the declarations themselves. With --exercise, the tests half: each declared set is installed in an isolated venv from this checkout and loaded — its deps and the components under it importing, its gated suites running — so a missing or broken conditional dep fails as a test result.",
            handler="gameright.prove.prove:conditional_deps",
            args=(
                prove_root,
                Arg(
                    "exercise",
                    kind="flag",
                    help="Exercise the declared sets instead of judging them: build an isolated venv per set from this checkout, install the set's declared deps, import its deps and components, and run the suites gated on it.",
                ),
                Arg(
                    "sets",
                    help="Exercise only the named sets (comma-separated, in the sets' own names — gameright-signal[postgres] form): the CI tests job's scoped form (issue #2844), where the run's provisioning derivation names the change's set alone. Unnamed or empty, every declared set is exercised; a name no distribution declares fails in plain words.",
                ),
            ),
            access=lambda a: flag(a, "exercise"),
            posture=read_form(
        (("exercise", False),), "the declaration judged, unexercised", specimens=({"exercise": True}, {})),
        )
    )
    registry.register(
        Command(
            name="mcp-parity",
            group="prove",
            help="Check MCP parity over the status, signal and watch roots (issue #1191): the server's tools/list against the registry, every scope op classified in the server's ACCESS table, the dispatch refusal set exact, and every scope op exercised through an in-process read-only server. Checks this install's own registry, so it takes no --root.",
            handler="gameright.prove.prove:mcp_parity",
            args=(),
            access="read",
        )
    )
    registry.register(
        Command(
            name="load-graph",
            group="prove",
            help="Check design/routes.yaml against the design docs: routed docs exist, design docs are routed, and the declared routes buckets (conflicts_with, boot_max, fetch_ban, boot_budgets) hold; the design/protocol indexes against the filesystem: index rows resolve, docs carry rows; and no doc declared with the index vocabulary's not-started word carries a filled-in Decided record.",
            handler="gameright.prove.prove:load_graph_cmd",
            args=(prove_root,),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_checks
