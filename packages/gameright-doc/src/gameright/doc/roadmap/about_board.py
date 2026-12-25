"""**An item's state derives from the board** (#260, Vira's
ruling): the stored ``status:`` is not authoritative for an
item that cites issues. At generation time — ``list``,
``show``, ``render`` and ``check`` — a cited item's state is
computed from its issues' live states, read through the same
``gh`` discipline as the drift read: done when every cited
issue is closed, in-progress when some are closed, planned
when none is. A citation is the ``issue:`` field's numbers
plus any "also cites #N" clauses in the item's prose
(``want`` / ``title``) — DepthDriver's recorded convention
(#268), from when the field named one issue: an item whose
primary issue is closed but whose also-cited issues stand
open is not done, and reading only the field would derive
done silently. The ``issue:`` field remains the exclusive
tie (one item per issue, the label checks); prose citations
are shared references derivation still reads. A citation-
shaped clause the collector cannot consume — an "also
cites" that names no readable #N — fails ``check`` in plain
words: an unconsumed citation would leave derivation
reading part of an item's citation and presenting it as
the whole. Other issue numbers in prose ("carries #731")
are mentions, not citations, and are left alone. An item
that cites no issue must instead carry
``manual:`` — the reason its state is kept by hand — and its
stored status is then its state by declaration. ``check``
fails an item with neither: every item's state needs a source
of truth, the board or a stated reason. When the board cannot
be read (no ``gh``, no inferable repo, no network), derivation
cannot run: the generation actions fall back to the stored
statuses and SAY so — the output names itself source-state,
UNMEASURED against the board — and ``check`` degrades to INFO
for the derivation pass rather than failing an offline run or
silently passing it. A partial read is no read: one unreadable
cited issue degrades the whole derivation.

**A stated state stands ahead of the board** (#757): a
cited item whose work runs ahead of its issues' derived state
— a programme mid-flight whose single issue closes only at
the end — carries ``ahead:``, the stated evidence: the evidence
its stored status rests on, named on the item. When a
stated item's stored status stands ahead of the state
its issues derive (further along planned → in-progress →
pending-verification → done), derivation honors the stored
status as the item's state: the surfaces publish it, the
render and the check name the item with its stated evidence,
and the disagreement report carries it as its own class —
standing, named, not a defect — apart from the board-moved
divergence the sync bridge remedies. ``done`` is the board's
word alone: a stated evidence never makes an item done over an
open cited issue (an open issue under a done item stays the
conflict the sync action names for a human), and a stored
status the board has caught up with or passed is derived as
usual — the mark states a standing lead, nothing more.
``check`` fails an ``ahead:`` mark with no stated evidence
text, and one on an item citing no issue: the mark
states a state ahead of a derivation, and an item with
no citation has no derivation to stand ahead of.

**A rendered surface behind the source is not a defect**
(#733): the surfaces are derived content — a pure function of
the source — and derived content carries no decisions, so its
freshness is the landing regeneration's office (the
auto-render, which renders on the stored basis — the
board-blind judge's — and verifies its regeneration
idempotent on the landed tree before committing). ``check``
therefore names a behind-or-missing surface as a
**regeneration note**, never a problem: on the sitting
judge's own basis, with its cause when the derivation ran
(#563) — agreeing with the source as stored, it is behind
only against board state (the board moved; the lag is the
stored statuses'), disagreeing with the source itself, the
branch's own source changes left it behind. When the
derivation did not run the two cannot be told apart, and the
note stays plain beside the source-state note. What
``check`` still fails is the authored source itself — the
format, the citations, and the inputs regeneration stands
on (the README's markers, readable surface files): a landing
whose regeneration would refuse is a valid issue in authored
content, and it is named here, before it lands. The render
names its own side of that divergence at the point of
creation (#613): when it publishes a derived state over a
disagreeing stored status, its output lists the item with
both states — the divergence is a decision at render time,
named where it is made — and ``render --sync-stored`` brings
the stored statuses along in the same render, each change
named, so the source the board-blind judge reads stores the
states the surfaces carry.

**The label layer** (#465) rides on the same read: the
taxonomy labels a cited item's issues carry — ``desk:`` and
``state:`` — derive its owner and triage state, under the
agreement and precedence rules stated in ``roadmap_labels``
(a disputed family is reported, never silently picked; the
board's done outranks every label; the progress state still
derives from the board alone). The ``needs:`` LABEL family
on issues is a resource marker set (unioned, never
disputed) — a different object from the item's ``needs:``
FIELD, which names its gate. **The row axis** (#465 as
re-keyed by the adoption ruling) is derived, not labelled:
each cited item's system row comes from the tree's
code-map and its cited issues' evidence — measured from a
closing PR's files, predicted from the row recorded on the
issue — under the rules in ``roadmap_rows``; ``lane:``,
the labelled area axis this replaces, is not read.
``list --triage desk|state|row`` groups every item by one
axis; ``show`` names an item's labels, row and markers; the
committed renders stay at summary granularity. When the
board cannot be read, no labels or rows derive either, and
the same source-state / UNMEASURED note covers them; a tree
with no code-map degrades the row axis alone, named on its
own line.

The ``issues`` action reconciles the two sides read-only,
through the ``gh`` CLI: it reports issues carrying a group
label no item claims, items naming an issue that lacks their
group's label, and disagreements between the board and the
stored fallback statuses (a closed issue whose item's stored
status is not done, an open issue whose item's stored status
is done). Since #465 it also reports the label layer's drift
(disputed families, partially labelled citations, `state:`
labels the board contradicts), the row axis's derivation
misses (a prediction a closing PR's measurement contradicts,
the `row:` cache label disagreeing with — or standing
without — its record, a recorded row the code-map does not
declare), and, from one unfiltered sweep read, issues
carrying only taxonomy labels that no item claims, by
family — the holding-pen report a backfill pass consumes; a
sweep that cannot be read is named, not skipped silently.

The ``sync`` action is the one deliberate bridge from GitHub
back into the source (Vira's automation loop: tag on GitHub,
sync, render). It reads the same universe as the drift read,
through the same ``gh`` discipline and degradations, and
writes only the local source: a linked issue that has closed
pulls its item's stored status to done (keeping the offline
fallback fresh), and a labelled issue no item claims is
imported into the holding pen (title and ``issue:`` from the
issue, status from its state) with its group label reported
as the suggested assignment — sync never assigns a group
itself. An open issue under a done item is reported as a
conflict for a human, never silently flipped back.
``--dry-run`` prints exactly what would change and writes
nothing; a degraded sync (no ``gh``, no repo, no network)
writes nothing either. Sync is the only action that writes
based on GitHub state on its own initiative; the generation
actions only read it — with one attended exception:
``render --sync-stored`` (#613) writes the derived statuses
into the source alongside the surfaces it regenerates, only
on the operator's explicit flag, each change named on the
render's output.

Rendered outputs, all regenerated by ``render`` from the source
alone: the progress block between ``<!-- roadmap:begin -->`` /
``<!-- roadmap:end -->`` markers in the tree's README.md (the
project places the markers; render refuses in plain words when they
are absent, and writes nothing at all in that case), a full
``ROADMAP.md`` at the tree root, and ``roadmap-badge.json`` — a
shields.io endpoint badge (label ``roadmap``, the done count and
percentage, a colour by completion) a README can embed as a live
badge. Every surface — the README block, ROADMAP.md, the badge,
``list`` / ``show``, and the MCP tool, which dispatches to the same
handler — renders through the one model and derivation in this
module, so the surfaces cannot disagree. ``check`` validates the
source and the inputs regeneration stands on, and reports each
rendered output's freshness as a regeneration note on the
sitting judge's basis — drift is the landing regeneration's
input, never the check's failure.

Edits are in place, the codemap discipline: ``pillar`` and
``milestone`` append their group (a scalar line, or the nested
block when the group carries ``stretch:`` / ``by:`` extras),
``add`` appends one canonical item block (no group flag lands it
in the holding pen, deliberately), ``set`` rewrites only the
target item's field lines (``--milestone ""`` — or ``--pillar ""``
in pillar mode — moves an item into the holding pen). Comments and
unrelated content survive every mutation, and every write goes
through ``docio`` so the file's BOM and line endings survive too.
"""
