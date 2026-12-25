from __future__ import annotations
import re
from datetime import datetime, timezone
from .. import statusactive, statuspacket


LAPSE = statusactive.LAPSE


_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


_BATCH_SEP = " — batch:"


_DOOR_PREFIX = "none — door:"


_ADDRESS_EXCEPTIONS = frozenset({"programme", "none", "underdetermined"})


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
