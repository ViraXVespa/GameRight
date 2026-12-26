"""The opposite-route review (issue #746): the review seat
for a flow run, chosen by route distance.

ADE's review stage picks the reviewer as the roster's other
engine than the builder's — a hardwired claude<->codex pair,
with a printed fallback when no opposite exists, degrading
to a same-engine review quietly. GameRight already owns the
general form ADE lacks: routes (agentroutes.py, issue #557)
— an agent seat is a declared profile riding a capability
vector. This module is the selection in that form, over the
roster a tree declares under ``boot.profiles`` in
design/routes.yaml:

- the reviewer must differ from the builder in engine or
  route — a different profile, or a different vector;
- among the seats that qualify, the seat is chosen by route
  distance: the profile whose vector differs from the
  builder's on the most axes, declaration order breaking a
  tie — the farthest seat is the opposite seat;
- the choice and its reason are stated on the flow
  record, in the record's ``reviews`` list — the run's one
  review act, standing beside its steps and its correction;
- when the roster names no profile but the builder, no
  opposite seat stands: the builder reviews its own work
  under the **same-engine** disposition, named on the record
  and in the output — a disposition, never a silent fallback.

The review runs under the same assignment-and-deposit
contract the agent steps run under (flowsteps.py): a first
invocation seats the reviewer and records the assignment —
the builder, the seat and its reason, the run's sealed diff
as the input, the verdict's contracted path — with the
review *awaiting*; the completing invocation
(``--verdict FILE``, or an injected executor in the tests)
deposits the reviewer's answer, which is read under ADE's
verdict grammar and sealed into the record:

- **APPROVE on the first line** — the diff stands approved
  as it stands; whatever follows the first line is the
  reviewer's prose and changes nothing;
- **a patch** — the deposit is a unified diff: the review
  answers the diff with a change, and the record names the
  paths the patch carries, read out of it by the same
  change-set reader the prove step's selection uses;
- **neither** — the deposit speaks no verdict: the review
  records *failed*, naming the grammar it was owed. No
  verdict is fabricated over a deposit that did not speak
  one, and a session that deposits nothing records a failed
  review the same way.

The review judges the run's standing implement attempt's
sealed diff — the attempt and the digest stand in the
review act, so a review over a since-corrected diff reads
as what it is. A run gets one review: a review in a
terminal state is not re-seated under the same run.

MCP classification: ``flow review`` is **write** — it
writes the run record and executes the review act; MCP
refuses it.
"""
from __future__ import annotations
from .execute_review import execute_review  # noqa: F401
from .flow_review import flow_review  # noqa: F401
from .verdict_name import (
    DISPOSITION_ENGINE,  # noqa: F401
    DISPOSITION_ROUTE,  # noqa: F401
    DISPOSITION_SAME,  # noqa: F401
    VERDICT_NAME,  # noqa: F401
    pick_seat,  # noqa: F401
    read_verdict,  # noqa: F401
    route_distance,  # noqa: F401
)
