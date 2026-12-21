"""The claim command's text (issue #681): the grammar
blocks, composed, and the Row derivation.

The blocks are composed here and nowhere else, so the
grammar the ledger reads is written in exactly one
hand: the claim block (``/claim``, with ``Agent:`` /
``Row:`` / ``Date:`` lines) and the release block
(``/release``, with ``Agent:`` / ``Date:`` lines). The
act verifies each composed block against the ledger's
own parser (``statusclaims``) before posting it.

The Row derivation is the other half of the text: an
issue's derivation record — the one
``statusrows.find_record`` returns under the family's
precedence (the body's record wins, else the first
record-carrying comment) — supplies the claim's key.
A record naming a row yields ``<slug> — batch:
<batch>``; the door form yields ``none — door:<door>``
only when ``design/routes.yaml`` names that door. A
task-group label is not a door. Everything else
refuses in plain words: the tool derives the key or
does not act, and accepts no free-typed Row.
"""
from __future__ import annotations


def claim_block(
    agent: str, row_line: str, date_text: str, note: str = ""
) -> str:
    """The §3 claim comment, in the ledger's canonical
    grammar: ``/claim`` opening, then the ``Agent:``,
    ``Row:`` and ``Date:`` lines; the note, when one is
    given, stands after the block as the board's real
    claims carry their prose."""
    body = (
        f"/claim\nAgent: {agent}\nRow: {row_line}\n"
        f"Date: {date_text}\n"
    )
    if note:
        body += f"\n{note}\n"
    return body


def release_block(agent: str, date_text: str, note: str = "") -> str:
    """The §3 release comment, in the grammar the ledger
    parses: ``/release`` opening, then the ``Agent:``
    and ``Date:`` lines; the note, when one is given,
    stands after the block."""
    body = f"/release\nAgent: {agent}\nDate: {date_text}\n"
    if note:
        body += f"\n{note}\n"
    return body


def declared_doors(repo: str) -> tuple[set[str] | None, str]:
    """(door names, note) from ``repo``'s
    ``design/routes.yaml`` on GitHub — the one door
    list, read, not copied. The set is the file's
    door names when the read stands. None with an
    empty note means the repo carries no routes file.
    None with a note means the map was not read, and
    the note says why."""
    from .statusdoors import read_map_github

    door_map, _provenance, note = read_map_github(repo)
    if door_map is None:
        return None, note
    return set(door_map.doors), ""


def derive_row(
    record: dict | None,
    batch: str,
    doors: set[str] | None = None,
    door_note: str = "",
) -> tuple[str, str]:
    """(row line, refusal) from an issue's derivation
    record — exactly one of the pair is non-empty. A
    record naming a row yields ``<slug> — batch:
    <batch>`` and requires the batch (the agent names
    the work; the tool derives the row); the door form
    yields ``none — door:<door>`` when ``doors`` is
    that repo's ``design/routes.yaml`` door names and
    the name is one of them, and refuses a batch; a
    name the file does not declare, a map that was
    not read, a record declaring no row and no door,
    and no record at all, refuse in plain words."""
    if record is None:
        return "", (
            "no derivation record stands on the issue — "
            "neither its body nor any comment carries a "
            "`Row (predicted):` line or a `Row: none — …` "
            "exception, so the triage derivation settles "
            "no Row for it, and this command accepts no "
            "free-typed Row. Record the row first (the "
            "derivation record is the source), then claim."
        )
    if record["kind"] == "row":
        slug = record["slug"]
        if not batch:
            return "", (
                f"the derivation record "
                f"({record['source']}) names row {slug}, "
                "and a row-keyed claim carries a batch — "
                "name the work's batch with --batch; the "
                "tool derives the row, the agent names "
                "the work."
            )
        return f"{slug} — batch: {batch}", ""
    reason = record["reason"]
    if reason.startswith("door:"):
        door = reason[len("door:"):].strip()
        if door:
            if batch:
                return "", (
                    f"the derivation record "
                    f"({record['source']}) settles this "
                    f"issue on door {door}, and the door "
                    "form carries no batch — drop --batch; "
                    "the tool does not write a Row the "
                    "derivation did not yield."
                )
            if doors is None:
                if door_note:
                    return "", (
                        f"the derivation record "
                        f"({record['source']}) names door "
                        f"{door}, and design/routes.yaml "
                        f"was not read ({door_note}), so "
                        "no door can be accepted."
                    )
                return "", (
                    f"the derivation record "
                    f"({record['source']}) names door "
                    f"{door}, and the repo carries no "
                    "design/routes.yaml, so no door can "
                    "be accepted. The door slot binds to "
                    "that file."
                )
            if door not in doors:
                return "", (
                    f"the derivation record "
                    f"({record['source']}) names door "
                    f"{door}, and design/routes.yaml does "
                    "not name that door. The door slot "
                    "accepts a name only when that file "
                    "names the door. The board's task:* "
                    "labels are grouping, not doors. "
                    "Dispatch by door means a door named "
                    "in design/routes.yaml."
                )
            return f"none — door:{door}", ""
    return "", (
        f"the derivation record ({record['source']}) "
        f"settles no Row for this issue — it reads "
        f"`Row: none — {reason}` — so there is no key "
        "for the tool to claim under. The record is the "
        "source: correct it there, or work the issue "
        "outside the claims protocol."
    )
