## Certification passes: the measured-share rule

A **certification pass** is a stated set of attempts run
against one published release to certify it — the release
loop's unit of evidence (issue #910). An **attempt** is one
stated run in the pass's plan: each replicate of each cell
of each corpus the pass states, counted before the pass
runs. An attempt stands **measured** when it completed or
failed on the work. An attempt that stopped — halted before
the work, most often by an execution-risk notice, standing on
its row as stopped — is not measured, however honestly it is
recorded; and an attempt whose setup stopped before a row
could stand counts among the pass's attempts all the same,
because the pass stated it.

**The bar: a pass certifies only if at least 90% of its
stated attempts stand measured.** The stated form is
from the passes' own record. The 0.3.3 pass measured 100 of
its 108 attempts (92.6%); the third pass, against 0.3.4,
measured 117 of 120 (97.5%). The second pass measured 8 of
120 (6.7%) — 74 of its 78 pack attempts stopped on notices,
the corpus effectively unmeasured — yet no written rule stood
in its way: the loop's closing conditions counted defects
filed, not measurement, and only that pass summary's own
honesty kept it from counting toward convergence (coverage
audit, issue #942). Ninety percent sits below both measured
passes and an order of magnitude above the unmeasured one. It
tolerates the ordinary friction of a stopped replicate here
and there — the 0.3.3 pass lost 7.4% of its attempts and
still measured its corpus — while a pass that mostly stopped
cannot certify, and a pass that left a quarter of its corpus
unmeasured cannot certify the whole either.

The loop's closing conditions therefore count measurement,
not only defects. A pass advances the loop only when (a) its
measured share meets the bar, (b) it filed the defects it
found, and (c) its summary states its measured share on its
face, computed over the attempt set it stated before it
ran. A pass under the bar is recorded as what it is — an
unmeasured pass — and the loop waits for a measured one.

A pass's ground truths must also stand tuned before the pass
counts: a ground truth counts when its stated end state
has been independently executed — reference-run by a hand
other than its author's — and reproduced, or corrected on its
own face with the evidence. That is the standard the corpus
tuning pass (issue #938) applied to the standing corpus; it
stands here as procedure for every future fixture family, so
no family's stated forms count on their author's say-so
alone.

### The corpora's cell matrices, and their standing exceptions

Each corpus states the cells it owes. A cell the design
promises and the record lacks stands here as a named
exception, never as a silent absence.

- **Main suite:** the matrix stands in The cell matrix above —
  subject × battery × arm. Standing exceptions, named on the
  matrix itself: the Microverse cells are owed with no runs
  recorded yet, and the MCP-attached with-arm cells are owed
  (#188).
- **Packs:** 3 packs × configurations (unmodified, and each
  pack's modified configuration) × arms (with-pack,
  without-pack, and the singles the composite decomposes
  into), at n=3. Standing exception: no modified configuration
  carries a without-pack control — the modified rows are
  with-pack and singles only — so a modified configuration's
  conjunction comparison has no same-configuration control.
  The unmodified configuration carries the programme's
  control; a modified-configuration control is owed before a
  claim rests on a modified configuration alone.
- **Skills:** each operation × arms (with-skill,
  without-skill) × routes served, at n=3. Standing
  exceptions: five operations stand unmeasured for want of a
  custody fixture (the rule in The skills corpus below), and
  four operations' recorded arm counts are unbalanced —
  install-and-adopt 3 with-skill against 7 without-skill,
  split-oversized-file 2 against 1, stand-up-prove-coverage
  11 against 10, write-changelog-entry 11 against 10. Those
  counts are the record of the batches that stated them;
  they stand unbalanced until a balancing batch is
  stated, and the affected operations' arm comparisons
  are read with the imbalance named.
- **Prove:** 2 subjects × arms (with-skills, without-skills)
  × scenarios (shared, solo), at n=3. Standing exception: the
  without-skills × solo cell stands empty for both subjects —
  the solo scenario has only ever run with the skills loaded.
  The without-skills comparison stands on the shared
  scenario's cells; the solo without-skills cell is owed
  before any solo-scenario claim is made for the control arm.
- **Flow:** 3 subjects × 11 arms × 3 runs — fully crossed; no
  standing exception.
