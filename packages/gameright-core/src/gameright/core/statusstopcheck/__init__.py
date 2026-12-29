"""The stop check: a stand-down's claims, checked in
the act (issue #1953).

A stand-down is an act whose claims are checked in the
act. When the house stands a system down — gates off,
a lane parked, a deployment stood down — the act makes
claims about the stood-down state, and the specimens
that priced this instrument are the claims that were
never checked: a gate stood down in its read and
untouched in its render (GR #1943), a scoping list that
omitted what its own header names (GR #1952), a worker
row standing open past its seat's end (GR #1950,
GR #1951), a stood-down derivation still invoked on
its route (GR #1944). The check verifies the claims
against the live configuration and its surfaces, in
the same act, and reports what does not stand down as
it claims.

**The claim form.** A stand-down act names the claims
it makes in a stand-down record: a JSON file declaring
each stand-down — its subject, its act (the standing-
down act's citation: a date and a source, the gates
registry's citation rule; an uncited act is the named
defect **uncited-act**), and its claims. Each claim
names one of the five classes and its subject in the
class's own terms:

- **gates** — ``{check}``: the check's gate
  declaration reads stood down (its composed
  prove-rules entry carries ``gate: off``, read
  through the standing gate reader), and its render
  agrees — the generated workflow standing in the
  tree carries the check in its stood-down form. A
  declaration off with the render still enforcing is
  **render-not-stood-down**; a declaration not off
  is **read-not-stood-down**. The render leg reads
  the generated surfaces standing in the tree; a
  render that exists only at merge time is the
  landing derivation's to check there, and this
  design says so rather than claiming the read.
- **classify** — ``{list, kinds}``: the claim states
  the kinds the list's own header names (read from
  the workflow header's description of the class)
  and the patterns each kind must cover; the tree's
  composed list is read against them. A kind the
  header names that the claim does not carry is
  **claim-narrows-header** — a claim may not quietly
  narrow what its header names; a kind the claim
  names that the header does not is
  **claim-names-unnamed-kind**; a named kind whose
  patterns the list omits is
  **list-omits-named-kind**. A tree whose list stands
  only in the derivation's defaults declares no list
  this read can compose, and the claim is
  **unverified** on that ground, stated.
- **rows** — ``{read}``: the domain serve's composed
  state read (the read the signaling page fetches,
  handed to the run or fetched from the serve the
  status config's ``claims_domain:`` leg names): a
  worker row standing open and carrying work whose
  seat's finish stands recorded in the same
  composition is **row-past-end**. No serve read
  stands reachable: **unverified**, never a pass.
- **queues** — ``{desk, ids}`` or ``{desk, whole,
  held}``: the desk queue's rows, handed to the run
  as the layer's own list act states them. A parked
  item standing in a live state (standing or taken)
  is **live-work-in-stood-down-lane**; under the
  whole form, a held row the claim does not declare
  in its ``held`` list is **undeclared-staging** —
  held rows the claim declares are the park's own
  stated form, checked, not faulted. No handed read:
  **unverified**.
- **route** — ``{derivation, invocations}``: the
  tree's invoking surfaces (the workflows, the
  generated catalogue, the routes declarations) and
  any surfaces handed with ``--surface`` are
  searched for the claim's stated invocation
  strings; a standing invocation is
  **route-still-runs**, naming the surface and its
  line. A route claim naming no invocation strings
  is **malformed**.

**The verdict.** Per claim: stands, does-not-stand
(the defect named, in the family the defect stands
in — the report names the family so the act's filing
is mechanical), or unverified (the live read could
not be taken, its ground named). The run fails on
any does-not-stand and on any unverified: a
stand-down is not complete until its claims check
clean, and an untaken read is not clean. A record
that cannot be read, or carries no stand-downs, is
unverified whole — never an empty pass.

**What it never does.** It stands nothing down and
re-enables nothing; it edits no declaration, queue,
or row; it files nothing itself — the act's hand
files what does not check clean, in the act, in the
family the report names. It widens no stop and
narrows none: the stop discipline's standing texts
stand as written, untouched — the instrument checks
stand-downs' claims; it does not re-decide them.

This check is standalone by design, on gates-check's
ground: a stand-down check is consulted at the
stand-down act — an event, not a cadence — and a
packet section would be a stale copy of a read whose
whole point is to be taken fresh in the act. The
record path resolves in order: ``--record PATH`` →
the ``stand_downs:`` path setting in
design/status.yaml (layered top-level / profile
exactly like ``gates:``) → ``stand-downs.json`` at
the watching tree's root. When ``--record`` is given
the config is not loaded at all: the record is the
run's only input. A stand-down entry may name its
``tree`` (the repo tree its claims stand in, relative
to the record's home); ``--tree`` overrides it for
the run, and an entry naming neither is read against
the watching tree itself.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status stop-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    run_stop_check,  # noqa: F401
    stop_check,  # noqa: F401
)
from .record import (
    CLASSES,  # noqa: F401
    RECORD_REL,  # noqa: F401
    parse_record,  # noqa: F401
)
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
    unverified_section,  # noqa: F401
)
