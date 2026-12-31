"""The gates file's parser (GR #2978): gates.md read into the
registry's rows — and the legs and events the file states, carried
as data beside the parse.

The parse is structural, not interpretive: a standing entry is its
heading (label, title) and its authored blocks in order — a block
is a bold-lead bullet (``- **Lead:** text``) or a raw line (the
file's italic record-form lines) — and the decomposed columns
(held_work, the ruling lead and text, the gloss where the file
marks one, the state and its note) derive from those blocks by
the file's own forms. A removed gate's record under Removed gates
is its bold removal line and its lines, carried whole.

The legs and the dated events are the file's statements in
queryable form, transcribed from the file read whole: G-2's two
required sub-gates and G-9's actuator legs (their states as the
file states them), and each gate's dated history with its
citations as the file carries them. They are data here because
the file states them in prose, not in a grammar a parser could
derive them from without inventing readings.
"""
from __future__ import annotations

import re

from .schema import STATES

_HEADING = re.compile(r"^## (G-\d+) · (.*)$")
_BULLET = re.compile(r"^- \*\*(.+?):\*\* (.*)$")
_REMOVED_HEADING = "## Removed gates"

#: The state phrases, longest first so a phrase that prefixes
#: another wins the match.
_STATES_BY_LENGTH = sorted(STATES, key=len, reverse=True)

_GLOSS_FORMS = (
    re.compile(r"\*Gloss \(house\): (.*?)\*", re.S),
    re.compile(r"\*House gloss only — (.*?)\*", re.S),
)


def _split_state(text: str) -> tuple[str | None, str | None]:
    for phrase in _STATES_BY_LENGTH:
        if text == phrase:
            return phrase, None
        if text.startswith(phrase) and text[len(phrase)] in " —,(":
            return phrase, text[len(phrase):].strip(" —,").strip() or None
    return None, text


def _gloss_of(text: str | None) -> str | None:
    if not text:
        return None
    for form in _GLOSS_FORMS:
        match = form.search(text)
        if match:
            return match.group(1)
    return None


def _blocks_of(lines: list[str]) -> list[dict]:
    blocks: list[dict] = []
    for line in lines:
        match = _BULLET.match(line)
        if match:
            blocks.append({"lead": match.group(1) + ":", "text": match.group(2)})
        else:
            blocks.append({"raw": line})
    return blocks


def _gate_row(label: str, title: str, lines: list[str], tombstone: bool) -> dict:
    blocks = _blocks_of(lines)
    row: dict = {
        "label": label,
        "title": title,
        "held_work": None,
        "ruling_lead": None,
        "ruling_text": None,
        "gloss": None,
        "state": None,
        "state_note": None,
        "tombstone": tombstone,
        "removal_note": None,
        "blocks": blocks,
    }
    if tombstone:
        row["removal_note"] = lines[0] if lines else None
        return row
    for block in blocks:
        lead = block.get("lead")
        if lead == "Held work:":
            row["held_work"] = block["text"]
        elif lead in ("Gate:", "Gates (two, both required):"):
            row["ruling_lead"] = lead
            row["ruling_text"] = block["text"]
        elif lead == "State:":
            row["state"], row["state_note"] = _split_state(block["text"])
    row["gloss"] = _gloss_of(row["ruling_text"])
    return row


def parse_gates_text(text: str) -> dict:
    """{meta, gates} — the file decomposed into registry rows.

    meta carries the document's standing parts (header,
    removed_heading); each gate carries its positions in the
    file's two lists beside its row fields."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    first = next(i for i, line in enumerate(lines) if line.startswith("## "))
    header = "\n".join(lines[:first - 1]) if lines[first - 1] == "" else "\n".join(lines[:first])
    gates: list[dict] = []
    standing_pos = 0
    removed_pos = 0
    i = first
    in_removed = False
    while i < len(lines):
        line = lines[i]
        if line == _REMOVED_HEADING:
            in_removed = True
            i += 1
            continue
        match = _HEADING.match(line)
        if match and not in_removed:
            j = i + 1
            body: list[str] = []
            while j < len(lines) and lines[j] != "":
                body.append(lines[j])
                j += 1
            row = _gate_row(match.group(1), match.group(2), body, tombstone=False)
            standing_pos += 1
            row["standing_position"] = standing_pos
            row["removed_position"] = None
            gates.append(row)
            i = j
            continue
        if in_removed and line.startswith("**G-"):
            j = i
            body = []
            # The file carries one irregular separator: two
            # blank lines before the last tombstone. The extra
            # blank rides the block as an empty first line, so
            # the render reproduces the file as it stands.
            if i >= 2 and lines[i - 1] == "" and lines[i - 2] == "":
                body.append("")
            while j < len(lines) and lines[j] != "":
                body.append(lines[j])
                j += 1
            label = re.match(r"\*\*(G-\d+)", line).group(1)
            # A gate with a standing stub (G-1: a heading with
            # no blocks) joins its stub row; a removed-only
            # gate takes its own row. The join must test the
            # stub form, not the label alone: G-9's label was
            # reused by a standing gate with blocks of its
            # own, and a label-only join would merge the two
            # gates the file keeps apart.
            stub = next(
                (
                    g
                    for g in gates
                    if g["label"] == label
                    and not g["tombstone"]
                    and not g["blocks"]
                ),
                None,
            )
            removed_pos += 1
            if stub is not None:
                stub["tombstone"] = True
                stub["removed_position"] = removed_pos
                stub["removal_note"] = body[0]
                stub["removed_blocks"] = _blocks_of(body)
            else:
                row = _gate_row(label, "", body, tombstone=True)
                row["standing_position"] = None
                row["removed_position"] = removed_pos
                row["removed_blocks"] = _blocks_of(body)
                gates.append(row)
            i = j
            continue
        i += 1
    return {
        "meta": {"header": header, "removed_heading": _REMOVED_HEADING},
        "gates": gates,
    }


#: The legs the file states, by (label, tombstone): each leg's
#: name, its state as the file states it, and its note in the
#: file's substance.
LEGS: dict[tuple[str, bool], list[dict]] = {
    ("G-2", False): [
        {
            "leg": "a",
            "held_work": "the send itself, judged on results",
            "state": "WAITING",
            "note": "\"we should only send it over if Full winds up showing strong results. Not just minor ones.\" (Vira, 2026-12-13) — judged on the job-cell numbers when they land; no threshold was pre-committed; the call is hers if close.",
        },
        {
            "leg": "b",
            "held_work": "the send itself, on her word",
            "state": "WAITING",
            "note": "\"Really don't send it over unless I say so.\" (Vira, 2026-12-13).",
        },
    ],
    ("G-9", False): [
        {
            "leg": "claim",
            "held_work": "the duplicate guard's claim firing directly",
            "state": "RELEASED",
            "note": "Released 2026-12-18 on her decision (\"Ungate the claim leg; the dispatch leg waits for the router\"), on the case at GR #1248 (comment 7855511753).",
        },
        {
            "leg": "dispatch",
            "held_work": "the duplicate guard's dispatch firing directly",
            "state": "WAITING",
            "note": "Its evidence did not meet the bar (the 2026-12-16 duplicate dispatch, DD-side PR sequence #829/#831) and it has no standing mechanism until the router (GR #1172's family) stands; its case re-runs against the router then.",
        },
        {
            "leg": "promotion",
            "held_work": "GPU staging's promotion firing directly",
            "state": "RELEASED",
            "note": "Released 2026-12-18 under the release rule (GR #1248, comment 7855834846): every staged promotion inside one feeder cycle, zero promotable waits beyond a cycle in the feeder era.",
        },
        {
            "leg": "successor",
            "held_work": "successor dispatch firing directly",
            "state": "WAITING",
            "note": "Not ungatable on its evidence (GR #1248, comment 7855720866): neither the firing mechanism (the router) nor its declared input exists. Prerequisites in order: successor declarations as board data (GR #1187), a finish-path completeness check, the router — then the case re-runs.",
        },
        {
            "leg": "merge-slot",
            "held_work": "the merge-slot nudge firing directly",
            "state": "WAITING",
            "note": "Nothing ungated (GR #1248, comment 7855953412): its signal half has no subject until the router stands; what passed its standing-form test is branch protection plus seat discipline, no actuator form for an ungate to name.",
        },
    ],
}

#: The dated history the file carries, by (label, tombstone):
#: (date, actor, kind, citation, note) — citations verbatim as
#: the file carries them.
EVENTS: dict[tuple[str, bool], list[tuple]] = {
    ("G-2", False): [
        ("2026-12-13", "the Author", "registered",
         "\"we should only send it over if Full winds up showing strong results. Not just minor ones.\" / \"Really don't send it over unless I say so.\"",
         "Two gates, both required (legs a and b)."),
        ("2026-12-18", "the Author", "note",
         "\"those benchmarks are poison.\"",
         "Her verdict on the benchmark record: it is not to be used or quoted, and gate (a)'s test cannot be discharged by it."),
    ],
    ("G-3", False): [
        ("2026-12-14", "the Author", "released",
         "\"May as well fold in all that other rewrite stuff we were waiting for. The right moment hath come.\"",
         "Released 2026-12-14 23:58 CST, folding the parked scrub into the theoviralogy rewrite programme."),
    ],
    ("G-4", False): [
        ("2026-12-10", "the Author", "registered",
         "\"Not until it's ready for it, that's for damn sure.\"",
         "Strengthened 2026-12-11: \"No branch protection until we're sure the system is working... So not for a few days at least.\""),
        ("2026-12-15", "the Author", "corrected",
         "\"I was explicitly clear on the branch protection thing, so 998 is an imagined issue.\"",
         "The gate is not a pending authorization; the earlier WAITING framing was main's error."),
        ("2026-12-16", "the Author", "state-changed",
         "\"Turn on branch protection for all of the repos so I finally stop being told about it.\"",
         "CLOSED by her direct order; protection applied and verified by read-back the same night. The gate is done and does not resurface."),
    ],
    ("G-5", False): [
        ("2026-12-09", "the Author", "registered",
         "\"Do we actually want to submit to those lists before we're release ready and proven?\"",
         None),
        ("2026-12-14", "the Author", "note",
         "\"Close and reopen at release for that second one.\"",
         "PR #182 (the registry prep) closed on her ruling; reopening it is a named release action of this gate."),
        ("2026-12-16", "the Author", "state-changed",
         None,
         "The tracking issue (GameRight #125) was closed by the Author herself; the gate's question is unchanged and the release-time actions stand."),
    ],
    ("G-9", False): [
        ("2026-12-17", "the Author", "registered",
         "\"Keep actuators evidence-gated, one by one.\"",
         "Each actuator releases on its own §9 test evidence, assembled as a case per actuator (the programme is GR #1248)."),
        ("2026-12-18", "the Author", "note",
         "\"Anything that passes without issue can be ungated without needing my approval.\"",
         "The release rule (2026-12-18 17:03 CST): a case that passes without issue ungates in the act, on the evidence, and is reported."),
        ("2026-12-18", "the Author", "partially-released",
         "\"Ungate the claim leg; the dispatch leg waits for the router\"",
         "The duplicate guard's claim leg released on her decision, on the case at GR #1248 (comment 7855511753); the guard's dispatch leg stays WAITING."),
        ("2026-12-18", "house act", "released",
         "GR #1248, comment 7855834846",
         "GPU staging's promotion leg released under the release rule: item 3(a) passed without issue."),
    ],
    ("G-11", False): [
        ("2026-12-19", "the Author", "registered",
         "\"but I want to keep any paid endpoints out of the system until it's sured up.\"",
         "Her direction in the Isekai chat, reported same-turn; the bar binds the DepthDriver desk's cures' Gathers as well."),
    ],
    ("G-1", True): [
        ("2026-12-16", "the Author", "removed",
         "\"Can you just forget about that trailer?\"",
         "Removed on her direct order; the record stands only so the gate is never re-registered from its history."),
    ],
    ("G-8", True): [
        ("2026-12-17", "the Author", "removed",
         "\"How am I supposed to walk it if it never got built? Close it anyway. I told you to close all of the Covening stuff.\"",
         "Removed on her direct order; the whole Session 6 plan stands inside her closure of all Covening work."),
    ],
    ("G-10", True): [
        ("2026-12-15", "the Author", "registered",
         "\"Just making sure you're not going to mark off a few issues, package 0.3.3 and then start benchmarking without authorization.\"",
         "Registered on her check, minutes before its removal."),
        ("2026-12-15", "the Author", "removed",
         "\"Why would it wait on me?\"",
         "Her immediate correction: a condition naming a state of work is judged against the live board by main, not held for her presence."),
    ],
    ("G-9", True): [
        ("2026-12-14", "the Author", "removed",
         "\"You shouldn't just leave finished work unpublished. You missed my entire point on that one and it's safer just to have no gate at all at this point. Just push it whenever it's ready.\"",
         "No gate on the theoviralogy republication; the record stands only so the gate is never re-registered from its history."),
    ],
}

#: Registered dates the file supports, by (label, tombstone).
REGISTERED_ON: dict[tuple[str, bool], str] = {
    ("G-2", False): "2026-12-13",
    ("G-4", False): "2026-12-10",
    ("G-5", False): "2026-12-09",
    ("G-9", False): "2026-12-17",
    ("G-11", False): "2026-12-19",
    ("G-10", True): "2026-12-15",
}
