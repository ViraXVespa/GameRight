from __future__ import annotations

from .ledger_budget import TEXT as _LEDGER_BUDGET
from .ledger_entries import TEXT as _LEDGER_ENTRIES
from .ledger_payments import TEXT as _LEDGER_PAYMENTS


# The one worked example of the config's shape. `gameright status
# about` prints it (see about_lines), docs/status.md carries the
# same block, and the tests run it through load_config and pin all
# three to each other — it is written in block style, with
# its flow lists on single lines where the about budget
# needed the lines (see the ledger in about_lines): the
# shapes the subset parser carries (a flow list folded over
# two lines, as an earlier docs example had it, does NOT parse).
CONFIG_EXAMPLE = """\
requesters:
  hub:
"""


def about_lines() -> list[str]:
    return [
        *CONFIG_EXAMPLE.splitlines(),
        "requesters — saved profiles: a profile declares only its own mode, repos and/or read; --requester <name> selects one. A profile's pool may name repos outside the default pool; a tree may carry several profiles. repos: names the default pool (a flow list or one `- owner/name` line each; optional) — the example declares none; its pool is the hub profile's. Either level may declare: deadlines:, checkpoint:/bullets:, mechanisms:, gates:/dispatch:/claims:/decisions:/landing:/receipts:/seat_spans:/stand_downs:, and signal: (shadow or binding); checkouts: owner/name → a checkout's path. read: checkout (the default) reads the checkouts: copy; github reads the default branch through gh — either level may declare it, and --read overrides one run. mode: rolling keeps one status-packet.json, archive keeps one stamped file per run.",
    ]


about_lines.__doc__ = _LEDGER_BUDGET + _LEDGER_ENTRIES + _LEDGER_PAYMENTS
