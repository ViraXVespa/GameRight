"""Baseline records — a size baseline as a journal and its
fold (issue #1747).

The baselines' append-only raise chains used to live inside
one JSON file per baseline, so every chain-append merged
through the same file: concurrent raises on the two sides
of a merge-up met in one text, and a bad whole-side
resolution dropped the other side's records and manufactured
the next round's failures (GR #1586's closing account is
the type case). The split this module carries is the
journal/projection move applied to files:

- **The records are the journal.** A baseline's decisions —
  an entry banked, raised, shrunk, restated, discharged —
  version as individual append-only record files under
  ``state/baseline-records/<baseline>/``, one file per
  decision, so a new record never collides with a standing
  one. A record names its entry (its ``path`` / ``dupe`` /
  ``component`` key), the digests of the record(s) it
  succeeds (``after`` — empty for an entry's first record),
  and the entry's whole standing form after the decision
  (``entry`` — null when the decision discharges the entry).
  A record's identity is the digest of its canonical form,
  and its filename carries that digest: the same decision
  made on two branches is the same file, and two different
  decisions are two files, so record files merge the way
  journal entries do — by standing side by side.

- **The baseline file is the projection.** The committed
  JSON is the fold of the records: per entry, the standing
  form of the one record every other record for that entry
  chains into. The fold is a pure function of the records —
  no clock, no counter, no seat's say-so — so any tree
  state materializes the same baseline from the same
  records, and the JSON stops being versioned at all: it
  is an unversioned instance, materialized wherever a
  reader stands (the checks fold the records directly;
  :func:`materialize` writes the file for readers that
  need one standing).

A fork is a state, not a merge conflict: two records for
one entry that neither chains into the other (two raises
recorded against the same standing head, the same-entry
form of the old collision) leave the entry with two
standing heads, and the fold refuses in plain words naming
both — the cure is a further record (kind ``resolve``)
whose ``after`` names both heads and whose entry form is
the resolved standing form, never a side taken whole in
silence. Since issue #1874 the derivation composes that
record itself, in its append act (:func:`cure_forks`):
the resolved form is the least form under which every
head's claim still stands — the greatest judged value,
every head's raise records carried — and only a union
that cannot be stated (a discharge standing against a
standing form; a cycle with no head) still refuses, in
the cure's own words. The fold itself never cures: a
read judges the records as they stand, and the cure is
a write, recorded like every other decision.

Since issue #2027 the chain is allocated at the
serializing point, never in-branch: a save in a branch
writes **claims** (:func:`append_claims`) — the decision
(baseline, kind, key, entry) with no ``after`` — and the
landing act chains them (:func:`chain_claims`), serially,
in landing order, and materializes the baseline file in
the same act. Two branches claiming against the same
head therefore cannot fork what the merge joins: their
claim files are different files, or the same file when
the decision is the same, and no chain exists until the
one act that serializes writes it. A claim is not a
link: the fold partitions claims out of every chain and
applies them over the chain's standing form, so a read
in a tree carrying claims judges the tree's claimed form
— the moves a claim covers are the baseline's recorded
state for every judgement, and the chain's verdict is
the landing act's alone. The cure above stands for the
chains earlier forms wrote; it chains nothing of a
save's own decisions, which are claims until they land.

A tree declares the form by carrying the records: a
baseline whose records stand is judged, saved and read at
refs through the fold, and its JSON file is a materialized
copy the fold governs. A baseline with no records stands
in the file form it always has — the two forms never mix
for one baseline, and the records' standing is the whole
declaration.
"""
from __future__ import annotations
import subprocess
from .append import append_claims, append_records  # noqa: F401
from .chain import chain_claims  # noqa: F401
from .cure import cure_forks  # noqa: F401
from .entry import (
    claims_standing,  # noqa: F401
    fold_baseline,  # noqa: F401
    fold_baseline_at_ref,  # noqa: F401
    fold_baseline_history,  # noqa: F401
    materialize,  # noqa: F401
    payload_text,  # noqa: F401
)
from .fold import fold_records  # noqa: F401
from .record import (
    RECORDS_REL,  # noqa: F401
    is_claim,  # noqa: F401
    record_digest,  # noqa: F401
    record_filename,  # noqa: F401
    records_dir_rel,  # noqa: F401
    records_stand,  # noqa: F401
    records_stand_at_ref,  # noqa: F401
)
