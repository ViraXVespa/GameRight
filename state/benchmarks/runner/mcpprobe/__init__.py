#!/usr/bin/env python3
"""Produce the MCP attach evidence for `runner.py check-env`.

The corrected bar (README: Environment control; #188 ruling,
2026-12-13) defines `env_mcp: verified` as: the server attached to
the session, its tools discoverable in the session's MCP catalog,
and calls dispatched by the harness to the server with a successful
round-trip as evidence. check-env used to print that definition as a
manual assertion and leave the operator to claim it; this module is
the probe that produces the evidence instead (issue #480).

The probe spawns the configured MCP server (`gameright doc mcp`)
over stdio and speaks the protocol itself: `initialize`, then
`tools/list` for the catalog, then one `tools/call` dispatched
against a scratch changelog tree the probe creates — a real
registry command (`doc changelog check`, a read) whose contract
output proves the round-trip end to end. The returned bundle names
the server command, the server's own info answer, the catalog
result (how many gameright tools, and that the dispatched call was
among them), the surface shape the catalog itself shows
(`surface_shape`: "roots-actions" or "flat", derived from the
catalog the probe is holding — never asserted — with the root
names recorded for the roots-actions shape, issue #524), the
dispatched call and its result (verdict line, byte count and
SHA-256 of the full result text), and the attach mechanism the
probe observed — its own: the catalog listed directly over stdio
and the call dispatched by name, recorded as "stdio direct
attach". `record.py` accepts a `verified` row only with this
bundle recorded on it (--env-mcp-evidence) and the mechanism named
(--env-mcp-mechanism), so the record holds the evidence, not the
operator's word.

The probe speaks to either era's server: the restored
roots×actions surface (the call goes to the `gameright_doc` root
with `op` naming the command) and the flat surface it replaced
(the call goes to the one-per-command tool), because the frozen
campaign server is flat and its rows must be recordable honestly.
Which shape was called is derived from the catalog and named on
the bundle, so the two eras stay distinguishable on the record.

A probe that cannot attach, list, or round-trip returns no bundle:
probe_mcp raises ProbeError with the plain-words reason, and
check-env fails — the run is unverified and is re-run, not
recorded (README: a run whose surface silently failed is invalid).
"""
from __future__ import annotations
from .probe import probe_mcp  # noqa: F401
from .session import (
    CALL_ARGUMENTS,  # noqa: F401
    CALL_OP,  # noqa: F401
    CALL_TOOL,  # noqa: F401
    FLAT_CALL_TOOL,  # noqa: F401
    MECHANISM,  # noqa: F401
    ProbeError,  # noqa: F401
)
from .session import _surface  # noqa: F401
