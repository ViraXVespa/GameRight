"""bodyform — the served-body form of the two size commands
(GR #2718).

The Author's output principle: a command's default output is
its verdict; detail is the exception — carried when the verdict
is a failure, or produced when a flag asks for it. The two size
judges' `Found` lines are the machine record programmatic
consumers read (bot-status's punch list parses the cap rows;
`prove baselines` classifies from the fields and relays the
movement lines), and that record stands whole. What the two
commands *serve* as their default body is this form:

  the header, the exception lines, one counts line (the whole
  population as counts, in the fields' own terms), and a
  pointer to the flag that serves the whole population.

What remains after the population rows are held back is the
exception set: the baseline judgement's own working lines —
the count headers (`baseline: ` and its dupe, component and
change forms) and the movement rows (NEW / GREW / STALE and
their dupe and component forms, the vocabulary
`baselinejudge.MOVEMENT_PREFIXES` names) — the closing lines,
and every other prose line the run composes (refusals, notes,
the gate-off naming line): few by construction. A new prose
line is kept by default; a new population row form joins the
held set below, by name.

Population rows leave the default body only where a baseline
judgement has classified them — the run's fields carry the
judgement (`baselined` stands among them). Where no baseline
judgement stands (no baseline file, the ratchet disabled, a
sliced run), the over and dupe rows are the run's failures and
stay, as detail on a failure stands; the band rows and the
component totals never fail and drop to the counts either way.

A run whose body carries no population rows at all — a refusal,
an empty tree's note — is returned unchanged: its body is
already its verdict's own explanation. The flat docs-size
sweep (no tiers) is returned unchanged too: its default listing
already serves only its at-or-over rows, its exceptions
against its limit. The save and landing forms never pass
through here; their bodies are their acts' own records.
"""
from __future__ import annotations

import re

from gameright.core.found import Found

_FILE_CAP_POPULATION = ("OVER\t", "BAND\t", "DUPE\t", "COMPONENT\t")
_FILE_CAP_NEVER_FAILING = ("BAND\t", "COMPONENT\t")

_DOC_ROW_RE = re.compile(r" bytes=\d+( \(tier .+, budget \d+\))?$")
_DOC_COMPONENT = ("COMPONENT\t",)

_COUNT_KEYS = {
    "file-cap": (
        "checked",
        "over",
        "band",
        "dupes",
        "components",
        "baselined",
        "unbaselined",
        "stale",
        "dupes_baselined",
        "dupes_unbaselined",
        "dupes_stale",
        "components_baselined",
        "components_unbaselined",
        "components_stale",
    ),
    "docs-size": (
        "files",
        "over",
        "components",
        "baselined",
        "unbaselined",
        "stale",
        "components_baselined",
        "components_unbaselined",
        "components_stale",
    ),
}


def _counts_line(found: Found, check: str) -> str:
    parts = [
        f"{key}={found.fields[key]}"
        for key in _COUNT_KEYS[check]
        if key in found.fields
    ]
    return "counts: " + " ".join(parts)


def exceptions_body(found: Found, *, check: str) -> Found:
    """``found`` with its lines in the exceptions form, for the
    command boundary of ``check`` ("file-cap" or "docs-size").
    Status and fields stand exactly as the judge composed them;
    only the served lines change."""
    if "error" in found.fields:
        return found
    judged = "baselined" in found.fields
    if check == "file-cap":
        population = _FILE_CAP_POPULATION
        held = population if judged else _FILE_CAP_NEVER_FAILING

        def is_population(line: str) -> bool:
            return line.startswith(population)

        def is_held(line: str) -> bool:
            return line.startswith(held)
    else:
        if "tiers" not in found.fields:
            return found

        def is_population(line: str) -> bool:
            return bool(_DOC_ROW_RE.search(line)) or line.startswith(
                _DOC_COMPONENT
            )

        def is_held(line: str) -> bool:
            if line.startswith(_DOC_COMPONENT):
                return True
            return judged and bool(_DOC_ROW_RE.search(line))

    if not any(is_population(line) for line in found.lines):
        return found
    lines = [line for line in found.lines if not is_held(line)]
    lines.append(_counts_line(found, check))
    if any(is_held(line) for line in found.lines):
        lines.append(
            "population: the whole population stands behind --all"
        )
    return Found(lines=lines, status=found.status, fields=found.fields)
