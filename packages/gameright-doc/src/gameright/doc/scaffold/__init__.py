"""``gameright doc new``: scaffold one design or protocol doc.

Adding one doc to an adopted tree is a three-file transaction —
the doc file with its prescribed header, a door (design) or gate
(protocol) entry in ``design/routes.yaml``, and a row in the
folder index — kept in agreement by hand, with the checkers
policing the drift afterwards (audit #141, Finding 6; issue
#180). This command performs the whole transaction in one go,
in the posture of the house's other generators (``doc task
new``, ``setup starter``):

- every refusal is plain words, checked before anything is
  written — the name is taken (as a file, a route, or an index
  row), the kind or lifecycle is outside the vocabulary the
  tree's own index declares, the folder is not adopted (no
  index: ``setup starter`` is the way in, named in the refusal),
  the routes file cannot be read, or there is no table or
  section the new entry belongs in;
- the three legs are composed in memory first, then written
  doc, routes, index; a write that fails mid-transaction is
  reported with exactly which legs landed — nothing is silently
  half-done, and a refused run writes nothing at all;
- the run finishes by running ``prove load-graph`` over its own
  work, the way ``setup starter`` finishes: a routing failure
  that names the new doc fails the run, while a failure the
  tree already had is reported as the tree's, not the
  scaffold's.

The shapes are the prescription's (docs/doc.md, issue #155)
and the starter's templates: a design doc carries its *kind*
in its Status header, judged against the kinds the design
index's status key declares, and routes through a door whose
``read_when`` is the caller's trigger phrases — the same
phrases head its row in the index's Topics table. A protocol
doc carries its *lifecycle* in its Status line and its index
row's Status cell, judged against the lifecycles the protocol
index's status key declares, and routes through a gate whose
``when`` is the trigger phrases slugified (the starter's gate
shape); its kind, when the caller names one, is stated at the
head of its Covers line, where the protocol index's own key
says a protocol doc's kind lives. A lifecycle the caller does
not name defaults to ``open`` when the tree declares it — a
new doc is nobody's settled law yet — and the run refuses
rather than invent a word when it does not.
"""
from __future__ import annotations
from .handler import new  # noqa: F401
from .names import (
    DESIGN,  # noqa: F401
    INDEX_REL,  # noqa: F401
    KEBAB_RE,  # noqa: F401
    PROTOCOL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
)
from .new_doc import build_new  # noqa: F401
from .vocabulary import declared_vocabularies  # noqa: F401
