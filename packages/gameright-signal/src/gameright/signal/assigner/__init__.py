"""The declaration grammar (issue #1187's readings): how a
landed issue's successor declaration and the pool's
standing order are read, and the terms the assignability
judgement speaks.

- **The declaration reading.** The landed issue's §4.2
  successor declaration (``conventions.parse_successor``,
  read per face text — body, then each comment — so a
  prose mention never manufactures a record, the #971
  discipline). A declaration naming an issue is the
  chain's next link; a declaration naming the pool's
  standing-order record reads the queue's head instead;
  a declaration naming an action is recorded as an
  action, never guessed into an assignment; an explicit
  ``successor: none`` is a terminal reading; no
  declaration is itself a named reading.
- **The queue reading.** The pool's standing order
  standing as board data: one designated issue on the
  board whose body carries the ordered queue
  (``parse_standing_order``). The reading is the first
  entry that stands assignable.
- **Assignability** is the board's own staging
  judgement: open, unheld (the board's claim grammar —
  the ``claimed`` label or a live §3 claim), not stated
  by an open worker, carrying no wait label
  (``WAIT_LABELS``) and no posture label
  (``POSTURE_LABELS`` — audit, blind: commissioned-form
  work the pool never draws), and standing under no
  open native blocker. An issue whose native links
  could not be read is never judged assignable — an
  unread reading is a bar named as unread, never a
  guessed pass.

The grammar's standing consumer is the domain layer's
chain shadow (``domainshadow``), which reads the
declaration through :func:`read_declaration` in its
chain-reading experiment. The shadow computation that
once carried these readings into journal events
(``assigner.shadow`` — the computed and compared
records, graded against the desk's fills) is retired
(GR #2699): its live successor is the domain layer's
shadow discipline, which computes in its own form over
the layer's tables and reads the declaration through
this grammar.
"""
from __future__ import annotations
from .readings import (
    FORM_COMPARED,  # noqa: F401
    FORM_COMPUTED,  # noqa: F401
    INGRESS,  # noqa: F401
    KIND,  # noqa: F401
    PoolIssue,  # noqa: F401
    Reading,  # noqa: F401
    VERDICT_AGREEMENT,  # noqa: F401
    VERDICT_DESK_CHOSE_DIFFERENTLY,  # noqa: F401
    VERDICT_DESK_DISPATCHED_NOTHING,  # noqa: F401
    VERDICT_SHADOW_COULD_NOT_ASSIGN,  # noqa: F401
    bar_for,  # noqa: F401
    parse_standing_order,  # noqa: F401
    read_declaration,  # noqa: F401
)
