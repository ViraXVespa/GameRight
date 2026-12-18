"""The approval-gates registry, verified at signal
time (incorporation, issue #518).

The Author places work behind her approval, her
certification, or a named condition, and main keeps the
live registry of those gates in ``gates.md`` — each
entry names the held work, the gate, what it releases
on, and its state (WAITING, RELEASED, or PARKED, the
registry's own vocabulary). The registry exists because
of a failure, recorded on its first entry: on 2026-12-13
main released the theoviralogy trailer shoot on a desk's
completion report while the Author's certification gate
was still outstanding. The gate existed in prose memory
and nothing consulted it at signal time; the registry is
the machine-readable source that replaced the memory,
and this check is its gate.

The check reads the registry fresh — it never edits it;
releases are recorded by main on the releasing event —
and verifies every entry:

- **shape** — an entry (a ``## G-N · <title>`` section)
  carries its held work (``**Held work:**``), its gate
  (``**Gate:**``, or ``**Gates ...:**`` where a gate has
  parts), and its state (``**State:**``). An entry
  missing any of the three, two entries under one gate
  id, or a registry carrying no entries at all is a
  **malformed** defect, named with what is missing: a
  parse that finds nothing in a non-empty registry
  means the format drifted, and a vacuous pass over it
  would be the family's founding failure in a new coat.
- **state vocabulary** — the state word must be one of
  WAITING / RELEASED / PARKED. Any other word is an
  **unknown-state** defect, named: a state the
  vocabulary does not carry cannot be consulted at
  signal time.
- **release evidence** — a gate marked RELEASED must
  cite its releasing event on its State line: a date
  and a source (a URL, an issue or PR reference, or a
  commit sha). A RELEASED gate without that citation
  is an **uncited-release** defect, named — the
  mirror image of the failure the registry answers: a
  release standing on a report instead of a record.
  WAITING and PARKED gates need no evidence; they are
  reported as standing.
- **the override record** — an entry may carry an
  ``**Override:**`` field: the Author's word releasing
  this one gate for one signal, recorded on the entry
  (the signal gate's only override path, issue #526 —
  there is no override a caller can pass in). An
  override that cites nothing — no date, no source —
  is an **uncited-override** defect, named on the same
  principle as an uncited release: her word stands on
  a record, or it does not stand.

The section's state is ``sound`` when no defect stands,
``defective`` when any does, and ``unverified`` when
the registry could not be read — never an empty pass
over a registry the check did not read. The verdict
names every gate's state with its provenance (the
registry path and the read instant), so a go-signal
reader sees the whole board in one result, and the run
fails on any state but sound, so a signal-time
consultation can gate on the exit.

The registry path resolves in order: ``--registry
PATH`` (the explicit override) → the ``gates:`` path
setting in design/status.yaml (layered top-level /
profile exactly like ``checkpoint:``) → ``gates.md``
at the watching tree's root — the coordination root
that holds design/status.yaml, where the live registry
sits. When ``--registry`` is given the config is not
loaded at all: the registry is the run's only input,
and an unrelated config problem must not block a
signal-time read.

This check is standalone by design, where steps 1, 2,
3 and 5 wired their sections into the status packet:
the registry is main's own house-level file, consulted
at signal time — an event, not a cadence — and a
packet section would be a stale copy of a file whose
whole point is to be read fresh at the moment of the
signal. A generated report standing in for the registry
is the prose-memory failure with better formatting.
Like receipts-check (step 6), the registration is the
command; the ``gates:`` config key is declared in the
schema now, so the path has one named home rather than
a hardcoded guess in the command.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gates-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statuspacket
from .found import Found, _root
from .statuspacket import _iso
from .statusreport import _resolve

STATES = ("WAITING", "RELEASED", "PARKED")
REGISTRY_REL = "gates.md"

_HEADING_RE = re.compile(r"^##\s+(G-[A-Za-z0-9-]+)\s*·\s*(.+?)\s*$")
_FIELD_RE = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$")
_STATE_WORD_RE = re.compile(r"^[^A-Za-z]*([A-Za-z]+)")
_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_SOURCE_RE = re.compile(r"https?://\S+|#\d+|\b[0-9a-f]{7,40}\b")

PROVENANCE = (
    "the approval-gates registry read from {path} at "
    "{at}; every entry's shape, state word and release "
    "evidence read from that one read — the registry is "
    "verified, never edited"
)


# ---------------------------------------------------------------------------
# the parse — pure over the registry's text.
# ---------------------------------------------------------------------------


def _has_citation(text: str) -> bool:
    """A releasing event's citation on a State line: a
    date, and a source — a URL, an issue or PR reference
    (``#110``, ``DD #998``), or a commit sha. Either
    half alone is not a citation: a date with no source
    cannot be followed, and a source with no date does
    not say when the gate released."""
    return bool(_DATE_RE.search(text)) and bool(_SOURCE_RE.search(text))


def parse_registry(text: str) -> list[dict]:
    """The registry's gate entries, in file order. Each
    entry: its id, its title, the fields it carries
    (``held_work`` / ``gate`` / ``state`` — the field's
    text, or None when the entry does not carry it —
    plus the optional ``releases_on``, ``override`` and
    ``scope`` fields), the state word its State line opens with
    (upper-cased, or "" when it opens with none),
    whether its State line cites a releasing event,
    whether an override it carries cites the Author's
    word, and its shape defects. Judgement lives in the
    verdict below; this reads the grammar the registry
    is written in."""
    entries: list[dict] = []
    current: dict | None = None
    last_key: str | None = None
    for line in text.splitlines():
        heading = _HEADING_RE.match(line)
        if heading:
            current = {
                "id": heading.group(1),
                "title": heading.group(2),
                "held_work": None,
                "gate": None,
                "state": None,
                "releases_on": None,
                "override": None,
                "scope": None,
            }
            entries.append(current)
            last_key = None
            continue
        if line.startswith("## "):
            current = None
            last_key = None
            continue
        if current is None:
            continue
        field = _FIELD_RE.match(line)
        if not field:
            # A wrapped field bullet's continuation line,
            # directly under the bullet, belongs to the
            # field — the registry is hand-kept markdown,
            # and a long State line wraps like any other.
            stripped = line.strip()
            if stripped and last_key:
                current[last_key] = (
                    f"{current[last_key]} {stripped}"
                ).strip()
            else:
                last_key = None
            continue
        label, rest = field.group(1).strip(), field.group(2).strip()
        if label == "Held work":
            current["held_work"] = rest
            last_key = "held_work"
        elif label == "Gate" or label.startswith("Gates"):
            current["gate"] = rest
            last_key = "gate"
        elif label == "Releases on":
            current["releases_on"] = rest
            last_key = "releases_on"
        elif label == "State":
            current["state"] = rest
            last_key = "state"
        elif label == "Override":
            current["override"] = rest
            last_key = "override"
        elif label == "Scope":
            current["scope"] = rest
            last_key = "scope"
        else:
            last_key = None
    seen: set[str] = set()
    for entry in entries:
        defects: list[str] = []
        if entry["id"] in seen:
            defects.append(
                f"gate id {entry['id']} is carried by two entries — "
                "one id must name one gate, or the board cannot be "
                "consulted by id"
            )
        seen.add(entry["id"])
        if not entry["held_work"]:
            defects.append("carries no Held work field")
        if not entry["gate"]:
            defects.append("carries no Gate field")
        if entry["state"] is None:
            defects.append("carries no State field")
        entry["defects"] = defects
        word = _STATE_WORD_RE.match(entry["state"] or "")
        entry["state_word"] = word.group(1).upper() if word else ""
        entry["cited"] = bool(entry["state"]) and _has_citation(
            entry["state"]
        )
        entry["override_cited"] = bool(
            entry["override"]
        ) and _has_citation(entry["override"])
    return entries


# ---------------------------------------------------------------------------
# the verdict — pure over the entries it is handed.
# ---------------------------------------------------------------------------


def compute_section(
    entries: list[dict], registry: str, moment: datetime
) -> dict:
    """The check's section over a read registry. Its
    state is ``defective`` when any entry is malformed,
    names a state outside the vocabulary, or reads
    RELEASED without citing its releasing event — or
    when the registry carries no entries at all — and
    ``sound`` otherwise."""
    gates: list[dict] = []
    counts = {
        "gates": len(entries), "waiting": 0, "released": 0,
        "parked": 0, "defects": 0,
    }
    for entry in entries:
        defects = [
            {"kind": "malformed", "detail": detail}
            for detail in entry["defects"]
        ]
        if entry["state"] is not None:
            if entry["state_word"] not in STATES:
                defects.append(
                    {
                        "kind": "unknown-state",
                        "detail": (
                            f"names state {entry['state_word']!r}, "
                            "which is not in the registry's "
                            "vocabulary (WAITING, RELEASED, PARKED)"
                        ),
                    }
                )
            elif entry["state_word"] == "RELEASED" and not entry["cited"]:
                defects.append(
                    {
                        "kind": "uncited-release",
                        "detail": (
                            "reads RELEASED but its State line "
                            "cites no releasing event — a citation "
                            "names a date and a source (a URL, an "
                            "issue or PR reference, or a commit)"
                        ),
                    }
                )
        if entry["override"] and not entry["override_cited"]:
            defects.append(
                {
                    "kind": "uncited-override",
                    "detail": (
                        "carries an Override field that cites "
                        "nothing — the Author's word recorded "
                        "on the entry names a date and a source "
                        "(a URL, an issue or PR reference, or a "
                        "commit), or the override does not stand"
                    ),
                }
            )
        if entry["state_word"] in STATES:
            counts[entry["state_word"].lower()] += 1
        counts["defects"] += len(defects)
        gates.append(
            {
                "id": entry["id"],
                "title": entry["title"],
                "state": entry["state_word"],
                "override": bool(entry["override"]),
                "override_cited": entry["override_cited"],
                "defects": defects,
            }
        )
    if not entries:
        counts["defects"] += 1
    state = "defective" if counts["defects"] else "sound"
    return {
        "state": state,
        "gates": gates,
        "counts": counts,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


def unverified_section(
    registry: str, problem: str, moment: datetime
) -> dict:
    """The section for a registry that could not be
    read: the state is ``unverified`` and the problem
    is named — never an empty board reported as sound."""
    return {
        "state": "unverified",
        "gates": [],
        "counts": {
            "gates": 0, "waiting": 0, "released": 0,
            "parked": 0, "defects": 0,
        },
        "problem": problem,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


# ---------------------------------------------------------------------------
# the section's plain-words lines.
# ---------------------------------------------------------------------------


_DEFECT_WORDS = {
    "malformed": "is malformed: it {detail}",
    "unknown-state": "{detail}",
    "uncited-release": "{detail}",
    "uncited-override": "{detail}",
}


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every standing gate
    named with its state, every defect named with its
    gate and its reason, and the state itself stated —
    a go-signal reader sees the whole board."""
    lines: list[str] = []
    if section["state"] == "unverified":
        lines.append(
            f"Gates check: the registry at "
            f"{section['registry']} could not be read "
            f"({section['problem']}), so the gates are "
            "unverified — no go-signal should stand on a "
            "registry this run did not read."
        )
        return lines
    for gate in section["gates"]:
        name = f"{gate['id']} · {gate['title']}"
        if not gate["defects"]:
            if gate["state"] == "RELEASED":
                lines.append(
                    f"Gates check: {name} — RELEASED, its "
                    "releasing event cited on the entry."
                )
            elif gate.get("override_cited"):
                lines.append(
                    f"Gates check: {name} — "
                    f"{gate['state']}: the held work stands "
                    "behind its gate, and an override stands "
                    "on the entry — the Author's word, cited, "
                    "releasing this gate for a signal that "
                    "names it."
                )
            else:
                lines.append(
                    f"Gates check: {name} — "
                    f"{gate['state']}: the held work stands "
                    "behind its gate."
                )
        for defect in gate["defects"]:
            words = _DEFECT_WORDS[defect["kind"]].format(
                detail=defect["detail"]
            )
            lines.append(f"Gates check: {name} {words}.")
    counts = section["counts"]
    if not section["gates"]:
        lines.append(
            f"Gates check: the registry at "
            f"{section['registry']} carries no gate entries "
            "in the registry's shape (## G-N · a title, with "
            "Held work, Gate and State fields) — the format "
            "has drifted, or this is not the registry; the "
            "check cannot report a board it cannot parse."
        )
    if section["state"] == "sound":
        lines.append(
            f"Gates check: all {counts['gates']} gate(s) "
            "stand in the registry's vocabulary with their "
            "shape intact "
            f"({counts['waiting']} waiting, "
            f"{counts['released']} released, "
            f"{counts['parked']} parked) — the board above "
            "is the board a go-signal may be read against."
        )
    else:
        lines.append(
            "Gates check: the defects above stand in the "
            "registry — a gate that cannot be read in the "
            "registry's own shape cannot be consulted at "
            "signal time, and no release should be taken "
            "from an entry that does not cite it."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — no packet, no watermark: the
# registry is read fresh, and the exit carries the
# verdict for the signal-time consultation.
# ---------------------------------------------------------------------------


def run_gates_check(
    registry_path: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one registry
    file. A registry that is not a file, or cannot be
    read as UTF-8 text, is ``unverified`` with the
    problem named — never an empty pass. Nothing is
    written; the run fails on any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    registry = str(registry_path)
    if not registry_path.is_file():
        section = unverified_section(
            registry, "the path is not a file", moment
        )
    else:
        try:
            text = registry_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = unverified_section(
                registry, "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            section = compute_section(
                parse_registry(text), registry, moment
            )
    counts = section["counts"]
    lines = [
        f"gates check over {section['registry']} "
        f"({counts['gates']} gate(s): {counts['waiting']} "
        f"waiting, {counts['released']} released, "
        f"{counts['parked']} parked, "
        f"{counts['defects']} defect(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "gates": counts["gates"],
        "waiting": counts["waiting"],
        "released": counts["released"],
        "parked": counts["parked"],
        "defects": counts["defects"],
        "registry": section["registry"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def gates_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status gates-check``."""
    args = ctx.args
    registry_arg = str(getattr(args, "registry", "") or "")
    if registry_arg:
        found, _section = run_gates_check(
            Path(registry_arg).expanduser()
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx,
            problems + ["The check did not run."],
            "bad-config",
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.gates or REGISTRY_REL
    found, _section = run_gates_check(_resolve(root, declared))
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
