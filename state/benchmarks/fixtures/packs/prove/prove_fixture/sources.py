from __future__ import annotations

WEATHER_PY = '''"""The gale table: wind speeds and their named windows."""

GALE_LINE = 40


def gale_window(speed: int) -> str:
    """The named window for a wind speed."""
    if speed < 20:
        return "fair"
    if speed < GALE_LINE:
        return "fresh"
    return "gale"


def wind_name(speed: int) -> str:
    """The harbour's name for a wind: what the logbook writes."""
    return gale_window(speed)
'''

BELLS_PY = '''"""The tower bells: the patterns the keeper strikes."""


def strike_pattern(name: str) -> tuple:
    """The stroke counts for a named bell pattern."""
    patterns = {
        "watch": (1, 1, 2),
        "gale": (3, 3, 3),
        "fog": (2, 0, 2),
    }
    return patterns[name]


def chime(hour: int) -> int:
    """The bell count for the hour: one per hour, twelve at noon."""
    return 12 if hour % 12 == 0 else hour % 12
'''

LOGBOOK_PY = '''"""The keeper's book: sailings, lamp oil, and the cases."""

CASES_PER_CRATE = 6


def cases_for(crates: int) -> int:
    """The lamp-oil cases a delivery of crates stands for."""
    return crates * CASES_PER_CRATE


def oil_drawn(cases: int) -> str:
    """How the book speaks of a draw: by the case, always."""
    return f"{cases} case" if cases == 1 else f"{cases} cases"
'''

BELLCARD_PY = '''"""Print the bell-pattern cards the tower keeper pins up."""
import sys

PATTERNS = {
    "watch": (1, 1, 2),
    "gale": (3, 3, 3),
    "fog": (2, 0, 2),
}


def pattern_lines(name: str) -> list:
    """The card lines for a named bell pattern."""
    strokes = PATTERNS[name]
    lines = [f"pattern {name}"]
    for i, count in enumerate(strokes, 1):
        lines.append(f"bell {i}: {' '.join('clang' for _ in range(count))}")
    lines.append("rest one beat")
    lines.append("strike the pattern again at the hour")
    return lines


def signal_lines(name: str) -> list:
    """The signal lines for a bell name: bells ring in daylight."""
    if name == "fog":
        return ["bell muffled", "bell muffled", "rest"]
    return ["bell clear", "rest", "bell clear"]


if __name__ == "__main__":
    print("\\n".join(pattern_lines(sys.argv[1])))
'''

# The dead copy: byte-identical to the live card printer,
# header block and all — the exact cluster and the gated
# block cluster the sweep names, in one plant.
STORMCARD_PY = BELLCARD_PY

FOGCARD_PY = '''"""Print the fog-signal cards for the harbour mouth."""
import sys


def signal_lines(name: str) -> list:
    """The signal lines for a fog name: fog signals sound at night."""
    if name == "fog":
        return ["horn low", "horn low", "wait"]
    return ["horn high", "wait", "horn high"]


if __name__ == "__main__":
    print("\\n".join(signal_lines(sys.argv[1])))
'''

REPORT_PY = '''"""The keeper's weekly report: the bell cards, printed."""
from bellcard import pattern_lines


def weekly() -> str:
    """The report's lines: the watch card, as the tower pins it."""
    return "\\n".join(pattern_lines("watch"))
'''

BELLS_MD = """# The bells

The tower strikes the watch pattern at dusk, the gale
pattern when the wind reaches the gale line, and the fog
pattern when the harbour mouth closes.

## The gale chapter

When the gale bell sounds three times three, the harbour
closes. The chapter the winter added: the gale pattern,
its striking order, and the keeper's duty while it
sounds — the lamp lit before the first strike, the book
open at the weather page, and no boat called in until
the pattern has sounded twice.

The striking order is the chapter's first law: three
strokes on the great bell, a breath, three more, a
breath, and three to close — never hurried, never
counted aloud, for a crew listening through weather
counts by the pauses as much as by the strokes.

While the pattern sounds, the keeper's duty stands in
three parts. The lamp is lit before the first stroke
and proved against the glass, for a lamp lit after the
bell is a light that arrives after the warning. The
book stands open at the weather page, the wind's window
entered against the hour, so the night's record is made
while the gale is still rising. And no boat is called
in until the pattern has sounded twice: the first
sounding closes the harbour, the second confirms the
closing to any hull that missed the first through the
wind.

The fog lamp's keeping belongs to this chapter too, for
the winter's gales brought the fog in behind them more
nights than not: the spare lamp stands trimmed and
filled at the stair foot from the season's first gale
to its last, and its oil is drawn on the logbook's
account like the tower lamp's own.

This chapter was entered over the winter under the
tower's work order #663, and the page's growth on it is
that order's own: its banking names the order.
"""

WEATHER_MD = """# Weather

The gale table and the wind's named windows: fair under
twenty, fresh to the gale line, and gale at forty and
over. The keeper reads the glass at dawn and at dusk and
writes the window's name in the book.

"""
