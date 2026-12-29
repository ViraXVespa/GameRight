"""The prove command definitions: facade-graph, floor-check, message-scan."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_graphs(registry: Registry) -> None:
    registry.register(
        Command(
            name="facade-graph",
            group="prove",
            help="Analyze a tree's Python as the units its facade discipline ships (issue #1406): a facade and the pieces it fronts form one functional unit, reachability and liveness verdicts are stated per unit (live / string-reached / test-only / dead — dead fails), and the whole's shape is reported per unit: facade layering, hollow re-export pieces, code blocks repeated inside the unit, and function families implemented in parallel under one role suffix. The universe is the tree's declared code roots, the same declaration file-cap judges. Reads only. Served in three forms (issue #2717): the default summary (the verdict counts, the shape totals, the dead set named), a scoped read naming one unit, and the whole graph behind --all.",
            handler="gameright.prove.prove:facade_graph_cmd",
            args=(
                prove_root,
                Arg("unit", kind="positional", optional=True, help="One unit to read whole, named by its door or by any member module: the read serves that unit's lines and its adjoining units' verdicts. Omit for the summary form."),
                Arg("all", kind="flag", help="Serve the whole graph: every unit's lines and shape reads — the population read. The default serves the summary; a named unit serves the scoped read."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="floor-check",
            group="prove",
            help="Judge a tree's declared language-version floors (issue #843): each pyproject's requires-python floor judges its subtree's Python (parsed on the floor's grammar, scanned for the catalogued stdlib names and kwargs added after the floor), project.godot feature floors are reported, and the workflow files' Python and Godot version pins are judged against the lowest declared floor of their language. Violations are named per surface (python / ci / godot); a tree declaring no floor stands INFO, never a vacuous pass. Reads only.",
            handler="gameright.prove.prove:floor_check_cmd",
            args=(prove_root,),
            access="read",
        )
    )
    registry.register(
        Command(
            name="message-scan",
            group="prove",
            help="Scan commit messages in a git range for armed strings (issue #839): the built-in classes refuse the CI-skip directive in its bracketed and trailer forms, and a tree's own classes stand in design/message-scan.toml — a needle may be a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. The verdict is named per commit, a hit names its class only (never the string), and a carrying subject is quoted redacted. Default range: HEAD, the head commit alone — the pre-PR gate shape; a PR range (origin/main...HEAD) judges the whole change, and the same command judges a landing range.",
            handler="gameright.prove.prove:message_scan_cmd",
            args=(
                prove_root,
                Arg("range", help="Git log revwalk spec whose commit messages are judged, used verbatim (e.g. origin/main...HEAD for a PR range); default: the head commit alone, the pre-PR gate shape."),
                Arg("config", help="Armed-class config (default: design/message-scan.toml when it stands; a named config that cannot be read judges nothing)."),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_graphs
