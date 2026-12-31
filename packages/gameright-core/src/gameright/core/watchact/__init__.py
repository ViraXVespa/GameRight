"""watchact — the watcher's hands: the reconciliation
act the green-unmergeable transition triggers.

The Author's amendment (2026-12-14): "we should
probably have this system autocorrect/reconcile and
only flag when valid issues." The named transition is
not a flag for a human — it is the trigger for the
system to reconcile the PR itself:

- merge the base branch in;
- re-derive the baselines at landing, through #661's
  landed derivation: each baseline's owning check
  re-saves it over the merged tree with
  ``--landing-with`` naming the incoming side, so the
  recomputation is judged against the union of the two
  landings' recorded claims;
- resolve a conflict on the registry surfaces
  (``generated/catalog.md``, ``generated/jobs.md``,
  ``generated/mcp_tools.json``)
  by regenerating them from the merged tree's own code,
  through the same tree-code regeneration the auto-render
  runs on the landed tree (issue #732): a derived conflict
  contains no disagreement to adjudicate — the
  regeneration is the resolution, and the surfaces are
  never a content-conflict flag. Under the publish form
  (GR #2027) the instances stand unversioned, so this
  conflict cannot form in a tree carrying it; the
  regeneration the generated form runs materializes the
  instances in the act's own checkout for its verify
  read, and the act's push carries the versioned state
  only — git's ignore rules enforce the second half;
- correct the changelog label at landing, through
  #655's landed landing step: the corrections are read
  from the landing step's own plan (``changelogland``),
  anchored at the base ref (#564) — the plan the
  landing loop itself will judge by;
- reconcile the code map at landing, when the merge
  conflicts on it (issue #734): the two sides' rows are
  unioned where their text outside the ticks agrees,
  and the map's own sync re-derives the ticks over the
  merged tree — what the sync leaves standing is named
  on the record, and a union the rows' prose cannot
  support is a content conflict, flagged like any
  other. Under the source/render split (GR #2027) the
  conflict stands on the authored rows source
  (``design/code-map-rows.md``), the union judges it in
  the same grammar, and the sync's write is the
  render's materialization, which no commit carries;
- re-emit the shot protocol artifact at landing (issue
  #737): the godot-shot package's generated artifact is
  derived content, so a merge conflict on it is taken
  by neither side — the artifact is re-emitted over
  the merged tree by the tree's own generator (a
  subprocess with the tree's source dirs on PYTHONPATH,
  the invocation CI itself uses: the installed gameright
  renders its own protocol, never the tree's), emitted
  twice and verified idempotent, then checked clean by
  the tree's own check. A refusal — the merged tree's
  generator cannot emit, or the emission cannot settle
  — is flagged like any other valid issue;
- union a conflict on the benchmark rows files
  (``state/benchmarks/results/*.jsonl``) mechanically (issue
  #739): the rows files are append-only — every recorder
  add appends rows after the standing ones — so a
  conflict where both sides only appended over the base
  unions without a judgement: the base's rows, then ours'
  appended rows, then theirs' appended rows not already
  standing (a row both batches recorded stands once).
  A side that rewrote a standing row is not an append,
  and the conflict is a content conflict like any other;
- regenerate the generated CI workflows at landing
  (issue #738): the workflows (the checks workflow and
  the auto-render workflow beside it) are derived from
  the checks the tree carries by the setup ci
  generator, so a merge conflict on one is taken by
  neither side, and the pair is regenerated over the
  merged tree on every act by the tree's own generator
  — a check-set change carries the generator's inputs,
  never its output, and no landing ever adjudicates a
  workflow. A refusal — the merged tree's generator
  cannot regenerate the pair, or the regeneration does
  not verify clean — is flagged like any other valid
  issue;
- assemble the growth ledger's records at landing
  (issue #760), where the repo declares a ledger
  (``design/baseline-growth.json``): the ledger is
  append-only, so a conflict on it with both sides
  standing is taken by the union of the two sides'
  records, standing history untouched; and after the
  re-derivation, on every act, the machinery assembles
  the record for every upward baseline move the landing
  carries that no standing record names — the derived
  half (baseline, path, from, to) read off the merge
  base the landing was taken at and the landed tree,
  the authored half (reason, issue) off the raise
  records standing on the landed entries — so no
  landing ever hand-appends to the shared tail, and
  two landings never collide on it. A move whose entry
  carries no covering record, or a standing record the
  adjudication refuses, flags baseline-beyond-growth
  and pushes nothing: the pawl's verdicts, kept as
  properties of the assembled record. A repo carrying
  no ledger owes nothing — the seam states its
  absence as no work;
- push, and let CI re-settle on the reconciled head;
- record the act on the PR, with its evidence.

The routine main-moved case never reaches a human. A
flag fires only for a valid issue: a content conflict
the merge cannot take cleanly, checks red on the
reconciled tree (judged in ``watchverdict``, where the
settle is seen), a baseline recomputation beyond
measured growth (the owning save's refusal, carried
verbatim), or the reconciliation failing repeatedly
on the same PR. Every seam (git, re-derivation, label
correction, the PR record) is a parameter, so the act
is fixture-testable end to end over local git trees
with no live GitHub — #616's testing shape, extended
to the act the amendment adds.

This module also carries the label-staleness read
(issue #669): ``watch label-check`` reads a waiting
PR's claimed changelog labels against the live chain
— through the same landing plan the act corrects by —
and fires the named "entry label stale" transition
into the sink. The read is the trigger and the whole
of the watcher's part: the correction stays the
landing step's and the act's.

The act also serves the generated-stale transition
(issue #1846): a settled-red PR failing only the
generated-surfaces check, with the base moved under
its head. The same hands serve it, on a clean or a
conflicting PR, with three differences the transition
carries: the registry surfaces are regenerated over
the merged tree on every such act, not only when the
merge conflicted on them — a clean merge can compose
a catalog that stands stale against the merged
sources; the composed tree is read by the verify
read (``setup verify``) before anything pushes, and
a tree that still stands stale pushes nothing and
flags what the read names; and the record names the
transition and the landing that caused it — the base
head the merge brought in, against the merge-base
the head stood at.

The act also serves the waiting-conflicted
transition (issue #1576): a PR still waiting on its
checks — no verdict stands fired for its head —
standing conflicting. The same hands serve it in the
generated form's course (regeneration on every act,
the verify read before the push), since its conflict
classes are the same family; a content conflict the
merge cannot take cleanly flags to the holder
through the act, so the holder is woken with the
conflict named either way. The record names the
transition and the landing that caused it, as the
generated form's does.

The act also serves the stale-course transition
(issue #1929): a settled-red PR whose failing checks
a speciation read named as the staleness class alone
— the baselines refusals and forked chains, stale
generated surfaces, the catalogs class, the moved
ratchets, across however many checks carry them. The
same hands serve it in the generated form's course,
with one leg the other forms do not carry: before
anything pushes, the composed tree re-proves the
failing checks' local forms (the ``reprove`` seam —
the prove triage over the landing range, and the
board-named failing tests re-run), because the
board's speciation reads lines, and lines can wear a
staleness tell over a defect. A re-proof that
speciates a real defect, or a failure no species
names, flags course-defect and pushes nothing: the
course's push stands only on a wholly clean
re-proof. The record names the transition, each
failing check with the species its lines carried,
and the re-proof's verdict.
"""
from __future__ import annotations
import subprocess
from .defaults import (
    REDERIVE_CARRY_REASON,
    default_rederive,
    default_regenerate,
    default_regenerate_workflows,
    default_sync_map,
    default_verify,
)
from .reprove import (
    default_reemit_shot,
    default_reprove,
)
from .ledger import (
    default_assemble_ledger,
    default_record,
)
from .git import Git  # noqa: F401
from .labelcheck import (
    label_check,  # noqa: F401
    label_check_command,  # noqa: F401
)
from .paths import (
    BASELINE_CHECKS,  # noqa: F401
    BENCHMARK_RESULTS_REL,  # noqa: F401
    CI_WORKFLOW_RELS,  # noqa: F401
    CODE_MAP_REL,  # noqa: F401
    CORRECTION_COMMIT,  # noqa: F401
    ENTRY_PREFIX,  # noqa: F401
    LEDGER_REL,  # noqa: F401
    MAP_COMMIT,  # noqa: F401
    RECONCILED,  # noqa: F401
    RECONCILED_TITLE,  # noqa: F401
    REGISTRY_SURFACES,  # noqa: F401
    SHOT_ARTIFACT_REL,  # noqa: F401
    SHOT_SRC_RELS,  # noqa: F401
)
from .plan import (
    label_staleness,  # noqa: F401
    plan_label_corrections,  # noqa: F401
)
from .reconcile import reconcile_act  # noqa: F401
from .command import reconcile_act_command  # noqa: F401
from .landing import (  # noqa: F401
    MARK_LABEL,
    STATEMENT_HEAD,
    judge_landing,
    named_cards,
    standing_changes_requested,
)
from .landingact import land_command, run_land  # noqa: F401
from .compose import (  # noqa: F401
    COMPOSITION_SUBJECT,
    STATEMENT_HEAD as COMPOSE_STATEMENT_HEAD,
    judge_composition,
)
from .composeact import compose_command, run_compose  # noqa: F401
from .open import bot_hold, claim_comment, compose_body, latest_act  # noqa: F401
from .openact import open_command, run_open  # noqa: F401
from .union import (
    _append_ledger_records_text,  # noqa: F401
    _union_append_text,  # noqa: F401
    _union_baseline,  # noqa: F401
    _union_ledger_text,  # noqa: F401
    _union_map_text,  # noqa: F401
    _union_rows_text,  # noqa: F401
)
