"""The MCP server: ``gameright doc mcp`` serves the registry over stdio.

GameRight's MCP surface used to be definitions only — ``generate/``
renders the tool list (``generated/mcp_tools.json``) from the same
registry the CLI is built from, but nothing served it, so no agent
harness could attach. This module is the server: JSON-RPC 2.0 over
standard input/output, one message per line, standard library only.
Standard output carries only the protocol while the server runs;
anything for a person goes to standard error. (One exception, by the
CLI's own contract: when the server is started through the CLI and
stdin reaches EOF, the CLI prints its usual RESULT line after the
session has ended. It is not part of the protocol.)

The tool list is not maintained here: ``tools/list`` answers with
``generate.mcp_tools(registry)`` — the exact dicts the generator
writes to ``generated/mcp_tools.json``. The served shape is the
restored roots×actions format (issue #524): one root tool per phase
group, called with ``op`` naming the command and the command's own
arguments beside it, validated against the command's own generated
schema before dispatch — plus the ``gameright_server`` root, whose
``orient`` op serves the per-op schemas on demand and whose
``server_info`` op names the server, its surface shape, and the
version's distance from origin/main. Dispatch
enters the same handlers the CLI dispatches to, through the CLI's
own parser, so defaults, choices and coercion are the parser's, not
a second implementation, and through the CLI's own handler-invocation
layer (``judge.dispatch``). The result text is the command's contract
output (body + RESULT line), exactly what a CLI caller sees.

Posture, mirroring ``dd mcp``: **read-only by default**. A call whose
command writes refuses plainly in the result; ``--write`` allows the
full set. The classification is declared on each command definition
itself (issue #2237): ``Command.access`` — one rule per command,
``"read"``, ``"write"``, or a predicate over the call's arguments for
the commands whose action/flag arguments decide (a
``doc changelog check`` reads; an ``assemble`` writes). ``ACCESS``
below is the composed read-back of those declarations, standing for
the classification's dict readers. A command with no declared rule
— a third-party toolset no declaration covers — is treated as
writing: the safe direction for a read-only default. The MCP test
suite pins the declarations against the full registry, so a
new built-in command cannot ship unclassified.

Deriving the rule from a definition's argument *shape* was
evaluated (issue #298) and refused, and the refusal stands: a
fifth of the rules are predicates over argument *values* — which
``action`` a doc verb is given, whether a writer's ``--dry-run`` /
``--check`` escape hatch is set — and a definition declares an
argument's shape, never which of its values write. The declared
rule answers the refusal's ground rather than overriding it: the
rule itself, predicates included, is stated as code on the
definition that owns the arguments, so nothing is derived from
shape and no second hand table stands; and an undeclared command
composes to no rule, which the pin names — the fail-loudly
property the refusal required of any successor form.
"""
from __future__ import annotations
import json
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from .access_3 import (
    _parse,  # noqa: F401
    command_writes,  # noqa: F401
)
from .dispatch import (
    _dispatch,  # noqa: F401
    _plain,  # noqa: F401
)
from .protocol_version import (
    INSTRUCTIONS,  # noqa: F401
    PROTOCOL_VERSION,  # noqa: F401
    READ_ONLY_MESSAGE,  # noqa: F401
    SURFACE,  # noqa: F401
    _ParamsError,  # noqa: F401
)
from .serve import (
    mcp,  # noqa: F401
    serve,  # noqa: F401
)
from .server import Server  # noqa: F401


def __getattr__(name: str):
    # ACCESS is the classification's composed read-back (issue
    # #2237), composed at first touch so importing this package
    # never pays the registry load.
    if name == "ACCESS":
        from .access_3 import _access_table

        return _access_table()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
