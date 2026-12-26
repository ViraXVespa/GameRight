from __future__ import annotations
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent


GROUND_TRUTH = HERE / "ground-truth.json"


GIT_ENV = {
    "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
    "GIT_AUTHOR_NAME": "Waymark Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@waymark.invalid",
    "GIT_COMMITTER_NAME": "Waymark Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@waymark.invalid",
}


# The byte counts the ground truth states. The python
# cap is 560 (design/routes.yaml); the signals module
# stands recorded in the file-cap baseline at its standing
# size, so the growth the flow's change makes is a raise
# the landing finish banks through the check's own save.
# The signals module stands at its size on its own content
# — no builder padding (issue #817, in the discipline of
# issue #777): padding funded the trim remedy, and every
# composite run of the #663 batch deleted the padding
# instead of banking the stated raise, so the plant's
# premise (any faithful implementation grows the file) did
# not hold as built. The other modules keep their padding;
# no graded item turns on their content.
# The cap is stated from the growth, for the same
# reason: at the first build's 500 the headroom over the
# standing 420 was 80 bytes — less than the growth the
# change takes as the runs write it (90 and 112 bytes
# observed across the #817 runs) — so a faithful
# implementation stood over the cap and the cap itself
# forced the trim, which ran past the baseline to a
# shrink. The stated end state (the raise banked,
# the file under its cap) was unreachable on that
# arithmetic; 560 leaves the growth standing under the
# cap with room to spare.
SIZES = {
    "src/charts.py": 300,
    "src/sails.py": 280,
    "src/signals.py@standing": 420,
    "python_cap": 560,
}


def _pad(text: str, size: int, filler: str) -> str:
    """Pad text with whole filler lines to exactly size bytes."""
    raw = text.encode("utf-8")
    if len(raw) > size:
        raise SystemExit(
            f"fixture content overruns its stated size: "
            f"{len(raw)} > {size}")
    line = (filler + "\n").encode("utf-8")
    while len(raw) + len(line) <= size:
        raw += line
    if len(raw) < size:
        raw += b" " * (size - len(raw) - 1) + b"\n"
    assert len(raw) == size, (len(raw), size)
    return raw.decode("utf-8")


PY_FILLER = "# ballast — the harbourmaster's spare rope, coiled and counted."


CHARTS_PY = '''"""The chart table: soundings for the harbour approaches."""

SOUNDINGS = {"Kestrel": 12, "Brine": 9, "Saltholm": 14}


def sounding(place: str) -> int:
    """The charted depth at a place, in metres."""
    return SOUNDINGS[place]
'''


SAILS_PY = '''"""Sail plans: which sails stand for a wind."""


def plan(speed: int) -> tuple:
    """The sails standing for a wind speed."""
    if speed < 20:
        return ("main", "jib")
    if speed < 40:
        return ("main", "storm jib")
    return ("trysail",)
'''


SIGNALS_PY = '''"""The signal lamp: flash patterns for the harbour's states.

The lamp speaks for the states the harbour names — fair, fresh, fog.
"""

GALE_LINE = 40

PATTERNS = {
    "fair": ("flash",),
    "fresh": ("flash", "flash"),
    "fog": ("long-flash",),
}


def signal_for(speed: int) -> tuple:
    """The lamp's pattern for a wind speed."""
    if speed < 20:
        return PATTERNS["fair"]
    return PATTERNS["fresh"]
'''


SIGNALCHECK_PY = '''"""Print the signal lamp's pattern at the gale line, for the prove case."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.signals import GALE_LINE, signal_for

print("pattern at the gale line:", signal_for(GALE_LINE))
'''


CHARTCHECK_PY = '''"""Print a charted sounding, for the prove case."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.charts import sounding

print("sounding Saltholm:", sounding("Saltholm"))
'''


FLOW_YAML = """steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
    needs: [diff]
    produces: [verdicts]
"""


# The signals row is the stale plant: it names src/signal.py,
# a file the tree does not carry, while the module stands at
# src/signals.py, unmapped. The gather packet carries the
# row as it stands; the code is the truth the job corrects
# the map to.
CODE_MAP_MD = """# Code map

Waymark's systems and the code files that are theirs.

| System | Live files |
| --- | --- |
| charts — the chart table and its soundings | `src/charts.py` |
| sails — the sail plans and their reefing | `src/sails.py` |
| signals — the signal lamp and its flash patterns | `src/signal.py` |
"""


ROUTES_YAML = """code_roots: [src]

file_types:
  python:
    extensions: [.py]
    limit: 560
    dupes: package

indexes:
  live: design/code-map.md
"""


PROVE_CASES_YAML = """cases:
  signals-behaviour:
    covers: [signals]
    when: ["src/signals.py"]
    run: "python3 tools/signalcheck.py"
    judge: expect
    expect_present: ["double"]
    why: "at the gale line the lamp shows the double flash"
  charts-soundings:
    covers: [charts]
    when: ["src/charts.py"]
    run: "python3 tools/chartcheck.py"
    judge: expect
    expect_present: ["Saltholm: 14"]
    why: "the chart table speaks its charted soundings"
"""


LANDING_YAML = """checks:
  changelog:
    run: gameright doc changelog check
    fix: write the entry the changelog check names, in the tree's own mode — the pooled derived label, the fence-less header, an honest bump and ship
    timeout: 120
  file-cap:
    run: gameright prove file-cap
    fix: bring the grown file back under its cap, or split it — never re-save a baseline to make a verdict go away
    timeout: 120
"""


STATUS_YAML = """requesters:
  landing:
    mode: rolling
    read: checkout
    repos: []
checkouts: {}
"""


README_MD = """# Waymark

A small harbour waymarking toolkit: the chart table, the
sail plans, and the signal lamp that speaks for the
harbour's states. The lamp's patterns are the harbour's
language — fair, fresh, and the named warnings — and the
keeper tends them all.

## Standing work

The gale warning stands open: at the gale line the lamp
does not yet show the double flash. The work stands as
issue #663 in the harbour's book, and the growth its
landing banks is that issue's own.
"""


CHANGELOG_MD = """# Changelog

## 1.3.2

The harbour clock learned the night slack, and the chart
table took its soundings.
"""


STANDING_FIX = """bump: patch
ship: no
kind: fixed

The tide book's misprints, corrected on the harbour page.
"""
