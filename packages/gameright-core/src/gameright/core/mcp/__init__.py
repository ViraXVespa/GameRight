"""The MCP server: ``gameright doc mcp`` serves the registry over stdio.

GameRight's MCP surface used to be definitions only — ``generate.py``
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
full set. The registry definitions carry no read/write metadata, so
the classification lives here, in ``ACCESS`` below: one rule per
command id — ``"read"``, ``"write"``, or a predicate over the call's
arguments for the commands whose action/flag arguments decide (a
``doc changelog check`` reads; an ``assemble`` writes). A command with
no rule — a third-party toolset this table predates — is treated as
writing: the safe direction for a read-only default. A test in
``tests/test_mcp.py`` pins the table against the full registry, so a
new built-in command cannot ship unclassified.

Deriving the table from registry metadata was evaluated (issue
#298) and refused. Twenty-six of the eighty-five rules are predicates
over argument *values* — which ``action`` a doc verb is given,
whether a writer's ``--dry-run`` / ``--check`` escape hatch is set —
and a definition declares an argument's shape, never which of its
values write; that is handler semantics the registry does not carry.
A declared access class could not express the predicates, so
derivation would split one classification across two sources and
still leave a hand table behind; and a defaulted metadata field
could pass a new command silently, where the hand table plus the pin
fails loudly. The classification stays hand-kept here (its read-only posture, stated here.), and the
test pin against the full registry is the accepted guard.
"""
from __future__ import annotations
import json
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from .access_3 import (
    ACCESS,  # noqa: F401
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
