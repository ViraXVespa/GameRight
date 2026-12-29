"""bodyform — the served-body form of the code-map check
(GR #2720).

The Author's output principle: a command's default output is
its verdict; detail is the exception — carried when the verdict
is a failure, or produced when a flag asks for it. The check's
`Found` lines are the machine record programmatic consumers
read (bot-status's relocate measurer filters its UNMAPPED /
MISSING / DUPLICATE lines and counts from the fields), and
that record stands whole. What the command *serves* as its
default body is this form:

  the header (the map, the root, the rows / scripts / mapped
  counts, the measure), a drift line carrying the drift set
  as counts in the fields' own terms, the failure set in
  full, and the run's remedy prose.

The check itself draws the split, in its standing text: a
DUPLICATE, an AMBIGUOUS finding, and an UNMAPPED finding in
a folder no row claims are failures — decisions the landing
sync cannot take, named before they land (issues #734,
#1007, #2021) — and those lines stand in full here, as
detail on a failure stands. An UNMAPPED finding in a folder
exactly one row claims and a MISSING finding are
regeneration notes: the landing sync's mechanical input,
re-derived from the tree by the sync itself at every
landing. Those lines drop to the drift counts; the note
line is restated to name the counted set and the flag that
serves its lines, and a closing line points at the flag.

Refusals (an `error` field stands), the no-live-code INFO
form, and the CM-grammar check's body are returned as
composed: each is already its verdict's own explanation.
The whole standing body serves behind `--all`, exactly as
the judge composed it; the sync, patch and row actions
never pass through here.
"""
from __future__ import annotations

from gameright.core.found import Found


def _counts_line(found: Found, derivable: int) -> str:
    fields = found.fields
    return (
        f"drift: unmapped {fields['unmapped']} "
        f"(derivable {derivable}, unplaceable {fields['unplaceable']}) "
        f"ambiguous {fields['ambiguous']} missing {fields['missing']} "
        f"duplicate {fields['duplicate']}"
    )


def _note_line(derivable: int, missing: int) -> str:
    parts = []
    if derivable:
        parts.append(
            f"the {derivable} unmapped script(s) in folders "
            "exactly one row claims"
        )
    if missing:
        parts.append(f"the {missing} missing listed file(s)")
    return (
        "note: " + " and ".join(parts) + " stand as counts in "
        "the drift line below — they are regeneration notes, "
        "not failures: the map's tick coverage derives from "
        "the tree, and the sync (`gameright doc code-map "
        "sync`, run at the Pages publish and on demand) "
        "reconciles them mechanically in the render; their "
        "lines stand behind --all; `code-map patch` by hand "
        "only to place a file in a different row than its "
        "folder's owner"
    )


def drift_body(
    found: Found, *, unplaceable: frozenset, ambiguous: frozenset
) -> Found:
    """``found`` with its lines in the drift form, for the
    command boundary of the code-map check. Status and fields
    stand exactly as the judge composed them; only the served
    lines change. ``unplaceable`` and ``ambiguous`` are the
    drift sets the judge judged beside the Found (check.py's
    `build_check_sets`)."""
    if "error" in found.fields or "grammar" in found.fields:
        return found
    if found.status not in ("PASS", "FAIL"):
        return found
    held_unmapped = 0
    held_missing = 0
    lines: list[str] = []
    for line in found.lines:
        if line.startswith("UNMAPPED "):
            path = line[len("UNMAPPED "):]
            if path not in unplaceable and path not in ambiguous:
                held_unmapped += 1
                continue
        elif line.startswith("MISSING "):
            held_missing += 1
            continue
        lines.append(line)
    lines.append(_counts_line(found, held_unmapped))
    if held_unmapped or held_missing:
        note = _note_line(held_unmapped, held_missing)
        lines = [
            note if line.startswith("note:") else line for line in lines
        ]
        lines.append(
            "population: the derivable drift's lines stand "
            "behind --all"
        )
    return Found(lines=lines, status=found.status, fields=found.fields)
