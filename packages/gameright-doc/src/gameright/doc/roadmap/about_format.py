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

"""
