from __future__ import annotations


STATUSES = ("PASS", "FAIL", "INFO")


EXIT_OK = 0


EXIT_FINDINGS = 1


EXIT_USAGE = 2


# The demo's tools capped stdout at ~30 lines; summaries there still reached
# hundreds of KB, so the budget here is lines AND bytes, both hard. The
# numbers rose by exactly the entries' weight twice: first by two
# entries' weight (30 to 32 lines, 8192 to 9216 bytes), when the status
# directory's claims-sweep pair (issue #837) spent the last of the about
# output's folds; then by three entries' weight (32 to 35 lines, 9216
# to 10240 bytes), when the board-organization actors (issue #841)
# spent the same folds' remainder; then by one entry's weight (35 to
# 36 lines, 10240 to 11264 bytes), when figures-check (issue #1046)
# landed with the folds standing spent; then by two entries' weight
# (36 to 38 lines, 11264 to 12288 bytes), when the Status Update
# flow's populate and generate (issue #961) landed the same way;
# then by two entries' weight (38 to 40 lines, 12288 to 14336
# bytes), when landing-receipt (issue #1041) and source-check
# (issue #1042) landed the same way on the same night, each
# paying the identical raise on its own base and the two
# composed here; then by one entry's weight (40 to 41 lines;
# the byte budget stands at 14336, the entry's bytes inside
# it), when gate-check (issue #1043) landed the same way;
# then by one entry's weight (41 to 42 lines; the byte
# budget stands at 14336, that entry's bytes inside it
# too), when status record-append (issue #1049) landed
# the same way —
# then by two entries' weight (42 to 44 lines; the byte
# budget stands at 14336, their bytes inside it too),
# when status seat-span and seat-table (issue #1480)
# landed the same way —
# then by one entry's growth's measured remainder
# (14336 to 14504 bytes; the line budget stands at
# 44), when pr-verify's entry grew by its derived
# form (issue #1812) and paid the rest of its weight
# from its own compressed help, the manual carrying
# the full account —
# then by one entry's weight (44 to 45 lines, 14504
# to 14973 bytes; the about stands at 45 lines /
# 14973 bytes as it lands), when status probe
# (issue #963) landed the same way — and by one
# byte more (14973 to 14974) on the merged tree,
# where the persona rename (issue #1224) lengthened
# the status group line by the same measure
# (the Refactorer's worklist becoming Maintenance's),
# the about standing at 45 lines / 14974 bytes as
# the composition stands —
# then by one entry's weight (45 to 46 lines, 14974
# to 15575 bytes), when status stop-check (issue
# #1953) landed the same way on the tree merged with
# status probe, the entry standing in compressed
# form and the stand_downs: word on the requesters
# line paid from that compression —
# then by one entry's weight (46 to 47 lines, 15575
# to 16381 bytes), when status pr-submit (issue
# #3035) landed the same way, the entry standing in
# compressed form (the command's own account carries
# its full text) and the about's default form paying
# its pointer from its header the same landing —
# then by two entries' weight (47 to 49 lines, 16381
# to 17096 bytes), when status issue-file and
# issue-close (GR #3059) landed the same way, the
# entries standing in compressed form (the commands'
# own accounts carry their full text) and the
# remainder coming from the budget itself, by the
# two entries' measured weight (two lines, 715 bytes
# of entry text, the about standing at 49 lines /
# 17096 bytes as they land) —
# each raise is recorded in
# the about_lines ledger in statuspacket/about.py, and the pins that copied
# the numbers moved with it, named in their comments.
DEFAULT_MAX_LINES = 49


DEFAULT_MAX_BYTES = 17096


# The whole-body commands (issue #2126): a body that IS the
# deliverable is served whole at this budget, not sliced at
# the default — a slice packet the session reads as its
# assignment (`slice expand`, with its --all), and the prove
# umbrella (`prove prove`, `prove re-gate`), whose findings
# are cured from its face. Served at the default budget, an
# over-budget umbrella arrives as head, verdict lines and
# tail, and a check's finding lines — carrying no verdict
# word for the stored render to pick — stand in the omitted
# middle, so curing the served slice only ever reveals a
# disjoint next one. The set is declared on the definitions
# themselves (``Command.whole_body``, issue #2237); both
# dispatchers (CLI and MCP) read the flag from the command
# they serve. The budget is the one the slice exemption
# always named.
WHOLE_BODY_MAX_LINES = 100_000


WHOLE_BODY_MAX_BYTES = 2_000_000


def exit_for(status: str) -> int:
    """Map a result status to its exit code."""
    if status in ("PASS", "INFO"):
        return EXIT_OK
    if status == "FAIL":
        return EXIT_FINDINGS
    raise ValueError(f"unknown status {status!r}; expected one of {STATUSES}")


def _field_value(value: object) -> str:
    text = str(value)
    if not text:
        return '""'
    if any(ch.isspace() for ch in text) or '"' in text:
        return '"' + text.replace('"', "'") + '"'
    return text


def format_result(status: str, **fields: object) -> str:
    """Build the RESULT line. Field order is the caller's keyword order."""
    exit_for(status)  # validates the status
    parts = ["RESULT", status]
    for key, value in fields.items():
        parts.append(f"{key}={_field_value(value)}")
    return " ".join(parts)
