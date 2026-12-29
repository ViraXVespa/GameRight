"""The probe set, stated as data, and the
ledger that carries it (issue #963).

Each probe record is the settled five-part form:
``injection`` (one real act at a chain source, its
content chosen by the probe), ``known_answer``
(recorded at injection time from the act itself,
never read back from a surface), ``readbacks``
(each surface that must carry the signal, with its
settle window in seconds), ``tolerance`` (exact for
states and counts; a window only where a surface is
time-carried), and ``cleanup`` (the acts that leave
no standing false record). The records are written
to the ledger before any injection exists; a run
appends its acts and readings under ``runs`` and
its divergences under ``divergences`` — the ledger
is the suite's exit, carried whole.

The set is the re-derived one (the issue's
re-derivation record, 2026-12-28): P1 the §3
grammar's release read on a comment-form board
(hop C1a), P2 the domain claim derivation read on
an assignment-form board (hop C1b), P3 the boards
in the packet's db read (hop C2), P4 the composed
report against its staging packet (hop C3), P5 the
checks' own reads in agreement (hop C4). P5b, the
disagreeing-twins injection, stands named
with ``runnable: False`` — its injection must land
at the ingestion source and is priced as the set's
remainder, not staged by a run.
"""
from __future__ import annotations

import json
from pathlib import Path

LEDGER_KIND = "gameright-status-probe-ledger"
LEDGER_VERSION = 1

DD_REPO = "ViraXVespa/DepthDriver"
GR_REPO = "ViraXVespa/GameRight"

PROBES: list[dict] = [
    {
        "id": "P1",
        "hop": "C1a",
        "surface": "the claims grammar (comment-form board)",
        "runnable": True,
        "injection": (
            "a marked probe issue on ViraXVespa/DepthDriver "
            "(its body carries a derivation record — "
            "`Row (predicted): repo-tooling`, the claim "
            "act's precondition), then `status claim` for "
            "agent probe-963, then `status claim --release`"
        ),
        "known_answer": (
            "after the claim act the issue stands claimed by "
            "probe-963; after the release act no live claim "
            "stands for it — the release reads taken"
        ),
        "readbacks": [
            {
                "surface": "status claims-check (scratch watch, DepthDriver)",
                "window_seconds": 120,
            },
            {
                "surface": "the scratch packet's claims section",
                "window_seconds": 120,
            },
        ],
        "tolerance": "exact",
        "cleanup": (
            "the release stands posted by the injection itself; "
            "the probe issue is closed naming the probe"
        ),
    },
    {
        "id": "P2",
        "hop": "C1b",
        "surface": "the domain claim derivation (assignment-form board)",
        "runnable": True,
        "injection": (
            "a marked probe issue on ViraXVespa/GameRight, "
            "assigned to the acting account; a started emission "
            "for the probe worker naming the issue through the "
            "deployment's emit route; then a finished emission"
        ),
        "known_answer": (
            "between the emissions the derivation carries "
            "exactly one standing claim for the probe issue, "
            "held by the probe worker at the GameRight desk; "
            "after finished, none"
        ),
        "readbacks": [
            {
                "surface": "the serve's composed claims read (GET /claims)",
                "window_seconds": 180,
            },
            {
                "surface": "the scratch packet's claims section (GameRight)",
                "window_seconds": 180,
            },
        ],
        "tolerance": "exact on presence, holder, and the span's count",
        "cleanup": (
            "the finished emission is the injection's own second "
            "half; the assignee is removed and the probe issue "
            "closed naming the probe"
        ),
    },
    {
        "id": "P3",
        "hop": "C2",
        "surface": "the status packet (db read of the layer's records)",
        "runnable": True,
        "injection": (
            "the P1 and P2 probe issues themselves, opened on "
            "their boards before their claim acts"
        ),
        "known_answer": (
            "each probe issue exists, open, under its number "
            "from the moment of creation"
        ),
        "readbacks": [
            {
                "surface": "the scratch packet's repo sections (db form)",
                "window_seconds": 600,
            },
        ],
        "tolerance": (
            "exact on the probe issue standing in its section's "
            "new-issues list; the remaining-open delta is "
            "recorded whole — foreign movement inside the "
            "window is the board's life and is named in the "
            "ledger, never silently absorbed"
        ),
        "cleanup": "the probe issues' closes under P1 and P2",
    },
    {
        "id": "P4",
        "hop": "C3",
        "surface": "the composed report (the Status Update flow form)",
        "runnable": True,
        "injection": (
            "none of its own; it rides P3's window — the "
            "scratch populate that fixes the window after "
            "P3's injections stand in the packet"
        ),
        "known_answer": (
            "the staging file's per-repo figures (new, "
            "closed, remaining, merged) read from the "
            "staging packet itself"
        ),
        "readbacks": [
            {
                "surface": "the generate-composed report's per-repo figures",
                "window_seconds": 0,
            },
        ],
        "tolerance": "exact on all four figures across all watched repos",
        "cleanup": "the scratch root's flow files are scratch",
    },
    {
        "id": "P5",
        "hop": "C4",
        "surface": "the checks' own reads (pr-verify, serve form and file form)",
        "runnable": True,
        "injection": (
            "the course's own build PR — a real PR with a "
            "known head, named to the run with --pr"
        ),
        "known_answer": (
            "the board's check-runs record for the PR's head, "
            "read through gh independently of the serve, "
            "judged by the standing rules (settled only; "
            "newest cluster per name per suite) — the file "
            "form's verdict over the handed reads"
        ),
        "readbacks": [
            {
                "surface": "status pr-verify in its serve form",
                "window_seconds": 0,
            },
        ],
        "tolerance": (
            "exact on the verdict's substance — the same "
            "checks verdict and the same merge state; the "
            "two forms state it in two vocabularies (over "
            "a merged PR the serve form's green with its "
            "merged flag standing is the file form's "
            "landed), and the failing set beside it when "
            "the verdict is red"
        ),
        "cleanup": "none — the build PR is the course's own vehicle",
    },
    {
        "id": "P5b",
        "hop": "C4",
        "surface": "the checks' own reads (the disagreeing twins)",
        "runnable": False,
        "injection": (
            "a newest-by-name cancelled or skipped run "
            "standing over a failing twin, injected at the "
            "ingestion source"
        ),
        "known_answer": (
            "the verdict judges the failing twin's suite — "
            "no surface reads the head green"
        ),
        "readbacks": [
            {
                "surface": "status pr-verify in its serve form",
                "window_seconds": 0,
            },
        ],
        "tolerance": "exact",
        "cleanup": "the probe PR is closed at the probe's end",
        "remainder": (
            "priced as the set's remainder on the issue's "
            "re-derivation record: the injection spends a "
            "live PR's CI record as its fixture and must "
            "land at the layer's ingestion source; it is "
            "filed as its own card at the course's landing"
        ),
    },
]


def probe_by_id(probe_id: str) -> dict | None:
    for probe in PROBES:
        if probe["id"] == probe_id:
            return probe
    return None


def new_ledger() -> dict:
    """A fresh ledger carrying the set's records —
    written before any injection exists."""
    return {
        "kind": LEDGER_KIND,
        "version": LEDGER_VERSION,
        "probes": [dict(probe) for probe in PROBES],
        "runs": [],
        "divergences": [],
    }


def load_ledger(path: Path) -> tuple[dict | None, str]:
    """(ledger, problem): a missing file is a fresh
    ledger, never an error; an unreadable or foreign
    file is a problem in plain words."""
    if not path.is_file():
        return new_ledger(), ""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"the probe ledger at {path} cannot be read ({exc})"
    if (
        not isinstance(data, dict)
        or data.get("kind") != LEDGER_KIND
        or not isinstance(data.get("probes"), list)
    ):
        return None, (
            f"the file at {path} is not a {LEDGER_KIND} "
            "record; the run did not touch it"
        )
    data.setdefault("runs", [])
    data.setdefault("divergences", [])
    return data, ""


def save_ledger(path: Path, ledger: dict) -> str:
    """'' on success, else the problem in plain words."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(ledger, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        return f"the probe ledger at {path} could not be written ({exc})"
    return ""
