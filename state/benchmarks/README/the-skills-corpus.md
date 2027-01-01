## The skills corpus

The bundled-skills programme (issue #543) keeps its own
record here, under the same discipline as the results record:
append-only rows written through a validating recorder
(`runner/skillrecord.py`), and a summary rendered from the
rows, never hand-edited. Each run row names the operation,
the arm (`with-skill` / `without-skill`), the skill and its
version where one ran, tokens split input/output with the
skill's own cost carried separately and the instrument
named, reads beyond the skill, steps, and completion. The
coverage series (its rows in the design database's State
schema) records, per operation, whether a skill exists and
whether it has been measured; an operation's current state
is its latest row.
Rows from tree builds are programme evidence only — the
publication rule below governs anything quoted publicly,
and every row names the harness version it exercised so the
distinction is never lost.

An operation with no fixture and ground truth in custody
reads **unmeasured** in every summary, whatever runs stand
recorded under its name: the coverage state states
custody, not history. Runs recorded under such an operation
are programme history — they measured what they measured
when they ran, against ground truth that does not stand in
custody now — and the skills summary says so where its
coverage and runs sections meet, so the two are never read
as contradicting each other.
