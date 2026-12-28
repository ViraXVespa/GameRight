from __future__ import annotations
import textwrap
from .conditions_declare import CORRECTED, FIRED, PICTURED
from .conditions_sql import CONDITION_BRANCHES


#: The condition responses' rendered list
#: (GR #2207's ledger, entry 13; built by GR
#: #2468): the noticing doc's set enumeration —
#: which kinds the reconciler's pass fires on,
#: which it corrects, which it pictures only,
#: and which of the fired kinds escalate —
#: rendered from the condition branches'
#: declared postures (entries 10+11's
#: declarations, composed in conditions_sql),
#: in the composition's order. The hand-kept
#: enumeration this replaces was appended to by
#: every condition landing in the same act as
#: its code, and had already lost kinds the
#: declarations carry — four fired kinds stood
#: unnamed in it at this build's read. The doc
#: (design/signal-reconciler-condition-
#: responses.md) carries this render between
#: its markers, the prose around each kind
#: authored as it stands; a specimen pins the
#: committed block to this render, so a landing
#: that changes the set re-renders the block in
#: its own act or reds on the pin.
BEGIN = "<!-- condition-responses:begin -->"
END = "<!-- condition-responses:end -->"

_WIDTH = 64


def _kinds(posture: str) -> list[str]:
    """The declared kinds of one posture, in the
    composition's order, each named once."""
    out: list[str] = []
    for branch in CONDITION_BRANCHES:
        if branch.posture == posture and branch.kind not in out:
            out.append(branch.kind)
    return out


def _escalation_kinds() -> list[str]:
    """The fired kinds whose branches declare an
    escalation lead-in (GR #2254's set), in the
    composition's order."""
    out: list[str] = []
    for branch in CONDITION_BRANCHES:
        if (branch.escalate_lead is not None
                and branch.kind not in out):
            out.append(branch.kind)
    return out


def _paragraph(lead: str, kinds: list[str]) -> str:
    """One set's paragraph: its lead and its
    kinds, flowing at the block's measure, kinds
    never split."""
    return textwrap.fill(
        lead + " " + ", ".join(kinds) + ".",
        width=_WIDTH,
        break_long_words=False,
        break_on_hyphens=False)


def responses_block() -> str:
    """The rendered block, markers included, as
    it stands in the doc: the three posture sets
    and the escalation set, each stated as the
    declarations compose it."""
    lines = [
        BEGIN,
        _paragraph(
            "**Fired by the pass**, a standing-condition "
            "wake once per instance:",
            _kinds(FIRED)),
        "",
        _paragraph(
            "**Corrected by the pass**, no wake — the "
            "machinery is the response:",
            _kinds(CORRECTED)),
        "",
        _paragraph(
            "**Pictured only**, each with its consumer "
            "named in the prose below:",
            _kinds(PICTURED)),
        "",
        _paragraph(
            "**The escalation set** (GR #2254): each "
            "escalates to main past the standing hour, "
            "past the lead-in its branch already waits:",
            _escalation_kinds()),
        END,
    ]
    return "\n".join(lines)
