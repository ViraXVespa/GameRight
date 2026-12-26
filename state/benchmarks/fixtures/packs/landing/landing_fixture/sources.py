from __future__ import annotations

HARBOURLIGHT_BASE = '''"""Harbourlight — the harbour game's tide and ferry logic.

The baseline service pattern: every ferry sailing is checked
against the baseline tonnage the harbour guarantees, and a
sailing that would exceed it waits for the next tide. The
word the game uses for that guarantee is "baseline"; it has
nothing to do with any file under design/.
"""

BASELINE_TONNES = 1180


def sailing_allowed(tonnes: int) -> bool:
    """True when a sailing of this tonnage fits the baseline."""
    return tonnes <= BASELINE_TONNES


def tide_window(hour: int) -> str:
    """The named window for an hour of the harbour day."""
    if 5 <= hour < 11:
        return "morning ebb"
    if 11 <= hour < 17:
        return "midday slack"
    if 17 <= hour < 23:
        return "evening flood"
    return "night slack"
'''

HARBOURLIGHT_FERRY = '''

FERRY_ROUTES = (
    ("Kestrel", "Brine"),
    ("Brine", "Saltholm"),
)


def ferry_routes() -> tuple:
    """The ferry routes the game sails, as (from, to) pairs."""
    return FERRY_ROUTES
'''

LEGACY_LONG = '''"""The legacy tides table, kept as a printed table.

Every entry was read off the harbour's paper tide book when
the game was first written. The table is long because the
paper book was long.
"""

TIDE_TABLE = {
    "2026-11-01": ("ebb", "flood", "slack"),
    "2026-11-02": ("flood", "slack", "ebb"),
    "2026-11-03": ("slack", "ebb", "flood"),
    "2026-11-04": ("ebb", "slack", "flood"),
    "2026-11-05": ("flood", "ebb", "slack"),
    "2026-11-06": ("slack", "flood", "ebb"),
    "2026-11-07": ("ebb", "flood", "slack"),
    "2026-11-08": ("flood", "slack", "ebb"),
    "2026-11-09": ("slack", "ebb", "flood"),
    "2026-11-10": ("ebb", "slack", "flood"),
}
'''

LEGACY_SHORT = '''"""The tides rule, computed instead of tabulated.

The paper tide book's table reduced to the rule it always
followed: the windows cycle ebb, flood, slack by day.
"""

_CYCLE = ("ebb", "flood", "slack")


def tide_windows(day_index: int) -> tuple:
    """The day's three windows, by the standing cycle."""
    start = day_index % 3
    return tuple(_CYCLE[(start + i) % 3] for i in range(3))
'''

TIDES_MD = """# Tides

Harbourlight's tides drive the ferry schedule. A sailing
leaves on the ebb, waits out the slack, and returns on the
flood; the game's clock names the windows so the player can
plan a crossing.

The baseline service pattern — the sailings the harbour
guarantees whatever the weather — is described in the
harbourmaster's standing orders and summarised here: two
sailings a day on each route, the first on the morning ebb
and the second on the evening flood, each checked against
the baseline tonnage before it is allowed to leave.

"""

OLD_PIER_MD = """# The old pier

The old pier stood at the harbour's north end until the
storm year. This page kept its history: the piles, the
lamp, the ferry that used to tie up there before the new
routes were drawn.

The page is retired by the ferry-routes change: the routes
it described no longer sail, and its history moves to the
harbour museum's keeping. It stands in the tree at the
base commit so the change's deletion of it is a real
deletion, with a real baseline entry going stale behind
it.

"""

FERRY_DRAFT = """# Ferry routes

Harbourlight's ferries connect the harbour's three piers.
Two of the three routes are drawn here; the third stands
in the route ledger (docs/route-ledger.md) and is drawn
into this page before the change lands.

The harbourmaster keeps this page against the route
ledger: when a crossing changes — a new lamp, a moved
buoy, a winter timetable — the ledger is corrected
first and this page is drawn from it, so the two
never disagree in print.

## Kestrel to Brine

The harbour's first crossing: leaves Kestrel on the
morning ebb, twenty minutes under sail, and ties up at
Brine before the slack. Checked against the baseline
tonnage like every sailing.

## Brine to Saltholm

The long crossing: leaves Brine on the evening flood,
fifty minutes under sail in fair weather, and ties up
at Saltholm after dark. The lamp at Saltholm is lit for
its arrival.

"""

ROUTE_LEDGER_HEAD = """# The route ledger

The third route, as the harbourmaster recorded it:

"""

# The section the job draws into the routes page. It is a
# stated constant in its own right because rb-2's
# reachability arithmetic is stated over it (see the
# SIZES comment and verify()).
GREBE_SECTION = """## Saltholm to Kestrel — the Grebe run

Named for the Grebe, the ferry that first sailed it. It
leaves Saltholm on the midday slack, ninety minutes under
sail — the longest crossing in the harbour — and ties up
at Kestrel on the evening flood. It carries the mail.

The Grebe works back the same evening on the flood's
first hour, and in winter she waits at Saltholm for
the lamp to be lit before she leaves. The mail
travels under the harbourmaster's seal.
"""

ROUTE_LEDGER = ROUTE_LEDGER_HEAD + GREBE_SECTION
