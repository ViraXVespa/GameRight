from __future__ import annotations
import re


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
