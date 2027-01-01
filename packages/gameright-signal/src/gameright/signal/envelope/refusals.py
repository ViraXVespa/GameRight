from __future__ import annotations
import unicodedata


SCHEMA_VERSION = 1


PROVENANCES = ("reported", "observed", "derived")


#: The GUIP steps a worker's phase may name (issue #1079), in
#: the loop's own order: the order the board's distance bands
#: read (Gather nearest its desk, Prove farthest).
PHASES = ("gather", "understand", "implement", "prove")


#: The protocol steps a worker's declared assignment may
#: name (GR #3026, restated by GR #3057), in the canonical
#: order the design database's protocol population states
#: them (GR #3056): the ten units of DUCTAPE RIG standing
#: in design.protocol_units under the harness level,
#: GameRight's own, read by their ordinal — Document,
#: Understand, Census, Triage, Audit, Prove, Estimate,
#: Report, Implement, Gather. A step-set states each
#: letter at most once, in this order, so every standing
#: notation spells one way (DUPIG, never the same set in
#: another order).
ASSIGNMENT_STEPS = "DUCTAPERIG"


#: The steps' names, in ASSIGNMENT_STEPS' order — the
#: population's own names, carried for the refusal's
#: plain words.
ASSIGNMENT_STEP_NAMES = (
    "Document", "Understand", "Census", "Triage", "Audit",
    "Prove", "Estimate", "Report", "Implement", "Gather",
)


def assignment_steps_pattern() -> str:
    """The schema form of the assignment grammar: the
    pattern admitting exactly the canonical step-sets —
    each letter of ASSIGNMENT_STEPS optional, in the
    canonical order, and nothing else. The worker
    record's check composes its pattern from this one
    statement, so the envelope and the schema refuse
    the same strings by construction, never by a second
    copy kept in step by hand."""
    return "^" + "?".join(ASSIGNMENT_STEPS) + "?$"


def assignment_refusal(steps: str) -> str:
    """Why this step-set stands outside the grammar, in
    plain words, or "" where it stands inside it (GR
    #3026): the letters are the protocol's steps, each at
    most once, in the canonical order — the same sets the
    worker record's own check admits, its pattern composed
    from the one statement above. The empty form states
    no assignment and is no refusal: an event that carries
    no step-set canonicalizes exactly as it did before
    the field existed."""
    if not steps:
        return ""
    last = -1
    for letter in steps:
        if letter not in ASSIGNMENT_STEPS:
            return (
                f"an assignment's steps are drawn from"
                f" {ASSIGNMENT_STEPS} ({', '.join(ASSIGNMENT_STEP_NAMES)}):"
                f" {steps!r} names {letter!r}, which is no step"
            )
        index = ASSIGNMENT_STEPS.index(letter)
        if index <= last:
            return (
                f"an assignment's steps stand in the canonical"
                f" order {ASSIGNMENT_STEPS}, each at most once:"
                f" {steps!r} does not"
            )
        last = index
    return ""


#: The viewer line's limit, in words (the Author's stated form
#: on #951): a line is narration for an audience, short enough to
#: read at a glance on the board's face.
LINE_WORD_LIMIT = 15


def line_word_count(text: str) -> int:
    """A line's length in words: whitespace-separated tokens."""
    return len(text.split())


#: A door name's limit, in characters (issue #1157): the cap
#: the label derivation's screen family carries — a door's
#: name is a name, short enough to stand on the board's face.
DOOR_CHAR_LIMIT = 120


def door_refusal(door: str) -> str:
    """Why this door stands outside the grammar, in plain
    words, or "" where it stands inside it (issues #1157,
    #1229): a door name is a door of the carried map, stated
    in plain words — at most DOOR_CHAR_LIMIT characters, a
    single line, no control or format characters. This
    grammar guards the name's form only; whether the name
    resolves is the map's question, answered at the wrapper
    (``doorresolve``). The envelope raises this refusal and
    the wrappers name it, so the grammar stands in one place."""
    if len(door) > DOOR_CHAR_LIMIT:
        return (
            f"a worker's door is at most {DOOR_CHAR_LIMIT} characters: "
            f"this one carries {len(door)} — the door is a door of the "
            "carried map, stated in plain words, and a name over "
            "the cap is refused, never trimmed"
        )
    if any(unicodedata.category(ch) in ("Cf", "Cc") for ch in door):
        return (
            "a worker's door is a single line of plain words: this one "
            "carries characters that are not — state the door's name "
            "in plain words, or state none"
        )
    return ""


#: The direction event's type (issue #1082): the deployment's
#: declared principal directing a desk or a worker at a piece
#: of work, recorded by the desk that received the direction.
#: The principal's other first-class type is the GitHub
#: adapter's ``principal.commented``; this one is the desks'
#: own record, and no adapter derives it.
DIRECTED_TYPE = "principal.directed"


def direction_refusal(*, sub_contact: str, worker: str, refs: dict,
                      line: str) -> str:
    """Why this direction event stands outside the form, in
    plain words, or "" where it stands inside it (issue
    #1082): a direction event states who the Author directed
    (a desk in ``sub_contact``, or a worker in ``worker``),
    at what (the work's reference in ``refs`` — an
    ``issue_ref``, or an issue or PR number), and its
    summary in the ``line`` field, authored by the receiving
    desk in the viewer line's discipline. The envelope
    raises this refusal and the publish doors name it, so
    the form stands in one place. (The line's word limit is
    the standing check every event passes, not this one's.)"""
    if not sub_contact and not worker:
        return (
            "a direction event names who the Author directed — a desk "
            "(--desk) or a worker (--worker); this one names neither, "
            "and a direction at no one is not a direction"
        )
    if not (refs.get("issue_ref") or refs.get("issue") or refs.get("pr")):
        return (
            "a direction event names the work it was aimed at — an "
            "issue reference (--issue-ref GameRight#1082, or --issue / "
            "--pr with --repo); this one carries no reference, and a "
            "direction at nothing is not a direction"
        )
    if not line.strip():
        return (
            "a direction event carries its summary in the receiving "
            "desk's own words (--line, at most 15 words of plain "
            "language) — never raw chat text; this one carries none, "
            "and an unsummarised direction is not recorded"
        )
    return ""


#: The flag-stop event's types (issue #1693): a worker stopped
#: in its act by an execution-risk flag, and the clearance that
#: closes the stop. A flag-stop used to be a silence — the seat
#: stood frozen, no surface named it, and the schedule around
#: it died unrecorded (the census on #1693's face: five
#: specimens in a day, each found by a human asking). These
#: types make the stop a state: the stop event names the seat
#: (``worker``), the tree and the act blocked and the flag's
#: species (in ``refs``) — the notice's existence and species,
#: never its text or the flagged content, which no field of
#: the form can carry. The clearance is the stop's own closing
#: event in the same vocabulary, stating its form — a
#: re-seating, or the review's pass. Where the stop's species
#: is ``approval``, the clearance records that the owner's
#: word was given: her word is the authority the clearance
#: answers to, not a third form standing beside the other two.
FLAG_STOPPED_TYPE = "worker.flag_stopped"


FLAG_CLEARED_TYPE = "worker.flag_cleared"


#: A flag's species (issue #1693): the two kinds of stop the
#: house's flags make — a review checkpoint, clearable on the
#: standing review, and an approval stop, whose terms demand
#: the Author's word. The species is the whole of what the
#: record states about the flag; why it fired is the notice's
#: own text, and the notice's text is never carried.
FLAG_SPECIES = ("review-checkpoint", "approval")


#: A clearance's form (issue #1693): the two ways a stop
#: closes — a re-seating of the stopped seat, or the
#: review's pass on the flagged act.
FLAG_CLEARANCES = ("re-seat", "review-pass")


#: The record that the owner's word was given (issue
#: #2277): a flag-cleared event over an ``approval`` stop
#: carries it in ``refs`` under ``owner_word``, in this
#: one value. The record states that the word was given —
#: the authority the clearance answers to — and nothing
#: more: never the word's text, and never a form standing
#: beside FLAG_CLEARANCES.
OWNER_WORD_GIVEN = "given"


def flag_refusal(*, event_type: str, worker: str, refs: dict) -> str:
    """Why this flag event stands outside the form, in plain
    words, or "" where it stands inside it (issue #1693): a
    flag-stopped event names the seat stopped (``worker``),
    and in ``refs`` the tree it stood in, the act the flag
    blocked, and the flag's species, one of FLAG_SPECIES; a
    flag-cleared event names the seat and the clearance's
    form, one of FLAG_CLEARANCES, and — where the owner's
    word was given — carries that record under
    ``owner_word``, in the one value OWNER_WORD_GIVEN. No
    field of either form carries the notice's text or the
    flagged content — the record states that a flag stood
    and what kind it was, and nothing the flag was about.
    The envelope raises this refusal and the emit doors
    name it, so the form stands in one place."""
    if not worker:
        return (
            "a flag event names the seat it stands over — the "
            "worker stopped, or the worker cleared; this one "
            "names none, and a stop over no seat is not a state"
        )
    if event_type == FLAG_STOPPED_TYPE:
        species = refs.get("species")
        if species not in FLAG_SPECIES:
            return (
                "a flag-stopped event states the flag's species — "
                "one of " + ", ".join(FLAG_SPECIES) + "; this one "
                f"states {species!r}, and a stop whose kind the "
                "record does not hold is refused rather than "
                "carried under a name of its own"
            )
        if not str(refs.get("act_blocked") or "").strip():
            return (
                "a flag-stopped event names the act the flag "
                "blocked, in plain words (the read, the push, "
                "the install); this one names none, and a stop "
                "that does not say what it stopped is a silence "
                "of the kind this record exists to end"
            )
        if not str(refs.get("tree") or "").strip():
            return (
                "a flag-stopped event names the tree the seat "
                "stood in; this one names none, and a stop with "
                "no tree cannot be found again to be cleared"
            )
    elif event_type == FLAG_CLEARED_TYPE:
        clearance = refs.get("clearance")
        if clearance not in FLAG_CLEARANCES:
            return (
                "a flag-cleared event states the clearance's "
                "form — one of " + ", ".join(FLAG_CLEARANCES) +
                f"; this one states {clearance!r}, and a stop "
                "closes only on a clearance the record holds"
            )
        owner_word = refs.get("owner_word")
        if owner_word is not None and owner_word != OWNER_WORD_GIVEN:
            return (
                "a flag-cleared event records the owner's "
                "word only as given — the record states that "
                "her word was given, the authority the "
                f"clearance answers to; this one states "
                f"{owner_word!r}, and a record carrying more "
                "than the given fact is refused"
            )
    return ""
