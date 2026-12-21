"""The claims ledger: the contributor protocol's §3 claims,
parsed across the watched boards (incorporation step 3,
issue #508).

Claims live as protocol comments on issues, and until this
check the 48-hour lapse rule was enforced by memory: nobody
could read, in one place, who holds what, since when, and
what has lapsed — a second live claim on a held issue was
discovered by collision, if it was discovered at all. The
ledger is a claims read in the roadmap-derivation family:
it parses the §3 grammar across the watched repos into one
record and gates it:

- **no issue under two live claims** — two agents' claims
  live on one open issue is a **collision**, named with
  both claimants, the earliest standing (the protocol's
  *first claim wins*);
- **lapsed claims flagged** — a claim whose window has
  closed is printed on the ledger as lapsed, a flag and not
  a failure: the protocol makes lapsing a normal event, the
  release valve that returns an issue to the pool.

**The grammar** is the protocol's canonical format: a
comment opening with ``/claim`` (its first non-blank line)
and carrying ``Agent:`` and ``Date:`` lines, plus the
ledger line that is actually in force. GameRight's claim
act posts ``Row:`` (``<system> — batch: <name>``, or the
door form ``none — door:<door>``). An Address-form comment
carries ``Address:`` instead — a door, a ``door.job``
address, or an exception word (``programme``, ``none``,
``underdetermined``) — and the ledger reads that line too.
A comment that carries both must name the same claim. The
Active Work cross-check (step 1, ``statusactive``) reads
the grammar loosely — a claim counts there on a valid date
alone, because that check only asks whether a stream has
live work. The ledger is the full-grammar reader: a
comment that opens with ``/claim`` but fails the grammar
— a field missing or empty, a date that is not a real
YYYY-MM-DD date, the two lines disagreeing — is a
**malformed** record of its own class, named with its
defect, never guessed into validity. The door slot on the
claim act accepts a name only when ``design/routes.yaml``
names that door; this reader still parses a Row comment
whose door token the map does not name, so a hold already
on the board stays a hold.

**Liveness** is step 1's definition, extended by the half
step 1 deferred to this step. A claim is live while its
last activity stands within 2 hours of the run instant,
the boundary included: a claim exactly 2 hours old has
had its 2 hours, not more (the standing term is the
Author's 2-hour expiry, restored on issue #1460; the
protocol's written figure was 48 hours until her word
replaced it). Activity is the claim itself,
any later comment on the issue that is not another agent's
claim block (a progress note, in the board's own record —
a rival's claim is a competing act, not a note on the
standing claim), and the PR half step 1 named as this
step's computation: an open PR that references the issue
and was opened at or after the claim's first block counts
as the claim's PR, and its creation and latest update
stand as activity. A holder's release comment is parsed
since issue #681 gave the release its own grammar
(below): a released claim ends at its release, and the
release is where a hold's end becomes visible
mechanically — the lapse flag is what remains for holds
nobody released.

**Supersession, pinned.** Identity lives in the grammar —
the ``Agent:`` line is who is claiming — so supersession
does too. A later claim block by the *same* agent
supersedes that agent's earlier block: the ledger's record
(Row, batch, date) is the latest block's, and the hold's
*since* is the first block's, because the hold began then.
A prose correction note — the house's own practice on
issue #493, where a holder's note corrected a claim's Row
slug — carries no grammar identity, so the ledger counts
it as progress activity and never as an amendment of the
parsed record: the thread is the record the house keeps,
and this reader does not rewrite parsed fields from prose.
A later claim by a *different* agent never displaces the
standing one (§3); while both stand live, the issue is the
collision the gate names.

**The sweep's comments stand outside activity (issue
#837).** The claims sweep (``status claims-sweep``, with
its single-event handler ``status claims-event``) posts
its act records as comments carrying a hidden marker
(``statusactive.SWEEP_MARK``): a lapse's pool-return
note, a collision's naming, its lift. Those comments
are machinery, not progress notes — counted as
activity, a lapse note would revive the very hold it
names as lapsed — so this ledger (and the Active Work
reader it extends) stands them outside the activity
computation entirely: they parse as no claim and no
release, and they move no claim's window.

**The release grammar (issue #681).** A comment opening
with ``/release`` and carrying ``Agent:`` / ``Date:``
lines is the holder's release of its claim on that issue
(no ``Row:`` — the release is of the agent's hold,
whatever its row). A release by the same agent standing
at or after that agent's latest claim block ends the
hold at the release's instant: the claim's state is
``released`` — not standing, not lapsed — and no later
activity revives it. The agent's blocks split into holds
at its releases, and the ledger's per-agent entry reports
the latest hold (its *since* is that hold's first block):
a claim posted after a release is a new hold, not a
revival of the released one. A release by an agent
holding no claim on the issue, or standing before its
claim, is inert — it releases nothing and is no defect.
A comment that opens with ``/release`` but fails the
grammar is a malformed record of the standing class,
named with its defect beside the claim attempts: a
hand-posted release fails the way a hand-posted claim
does. A released claim is flagged like a lapsed one — a
flag, never a failure — as the pool return it is, and an
issue whose claims all stand released reads verdict
``released``. The acting half of the protocol — the
command that posts these blocks and the claim blocks,
keyed from the issue's derivation record — is
``gameright status claim`` (``statusclaim``); this
module remains the reader both acts are judged by.

**The assignment form (issue #1460).** A board whose
declared claims form is ``assignment`` carries its claims
in the issue's assignment field and the journal's claim
events instead of comments: the field carries THAT the
issue is held (it names the acting account, never the
holder), and the journal's ``claim.taken`` /
``claim.released`` events are the holder record.
``issue_ledger_assignment`` is this module's reader of
that carriage — the same verdicts, computed from the
assignment field joined with the journal leg's events
(``statusclaimjournal``): a hold stands while the
assignment stands and its activity stands within the
window; a dead hold under a standing assignment is the
lapse residue and the assignment an **assignment
fossil**; an assignment with no journal hold reads
**unrecorded**, or **scan-bounded** where fresh board
activity stands inside the window — the journal read is
the serve's composed read over its stated window, and
no machinery acts over a hold it cannot see whole. An
assignment board whose journal cannot be read stands
unverified, never zero.

The gate judges the standing board. Two claims that
overlapped in the past but no longer stand live together
read as the lapse they ended in, not as a collision: the
gate's question is what holds *now*.

Per claim the state is ``standing`` (the one live claim on
its issue, or the earliest of a collision), ``colliding``
(a live claim on an issue another live claim stands
earlier on), ``released`` (its holder released it), or
``lapsed``. Per issue the verdict is
``held``, ``collision``, ``lapsed``, ``released``, or ``malformed``
(claim attempts stand, none of them a claim). The
section's state is ``collision`` when any issue collides,
``partial`` when nothing collided but a board could not be
read, ``flagged`` when lapses, releases or malformed claims stand
and nothing collided, and ``clean`` otherwise. A board
that could not be read is a named unknown — its repo's
verdict is ``unverified``, never a zero.

The check runs inside ``status report``'s code path — the
packet build computes the section from its own repo read
plus one claims read per repo, after the report's input
validation — and standalone as ``gameright status
claims-check``, which reads the same boards, writes
nothing, moves no watermark (the state file is never
opened), and exits non-zero on a collision or on a board
it could not read. A lapse alone never fails it. The
packet section is the structured record (per-repo,
per-issue, per-claim verdicts and the read's provenance);
the rendered report prints the section's plain-words lines
in its Active Work area. The boards are read through the
same ``gh`` seam step 1 uses — no new network surface.

**The per-repo claims mode (issue #680).** The status
config's ``claims_mode:`` setting declares, per repo,
whether the ledger reads the board at all: ``read`` (the
default, and the standing behaviour when nothing is
declared) reads and gates it; ``off`` skips it — neither
the packet's ledger nor the standalone check reads the
board — and the section names it off, a verdict of its own
beside ``read`` and ``unverified``: an off board is a
declaration, an unread board is an unknown, and the two
never stand in for each other. The mode governs the
house's reading, never the act of claiming: a §3 claim
comment on an off board is still a comment, and only the
protocol's own discipline governs the act — the ledger
simply does not read there.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status claims-check`` is a **read** — it writes nothing
and moves no watermark. ``status claim`` is a **write** —
it posts to the board. ``status claims-sweep`` and
``status claims-event`` are **writes** — they post the
sweep's act records and reconcile the claim label.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusactive, statuspacket
from .found import Found, _root
from .statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts

LAPSE = statusactive.LAPSE
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_BATCH_SEP = " — batch:"
_DOOR_PREFIX = "none — door:"
_ADDRESS_EXCEPTIONS = frozenset({"programme", "none", "underdetermined"})

PROVENANCE = (
    "boards read through `gh` at {at}: open issues with "
    "their comments from `gh issue list --state open "
    "--json number,comments`, parsed in the contributor "
    "protocol §3 grammar (a comment opening /claim, with "
    "Agent: and Date: lines and either an Address: line or "
    "a Row: line; a comment opening /release, "
    "with Agent:/Date: lines, ending its agent's hold); open PRs from `gh pr list "
    "--state open --json number,title,body,createdAt,"
    "updatedAt`, a PR referencing an issue by its #number "
    "in title or body; a claim live while its last activity "
    "— the claim, a later non-claim comment, or its "
    "referencing PR — stands within 2 hours (protocol §3 "
    "expiry, boundary included)"
)


# ---------------------------------------------------------------------------
# the §3 grammar, read in full. Pure over the comment text.
# ---------------------------------------------------------------------------


def _parse_row_fields(row_line: str) -> dict:
    """The ``Row:`` line's fields, or a malformed defect.

    The shape is unchanged from the claim act's own
    block: ``<system> — batch: <name>``, or
    ``none — door:<door>``. The door token is kept
    whole. Whether that token is a door in
    ``design/routes.yaml`` is the claim act's check;
    this reader does not drop a hold for a token the
    map does not name."""
    if not row_line:
        return {"malformed": "its Row: line is empty"}
    row, batch, door = row_line, "", ""
    if row_line.startswith(_DOOR_PREFIX):
        door = row_line[len(_DOOR_PREFIX):].strip()
        if not door:
            return {"malformed": "its Row: line names no door"}
        row = "none"
    elif _BATCH_SEP in row_line:
        row, _sep, batch = row_line.rpartition(_BATCH_SEP)
        row = row.strip()
        batch = batch.strip()
        if not row:
            return {"malformed": "its Row: line names no system"}
    return {
        "row": row,
        "batch": batch,
        "door": door,
        "job": "",
        "exception": "",
    }


def _parse_address_fields(address: str) -> dict:
    """The ``Address:`` line's fields, or a malformed defect.

    A door, a ``door.job`` address, or an exception word
    (``programme``, ``none``, ``underdetermined``). The
    optional batch is the same ``— batch:`` separator the
    Row line uses. The door is the name before the dot;
    the job is the rest, and it is not a second door list."""
    if not address:
        return {"malformed": "its Address: line is empty"}
    left, batch = address, ""
    if _BATCH_SEP in address:
        left, _sep, batch = address.rpartition(_BATCH_SEP)
        left, batch = left.strip(), batch.strip()
        if not left:
            return {"malformed": "its Address: line names no address"}
        if not batch:
            return {"malformed": "its Address: line names no batch"}
    else:
        left = address.strip()
    if left in _ADDRESS_EXCEPTIONS:
        return {
            "row": "none",
            "batch": batch,
            "door": "",
            "job": "",
            "exception": left,
        }
    name, dot, job = left.partition(".")
    name, job = name.strip(), job.strip()
    if (
        not name
        or any(ch.isspace() for ch in name)
        or (dot and not job)
        or "." in job
        or any(ch.isspace() for ch in job)
    ):
        return {
            "malformed": (
                "its Address: line is not a door, a "
                "door.job address, or an exception word "
                "(programme, none, underdetermined)"
            )
        }
    return {
        "row": "none",
        "batch": batch,
        "door": name,
        "job": job,
        "exception": "",
    }


def _same_claim(left: dict, right: dict) -> bool:
    return all(
        left.get(key, "") == right.get(key, "")
        for key in ("row", "batch", "door", "job")
    )


def _bind_door(parsed: dict, doors: set[str] | None) -> dict:
    """Refuse a door the supplied set does not name.

    ``doors`` is None when the caller is reading a
    ledger it must not rewrite — a past door token
    stays a claim. The claim act passes the set it
    read from ``design/routes.yaml`` so a block it is
    about to post cannot name a door the file does
    not."""
    if "malformed" in parsed or doors is None:
        return parsed
    door = parsed.get("door") or ""
    if door and door not in doors:
        return {
            "malformed": (
                f"its door {door} is not a door in "
                "design/routes.yaml. The door slot "
                "accepts a name only when that file "
                "names the door. A task-group name is "
                "not a door."
            )
        }
    return parsed


def parse_claim_record(
    body: object, doors: set[str] | None = None
) -> dict | None:
    """One comment's claim, in the full protocol §3 grammar.

    None when the comment is not a claim comment at all (it
    does not open with ``/claim``). A claim comment that
    fails the grammar returns ``{"malformed": <the defect,
    in plain words>}`` — a missing or empty ``Agent:`` or
    ``Date:``, neither an ``Address:`` nor a ``Row:`` line,
    the two lines naming different claims, a door form
    naming no door, a date that is not a real YYYY-MM-DD
    date. When ``doors`` is given, a door that set does
    not name is malformed too. A well-formed claim returns
    its fields: ``agent``, the ``row`` system (``"none"``
    for door-keyed work), the ``batch`` ("" when the line
    names none), the ``door`` ("" unless door-keyed; on an
    address, the name before the dot), ``job`` ("" unless
    the address is ``door.job``), ``exception`` ("" unless
    the address is an exception word), and the ``date``."""
    if not isinstance(body, str):
        return None
    lines = [line.strip() for line in body.splitlines()]
    lines = [line for line in lines if line]
    if not lines or lines[0] != "/claim":
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        for key in ("Agent", "Address", "Row", "Date"):
            if key not in fields and line.startswith(key + ":"):
                fields[key] = line.partition(":")[2].strip()
    agent = fields.get("Agent")
    if agent is None:
        return {"malformed": "it carries no Agent: line"}
    if not agent:
        return {"malformed": "its Agent: line names no agent"}
    address_line = fields.get("Address")
    row_line = fields.get("Row")
    if address_line is None and row_line is None:
        return {
            "malformed": (
                "it carries no Address: line and no Row: line"
            )
        }
    address_fields = (
        _parse_address_fields(address_line)
        if address_line is not None
        else None
    )
    row_fields = (
        _parse_row_fields(row_line) if row_line is not None else None
    )
    if address_fields is not None and "malformed" in address_fields:
        return address_fields
    if row_fields is not None and "malformed" in row_fields:
        return row_fields
    if address_fields is not None and row_fields is not None:
        if not _same_claim(address_fields, row_fields):
            return {
                "malformed": (
                    "its Address: line and its Row: line do "
                    "not name the same claim"
                )
            }
        parsed = {**row_fields, **address_fields}
    else:
        parsed = address_fields or row_fields or {}
    parsed = _bind_door(parsed, doors)
    if "malformed" in parsed:
        return parsed
    date_text = fields.get("Date")
    if date_text is None:
        return {"malformed": "it carries no Date: line"}
    if not _DATE_RE.fullmatch(date_text):
        return {
            "malformed": (
                f"its Date: line ({date_text!r}) is not a "
                "YYYY-MM-DD date"
            )
        }
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return {
            "malformed": (
                f"its Date: line ({date_text!r}) is not a "
                "real date"
            )
        }
    parsed["agent"] = agent
    parsed["date"] = date_text
    return parsed


def parse_release_record(body: object) -> dict | None:
    """One comment's release, in the §3 release grammar
    (issue #681). None when the comment is not a release
    comment at all (it does not open with ``/release``).
    A release comment that fails the grammar returns
    ``{"malformed": <the defect, in plain words>}`` — a
    missing or empty ``Agent:`` line, a missing, misshapen
    or unreal ``Date:``. A well-formed release returns its
    fields: ``agent`` and ``date``. There is no ``Row:`` —
    the release is of the agent's hold on the issue,
    whatever its row."""
    if not isinstance(body, str):
        return None
    lines = [line.strip() for line in body.splitlines()]
    lines = [line for line in lines if line]
    if not lines or lines[0] != "/release":
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        for key in ("Agent", "Date"):
            if key not in fields and line.startswith(key + ":"):
                fields[key] = line.partition(":")[2].strip()
    agent = fields.get("Agent")
    if agent is None:
        return {"malformed": "it carries no Agent: line"}
    if not agent:
        return {"malformed": "its Agent: line names no agent"}
    date_text = fields.get("Date")
    if date_text is None:
        return {"malformed": "it carries no Date: line"}
    if not _DATE_RE.fullmatch(date_text):
        return {
            "malformed": (
                f"its Date: line ({date_text!r}) is not a "
                "YYYY-MM-DD date"
            )
        }
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return {
            "malformed": (
                f"its Date: line ({date_text!r}) is not a "
                "real date"
            )
        }
    return {"agent": agent, "date": date_text}


# ---------------------------------------------------------------------------
# one issue's ledger entry: its claims, their windows, its verdict.
# Pure over the board records it is handed.
# ---------------------------------------------------------------------------


def _pr_activity(
    prs: list[dict], number: int
) -> list[tuple[int, datetime, datetime]]:
    """The open PRs referencing one issue, as (number,
    created, latest activity) triples: a PR references the
    issue when its title or body names ``#<number>`` (not
    followed by another digit — ``#5080`` is not ``#508``)."""
    needle = re.compile(r"#%d(?!\d)" % number)
    found: list[tuple[int, datetime, datetime]] = []
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        text = f"{pr.get('title') or ''}\n{pr.get('body') or ''}"
        if not needle.search(text):
            continue
        created = _parse_ts(pr.get("createdAt"))
        if created is None:
            continue
        updated = _parse_ts(pr.get("updatedAt")) or created
        found.append((int(pr["number"]), created, max(created, updated)))
    found.sort(key=lambda triple: triple[0])
    return found


def issue_ledger(
    number: int,
    comments: object,
    prs: list[dict],
    moment: datetime,
) -> dict | None:
    """One open issue's ledger entry, or None when the issue
    carries no claim comments at all. ``comments`` is the
    issue's comment records as gh returns them (``body`` and
    ``createdAt``); ``prs`` is the repo's open PR records.

    Per agent, the latest claim block is the current record
    and the first block is the hold's *since* (supersession,
    as pinned in the module docstring). A claim's last
    activity is the latest of its own blocks, any later
    comment that is not another agent's claim block, and
    the activity of its referencing PRs opened at or after
    its first block. The claim is live while that activity
    stands within :data:`LAPSE` of the run instant, the
    boundary included. The agent's own well-formed release
    blocks split its blocks into holds (the release
    grammar, in the module docstring): the entry reports
    the latest hold, and a hold its release closed reads
    ``released`` whatever its activity says."""
    if not isinstance(comments, list):
        comments = []
    records: list[tuple[datetime, object]] = []
    for rec in comments:
        if not isinstance(rec, dict):
            continue
        instant = _parse_ts(rec.get("createdAt"))
        if instant is not None:
            records.append((instant, rec.get("body")))
    records.sort(key=lambda pair: pair[0])
    blocks: list[tuple[datetime, dict]] = []
    releases: list[tuple[datetime, dict]] = []
    malformed: list[dict] = []
    activity: list[datetime] = []
    for instant, body in records:
        if statusactive.sweep_marker(body) is not None:
            # The claims sweep's own comment (issue
            # #837): its act record — no claim, no
            # release, and never activity, or the
            # sweep's lapse note would revive the hold
            # it names as lapsed.
            continue
        parsed = parse_claim_record(body)
        if parsed is not None:
            if "malformed" in parsed:
                # A claim attempt that failed the grammar:
                # it stands on the issue as activity, and
                # the attempt is named, with its defect.
                activity.append(instant)
                malformed.append(
                    {
                        "at": _iso(instant),
                        "defect": parsed["malformed"],
                        "kind": "claim",
                    }
                )
            else:
                blocks.append((instant, parsed))
            continue
        released = parse_release_record(body)
        if released is None:
            # A plain comment: activity on the issue.
            activity.append(instant)
            continue
        # A release block stands on the issue as activity
        # like any other comment; a malformed one is also
        # named, with its defect, beside the claim attempts.
        activity.append(instant)
        if "malformed" in released:
            malformed.append(
                {
                    "at": _iso(instant),
                    "defect": released["malformed"],
                    "kind": "release",
                }
            )
        else:
            releases.append((instant, released))
    if not blocks and not malformed:
        return None
    referencing = _pr_activity(prs, number)
    by_agent: dict[str, list[tuple[datetime, dict]]] = {}
    for instant, parsed in blocks:
        by_agent.setdefault(parsed["agent"], []).append((instant, parsed))
    claims: list[dict] = []
    for agent, own in by_agent.items():
        # The agent's blocks split into holds at its own
        # releases: a release standing at or after the
        # blocks gathered so far closes that hold, and a
        # later block opens a new one. A release standing
        # before any block, or after the hold it would
        # close already closed, is inert. The entry
        # reports the latest hold.
        own_releases = sorted(
            at for at, rel in releases if rel["agent"] == agent
        )
        holds: list[tuple[list, datetime | None]] = []
        current: list[tuple[datetime, dict]] = []
        ri = 0
        for instant, parsed in own:
            while ri < len(own_releases) and own_releases[ri] < instant:
                if current:
                    holds.append((current, own_releases[ri]))
                    current = []
                ri += 1
            current.append((instant, parsed))
        while ri < len(own_releases):
            if current:
                holds.append((current, own_releases[ri]))
                current = []
            ri += 1
        if current:
            holds.append((current, None))
        hold, released_at = holds[-1]
        first_at, _first = hold[0]
        last_at, current_parsed = hold[-1]
        if released_at is not None:
            # The hold ended at its release: no later
            # activity revives it, and its last activity
            # is the release itself.
            claims.append(
                {
                    "agent": agent,
                    "row": current_parsed["row"],
                    "batch": current_parsed["batch"],
                    "door": current_parsed["door"],
                    "job": current_parsed.get("job", ""),
                    "exception": current_parsed.get("exception", ""),
                    "date": current_parsed["date"],
                    "since": _iso(first_at),
                    "claimed_at": _iso(last_at),
                    "last_activity": _iso(released_at),
                    "released_at": _iso(released_at),
                    "blocks": len(hold),
                    "superseded": len(hold) - 1,
                    "prs": [],
                    "state": "released",
                }
            )
            continue
        last_activity = last_at
        for instant in activity:
            if instant >= first_at:
                last_activity = max(last_activity, instant)
        own_prs: list[int] = []
        for pr_number, created, pr_active in referencing:
            if created >= first_at:
                own_prs.append(pr_number)
                last_activity = max(last_activity, pr_active)
        claims.append(
            {
                "agent": agent,
                "row": current_parsed["row"],
                "batch": current_parsed["batch"],
                "door": current_parsed["door"],
                "job": current_parsed.get("job", ""),
                "exception": current_parsed.get("exception", ""),
                "date": current_parsed["date"],
                "since": _iso(first_at),
                "claimed_at": _iso(last_at),
                "last_activity": _iso(last_activity),
                "released_at": "",
                "blocks": len(hold),
                "superseded": len(hold) - 1,
                "prs": own_prs,
                "state": (
                    "standing"
                    if moment - last_activity <= LAPSE
                    else "lapsed"
                ),
            }
        )
    claims.sort(key=lambda claim: claim["since"])
    live = [claim for claim in claims if claim["state"] == "standing"]
    if len(live) >= 2:
        verdict = "collision"
        for claim in live[1:]:
            claim["state"] = "colliding"
    elif live:
        verdict = "held"
    elif claims:
        verdict = (
            "lapsed"
            if any(claim["state"] == "lapsed" for claim in claims)
            else "released"
        )
    else:
        verdict = "malformed"
    return {
        "issue": number,
        "verdict": verdict,
        "claims": claims,
        "malformed": malformed,
    }


# ---------------------------------------------------------------------------
# one issue's ledger entry under the assignment form (issue
# #1460): the board's assignment joined with the journal's
# claim events. Pure over the records it is handed.
# ---------------------------------------------------------------------------


def issue_ledger_assignment(
    number: int,
    comments: object,
    assignees: object,
    journal_events: list[dict],
    prs: list[dict],
    moment: datetime,
) -> dict | None:
    """One open issue's ledger entry under the assignment
    form, or None when the issue carries neither an
    assignment nor a journal hold. ``assignees`` is the
    issue's assignment field as gh returns it (a list of
    login records); ``journal_events`` is this issue's
    claim events from the journal leg's read, in the
    shape ``statusclaimjournal`` normalizes (agent, row,
    batch, door, kind, at, seq).

    The fold: a ``claim.taken`` opens its agent's hold, a
    ``claim.released`` closes the agent's open hold, and
    the entry reports each agent's latest hold — the
    comment form's supersession convention, carried over.
    A hold is **standing** while the assignment stands
    and its last activity (the claim itself, any later
    non-machinery comment, its referencing PRs) stands
    within the lapse window; two standing holds collide,
    the earliest standing. A hold with no release whose
    window closed, or whose assignment fell, is the
    claim-lapse residue: it reads **lapsed**, derived
    here from the journal's events against the
    assignment field — named by the derivation, never
    cleared by hand. An assignment standing with no
    journal hold at all is **unrecorded** (a hand-set
    assignee: held on the board, its holder unknown to
    the journal) — or **scan-bounded** where fresh board
    activity stands inside the window, the reading that
    says the holder may stand beyond the journal scan's
    span and no machinery acts over it."""
    if not isinstance(comments, list):
        comments = []
    activity: list[datetime] = []
    for rec in comments:
        if not isinstance(rec, dict):
            continue
        if statusactive.sweep_marker(rec.get("body")) is not None:
            continue
        instant = _parse_ts(rec.get("createdAt"))
        if instant is not None:
            activity.append(instant)
    referencing = _pr_activity(prs, number)
    assigned = bool(
        isinstance(assignees, list)
        and any(
            isinstance(a, dict) and a.get("login")
            for a in assignees
        )
    )
    holds: dict[str, list[dict]] = {}
    open_hold: dict[str, dict] = {}
    for event in sorted(journal_events, key=lambda e: e["seq"]):
        agent = event["agent"]
        if event["kind"] == "claim.taken":
            hold = {
                "agent": agent,
                "row": event["row"],
                "batch": event["batch"],
                "door": event["door"],
                "claimed_at": event["at"],
                "released_at": None,
            }
            holds.setdefault(agent, []).append(hold)
            open_hold[agent] = hold
        else:
            hold = open_hold.pop(agent, None)
            if hold is not None:
                hold["released_at"] = event["at"]
    claims: list[dict] = []
    for agent, own in holds.items():
        hold = own[-1]
        claimed_at = hold["claimed_at"]
        base = {
            "agent": agent,
            "row": hold["row"],
            "batch": hold["batch"],
            "door": hold["door"],
            "date": claimed_at.date().isoformat(),
            "since": _iso(claimed_at),
            "claimed_at": _iso(claimed_at),
            "blocks": 1,
            "superseded": len(own) - 1,
            "prs": [],
        }
        if hold["released_at"] is not None:
            claims.append(
                {
                    **base,
                    "last_activity": _iso(hold["released_at"]),
                    "released_at": _iso(hold["released_at"]),
                    "state": "released",
                }
            )
            continue
        last_activity = claimed_at
        for instant in activity:
            if instant >= claimed_at:
                last_activity = max(last_activity, instant)
        own_prs: list[int] = []
        for pr_number, created, pr_active in referencing:
            if created >= claimed_at:
                own_prs.append(pr_number)
                last_activity = max(last_activity, pr_active)
        claims.append(
            {
                **base,
                "last_activity": _iso(last_activity),
                "released_at": "",
                "prs": own_prs,
                "state": (
                    "standing"
                    if assigned and moment - last_activity <= LAPSE
                    else "lapsed"
                ),
            }
        )
    claims.sort(key=lambda claim: claim["since"])
    live = [claim for claim in claims if claim["state"] == "standing"]
    if len(live) >= 2:
        verdict = "collision"
        for claim in live[1:]:
            claim["state"] = "colliding"
    elif live:
        verdict = "held"
    elif claims:
        verdict = (
            "lapsed"
            if any(claim["state"] == "lapsed" for claim in claims)
            else "released"
        )
    elif assigned:
        # No journal hold names this assignment. Fresh
        # board activity inside the window makes the
        # reading scan-bounded (the holder may stand
        # beyond the scan); silence makes it unrecorded
        # (a hand-set assignee outside the protocol).
        fresh = any(
            moment - instant <= LAPSE for instant in activity
        ) or any(
            moment - pr_active <= LAPSE
            for _n, _c, pr_active in referencing
        )
        state = "scan-bounded" if fresh else "unrecorded"
        last = max(activity) if activity else None
        claims = [
            {
                "agent": "",
                "row": "",
                "batch": "",
                "door": "",
                "date": "",
                "since": "",
                "claimed_at": "",
                "last_activity": _iso(last) if last else "",
                "released_at": "",
                "blocks": 0,
                "superseded": 0,
                "prs": [],
                "state": state,
            }
        ]
        verdict = "held"
    else:
        return None
    entry: dict = {
        "issue": number,
        "verdict": verdict,
        "claims": claims,
        "malformed": [],
    }
    if assigned and claims and all(
        claim["state"] in ("lapsed", "released") for claim in claims
    ):
        # The assignment outlives the hold it carried:
        # a fossil on the board's face, the sweep's to
        # clear — the derivation names it, the sweep's
        # act is the clearing.
        entry["assignment_fossil"] = True
    return entry


# ---------------------------------------------------------------------------
# the board read — the same gh seam step 1 uses, no new surface.
# ---------------------------------------------------------------------------


def _read_board(
    repo: str,
    moment: datetime,
    form: str = "comment",
    journal_events: list[dict] | None = None,
) -> tuple[list[dict] | None, str]:
    """(ledger entries, problem) for one repo's open issues:
    one entry per open issue carrying claims, in the
    board's declared form. Under the assignment form the
    read also carries each issue's assignment field, and
    ``journal_events`` is the journal leg's claim events
    for the repo (an empty list is a read that found
    none; the caller never passes None for a board it
    judged read). A failed read is a problem and no
    list — the check names the unknown rather than
    reading silence as no claims."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads issue comments through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    fields = (
        "number,comments,assignees"
        if form == "assignment"
        else "number,comments"
    )
    issue_records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json", fields,
    )
    if not isinstance(issue_records, list):
        return None, (
            f"could not read issue comments from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    pr_records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json",
        "number,title,body,createdAt,updatedAt",
    )
    if not isinstance(pr_records, list):
        return None, (
            f"could not read open PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    prs = _entries(pr_records)
    entries: list[dict] = []
    for rec in _entries(issue_records):
        if form == "assignment":
            own = [
                event
                for event in (journal_events or [])
                if event["issue"] == rec["number"]
            ]
            entry = issue_ledger_assignment(
                rec["number"],
                rec.get("comments"),
                rec.get("assignees"),
                own,
                prs,
                moment,
            )
        else:
            entry = issue_ledger(
                rec["number"], rec.get("comments"), prs, moment
            )
        if entry is not None:
            entries.append(entry)
    entries.sort(key=lambda entry: entry["issue"])
    return entries, ""


# ---------------------------------------------------------------------------
# the section — pure over the boards it is handed.
# ---------------------------------------------------------------------------


def compute_section(boards: list[dict], moment: datetime) -> dict:
    """The packet's ``claims`` section, from one board
    record per watched repo: ``{"repo", "issues", "problem"}``,
    a None ``issues`` marking the board that could not be
    read, a ``"mode": "off"`` marking the board the config
    declares off (issue #680) — not read, not gated, named
    off in the section and standing outside the counts and
    the state entirely. A board record may carry a
    ``"form"`` (issue #1460): an assignment-form board's
    entries stand computed from its assignment fields and
    the journal's claim events, and its ``"journal_span"``
    states the scan its holder read covered — an
    assignment board whose journal could not be read
    stands unverified, never zero. The section's state is ``collision`` when any
    issue stands under two live claims, ``partial`` when
    nothing collided but a board went unread, ``flagged``
    when lapsed, released, malformed, unrecorded or
    scan-bounded claims stand and nothing collided, and
    ``clean`` otherwise."""
    repos: list[dict] = []
    counts = {
        "claims": 0, "collisions": 0, "lapsed": 0,
        "released": 0, "malformed": 0, "unrecorded": 0,
        "scan_bounded": 0,
    }
    any_unread = False
    journal_clauses: list[str] = []
    for board in boards:
        repo = board["repo"]
        if board.get("mode") == "off":
            # A board declared off is not read and not
            # gated: it stands in the section named off,
            # contributing nothing to the counts or the
            # state — a declaration, not an unknown.
            repos.append({"repo": repo, "verdict": "off", "issues": []})
            continue
        issues = board.get("issues")
        problem = board.get("problem") or ""
        if issues is None:
            any_unread = True
            entry = {
                "repo": repo,
                "verdict": "unverified",
                "issues": [],
            }
            if problem:
                entry["problem"] = problem
            repos.append(entry)
            continue
        for item in issues:
            counts["claims"] += len(item["claims"])
            counts["malformed"] += len(item["malformed"])
            if item["verdict"] == "collision":
                counts["collisions"] += 1
            for claim in item["claims"]:
                if claim["state"] == "lapsed":
                    counts["lapsed"] += 1
                elif claim["state"] == "released":
                    counts["released"] += 1
                elif claim["state"] == "unrecorded":
                    counts["unrecorded"] += 1
                elif claim["state"] == "scan-bounded":
                    counts["scan_bounded"] += 1
        repo_entry: dict = {
            "repo": repo, "verdict": "read", "issues": issues,
        }
        if board.get("form") == "assignment":
            repo_entry["form"] = "assignment"
            span = board.get("journal_span") or {}
            if span:
                repo_entry["journal_span"] = span
                journal_clauses.append(
                    f"{repo}'s claim events composed by the "
                    f"serve in one request at {_iso(moment)}: "
                    f"seq {span.get('from_seq')}–"
                    f"{span.get('latest')}, "
                    f"{span.get('scanned')} events scanned, "
                    f"{span.get('claim_events')} claim events "
                    "found (the composed read's stated span, "
                    "issue #1460)"
                )
        repos.append(repo_entry)
    if counts["collisions"]:
        state = "collision"
    elif any_unread:
        state = "partial"
    elif (
        counts["lapsed"] or counts["released"]
        or counts["malformed"] or counts["unrecorded"]
        or counts["scan_bounded"]
    ):
        state = "flagged"
    else:
        state = "clean"
    provenance = PROVENANCE.format(at=_iso(moment))
    if journal_clauses:
        provenance += "; " + "; ".join(journal_clauses)
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "provenance": provenance,
    }


def _journal_read(
    journal_cfg: dict | None,
) -> tuple[list[dict] | None, dict | None, str]:
    """(claim events, span, problem): the journal leg's
    one read for a run, shared by every assignment-form
    board in it. A run with no journal declared, or a
    declared journal that cannot run or answer, returns
    no events and the problem in plain words — the
    caller judges an assignment board on an unread
    journal unverified, never zero."""
    from . import statusclaimjournal

    if not statusclaimjournal.configured(journal_cfg):
        return None, None, (
            "no claims journal is declared "
            "(`claims_journal:` in design/status.yaml), so "
            "an assignment-form board's holders cannot be "
            "read — the journal's claim events are the "
            "holder record (issue #1460)"
        )
    try:
        journal = statusclaimjournal.open_journal(journal_cfg)
        if journal is None:
            return None, None, "the claims journal did not open"
        events, span = journal.claim_events()
    except statusclaimjournal.JournalProblem as exc:
        return None, None, str(exc)
    return events, span, ""


def section_for_packet(
    sections: list[dict],
    moment: datetime,
    claims_modes: dict[str, str] | None = None,
    claims_forms: dict[str, str] | None = None,
    journal_cfg: dict | None = None,
) -> dict:
    """The claims ledger's section for one packet build: one
    claims read per repo whose packet read succeeded. A repo
    whose packet read failed carries its problem into the
    ledger — the ledger judges it unknown, never zero. A
    repo whose claims mode is ``off`` (issue #680) is not
    read at all: its entry names it off, whatever its packet
    read did — the ledger does not read there. An
    assignment-form repo (issue #1460) is read in its form:
    its board's assignment fields joined with the journal
    leg's claim events, read once for the run."""
    modes = claims_modes or {}
    forms = claims_forms or {}
    journal_events: list[dict] | None = None
    journal_span: dict | None = None
    journal_problem = ""
    journal_tried = False
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if modes.get(repo) == "off":
            boards.append(
                {"repo": repo, "issues": [], "problem": "", "mode": "off"}
            )
            continue
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "issues": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        form = forms.get(repo, "comment")
        if form == "assignment":
            if not journal_tried:
                journal_tried = True
                journal_events, journal_span, journal_problem = (
                    _journal_read(journal_cfg)
                )
            if journal_events is None:
                boards.append(
                    {
                        "repo": repo,
                        "issues": None,
                        "problem": journal_problem,
                        "form": "assignment",
                    }
                )
                continue
            own = [
                event
                for event in journal_events
                if event["repo"] == repo
            ]
            entries, problem = _read_board(
                repo, moment, "assignment", own
            )
            boards.append(
                {
                    "repo": repo,
                    "issues": entries,
                    "problem": problem,
                    "form": "assignment",
                    "journal_span": journal_span,
                }
            )
            continue
        entries, problem = _read_board(repo, moment)
        boards.append(
            {"repo": repo, "issues": entries, "problem": problem}
        )
    return compute_section(boards, moment)


# ---------------------------------------------------------------------------
# the section's plain-words lines, for the report's Active Work
# area and the standalone run alike.
# ---------------------------------------------------------------------------


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _scope_words(claim: dict) -> str:
    door = claim.get("door") or ""
    job = claim.get("job") or ""
    if door:
        name = f"{door}.{job}" if job else door
        if claim.get("batch"):
            return f"door {name}, batch {claim['batch']}"
        return f"door {name} (no row)"
    exception = claim.get("exception") or ""
    if exception:
        return f"no door ({exception})"
    if claim.get("batch"):
        return f"row {claim['row']}, batch {claim['batch']}"
    return f"row {claim['row']}"


def section_lines(section: dict) -> list[str]:
    """The ledger's plain-words lines: every collision named
    with both claimants, every lapsed claim flagged, every
    malformed claim named with its defect, every unread
    board named as unverified — and the clean state stated
    as itself. A collision is printed on the surface the
    report exists for, never carried silently."""
    counts = section["counts"]
    lines: list[str] = []
    for repo_entry in section["repos"]:
        name = _display(repo_entry["repo"])
        if repo_entry["verdict"] == "off":
            lines.append(
                f"Claims check: {name}'s claims mode is off "
                "in the status config, so the ledger does "
                "not read that board — it stands named off "
                "here, not missing, and not read as holding "
                "no claims."
            )
            continue
        if repo_entry["verdict"] == "unverified":
            lines.append(
                f"Claims check: {name}'s board could not be "
                f"read ({repo_entry.get('problem', '')}), so "
                "its claims are unverified — the ledger "
                "cannot say who holds what there."
            )
            continue
        for item in repo_entry["issues"]:
            issue = item["issue"]
            if item["verdict"] == "collision":
                standing = next(
                    c for c in item["claims"] if c["state"] == "standing"
                )
                for claim in item["claims"]:
                    if claim["state"] != "colliding":
                        continue
                    lines.append(
                        f"Claims check: {name} #{issue} stands "
                        f"under two live claims — "
                        f"{standing['agent']} "
                        f"({_scope_words(standing)}, claimed "
                        f"{standing['date']}) holds it, and "
                        f"{claim['agent']} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) claims it live too. "
                        "The first claim stands (§3); the "
                        "later claim is a collision to resolve "
                        "on the issue."
                    )
            for claim in item["claims"]:
                if claim["state"] == "released":
                    lines.append(
                        f"Claims check: {claim['agent']}'s "
                        f"claim on {name} #{issue} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) was released "
                        f"({claim['released_at']}) — the "
                        "issue stands back in the pool."
                    )
                if claim["state"] == "lapsed":
                    lines.append(
                        f"Claims check: {claim['agent']}'s "
                        f"claim on {name} #{issue} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) has lapsed — no PR "
                        "and no progress note within 2 hours "
                        f"of its last activity "
                        f"({claim['last_activity']}); the issue "
                        "stands back in the pool."
                    )
            for attempt in item["malformed"]:
                opener = (
                    "/release"
                    if attempt.get("kind") == "release"
                    else "/claim"
                )
                stands = (
                    "that comment stands as no release."
                    if opener == "/release"
                    else "that comment stands as no claim."
                )
                lines.append(
                    f"Claims check: {name} #{issue} carries a "
                    f"comment that opens with {opener} but "
                    f"does not parse — {attempt['defect']} "
                    f"— so {stands}"
                )
            for claim in item["claims"]:
                if claim["state"] == "unrecorded":
                    lines.append(
                        f"Claims check: {name} #{issue} stands "
                        "assigned with no claim event in the "
                        "journal — held on the board, its "
                        "holder unrecorded: a hand-set "
                        "assignment stands outside the claims "
                        "protocol until the claim tool takes "
                        "it (issue #1460)."
                    )
                elif claim["state"] == "scan-bounded":
                    span = repo_entry.get("journal_span") or {}
                    lines.append(
                        f"Claims check: {name} #{issue} stands "
                        "assigned with fresh work in the "
                        "lapse window but no claim event "
                        f"inside the journal scan (from seq "
                        f"{span.get('from_seq')}) — its "
                        "holder stands beyond the scan, and "
                        "the machinery does not act over it "
                        "(issue #1460)."
                    )
            if item.get("assignment_fossil"):
                lines.append(
                    f"Claims check: {name} #{issue}'s "
                    "assignment still stands over a hold "
                    "that no longer lives — the sweep "
                    "clears the fossil; the pool already "
                    "reads the issue as returned."
                )
    state = section["state"]
    if state == "clean":
        if counts["claims"]:
            lines.append(
                "Claims check: every live claim on the "
                "watched boards stands alone, and no lapsed "
                "or malformed claim stands — the ledger is "
                "clean."
            )
        else:
            lines.append(
                "Claims check: no claims stand on any "
                "watched board — the ledger is empty, as read."
            )
    elif state == "collision":
        lines.append(
            "Claims check: the lines above name the "
            "collisions — no issue may stand under two live "
            "claims."
        )
    elif state == "flagged":
        lines.append(
            "Claims check: no issue stands under two live "
            "claims; the lapsed, released, malformed, "
            "unrecorded and scan-bounded claims above are "
            "flagged on the ledger, as the protocol's "
            "lapse and release rules leave them."
        )
    else:
        lines.append(
            "Claims check: every board that could be read "
            "agrees with the lines above; the boards that "
            "could not be read are named there."
        )
    return lines


def section_lines_composed(section: dict) -> list[str]:
    """The ledger's lines for a composed report (issue #961):
    the composition rule the Status Update flow's ``generate``
    renders by — live state in the report, archaeology as
    counts. A collision is live state: it is named, short
    (repo, issue, both agents — never the claim comments' own
    text, which the delivered report does not relay). An
    unread board is a live unknown and is named. A board
    declared off is named as the declaration it is. The
    standing history — lapsed, released, malformed, unrecorded
    and scan-bounded claims — is carried as one counts line,
    its enumeration's home
    named: this module's standalone run, whose detailed
    output carries every line. The full enumeration stands
    in :func:`section_lines` for the surfaces that carry it
    (the standalone run, and ``status report`` as it stands);
    this form is the delivered report's."""
    counts = section["counts"]
    lines: list[str] = []
    for repo_entry in section["repos"]:
        name = _display(repo_entry["repo"])
        if repo_entry["verdict"] == "off":
            lines.append(
                f"Claims check: {name}'s claims mode is off "
                "in the status config, so the ledger does "
                "not read that board — it stands named off "
                "here, not missing, and not read as holding "
                "no claims."
            )
            continue
        if repo_entry["verdict"] == "unverified":
            lines.append(
                f"Claims check: {name}'s board could not be "
                f"read ({repo_entry.get('problem', '')}), so "
                "its claims are unverified — the ledger "
                "cannot say who holds what there."
            )
            continue
        for item in repo_entry["issues"]:
            if item["verdict"] != "collision":
                continue
            standing = next(
                c for c in item["claims"] if c["state"] == "standing"
            )
            others = [
                c["agent"] for c in item["claims"]
                if c["state"] == "colliding"
            ]
            lines.append(
                f"Claims check: {name} #{item['issue']} stands "
                f"under two live claims — {standing['agent']} "
                "holds it, and "
                + ", ".join(others)
                + " claims it live too. The first claim "
                "stands (§3); resolve the collision on the "
                "issue."
            )
    history = (
        counts["lapsed"] + counts["released"] + counts["malformed"]
        + counts.get("unrecorded", 0) + counts.get("scan_bounded", 0)
    )
    if history:
        lines.append(
            f"Claims check: {counts['lapsed']} lapsed, "
            f"{counts['released']} released, "
            f"{counts['malformed']} malformed, "
            f"{counts.get('unrecorded', 0)} unrecorded and "
            f"{counts.get('scan_bounded', 0)} scan-bounded "
            "claim(s) stand in the boards' history — counted "
            "here, not enumerated; the full enumeration "
            "stands in the claims ledger's detailed output "
            "(`gameright status claims-check`)."
        )
    if counts["collisions"]:
        lines.append(
            "Claims check: the collisions above are the "
            "live state — no issue may stand under two live "
            "claims."
        )
    elif not history and section["state"] == "clean":
        if counts["claims"]:
            lines.append(
                "Claims check: every live claim on the "
                "watched boards stands alone — the ledger "
                "is clean."
            )
        else:
            lines.append(
                "Claims check: no claims stand on any "
                "watched board — the ledger is empty, as read."
            )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the same boards, no packet, no watermark.
# The driver and the heartbeat gate on its exit.
# ---------------------------------------------------------------------------


def _ledger_lines(section: dict) -> list[str]:
    """The ledger itself, one line per claim: who holds
    what, since when, and the state the gate computed."""
    lines: list[str] = []
    for repo_entry in section["repos"]:
        if repo_entry["verdict"] == "unverified":
            continue
        name = _display(repo_entry["repo"])
        for item in repo_entry["issues"]:
            for claim in item["claims"]:
                words = _scope_words(claim)
                if claim["state"] == "standing":
                    lines.append(
                        f"{name} #{item['issue']}: held by "
                        f"{claim['agent']} ({words}) since "
                        f"{claim['date']} — live, last "
                        f"activity {claim['last_activity']}."
                    )
                elif claim["state"] == "colliding":
                    lines.append(
                        f"{name} #{item['issue']}: also "
                        f"claimed live by {claim['agent']} "
                        f"({words}), claimed {claim['date']} "
                        "— a collision with the standing claim."
                    )
                elif claim["state"] == "released":
                    lines.append(
                        f"{name} #{item['issue']}: "
                        f"{claim['agent']}'s claim ({words}), "
                        f"claimed {claim['date']} — released "
                        f"{claim['released_at']}, the issue "
                        "back in the pool."
                    )
                elif claim["state"] == "unrecorded":
                    lines.append(
                        f"{name} #{item['issue']}: assigned, "
                        "with no claim event in the journal "
                        "— held on the board, its holder "
                        "unrecorded."
                    )
                elif claim["state"] == "scan-bounded":
                    lines.append(
                        f"{name} #{item['issue']}: assigned, "
                        "its holder beyond the journal scan "
                        "— held, and not acted over."
                    )
                else:
                    lines.append(
                        f"{name} #{item['issue']}: "
                        f"{claim['agent']}'s claim ({words}), "
                        f"claimed {claim['date']} — lapsed, "
                        f"last activity {claim['last_activity']}."
                    )
    return lines


def run_claims_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, an empty repo pool — and each refuses in
    plain words before any board is read. Nothing is written
    and no watermark moves: the watermark file is not even
    opened. The run fails on a collision or on a board it
    could not read; a lapse alone never fails it."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    boards: list[dict] = []
    journal_events: list[dict] | None = None
    journal_span: dict | None = None
    journal_problem = ""
    journal_tried = False
    for repo in watch.repos:
        if watch.claims_mode_for(repo) == "off":
            boards.append(
                {"repo": repo, "issues": [], "problem": "", "mode": "off"}
            )
            continue
        form = watch.claims_form_for(repo)
        if form == "assignment":
            if not journal_tried:
                journal_tried = True
                journal_events, journal_span, journal_problem = (
                    _journal_read(watch.claims_journal)
                )
            if journal_events is None:
                boards.append(
                    {
                        "repo": repo,
                        "issues": None,
                        "problem": journal_problem,
                        "form": "assignment",
                    }
                )
                continue
            own = [
                event
                for event in journal_events
                if event["repo"] == repo
            ]
            entries, problem = _read_board(
                repo, moment, "assignment", own
            )
            boards.append(
                {
                    "repo": repo,
                    "issues": entries,
                    "problem": problem,
                    "form": "assignment",
                    "journal_span": journal_span,
                }
            )
            continue
        entries, problem = _read_board(repo, moment)
        boards.append(
            {"repo": repo, "issues": entries, "problem": problem}
        )
    section = compute_section(boards, moment)
    counts = section["counts"]
    off = sum(
        1 for entry in section["repos"] if entry["verdict"] == "off"
    )
    lines = [
        f"claims check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s)"
        + (f", {off} of them off" if off else "")
        + f", {counts['claims']} "
        "claim(s) on the watched boards)",
    ]
    lines.extend(_ledger_lines(section))
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS" if section["state"] in ("clean", "flagged") else "FAIL"
    )
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "claims": counts["claims"],
        "collisions": counts["collisions"],
        "lapsed": counts["lapsed"],
        "released": counts["released"],
        "malformed": counts["malformed"],
        "unrecorded": counts["unrecorded"],
        "scan_bounded": counts["scan_bounded"],
        "state": section["state"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def claims_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-check``."""
    found, _section = run_claims_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
