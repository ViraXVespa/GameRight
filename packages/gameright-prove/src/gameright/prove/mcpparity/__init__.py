"""mcp-parity — the MCP parity check (issue #1191; built by #1924).

Since the roots×actions restoration (#524) one registry renders
the CLI parser, ``generated/mcp_tools.json`` and the server's
``tools/list``, so a registered command cannot lack an MCP op:
parity is a property of the construction. What can still fail
is the construction itself — a federation or projection break,
an op with no ACCESS rule (which silently defaults to write),
a hard refusal added to dispatch unnamed, an op whose arguments
cannot round-trip the projection. This check is the standing
proof over the scope GR #1191's direction names — the triage
and signal operations: the status, signal and watch roots.

It renders from the registry its own environment loads (the
#732 discipline: never a failure on a committed file's
staleness) and states the install it judged. Under a partial
install a scope root that does not stand is reported absent
and the standing roots are judged; a smaller surface is never
passed as the whole, and with no scope root standing the check
examined nothing and answers INFO.

The four legs, each failing on its own evidence:

- **Served ≡ registry.** The server's ``tools/list`` op enums
  for the scope roots diffed against the loaded registry's ids
  for those groups, both directions.
- **Classification, no silent default.** Every scope op
  carries an ACCESS rule of its own in ``gameright.core.mcp``.
- **The refusal set, exact.** The ops dispatch refuses
  outright, read from the dispatch source, are exactly the
  named set below — ``status landing-check`` (it executes the
  commands a tree's own landing declaration names; a local CLI
  act) and ``doc mcp`` (the server cannot call itself; named
  though it stands outside the scope, as the only other hard
  refusal). A new hard refusal fails here until it is named
  with its ground.
- **Exercise.** Through an in-process read-only server: a
  read-class op with required arguments is called bare and
  must fail at the params line (-32602, missing argument); one
  without must answer as a tool result — a contract answer
  (its RESULT line) where its handler returns one. A
  write-class op is probed with the minimal schema-valid
  arguments that keep the call write-classified and must meet
  the read-only refusal (or its hard refusal, for the named
  set) — the gate proved, the op never executed.

One answer form is classed, not failed: a read op whose
handler refuses a bare call in its own plain words before its
contract answers identically in substance on the CLI — the
parity relation is not what fails there, and the contract
form of that refusal is its own defect, filed apart from
this check. The class's standing membership stood in the
signal deployment family ("name a deployment (--deployment
DIR) or a journal (--journal PATH)", raised from one helper)
until GR #2212 retired the family and the helper together;
the class stands empty on a bare install since. Which
further ops stand in the class is the caller's environment:
an op whose bare call reads a packaged or discovered
configuration refuses where that configuration does not
stand, and answers where it does. Such ops are named on
this check's output every run, so the set is never silent.
"""
from __future__ import annotations
from .exercise import (
    _exercise_problems,  # noqa: F401
    mcp_parity_check,  # noqa: F401
)
from .problems import (
    NAMED_REFUSALS,  # noqa: F401
    SCOPE_GROUPS,  # noqa: F401
    _classification_problems,  # noqa: F401
    _dispatch_refusals,  # noqa: F401
    _parity_problems,  # noqa: F401
    _refusal_problems,  # noqa: F401
)
