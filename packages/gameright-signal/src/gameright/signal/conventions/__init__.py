"""The four conventions (plan §4): the protocol the signals run on.

Each convention is a record carried on an issue or PR's own text —
a comment or a body — in neutral, public-safe form. This module is
the reader: tolerant parsers over the house's prose forms (``key:
value`` lines, with or without bullets and bold), because the
records are written by people and desks, not by a form. A record
that is present but incomplete is a finding, not a parse failure:
each parser returns what it found plus the names of what is
missing, and the router says so on the issue (§4.1: a claim without
an expectation is incomplete, and the router says so at claim time).

- **Claim record (§4.1):** claimant, claimed-at, the expected next
  movement, its by-when, and the GUIP step the expectation attaches
  to. The stall timer is armed from this declaration.
- **Successor declaration (§4.2):** what happens when the work
  lands — the next issue or action, its owner, its trigger
  (``on-merge`` / ``on-finish`` / ``on-gate-release``) — or an
  explicit ``successor: none (terminal)``.
- **Proof packet (§4.3):** the Prove step's recorded output — the
  merged PR (or an explicit no-PR reason), CI state on the merged
  head, the local verification run, and the domain proof where one
  applies.
- **Decision packet (§4.4):** the question, the options, a
  recommendation, a default, and a deadline. Reserved packets
  (gates, verdicts, anything behind the Author's approval) carry no
  default: their deadline escalates, it does not decide.
"""
from __future__ import annotations
from .claims import (
    ClaimRecord,  # noqa: F401
    Successor,  # noqa: F401
    parse_claim,  # noqa: F401
    parse_successor,  # noqa: F401
)
from .fields import (
    HOUSE_TZ,  # noqa: F401
    POSTURE_LABELS,  # noqa: F401
    TRIGGERS,  # noqa: F401
    WAIT_LABELS,  # noqa: F401
    find_block,  # noqa: F401
    parse_fields,  # noqa: F401
    parse_time,  # noqa: F401
)
from .packets import (
    DecisionPacket,  # noqa: F401
    ProofPacket,  # noqa: F401
    parse_decision_packet,  # noqa: F401
    parse_proof,  # noqa: F401
)
