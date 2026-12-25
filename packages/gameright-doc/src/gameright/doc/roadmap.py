"""``gameright doc roadmap``: a project's roadmap, one source of truth.

DepthDriver ran its roadmap as a bespoke system — items in a spec
file, a generated ROADMAP.md, a mechanical milestone-state rule —
and it worked. This is that system rebuilt as a GameRight format, so
any project gets it: the source is ``design/roadmap.yaml``, everything
else is generated from it, and progress is recorded through the tool
instead of by hand-editing generated output.

The format, DD-shaped (a ``mode:`` line, one grouping map, and an
``items:`` list):

    mode: milestones
    start: 2026-01-01
    deadline: 2026-03-01
    milestones:
      M1: "What the milestone brings"
      M2:
        title: "A milestone with extras takes the nested shape"
        by: 2026-02-01
    items:
      - id: kebab-id
        title: Human title
        milestone: M1
        issue: 123
        status: done
        needs: gpu
        group: rendering
        want: >-
          Folded long text.

**The first choice a roadmap makes is its mode** (model v3, #134):
``mode: milestones`` (the default — every pre-v3 source is read as
one) works the groups in a primarily sequential order toward a
final milestone; ``mode: pillars`` works across all its pillars
simultaneously, items naming their pillar directly, with no
milestone layer at all. A roadmap is one shape or the other: the
#118 layered shape (milestones carrying ``pillar:``) is refused in
plain words naming the migration, never silently reinterpreted.

An item with no group sits in the **holding pen** — the landing
spot for new work that has not been assigned yet; it renders as its
own section and is counted separately, never folded into a group's
progress. Headline pen counts name the pen's *unfinished* work
only; finished pen items are noted separately beside the count,
never presented as outstanding (#130).

A group or an item may be marked ``stretch: true`` (an item is
stretch when it or its group is). While any non-stretch item is
open, stretch work is excluded from every total, percentage,
summary and the badge, and surfaces show it separately as beyond
the plan; when the last non-stretch item completes, the roadmap
enters its stretch phase and stretch work joins the counts.

The roadmap may carry ``start:`` / ``deadline:`` dates (a group may
carry a display-only ``by:`` date). From them, ``list`` / ``show``
and ROADMAP.md read a pace estimate — expected progress by now
against actual, ahead / on pace / behind by ~N items, and an
estimated completion date from the current burn rate. It is a
fussy estimation by design: it counts pieces, not difficulty (the
weight of an item flows through ``item_weight``, default 1, so
difficulty ratings can land later without a rewrite). The pace
section of ROADMAP.md is a dated snapshot and is exempt from the
freshness comparison; everything else in the file is compared as before.

Statuses are planned / in-progress / done / pending-verification; an
absent ``status:`` means planned. A group's state is DERIVED from
its items, never stored (the DD rule, minus DD's stored-state
enforcement dance): planned = no items yet (not broken down),
audited = items exist and none has started (the recommended,
optional breakdown step), in-progress = at least one piece started
or done but not all done, done = every piece done.
pending-verification does NOT count as done — the piece is built,
but its confirmation is outstanding. A group whose items are all
stretch reads **Stretch** until the stretch phase begins.

Within a group, open work renders in **conditional subgroups**
when — and only when — its items actually split: the subgroup key is
an item's ``group:`` when set, else its ``needs:`` (the CPU/GPU
split is the motivating case), ordered no-hardware first, then
alphabetical (DD's convention). A single-key group renders flat.

The parser is a roadmap-specific subset in the routes.yaml
discipline: regular block style only (top-level sections at column
0, milestone entries and item dashes at two spaces, item fields at
four, folded ``>`` / ``>-`` blocks for long values), plain or quoted
scalars, full-line comments. Anything outside the subset — tabs,
flow style, literal ``|`` blocks, unknown keys, stray indentation —
is a plain-words refusal naming the line, never a stack trace or a
silent misparse. There is no YAML library to lean on: core and this
package are stdlib-only by design.

An item may carry an ``issue:`` field — the GitHub issue(s) it
tracks in the project's repo: one number, or a comma-separated
list of them. That is the tie from the roadmap side; the tie
from the GitHub side is a label per group — ``milestone:<id>``
in milestone mode (e.g. ``milestone:M3``), ``pillar:<id>`` in
pillar mode — applied to issues by hand (creating labels is a
human act; this tool never writes to GitHub). The what-remains
entries in ROADMAP.md and ``list`` output show an item's linked
issues as ``#123``; the README block and the badge stay at
summary granularity and do not.

**An item's state derives from the board** (#260, Vira's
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
from __future__ import annotations

import json
import math
import re
import textwrap
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field as dc_field
from datetime import date
from pathlib import Path

from . import codemap
from . import docio
from . import roadmap_diagnose
from . import roadmap_doors
from . import roadmap_labels
from . import roadmap_milestones
from . import roadmap_rows
from gameright.core import judge as _judge
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from gameright.core.doclayout import tree_path

ROADMAP_REL = "design/roadmap.yaml"
CODEMAP_REL = "design/code-map.md"
ROUTES_REL = "design/routes.yaml"
README_REL = "README.md"
DOC_REL = "ROADMAP.md"
BADGE_REL = "roadmap-badge.json"
BEGIN, END = "<!-- roadmap:begin -->", "<!-- roadmap:end -->"
STATUSES = ("planned", "in-progress", "done", "pending-verification")
ITEM_KEYS = (
    "id", "title", "milestone", "pillar", "issue", "manual", "ahead",
    "status", "needs", "group", "stretch", "want",
)
MILESTONE_KEYS = ("title", "pillar", "stretch", "by")
PILLAR_KEYS = ("title", "stretch", "by")
GROUP_KEYS = {"milestone": MILESTONE_KEYS, "pillar": PILLAR_KEYS}
SCALAR_TOP_KEYS = ("mode", "start", "deadline")
SECTION_TOP_KEYS = ("pillars", "milestones", "items")
TOP_KEYS = SCALAR_TOP_KEYS + SECTION_TOP_KEYS
MODES = ("milestones", "pillars")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")
MID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*$")
ACTIONS = ("init", "pillar", "milestone", "add", "set", "list", "show", "render", "check", "diagnose", "issues", "sync", "batch", "milestones", "capture")
STATE_LABELS = {
    "planned": "Planned",
    "audited": "Audited",
    "in-progress": "In Progress",
    "done": "Done",
    "stretch": "Stretch",
}

_SCAFFOLD_HEAD = """\
# Roadmap — the single source of truth for this project's plan.
#
# Edit through `gameright doc roadmap` (pillar / milestone / add /
# set), or by hand in this exact block style; refresh the README
# progress block and ROADMAP.md with `gameright doc roadmap render`
# (the auto-render refreshes them at landing), and let
# `gameright doc roadmap check` validate the source and name any
# surface the landing regeneration will refresh.
#
# The first choice is the mode (the `mode:` line below):
#   milestones — the groups are worked primarily in sequence,
#     toward the final milestone by the end of the period.
#   pillars — work runs across all the pillars at once; items
#     name their pillar directly and there is no milestone layer.
# A roadmap is one shape or the other; convert by hand (change
# `mode:`, regroup the items), never by layering the two.
#
# Optional lines beside `mode:`: `start:` and `deadline:` (dates,
# YYYY-MM-DD) give the roadmap a period; list/show and ROADMAP.md
# then read a fussy pace estimate against them. A group may carry
# `stretch: true` (bonus work beyond the plan — it counts only
# once every non-stretch item is done) and a display-only
# `by: YYYY-MM-DD` date, by taking the nested shape:
#   M1:
#     title: What the milestone brings
#     by: 2026-02-01
#
# items: the pieces of work — id (lowercase kebab), title, the
# group it belongs to (`milestone:` or `pillar:`, by mode), status,
# and optional needs, group, stretch, want and issue (the GitHub
# issue number(s) the item tracks — one number, or a
# comma-separated list). An item with no group sits in the
# holding pen until it is assigned. Statuses: planned, in-progress,
# done, pending-verification (an absent status means planned).
#
# An item's state DERIVES from the board: at generation time a
# cited item's state is computed from its issues' live states
# (done when every cited issue is closed, in-progress when some
# are, planned when none is), and the stored status is only the
# offline fallback. A citation is the `issue:` field's numbers
# plus any "also cites #N" clauses in the item's want/title —
# the prose shape for the issues the field does not name. An
# item that cites no issue must carry
# `manual:` — the reason its state is kept by hand — and `check`
# fails an item with neither. A cited item whose stored status
# stands ahead of the state its issues derive may carry
# `ahead:` — the stated evidence, the evidence the ahead state
# rests on; derivation then honors the stored status as the
# item's state and names the stated evidence on its output.
# `done` is the board's word alone: no stated evidence makes an
# item done over an open cited issue.
#
# A group's state is DERIVED from its items, never written here:
# planned = no items yet, audited = items exist and none has
# started, in-progress = some pieces done or started but not all
# done, done = every piece done. pending-verification does not
# count as done.
"""

SCAFFOLD = _SCAFFOLD_HEAD + """
mode: milestones

milestones:

items:
"""

PILLAR_SCAFFOLD = _SCAFFOLD_HEAD + """
mode: pillars

pillars:

items:
"""


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


# ---------------------------------------------------------------------------
# the parsed roadmap
# ---------------------------------------------------------------------------


@dataclass
class Pillar:
    id: str
    title: str
    start: int  # line index of the entry
    end: int  # line index of the entry's last line (folded titles span)
    stretch: str = ""
    by: str = ""
    nested: bool = False  # the `P1:` + indent-4 fields shape (vs a scalar title)
    field_spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)


@dataclass
class Milestone:
    id: str
    title: str
    start: int  # line index of the entry
    end: int  # line index of the entry's last line (folded titles span)
    pillar: str = ""  # the retired #118 layering; parsed so v3 can refuse it
    stretch: str = ""
    by: str = ""
    nested: bool = False  # the `M1:` + indent-4 fields shape (vs a scalar title)
    field_spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)


# ---------------------------------------------------------------------------
# prose citations — the "also cites #N" convention (#268)
# ---------------------------------------------------------------------------
#
# DepthDriver's roadmap records an item's further citations as an
# "also cites #N" line in its `want`: model v3's `issue:` field
# named one issue, so the extra citations stand in the prose until
# the field grew the comma list. Derivation must read them — an
# item whose primary issue is closed but whose also-cited issues
# stand open is NOT done, and reading only the field derives done
# silently. The recognised prose form is exactly the recorded
# convention: the words "also cites" (or "also cite" / "also
# citing") followed by issue numbers as #N, joined by commas,
# "and" or "&". Any other issue number in prose — "carries #731",
# "under #728's own design thread", "(#838-#841)" — is a mention,
# not a citation, and is neither collected nor flagged.

ALSO_CITES_RE = re.compile(r"also\s+(?:cites?|citing)\b", re.IGNORECASE)
_CITE_STEP_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#(\d+)")
_CITE_BROKEN_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#")


def _consume_cites(rest: str) -> tuple[list[int], bool]:
    """The #N list an "also cites" clause names: numbers joined
    by commas, "and" or "&", consumed from the start of `rest`.
    Returns (numbers, broken) — broken when the clause still
    names a citation the list cannot consume: no numbers at all
    ("also cites the design thread", "also cites 728"), or a '#'
    with no digits after it once the list ends ("also cites #729
    and #abc")."""
    nums: list[int] = []
    pos = 0
    while True:
        m = _CITE_STEP_RE.match(rest, pos)
        if m is None:
            break
        nums.append(int(m.group(1)))
        pos = m.end()
    broken = not nums or _CITE_BROKEN_RE.match(rest, pos) is not None
    return nums, broken


def _prose_citations(text: str) -> tuple[list[int], list[str]]:
    """One prose field's citations: (numbers, garbled snippets) —
    every "also cites" clause's numbers in order, and for each
    clause that names a citation the collector cannot consume,
    the clause's text (squished, bounded) for the problem line
    to quote."""
    nums: list[int] = []
    garbled: list[str] = []
    for m in ALSO_CITES_RE.finditer(text):
        got, broken = _consume_cites(text[m.end():])
        nums.extend(got)
        if broken:
            snippet = " ".join(text[m.start():m.start() + 48].split())
            garbled.append(snippet)
    return nums, garbled


# The item fields prose citations are read from: the narrative an
# adopter writes about the item. (`manual:` is a declaration, not
# narrative, and `needs:` / `group:` are tags — citations are not
# read from them.)
PROSE_FIELDS = ("title", "want")


def prose_citation_problems(it: "Item") -> list[str]:
    """The citation-shaped prose in an item that the collector
    cannot consume. An unconsumed citation means derivation
    would read only part of the item's citation and present it
    as the whole — so `check` names it, in plain words, instead
    of letting the partial read pass silently."""
    out: list[str] = []
    for key in PROSE_FIELDS:
        _nums, garbled = _prose_citations(it.fields.get(key, ""))
        for snippet in garbled:
            out.append(
                f"item {it.id or '(no id)'}: the citation "
                f"{snippet!r} in its `{key}:` names issue(s) in a "
                "shape this tool cannot read — an 'also cites' "
                "clause must list issue numbers as #N (e.g. "
                "'also cites #729 and #730'). Until it parses, "
                "derivation would read only part of the item's "
                "citation; fix the clause, or move the citation "
                "into the `issue:` field"
            )
    return out


@dataclass
class Item:
    fields: dict[str, str] = dc_field(default_factory=dict)
    spans: dict[str, tuple[int, int]] = dc_field(default_factory=dict)
    start: int = 0
    end: int = 0

    @property
    def id(self) -> str:
        return self.fields.get("id", "")

    @property
    def title(self) -> str:
        return self.fields.get("title", "")

    @property
    def milestone(self) -> str:
        return self.fields.get("milestone", "")

    @property
    def pillar(self) -> str:
        return self.fields.get("pillar", "")

    @property
    def stretch(self) -> str:
        return self.fields.get("stretch", "")

    @property
    def issue(self) -> str:
        return self.fields.get("issue", "")

    @property
    def issues(self) -> list[int]:
        """The GitHub issues this item's `issue:` field cites, as
        numbers: the field is one number or a comma-separated
        list. (Prose citations are `also_cites`; the full set an
        item's state derives from is `cited_issues`.) Malformed
        parts are skipped here — naming them is
        `roadmap_problems`' job, not the reader's."""
        out: list[int] = []
        for part in self.issue.split(","):
            part = part.strip()
            if part.isdigit() and int(part) >= 1:
                out.append(int(part))
        return out

    @property
    def also_cites(self) -> list[int]:
        """The issues this item cites in prose: the numbers its
        "also cites #N" clauses name (#268), in the order the
        prose fields name them, each once. A clause whose numbers
        cannot be read contributes nothing here — naming it is
        `prose_citation_problems`' job, not the reader's."""
        out: list[int] = []
        for key in PROSE_FIELDS:
            nums, _garbled = _prose_citations(self.fields.get(key, ""))
            for num in nums:
                if num not in out:
                    out.append(num)
        return out

    @property
    def cited_issues(self) -> list[int]:
        """Every issue this item's state derives from: the
        `issue:` field's numbers, then the prose citations, each
        once. The field stays the exclusive tie — the one-item-
        per-issue rule, the label checks and the edit refusals
        key off `issues` — while the prose citations are shared
        references (DepthDriver's #730 is also-cited by two
        items) that derivation must still read, or it computes
        an item's state from part of its citation."""
        out = list(self.issues)
        for num in self.also_cites:
            if num not in out:
                out.append(num)
        return out

    @property
    def manual(self) -> str:
        return self.fields.get("manual", "")

    @property
    def ahead(self) -> str:
        return self.fields.get("ahead", "")

    @property
    def status(self) -> str:
        return self.fields.get("status", "planned")

    @property
    def needs(self) -> str:
        return self.fields.get("needs", "")

    @property
    def group(self) -> str:
        return self.fields.get("group", "")

    @property
    def want(self) -> str:
        return self.fields.get("want", "")


def _truthy(value: str) -> bool:
    """A ``stretch:`` value as a boolean: only `true` counts."""
    return value.strip().lower() == "true"


@dataclass
class Roadmap:
    pillars: list[Pillar] = dc_field(default_factory=list)
    milestones: list[Milestone] = dc_field(default_factory=list)
    items: list[Item] = dc_field(default_factory=list)
    section_lines: dict[str, int] = dc_field(default_factory=dict)
    mode_value: str = ""  # the raw `mode:` line; absent means milestones
    start: str = ""
    deadline: str = ""
    top_lines: dict[str, int] = dc_field(default_factory=dict)
    # Derived-once-per-parse caches (#312): the by-id indexes and
    # the stretch-phase answer. A parsed model does not change
    # under its readers — derivation builds a new Roadmap rather
    # than mutating one — so each is computed on first use and
    # shared by every lookup after.
    _indexes: dict | None = dc_field(default=None, repr=False, compare=False)
    _stretch_phase_memo: bool | None = dc_field(
        default=None, repr=False, compare=False
    )

    @property
    def mode(self) -> str:
        """The effective mode: `pillars` only when declared so."""
        return "pillars" if self.mode_value == "pillars" else "milestones"

    @property
    def group_noun(self) -> str:
        return "pillar" if self.mode == "pillars" else "milestone"

    def groups(self) -> list:
        """The roadmap's grouping entries, in source order."""
        return self.pillars if self.mode == "pillars" else self.milestones

    def _index(self, kind: str) -> dict:
        """One of this roadmap's by-id indexes, built on first use
        (#312): the build is the only full scan; every lookup after
        it is a dict read. First occurrence wins, exactly as the
        linear scans' `next(...)` behaved on a duplicate id."""
        if self._indexes is None:
            groups: dict[str, Pillar | Milestone] = {}
            for g in self.groups():
                groups.setdefault(g.id, g)
            pillars: dict[str, Pillar] = {}
            for p in self.pillars:
                pillars.setdefault(p.id, p)
            milestones: dict[str, Milestone] = {}
            for m in self.milestones:
                milestones.setdefault(m.id, m)
            items: dict[str, Item] = {}
            for it in self.items:
                items.setdefault(it.id, it)
            by_group: dict[str, list[Item]] = {}
            for it in self.items:
                by_group.setdefault(self.group_id_of(it), []).append(it)
            by_milestone: dict[str, list[Item]] = {}
            for it in self.items:
                by_milestone.setdefault(it.milestone, []).append(it)
            self._indexes = {
                "groups": groups, "pillars": pillars,
                "milestones": milestones, "items": items,
                "by_group": by_group, "by_milestone": by_milestone,
            }
        return self._indexes[kind]

    def _note_item_added(self, it: Item) -> None:
        """Keep the by-id indexes honest when an edit appends an
        item to ``items`` (sync's imports): the item is findable by
        the lookups from the moment it lands."""
        if self._indexes is None:
            return
        self._indexes["items"].setdefault(it.id, it)
        self._indexes["by_group"].setdefault(
            self.group_id_of(it), []
        ).append(it)
        self._indexes["by_milestone"].setdefault(it.milestone, []).append(it)

    def group_by_id(self, gid: str):
        return self._index("groups").get(gid)

    def pillar_by_id(self, pid: str) -> Pillar | None:
        return self._index("pillars").get(pid)

    def milestone_by_id(self, mid: str) -> Milestone | None:
        return self._index("milestones").get(mid)

    def item_by_id(self, iid: str) -> Item | None:
        return self._index("items").get(iid)

    def group_id_of(self, it: Item) -> str:
        """The id of the group an item belongs to ('' = holding pen)."""
        return it.pillar if self.mode == "pillars" else it.milestone

    def items_of(self, mid: str) -> list[Item]:
        return list(self._index("by_milestone").get(mid, ()))

    def items_of_group(self, gid: str) -> list[Item]:
        return list(self._index("by_group").get(gid, ()))

    def pen_items(self) -> list[Item]:
        """The holding pen: items with no group, in source order."""
        return list(self._index("by_group").get("", ()))

    def assigned_items(self) -> list[Item]:
        """Every item that belongs to a group (not the pen)."""
        return [it for it in self.items if self.group_id_of(it)]

    def is_stretch(self, it: Item) -> bool:
        """An item is stretch when it or its group is marked so."""
        if _truthy(it.stretch):
            return True
        group = self.group_by_id(self.group_id_of(it))
        return group is not None and _truthy(group.stretch)

    def plan_items(self) -> list[Item]:
        """Assigned, non-stretch items: the plan the roadmap is
        measured against until it completes."""
        return [it for it in self.assigned_items() if not self.is_stretch(it)]

    def stretch_items(self) -> list[Item]:
        return [it for it in self.assigned_items() if self.is_stretch(it)]

    def stretch_phase(self) -> bool:
        """True when every non-stretch item is done (vacuously true
        for an all-stretch roadmap): stretch work joins the counts.
        The answer is computed once per parse and remembered —
        renders ask per group, and the model a parse produced does
        not change under them (#312)."""
        if self._stretch_phase_memo is None:
            self._stretch_phase_memo = all(
                it.status == "done" for it in self.plan_items()
            )
        return self._stretch_phase_memo

    def counted_items(self) -> list[Item]:
        """The items the totals, percentages and badge count: the
        plan, plus stretch work once the stretch phase begins."""
        if self.stretch_phase():
            return self.assigned_items()
        return self.plan_items()


# ---------------------------------------------------------------------------
# the subset parser
# ---------------------------------------------------------------------------


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        try:
            value = json.loads(raw)
            if isinstance(value, str):
                return value
        except ValueError:
            pass
        return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def _value(lines: list[str], i: int, raw_value: str, indent: int) -> tuple[str, int]:
    """One entry's value starting on line ``i``; returns (text, next line).

    ``raw_value`` is what followed the colon on line ``i``. A folded
    block (``>`` / ``>-``) consumes the following lines that are blank
    or indented past ``indent``; the block's lines fold to one string
    with single spaces, the way YAML folds prose."""
    value = raw_value.strip()
    if value.startswith("|"):
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: literal blocks (`|`) are outside "
            "the roadmap subset; use a folded block (`>-`)."
        )
    if value not in (">", ">-"):
        return _scalar(value), i + 1
    return _folded_block(lines, i, indent)


def _field(lines: list[str], i: int, content: str, item: Item) -> int:
    """Parse one item field whose text is ``content`` on line ``i``."""
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in ITEM_KEYS:
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: an item field is one of "
            f"{', '.join(ITEM_KEYS)} (`key: value`), not {content!r}."
        )
    if key in item.spans:
        raise _Refused(f"{ROADMAP_REL} line {i + 1}: item field `{key}:` repeats.")
    text, nxt = _value(lines, i, value, 4)
    item.fields[key] = text
    item.spans[key] = (i, nxt - 1)
    item.end = nxt - 1
    return nxt


def _group_entry(
    lines: list[str], i: int, kind: str, eid: str, value: str
) -> tuple[Pillar | Milestone, int]:
    """One ``pillars:`` / ``milestones:`` entry starting on line ``i``;
    returns (entry, next line). A value on the entry line is the
    scalar shape (``M1: Title``); a bare ``M1:`` opens the nested
    shape — the kind's fields at four spaces (a folded title spans
    deeper lines)."""
    keys = GROUP_KEYS[kind]
    cls = Pillar if kind == "pillar" else Milestone
    if value.strip():
        title, nxt = _value(lines, i, value, 2)
        entry = cls(id=eid, title=title, start=i, end=nxt - 1)
        entry.field_spans["title"] = (i, nxt - 1)
        return entry, nxt
    entry = cls(id=eid, title="", start=i, end=i, nested=True)
    j = i + 1
    while j < len(lines):
        raw2 = lines[j]
        stripped2 = raw2.strip()
        if not stripped2 or stripped2.startswith("#"):
            j += 1
            continue
        if "\t" in raw2[: len(raw2) - len(raw2.lstrip())]:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: tabs are outside "
                "the roadmap subset; indent with spaces."
            )
        if len(raw2) - len(raw2.lstrip(" ")) != 4:
            break
        k2, sep2, v2 = stripped2.partition(":")
        k2 = k2.strip()
        if not sep2 or k2 not in keys:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: a {kind}'s fields "
                f"are one of {', '.join(keys)} "
                f"(`key: value`), not {stripped2!r}."
            )
        if k2 in entry.field_spans:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: {kind} field "
                f"`{k2}:` repeats."
            )
        text2, nxt = _value(lines, j, v2, 4)
        setattr(entry, k2, text2)
        entry.field_spans[k2] = (j, nxt - 1)
        entry.end = nxt - 1
        j = nxt
    return entry, j


def parse_roadmap(text: str) -> Roadmap:
    """Parse the roadmap subset; out-of-subset input refuses by line."""
    lines = text.split("\n")
    rm = Roadmap()
    section: str | None = None
    cur: Item | None = None
    i = 0
    while i < len(lines):
        raw = lines[i]
        lead = raw[: len(raw) - len(raw.lstrip())]
        if "\t" in lead:
            raise _Refused(
                f"{ROADMAP_REL} line {i + 1}: tabs are outside the roadmap "
                "subset; indent with spaces."
            )
        content = _content_line(raw)
        if content is None:
            i += 1
            continue
        stripped, indent = content
        if indent == 0:
            key, sep, value = stripped.partition(":")
            key = key.strip()
            if not sep or key not in TOP_KEYS:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: expected a top-level "
                    f"`mode:`, `start:`, `deadline:`, `pillars:`, "
                    f"`milestones:` or `items:` line, not {stripped!r}."
                )
            if key in SCALAR_TOP_KEYS:
                if key in rm.top_lines:
                    raise _Refused(
                        f"{ROADMAP_REL} line {i + 1}: `{key}:` appears twice."
                    )
                text, nxt = _value(lines, i, value, 0)
                if not text:
                    raise _Refused(
                        f"{ROADMAP_REL} line {i + 1}: `{key}:` takes a "
                        "value on its own line."
                    )
                if key == "mode":
                    rm.mode_value = text
                elif key == "start":
                    rm.start = text
                else:
                    rm.deadline = text
                rm.top_lines[key] = i
                section = None
                cur = None
                i = nxt
                continue
            if value.strip() not in ("", "{}", "[]"):
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: `{key}:` takes a block "
                    "below it, not an inline value."
                )
            if key in rm.section_lines:
                raise _Refused(f"{ROADMAP_REL} line {i + 1}: `{key}:` appears twice.")
            rm.section_lines[key] = i
            section = key
            cur = None
            i += 1
            continue
        if section is None:
            raise _Refused(
                f"{ROADMAP_REL} line {i + 1}: content before any "
                "`pillars:` / `milestones:` / `items:` section."
            )
        if section in ("pillars", "milestones"):
            if indent != 2:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: {section} entries indent "
                    "by two spaces."
                )
            if stripped == "-" or stripped.startswith("- "):
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: {section} are a map "
                    "(`ID: title`), not a list."
                )
            key, sep, value = stripped.partition(":")
            eid = key.strip()
            if not sep or not eid:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: a {section[:-1]} entry "
                    "is `ID: title`."
                )
            entry, nxt = _group_entry(lines, i, section[:-1], eid, value)
            if section == "pillars":
                rm.pillars.append(entry)
            else:
                rm.milestones.append(entry)
            i = nxt
            continue
        # section == "items"
        if indent == 2 and (stripped == "-" or stripped.startswith("- ")):
            cur = Item(start=i, end=i)
            rm.items.append(cur)
            rest = stripped[1:].strip()
            i = _field(lines, i, rest, cur) if rest else i + 1
            continue
        if indent == 4 and cur is not None:
            i = _field(lines, i, stripped, cur)
            continue
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: items are `- ` entries at two "
            "spaces with fields at four; anything else is outside the "
            "roadmap subset."
        )
    return rm


# ---------------------------------------------------------------------------
# validation and derived state
# ---------------------------------------------------------------------------


def _valid_date(value: str) -> bool:
    if not DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _group_extras_problems(out: list[str], kind: str, entry) -> None:
    if entry.stretch and entry.stretch.strip().lower() not in ("true", "false"):
        out.append(
            f"{kind} {entry.id}: `stretch:` is {entry.stretch!r}; "
            "true or false is expected"
        )
    if entry.by and not _valid_date(entry.by):
        out.append(
            f"{kind} {entry.id}: `by:` is {entry.by!r}; "
            "a date as YYYY-MM-DD is expected"
        )


def roadmap_problems(rm: Roadmap) -> list[str]:
    """Every way the parsed roadmap breaks the format's own rules."""
    out: list[str] = []
    if rm.mode_value and rm.mode_value not in MODES:
        out.append(
            f"`mode:` is {rm.mode_value!r}; must be one of "
            f"{', '.join(MODES)}"
        )
    for key in ("start", "deadline"):
        value = getattr(rm, key)
        if value and not _valid_date(value):
            out.append(
                f"`{key}:` is {value!r}; a date as YYYY-MM-DD is expected"
            )
    if rm.mode == "milestones" and rm.pillars:
        out.append(
            "the roadmap declares a `pillars:` section in milestone "
            "mode — pillars are the groups of pillar mode, and model "
            "v3 is one shape or the other; remove the section, or "
            "convert the roadmap to `mode: pillars`"
        )
    if rm.mode == "pillars" and rm.milestones:
        out.append(
            "the roadmap declares a `milestones:` section in pillar "
            "mode — pillar mode has no milestone layer; move each "
            "milestone's items to name their pillar with `pillar:`, "
            "or set `mode: milestones`"
        )
    seen: set[str] = set()
    for p in rm.pillars:
        if p.id in seen:
            out.append(f"pillar {p.id} is declared twice")
        seen.add(p.id)
        if not MID_RE.match(p.id):
            out.append(f"pillar {p.id}: id must be letters, digits, dashes")
        if not p.title:
            out.append(f"pillar {p.id} has no title")
        _group_extras_problems(out, "pillar", p)
    seen = set()
    for m in rm.milestones:
        if m.id in seen:
            out.append(f"milestone {m.id} is declared twice")
        seen.add(m.id)
        if not m.title:
            out.append(f"milestone {m.id} has no title")
        if m.pillar:
            out.append(
                f"milestone {m.id} carries `pillar: {m.pillar}` — the "
                "#118 layered shape was retired in roadmap model v3: "
                "a roadmap is milestone-mode or pillar-mode, never "
                "both. To keep milestones, drop the `pillar:` fields "
                "(and the `pillars:` section); to work by pillars, "
                "set `mode: pillars` and give the items `pillar:` "
                "fields directly"
            )
        _group_extras_problems(out, "milestone", m)
    seen_items: set[str] = set()
    seen_issues: dict[int, str] = {}
    for it in rm.items:
        where = f"item {it.id or '(no id)'}"
        if not it.id:
            out.append("an item has no `id:` field")
        elif not ID_RE.match(it.id):
            out.append(f"{where}: id must be a lowercase kebab id")
        elif it.id in seen_items:
            out.append(f"item {it.id} is declared twice")
        seen_items.add(it.id)
        if it.issue:
            nums: list[int] = []
            bad = False
            for part in it.issue.split(","):
                part = part.strip()
                if not part.isdigit() or int(part) < 1:
                    bad = True
                    break
                nums.append(int(part))
            if bad:
                out.append(
                    f"{where}: `issue:` is {it.issue!r}; an issue number "
                    "or comma-separated issue numbers are expected "
                    "(e.g. `issue: 119` or `issue: 119, 120`)"
                )
            else:
                for num in nums:
                    if num in seen_issues:
                        out.append(
                            f"{where}: issue #{num} is also named by item "
                            f"{seen_issues[num]}; the tie is one item per issue"
                        )
                    else:
                        seen_issues[num] = it.id
        if not it.title:
            out.append(f"{where}: `title:` is empty")
        if rm.mode == "pillars":
            if it.milestone:
                out.append(
                    f"{where} names `milestone: {it.milestone}` in "
                    "pillar mode — items join pillars here; use "
                    "`pillar:`, or convert the roadmap to milestone mode"
                )
            if it.pillar and rm.pillar_by_id(it.pillar) is None:
                out.append(f"{where}: pillar {it.pillar} is not declared")
        else:
            if it.pillar:
                out.append(
                    f"{where} names `pillar: {it.pillar}` in milestone "
                    "mode — items join milestones here; use "
                    "`milestone:`, or convert the roadmap to pillar mode"
                )
            if it.milestone and rm.milestone_by_id(it.milestone) is None:
                out.append(f"{where}: milestone {it.milestone} is not declared")
        if it.stretch and it.stretch.strip().lower() not in ("true", "false"):
            out.append(
                f"{where}: `stretch:` is {it.stretch!r}; "
                "true or false is expected"
            )
        if it.status not in STATUSES:
            out.append(
                f"{where}: `status:` is {it.fields.get('status')!r}; "
                f"must be one of {', '.join(STATUSES)}"
            )
    return out


def citation_problems(rm: Roadmap) -> list[str]:
    """The #260 citation rule, enforced by `check` (not by the
    format validation above, so the edit commands stay usable on a
    roadmap that still has items to cite): every item either cites
    the GitHub issue(s) it tracks — its state derives from the
    board — or is marked `manual:` with the reason its state is
    kept by hand. An item with neither has no source of truth for
    its state, which is how a roadmap freezes while work lands.
    Citations count by every shape the collector reads — the
    `issue:` field and "also cites" prose clauses (#268) — and a
    citation-shaped clause it cannot consume is itself a problem:
    derivation must never read part of a citation as the whole.
    The `ahead:` stated evidence (#757) is judged here too: a mark
    with no stated evidence text, and a mark on an item citing no
    issue, both leave the item's state without the source the
    mark claims to be."""
    out: list[str] = []
    for it in rm.items:
        where = f"item {it.id or '(no id)'}"
        out += prose_citation_problems(it)
        if "ahead" in it.fields and not it.ahead.strip():
            out.append(
                f"{where} is marked `ahead:` with no stated evidence "
                "— the marker must state the evidence the item's "
                "ahead state rests on"
            )
        elif it.ahead and not it.cited_issues:
            out.append(
                f"{where} is marked `ahead:` but cites no issue "
                "— the mark states a state ahead of the "
                "board's derivation over the item's cited "
                "issues, and an item citing none has no "
                "derivation to stand ahead of: cite the "
                "issue(s) it tracks (`issue:`), or mark it "
                "`manual:` if its state is kept by hand"
            )
        if "manual" in it.fields and not it.manual.strip():
            out.append(
                f"{where} is marked `manual:` with no reason — the "
                "marker must state why the item is kept by hand"
            )
        elif it.cited_issues and it.manual:
            out.append(
                f"{where} cites issue(s) and is marked `manual:` — "
                "the two state sources fight; cite the issue(s) or "
                "mark it manual, not both"
            )
        elif not it.cited_issues and not it.manual:
            out.append(
                f"{where} cites no issue and is not marked `manual:` "
                "— its state has no source of truth: name the "
                "issue(s) it tracks (`issue:`), or mark it `manual:` "
                "with the reason it is kept by hand"
            )
    return out


def milestone_state(items: list[Item]) -> str:
    """The derived state: DD's rule — a milestone's state counts done
    pieces, with started pieces (in-progress, pending-verification)
    moving it toward done but never into it. The audited step sits
    between: a milestone with items but nothing started has been
    broken down (audited); one with no items at all is still just
    planned."""
    if items and all(it.status == "done" for it in items):
        return "done"
    if any(it.status != "planned" for it in items):
        return "in-progress"
    if items:
        return "audited"
    return "planned"


def _counts(items: list[Item]) -> tuple[int, int]:
    return sum(1 for it in items if it.status == "done"), len(items)


def item_weight(it: Item) -> float:
    """One item's weight in the pace math. Every item weighs 1
    today; difficulty/work ratings (Vira's named future refinement,
    possibly carried on GitHub issues — see #119) land by changing
    this one function, nothing else."""
    return 1.0


def _group_state(rm: Roadmap, items: list[Item]) -> str:
    """A group's derived state over the items that currently count:
    before the stretch phase, a group's stretch items are set aside
    (a group with nothing else reads **stretch**); in the stretch
    phase every item counts."""
    if not rm.stretch_phase():
        counted = [it for it in items if not rm.is_stretch(it)]
        if items and not counted:
            return "stretch"
        return milestone_state(counted)
    return milestone_state(items)


def _group_counts(rm: Roadmap, items: list[Item]) -> tuple[int, int]:
    """(done, total) for one group over the items that count."""
    if rm.stretch_phase():
        return _counts(items)
    return _counts([it for it in items if not rm.is_stretch(it)])


def _fmt_weight(w: float) -> str:
    return str(int(w)) if float(w).is_integer() else f"{w:.1f}"


def pace_lines(rm: Roadmap, today: date) -> list[str]:
    """The pace read for a roadmap, as of ``today`` — always an
    estimate, and labelled one. Empty when the roadmap carries no
    dates at all. Counts the items that count (the plan, or stretch
    work in the stretch phase) by weight through ``item_weight``."""
    if not rm.start and not rm.deadline:
        return []
    counted = rm.counted_items()
    total_w = sum(item_weight(it) for it in counted)
    done_w = sum(item_weight(it) for it in counted if it.status == "done")
    open_w = total_w - done_w
    start = date.fromisoformat(rm.start) if rm.start else None
    deadline = date.fromisoformat(rm.deadline) if rm.deadline else None
    lines: list[str] = []
    if deadline is not None and start is None:
        days = (deadline - today).days
        if open_w <= 0:
            lines.append(
                f"Deadline {rm.deadline}: every counted piece is done."
            )
        elif days > 0:
            lines.append(
                f"Deadline {rm.deadline}: {days} day(s) left, "
                f"{_fmt_weight(open_w)} piece(s) still open — landing "
                f"on time takes ~{_fmt_weight(open_w / days)} piece(s) "
                "a day from here. (Estimate.)"
            )
        elif days == 0:
            lines.append(
                f"Deadline {rm.deadline} is today, with "
                f"{_fmt_weight(open_w)} piece(s) still open. (Estimate.)"
            )
        else:
            lines.append(
                f"Deadline {rm.deadline} passed {-days} day(s) ago, "
                f"with {_fmt_weight(open_w)} piece(s) still open. "
                "(Estimate.)"
            )
        return lines
    assert start is not None
    elapsed = (today - start).days
    if elapsed < 0:
        return [
            f"The period starts {rm.start}; no pace can be read yet."
        ]
    if deadline is not None and deadline <= start:
        return [
            f"The deadline ({rm.deadline}) is not after the start "
            f"({rm.start}); no pace can be read."
        ]
    if open_w <= 0:
        lines.append(
            f"Every counted piece is done ({_fmt_weight(done_w)} of "
            f"{_fmt_weight(total_w)})."
        )
    elif elapsed == 0 or done_w <= 0:
        lines.append(
            "No pace yet: nothing has completed since "
            f"{rm.start}, so no completion date can be estimated."
        )
    else:
        rate = done_w / elapsed
        # The epsilon keeps an exactly-on-rate projection (5 pieces
        # at 1/3 a day = exactly 15 days) from floating-point dust
        # rounding it up to 16.
        eta_ordinal = today.toordinal() + math.ceil(open_w / rate - 1e-9)
        eta_date = date.fromordinal(eta_ordinal).isoformat()
        if deadline is not None:
            period = (deadline - start).days
            expected = total_w * min(elapsed, period) / period
            delta = done_w - expected
            if round(delta) == 0:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    "by now — on pace"
                )
            elif delta > 0:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    f"by now — ahead by ~{_fmt_weight(round(delta))} piece(s)"
                )
            else:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    f"by now — behind by ~{_fmt_weight(round(-delta))} piece(s)"
                )
            lines.append(
                f"As of {today.isoformat()}: {_fmt_weight(done_w)} of "
                f"{_fmt_weight(total_w)} pieces done; {verdict}. At the "
                f"current rate (~{rate:.2f} pieces a day) the remaining "
                f"work lands around {eta_date}."
            )
        else:
            lines.append(
                f"As of {today.isoformat()}: {_fmt_weight(done_w)} of "
                f"{_fmt_weight(total_w)} pieces done in {elapsed} day(s) "
                f"(~{rate:.2f} pieces a day); at that rate the remaining "
                f"work lands around {eta_date}. No deadline is set, so "
                "there is no schedule to be ahead of or behind."
            )
    if deadline is not None and open_w > 0 and today > deadline:
        lines.append(
            f"The deadline ({rm.deadline}) has passed with "
            f"{_fmt_weight(open_w)} piece(s) still open."
        )
    lines.append(
        "A fussy estimation: it counts pieces, not difficulty."
    )
    return lines


def _pct(done: int, total: int) -> int:
    return int(100 * done / total + 0.5) if total else 0


def _bar(done: int, total: int) -> str:
    filled = int(10 * done / total + 0.5) if total else 0
    return "█" * filled + "░" * (10 - filled)


# ---------------------------------------------------------------------------
# rendering — the README block and ROADMAP.md, from the source alone
# ---------------------------------------------------------------------------


def _pillar_groups(rm: Roadmap) -> list[tuple[Pillar | None, list[Milestone]]]:
    """Milestones in render order, as one ungrouped group. This is
    only reached in milestone mode (pillar mode renders through its
    own paths), and a valid milestone-mode roadmap declares no
    pillars — ``roadmap_problems`` refuses the retired #118 layering
    (a ``pillars:`` section, or milestones carrying ``pillar:``) — so
    there is never a pillar to group by here."""
    return [(None, list(rm.milestones))]


def _subgroup_key(it: Item) -> str:
    return it.group or it.needs or ""


def _subgroups(items: list[Item]) -> list[tuple[str, str, list[Item]]] | None:
    """(key, label, items) groups for one milestone's open work, or
    None when the work does not split — conditional subgroups render
    only when the items actually carry more than one key. The key is
    an item's ``group:`` when set, else its ``needs:``; order is the
    no-hardware bucket (no key, or ``none``) first, then alphabetical
    (DD's convention)."""
    by_key: dict[str, list[Item]] = {}
    for it in items:
        by_key.setdefault(_subgroup_key(it), []).append(it)
    if len(by_key) <= 1:
        return None

    def rank(key: str) -> tuple[int, str]:
        return (0, key) if key in ("", "none") else (1, key.lower())

    out: list[tuple[str, str, list[Item]]] = []
    for key in sorted(by_key, key=rank):
        members = by_key[key]
        if key == "":
            label = "no special needs"
        elif any(it.group == key for it in members):
            label = key
        else:
            label = f"needs {key}"
        out.append((key, label, members))
    return out


def _stretch_clause(rm: Roadmap) -> str:
    """The in-line stretch mention for summary lines, used while the
    plan is unfinished: stretch work sits beyond it, uncounted."""
    stretch = rm.stretch_items()
    if not stretch or rm.stretch_phase():
        return ""
    noun = "item" if len(stretch) == 1 else "items"
    return f", and {len(stretch)} stretch {noun} beyond the plan"


def _pen_split(rm: Roadmap) -> tuple[int, int]:
    """(unfinished, done) holding-pen counts — the split every
    headline pen number is built from. A pen item is finished
    only when its status is done (pending-verification is built,
    not finished, exactly as in the group counts)."""
    pen = rm.pen_items()
    done = sum(1 for it in pen if it.status == "done")
    return len(pen) - done, done


def _pen_phrase(open_n: int, done_n: int, lead: str) -> str:
    """The in-line pen mention, built once for every headline
    surface: empty when the pen is empty, the plain count while
    nothing in it is done, and the split count — unfinished as
    the number, finished noted after it — once some of it is
    done (#130). ``lead`` is the surface's own connector
    (", and " in the progress line, ", " in the list and check
    headers)."""
    if not open_n and not done_n:
        return ""
    text = f"{lead}{open_n} in the holding pen"
    if done_n:
        text += f" ({done_n} done)"
    return text


def _pen_clause(rm: Roadmap) -> str:
    """The progress line's pen mention (see _pen_phrase)."""
    open_n, done_n = _pen_split(rm)
    return _pen_phrase(open_n, done_n, ", and ")


def _readme_pen_line(rm: Roadmap) -> str:
    """The README block's pen line, in the same split as the
    headline: unfinished counted, finished noted (#130). While
    no pen item is done it reads exactly as it always has."""
    open_n, done_n = _pen_split(rm)
    noun = rm.group_noun
    if done_n:
        return (
            f"- Holding pen — {open_n} open ({done_n} done), "
            f"not yet assigned to a {noun}"
        )
    return f"- Holding pen — {open_n} not yet assigned to a {noun}"


def _progress_line(rm: Roadmap) -> str:
    done, total = _counts(rm.counted_items())
    line = f"**{done} of {total} pieces done ({_pct(done, total)}%)"
    line += _pen_clause(rm)
    line += _stretch_clause(rm)
    line += ".**"
    if rm.stretch_items() and rm.stretch_phase():
        line += " The plan is complete — the roadmap is in its stretch phase."
    return line


def badge_text(rm: Roadmap) -> str:
    """The shields.io endpoint JSON for the roadmap badge — the same
    derived counts as every other surface, holding pen excluded and
    stretch excluded until the stretch phase."""
    done, total = _counts(rm.counted_items())
    pct = _pct(done, total)
    if pct >= 100:
        color = "brightgreen"
    elif pct >= 80:
        color = "yellowgreen"
    elif pct >= 50:
        color = "orange"
    else:
        color = "red"
    badge = {
        "schemaVersion": 1,
        "label": "roadmap",
        "message": f"{done} of {total} done · {pct}%",
        "color": color,
    }
    return json.dumps(badge, indent=2, ensure_ascii=False) + "\n"


def readme_block(rm: Roadmap) -> str:
    """The block content between the README markers (markers excluded)."""
    done, total = _counts(rm.counted_items())
    lines = [_progress_line(rm), "", f"{_bar(done, total)} {_pct(done, total)}%", ""]
    if rm.mode == "pillars":
        for p in rm.pillars:
            items = rm.items_of_group(p.id)
            d, t = _group_counts(rm, items)
            state = STATE_LABELS[_group_state(rm, items)]
            lines.append(f"- {p.id} — {p.title}: {d} of {t} done ({state})")
        pen = rm.pen_items()
        if pen:
            lines.append(_readme_pen_line(rm))
        if rm.pillars or pen:
            lines.append("")
        lines.append(f"Full roadmap: [ROADMAP.md]({DOC_REL})")
        return "\n".join(lines)
    for pillar, milestones in _pillar_groups(rm):
        if pillar is not None:
            lines.append(f"- {pillar.id} — {pillar.title}")
        for m in milestones:
            items = rm.items_of(m.id)
            d, t = _group_counts(rm, items)
            state = STATE_LABELS[_group_state(rm, items)]
            indent = "  - " if pillar is not None else "- "
            lines.append(f"{indent}{m.id} — {m.title}: {d} of {t} done ({state})")
    pen = rm.pen_items()
    if pen:
        lines.append(_readme_pen_line(rm))
    if rm.milestones or pen:
        lines.append("")
    lines.append(f"Full roadmap: [ROADMAP.md]({DOC_REL})")
    return "\n".join(lines)


def _item_line(it: Item) -> str:
    """One open item's what-remains text, without its list marker."""
    out = f"**{it.title}**"
    if it.needs:
        out += f" — needs {it.needs}"
    meta = f"`{it.id}`"
    if it.issue:
        meta += f", #{it.issue}"
    if it.status == "in-progress":
        meta += ", in progress"
    elif it.status == "pending-verification":
        meta += ", pending verification"
    out += f" ({meta})"
    out += f": {it.want}" if it.want else "."
    return out


def _remains_line(n: int, it: Item) -> str:
    return f"{n}. {_item_line(it)}"


def _done_line(it: Item) -> str:
    out = f"- **{it.title}** (`{it.id}`)"
    out += f": {it.want}" if it.want else "."
    return out


def _by_suffix(entry) -> str:
    return f" (by {entry.by})" if entry.by else ""


def _doc_front(rm: Roadmap, today: date) -> list[str]:
    """ROADMAP.md through the Progress and Pace sections: the
    progress line and bar, the still-open / stretch / holding-pen
    lines, and — when the roadmap carries dates — the pace read.
    The pace section is a dated snapshot (see ``_without_pace``)."""
    counted = rm.counted_items()
    pen = rm.pen_items()
    done, total = _counts(counted)
    open_items = [it for it in counted if it.status != "done"]
    lines = [
        "# Roadmap",
        "",
        f"Generated by `gameright doc roadmap render` from `{ROADMAP_REL}`. "
        "Do not edit by hand; the landing regeneration refreshes it, and "
        "`gameright doc roadmap check` names it when it is behind the source.",
        "",
        "## Progress",
        "",
        _progress_line(rm),
        "",
        f"{_bar(done, total)} {_pct(done, total)}%",
        "",
    ]
    if total:
        ip = sum(1 for it in counted if it.status == "in-progress")
        pv = sum(1 for it in counted if it.status == "pending-verification")
        pl = sum(1 for it in counted if it.status == "planned")
        lines.append(
            f"- Still open: {len(open_items)} ({ip} in progress, "
            f"{pv} pending verification, {pl} planned)."
        )
    else:
        lines.append("- No items yet.")
    stretch = rm.stretch_items()
    if stretch:
        if rm.stretch_phase():
            lines.append(
                "- Stretch phase: the plan is complete, so stretch "
                "items are counted in the progress above."
            )
        else:
            sd = sum(1 for it in stretch if it.status == "done")
            lines.append(
                f"- Stretch: {len(stretch)} beyond the plan ({sd} done) "
                "— not counted in the progress above."
            )
    if pen:
        open_n, done_n = _pen_split(rm)
        if done_n:
            lines.append(
                f"- Holding pen: {open_n} open ({done_n} done), not "
                f"yet assigned to a {rm.group_noun} (not counted in "
                "the progress above)."
            )
        else:
            lines.append(
                f"- Holding pen: {len(pen)} not yet assigned to a "
                f"{rm.group_noun} (not counted in the progress above)."
            )
    pace = pace_lines(rm, today)
    if pace:
        lines += ["", "## Pace (estimate)", ""] + pace
    return lines


def _stretch_section(rm: Roadmap) -> list[str]:
    """The separate stretch listing for ROADMAP.md, present only
    while the plan is unfinished (in the stretch phase the items
    flow through the ordinary sections — they count by then)."""
    stretch = rm.stretch_items()
    if not stretch or rm.stretch_phase():
        return []
    lines = [
        f"## Stretch ({len(stretch)})",
        "",
        "Stretch work beyond the plan. It counts in no total until "
        "every non-stretch item is done; then the roadmap enters "
        "its stretch phase and stretch work joins the counts.",
        "",
    ]
    for it in stretch:
        if it.status != "done":
            lines.append(f"- {_item_line(it)}")
    for it in stretch:
        if it.status == "done":
            lines.append(_done_line(it))
    lines.append("")
    return lines


def _pen_section(rm: Roadmap, n: int) -> tuple[list[str], int]:
    """The holding-pen section; returns (lines, next remains number)."""
    pen = rm.pen_items()
    if not pen:
        return [], n
    noun = rm.group_noun
    lines = [f"## Holding pen ({len(pen)})", ""]
    lines.append(
        f"Work that has come up but is not assigned to a {noun} yet. "
        f"It counts in no {noun}'s progress."
    )
    lines.append("")
    for it in pen:
        if it.status != "done":
            n += 1
            lines.append(_remains_line(n, it))
    for it in pen:
        if it.status == "done":
            lines.append(_done_line(it))
    lines.append("")
    return lines, n


def _doc_table(rm: Roadmap, noun: str, rows: list) -> list[str]:
    """The group table: one row per (group, its items) — the row
    shape is the same in both modes; only the group noun in the
    header differs."""
    lines = ["", f"| {noun} | Brings | State | Progress |", "|---|---|---|---|"]
    for group, items in rows:
        d, t = _group_counts(rm, items)
        state = STATE_LABELS[_group_state(rm, items)]
        progress = f"{_bar(d, t)} {d} of {t} done" if t else "—"
        lines.append(
            f"| {group.id} | {group.title}{_by_suffix(group)} | {state} | {progress} |"
        )
    return lines


def _remains_block(lines: list[str], n: int, heading: str, mine: list) -> int:
    """One group's what-remains block: its heading, its items
    numbered on from ``n`` (split into subgroups when the work
    splits), and a trailing blank. Returns the next number."""
    lines += [heading, ""]
    groups = _subgroups(mine)
    if groups is None:
        for it in mine:
            n += 1
            lines.append(_remains_line(n, it))
    else:
        for _key, label, members in groups:
            lines.append(f"**{label}**")
            lines.append("")
            for it in members:
                n += 1
                lines.append(_remains_line(n, it))
            lines.append("")
    lines.append("")
    return n


def _roadmap_doc_body(
    rm: Roadmap, today: date, noun: str, rows: list, remains: list, completed: list
) -> str:
    """The ROADMAP.md skeleton both modes share: the front matter,
    the group table, the what-remains sections, the stretch
    section, the holding pen, and the completed sections.

    ``rows`` is the table's (group, its items) pairs; ``remains``
    and ``completed`` are (super-heading or None, [(heading,
    items)]) sections in render order — a mode with a grouping
    level above its groups (milestone mode's retired pillar
    layering) passes its super-headings there, a flat mode passes
    one None section."""
    counted = rm.counted_items()
    open_items = [it for it in counted if it.status != "done"]
    lines = _doc_front(rm, today)
    lines += _doc_table(rm, noun, rows)
    lines += ["", f"## What remains ({len(open_items)})", ""]
    if not open_items:
        lines.append(
            "(nothing — every piece is done)" if counted else "(no items yet)"
        )
    n = 0
    for sup, blocks in remains:
        if sup is not None:
            lines += [sup, ""]
        for heading, mine in blocks:
            n = _remains_block(lines, n, heading, mine)
    lines += _stretch_section(rm)
    pen_lines, n = _pen_section(rm, n)
    lines += pen_lines
    done_items = [it for it in counted if it.status == "done"]
    lines += [f"## Completed ({len(done_items)})", ""]
    if not done_items:
        lines.append("(nothing completed yet)")
    for sup, blocks in completed:
        if sup is not None:
            lines += [sup, ""]
        for heading, mine in blocks:
            lines += [heading, ""]
            lines += [_done_line(it) for it in mine]
            lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def roadmap_doc(rm: Roadmap, today: date | None = None) -> str:
    """The full generated ROADMAP.md text (LF, one trailing newline).

    ``today`` dates the pace read; it defaults to the real today,
    and tests pass a fixed date so the read is pinned."""
    if today is None:
        today = date.today()
    if rm.mode == "pillars":
        return _roadmap_doc_pillars(rm, today)
    # Milestone mode only (pillar mode returned above): a valid
    # roadmap here declares no pillars — ``roadmap_problems``
    # refuses the retired #118 layering — so the table is the
    # four-column milestone table, with no pillar column to fill.
    counted = rm.counted_items()
    rows = [
        (m, rm.items_of(m.id))
        for _pillar, milestones in _pillar_groups(rm)
        for m in milestones
    ]
    remains: list = []
    completed: list = []
    for pillar, milestones in _pillar_groups(rm):
        sup = None
        if pillar is not None and any(
            rm.items_of(m.id) and any(it.status != "done" for it in rm.items_of(m.id))
            for m in milestones
        ):
            sup = f"### {pillar.id} — {pillar.title}"
        blocks = []
        for m in milestones:
            mine = [
                it for it in rm.items_of(m.id)
                if it.status != "done" and it in counted
            ]
            if mine:
                heading = (
                    f"#### {m.id} ({len(mine)})"
                    if pillar is not None
                    else f"### {m.id} ({len(mine)})"
                )
                blocks.append((heading, mine))
        remains.append((sup, blocks))
        sup = None
        if pillar is not None and any(
            any(it.status == "done" for it in rm.items_of(m.id)) for m in milestones
        ):
            sup = f"### {pillar.id} — {pillar.title}"
        blocks = []
        for m in milestones:
            mine = [
                it for it in rm.items_of(m.id)
                if it.status == "done" and it in counted
            ]
            if mine:
                heading = (
                    f"#### {m.id} ({len(mine)})"
                    if pillar is not None
                    else f"### {m.id} ({len(mine)})"
                )
                blocks.append((heading, mine))
        completed.append((sup, blocks))
    return _roadmap_doc_body(rm, today, "Milestone", rows, remains, completed)


def _roadmap_doc_pillars(rm: Roadmap, today: date) -> str:
    """ROADMAP.md for a pillar-mode roadmap: the pillars are the
    groups, and the layout mirrors the milestone-mode document."""
    counted = rm.counted_items()
    rows = [(p, rm.items_of_group(p.id)) for p in rm.pillars]
    remains_blocks = []
    completed_blocks = []
    for p in rm.pillars:
        mine = [
            it for it in rm.items_of_group(p.id)
            if it.status != "done" and it in counted
        ]
        if mine:
            remains_blocks.append((f"### {p.id} — {p.title} ({len(mine)})", mine))
        mine = [
            it for it in rm.items_of_group(p.id)
            if it.status == "done" and it in counted
        ]
        if mine:
            completed_blocks.append((f"### {p.id} — {p.title} ({len(mine)})", mine))
    return _roadmap_doc_body(
        rm, today, "Pillar", rows, [(None, remains_blocks)], [(None, completed_blocks)]
    )


def _without_pace(text: str) -> str:
    """A ROADMAP.md text with its pace section removed. The pace
    read is a dated snapshot: it changes as days pass without the
    source changing, so render/check compare the document with the
    section normalised out (the section's presence must still
    match — see ``_has_pace``)."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("## Pace"):
            i += 1
            while i < len(lines) and not (
                lines[i].startswith("## ") or lines[i].startswith("|")
            ):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def _has_pace(text: str) -> bool:
    return any(line.startswith("## Pace") for line in text.split("\n"))


def _doc_current(before: str, fresh: str) -> bool:
    """Whether a stored ROADMAP.md counts as current against a
    fresh render: identical, or identical once the dated pace
    snapshots are normalised out (and both carry one, or neither)."""
    if before == fresh:
        return True
    return _has_pace(before) == _has_pace(fresh) and (
        _without_pace(before) == _without_pace(fresh)
    )


def _readme_span(text: str) -> tuple[int, int] | None:
    """(start, end) of the BEGIN..END span in README text, or None."""
    i, j = text.find(BEGIN), text.find(END)
    if i < 0 or j < i:
        return None
    return i, j + len(END)


# ---------------------------------------------------------------------------
# in-place edits of the source
# ---------------------------------------------------------------------------


def _plain_safe(value: str) -> bool:
    if not value or value != value.strip():
        return False
    if any(c in value for c in '"\\') or ": " in value or " #" in value:
        return False
    if value[0] in "!&*?|>%@`\"'#,[]{}:":
        return False
    if value.startswith("- ") or value.endswith(":"):
        return False
    if value.lower() in ("true", "false", "null", "~", "yes", "no", "on", "off"):
        return False
    return True


def _scalar_text(value: str) -> str:
    if _plain_safe(value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _field_lines(key: str, value: str, *, dash: bool) -> list[str]:
    first = "  - " if dash else "    "
    if key == "stretch":
        # Only `true` is ever stored (absence is false); it is
        # written literally, not through the quoting scalar writer.
        return [first + "stretch: true"]
    if key in ("want", "manual", "ahead"):
        wrapped = textwrap.wrap(
            " ".join(value.split()), width=72,
            break_long_words=False, break_on_hyphens=False,
        ) or [""]
        return [first + f"{key}: >-"] + ["      " + w for w in wrapped]
    return [first + f"{key}: {_scalar_text(value)}"]


def _shift_spans(spans: dict, after: int, delta: int) -> None:
    """Shift the spans in one entry's span map that sit past
    ``after`` by ``delta`` — an edit's sibling fields, once the
    edit's own span has been recorded."""
    if not delta:
        return
    for key, (a, b) in list(spans.items()):
        if a > after:
            spans[key] = (a + delta, b + delta)


def _shift_positions(rm: Roadmap, after: int, delta: int, target) -> None:
    """Shift every line position ``rm`` records past ``after`` by
    ``delta`` — the bookkeeping that lets one parse serve a whole
    edit command (#312): an edit splices the working lines in
    place, and the positions the parse recorded for everything
    below the splice would otherwise point at the wrong lines.
    The edit's own target is skipped — its helper has already
    recorded its new spans — and only positions move: the model's
    field values stay the loaded snapshot, exactly as the
    re-parse-per-change loop they replace left them."""
    if not delta:
        return

    def mv(pos: int) -> int:
        return pos + delta if pos > after else pos

    for it in rm.items:
        if it is target:
            continue
        it.start, it.end = mv(it.start), mv(it.end)
        it.spans = {key: (mv(a), mv(b)) for key, (a, b) in it.spans.items()}
    for entry in rm.pillars + rm.milestones:
        if entry is target:
            continue
        entry.start, entry.end = mv(entry.start), mv(entry.end)
        entry.field_spans = {
            key: (mv(a), mv(b)) for key, (a, b) in entry.field_spans.items()
        }
    rm.section_lines = {key: mv(v) for key, v in rm.section_lines.items()}
    rm.top_lines = {key: mv(v) for key, v in rm.top_lines.items()}


def _set_field(lines: list[str], item: Item, key: str, value: str | None):
    """Set (or, with value None, remove) one field of ``item`` in place.

    Returns (changed, splice): ``splice`` is (after, delta) —
    every line position past ``after`` moved by ``delta`` — or
    None when nothing moved. The item's own spans and end are
    updated here; the caller shifts the rest of the model with
    _shift_positions, so one parse serves the whole command
    (#312)."""
    if key in item.spans:
        start, end = item.spans[key]
        if value is None:
            if start == item.start:
                raise _Refused(
                    f"item {item.id}: `{key}:` sits on the item's `- ` line; "
                    "move it onto its own line by hand before clearing it."
                )
            del lines[start:end + 1]
            delta = -(end - start + 1)
            _shift_spans(item.spans, end, delta)
            del item.spans[key]
            item.end += delta
            return True, (end, delta)
        new = _field_lines(key, value, dash=start == item.start)
        if lines[start:end + 1] == new:
            return False, None
        lines[start:end + 1] = new
        delta = len(new) - (end - start + 1)
        _shift_spans(item.spans, end, delta)
        item.spans[key] = (start, start + len(new) - 1)
        item.end += delta
        return True, (end, delta)
    if value is None:
        return False, None
    insert_at = item.end + 1
    for later in ITEM_KEYS[ITEM_KEYS.index(key) + 1:]:
        if later in item.spans:
            at = item.spans[later][0]
            insert_at = at if at != item.start else item.start + 1
            break
    new = _field_lines(key, value, dash=False)
    lines[insert_at:insert_at] = new
    _shift_spans(item.spans, insert_at - 1, len(new))
    item.spans[key] = (insert_at, insert_at + len(new) - 1)
    item.end += len(new)
    return True, (insert_at - 1, len(new))


def _insert_at(rm: Roadmap, entries: list, section: str) -> int | None:
    """The line a section's new entry goes at: just past the
    section's last entry, else just past its header line, else
    None (the section does not exist yet)."""
    if entries:
        return entries[-1].end + 1
    if section in rm.section_lines:
        return rm.section_lines[section] + 1
    return None


def _set_group_field(
    lines: list[str], entry, kind: str, key: str, value: str | None
):
    """Set (or, with value None, clear) one nested field of a group
    entry, in place. A nested entry's field lines are rewritten or
    removed; a missing field is inserted in canonical field order;
    a scalar entry converts to the nested shape, its title carried
    over verbatim.

    Returns (changed, splice) on the same terms as _set_field:
    the entry's own spans and end are updated here — including
    `nested` and the field-span map when a scalar entry converts —
    and the caller shifts the rest of the model (#312)."""
    text = "true" if key == "stretch" else _scalar_text(value or "")
    if key in entry.field_spans:
        start, end = entry.field_spans[key]
        if value is None:
            del lines[start:end + 1]
            delta = -(end - start + 1)
            _shift_spans(entry.field_spans, end, delta)
            del entry.field_spans[key]
            entry.end += delta
            return True, (end, delta)
        new = [f"    {key}: {text}"]
        if lines[start:end + 1] == new:
            return False, None
        lines[start:end + 1] = new
        delta = 1 - (end - start + 1)
        _shift_spans(entry.field_spans, end, delta)
        entry.field_spans[key] = (start, start)
        entry.end += delta
        return True, (end, delta)
    if value is None:
        return False, None
    if entry.nested:
        keys = GROUP_KEYS[kind]
        at = entry.end + 1
        for later in keys[keys.index(key) + 1:]:
            if later in entry.field_spans:
                at = entry.field_spans[later][0]
                break
        lines[at:at] = [f"    {key}: {text}"]
        _shift_spans(entry.field_spans, at - 1, 1)
        entry.field_spans[key] = (at, at)
        entry.end += 1
        return True, (at - 1, 1)
    block = [
        f"  {entry.id}:",
        f"    title: {_scalar_text(entry.title)}",
        f"    {key}: {text}",
    ]
    start, end = entry.start, entry.end
    lines[start:end + 1] = block
    delta = len(block) - (end - start + 1)
    entry.field_spans = {
        "title": (start + 1, start + 1), key: (start + 2, start + 2)
    }
    entry.end = start + len(block) - 1
    entry.nested = True
    return True, (end, delta)


def _group_block(eid: str, title: str, extras: dict[str, str]) -> list[str]:
    """A new group entry: the scalar line, or the nested block when
    the group carries extras (`stretch:` / `by:`)."""
    if not extras:
        return [f"  {eid}: {_scalar_text(title)}"]
    block = [f"  {eid}:", f"    title: {_scalar_text(title)}"]
    for key in ("stretch", "by"):
        if key in extras:
            text = "true" if key == "stretch" else _scalar_text(extras[key])
            block.append(f"    {key}: {text}")
    return block


def _stretch_opt(raw: object) -> str | None:
    """A --stretch value, canonical: None when not given, "true" to
    set the field, "" to clear it (only `true` is ever stored)."""
    if raw is None:
        return None
    value = str(raw)
    if value == "":
        return ""
    if value.strip().lower() == "true":
        return "true"
    if value.strip().lower() == "false":
        return ""
    raise _Refused(f"--stretch is {value!r}; true or false is expected.")


def _by_opt(raw: object) -> str | None:
    """A --by value, canonical: None when not given, "" to clear."""
    if raw is None:
        return None
    value = str(raw)
    if value == "":
        return ""
    if not _valid_date(value):
        raise _Refused(
            f"--by is {value!r}; a date as YYYY-MM-DD is expected."
        )
    return value


def _append_section(lines: list[str], header: str, block: list[str]) -> None:
    if lines and lines[-1] != "":
        lines.append("")
    lines += [header] + block


def _item_block(
    iid: str, title: str, mid: str, pid: str, issue: str, needs: str,
    group: str, stretch: str, want: str, manual: str = "",
    ahead: str = "",
) -> list[str]:
    block = [
        f"  - id: {_scalar_text(iid)}",
        f"    title: {_scalar_text(title)}",
    ]
    if mid:
        block.append(f"    milestone: {_scalar_text(mid)}")
    if pid:
        block.append(f"    pillar: {_scalar_text(pid)}")
    if issue:
        block.append(f"    issue: {_scalar_text(issue)}")
    if manual:
        block += _field_lines("manual", manual, dash=False)
    if ahead:
        block += _field_lines("ahead", ahead, dash=False)
    block.append("    status: planned")
    if needs:
        block.append(f"    needs: {_scalar_text(needs)}")
    if group:
        block.append(f"    group: {_scalar_text(group)}")
    if stretch:
        block.append("    stretch: true")
    if want:
        block += _field_lines("want", want, dash=False)
    return block


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------


def _load(root: Path) -> tuple[Path, docio.TextFile, Roadmap]:
    path = tree_path(root, ROADMAP_REL)
    try:
        before = docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(
            f"{ROADMAP_REL} is not readable UTF-8 text; refusing to act on it."
        ) from None
    return path, before, parse_roadmap(before.text)


def _problems_found(problems: list[str], rm: Roadmap) -> Found:
    lines = [f"{len(problems)} roadmap problem(s):"] + [f"- {p}" for p in problems]
    return _fail(lines, milestones=len(rm.milestones), items=len(rm.items),
                 problems=len(problems))


def _require_valid(rm: Roadmap) -> None:
    problems = roadmap_problems(rm)
    if problems:
        raise _Refused(
            "the roadmap has problems; refusing to edit it until they are "
            "fixed (`gameright doc roadmap check` lists them): "
            + "; ".join(problems)
        )


# ---------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------


def _do_init(root: Path, opts: dict) -> Found:
    mode = str(opts.get("mode") or "milestones")
    if mode not in MODES:
        raise _Refused(f"--mode is {mode!r}; one of {', '.join(MODES)} is expected.")
    path = tree_path(root, ROADMAP_REL)
    if path.exists():
        raise _Refused(f"{ROADMAP_REL} already exists under {root}; refusing to overwrite it.")
    docio.write_text(path, PILLAR_SCAFFOLD if mode == "pillars" else SCAFFOLD)
    noun = "pillars" if mode == "pillars" else "milestones"
    return _pass(
        [f"wrote {ROADMAP_REL} (empty {mode} scaffold; add {noun} and items next)"],
        changed=1,
    )


def _group_insert(lines: list[str], rm: Roadmap, kind: str, block: list[str]) -> None:
    entries = rm.pillars if kind == "pillar" else rm.milestones
    at = _insert_at(rm, entries, f"{kind}s")
    if at is not None:
        lines[at:at] = block
    elif "items" in rm.section_lines:
        at = rm.section_lines["items"]
        lines[at:at] = [f"{kind}s:"] + block + [""]
    else:
        _append_section(lines, f"{kind}s:", block)


def _do_group(root: Path, opts: dict, kind: str) -> Found:
    """The `pillar` / `milestone` actions: create the group, or —
    with no --title on an existing group — set its `stretch:` /
    `by:` extras."""
    gid = str(opts.get("id") or "")
    title = str(opts.get("title") or "")
    if not MID_RE.match(gid):
        raise _Refused(
            f"{gid or '(no id)'} must be a {kind} id (letters, digits, dashes)."
        )
    if kind == "milestone" and opts.get("pillar") is not None:
        raise _Refused(
            "milestones no longer join pillars: that was the #118 "
            "layered shape, retired in roadmap model v3 — a roadmap "
            "is milestone-mode or pillar-mode. In pillar mode the "
            "items name their pillar directly (`add --pillar`)."
        )
    stretch = _stretch_opt(opts.get("stretch"))
    by = _by_opt(opts.get("by"))
    path, before, rm = _load(root)
    _require_valid(rm)
    want_mode = "pillars" if kind == "pillar" else "milestones"
    if rm.mode != want_mode:
        raise _Refused(
            f"this roadmap is in {rm.mode} mode, which has no "
            f"{kind}s — its groups are {rm.group_noun}s. To convert, "
            f"change `mode:` in {ROADMAP_REL} and regroup the items "
            "by hand."
        )
    existing = rm.group_by_id(gid)
    if existing is not None:
        if title:
            raise _Refused(f"{kind} {gid} already exists.")
        updates = [
            (key, val)
            for key, val in (("stretch", stretch), ("by", by))
            if val is not None
        ]
        if not updates:
            raise _Refused(f"{kind} {gid} already exists.")
        lines = before.text.split("\n")
        changed: list[str] = []
        for key, val in updates:
            did, splice = _set_group_field(
                lines, existing, kind, key, val or None
            )
            if splice is not None:
                _shift_positions(rm, splice[0], splice[1], existing)
            if did:
                changed.append(key if val else f"{key} (cleared)")
        if changed:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
        note = ", ".join(changed) or "no change"
        return _pass(
            [f"{ROADMAP_REL}: {kind} {gid}: {note}"], id=gid, changed=len(changed)
        )
    if not title:
        raise _Refused(f"{kind} needs --title.")
    extras: dict[str, str] = {}
    if stretch:
        extras["stretch"] = stretch
    if by:
        extras["by"] = by
    lines = before.text.split("\n")
    _group_insert(lines, rm, kind, _group_block(gid, title, extras))
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    return _pass([f"{ROADMAP_REL}: {kind} {gid} added"], id=gid, changed=1)


def _issue_value(raw: str) -> str:
    """A --issue value, canonical: one issue number or a
    comma-separated list of them, each >= 1, none repeated."""
    nums: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if not part.isdigit() or int(part) < 1:
            raise _Refused(
                f"--issue is {raw!r}; an issue number or comma-separated "
                "issue numbers are expected (e.g. --issue 119 or "
                "--issue 119,120)."
            )
        if int(part) in nums:
            raise _Refused(f"--issue is {raw!r}; issue #{int(part)} repeats.")
        nums.append(int(part))
    return ", ".join(str(n) for n in nums)


def _do_add(root: Path, opts: dict) -> Found:
    iid = str(opts.get("id") or "")
    title = str(opts.get("title") or "")
    mid = str(opts.get("milestone") or "")
    pid = str(opts.get("pillar") or "")
    issue = str(opts.get("issue") or "")
    manual = str(opts.get("manual") or "")
    ahead = str(opts.get("ahead") or "")
    needs = str(opts.get("needs") or "")
    group = str(opts.get("group") or "")
    want = str(opts.get("want") or "")
    stretch = _stretch_opt(opts.get("stretch")) or ""
    if not ID_RE.match(iid):
        raise _Refused(f"{iid or '(no id)'} must be a new lowercase kebab id (letters, digits, dashes).")
    if not title:
        raise _Refused("add needs --title.")
    if issue:
        issue = _issue_value(issue)
    path, before, rm = _load(root)
    _require_valid(rm)
    if rm.item_by_id(iid) is not None:
        raise _Refused(f"item {iid} already exists; pick a new id or set it.")
    if rm.mode == "pillars":
        if mid:
            raise _Refused(
                "this roadmap is in pillar mode, which has no "
                "milestones; name the item's pillar with --pillar."
            )
        if pid and rm.pillar_by_id(pid) is None:
            known = ", ".join(p.id for p in rm.pillars) or "none"
            raise _Refused(f"pillar {pid} is not declared; pillars: {known}.")
        gid, gfield = pid, "pillar"
    else:
        if pid:
            raise _Refused(
                "this roadmap is in milestone mode; items join "
                "milestones — name the item's milestone with "
                "--milestone (pillars are the groups of pillar mode)."
            )
        if mid and rm.milestone_by_id(mid) is None:
            known = ", ".join(m.id for m in rm.milestones) or "none"
            raise _Refused(f"milestone {mid} is not declared; milestones: {known}.")
        gid, gfield = mid, "milestone"
    if issue:
        wanted = {int(p) for p in issue.split(", ")}
        if any(wanted & set(it.issues) for it in rm.items):
            raise _Refused(
                f"issue #{issue} is already named by another item; "
                "the tie is one item per issue."
            )
    lines = before.text.split("\n")
    block = _item_block(
        iid, title, mid if rm.mode == "milestones" else "",
        pid if rm.mode == "pillars" else "", issue, needs, group,
        stretch, want, manual=manual, ahead=ahead,
    )
    at = _insert_at(rm, rm.items, "items")
    if at is None:
        _append_section(lines, "items:", block)
    else:
        lines[at:at] = block
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    if gid:
        return _pass([f"{ROADMAP_REL}: item {iid} added to {gid} (planned)"], id=iid, changed=1)
    return _pass(
        [
            f"{ROADMAP_REL}: item {iid} added to the holding pen (planned) — "
            f"no {gfield} yet; assign one with "
            f"`gameright doc roadmap set --id {iid} --{gfield} <id>`."
        ],
        id=iid, changed=1,
    )


def _do_set(root: Path, opts: dict) -> Found:
    iid = str(opts.get("id") or "")
    path, before, rm = _load(root)
    _require_valid(rm)
    item = rm.item_by_id(iid)
    if item is None:
        known = ", ".join(it.id for it in rm.items) or "none"
        raise _Refused(f"no item {iid or '(none named)'}; items: {known}.")
    changes: list[tuple[str, str | None]] = []
    for key in (
        "status", "milestone", "pillar", "issue", "manual", "ahead",
        "title", "needs", "group", "stretch", "want",
    ):
        val = opts.get(key)
        if val is None:
            continue
        if key == "stretch":
            canon = _stretch_opt(val)
            changes.append((key, canon or None))
            continue
        val = str(val)
        if key == "status" and val not in STATUSES:
            raise _Refused(f"--status must be one of {', '.join(STATUSES)}.")
        if key == "issue" and val == "":
            changes.append((key, None))
            continue
        if key == "issue":
            val = _issue_value(val)
            wanted = {int(p) for p in val.split(", ")}
            holder = next(
                (it for it in rm.items
                 if it.id != iid and wanted & set(it.issues)),
                None,
            )
            if holder is not None:
                raise _Refused(
                    f"issue #{val} is already named by item {holder.id}; "
                    "the tie is one item per issue."
                )
            changes.append((key, val))
            continue
        if key in ("milestone", "pillar"):
            if rm.mode == "pillars" and key == "milestone":
                raise _Refused(
                    "this roadmap is in pillar mode, which has no "
                    "milestones; move the item with --pillar."
                )
            if rm.mode == "milestones" and key == "pillar":
                raise _Refused(
                    "this roadmap is in milestone mode; move the item "
                    "with --milestone (pillars are the groups of "
                    "pillar mode)."
                )
            if val == "":
                # An empty group flag deliberately moves the item
                # into the holding pen.
                changes.append((key, None))
                continue
            lookup = rm.pillar_by_id if key == "pillar" else rm.milestone_by_id
            if lookup(val) is None:
                known = ", ".join(g.id for g in rm.groups()) or "none"
                raise _Refused(f"{key} {val} is not declared; {key}s: {known}.")
            changes.append((key, val))
            continue
        if key == "title" and not val.strip():
            raise _Refused("--title cannot be empty.")
        if key in ("needs", "group", "want", "manual", "ahead") and val == "":
            changes.append((key, None))
        else:
            changes.append((key, val))
    if not changes:
        raise _Refused(
            "set needs --status, --milestone, --pillar, --issue, "
            "--manual, --ahead, --title, --needs, --group, "
            "--stretch, or --want."
        )
    lines = before.text.split("\n")
    changed: list[str] = []
    for key, val in changes:
        did, splice = _set_field(lines, item, key, val)
        if splice is not None:
            _shift_positions(rm, splice[0], splice[1], item)
        if did:
            changed.append(key if val is not None else f"{key} (cleared)")
    if changed:
        docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    note = ", ".join(changed) or "no change"
    return _pass([f"{ROADMAP_REL}: item {iid}: {note}"], id=iid,
                 changed=len(changed))


def _issue_suffix(it: Item) -> str:
    return f" — #{it.issue}" if it.issue else ""


def _status_word(d: Derivation, it: Item) -> str:
    """The state word a generation surface prints for an item:
    the label layer's triage state when the item was derived
    live with labels (#465 — a gated item reads gated), else
    the item's progress status. Counts and percentages never
    read this word; they stand on the progress state alone."""
    lab = d.labels.get(it.id)
    if lab is not None:
        return lab.triage_state
    return it.status


def _do_list(root: Path, d: Derivation, today: date) -> Found:
    # `deriv` because the group-summary loop below binds `d` to a
    # done-count; the label layer reads the derivation throughout.
    deriv = d
    rm = d.rm
    counted = rm.counted_items()
    done, total = _counts(counted)
    pen = rm.pen_items()
    pen_open, pen_done = _pen_split(rm)
    groups = rm.groups()
    header = (
        f"# roadmap under {root} ({len(groups)} {rm.group_noun}s, "
        f"{total} items, {done} done"
    )
    if pen:
        header += _pen_phrase(pen_open, pen_done, ", ")
    stretch = rm.stretch_items()
    if stretch and not rm.stretch_phase():
        header += f", {len(stretch)} stretch beyond the plan"
    elif stretch:
        header += ", stretch phase"
    lines = [header + ")"]
    for g in groups:
        items = rm.items_of_group(g.id)
        d, t = _group_counts(rm, items)
        state = STATE_LABELS[_group_state(rm, items)]
        lines.append(
            f"{g.id} — {g.title}: {d} of {t} done ({state}){_by_suffix(g)}"
        )
        open_items = [
            it for it in items if it.status != "done" and it in counted
        ]
        subgroups = _subgroups(open_items)
        if subgroups is None:
            for it in open_items:
                lines.append(
                    f"  open: {it.id} — {it.title} "
                    f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                )
        else:
            for _key, label, members in subgroups:
                lines.append(f"  {label}:")
                for it in members:
                    lines.append(
                        f"    open: {it.id} — {it.title} "
                        f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                    )
    if pen:
        lines.append("Holding pen")
        for it in pen:
            tag = "done" if it.status == "done" else "open"
            lines.append(
                f"  {tag}: {it.id} — {it.title} "
                f"({_status_word(deriv, it)}){_issue_suffix(it)}"
            )
    if stretch and not rm.stretch_phase():
        lines.append("Stretch — beyond the plan")
        for it in stretch:
            tag = "done" if it.status == "done" else "open"
            lines.append(
                f"  {tag}: {it.id} — {it.title} "
                f"({_status_word(deriv, it)}){_issue_suffix(it)}"
            )
    pace = pace_lines(rm, today)
    if pace:
        lines.append("Pace (estimate)")
        lines += [f"  {ln}" for ln in pace]
    return _pass(
        lines, milestones=len(rm.milestones), pillars=len(rm.pillars),
        items=total, done=done, pen=pen_open, pen_done=pen_done,
    )


def _triage_key(d: Derivation, it: Item, family: str) -> str | None:
    """An item's grouping key under one triage axis: its
    triage state for `state`, its derived row slug for `row`,
    its derived door for `door` (the door its own evidence
    derives; failing that, the first door the declared join
    gives its row — the door its batch reads), its agreed
    label for an agreement family (`desk`) — None when the
    item carries no value there (no labels read, the family
    absent, or the family disputed: disputed items group
    under their own heading, printed by `_do_triage` after
    the families)."""
    if family == "state":
        return _status_word(d, it)
    if family == "row":
        row = d.rows.get(it.id)
        return row.slug if row is not None else None
    if family == "door":
        door = d.doors.get(it.id)
        if door is not None and door.name:
            return door.name
        row = d.rows.get(it.id)
        if row is not None and row.slug and d.join is not None:
            joined = d.join.doors_for(row.slug)
            if joined:
                return joined[0]
        return None
    lab = d.labels.get(it.id)
    if lab is None or family in lab.disputed:
        return None
    return lab.value(family)


def _resource_markers(d: Derivation, it: Item) -> list[str]:
    """An item's resource markers as `needs:<value>` names —
    the issues' `needs:` LABEL family (resource markers),
    unioned over the item's cited issues. Not the item's
    `needs:` FIELD: that one names the item's gate, in the
    source. The two share a word and nothing else; surfaces
    keep them apart by always naming the label family with
    its colon form and the field as the gate."""
    lab = d.labels.get(it.id)
    if lab is None:
        return []
    out: list[str] = []
    for family in roadmap_labels.RESOURCE_FAMILIES:
        out += [f"{family}:{v}" for v in lab.resources.get(family, ())]
    return out


def _batch_qualifier(d: Derivation, members: list[Item]) -> str:
    """A triage group's batch qualifier, derived from its
    member items' resource markers: a batch is GPU-serial —
    its work queues on the single GPU — iff any member item
    carries the `needs:gpu` label marker. Other resource
    markers name themselves."""
    seen: list[str] = []
    for it in members:
        for marker in _resource_markers(d, it):
            if marker not in seen:
                seen.append(marker)
    parts: list[str] = []
    for marker in seen:
        if marker == "needs:gpu":
            parts.append("GPU-serial (a member carries needs:gpu)")
        else:
            parts.append(f"carries {marker}")
    return " — " + "; ".join(parts) if parts else ""


def _row_join_clause(d: Derivation, slug: str) -> str:
    """A row triage header's door clause: the doors the
    declared join gives the row, or the plain statement that
    none governs it — declared doorless, or (a declared join
    standing) no decision yet. Empty when the tree declares
    no join machinery the clause could stand on (no routes
    read): the door axis's own note names that absence."""
    if d.join is None:
        return ""
    joined = d.join.doors_for(slug)
    if joined:
        return f" — door: {', '.join(joined)} (join)"
    if slug in d.join.doorless:
        return (
            " — no door governs this row (declared doorless "
            "in design/routes.yaml)"
        )
    if d.join.declared:
        return (
            " — no door governs this row (no join decision "
            "declared in design/routes.yaml)"
        )
    return " — door join not declared in design/routes.yaml"


def _triage_suffix(d: Derivation, it: Item, family: str) -> str:
    """The qualifiers a triage line carries past its status
    word: the gate (the item's `needs:` FIELD) when gated,
    the derived row with its kind named when the grouping is
    not itself by row, the kind alone when it is, the derived
    door (its kind named) or the row's join door(s), the
    named exception class when the item has neither row nor
    door, and the item's resource markers (the issues'
    `needs:` LABELS)."""
    out = ""
    lab = d.labels.get(it.id)
    if lab is not None and lab.triage_state == "gated":
        out += f" — gate: {lab.gate}" if lab.gate else " — gate: (unnamed)"
    row = d.rows.get(it.id)
    if row is not None:
        if family == "row":
            if row.slug:
                out += f" — {row.kind_name()}"
        elif row.slug:
            out += f" — row: {row.slug} ({row.kind_name()})"
        else:
            out += " — row: (none)"
    door = d.doors.get(it.id)
    if family == "door":
        if door is not None and door.name:
            out += f" — {door.kind_name()} door"
        elif row is not None and row.slug:
            out += " — via the row join"
    else:
        if door is not None and door.name:
            out += f" — door: {door.name} ({door.kind_name()})"
        elif (
            row is not None and row.slug and d.join is not None
            and d.join.doors_for(row.slug)
        ):
            out += (
                f" — door: {', '.join(d.join.doors_for(row.slug))}"
                " (join)"
            )
    if (
        door is not None and door.exception and not door.name
        and not (row is not None and row.slug)
    ):
        out += f" — area: none — {door.exception}"
    markers = _resource_markers(d, it)
    if markers:
        out += " — " + ", ".join(markers)
    return out


def _do_triage(root: Path, d: Derivation, family: str) -> Found:
    """`list --triage <axis>`: every item grouped by one axis
    read off its cited issues (#465) — an agreement label
    family, the triage state, or the derived row — the view
    HQ's backfill and distribution work consumes. Items with
    no value on the axis group under (none); items whose
    family is disputed list separately, with the rival values,
    so a triage reader sees the disagreement instead of a
    silently picked side. Every line names its item's gate,
    row (with its kind — measured or predicted) and resource
    markers, and every group header carries the batch
    qualifier its members' markers derive. When the board was
    not read the layers are empty — every cited item falls
    under (none) — and the derivation note the dispatcher
    appends names the output source-state, UNMEASURED."""
    rm = d.rm
    groups: dict[str, list[Item]] = {}
    disputed: list[Item] = []
    for it in rm.items:
        lab = d.labels.get(it.id)
        if lab is not None and family in lab.disputed:
            disputed.append(it)
            continue
        key = _triage_key(d, it, family)
        groups.setdefault(key or "(none)", []).append(it)
    if family == "state":
        order = {
            name: i
            for i, name in enumerate(roadmap_labels.TRIAGE_STATE_ORDER)
        }
        keys = sorted(groups, key=lambda k: (order.get(k, 99), k))
    else:
        keys = sorted(groups, key=lambda k: (k == "(none)", k))
    done, total = _counts(rm.counted_items())
    lines = [
        f"# roadmap triage by {family} under {root} "
        f"({total} items, {done} done)"
    ]
    for key in keys:
        members = groups[key]
        extra = ""
        if family == "row" and key != "(none)":
            extra = _row_join_clause(d, key)
        lines.append(
            f"{family}: {key} ({len(members)}){extra}"
            f"{_batch_qualifier(d, members)}"
        )
        for it in members:
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(d, it)})"
                f"{_issue_suffix(it)}{_triage_suffix(d, it, family)}"
            )
    if disputed:
        lines.append(f"disputed {family} ({len(disputed)})")
        for it in disputed:
            lab = d.labels[it.id]
            rivals = ", ".join(lab.disputed[family])
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(d, it)})"
                f"{_issue_suffix(it)} — cited issues disagree: {rivals}"
                f"{_triage_suffix(d, it, family)}"
            )
    return _pass(
        lines, items=total, done=done, pen=0, pen_done=0,
    )


def _do_show(d: Derivation, target: str, today: date) -> Found:
    # `deriv` because the group branch's summary loop binds `d`
    # to a done-count, as in `_do_list`.
    deriv = d
    rm = d.rm
    if not target:
        counted = rm.counted_items()
        done, total = _counts(counted)
        lines = [
            f"mode: {rm.mode}",
            f"progress: {done} of {total} pieces done "
            f"({_pct(done, total)}%)",
        ]
        if rm.start:
            lines.append(f"start: {rm.start}")
        if rm.deadline:
            lines.append(f"deadline: {rm.deadline}")
        pen = rm.pen_items()
        if pen:
            open_n, done_n = _pen_split(rm)
            if done_n:
                lines.append(f"holding pen: {open_n} open ({done_n} done)")
            else:
                lines.append(f"holding pen: {open_n}")
        lines += pace_lines(rm, today)
        lines.append(f"file: {ROADMAP_REL}")
        return _pass(lines, id="")
    item = rm.item_by_id(target)
    if item is not None:
        gid = rm.group_id_of(item)
        lines = [
            f"id: {item.id}",
            f"title: {item.title}",
            f"{rm.group_noun}: {gid or '(holding pen)'}",
            f"status: {_status_word(deriv, item)}",
        ]
        if rm.is_stretch(item):
            via = "" if _truthy(item.stretch) or not gid else f" (via {gid})"
            lines.append(f"stretch: yes{via}")
        if item.issue:
            lines.append(f"issue: #{item.issue}")
        lab = d.labels.get(item.id)
        if lab is not None:
            for family in roadmap_labels.FAMILIES:
                if family in lab.disputed:
                    rivals = ", ".join(lab.disputed[family])
                    lines.append(
                        f"{family}: disputed — cited issues "
                        f"disagree ({rivals})"
                    )
                elif lab.value(family):
                    lines.append(f"{family}: {lab.value(family)}")
            if lab.triage_state == "gated":
                lines.append(
                    f"gate: {lab.gate}" if lab.gate
                    else "gate: (unnamed — no `needs:` field on the item)"
                )
        markers = _resource_markers(deriv, item)
        if markers:
            lines.append(
                "resources: " + ", ".join(markers)
                + " (the cited issues' `needs:` labels — resource"
                " markers, not the item's `needs:` field)"
            )
        row = deriv.rows.get(item.id)
        if row is not None:
            if row.slug:
                lines.append(f"row: {row.slug} ({row.kind_name()})")
                if row.satellites:
                    lines.append(
                        "row satellites: " + ", ".join(row.satellites)
                    )
            else:
                lines.append(
                    "row: (none — no measured or recorded row)"
                )
        door = deriv.doors.get(item.id)
        if door is not None and door.name:
            lines.append(f"door: {door.name} ({door.kind_name()})")
            if door.satellites:
                lines.append(
                    "door satellites: " + ", ".join(door.satellites)
                )
        elif (
            row is not None and row.slug and deriv.join is not None
            and deriv.join.declared
        ):
            joined = deriv.join.doors_for(row.slug)
            if joined:
                lines.append(
                    f"door: {', '.join(joined)} (via the row join "
                    "in design/routes.yaml)"
                )
            elif row.slug in deriv.join.doorless:
                lines.append(
                    "door: (none — the row is declared doorless "
                    "in design/routes.yaml)"
                )
            else:
                lines.append(
                    "door: (none declared — design/routes.yaml "
                    f"declares no join for row {row.slug})"
                )
        if (
            door is not None and door.exception and not door.name
            and not (row is not None and row.slug)
        ):
            lines.append(f"area: none — {door.exception}")
        if item.manual:
            lines.append(f"manual: {item.manual}")
        if item.ahead:
            lines.append(f"ahead: {item.ahead}")
        if item.needs:
            lines.append(f"needs: {item.needs}")
        if item.group:
            lines.append(f"group: {item.group}")
        if item.want:
            lines.append(f"want: {item.want}")
        lines.append(f"file: {ROADMAP_REL}")
        return _pass(lines, id=item.id)
    g = rm.group_by_id(target)
    if g is not None:
        items = rm.items_of_group(g.id)
        d, t = _group_counts(rm, items)
        state = STATE_LABELS[_group_state(rm, items)]
        lines = [f"{g.id} — {g.title}: {d} of {t} done ({state})"]
        if _truthy(g.stretch):
            lines.append("stretch: yes")
        if g.by:
            lines.append(f"by: {g.by}")
        for it in items:
            suffix = " — stretch" if rm.is_stretch(it) else ""
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(deriv, it)}){suffix}"
            )
        return _pass(lines, id=g.id)
    known = ", ".join(
        [it.id for it in rm.items]
        + [mm.id for mm in rm.milestones]
        + [pp.id for pp in rm.pillars]
    ) or "none"
    raise _Refused(f"no item, milestone or pillar {target}; ids: {known}.")


def _doc_digest(root: Path, rel: str, cap: int = 8) -> list[str]:
    """A design doc's heading lines, for a door card: the
    doc's own map of itself, capped — the packet names the
    doc and its shape; the full text is the batch's reading,
    not the packet's."""
    path = root / rel
    if not rel or not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    heads = [
        line.strip() for line in text.splitlines()
        if line.startswith("#")
    ]
    return heads[:cap]


def _do_batch(root: Path, d: Derivation, opts: dict) -> Found:
    """`batch --row <system>`: the door-batch packet for one
    code-map row (#469) — the one ingestion a batch owner
    performs under the adopted door/row triage: the row (from
    the tree's code-map), the door card of the door(s) the
    declared join gives it (from design/routes.yaml, with
    the design doc's own heading digest), and the row's
    queue from the roadmap derivation — every open item with
    its state, gate and resource markers named. Each line
    names its provenance (the record it was read from, the
    kind its area evidence came in); the closing lines carry
    the derivation notes, so a packet assembled from a
    degraded read says so on its face.

    The packet refuses, in plain words, rather than assemble
    half of itself: no --row, a row the code-map does not
    declare, no code-map, no readable routes file, a join
    declaration with problems, or — the batch context's loud
    rule — a row with NO join decision (no door declares it,
    and it is not declared doorless): a batch is never
    silently doorless. A row declared doorless assembles
    without a door card, and says so on its face."""
    rm = d.rm
    row_arg = str(opts.get("row") or "").strip()
    if not row_arg:
        return _fail(
            [
                "`batch` needs --row <system>: the code-map row "
                "whose door-batch packet to assemble."
            ],
            row="", items=0,
        )
    map_rows = _load_codemap(root)
    if map_rows is None:
        return _fail(
            [
                f"no {CODEMAP_REL} in this tree — a batch packet "
                "keys on a code-map row; the map is the row's "
                "record, so there is nothing to assemble from"
            ],
            row=row_arg, items=0,
        )
    target = None
    for r in map_rows:
        if (
            roadmap_rows.slugify(r.system)
            == roadmap_rows.slugify(row_arg)
            or r.system.split(" — ", 1)[0] == row_arg
        ):
            target = r
            break
    if target is None:
        names = ", ".join(
            roadmap_rows.slugify(r.system) for r in map_rows
        )
        return _fail(
            [
                f"no row {row_arg!r} in {CODEMAP_REL} — the map "
                f"declares: {names}"
            ],
            row=row_arg, items=0,
        )
    slug = roadmap_rows.slugify(target.system)
    door_list, doorless, external, decl_problems, reason = _load_doors(root)
    if reason:
        return _fail(
            [
                "the batch packet reads its door card from "
                f"{ROUTES_REL}: {reason} — declare the tree's "
                "doors there first"
            ],
            row=slug, items=0,
        )
    join = roadmap_doors.build_join(
        door_list, doorless, map_rows, decl_problems, external
    )
    if join.problems:
        return _fail(
            ["the declared row→door join has problems:"]
            + [f"- {p}" for p in join.problems],
            row=slug, items=0,
        )
    governing = join.doors_for(slug)
    is_doorless = slug in join.doorless
    if not governing and not is_doorless:
        return _fail(
            [
                f"row {slug} has no join decision: no door in "
                f"{ROUTES_REL} declares it in `systems:`, and "
                "it is not declared in `doorless_systems:` — "
                "a batch is never silently doorless: declare "
                "the governing door's `systems:`, or record "
                "the deliberate no-door decision"
            ],
            row=slug, items=0,
        )
    by_name = {door.name: door for door in door_list}
    lines = [f"# door-batch packet: row {slug} under {root}"]
    system_name = target.system.split(" — ", 1)[0]
    lines.append(
        f"row: {slug} — {system_name} ({CODEMAP_REL})"
    )
    live = target.live.strip()
    if live:
        lines.append(f"row files: {live[:240]}")
    if governing:
        for name in governing:
            door = by_name[name]
            lines.append(
                f"door: {name} — {door.file} (join declared in "
                f"{ROUTES_REL})"
            )
            if door.read_when:
                lines.append(f"  read_when: {door.read_when}")
            heads = _doc_digest(root, door.file)
            if heads:
                lines.append(
                    "  design doc headings: " + "; ".join(heads)
                )
            elif door.file:
                lines.append(
                    f"  design doc: {door.file} — not in the "
                    "tree (prove load-graph names this too)"
                )
    else:
        lines.append(
            f"door: (none — row {slug} is declared doorless in "
            f"{ROUTES_REL}; the batch ingests the code-map row "
            "and the queue alone)"
        )
    members = [
        it for it in rm.items
        if (d.rows.get(it.id) is not None
            and d.rows[it.id].slug == slug)
    ]
    qualifier = _batch_qualifier(d, members)
    if qualifier:
        lines.append(f"batch:{qualifier}")
    open_members = [
        it for it in members if _status_word(d, it) != "done"
    ]
    done_n = len(members) - len(open_members)
    if not d.live:
        lines.append(
            f"queue: not derived — {d.note}; the board was "
            "not read, so no item's row is known (source-state, "
            "UNMEASURED against the board)"
        )
    elif not open_members:
        lines.append("queue: no open items derive this row")
    else:
        order = {
            name: i
            for i, name in enumerate(roadmap_labels.TRIAGE_STATE_ORDER)
        }
        by_state: dict[str, list[Item]] = {}
        for it in open_members:
            by_state.setdefault(_status_word(d, it), []).append(it)
        for state in sorted(
            by_state, key=lambda s: (order.get(s, 99), s)
        ):
            group = by_state[state]
            lines.append(f"queue — {state} ({len(group)}):")
            for it in group:
                lines.append(
                    f"  {it.id} — {it.title} "
                    f"({_status_word(d, it)})"
                    f"{_issue_suffix(it)}"
                    f"{_triage_suffix(d, it, 'row')}"
                )
    if done_n and d.live:
        lines.append(
            f"done: {done_n} item(s) already done (counted, "
            "not listed)"
        )
    # The dispatcher appends the derivation, row-axis and
    # door-axis provenance lines, as for every derived action.
    return _pass(lines, row=slug, items=len(members), done=done_n)


def _readme(root: Path) -> tuple[Path, docio.TextFile]:
    path = root / README_REL
    if not path.is_file():
        raise _Refused(f"no {README_REL} under {root}; render needs the README's roadmap markers.")
    try:
        return path, docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{README_REL} is not readable UTF-8 text; refusing to edit it.") from None


def _stored_divergence(
    d: Derivation | None, stored_rm: Roadmap | None
) -> list[tuple[str, str, str]]:
    """The render's divergence ledger: (item id, stored status,
    derived status) for every item whose state the render is
    about to publish from the board while the source keeps
    storing the old one (#613). Empty when the derivation did
    not run or nothing diverged — the two cases the render's
    output already names through the derivation line."""
    if d is None or stored_rm is None or not d.live:
        return []
    out: list[tuple[str, str, str]] = []
    for iid in d.changed:
        stored_it = stored_rm.item_by_id(iid)
        derived_it = d.rm.item_by_id(iid)
        if stored_it is not None and derived_it is not None:
            out.append((iid, stored_it.status, derived_it.status))
    return out


def _derived_divergence(
    d: Derivation | None, stored_rm: Roadmap | None
) -> list[tuple[str, str, str, str]]:
    """The stated ledger (#757): (item id, stored status,
    the board's derived status, the stated evidence) for
    every item standing ahead of the board on its `ahead:`
    mark. The companion to `_stored_divergence`, and kept
    apart from it everywhere the two are reported: that
    ledger's divergence is a lag the sync bridge remedies,
    this one's is standing and named — the item's stored
    status IS its published state, resting on the evidence
    the mark names. Empty under the same conditions as the
    divergence ledger (no derivation, no read, none ahead)."""
    if d is None or stored_rm is None or not d.live:
        return []
    out: list[tuple[str, str, str, str]] = []
    for iid, board in d.derived:
        stored_it = stored_rm.item_by_id(iid)
        if stored_it is not None:
            out.append((iid, stored_it.status, board, stored_it.ahead))
    return out


def _derived_lines(
    entries: list[tuple[str, str, str, str]],
) -> list[str]:
    """One report line per stated item: both states and
    the stated evidence itself, so what the state
    rests on is printed wherever the class is named."""
    return [
        f"- item {iid}: stored '{old}' stands ahead of the "
        f"board's derived '{new}' on its stated evidence: {text}"
        for iid, old, new, text in entries
    ]


def _do_render(
    root: Path,
    rm: Roadmap,
    d: Derivation | None = None,
    stored: tuple[Path, docio.TextFile, Roadmap] | None = None,
    sync_stored: bool = False,
) -> Found:
    """`render`: regenerate the surfaces from the effective
    roadmap. The divergence the render creates is named on
    its own output (#613): when the board was read and an
    item's derived state differs from the status the source
    stores, the render lists the item with both states —
    because the landing regeneration renders on the STORED
    basis, and a silently divergent render would leave it to
    re-render these surfaces from the stored statuses with
    no word spoken; the divergence is named here, at the
    decision point, instead. `--sync-stored` closes the
    divergence at the same render:
    the derived statuses are written into the source through
    the in-place edit machinery, each change named, so the
    source both judges read stores the states the surfaces
    carry. Without the flag the source is never written —
    derivation stays computed at generation, and the warning
    is the whole intervention. A stated state (#757) is
    named apart, with its stated evidence: the render
    publishes the item's stored status by design, and no
    sync — flagged or not — moves a stored status for it."""
    readme_path, readme = _readme(root)
    span = _readme_span(readme.text)
    if span is None:
        raise _Refused(
            f"{README_REL} has no {BEGIN} ... {END} markers; add the markers "
            "where the progress belongs, then render again. Nothing was written."
        )
    block = "\n".join([BEGIN, readme_block(rm), END])
    new_readme = readme.text[:span[0]] + block + readme.text[span[1]:]
    doc_path = root / DOC_REL
    doc_before: docio.TextFile | None = None
    if doc_path.is_file():
        try:
            doc_before = docio.read_text(doc_path)
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"{DOC_REL} is not readable UTF-8 text; refusing to overwrite it.") from None
    doc_text = roadmap_doc(rm)
    badge_path = root / BADGE_REL
    badge_before: docio.TextFile | None = None
    if badge_path.is_file():
        try:
            badge_before = docio.read_text(badge_path)
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"{BADGE_REL} is not readable UTF-8 text; refusing to overwrite it.") from None
    badge = badge_text(rm)
    divergence = _stored_divergence(d, stored[2] if stored else None)
    derived = _derived_divergence(
        d, stored[2] if stored else None
    )
    stored_lines: list[str] = []
    if sync_stored and divergence and stored is not None:
        # The source write is computed in memory first, through
        # the same in-place machinery as set/sync, so a refusal
        # anywhere above has written nothing and a failure here
        # precedes every file write below.
        src_path, src_before, stored_rm = stored
        src_lines = src_before.text.split("\n")
        for iid, old, new in divergence:
            stored_it = stored_rm.item_by_id(iid)
            assert stored_it is not None
            _did, splice = _set_field(src_lines, stored_it, "status", new)
            if splice is not None:
                _shift_positions(stored_rm, splice[0], splice[1], stored_it)
            stored_lines.append(
                f"- item {iid}: status {old} -> {new} "
                "(derived from the board; brought along by "
                "render --sync-stored)"
            )
        docio.write_text(
            src_path, "\n".join(src_lines),
            eol=src_before.eol, bom=src_before.bom,
        )
    changed = 0
    lines: list[str] = []
    if stored_lines:
        changed += 1
    if new_readme != readme.text:
        docio.write_text(readme_path, new_readme, eol=readme.eol, bom=readme.bom)
        changed += 1
        lines.append(f"{README_REL}: roadmap block refreshed")
    else:
        lines.append(f"{README_REL}: roadmap block already current")
    if doc_before is None or not _doc_current(doc_before.text, doc_text):
        docio.write_text(
            doc_path, doc_text,
            eol=doc_before.eol if doc_before else "\n",
            bom=doc_before.bom if doc_before else False,
        )
        changed += 1
        lines.append(f"{DOC_REL}: {'written' if doc_before is None else 'refreshed'}")
    else:
        lines.append(f"{DOC_REL}: already current")
    if badge_before is None or badge_before.text != badge:
        docio.write_text(
            badge_path, badge,
            eol=badge_before.eol if badge_before else "\n",
            bom=badge_before.bom if badge_before else False,
        )
        changed += 1
        lines.append(f"{BADGE_REL}: {'written' if badge_before is None else 'refreshed'}")
    else:
        lines.append(f"{BADGE_REL}: already current")
    if sync_stored:
        if stored_lines:
            lines.append(
                f"{ROADMAP_REL}: stored statuses brought along "
                "with the render — the source now stores the "
                "states the surfaces carry:"
            )
            lines += stored_lines
        elif d is not None and not d.live:
            lines.append(
                "--sync-stored brought nothing along: the board "
                "could not be read, so no derived states exist "
                "to store — the source stands as stored"
            )
        elif derived:
            lines.append(
                "--sync-stored had nothing to bring along: "
                "every cited item's stored status already "
                "agrees with the board, or stands ahead of "
                "it on its `ahead:` stated evidence — a "
                "stated state is not synced, it stands "
                "on its mark (the stated item(s) are "
                "listed below)"
            )
        else:
            lines.append(
                "--sync-stored had nothing to bring along: "
                "every cited item's stored status already "
                "agrees with the board"
            )
    elif divergence:
        lines.append(
            f"this render leaves {len(divergence)} stored "
            "status(es) behind: the surfaces carry the board's "
            "derived states, but the source still stores the "
            "old ones — the landing regeneration renders on "
            "the stored basis, so the surfaces it lands will "
            "be re-rendered from the stored statuses until "
            "the stored statuses are brought along:"
        )
        lines += [
            f"- item {iid}: stored '{old}' -> derived '{new}'"
            for iid, old, new in divergence
        ]
        lines.append(
            "bring the stored statuses along with `gameright "
            "doc roadmap render --sync-stored`, or set them by "
            "hand with `gameright doc roadmap set` — or leave "
            "them: the check names the divergence, it does "
            "not fail it"
        )
    if derived:
        lines.append(
            f"this render carries {len(derived)} "
            "stated state(s) standing ahead of the "
            "board: the surfaces publish each item's stored "
            "status, which stands on the evidence its "
            "`ahead:` mark names — a stated state is "
            "not a divergence to sync, and no stored status "
            "moves for it:"
        )
        lines += _derived_lines(derived)
    return _pass(lines, changed=changed)


def _freshness(
    root: Path, rm: Roadmap, eff: Roadmap, live: bool
) -> list[tuple[str, str, str | None]]:
    """The rendered surfaces' freshness under one judge: a
    list of (subject, state, cause) for every surface that
    stands or is owed — state "current", "behind" or
    "missing"; cause the #563 vocabulary
    (``roadmap_diagnose.BOARD`` / ``roadmap_diagnose.SOURCE``)
    when the derivation ran and the surface is behind, else
    None. Computed against ``eff`` — the state the sitting
    judge reads (the board's derived state live, the stored
    fallback when the board could not be read) — with the
    stored render as the second comparison that separates
    the causes: a surface that still agrees with the source
    as stored is behind only against board state; one that
    disagrees with the source itself was left behind by the
    branch's own source changes. A surface file that cannot
    be read earns no entry here — the check names it as a
    problem instead: a file that cannot be read cannot be
    pronounced behind. Empty when no surface stands and no
    README span stands (the not-rendered-yet tree)."""
    out: list[tuple[str, str, str | None]] = []
    readme_path = root / README_REL
    readme_text: str | None = None
    if readme_path.is_file():
        try:
            readme_text = docio.read_text(readme_path).text
        except (OSError, UnicodeDecodeError):
            readme_text = None
    span = _readme_span(readme_text) if readme_text is not None else None
    doc_path = root / DOC_REL
    badge_path = root / BADGE_REL
    if span is None and not doc_path.is_file() and not badge_path.is_file():
        return out

    def cause_of(agrees_stored: bool) -> str | None:
        if not live:
            return None
        return roadmap_diagnose.BOARD if agrees_stored else roadmap_diagnose.SOURCE

    if not doc_path.is_file():
        out.append((DOC_REL, "missing", None))
    else:
        try:
            current = docio.read_text(doc_path).text
        except (OSError, UnicodeDecodeError):
            current = None
        if current is not None:
            if _doc_current(current, roadmap_doc(eff)):
                out.append((DOC_REL, "current", None))
            else:
                out.append((
                    DOC_REL, "behind",
                    cause_of(_doc_current(current, roadmap_doc(rm))),
                ))
    if not badge_path.is_file():
        out.append((BADGE_REL, "missing", None))
    else:
        try:
            current_badge = docio.read_text(badge_path).text
        except (OSError, UnicodeDecodeError):
            current_badge = None
        if current_badge is not None:
            if current_badge == badge_text(eff):
                out.append((BADGE_REL, "current", None))
            else:
                out.append((
                    BADGE_REL, "behind",
                    cause_of(current_badge == badge_text(rm)),
                ))
    if span is not None:
        assert readme_text is not None
        want = "\n".join([BEGIN, readme_block(eff), END])
        if readme_text[span[0]:span[1]] == want:
            out.append((f"{README_REL} roadmap block", "current", None))
        else:
            stored_want = "\n".join([BEGIN, readme_block(rm), END])
            out.append((
                f"{README_REL} roadmap block", "behind",
                cause_of(readme_text[span[0]:span[1]] == stored_want),
            ))
    return out


def _regen_note(subject: str, state: str, cause: str | None) -> str:
    """The regeneration note a behind-or-missing surface earns
    on the check's output (#733): the surface is derived
    content, so its freshness is the landing regeneration's
    office — the note names the surface, the basis this judge
    read it on, and its cause when the derivation ran, and
    states plainly that no hand-render is owed in the change.
    A surface behind only against board state is not even the
    regeneration's to refresh: the landing regeneration
    renders on the stored basis and leaves it standing — the
    lag is the stored statuses', and the sync bridge is its
    remedy."""
    if state == "missing":
        return (
            f"{subject} is not rendered: the landing "
            "regeneration (the auto-render) writes it — a "
            "missing derived surface is the regeneration's "
            "input, not this change's defect"
        )
    if cause == roadmap_diagnose.BOARD:
        return (
            f"{subject} is behind the board's derived state "
            "— it still agrees with the source as stored (the "
            "board moved since the render), so the landing "
            "regeneration, which renders on the stored basis, "
            "leaves it standing: the lag is the stored "
            "statuses', and `gameright doc roadmap render "
            "--sync-stored` (or `sync`) is the bridge — no "
            "hand-render is owed in this change"
        )
    if cause == roadmap_diagnose.SOURCE:
        return (
            f"{subject} is behind the source as stored — "
            "this change's own source edits left it behind: "
            "the landing regeneration (the auto-render) "
            "refreshes it on the stored basis — no "
            "hand-render is owed in this change"
        )
    return (
        f"{subject} is behind the source as stored "
        "(source-state, UNMEASURED against the board): the "
        "landing regeneration (the auto-render) refreshes "
        "it — no hand-render is owed in this change"
    )


def _do_check(root: Path, rm: Roadmap, d: Derivation) -> Found:
    """`check`: the format is valid, every item's state has a
    source (citation or manual mark), and the inputs the
    landing regeneration stands on stand — the README's
    markers (the render refuses without them) and readable
    surface files. The rendered surfaces' freshness is
    REPORTED, never judged (#733): each behind-or-missing
    surface earns a regeneration note on this judge's own
    basis (the DERIVED state when the board was read, the
    stored fallback when it was not), with its cause when
    the derivation ran (#563), per `_regen_note` — the
    surfaces are derived content, and their freshness is the
    landing regeneration's office, not this change's defect.
    A stated state (#757) is named with its
    stated evidence, never judged: it is standing by design on
    both judges' bases, since the board-blind judge reads
    the same stored status the derivation honors. The
    derivation pass's degradation discipline is
    unchanged: when it cannot run the check degrades to INFO
    (never a silent PASS over unread reality, never a FAIL
    for being offline)."""
    problems = roadmap_problems(rm)
    problems += citation_problems(rm)
    # The declared row→door join, checked like the code-map
    # (#469) — but only once the tree declares one: a tree
    # with no join declaration has taken no decision the
    # check could judge, so its rows earn no problems here.
    join, _join_doors = _load_join(root)
    if join is not None and join.declared:
        problems += roadmap_doors.join_problem_lines(join)
    eff = d.rm
    cited = sum(1 for it in rm.items if it.cited_issues)
    readme_path = root / README_REL
    readme_text: str | None = None
    if readme_path.is_file():
        try:
            readme_text = docio.read_text(readme_path).text
        except (OSError, UnicodeDecodeError):
            problems.append(f"{README_REL} is not readable UTF-8 text")
    span = _readme_span(readme_text) if readme_text is not None else None
    doc_path = root / DOC_REL
    doc_exists = doc_path.is_file()
    badge_path = root / BADGE_REL
    badge_exists = badge_path.is_file()
    if doc_exists:
        try:
            docio.read_text(doc_path)
        except (OSError, UnicodeDecodeError):
            problems.append(f"{DOC_REL} is not readable UTF-8 text")
    if badge_exists:
        try:
            docio.read_text(badge_path)
        except (OSError, UnicodeDecodeError):
            problems.append(f"{BADGE_REL} is not readable UTF-8 text")
    if span is None and (doc_exists or badge_exists):
        # The markers are authored content the regeneration
        # stands on: without them the render refuses, so the
        # landing regeneration would fail on this tree — a
        # valid issue, named here, before it lands.
        problems.append(
            f"{README_REL} has no {BEGIN} ... {END} block: add the markers "
            "and run `gameright doc roadmap render` — without them the "
            "landing regeneration refuses, so the surfaces it would "
            "refresh stand unrefreshable"
        )
    freshness = _freshness(root, rm, eff, d.live)
    notes = [
        _regen_note(subject, state, cause)
        for subject, state, cause in freshness
        if state != "current"
    ]
    if problems:
        found = _problems_found(problems, rm)
        found.fields["regen"] = len(notes)
        found.lines += notes
        if not d.live and cited:
            found.lines.append(
                "the derivation pass did not run: " + d.note
                + " — the rendered surfaces were compared against "
                "the source's stored status (source-state, "
                "UNMEASURED against the board)"
            )
        return found
    done, total = _counts(eff.counted_items())
    pen, pen_done = _pen_split(eff)
    lines = [
        f"roadmap ok: {len(rm.groups())} {rm.group_noun}(s), "
        f"{total} item(s), {done} done"
    ]
    if pen or pen_done:
        lines[0] += _pen_phrase(pen, pen_done, ", ")
    stretch = eff.stretch_items()
    if stretch and not eff.stretch_phase():
        lines[0] += f", {len(stretch)} stretch beyond the plan"
    lines += notes
    note = _derivation_line(d, cited)
    if note:
        lines.append(note)
    derived = _derived_divergence(d, rm)
    if derived:
        lines.append(
            f"{len(derived)} stated state(s) stand "
            "ahead of the board on their stated evidence "
            "(standing, named, not a defect):"
        )
        lines += _derived_lines(derived)
    row_line = _row_axis_line(d, cited)
    if row_line:
        lines.append(row_line)
    door_line = _door_axis_line(d, cited)
    if door_line:
        lines.append(door_line)
    if span is None and not doc_exists and not badge_exists:
        lines.append("not rendered yet (no README markers, no ROADMAP.md)")
    fields = dict(
        milestones=len(rm.milestones), items=total, done=done, pen=pen,
        pen_done=pen_done, problems=0, regen=len(notes),
        derived=len(derived),
    )
    if not d.live and cited:
        return Found(lines=lines, status="INFO", fields=fields)
    return _pass(lines, **fields)


def _blind_check(root: Path, rm: Roadmap) -> Found:
    """The check as the board-blind judge (CI) reads it: the
    surfaces compared against the source as stored, the
    derivation never attempted — constructed in-process, so
    the judge's read is reproduced by construction rather
    than by hiding `gh` from the shell."""
    blind = Derivation(
        rm=rm, live=False, note="the board-blind judge reads no board"
    )
    return _do_check(root, rm, blind)


def _diagnose_pass(
    root: Path, rm: Roadmap, d: Derivation,
) -> tuple[list[str], str, dict, dict]:
    """One diagnosis over the tree as it stands: the check
    under both judges, each judge's freshness read (the
    surfaces behind or missing on that judge's own basis,
    causes named), the divergence read, and the composed
    report (`roadmap_diagnose.compose`). When the board
    could not be read the two judges are the same judge, and
    the composed report says so. The returned dict carries
    the composition's working parts (the problems, the
    divergence, each judge's freshness) for the fix flow."""
    derived_found = _do_check(root, rm, d)
    blind_found = (
        _blind_check(root, rm) if d.live else derived_found
    )
    parts = {
        "problems": roadmap_diagnose.problems_of(derived_found),
        "divergence": _stored_divergence(d, rm),
        "derived": _derived_divergence(d, rm),
        "derived_freshness": _freshness(root, rm, d.rm, d.live),
        "blind_freshness": _freshness(root, rm, rm, False),
    }
    lines, status, fields = roadmap_diagnose.compose(
        live=d.live,
        note=d.note,
        cited=any(it.cited_issues for it in rm.items),
        derived_status=derived_found.status,
        derived_problems=parts["problems"],
        blind_status=blind_found.status,
        blind_problem_count=int(blind_found.fields.get("problems", 0)),
        divergence=parts["divergence"],
        derived=parts["derived"],
        derived_freshness=parts["derived_freshness"],
        blind_freshness=parts["blind_freshness"],
    )
    return lines, status, fields, parts


def _do_diagnose(
    root: Path,
    rm: Roadmap,
    d: Derivation,
    stored: tuple[Path, docio.TextFile, Roadmap],
    opts: dict,
) -> Found:
    """`diagnose` (#726, re-grounded by #733): the reading
    the retired read-roadmap-staleness skill carried as
    prose, performed as machinery — the check under both
    judges, each surface's freshness named on its judge's
    own basis with its cause, the divergence listed with
    its sync remedy, and the landing regeneration named as
    the freshness remedy no change owes. Read-only without
    `--fix`; with it, the remedies this command performs
    (the render, and `render --sync-stored` for a
    divergence) are applied and both judges re-run over the
    fixed tree, their after verdicts composing the second
    half of the report. Freshness alone never blocks the
    fix: a surface behind on either judge's basis is the
    render's to refresh here, or the landing regeneration's
    if it is left standing."""
    lines, status, fields, parts = _diagnose_pass(root, rm, d)
    if not bool(opts.get("fix")):
        return Found(lines=lines, status=status, fields=fields)
    divergence = parts["divergence"]
    if not roadmap_diagnose.fixable(
        divergence,
        parts["derived_freshness"],
        parts["blind_freshness"],
        parts["problems"],
    ):
        if parts["problems"]:
            lines.append(
                "fix: nothing applied — the problem(s) standing "
                "are authored-source defects, not freshness this "
                "command remedies"
            )
        else:
            lines.append(
                "fix: nothing to apply — no remedy this command "
                "performs is owed"
            )
        return Found(lines=lines, status=status, fields=fields)
    rendered = _do_render(
        root, d.rm, d, stored, sync_stored=bool(divergence)
    )
    lines.append(
        "fix: applied `gameright doc roadmap render"
        + (" --sync-stored" if divergence else "")
        + "`:"
    )
    lines += rendered.lines
    _path2, _before2, rm2 = _load(root)
    d2 = _derive(root, rm2, opts)
    lines2, status2, fields2, _causes2 = _diagnose_pass(root, rm2, d2)
    lines.append("after the fix:")
    lines += lines2
    return Found(
        lines=lines,
        status=status2,
        fields={**fields2, "changed": int(rendered.fields.get("changed", 0))},
    )


# ---------------------------------------------------------------------------
# the GitHub drift read (the `issues` action) — read-only throughout:
# it lists and views issues through the `gh` CLI and never writes to
# GitHub; creating the group labels stays a human act. The `gh` seam
# itself (_gh / _gh_json / _gh_on_path) lives in gameright.core.found
# (issue #288) and is imported above.
# ---------------------------------------------------------------------------

REPO_RE = re.compile(r"[^/\s]+/[^/\s]+$")
ORIGIN_RE = re.compile(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")

# The label prefix tying an issue to its roadmap grouping: one
# label per group — `milestone:<id>` in milestone mode,
# `pillar:<id>` in pillar mode. The plumbing keys off the mode's
# prefix, never the word.
GROUP_LABEL_PREFIX = "milestone:"
GROUP_LABEL_PREFIXES = {"milestones": "milestone:", "pillars": "pillar:"}


def _group_label_prefix(rm: Roadmap) -> str:
    return GROUP_LABEL_PREFIXES[rm.mode]


def _repo_from_origin(root: Path) -> str | None:
    """owner/name from the tree's git origin, or None when there is
    no origin or it is not a GitHub remote."""
    code, out, _err = _git(root, "remote", "get-url", "origin")
    if code != 0:
        return None
    m = ORIGIN_RE.search(out.strip())
    if not m:
        return None
    return f"{m.group(1)}/{m.group(2)}"


def _issue_record(raw: object) -> tuple[int, dict] | None:
    """One gh issue object → (number, {state, labels, title,
    milestone}): the record every board read in this module
    carries, the milestone being the issue's native-field
    assignment (its title, "" when unassigned) the milestone
    layer (#836) judges."""
    if not isinstance(raw, dict):
        return None
    number = raw.get("number")
    if not isinstance(number, int):
        return None
    labels: set[str] = set()
    for lab in raw.get("labels") or []:
        if isinstance(lab, dict) and isinstance(lab.get("name"), str):
            labels.add(lab["name"])
        elif isinstance(lab, str):
            labels.add(lab)
    milestone = raw.get("milestone")
    return number, {
        "state": str(raw.get("state") or ""),
        "labels": labels,
        "title": str(raw.get("title") or ""),
        "milestone": (
            str(milestone.get("title") or "")
            if isinstance(milestone, dict) else ""
        ),
    }


def _universe_info(lines: list[str], repo: str, **counts: int) -> Found:
    """The degraded-read INFO both GitHub-side actions answer with:
    the repo, zero issues read, and the action's own counters at
    zero — each action names its counters, in its own order."""
    return Found(
        lines=lines, status="INFO", fields={"repo": repo, "issues": 0, **counts}
    )


def _issues_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(lines, repo, drift=0)


# The board read's concurrency (issue #1676): its per-group and
# per-issue reads are independent round trips whose results are
# consumed keyed by group or issue number, so they fetch
# concurrently under a bounded pool. The serial form was the
# measured defect: some 200 serial `gh` round trips per roadmap
# render, twice per `setup generate` act — minutes of wall for
# seconds of compute. Results come back in the caller's key
# order; the read's content is the serial read's, only its span
# changes. The width was measured on the census's own drill:
# 12 workers priced the capture at 94.0s of wall, 24 at 54.7s
# under heavier contention — and 24 stands well inside the
# host's tolerance for concurrent reads.
_BOARD_READ_WORKERS = 24


def _read_concurrently(fn, keys):
    """Map ``fn`` over ``keys`` under the board read's pool,
    results in key order. One key or none runs inline — no pool
    stands up for a single read."""
    keys = list(keys)
    if len(keys) <= 1:
        return [fn(key) for key in keys]
    with ThreadPoolExecutor(max_workers=_BOARD_READ_WORKERS) as pool:
        return list(pool.map(fn, keys))


def _read_universe(
    root: Path, rm: Roadmap, opts: dict, what: str, tail: str, info,
):
    """Resolve the repo and read the GitHub universe the GitHub-side
    actions reconcile against: every issue carrying a group label
    (one `gh issue list` per declared group), plus every issue an
    item names (a `gh issue view` for the ones the label reads did
    not surface). Read-only, through the `gh` CLI.

    Returns ``(repo, known, unreadable)`` — ``known`` maps issue
    numbers to their records, ``unreadable`` lists the items whose
    named issue could not be read — or the ``Found`` the caller
    should return when the read degrades (no inferable repo, no
    `gh`, a failed read): a plain-words INFO built by ``info``,
    in the caller's own fields. ``what`` names the action in the
    degradation lines ("drift read" / "sync"); ``tail`` extends
    the not-run sentence (sync adds "; nothing was written")."""
    repo = str(opts.get("repo") or "")
    if repo:
        if not REPO_RE.fullmatch(repo):
            raise _Refused(
                f"--repo is {repo!r}; a repo is owner/name "
                "(e.g. --repo ViraXVespa/GameRight)."
            )
    else:
        inferred = _repo_from_origin(root)
        if inferred is None:
            return info([
                "could not infer the GitHub repo from this tree's git "
                "origin; pass --repo owner/name to name it. "
                f"The {what} was not run{tail}."
            ])
        repo = inferred
    if not _gh_on_path():
        return info([
            f"the GitHub CLI (`gh`) is not on PATH; the {what} "
            "reads issues through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once. "
            f"The {what} was not run{tail}."
        ], repo)
    prefix = _group_label_prefix(rm)
    # The labelled universe: one read per declared group,
    # fetched concurrently (issue #1676) and consumed in the
    # groups' declared order, so a failed read names its group
    # exactly as the serial read did.
    groups = rm.groups()

    def _group_raw(g):
        return _gh_json(
            "issue", "list", "--repo", repo, "--label",
            f"{prefix}{g.id}",
            "--state", "all", "--limit", "1000",
            "--json", "number,state,labels,title,milestone",
        )

    known: dict[int, dict] = {}
    for g, raw in zip(groups, _read_concurrently(_group_raw, groups)):
        if not isinstance(raw, list):
            return info([
                f"could not read issues from {repo} through `gh` "
                f"(the {prefix}{g.id} read failed — no "
                "network, or `gh` is not signed in). "
                f"The {what} was not run{tail}."
            ], repo)
        for entry in raw:
            rec = _issue_record(entry)
            if rec is not None:
                known[rec[0]] = rec[1]
    # Then the issues the items name, for the ones the label reads
    # did not already surface. An item citing several issues —
    # through its `issue:` field or its "also cites" prose — needs
    # every one of them read; one failed view makes the item
    # unreadable. The views fetch concurrently, keyed by number;
    # the assembly walks the items in their own order, as the
    # serial read did.
    needed: list[int] = []
    for it in rm.items:
        for num in it.cited_issues:
            if num not in known and num not in needed:
                needed.append(num)

    def _view_raw(num):
        return _gh_json(
            "issue", "view", str(num), "--repo", repo,
            "--json", "number,state,labels,title,milestone",
        )

    fetched = {
        num: _issue_record(raw)
        for num, raw in zip(
            needed, _read_concurrently(_view_raw, needed)
        )
    }
    unreadable: list[Item] = []
    for it in rm.items:
        for num in it.cited_issues:
            if num in known:
                continue
            rec = fetched.get(num)
            if rec is None:
                if it not in unreadable:
                    unreadable.append(it)
            else:
                known[rec[0]] = rec[1]
    return repo, known, unreadable


# ---------------------------------------------------------------------------
# the composed board read (issue #1717): the whole gather the
# derivation stands on — the group spans, every cited issue's
# record and evidence, and the closing-PR map for the cited
# set — composed as ONE scoped GraphQL request, in the form
# the status packet's citation-states read (#1228's line of
# work) already stands in: aliased fields over a named set,
# one round trip, the answer stating its own span. The
# standing many-request read above remains the form the
# scoped read falls back to when the board outgrows the
# scope — a span that reports a next page anywhere in the
# answer — or when the scoped request does not answer: the
# fallback is the standing read's own, never a second
# assembly, and the derivation's line names which form
# served. The scoped map's one asymmetry with the standing
# read's stands in the open: the standing closing-PR read
# is windowed at the newest 1000 merged PRs, while the
# scoped read asks each cited issue for its own closers and
# so is complete for the cited set; on a board inside the
# window the two agree exactly (measured on the live board
# at this build: every cited issue's winning PR and file
# list, identical). The winner rule is the standing map's
# own construction read backwards: `gh pr list` answers
# newest-first and the map's later writes win, so an issue's
# standing closer is its OLDEST merged closing PR — the
# scoped read picks the same winner from the issue's own
# closers by (createdAt, number).
# ---------------------------------------------------------------------------

_COMPOSED_GROUP_PAGE = 100
_COMPOSED_LABEL_PAGE = 100
_COMPOSED_COMMENT_PAGE = 100
_COMPOSED_CLOSER_PAGE = 10
_COMPOSED_FILE_PAGE = 100


def _graphql_string(text: str) -> str:
    """One GraphQL string literal for `text`: JSON's quoting
    is GraphQL's for the escapes both share, so the literal
    is json's encoding of the string."""
    return json.dumps(text)


def _graphql_board_query(
    rm: Roadmap, cited: list[int], repo: str = ""
) -> str:
    """The one scoped request's text: a span per declared
    group (its labelled issues, one page), and a node per
    cited issue carrying its record, its body and comments
    (the row evidence's read) and its closing PRs with their
    files (the closing map's read, scoped to the cited set).
    Every connection carries its pageInfo, so an answer that
    outgrew the scope says so in its own form."""
    prefix = _group_label_prefix(rm)
    parts: list[str] = []
    for idx, g in enumerate(rm.groups()):
        label = _graphql_string(f"{prefix}{g.id}")
        parts.append(
            f"g{idx}: issues(first: {_COMPOSED_GROUP_PAGE}, "
            f"labels: [{label}], states: [OPEN, CLOSED]) {{ "
            "pageInfo { hasNextPage } "
            "nodes { number state title "
            f"labels(first: {_COMPOSED_LABEL_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { name } } "
            "milestone { title } } }"
        )
    for num in cited:
        parts.append(
            f"i{num}: issue(number: {num}) {{ "
            "number state title "
            f"labels(first: {_COMPOSED_LABEL_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { name } } "
            "milestone { title } body "
            f"comments(first: {_COMPOSED_COMMENT_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { body } } "
            f"closedByPullRequestsReferences(first: {_COMPOSED_CLOSER_PAGE}) {{ "
            "pageInfo { hasNextPage } "
            "nodes { number state createdAt "
            f"files(first: {_COMPOSED_FILE_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { path } } } } }"
        )
    owner, _, name = repo.partition("/")
    return (
        "query { repository(owner: "
        + _graphql_string(owner)
        + ", name: "
        + _graphql_string(name)
        + ") { "
        + " ".join(parts)
        + " } }"
    )


def _graphql_record(node: object) -> tuple[int, dict] | None:
    """One GraphQL issue node → the board record every read
    in this module carries ({state, labels, title,
    milestone}), the `_issue_record` shape read off the
    GraphQL form of the same fields."""
    if not isinstance(node, dict):
        return None
    number = node.get("number")
    if not isinstance(number, int):
        return None
    labels: set[str] = set()
    conn = node.get("labels")
    if isinstance(conn, dict):
        for lab in conn.get("nodes") or []:
            if isinstance(lab, dict) and isinstance(lab.get("name"), str):
                labels.add(lab["name"])
    milestone = node.get("milestone")
    return number, {
        "state": str(node.get("state") or ""),
        "labels": labels,
        "title": str(node.get("title") or ""),
        "milestone": (
            str(milestone.get("title") or "")
            if isinstance(milestone, dict) else ""
        ),
    }


def _connection_overflow(conn: object) -> bool:
    """Whether a GraphQL connection in the scoped answer
    reports a next page — the board outgrew the scope at
    that span, stated in the answer's own form."""
    if not isinstance(conn, dict):
        return True
    page = conn.get("pageInfo")
    if not isinstance(page, dict):
        return True
    return bool(page.get("hasNextPage"))


def _read_board_composed(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[tuple | None, str]:
    """The composed board read: (the `_read_board` tuple,
    "") when the scoped form serves — the success tuple, or
    the degradation tuple when a cited issue the board does
    not have makes the read partial in the standing sense —
    and (None, why) when the scoped form cannot stand: the
    request did not answer, or a span outgrew its page. A
    repo that cannot be inferred and a missing `gh` answer
    (None, ""): the standing read produces that degradation
    in its own words, and no second wording stands here.
    A malformed --repo refuses, as the standing read's does."""
    repo = str(opts.get("repo") or "")
    if repo:
        if not REPO_RE.fullmatch(repo):
            raise _Refused(
                f"--repo is {repo!r}; a repo is owner/name "
                "(e.g. --repo ViraXVespa/GameRight)."
            )
    else:
        inferred = _repo_from_origin(root)
        if inferred is None:
            return None, ""
        repo = inferred
    if not _gh_on_path():
        return None, ""
    cited = sorted({n for it in rm.items for n in it.cited_issues})
    query = _graphql_board_query(rm, cited, repo)
    resp = _gh_json("api", "graphql", "-f", f"query={query}")
    if not isinstance(resp, dict):
        return None, "the scoped request did not answer"
    data = resp.get("data")
    repository = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository, dict):
        return None, "the scoped request did not answer"
    # An error standing on a cited issue's own alias is that
    # issue answering null — the board does not have it, the
    # standing read's unreadable case. Any other error
    # declines the scoped form whole.
    null_aliases: set[str] = set()
    for err in resp.get("errors") or []:
        if not isinstance(err, dict):
            return None, "the scoped request did not answer"
        path = err.get("path")
        if (
            isinstance(path, list) and len(path) == 2
            and path[0] == "repository"
            and isinstance(path[1], str)
            and path[1].startswith("i")
            and path[1][1:].isdigit()
        ):
            null_aliases.add(path[1])
        else:
            return None, "the scoped request did not answer"
    groups = rm.groups()
    for idx in range(len(groups)):
        if _connection_overflow(repository.get(f"g{idx}")):
            return None, "the board outgrew the scoped form"
    records: dict[int, dict] = {}
    for idx in range(len(groups)):
        conn = repository[f"g{idx}"]
        for node in conn.get("nodes") or []:
            rec = _graphql_record(node)
            if rec is not None:
                records[rec[0]] = rec[1]
            if _connection_overflow(
                node.get("labels") if isinstance(node, dict) else None
            ):
                return None, "the board outgrew the scoped form"
    predictions: dict[int, roadmap_rows.Prediction | None] = {}
    closing: dict[int, tuple[int, list[str]]] = {}
    unreadable: list[Item] = []
    for num in cited:
        node = repository.get(f"i{num}")
        if node is None or f"i{num}" in null_aliases:
            for it in rm.items:
                if num in it.cited_issues and it not in unreadable:
                    unreadable.append(it)
            continue
        if not isinstance(node, dict):
            return None, "the scoped request did not answer"
        if (
            _connection_overflow(node.get("labels"))
            or _connection_overflow(node.get("comments"))
            or _connection_overflow(
                node.get("closedByPullRequestsReferences")
            )
        ):
            return None, "the board outgrew the scoped form"
        rec = _graphql_record(node)
        if rec is not None and rec[0] not in records:
            records[rec[0]] = rec[1]
        comments = [
            str(c.get("body") or "")
            for c in (node.get("comments") or {}).get("nodes") or []
            if isinstance(c, dict)
        ]
        predictions[num] = roadmap_rows.find_prediction(
            str(node.get("body") or ""), comments
        )
        closers = [
            pr
            for pr in (
                node.get("closedByPullRequestsReferences") or {}
            ).get("nodes") or []
            if isinstance(pr, dict) and pr.get("state") == "MERGED"
        ]
        if closers:
            winner = min(
                closers,
                key=lambda pr: (
                    str(pr.get("createdAt") or ""),
                    pr.get("number") or 0,
                ),
            )
            files_conn = winner.get("files")
            if _connection_overflow(files_conn):
                return None, "the board outgrew the scoped form"
            closing[num] = (
                winner.get("number") or 0,
                [
                    str(f.get("path"))
                    for f in files_conn.get("nodes") or []
                    if isinstance(f, dict) and f.get("path")
                ],
            )
    if unreadable:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in unreadable
        )
        return (None, "", (
            f"the issue(s) cited by {names} could not be read on "
            f"{repo} through `gh` — the issue(s) may not exist"
        ), None), ""
    bundle = {
        "predictions": predictions,
        "closing_prs": closing,
        "read_report": {
            "form": "scoped",
            "groups": len(groups),
            "records": len(records),
            "cited": len(cited),
            "closing": len(closing),
        },
    }
    return (records, repo, "", bundle), ""


def _board_read_line(report: dict) -> str:
    """The derivation's board line: the read that served,
    stated with its span — the scoped form in one request
    with its counts, the standing form named with the reason
    the scoped form did not serve."""
    if report.get("form") == "scoped":
        return (
            "board read in one scoped request: "
            f"{report['groups']} group span(s), "
            f"{report['records']} issue record(s), "
            f"{report['cited']} cited issue(s) with their "
            f"evidence, {report['closing']} of them closed "
            "by a merged PR (issue #1717)"
        )
    return (
        "board read in the standing many-request form: "
        f"{report.get('declined', 'the scoped form did not serve')} "
        "(issue #1717)"
    )


def _claimed_by_issue(named: list[Item]) -> dict[int, Item]:
    """Issue number → the item citing it, for every number the
    `issue:` fields name (an item citing several issues claims
    each of them). This is the exclusive tie: the label checks
    reason about the field citation, whose advice is about the
    `issue:` field itself."""
    claimed: dict[int, Item] = {}
    for it in named:
        for num in it.issues:
            claimed[num] = it
    return claimed


def _claimed_by_citation(items: list[Item]) -> dict[int, Item]:
    """Issue number → an item that cites it by ANY shape — the
    `issue:` field or an "also cites" clause. For the questions
    where a prose citation claims an issue exactly as a field
    does: whether a labelled issue is claimed at all (the drift
    read's unclaimed test, sync's import test). A number several
    items also-cite maps to the last of them; the map answers
    "claimed?", not "whose?"."""
    claimed: dict[int, Item] = {}
    for it in items:
        for num in it.cited_issues:
            claimed[num] = it
    return claimed


# ---------------------------------------------------------------------------
# derivation — item state read off the board (#260): a cited item's
# state is computed from its issues' live states at generation
# time; the stored `status:` is the offline fallback and the
# manual items' declared state, never the authority for a cited
# item. The read is the drift read's universe and discipline.
# ---------------------------------------------------------------------------


def _derived_status(states: list[str]) -> str:
    """One cited item's state from its issues' live states: done
    when every cited issue is closed, in-progress when some are
    closed, planned when none is."""
    if states and all(s == "CLOSED" for s in states):
        return "done"
    if any(s == "CLOSED" for s in states):
        return "in-progress"
    return "planned"


# The lifecycle's order, for the ahead comparison (#757): a
# stored status stands ahead of a derived one when it sits
# further along this order.
_STATUS_RANK = {
    "planned": 0,
    "in-progress": 1,
    "pending-verification": 2,
    "done": 3,
}


def _derived(it: Item, board: str) -> bool:
    """Whether a cited item's stored status stands ahead of
    the board's derivation on its `ahead:` stated evidence
    (#757): the item carries the mark with its evidence, the
    stored status sits further along the lifecycle than the
    state its issues derive, and the stored status is not
    `done` — done is the board's word alone, so a stored
    done over an open cited issue is never settled by the
    stated evidence (it stays the divergence, and the conflict
    the sync action names)."""
    if not it.ahead.strip() or it.status == "done":
        return False
    return _STATUS_RANK[it.status] > _STATUS_RANK[board]


def _prediction_json(pred) -> dict | None:
    """One recorded prediction as snapshot JSON — or None,
    the prediction the issue does not carry, which the
    snapshot records as faithfully as a carried one."""
    if pred is None:
        return None
    return {
        "kind": pred.kind,
        "slug": pred.slug,
        "satellites": list(pred.satellites),
        "reason": pred.reason,
        "source": pred.source,
    }


def _prediction_from_json(raw) -> "roadmap_rows.Prediction | None":
    """A snapshot's prediction entry back into its record —
    None for a recorded absence, and None for an entry in no
    readable shape (which then reads as an absence, the same
    degradation a view that cannot be read produces live)."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        return None
    return roadmap_rows.Prediction(
        kind=str(raw.get("kind") or ""),
        slug=str(raw.get("slug") or ""),
        satellites=tuple(
            str(s) for s in raw.get("satellites") or []
        ),
        reason=str(raw.get("reason") or ""),
        source=str(raw.get("source") or ""),
    )


def _board_snapshot_text(
    repo: str,
    records: dict[int, dict],
    extras: dict | None = None,
) -> str:
    """The board snapshot's JSON: one board read, held still —
    the repo, every read issue's record (state, labels, title,
    milestone) under its number, and — since issue #1676 —
    the read's other two legs under the same stillness: each
    cited issue's recorded prediction (the row evidence's
    body-and-comments read, distilled) and the closing-PR map
    (or null, when that read did not run). A snapshot holding
    only the records is a partial read to a derivation that
    needs all three, and the reader names it so."""
    data: dict = {
        "repo": repo,
        "records": {
            str(num): {
                "state": rec["state"],
                "labels": sorted(rec["labels"]),
                "title": rec["title"],
                "milestone": rec["milestone"],
            }
            for num, rec in sorted(records.items())
        },
    }
    if extras is not None:
        data["evidence"] = {
            str(num): _prediction_json(pred)
            for num, pred in sorted(extras["predictions"].items())
        }
        prs = extras["closing_prs"]
        data["closing_prs"] = (
            None
            if prs is None
            else {
                str(num): [pr_num, list(files)]
                for num, (pr_num, files) in sorted(prs.items())
            }
        )
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def _read_board_snapshot(
    rm: Roadmap, path: str,
) -> tuple[dict[int, dict] | None, str, str, dict | None]:
    """(records, repo, "", the evidence bundle) read from a
    board snapshot file instead of the live board — or
    (None, "", reason, None) when the snapshot cannot stand
    as a whole read. The snapshot is one earlier live read,
    captured by `--board-records-out`; standing on it is what
    lets a run's repeated derivations (the auto-render's two
    passes) read the ONE board the run started from, so a
    board that moves mid-run is the next run's news rather
    than a render that cannot settle (issue #1257). The
    bundle is the read's other two legs — every cited
    issue's recorded prediction and the closing-PR map —
    held under the same stillness since issue #1676, when
    the census found those legs re-read live on every pass
    and costing nearly the whole board read a second time.
    A cited issue the snapshot carries no record or no
    evidence for degrades the derivation exactly as a
    partial live read does: a partial read is no read,
    named."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, "", (
            f"the board snapshot at {path} could not be read "
            "as JSON — it is not a snapshot `--board-records-out` "
            "wrote, or it is not there"
        ), None
    if not isinstance(data, dict) or not isinstance(
        data.get("records"), dict
    ):
        return None, "", (
            f"the board snapshot at {path} carries no records "
            "object — it is not a snapshot `--board-records-out` "
            "wrote"
        ), None
    repo = str(data.get("repo") or "")
    records: dict[int, dict] = {}
    for key, rec in data["records"].items():
        if not isinstance(rec, dict):
            continue
        try:
            num = int(key)
        except (TypeError, ValueError):
            continue
        labels = rec.get("labels") or []
        records[num] = {
            "state": str(rec.get("state") or ""),
            "labels": {
                str(name) for name in labels if isinstance(name, str)
            },
            "title": str(rec.get("title") or ""),
            "milestone": str(rec.get("milestone") or ""),
        }
    missing = [
        it for it in rm.items
        if any(num not in records for num in it.cited_issues)
    ]
    if missing:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in missing
        )
        return None, "", (
            f"the board snapshot at {path} carries no record "
            f"for the issue(s) cited by {names} — a snapshot "
            "stands for the board it read, and a citation "
            "outside it is a partial read"
        ), None
    if "evidence" not in data or "closing_prs" not in data:
        return None, "", (
            f"the board snapshot at {path} carries no row "
            "evidence and no closing-PR read — it was captured "
            "before those legs joined the one board read "
            "(issue #1676), so it cannot stand for a whole "
            "derivation. Capture it again with "
            "`--board-records-out`."
        ), None
    evidence_raw = data["evidence"]
    if not isinstance(evidence_raw, dict):
        return None, "", (
            f"the board snapshot at {path} carries its row "
            "evidence in no readable shape — it is not a "
            "snapshot `--board-records-out` wrote"
        ), None
    predictions: dict[int, roadmap_rows.Prediction | None] = {}
    for key, raw in evidence_raw.items():
        try:
            num = int(key)
        except (TypeError, ValueError):
            continue
        predictions[num] = _prediction_from_json(raw)
    missing_evidence = [
        it for it in rm.items
        if any(num not in predictions for num in it.cited_issues)
    ]
    if missing_evidence:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})"
            for it in missing_evidence
        )
        return None, "", (
            f"the board snapshot at {path} carries no row "
            f"evidence for the issue(s) cited by {names} — a "
            "snapshot stands for the board it read, and a "
            "citation outside it is a partial read"
        ), None
    prs_raw = data["closing_prs"]
    closing_prs: dict[int, tuple[int, list[str]]] | None = None
    if isinstance(prs_raw, dict):
        closing_prs = {}
        for key, entry in prs_raw.items():
            try:
                num = int(key)
            except (TypeError, ValueError):
                continue
            if (
                isinstance(entry, list) and len(entry) == 2
                and isinstance(entry[0], int)
                and isinstance(entry[1], list)
            ):
                closing_prs[num] = (
                    entry[0],
                    [str(p) for p in entry[1]],
                )
    bundle = {"predictions": predictions, "closing_prs": closing_prs}
    return records, repo, "", bundle


def _read_board(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str, str, dict | None]:
    """(records, repo, "", the evidence bundle) — the live
    record (state, labels, title) of every issue the roadmap's
    items cite, the repo they were read from, and — when the
    read stood on a snapshot — the bundle the snapshot held
    (each cited issue's recorded prediction and the
    closing-PR map), for the derivation's area axes to stand
    on without a second read. A live read's bundle is None:
    its area axes make their own reads, and the caller
    captures the whole — records and bundle together — into
    the snapshot when `--board-records-out` names one (the
    write stands in `_derive`, after the area axes have read,
    since issue #1676). Or (None, "", reason, None) when the
    board cannot be read whole. The read is `_read_universe`
    itself (the drift read's universe: group labels plus the
    issues items name), so derivation stands on exactly the
    read `issues` and `sync` already trust. A partial read is
    no read: a cited issue that could not be read degrades the
    whole derivation, with the reason named.

    Two opts pin the read to one board (issue #1257):
    `--board-records <file>` reads the whole board — records,
    evidence, closing PRs — from a snapshot file instead of
    the live board, and `--board-records-out <file>` writes
    the board a live derivation just read to a snapshot file,
    for a later read to stand on."""
    records, repo, reason, bundle, _line = _read_board_full(
        root, rm, opts
    )
    return records, repo, reason, bundle


def _read_board_full(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str, str, dict | None, str]:
    """`_read_board` with the read's own provenance line:
    (records, repo, reason, bundle, board line) — the line
    states which form of the gather served and its span
    (issue #1717), and stands empty when the read stood on
    a snapshot, a form the caller named itself.

    A live read tries the composed scoped form first
    (`_read_board_composed`): one request for the whole
    gather. When the scoped form cannot stand — the board
    outgrew its scope, or the request did not answer — the
    standing many-request read below serves instead, and
    the line names the fallback and its reason; the board
    the derivation stands on is the same either way."""
    snapshot = str(opts.get("board_records") or "")
    if snapshot:
        records, repo, reason, bundle = _read_board_snapshot(
            rm, snapshot
        )
        return records, repo, reason, bundle, ""
    composed, declined = _read_board_composed(root, rm, opts)
    if composed is not None:
        records, repo, reason, bundle = composed
        line = ""
        if bundle is not None and "read_report" in bundle:
            line = _board_read_line(bundle["read_report"])
        return records, repo, reason, bundle, line
    captured: list[str] = []

    def info(lines: list[str], repo: str = "") -> Found:
        captured.extend(lines)
        return Found(lines=lines, status="INFO", fields={})

    got = _read_universe(root, rm, opts, "derivation", "", info)
    if isinstance(got, Found):
        line = captured[0] if captured else "the GitHub read did not run"
        reason = line.removesuffix(" The derivation was not run.")
        return None, "", reason.rstrip(), None, ""
    repo, known, unreadable = got
    if unreadable:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in unreadable
        )
        return None, "", (
            f"the issue(s) cited by {names} could not be read on "
            f"{repo} through `gh` — the issue(s) may not exist"
        ), None, ""
    line = ""
    if declined:
        line = _board_read_line(
            {"form": "standing", "declined": declined}
        )
    return known, repo, "", None, line


def _read_issue_records(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str]:
    """(records, "") — `_read_board` without the repo: the
    live record of every issue the roadmap's items cite, or
    (None, reason) when the board cannot be read whole."""
    records, _repo, reason, _bundle = _read_board(root, rm, opts)
    return records, reason


def _read_issue_states(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, str] | None, str]:
    """(states, "") — the live state of every issue the roadmap's
    items cite — or (None, reason) when the board cannot be read
    whole. `_read_issue_records` with the labels stripped: the
    state-only view the state derivation was first built on."""
    records, reason = _read_issue_records(root, rm, opts)
    if records is None:
        return None, reason
    return {num: rec["state"] for num, rec in records.items()}, ""


def _load_codemap(root: Path) -> list[codemap.Row] | None:
    """The tree's code-map rows, or None when the tree carries
    no design/code-map.md — the row axis's own absence, which
    degrades the axis (named on the output) rather than the
    derivation."""
    path = tree_path(root, CODEMAP_REL)
    if not path.is_file():
        return None
    try:
        return codemap.parse_rows(path.read_text(encoding="utf-8"))
    except OSError:
        return None


def _load_doors(
    root: Path,
) -> tuple[
    list[roadmap_doors.Door],
    tuple[str, ...],
    tuple[roadmap_doors.ExternalSystem, ...],
    list[str],
    str,
]:
    """(doors, doorless systems, external systems, declaration
    problems, reason) — the tree's doors from
    design/routes.yaml, read through core's routes reader
    (the one subset parser every routes consumer shares).
    The reason is "" when the file parsed; when it is absent
    or unreadable the doors come back empty and the reason
    names why, in plain words — the door axis degrades on it
    the way the row axis degrades on a missing code-map."""
    path = tree_path(root, ROUTES_REL)
    if not path.is_file():
        return [], (), (), [], f"no {ROUTES_REL} in this tree"
    data, problem = read_routes(path)
    if data is None:
        return [], (), (), [], problem
    doors, problems = roadmap_doors.parse_doors(data)
    doorless, doorless_problems = roadmap_doors.parse_doorless(data)
    external, external_problems = roadmap_doors.parse_external(data)
    return (
        doors,
        doorless,
        external,
        problems + doorless_problems + external_problems,
        "",
    )


def _load_join(
    root: Path,
) -> tuple[roadmap_doors.Join | None, list[roadmap_doors.Door]]:
    """(join, doors) for the tree's declared row→door join:
    the join built from the routes data and the code-map, or
    None when either record is missing or the routes file
    cannot be read — a tree without the records has no join
    to consult, which is a different fact from a declared
    join with problems (the Join object carries those)."""
    map_rows = _load_codemap(root)
    if not map_rows:
        return None, []
    doors, doorless, external, problems, reason = _load_doors(root)
    if reason:
        return None, []
    return (
        roadmap_doors.build_join(
            doors, doorless, map_rows, problems, external
        ),
        doors,
    )


def _read_closing_prs(
    repo: str,
) -> dict[int, tuple[int, list[str]]] | None:
    """issue number → (PR number, its file paths) for every
    merged PR that closes an issue, in ONE read — the measured
    half of the row axis. None when the read cannot run (the
    axis degrades to predicted-only, named on the output)."""
    try:
        raw = _gh_json(
            "pr", "list", "--repo", repo, "--state", "merged",
            "--limit", "1000", "--json",
            "number,files,closingIssuesReferences",
        )
    except Exception:
        return None
    if not isinstance(raw, list):
        return None
    out: dict[int, tuple[int, list[str]]] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        files = [
            f["path"] for f in entry.get("files") or []
            if isinstance(f, dict) and f.get("path")
        ]
        for ref in entry.get("closingIssuesReferences") or []:
            if isinstance(ref, dict) and isinstance(ref.get("number"), int):
                out[ref["number"]] = (entry.get("number") or 0, files)
    return out


def _row_evidence(
    repo: str,
    nums: list[int],
    records: dict[int, dict],
    map_rows: list[codemap.Row] | None,
    prs: dict[int, tuple[int, list[str]]] | None,
    *,
    predictions: dict[int, "roadmap_rows.Prediction | None"] | None = None,
) -> dict[int, roadmap_rows.IssueRow]:
    """Each cited issue's row evidence: its `row:` cache label
    (from the board record), its recorded prediction (one view
    read per issue — body plus comments), and its measured row
    (from its closing PR's files, when the PR read ran, the
    issue has one, and a code-map stands to measure against).
    A view that cannot be read leaves the prediction absent —
    the miss report never calls an unreadable record a
    missing one.

    The views fetch concurrently, keyed by number (issue
    #1676). When `predictions` stands — the derivation is
    standing on a board snapshot — the recorded predictions
    come from the snapshot instead and no view is read at
    all: the snapshot is the one board read, whole."""
    views: dict[int, object] = {}
    if predictions is None:
        def _view(num):
            return _gh_json(
                "issue", "view", str(num), "--repo", repo,
                "--json", "body,comments",
            )

        views = {
            num: raw
            for num, raw in zip(nums, _read_concurrently(_view, nums))
        }
    out: dict[int, roadmap_rows.IssueRow] = {}
    for num in nums:
        ev = roadmap_rows.IssueRow(num=num)
        for name in records.get(num, {}).get("labels", set()):
            if name.startswith("row:") and len(name) > 4:
                ev.label_slug = name[4:]
        if predictions is not None:
            ev.prediction = predictions.get(num)
        else:
            view = views.get(num)
            if isinstance(view, dict):
                comments = [
                    c.get("body") or ""
                    for c in view.get("comments") or []
                    if isinstance(c, dict)
                ]
                ev.prediction = roadmap_rows.find_prediction(
                    view.get("body") or "", comments
                )
        if prs is not None and num in prs and map_rows:
            pr_num, files = prs[num]
            ev.pr = pr_num
            slug, sats = roadmap_rows.measured_row(files, map_rows)
            ev.measured_slug = slug
            ev.measured_satellites = sats
        out[num] = ev
    return out


@dataclass
class Derivation:
    """One derivation attempt's outcome: the roadmap to render
    (derived when live, the source itself when not), whether the
    board was read, the degradation reason when it was not, and
    the items whose derived state differs from the stored one.
    `stated` is the #757 class: (item id, the board's
    derived status) for every item whose stored status stands
    ahead of that derivation on its `ahead:` stated evidence —
    those items render at their stored status, and they are
    named apart from `changed` wherever the two classes are
    reported, because their divergence is standing and named,
    not a lag the sync bridge remedies.
    `labels` is the label layer (#465): per cited item, the
    taxonomy labels its issues agree on, its triage state and
    its gate — empty when the board was not read, so a surface
    rendering labels from a non-live derivation renders none
    and leans on the derivation note to say so. `disputed`
    names the items carrying a disputed label family. `rows`
    is the derived row axis (#465 as re-keyed): per cited
    item, its derived system row and the kinds the evidence
    came in; `row_note` names the axis's own degradation when
    it could not run whole (no code-map, or the merged-PR read
    failed) — the axis degrades by naming itself, never by
    silently blanking. `doors` is the derived door axis
    (#469): per cited item, its derived door (doc-shaped
    items) and the exception class it carries when it has
    neither row nor door; `door_note` names that axis's own
    degradation (no routes file, or an unreadable one).
    `join` is the tree's declared row→door join, when its
    records stand to build one — the render's door naming
    for row items stands on it."""

    rm: Roadmap
    live: bool
    note: str = ""
    board_line: str = ""
    changed: list[str] = dc_field(default_factory=list)
    derived: list[tuple[str, str]] = dc_field(
        default_factory=list
    )
    labels: dict[str, roadmap_labels.ItemLabels] = dc_field(
        default_factory=dict
    )
    disputed: list[str] = dc_field(default_factory=list)
    rows: dict[str, roadmap_rows.ItemRow] = dc_field(default_factory=dict)
    row_note: str = ""
    doors: dict[str, roadmap_doors.ItemDoor] = dc_field(
        default_factory=dict
    )
    door_note: str = ""
    join: roadmap_doors.Join | None = None


def _cite_label(it: Item) -> str:
    """An item's citation as a short label for read reports:
    `issue 12, 13` for a field citation, `cites #728` for an
    item that cites only in prose."""
    if it.issue:
        return f"issue {it.issue}"
    return "cites " + ", ".join(f"#{n}" for n in it.cited_issues)


def _door_evidence(
    repo: str,
    cited: list[int],
    evidence: dict[int, roadmap_rows.IssueRow],
    prs: dict[int, tuple[int, list[str]]] | None,
    doors: list[roadmap_doors.Door],
) -> dict[int, roadmap_doors.IssueDoor]:
    """Each cited issue's door evidence, from the same two
    witnesses the row evidence already read: its closing PR's
    files (the measured door — the door whose design doc the
    diff amended) and its recorded prediction (the predicted
    door, from the record's `door:` exception line; any other
    exception line is the issue's exception class, not a
    door). No second read: the PR list and the issue views
    are the row axis's own."""
    out: dict[int, roadmap_doors.IssueDoor] = {}
    for num in cited:
        ev = roadmap_doors.IssueDoor(num=num)
        if prs is not None and num in prs:
            name, sats = roadmap_doors.measured_door(prs[num][1], doors)
            ev.measured_door = name
            ev.measured_satellites = sats
        pred = evidence[num].prediction
        if pred is not None and pred.kind == "none":
            ev.predicted = roadmap_doors.predicted_door(pred.reason)
            if ev.predicted is None:
                ev.exception = pred.reason
        out[num] = ev
    return out


def _derive_area(
    root: Path, rm: Roadmap, repo: str, records: dict[int, dict],
    replay: dict | None = None,
) -> tuple[
    dict[str, roadmap_rows.ItemRow], str,
    dict[str, roadmap_doors.ItemDoor], str,
    roadmap_doors.Join | None,
    dict,
]:
    """The derived area axes for every cited item — rows and
    doors — plus each axis's degradation note ("" when the
    axis ran whole), the tree's declared row→door join, and
    the evidence bundle the axes read (every cited issue's
    recorded prediction and the closing-PR map), which the
    caller captures into a board snapshot when one is being
    taken. The axes stand on the tree's code-map (rows) and
    routes file (doors) and two shared reads — the merged-PR
    read (measured rows and doors) and one view per cited
    issue (recorded predictions). When `replay` stands — the
    derivation is standing on a board snapshot — both reads
    come from the snapshot's bundle and no `gh` call is made:
    the snapshot is the one board read, whole (issue #1676).
    No code-map: the row axis is UNMEASURED and says so, while
    doors still derive (their record needs no map). No routes
    file: the door axis is UNMEASURED and says so. A failed PR
    read: both axes derive from predictions alone, and say
    so. No failure touches the state derivation — each axis
    degrades by naming itself, the way the board read does."""
    map_rows = _load_codemap(root)
    door_list, doorless, external, decl_problems, door_reason = (
        _load_doors(root)
    )
    join = None
    if map_rows:
        join = roadmap_doors.build_join(
            door_list, doorless, map_rows, decl_problems, external
        )
    cited = sorted({n for it in rm.items for n in it.cited_issues})
    if replay is not None:
        prs = replay["closing_prs"]
        evidence = _row_evidence(
            repo, cited, records, map_rows, prs,
            predictions=replay["predictions"],
        )
    else:
        prs = _read_closing_prs(repo)
        evidence = _row_evidence(repo, cited, records, map_rows, prs)
    extras = {
        "predictions": {num: evidence[num].prediction for num in cited},
        "closing_prs": prs,
    }
    rows: dict[str, roadmap_rows.ItemRow] = {}
    row_note = ""
    if map_rows is None:
        row_note = (
            f"area axis UNMEASURED: no {CODEMAP_REL} in this tree "
            "— rows not derived"
        )
    elif not map_rows:
        row_note = (
            f"area axis UNMEASURED: {CODEMAP_REL} declares no "
            "system rows — rows not derived"
        )
    else:
        rows = {
            it.id: roadmap_rows.item_row(
                [evidence[n] for n in it.cited_issues]
            )
            for it in rm.items if it.cited_issues
        }
    doors: dict[str, roadmap_doors.ItemDoor] = {}
    door_note = ""
    if door_reason:
        door_note = (
            f"door axis UNMEASURED: {door_reason} — doors not derived"
        )
    else:
        door_evidence = _door_evidence(
            repo, cited, evidence, prs, door_list
        )
        doors = {
            it.id: roadmap_doors.item_door(
                [door_evidence[n] for n in it.cited_issues]
            )
            for it in rm.items if it.cited_issues
        }
    if prs is None and rows:
        row_note = (
            "row measurement UNMEASURED: the merged-PR read did "
            "not run — rows are predicted-only"
        )
    if prs is None and doors and not door_note:
        door_note = (
            "door measurement UNMEASURED: the merged-PR read "
            "did not run — doors are predicted-only"
        )
    return rows, row_note, doors, door_note, join, extras


def _derive(root: Path, rm: Roadmap, opts: dict) -> Derivation:
    """The roadmap with cited items' states derived from the
    board. Manual items — and a roadmap citing nothing — keep
    their stored states: there is nothing to derive, so the
    result is live by construction. When the board cannot be
    read whole, the source comes back unchanged and `live` is
    False: the caller renders the fallback and names it."""
    if not any(it.cited_issues for it in rm.items):
        return Derivation(rm=rm, live=True)
    from gameright.core import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem is None and posture.source_control != "github":
        # The posture's stored fallback (issue #944): under
        # a non-GitHub source-control posture the board is
        # not read at all — the stored states stand, named
        # as the fallback in the derivation's own idiom.
        return Derivation(
            rm=rm, live=False,
            note=(
                "the tree's source-control posture is "
                f"{posture.source_control} (recorded in "
                "SETUP_NOTES.md), so the board is not read "
                "from GitHub — the stored states stand"
            ),
        )
    records, repo, reason, bundle, board_line = _read_board_full(
        root, rm, opts
    )
    if records is None:
        return Derivation(rm=rm, live=False, note=reason)
    rows, row_note, doors, door_note, join, extras = _derive_area(
        root, rm, repo, records, replay=bundle
    )
    capture = str(opts.get("board_records_out") or "")
    if capture and not str(opts.get("board_records") or ""):
        # The snapshot is written here, not in the board read:
        # since issue #1676 it holds the whole board read —
        # the records and the area axes' evidence together —
        # and the evidence exists only once the axes have read.
        try:
            Path(capture).write_text(
                _board_snapshot_text(repo, records, extras),
                encoding="utf-8",
            )
        except OSError:
            return Derivation(
                rm=rm, live=False,
                note=(
                    f"the board snapshot could not be written to "
                    f"{capture} — a capture that fails leaves no "
                    "board for a later read to stand on, so the "
                    "derivation does not proceed on an unrecorded one"
                ),
            )
    states = {num: rec["state"] for num, rec in records.items()}
    items: list[Item] = []
    changed: list[str] = []
    derived: list[tuple[str, str]] = []
    labels: dict[str, roadmap_labels.ItemLabels] = {}
    disputed: list[str] = []
    for it in rm.items:
        if not it.cited_issues:
            items.append(it)
            continue
        board = _derived_status(
            [states[num] for num in it.cited_issues]
        )
        # A stated item (#757) renders at its stored
        # status, so the label layer reads the state the
        # surfaces will carry, not the derivation it stands
        # ahead of; the board's done still outranks every
        # label, and a stated evidence never presents done.
        honored = _derived(it, board)
        labels[it.id] = roadmap_labels.item_labels(
            [records[num]["labels"] for num in it.cited_issues],
            it.cited_issues, it.status if honored else board,
            it.needs,
        )
        if labels[it.id].disputed:
            disputed.append(it.id)
        if honored:
            derived.append((it.id, board))
            items.append(it)
            continue
        derived_status = board
        if derived_status == it.status:
            items.append(it)
            continue
        fields = dict(it.fields)
        fields["status"] = derived_status
        items.append(Item(fields=fields, spans=it.spans,
                          start=it.start, end=it.end))
        changed.append(it.id)
    return Derivation(
        rm=Roadmap(
            pillars=rm.pillars, milestones=rm.milestones, items=items,
            section_lines=rm.section_lines, mode_value=rm.mode_value,
            start=rm.start, deadline=rm.deadline, top_lines=rm.top_lines,
        ),
        live=True, changed=changed, derived=derived,
        labels=labels, disputed=disputed,
        rows=rows, row_note=row_note,
        doors=doors, door_note=door_note, join=join,
        board_line=board_line,
    )


def _do_capture(root: Path, rm: Roadmap, opts: dict) -> Found:
    """The capture action (issue #1717): read the board —
    in the composed scoped form when it stands — and write
    the whole read (records, evidence, closing PRs) to the
    snapshot `--board-records-out` names, rendering nothing.
    The act `setup generate`'s gate stands on: the capture
    is the roadmap surface's board input, taken once, in one
    request, so the gate can price the surface's inputs
    before any render runs. A roadmap citing nothing has no
    board to capture and says so; a board that cannot be
    read whole captures nothing and names why — the INFO
    degradation form every board read in this module uses,
    with `captured` at 0 in the fields either way it fails."""
    out = str(opts.get("board_records_out") or "")
    if not out:
        return _fail(
            [
                "the capture writes a board snapshot, and "
                "--board-records-out names no file for it. "
                "Name the snapshot file, then run the act again."
            ],
            action="capture", changed=0,
        )
    if not any(it.cited_issues for it in rm.items):
        return Found(
            lines=[
                "The roadmap cites no issues, so there is no "
                "board to capture: a derivation over it reads "
                "nothing, and no snapshot stands."
            ],
            status="PASS",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    from gameright.core import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem is None and posture.source_control != "github":
        return Found(
            lines=[
                "The tree's source-control posture is "
                f"{posture.source_control} (recorded in "
                "SETUP_NOTES.md), so the board is not read "
                "from GitHub and no snapshot stands."
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    records, repo, reason, bundle, board_line = _read_board_full(
        root, rm, opts
    )
    if records is None:
        return Found(
            lines=[
                f"The board could not be read whole, so no "
                f"snapshot stands: {reason}"
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    _rows, _rn, _doors, _dn, _join, extras = _derive_area(
        root, rm, repo, records, replay=bundle
    )
    try:
        Path(out).write_text(
            _board_snapshot_text(repo, records, extras),
            encoding="utf-8",
        )
    except OSError:
        return Found(
            lines=[
                f"The board snapshot could not be written to "
                f"{out}, so no snapshot stands."
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    lines = []
    if board_line:
        lines.append(board_line[0].upper() + board_line[1:] + ".")
    lines.append(
        f"Board snapshot written to {out}: "
        f"{len(records)} issue record(s), "
        f"{len(extras['predictions'])} cited issue(s) with "
        f"evidence, {len(extras['closing_prs'] or {})} closing "
        "PR(s) in the map."
    )
    report = (bundle or {}).get("read_report") or {}
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "action": "capture",
            "captured": 1,
            "records": len(records),
            "cited": len(extras["predictions"]),
            "requests": 1 if report.get("form") == "scoped" else "",
            "form": str(report.get("form") or "standing"),
        },
    )


def _derivation_line(d: Derivation, cited: int) -> str | None:
    """The provenance line a generation surface prints about the
    state it just rendered: that the board was read (and where
    it disagrees with the stored fallback), or that it could not
    be and the state shown is source-state, UNMEASURED. None
    when the roadmap cites nothing — there is nothing to derive
    and nothing to confess."""
    if not cited:
        return None
    if d.live:
        parts: list[str] = []
        if d.changed:
            parts.append(
                f"{len(d.changed)} item(s) differ from the source's "
                f"stored status ({', '.join(d.changed)})"
            )
        if d.derived:
            ids = ", ".join(iid for iid, _board in d.derived)
            parts.append(
                f"{len(d.derived)} item(s) stand ahead of the "
                f"board's derivation on their `ahead:` "
                f"stated evidence ({ids}) — their stored status is "
                "the state the surfaces carry"
            )
        if parts:
            line = (
                "state derived live from GitHub issues: "
                + "; ".join(parts)
            )
        else:
            line = (
                "state derived live from GitHub issues: every cited "
                "item's derived state agrees with the source"
            )
        if d.disputed:
            line += (
                f"; {len(d.disputed)} item(s) carry disputed label "
                f"families ({', '.join(d.disputed)}) — `issues` "
                "names the disagreements"
            )
        return line
    return (
        f"state NOT derived: {d.note}; the state shown is the "
        "source's stored status — source-state, UNMEASURED "
        "against the board"
    )


def _row_axis_line(d: Derivation, cited: int) -> str | None:
    """The row axis's own provenance line, printed beside the
    state derivation line: the axis names its degradation
    itself (no code-map, or measurement unread) rather than
    blanking silently. None when the axis ran whole, when
    nothing is cited, or when the board itself was not read —
    the state line already names that failure for every axis."""
    if not cited or not d.live or not d.row_note:
        return None
    return d.row_note


def _door_axis_line(d: Derivation, cited: int) -> str | None:
    """The door axis's own provenance line, printed beside
    the row axis's: the axis names its degradation itself
    (no routes file, an unreadable one, or measurement
    unread) rather than blanking silently. None under the
    same conditions as the row axis's line."""
    if not cited or not d.live or not d.door_note:
        return None
    return d.door_note


def _citation_what(it: Item) -> str:
    """How an item names what it cites — its ``issue:`` field's
    number, or its prose citations. The phrase the drift read
    and sync both use for an item whose issues could not be
    read."""
    if it.issue:
        return f"issue #{it.issue}"
    return "cites " + ", ".join(f"#{n}" for n in it.cited_issues)


def _whole_citations(rm: Roadmap, known: dict, unreadable: list):
    """Yield (item, cited, states) for each item whose WHOLE
    citation was read — every cited number has a known state.
    Items citing nothing, items themselves unreadable, and
    items with a partially-read citation are skipped: the drift
    read and the sync pull judge by the same whole-citation
    rule, so the rule lives here once."""
    unreadable_ids = {it.id for it in unreadable}
    for it in rm.items:
        cited = it.cited_issues
        if not cited or it.id in unreadable_ids:
            continue
        states = [known[n]["state"] for n in cited if n in known]
        if len(states) != len(cited):
            continue
        yield it, cited, states


def _taxonomy_sweep(repo: str, known: dict[int, dict]) -> str | None:
    """One unfiltered issue read, merged into `known`: the
    issues the group-label universe cannot see — the ones
    carrying only taxonomy labels (#465), or no label at all.
    The drift read's unclaimed-by-family report stands on this
    read; without it, an issue born with neither a citation nor
    a group label is invisible to every report. Returns None
    when the read ran, else the reason it did not (the caller
    names the gap on the report rather than passing silently
    over partial coverage). One read, capped at 1000 issues
    like the labelled reads."""
    try:
        raw = _gh_json(
            "issue", "list", "--repo", repo, "--state", "all",
            "--limit", "1000", "--json", "number,state,labels,title,milestone",
        )
    except Exception:
        raw = None
    if not isinstance(raw, list):
        return "the unfiltered issue read failed"
    for entry in raw:
        rec = _issue_record(entry)
        if rec is not None and rec[0] not in known:
            known[rec[0]] = rec[1]
    return None


def _read_milestones(repo: str):
    """The repo's GitHub milestones (number, title, state) through
    `gh api` — the native field's board side (#836) — or None when
    the read cannot run, the callers degrading the way the taxonomy
    sweep degrades: the axis is named uncovered, never silently
    passed over. One read, capped at 100 like the API's own page."""
    try:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones?state=all&per_page=100"
        )
    except Exception:
        raw = None
    if not isinstance(raw, list):
        return None
    out = []
    for entry in raw:
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("number"), int)
            and isinstance(entry.get("title"), str)
        ):
            out.append(roadmap_milestones.BoardMilestone(
                number=entry["number"],
                title=entry["title"],
                state=str(entry.get("state") or ""),
            ))
    return out


def _milestone_claims(rm: Roadmap) -> dict[int, tuple[str, str]]:
    """Issue number → (item id, group id) for every issue an
    item's `issue:` field cites: the roadmap's tie the native
    milestone field is assigned from (#836). The group id is ""
    for a holding-pen item — a citation with no group tie."""
    claims: dict[int, tuple[str, str]] = {}
    for it in rm.items:
        gid = rm.group_id_of(it)
        for num in it.issues:
            claims[num] = (it.id, gid)
    return claims


def _do_issues(root: Path, rm: Roadmap, opts: dict) -> Found:
    got = _read_universe(root, rm, opts, "drift read", "", _issues_info)
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    prefix = _group_label_prefix(rm)
    noun = rm.group_noun
    named = [it for it in rm.items if it.issue]
    if not known and not unreadable:
        # The #64 rule: no universe was read, so there is nothing a
        # PASS could honestly claim — say so instead.
        return _issues_info([
            f"nothing to reconcile on {repo}: no issue carries a "
            f"{prefix}<id> label and no roadmap item names an issue."
        ], repo)
    sweep_gap = _taxonomy_sweep(repo, known)
    drift: list[str] = []
    claimed = _claimed_by_issue(named)
    claimed_any = _claimed_by_citation(rm.items)
    declared = {g.id for g in rm.groups()}
    for num in sorted(known):
        rec = known[num]
        if num in claimed_any:
            continue
        for lab in sorted(
            name for name in rec["labels"]
            if name.startswith(prefix)
        ):
            gid = lab[len(prefix):]
            title = f" ({rec['title']})" if rec["title"] else ""
            if gid in declared:
                drift.append(
                    f"issue #{num}{title} carries {lab} but no roadmap item "
                    f"claims it — name it in the item it tracks "
                    f"(`issue: {num}`), or drop the label"
                )
            else:
                drift.append(
                    f"issue #{num}{title} carries {lab}, a {noun} the "
                    "roadmap does not declare, and no roadmap item claims it"
                )
    # Taxonomy labels on unclaimed issues, by family (#465):
    # the holding-pen report HQ's backfill consumes — an issue
    # carrying lane:/desk:/state: that no item claims is work
    # the roadmap has not taken up, whatever group labels it
    # also carries (those are reported above).
    for num in sorted(known):
        if num in claimed_any:
            continue
        rec = known[num]
        title = f" ({rec['title']})" if rec["title"] else ""
        for family, value in roadmap_labels.taxonomy_labels(rec["labels"]):
            drift.append(
                f"issue #{num}{title} carries {family}:{value} but "
                "no roadmap item claims it — cite it from the item "
                "it tracks (`issue: "
                f"{num}`), or drop the label"
            )
    for num in sorted(claimed):
        it = claimed[num]
        rec = known.get(num)
        if rec is None:
            continue
        glabels = sorted(
            name for name in rec["labels"]
            if name.startswith(prefix)
        )
        gid = rm.group_id_of(it)
        if gid:
            want_label = f"{prefix}{gid}"
            if want_label not in rec["labels"]:
                others = [name for name in glabels if name != want_label]
                if others:
                    drift.append(
                        f"item {it.id} names issue #{num}, which carries "
                        f"{others[0]} but not {want_label} — relabel the "
                        "issue, or move the item"
                    )
                else:
                    drift.append(
                        f"item {it.id} names issue #{num}, which does not "
                        f"carry {want_label} — label the issue, or clear "
                        "the item's `issue:`"
                    )
        else:
            for lab in glabels:
                drift.append(
                    f"issue #{num} carries {lab} but item {it.id} sits in "
                    f"the holding pen — assign the item to that {noun}, "
                    "or drop the label"
                )
    # State agreement, judged per item over its WHOLE citation —
    # the field's numbers and the "also cites" prose alike. An
    # item derives done only when every cited issue is closed, so
    # judging per issue would name drift that is not there (one
    # closed citation of several) and miss the open also-cited
    # issue that keeps a stored-done item from deriving done.
    for it, cited, states in _whole_citations(rm, known, unreadable):
        derived = _derived_status(states)
        if derived == "done" and it.status != "done":
            if len(cited) == 1:
                who = f"issue #{cited[0]} is closed"
            else:
                names = ", ".join(f"#{n}" for n in cited)
                who = f"issues {names} are closed"
            drift.append(
                f"{who}, so item {it.id} derives done, "
                f"but the source stores {it.status} — the stored status "
                "is only the offline fallback now; `sync` pulls it "
                "forward, and generation derives live either way"
            )
        elif derived != "done" and it.status == "done":
            open_num = next(
                n for n in cited if known[n]["state"] != "CLOSED"
            )
            drift.append(
                f"item {it.id} derives not-done from issue #{open_num}, "
                "which is still open, but the source stores done — "
                "close the issue, or correct the stored fallback"
            )
    # The label layer, judged per item over its whole citation
    # (#465): disputed families, partially labelled citations,
    # and `state:` labels the board's derivation contradicts.
    for it, cited, states in _whole_citations(rm, known, unreadable):
        label_sets = [known[n]["labels"] for n in cited]
        labs = roadmap_labels.item_labels(
            label_sets, cited, _derived_status(states), it.needs
        )
        drift += roadmap_labels.reconciliation_lines(
            it.id, cited, label_sets, _derived_status(states), labs
        )
    # The row axis's derivation misses (#465 as re-keyed): a
    # prediction a measurement contradicts, the `row:` cache
    # label disagreeing with — or standing without — its
    # record, a recorded row the code-map does not declare.
    # Judged per cited issue, once, however many items cite it.
    row_note = None
    map_rows = _load_codemap(root)
    if map_rows:
        valid = roadmap_rows.row_slugs(map_rows)
        prs = _read_closing_prs(repo)
        cited_nums = sorted(
            {n for it in rm.items for n in it.cited_issues if n in known}
        )
        evidence = _row_evidence(repo, cited_nums, known, map_rows, prs)
        for num in cited_nums:
            drift += roadmap_rows.miss_lines(evidence[num], valid)
        # The door axis's derivation misses (#469), judged
        # from the same evidence: a record naming a door the
        # routes file does not declare.
        door_list, _dl, _de, _dp, door_reason = _load_doors(root)
        if not door_reason:
            door_evidence = _door_evidence(
                repo, cited_nums, evidence, prs, door_list
            )
            valid_doors = {door.name for door in door_list}
            for num in cited_nums:
                drift += roadmap_doors.door_miss_lines(
                    door_evidence[num], valid_doors
                )
        if prs is None:
            row_note = (
                "note: the merged-PR read could not be read on "
                f"{repo} — prediction/measurement misses are not "
                "covered by this report"
            )
    elif map_rows is None:
        row_note = (
            f"note: no {CODEMAP_REL} in this tree — row "
            "derivation misses are not covered by this report"
        )
    for it in unreadable:
        what = _citation_what(it)
        drift.append(
            f"item {it.id} names {what}, which could not be "
            f"read on {repo} — the issue may not exist"
        )
    # The native-milestone axis (#836): the board's Milestone
    # field against the roadmap's groups and ties — a group
    # with no counterpart, a milestone no group names, an open
    # issue whose assignment differs from its tie. Judged from
    # the same universe (the sweep has merged the whole board
    # into `known` by here); an unreadable milestone list
    # degrades the axis to a note, the sweep's own discipline.
    milestone_note = None
    board_milestones = _read_milestones(repo)
    if board_milestones is None:
        milestone_note = (
            f"note: the GitHub milestone read could not be read "
            f"on {repo} — the milestone field's agreement is not "
            "covered by this report"
        )
    else:
        drift += roadmap_milestones.check_lines(
            roadmap_milestones.plan(
                [(g.id, g.title) for g in rm.groups()],
                noun,
                board_milestones,
                _milestone_claims(rm),
                known,
            ),
            noun,
        )
    sweep_note = None
    if sweep_gap is not None:
        sweep_note = (
            f"note: the taxonomy sweep could not be read on {repo} "
            f"({sweep_gap}) — issues carrying only lane:/desk:/state: "
            "labels may be missing from this report"
        )
    if drift:
        lines = [f"{len(drift)} roadmap/GitHub drift item(s) against {repo}:"]
        lines += [f"- {d}" for d in drift]
        if sweep_note:
            lines.append(sweep_note)
        if row_note:
            lines.append(row_note)
        if milestone_note:
            lines.append(milestone_note)
        return _fail(lines, repo=repo, issues=len(known), drift=len(drift))
    pass_lines = [
        f"roadmap issues ok: {len(known)} issue(s) read from {repo} — "
        f"{noun} labels, citations and states all agree"
    ]
    if sweep_note:
        pass_lines.append(sweep_note)
    if row_note:
        pass_lines.append(row_note)
    if milestone_note:
        pass_lines.append(milestone_note)
    return _pass(
        pass_lines,
        repo=repo, issues=len(known), drift=0,
    )


def _sync_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(
        lines, repo, changed=0, pulled=0, imported=0, conflicts=0
    )


def _issue_item_id(title: str, num: int, taken: set[str]) -> str:
    """A new item id for an imported issue: the title slugified to
    the kebab shape item ids take, disambiguated with the issue
    number when the slug is taken (or all the title offers)."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > 60:
        slug = slug[:60].rstrip("-")
    if not slug:
        slug = f"issue-{num}"
    candidate = slug
    step = 1
    while candidate in taken:
        step += 1
        suffix = f"-{num}" if step == 2 else f"-{num}-{step - 1}"
        candidate = slug + suffix
    return candidate


def _do_sync(root: Path, opts: dict) -> Found:
    """`sync`: pull GitHub state into the source. The one roadmap
    action that writes based on GitHub state — it only ever READS
    GitHub (the drift read's `gh` discipline) and writes the local
    source, through the same in-place edit machinery as add/set."""
    path, before, rm = _load(root)
    _require_valid(rm)
    dry_run = bool(opts.get("dry_run"))
    got = _read_universe(
        root, rm, opts, "sync", "; nothing was written", _sync_info
    )
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    prefix = _group_label_prefix(rm)
    noun = rm.group_noun
    claimed_any = _claimed_by_citation(rm.items)
    if not known and not unreadable:
        # The #64 rule, as in the drift read: nothing was read, so
        # there is nothing a PASS could honestly claim.
        return _sync_info([
            f"nothing to pull on {repo}: no issue carries a "
            f"{prefix}<id> label and no roadmap item names an issue. "
            "The sync changed nothing."
        ], repo)
    # Status pull: a closed linked issue moves its item to done —
    # for an item citing several issues, only when ALL of them
    # have closed (the derivation rule: done means the whole
    # citation is closed — the `issue:` field's numbers and the
    # "also cites" prose alike). The reverse — an open cited
    # issue under a done item — is a conflict for a human, never
    # a silent flip back.
    pulls: list[Item] = []
    conflicts: list[str] = []
    for it, cited, states in _whole_citations(rm, known, unreadable):
        if all(s == "CLOSED" for s in states) and it.status != "done":
            pulls.append(it)
        elif it.status == "done" and any(s != "CLOSED" for s in states):
            open_num = next(
                n for n in cited if known[n]["state"] != "CLOSED"
            )
            conflicts.append(
                f"item {it.id} is done but issue #{open_num} is open — "
                "close the issue, or move the item back "
                "(sync never flips a done item back)"
            )
    for it in unreadable:
        what = _citation_what(it)
        conflicts.append(
            f"item {it.id} names {what}, which could not "
            f"be read on {repo} — left unchanged"
        )
    # Holding-pen import: a labelled issue no item claims — by
    # field or by prose citation — becomes a new pen item. Its
    # group label is reported as the suggested assignment; sync
    # never assigns a group itself.
    declared = {g.id for g in rm.groups()}
    imports: list[tuple[int, dict, list[str]]] = []
    for num in sorted(known):
        if num in claimed_any:
            continue
        rec = known[num]
        glabels = sorted(
            name for name in rec["labels"] if name.startswith(prefix)
        )
        if glabels:
            imports.append((num, rec, glabels))
    lines = before.text.split("\n")
    applied: list[str] = []
    for it in pulls:
        did, splice = _set_field(lines, it, "status", "done")
        if splice is not None:
            _shift_positions(rm, splice[0], splice[1], it)
        if did:
            if len(it.cited_issues) == 1:
                evidence = f"(issue #{it.cited_issues[0]} is closed)"
            else:
                cited = ", ".join(f"#{n}" for n in it.cited_issues)
                evidence = f"(issues {cited} are closed)"
            applied.append(
                f"item {it.id}: status {it.status} -> done {evidence}"
            )
    taken = {it.id for it in rm.items}
    for num, rec, glabels in imports:
        title = rec["title"].strip() or f"Issue #{num}"
        iid = _issue_item_id(title, num, taken)
        taken.add(iid)
        status = "done" if rec["state"] == "CLOSED" else "planned"
        block = _item_block(iid, title, "", "", str(num), "", "", "", "")
        at = _insert_at(rm, rm.items, "items")
        if at is None:
            before_len = len(lines)
            _append_section(lines, "items:", block)
            start = len(lines) - len(block)
            rm.section_lines["items"] = next(
                i for i in range(before_len, len(lines))
                if lines[i] == "items:"
            )
        else:
            lines[at:at] = block
            _shift_positions(rm, at - 1, len(block), None)
            start = at
        # The imported item, recorded on the threaded model with
        # the spans the block's four lines (id, title, issue,
        # status) parse to — the next import's insert point and a
        # status pull on this item both read them (#312).
        imported = Item(
            fields={
                "id": iid, "title": title, "issue": str(num),
                "status": "planned",
            },
            spans={
                "id": (start, start),
                "title": (start + 1, start + 1),
                "issue": (start + 2, start + 2),
                "status": (start + 3, start + 3),
            },
            start=start, end=start + len(block) - 1,
        )
        rm.items.append(imported)
        rm._note_item_added(imported)
        if status == "done":
            _did, splice = _set_field(lines, imported, "status", "done")
            if splice is not None:
                _shift_positions(rm, splice[0], splice[1], imported)
        suggest: list[str] = []
        for lab in glabels:
            gid = lab[len(prefix):]
            if gid in declared:
                suggest.append(f"suggested assignment: {noun} {gid} (label {lab})")
            else:
                suggest.append(
                    f"carries {lab}, a {noun} the roadmap does not declare"
                )
        applied.append(
            f"issue #{num} ({title}) imported into the holding pen as "
            f"item {iid} ({status}); " + "; ".join(suggest)
        )
    fields = {
        "repo": repo, "issues": len(known), "changed": len(applied),
        "pulled": len(pulls), "imported": len(imports),
        "conflicts": len(conflicts), "dry_run": dry_run,
    }
    out: list[str] = []
    if dry_run:
        if applied:
            out.append(
                f"sync dry run against {repo}: {len(applied)} change(s) "
                "would be made (nothing was written):"
            )
        else:
            out.append(
                f"sync dry run against {repo}: the roadmap is already "
                "in sync — nothing would change"
            )
    elif applied:
        docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
        out.append(
            f"roadmap sync against {repo}: {len(applied)} change(s) "
            f"written to {ROADMAP_REL}:"
        )
    else:
        out.append(
            f"roadmap already in sync with {repo}: {len(known)} "
            "issue(s) read, nothing to pull or import"
        )
    out += [f"- {line}" for line in applied]
    if applied and not dry_run:
        out.append(
            "run `gameright doc roadmap render` to refresh the "
            "rendered surfaces"
        )
    if conflicts:
        out.append(
            f"{len(conflicts)} conflict(s) for a human "
            "(sync reports these; it never resolves them):"
        )
        out += [f"- {line}" for line in conflicts]
    return _pass(out, **fields)


def _milestones_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(
        lines, repo, created=0, renamed=0, assigned=0, findings=0
    )


def _do_milestones(root: Path, opts: dict) -> Found:
    """`milestones`: the native-field adoption (#836) — the one
    roadmap action that writes to GitHub. It reads the roadmap
    of record and the board through the drift read's `gh`
    discipline, computes the field the roadmap derives (one
    milestone per group, titled by the derived form; each open
    issue assigned to the milestone its roadmap tie names),
    and performs the acts that derivation settles: creating a
    milestone a group lacks, renaming one that claims a group
    under a stale title, assigning an issue from its tie. What
    the derivation cannot settle — a milestone no group names,
    an assignment with no tie — it names for a human, the way
    sync names its conflicts; it never deletes a milestone and
    never clears an assignment. Idempotent: a second run over
    an adopted board changes nothing and says so. The acts are
    verified by reading the board back before the verdict."""
    _path, _before, rm = _load(root)
    _require_valid(rm)
    dry_run = bool(opts.get("dry_run"))
    got = _read_universe(
        root, rm, opts, "milestone adoption",
        "; nothing was written", _milestones_info,
    )
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    noun = rm.group_noun
    if not rm.groups():
        return _milestones_info([
            f"the roadmap declares no {noun}s on {repo}: there is "
            "no group for a milestone to carry. The milestone "
            "adoption changed nothing."
        ], repo)
    sweep_gap = _taxonomy_sweep(repo, known)
    board = _read_milestones(repo)
    if board is None:
        return _milestones_info([
            f"could not read the milestones of {repo} through "
            "`gh` (no network, or `gh` is not signed in). The "
            "milestone adoption was not run; nothing was written."
        ], repo)
    claims = _milestone_claims(rm)
    p = roadmap_milestones.plan(
        [(g.id, g.title) for g in rm.groups()], noun, board,
        claims, known,
    )
    findings = list(p.findings)
    for it in unreadable:
        what = _citation_what(it)
        findings.append(
            f"item {it.id} names {what}, which could not be "
            f"read on {repo} — its milestone agreement is "
            "unjudged, and no assignment was made from its tie"
        )
    if sweep_gap is not None:
        findings.append(
            f"the unfiltered issue read failed on {repo} "
            f"({sweep_gap}) — issues no item cites and no group "
            "label reaches were not judged for an assignment "
            "with no tie"
        )
    planned: list[str] = []
    for gid, title in p.creates:
        planned.append(
            f"create milestone {title!r} for {noun} {gid}"
        )
    for _number, old, new in p.renames:
        planned.append(f"rename milestone {old!r} to {new!r}")
    for num, gid, title in p.assigns:
        planned.append(
            f"assign issue #{num} to milestone {title!r} "
            f"(item {claims[num][0]} ties it to {noun} {gid})"
        )
    fields = {
        "repo": repo, "issues": len(known),
        "milestones": len(board), "created": 0, "renamed": 0,
        "assigned": 0, "findings": len(findings),
        "dry_run": dry_run, "changed": 0,
    }
    if dry_run:
        out: list[str] = []
        if planned:
            out.append(
                f"milestone adoption dry run against {repo}: "
                f"{len(planned)} act(s) would be performed "
                "(nothing was written):"
            )
            out += [f"- {line}" for line in planned]
        else:
            out.append(
                f"milestone adoption dry run against {repo}: the "
                "field already stands as the roadmap derives it "
                "— nothing would change"
            )
        if findings:
            out.append(
                f"{len(findings)} finding(s) for a human (the "
                "adoption reports these; it never resolves them):"
            )
            out += [f"- {line}" for line in findings]
        return _pass(out, **fields)
    applied: list[str] = []
    failed: list[str] = []
    numbers: dict[str, int] = dict(p.counterparts)
    gid_by_title = {
        roadmap_milestones.expected_title(g.id, g.title): g.id
        for g in rm.groups()
    }
    for gid, title in p.creates:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones",
            "-f", f"title={title}",
            "-f", f"description={roadmap_milestones.DESCRIPTION}",
        )
        if isinstance(raw, dict) and isinstance(raw.get("number"), int):
            numbers[gid] = raw["number"]
            fields["created"] += 1
            applied.append(
                f"created milestone {title!r} for {noun} {gid} "
                f"(#{raw['number']})"
            )
        else:
            failed.append(
                f"creating the milestone for {noun} {gid} "
                f"(derived title {title!r}) failed through `gh` "
                "— the field was left as read"
            )
    for number, old, new in p.renames:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones/{number}",
            "-X", "PATCH",
            "-f", f"title={new}",
            "-f", f"description={roadmap_milestones.DESCRIPTION}",
        )
        if isinstance(raw, dict):
            numbers[gid_by_title[new]] = number
            fields["renamed"] += 1
            applied.append(
                f"renamed milestone {old!r} to {new!r} (#{number})"
            )
        else:
            failed.append(
                f"renaming milestone {old!r} to {new!r} failed "
                "through `gh` — the field was left as read"
            )
    for num, gid, title in p.assigns:
        target = numbers.get(gid)
        if target is None:
            failed.append(
                f"issue #{num}'s assignment to {title!r} could "
                "not run: the milestone does not stand on the "
                "board"
            )
            continue
        raw = _gh_json(
            "api", f"repos/{repo}/issues/{num}",
            "-X", "PATCH", "-F", f"milestone={target}",
        )
        if isinstance(raw, dict):
            fields["assigned"] += 1
            applied.append(
                f"assigned issue #{num} to milestone {title!r} "
                f"(item {claims[num][0]} ties it to {noun} {gid})"
            )
        else:
            failed.append(
                f"assigning issue #{num} to milestone {title!r} "
                "failed through `gh` — the issue was left as read"
            )
    if applied:
        # Read-back: the verdict stands on the board as re-read,
        # not on the writes' own say-so.
        after = _read_milestones(repo)
        if after is None:
            failed.append(
                "the milestone read-back failed through `gh` — "
                "the applied acts stand unverified"
            )
        else:
            after_titles = {ms.number: ms.title for ms in after}
            for gid, number in numbers.items():
                want = roadmap_milestones.expected_title(
                    gid, rm.group_by_id(gid).title
                )
                if after_titles.get(number) != want:
                    failed.append(
                        f"read-back: {noun} {gid}'s milestone does "
                        f"not stand as {want!r} on {repo}"
                    )
            for num, _gid, title in p.assigns:
                rec = _issue_record(_gh_json(
                    "issue", "view", str(num), "--repo", repo,
                    "--json", "number,state,labels,title,milestone",
                ))
                if rec is None or rec[1]["milestone"] != title:
                    failed.append(
                        f"read-back: issue #{num} does not carry "
                        f"milestone {title!r} on {repo}"
                    )
    fields["changed"] = len(applied)
    out = []
    if applied:
        out.append(
            f"milestone adoption against {repo}: {len(applied)} "
            "act(s) performed and read back:"
        )
        out += [f"- {line}" for line in applied]
    else:
        out.append(
            f"the milestone field on {repo} already stands as "
            f"the roadmap derives it: {len(board)} milestone(s), "
            f"{len(known)} issue(s) read, nothing to create, "
            "rename or assign"
        )
    if findings:
        out.append(
            f"{len(findings)} finding(s) for a human (the "
            "adoption reports these; it never resolves them):"
        )
        out += [f"- {line}" for line in findings]
    if failed:
        out.append(
            f"{len(failed)} act(s) failed or stand unverified:"
        )
        out += [f"- {line}" for line in failed]
        return _fail(out, **fields)
    return _pass(out, **fields)


# ---------------------------------------------------------------------------
# dispatch + handler
# ---------------------------------------------------------------------------


def build_roadmap(root: Path, action: str, opts: dict) -> Found:
    """Run one roadmap action against ``root``; refusals become FAILs."""
    if not root.is_dir():
        return _missing_root(root, "a roadmap tree")
    try:
        return _dispatch(root, action, opts)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _dispatch(root: Path, action: str, opts: dict) -> Found:
    # The posture gates (issue #944): the actions that read
    # or write the board on GitHub stand down by name under
    # a non-GitHub source-control posture, and the acting
    # actions stand down by name under the read-only
    # posture — their read forms (list, show, check,
    # diagnose) proceed, on the stored fallback the
    # derivation names. Diagnose is a read form only
    # without --fix: the fix form applies its remedies
    # (the render, the sync-stored render), so it stands
    # down with the acting actions (issue #1123).
    if action in ("issues", "sync", "milestones"):
        down = github_stand_down(
            root, f"The roadmap {action} action",
            "the action's read of the repo's issues and "
            "milestones on GitHub",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action in (
        "init", "pillar", "milestone", "add", "set", "sync",
        "milestones", "batch", "render", "capture",
    ):
        down = read_only_stand_down(
            root, f"The roadmap {action} action", "its writes",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action == "diagnose" and bool(opts.get("fix")):
        down = read_only_stand_down(
            root, "The roadmap diagnose action", "its fix's writes",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action == "init":
        return _do_init(root, opts)
    if action not in ACTIONS:
        return _fail(
            [f"unknown roadmap action {action!r} (one of {', '.join(ACTIONS)})."],
            action=action, changed=0,
        )
    if not (tree_path(root, ROADMAP_REL)).is_file():
        return Found(
            lines=[
                f"No {ROADMAP_REL} under {root}.",
                "Run `gameright doc roadmap init` to start one.",
            ],
            fields={"count": 0},
        )
    if action == "pillar":
        return _do_group(root, opts, "pillar")
    if action == "milestone":
        return _do_group(root, opts, "milestone")
    if action == "add":
        return _do_add(root, opts)
    if action == "set":
        return _do_set(root, opts)
    if action == "sync":
        return _do_sync(root, opts)
    if action == "milestones":
        return _do_milestones(root, opts)
    _path, _before, rm = _load(root)
    if action in ("render", "list", "show", "issues", "batch", "diagnose", "capture"):
        _require_valid(rm)
    today = opts.get("today")
    if not isinstance(today, date):
        today = date.today()
    if action == "issues":
        return _do_issues(root, rm, opts)
    if action == "capture":
        return _do_capture(root, rm, opts)
    # The generation actions derive item state from the board
    # (#260): list, show, render and check all work on the derived
    # roadmap when the board reads whole, and on the stored
    # fallback — named as such in the output — when it does not.
    d = _derive(root, rm, opts)
    if action == "check":
        return _do_check(root, rm, d)
    if action == "diagnose":
        return _do_diagnose(root, rm, d, (_path, _before, rm), opts)
    if action == "batch":
        found = _do_batch(root, d, opts)
    elif action == "list":
        triage = str(opts.get("triage") or "")
        if triage:
            if triage not in roadmap_labels.FAMILIES + ("row", "door"):
                return _fail(
                    [
                        f"--triage is {triage!r}; a triage axis is "
                        "one of "
                        + ", ".join(
                            roadmap_labels.FAMILIES + ("row", "door")
                        )
                        + "."
                    ],
                    action=action, changed=0,
                )
            found = _do_triage(root, d, triage)
        else:
            found = _do_list(root, d, today)
    elif action == "show":
        found = _do_show(d, str(opts.get("id") or ""), today)
    else:  # render
        found = _do_render(
            root, d.rm, d, (_path, _before, rm),
            sync_stored=bool(opts.get("sync_stored")),
        )
    cited_count = sum(1 for it in rm.items if it.cited_issues)
    note = _derivation_line(d, cited_count)
    if note:
        found.lines.append(note)
    if d.board_line:
        found.lines.append(d.board_line)
    row_line = _row_axis_line(d, cited_count)
    if row_line:
        found.lines.append(row_line)
    door_line = _door_axis_line(d, cited_count)
    if door_line:
        found.lines.append(door_line)
    return found


def roadmap(ctx) -> tuple[str, dict]:
    # The CLI flag is --subgroup (the CLI's --group is its phase-group
    # selector); the source field it writes is `group:`.
    action = str(getattr(ctx.args, "action", "") or "")
    identity = None
    if action == "check":
        # The judging-installs gate (issue #515): the roadmap check
        # is the wrapper-consumed verdict — DD's tools/roadmap_check.py
        # locates an install and gates on this command — so its
        # verdict names the install that produced it, and code no
        # installed distribution carries refuses before the check
        # runs instead of passing on nothing.
        identity = _judge.judge_for(__name__)
        if identity is None:
            refusal = _judge.unnamed_refusal(ctx.command, __name__)
            ctx.out.extend(refusal.lines)
            return refusal.status, {"action": action, **refusal.fields}
    status, fields = _action_result(
        ctx,
        build_roadmap,
        (
            "id", "title", "milestone", "pillar", "status", "needs", "want",
            "issue", "manual", "ahead", "repo", "mode", "stretch", "by",
            "dry_run",
            "sync_stored", "triage", "row", "fix",
            "board_records", "board_records_out",
        ),
        aliases={"group": "subgroup"},
    )
    if identity is not None:
        fields = {**fields, **_judge.verdict_fields(identity)}
    return status, fields
