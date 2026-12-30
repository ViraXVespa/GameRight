"""baselines — the re-save report and save (issue #725).

The report half of the mechanized re-save operation (the
classification lives in baselinejudge.py): one verdict line
per standing baseline, the owning check's own baseline rows
beneath it — its summary lines and every movement row — so
the classification is read in the check's own words, never
re-derived here.

With --save the command also performs the protocol the
skill's prose carried: bankable baselines are re-saved
through each owning check's own --save-baseline path; raise
baselines are saved only under the --allow-raise /
--raise-issue pair — and without it the owning save is run
so its own refusal, in its own words, is the report — and
every saved baseline is re-judged before it is called
banked, so the verdict after a save is the re-measurement's,
not the save's say-so. A tree with no standing baselines is
an INFO: nothing was examined, and that is not a PASS
(issue #64's rule, carried to the set).

With --save --landing-with REF the saves are #661's
landing derivations, for every judged baseline (issue
#735): the re-derivation stands on the ordinary landing
path, not only on the watcher's reconcile path.

Two further modes serve a tree that declares a growth
ledger (issue #760): --ledger-base REF judges the
standing ledger against the ref (the pawl's
adjudications, as a read), and --assemble-ledger REF
performs the landing assembly against the ref (the
records appended, or the refusal). A tree carrying no
ledger is told nothing was owed, in an INFO.

A member whose owning check's gate the tree's prove
ruleset stands down (issue #1751: `gate: off` on the
check's entry) keeps its verdict in the read — bankable
and raise stand named in full, and the fields' tallies
stay the measurement's own — and its non-currency does
not fail the read: the line after its verdict names the
configuration, and the run's fields carry the members
under gate_off. A defect or an unjudged member still
fails the read under a stood-down gate: those are the
instrument failing to measure, not a size verdict, and
measurement is what stays on. The save forms are acts,
not gates, and stand exactly as they stood.

The render form (issue #1943) is the derivation as a
render invokes it — the generated-surfaces render, whose
baselines surface is this derivation. A render is not
the save act: where a member's gate stands down and its
derivation refuses on the raise alone (the owning save's
own `baseline-raise-refused`), the render reports the
growth as a measurement in the read's gate_off form —
nothing is written, the composed surface stands as the
committed one stands, and the member's field reads
`measured`, never `refused`. A defect or an unjudged
member still fails the render, and a member whose gate
stands on refuses exactly as the save act refuses.

The read also carries its judging install's currency
(issue #1761): the fields `judge_currency` (current /
stale / unknown), and `judge_source_head` / `tree_head`
where the heads can be read — the standing provenance
weighed by `gameright.core.judge.judge_currency`. Where
the tree stands in another repo than the judge's source
— the composition's chaining step judging a foreign tree
is the standing case — the tree's history cannot weigh
the judge, and the currency is the foreign form (issue
#2876): `foreign-current` / `foreign-stale`, weighed on
the judge's own line against its standing head, carried
as `judge_standing_head`. A stale judge's member
verdicts stand as measured (the measurement is
untouched), and the line after them names the finding
the instrument's, not the tree's: a consumer weighing
this read — the size-sweep trigger is the standing one —
treats a stale verdict as an instrument finding and
never as a baseline defect against the tree. A foreign-
stale judge's line names the same finding in the foreign
form's own words. A judge whose provenance cannot be
established stands `unknown` in the field, never
silently current.
"""
from __future__ import annotations
from .baselines import baselines_report  # noqa: F401
