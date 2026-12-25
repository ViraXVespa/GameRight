"""prove case ledger — verdicts, fingerprints, staleness
(issue #545, slice S2).

The runner (``caserunner``) appends one row per case outcome
to the tree's verdict ledger, ``design/prove-ledger.jsonl`` —
append-only JSON lines, machine-written. Each row names the
case, its verdict, the case's fingerprint at the run, the
judge kind, the judging install (the #515/#516 gate's stamp:
a verdict that cannot name the install that produced it is
not a verdict), the instant, and one line of detail. Since
slice S4 a row also names the case's origin (declared or
derived) and, on a FAIL row, the failure classes the
verdict carried — the classes the case declares, recorded
with the verdict, so the standing record classifies the
failure and not just the run's output. Rows written before
S4 carry neither key; the reader defaults them (declared,
no classes) rather than refusing a standing record. Since
the run discipline landed (issue #747) a row also carries
its mark, where the discipline made one: flaky (the case
failed, then passed on the identical rerun — the row's
verdict is the rerun's PASS) or red-on-main (the case
failed here and at the change set's base — the row's
verdict stands FAIL, carried rather than taxed to the
change). Rows written before the discipline carry no
mark key; the reader defaults it to none, the same rule.

A case's fingerprint (design §5, DD #717's rule) covers three
things: its declaration (the case's own settings — identity,
covers, route, run, judge kind and the judge's parameters;
the ``why`` prose is not in it, because rewording a claim
does not stale its proof), the bytes of its inputs (the
files its ``when`` patterns match in the tree — or every
file, for a case with no path patterns, which stands guard
over the whole tree), and nothing else. A shot case's
inputs always include its flow's definition file, whatever
its route matches: the flow's bytes determine the states
the flow stands for, so a flow edit stales its verdict.
The declaration file and the ledger itself are never
inputs — a ledger that staled its own verdicts by growing
would make every verdict stale the moment it was written.

Staleness is a comparison, not a judgement: the coverage
read recomputes each live case's fingerprint and compares
it with the fingerprint on the case's latest ledger row.
"""
from __future__ import annotations
from .case import (
    CASE_MARKS,  # noqa: F401
    CASE_VERDICTS,  # noqa: F401
    LedgerRow,  # noqa: F401
    PROVE_LEDGER_FILE,  # noqa: F401
    SHOT_FLOW_DIR,  # noqa: F401
    case_fingerprint,  # noqa: F401
    case_inputs,  # noqa: F401
    now_stamp,  # noqa: F401
    tree_files,  # noqa: F401
)
from .ledger import (
    append_rows,  # noqa: F401
    latest_by_case,  # noqa: F401
    read_ledger,  # noqa: F401
)
