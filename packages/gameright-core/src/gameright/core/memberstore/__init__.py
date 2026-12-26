"""Typed pack members: the hook, agent and MCP-server
artefact stores, and their registration accounting
(issue #1003).

A pack's members are not only skills. A member carries a
type — skill, hook, agent or mcp — and a type stands in
the grammar only with its stated form written (docs/
skills.md, *Typed members*): a declared artefact, a
declared placement per profile, and registration
accounting like a skill member's. This module is the
artefact half: the three typed stores that stand beside
the skills store in the package data, their parser, and
the accounting check. The pack grammar that names the
members is ``gameright.core.skillpacks``; the placement
half is ``gameright.core.memberplace``.

Each artefact stands in the skills' plain-header
discipline — a title, then ``Key: value`` lines, then the
body — in its own data directory:

- a **hook** (``data/hooks/<name>.md``) declares an
  event-bound action: ``Hook:``, ``Version:``, ``Event:``
  (one of HOOK_EVENTS), ``Summary:`` — and the body is
  the command the hook runs, verbatim;
- an **agent** (``data/agents/<name>.md``) declares a
  subordinate agent's brief: ``Agent:``, ``Version:``,
  ``Summary:`` — the summary is the delegation text — and
  the body is the agent's instructions, whole. An agent's
  body is prose, not a procedure: it has no steps;
- an **mcp server** (``data/mcp-servers/<name>.md``)
  declares one MCP server: ``Mcp:``, ``Version:``,
  ``Transport:`` (one of MCP_TRANSPORTS), ``Summary:``,
  and the transport's own lines — ``Command:`` and
  ``Args:`` for stdio, ``Url:`` for http. The header is
  the whole declaration; an mcp artefact carries no body.

A header line the type's stated form does not name
refuses, as does a header line the type requires and the
file omits: what is not stated does not enter, at
the level of a single line as at the level of a type.

The accounting states every bundled artefact into
exactly one class, derived from the tree's own
declarations, as a skill member's accounting does:
**pack member** (a bundled pack's membership lines name
it, of its type) or **doc-named standalone** (docs/
skills.md names it as a deliberate standalone). An
artefact in neither fails the check, named.
"""
from __future__ import annotations
from .member_types import (
    Artefact,  # noqa: F401
    HOOK_EVENTS,  # noqa: F401
    MCP_TRANSPORTS,  # noqa: F401
    MEMBER_TYPES,  # noqa: F401
    TYPED_MEMBER_TYPES,  # noqa: F401
    parse_artefact,  # noqa: F401
)
from .store_entries import (
    check_member_accounting,  # noqa: F401
    load_member_store,  # noqa: F401
)
