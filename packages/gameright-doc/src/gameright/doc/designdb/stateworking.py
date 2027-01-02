"""The State schema's working state: courses and their
working lists as rows (GR #3070, Course 4 step 3 under
GR #3067; the SQL Design desk's verdict Beautiful — land
as proposed, all five questions as proposed, GR #3070
comment 8291720086).

Working state is the in-flight staging a course works
from — its working list, tied to the course it serves,
retiring with it: completed, struck, or carried into a
named successor, never outliving the course as false
current state (statement 113). Its home is the pair
``state.working_courses`` / ``state.working_items``: the
course's own row (its stated key, title, standing and
successor naming, restated in place as they move), and
one row per working item under it — the section named
exactly as the list states it, the ordinal its place in
the section, the account one markdown body whole (its
desk and step references stand in its prose, unparsed),
its standing carried from the start and restated as the
work moves.

The closure is its own named act, and its order is
load-bearing (the verdict's invariant): every item still
standing open is resolved in the act — completed, struck,
or carried — a carried item written as a row under the
successor course, both rows naming the successor, before
the closing course's rows retire; an item standing open
with no disposition named refuses the whole closure in
plain words and nothing is deleted. Retirement is
deletion: the rows die with the course, and the closure's
account stands on the course's own record, where
past-tense matter homes. A course's rows are never kept
under a retired standing — that form would rebuild the
archive inside the present-tense home.

A write on these faces fires the course notice
(GR #3147, Course 5 under GR #3073; the SQL Design
desk's verdict Beautiful in the ruled form, GR #3147
comment 8294323185): the course-keyed species of
statement 112's travel, on its own channel
(``gameright_course``), through the State schema's one
recording function (``stateschema``'s
``record_notice``, into ``state.notices`` with the
channel named — no second table, no second recording
function). The firing stands in the write faces, not
on the tables: the verdict's ground is that the write
face knows the old and new standings and the rule is
mechanical at the face — and the closure's firing,
which no trigger can compose in its form (one firing
for the act, standing in the act's own transaction
before the retirement, carrying both keys), is the
face's own composition. Writes travel only through
this route (statement 122), so the face is every
writer, the guarantee the state notice's trigger buys
by standing on its table. The firing set is the
plan-advancing transitions, stated mechanically: a
course row created; an item created; an item's
standing changed; the closure. A restatement that
changes neither the set nor any standing — an item's
account edited, its standing unmoved — fires nothing:
a wake whose firing carries no change in the plan's
shape spends the successor seat's cycle on a re-read
that finds the plan unmoved. The payload is the course
key alone — except the closure's, the family's one
bounded exception: the closure is the one firing whose
subject retires in its own act, so its payload carries
the successor's key beside the course's, the wake's
target otherwise unrecoverable from the firing. The
population's crossing travels through these faces and
fires as what it is — a course created, its items
created. A working-state write fires nothing on
``gameright_state`` or ``gameright_design``: the
species travel apart, each keyed by its own subject.

The first population is the Course Correction Plan's
working list, crossed whole from its files by
``populate_working_list``: the course row stating the
plan's standing (parked), then the items of its four
item-carrying sections with their sections and order as
the files state them, each standing open (the sections'
own meaning; completed matter stands in the files' fifth
section, Landed — a roll-up of past-tense landings, which
crosses in neither form). The accounts cross as they
stand; nothing in the crossing refreshes them. The files
retire in the population's landing act. Writes travel
only through this route (statement 122), never direct
table writes by seats; the reads answer at the asking.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import stateschema
from .store import DesignDbError

SCHEMA = stateschema.SCHEMA

#: The working list's files, before their retirement: the
#: index (its front matter and section table state the
#: population) and the section files it names.
WORKING_LIST_REL = "state/course-correction-working-list.md"

#: The first population's course: the Course Correction
#: Plan, its key and title as its own record states them,
#: its standing parked (the house record; the plan's
#: closure is the Author's to call).
PLAN_KEY = "course-correction-plan"
PLAN_TITLE = "The Course Correction Plan"
PLAN_STANDING = "parked"

#: The sections that carry no working items: past-tense
#: roll-ups whose accounts stand on their own records.
#: They cross in neither form (the verdict on Q5).
PAST_TENSE_SECTIONS: tuple[str, ...] = ("Landed",)

#: The course notice's channel (GR #3147): the working
#: state's own species of statement 112's travel, keyed
#: by the course, fired through the State schema's one
#: recording function into its notices record.
COURSE_CHANNEL = "gameright_course"

#: The read face's fields, stated once: the course row's
#: stated facts and stamps.
COURSE_FIELDS: tuple[str, ...] = (
    "key", "title", "standing", "successor_key",
    "opened_at", "updated_at", "closed_at",
)

#: The item read's fields, stated once.
ITEM_FIELDS: tuple[str, ...] = (
    "section", "ordinal", "body", "standing",
    "successor_key", "updated_at",
)

_INDEX_ROW = re.compile(
    r"^\| ([^|]+) \| \[[^\]]+\]\(([^)]+)\) \|$"
)


def _refuse(message: str) -> DesignDbError:
    return DesignDbError(message + " Nothing was written.")


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _fire_course_notice(conn, payload: dict) -> None:
    """Fire the course notice in the caller's
    transaction, through the State schema's one
    recording function: the row in ``state.notices``
    and the notice on ``gameright_course`` commit with
    the write that fired them, or neither does. The
    payload is keys, never the record — the course key
    alone, and at the closure the successor's key
    beside it (the family's one bounded exception)."""
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT {SCHEMA}.record_notice(%s, %s)",
            (COURSE_CHANNEL, json.dumps(payload)),
        )


# ----------------------------------------------------------------
# The working list's files: parse and compose
# ----------------------------------------------------------------


def _parse_section(text: str, name: str, rel: str) -> list[str]:
    """One section file's items, in order: each a bullet's
    whole text (its first line without the bullet mark,
    its continuation lines as written). A shape the parse
    cannot read refuses in plain words."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != f"## {name}":
        raise _refuse(
            f"The section file at {rel} does not open with "
            f"its stated heading '## {name}'."
        )
    items: list[str] = []
    for line in lines[1:]:
        if line.startswith("- "):
            items.append(line[2:])
        elif not line.strip():
            continue
        elif items:
            items[-1] += "\n" + line
        else:
            raise _refuse(
                f"The section file at {rel} carries prose "
                f"before its first item: {line!r}."
            )
    return items


def parse_working_list(root: Path) -> dict:
    """Parse the working list whole from its files under
    the tree named: the index's section table states the
    sections and their files; each item-carrying section's
    items are parsed in order. The past-tense sections are
    named in the return, outside the item population."""
    index_path = root / WORKING_LIST_REL
    if not index_path.is_file():
        raise _refuse(
            f"The working list's index stands nowhere at "
            f"{index_path}."
        )
    sections: list[tuple[str, str]] = []
    for line in index_path.read_text(
        encoding="utf-8"
    ).splitlines():
        m = _INDEX_ROW.match(line.strip())
        if m and m.group(2).endswith(".md"):
            sections.append(
                (m.group(1).strip(), m.group(2).strip())
            )
    if not sections:
        raise _refuse(
            "The working list's index states no section "
            "table the parse can read."
        )
    crossed: list[dict] = []
    excluded: list[dict] = []
    for name, rel in sections:
        path = root / "state" / rel
        if not path.is_file():
            raise _refuse(
                f"The section file the index names stands "
                f"nowhere at {path}."
            )
        text = path.read_text(encoding="utf-8")
        if name in PAST_TENSE_SECTIONS:
            bullets = sum(
                1
                for line in text.splitlines()
                if line.startswith("- ")
            )
            excluded.append(
                {"name": name, "file": rel, "items": bullets}
            )
            continue
        crossed.append(
            {
                "name": name,
                "file": rel,
                "items": _parse_section(text, name, rel),
            }
        )
    if not crossed:
        raise _refuse(
            "The working list states no item-carrying "
            "section the parse can cross."
        )
    return {"sections": crossed, "excluded": excluded}


def compose_section(name: str, items: list[str]) -> str:
    """One section in the list's own form: its heading,
    then its items as bullets, whole — the file the rows
    retire, reproduced from the parse."""
    body = "\n".join("- " + item for item in items)
    return f"## {name}\n\n{body}\n"


# ----------------------------------------------------------------
# The course row
# ----------------------------------------------------------------


def _course_dict(row: tuple) -> dict:
    return dict(zip(COURSE_FIELDS, row))


def _course_head(conn, key: str) -> tuple | None:
    found = _rows(
        conn,
        f"SELECT {', '.join(COURSE_FIELDS)} FROM "
        f"{SCHEMA}.working_courses WHERE key = %s",
        (key,),
    )
    return found[0] if found else None


def write_course(
    conn, key: str, title: str, standing: str = "standing"
) -> dict:
    """Open a course's row, or restate it in place where
    one stands, in the caller's transaction: the key and
    title stated, the standing one of the course
    vocabulary's standing values — a course is closed by
    the closure act, never restated closed here. Returns
    the course row read back."""
    if not key or not key.strip():
        raise _refuse(
            "The write names no course: a working course "
            "is keyed by its stated name, stated."
        )
    if not title or not title.strip():
        raise _refuse(
            f"The course under {key!r} states no title: "
            "its title is stated as its own record states "
            "it."
        )
    if standing == "closed":
        raise _refuse(
            f"The course under {key!r} is not restated "
            "closed by this face: a course is closed by "
            "the closure act (design-state-working-close), "
            "which resolves its items in the act."
        )
    if standing not in stateschema.COURSE_STANDINGS:
        raise _refuse(
            f"A course's standing is one of "
            f"{', '.join(stateschema.COURSE_STANDINGS)}, "
            f"not {standing!r}."
        )
    created = _course_head(conn, key) is None
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {SCHEMA}.working_courses "
            "(key, title, standing, updated_at) VALUES "
            "(%s, %s, %s, now()) ON CONFLICT (key) DO "
            "UPDATE SET title = EXCLUDED.title, "
            "standing = EXCLUDED.standing, "
            "updated_at = now()",
            (key, title, standing),
        )
    if created:
        # A course row created is a plan-advancing
        # transition: the course notice fires, in this
        # transaction. A restatement of a standing
        # course changes no standing set and fires
        # nothing.
        _fire_course_notice(conn, {"course": key})
    return _course_dict(_course_head(conn, key))


def read_courses(conn) -> list[dict]:
    """Every standing course's row, in key order, each
    with its standing item count."""
    counts = {
        r[0]: r[1]
        for r in _rows(
            conn,
            f"SELECT course_id, count(*) FROM "
            f"{SCHEMA}.working_items GROUP BY course_id",
        )
    }
    found = _rows(
        conn,
        f"SELECT id, {', '.join(COURSE_FIELDS)} FROM "
        f"{SCHEMA}.working_courses ORDER BY key",
    )
    courses = []
    for row in found:
        course = _course_dict(row[1:])
        course["items"] = counts.get(row[0], 0)
        courses.append(course)
    return courses


# ----------------------------------------------------------------
# The items
# ----------------------------------------------------------------


def _item_dict(row: tuple) -> dict:
    return dict(zip(ITEM_FIELDS, row))


def _course_items(conn, course_id: int) -> list[dict]:
    return [
        _item_dict(r)
        for r in _rows(
            conn,
            f"SELECT {', '.join(ITEM_FIELDS)} FROM "
            f"{SCHEMA}.working_items WHERE course_id = %s "
            "ORDER BY id",
            (course_id,),
        )
    ]


def _require_course(conn, key: str) -> tuple[int, dict]:
    found = _rows(
        conn,
        f"SELECT id FROM {SCHEMA}.working_courses "
        "WHERE key = %s",
        (key,),
    )
    if not found:
        raise _refuse(
            f"No working course stands under {key!r}: a "
            "working item ties to the course it serves, "
            "and the course's row is opened first "
            "(design-state-working-course)."
        )
    return found[0][0], _course_dict(_course_head(conn, key))


def write_item(
    conn,
    course_key: str,
    section: str,
    body: str,
    standing: str = "open",
    ordinal: int | None = None,
    successor_key: str | None = None,
) -> dict:
    """Write one working item whole, or restate the item
    standing at its place, in the caller's transaction:
    the course must stand; the standing is one of the item
    vocabulary; a carried standing names its successor,
    which must stand as a course, and no other standing
    names one. The item's place is its ordinal in its
    section — stated, or the section's next place where
    none is stated. Returns the item read back."""
    course_id, _course = _require_course(conn, course_key)
    if not section or not section.strip():
        raise _refuse(
            "The write names no section: an item's section "
            "is the list's own grouping, stated exactly as "
            "the list states it."
        )
    if body is None or not body.strip():
        raise _refuse(
            f"The item in {section!r} states no account: "
            "an item's account is stated whole, as text."
        )
    if standing not in stateschema.ITEM_STANDINGS:
        raise _refuse(
            f"An item's standing is one of "
            f"{', '.join(stateschema.ITEM_STANDINGS)}, "
            f"not {standing!r}."
        )
    if standing == "carried":
        if not successor_key:
            raise _refuse(
                "A carried item names its successor: the "
                "course the item carries into, stated on "
                "the item."
            )
        _require_course(conn, successor_key)
    elif successor_key:
        raise _refuse(
            f"An item standing {standing} names no "
            "successor: the successor is named on a "
            "carried item alone."
        )
    if ordinal is None:
        found = _rows(
            conn,
            f"SELECT max(ordinal) FROM "
            f"{SCHEMA}.working_items WHERE course_id = %s "
            "AND section = %s",
            (course_id, section),
        )
        ordinal = 0 if found[0][0] is None else found[0][0] + 1
    prior = _rows(
        conn,
        f"SELECT standing FROM {SCHEMA}.working_items "
        "WHERE course_id = %s AND section = %s "
        "AND ordinal = %s",
        (course_id, section, ordinal),
    )
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {SCHEMA}.working_items "
            "(course_id, section, ordinal, body, standing, "
            "successor_key, updated_at) VALUES (%s, %s, "
            "%s, %s, %s, %s, now()) ON CONFLICT "
            "(course_id, section, ordinal) DO UPDATE SET "
            "body = EXCLUDED.body, "
            "standing = EXCLUDED.standing, "
            "successor_key = EXCLUDED.successor_key, "
            "updated_at = now()",
            (
                course_id, section, ordinal, body, standing,
                successor_key,
            ),
        )
    if not prior or prior[0][0] != standing:
        # An item created, or an item's standing
        # changed, is a plan-advancing transition: the
        # course notice fires, in this transaction. A
        # restatement of the account with its standing
        # unmoved fires nothing.
        _fire_course_notice(conn, {"course": course_key})
    found = _rows(
        conn,
        f"SELECT {', '.join(ITEM_FIELDS)} FROM "
        f"{SCHEMA}.working_items WHERE course_id = %s "
        "AND section = %s AND ordinal = %s",
        (course_id, section, ordinal),
    )
    return _item_dict(found[0])


def read_course(conn, key: str) -> dict | None:
    """One course read at the asking: its row, its items
    grouped under their sections in the list's standing
    order, and the list composed in the files' own form.
    None where no course stands under the key."""
    head = _course_head(conn, key)
    if head is None:
        return None
    course = _course_dict(head)
    course_id = _rows(
        conn,
        f"SELECT id FROM {SCHEMA}.working_courses "
        "WHERE key = %s",
        (key,),
    )[0][0]
    items = _course_items(conn, course_id)
    sections: list[dict] = []
    by_name: dict[str, dict] = {}
    for item in items:
        group = by_name.get(item["section"])
        if group is None:
            group = {"name": item["section"], "items": []}
            by_name[item["section"]] = group
            sections.append(group)
        group["items"].append(item)
    course["sections"] = sections
    course["items"] = len(items)
    course["text"] = "\n\n".join(
        compose_section(
            group["name"],
            [item["body"] for item in group["items"]],
        ).rstrip("\n")
        for group in sections
    )
    return course


# ----------------------------------------------------------------
# The closure
# ----------------------------------------------------------------


def close_course(
    conn,
    key: str,
    dispositions: dict | None = None,
    successor_key: str | None = None,
    successor_title: str | None = None,
) -> dict:
    """Close a course, in the caller's transaction — the
    closure act whole:

    - every item still standing open is resolved by its
      named disposition (completed / struck / carried);
      an open item naming no disposition refuses the
      whole closure in plain words, nothing deleted;
    - every carried item — resolved in this act or
      restated carried in the course's life — stands
      written as a row under its successor course, both
      rows naming the successor, before any row retires;
    - the closure fires the course notice in the act's
      own transaction, before the retirement: its
      payload carries the course key and the successor
      key both (the family's one bounded exception —
      the closing course's row is gone at the asking,
      and without the successor key the wake's target
      is unrecoverable from the firing);
    - the course row is stamped closed, then the course's
      rows are deleted: the closure's account stands on
      the course's own record, not in the table.

    `dispositions` keys an item by (section, ordinal).
    The successor for items this act carries is named by
    `successor_key` (or the item's own naming for items
    already carried); a successor course that does not
    stand is opened in the act where its title is named.
    Returns the closure's counts."""
    dispositions = dispositions or {}
    course_id, course = _require_course(conn, key)
    items = _course_items(conn, course_id)
    by_place = {
        (i["section"], i["ordinal"]): i for i in items
    }
    for place, disposition in dispositions.items():
        if place not in by_place:
            raise _refuse(
                f"The closure names a disposition for "
                f"{place[0]!r} item {place[1]}, which does "
                f"not stand under {key!r}."
            )
        if disposition not in stateschema.ITEM_DISPOSITIONS:
            raise _refuse(
                f"A disposition is one of "
                f"{', '.join(stateschema.ITEM_DISPOSITIONS)}"
                f", not {disposition!r}."
            )
        if by_place[place]["standing"] != "open":
            raise _refuse(
                f"The closure names a disposition for "
                f"{place[0]!r} item {place[1]}, which "
                f"stands {by_place[place]['standing']}: "
                "the closure resolves only what still "
                "stands open."
            )
    open_items = [i for i in items if i["standing"] == "open"]
    missing = [
        i
        for i in open_items
        if (i["section"], i["ordinal"]) not in dispositions
    ]
    if missing:
        first = missing[0]
        raise _refuse(
            f"The closure of {key!r} leaves "
            f"{len(missing)} item(s) standing open with "
            f"no disposition named — the first: "
            f"{first['section']!r} item {first['ordinal']} "
            f"({first['body'].splitlines()[0][:80]}). "
            "Every open item is resolved in the closure "
            "act: completed, struck, or carried into a "
            "named successor."
        )
    carried = [
        i
        for i in items
        if i["standing"] == "carried"
        or dispositions.get((i["section"], i["ordinal"]))
        == "carried"
    ]
    successor = successor_key or course["successor_key"]
    if carried and not successor:
        raise _refuse(
            f"The closure of {key!r} carries items but "
            "names no successor course: a carried item "
            "carries into a named successor, stated."
        )
    successor_id = None
    if carried:
        found = _rows(
            conn,
            f"SELECT id FROM {SCHEMA}.working_courses "
            "WHERE key = %s",
            (successor,),
        )
        if found:
            successor_id = found[0][0]
        elif successor_title:
            write_course(conn, successor, successor_title)
            successor_id = _rows(
                conn,
                f"SELECT id FROM {SCHEMA}.working_courses "
                "WHERE key = %s",
                (successor,),
            )[0][0]
        else:
            raise _refuse(
                f"The successor course {successor!r} does "
                "not stand, and the closure names no title "
                "to open it under: a carried item stands "
                "written under a standing successor before "
                "the closing course's rows retire."
            )
    resolved = {"completed": 0, "struck": 0, "carried": 0}
    with conn.cursor() as cur:
        for item in open_items:
            disposition = dispositions[
                (item["section"], item["ordinal"])
            ]
            resolved[disposition] += 1
            if disposition == "carried":
                cur.execute(
                    f"UPDATE {SCHEMA}.working_items SET "
                    "standing = 'carried', "
                    "successor_key = %s, updated_at = now() "
                    "WHERE course_id = %s AND section = %s "
                    "AND ordinal = %s",
                    (
                        successor, course_id, item["section"],
                        item["ordinal"],
                    ),
                )
            else:
                cur.execute(
                    f"UPDATE {SCHEMA}.working_items SET "
                    "standing = %s, updated_at = now() "
                    "WHERE course_id = %s AND section = %s "
                    "AND ordinal = %s",
                    (
                        disposition, course_id,
                        item["section"], item["ordinal"],
                    ),
                )
        # The invariant: every carried item stands written
        # under its successor before any row retires.
        for item in carried:
            target = item["successor_key"] or successor
            target_id = (
                successor_id
                if target == successor
                else _require_course(conn, target)[0]
            )
            standing = _rows(
                conn,
                f"SELECT count(*) FROM "
                f"{SCHEMA}.working_items WHERE "
                "course_id = %s AND section = %s AND "
                "body = %s AND standing = 'open'",
                (target_id, item["section"], item["body"]),
            )
            if standing[0][0] == 0:
                write_item(
                    conn,
                    target,
                    item["section"],
                    item["body"],
                    standing="open",
                )
        cur.execute(
            f"UPDATE {SCHEMA}.working_courses SET "
            "standing = 'closed', successor_key = %s, "
            "closed_at = now(), updated_at = now() "
            "WHERE id = %s",
            (successor, course_id),
        )
    # The closure's firing: in the act's own
    # transaction, before the retirement — it commits
    # with the act or not at all, and its record stands
    # in state.notices, which the retirement does not
    # touch. Both keys stand in the payload; the
    # successor's value states none where no successor
    # stands.
    _fire_course_notice(
        conn, {"course": key, "successor": successor})
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {SCHEMA}.working_items "
            "WHERE course_id = %s",
            (course_id,),
        )
        cur.execute(
            f"DELETE FROM {SCHEMA}.working_courses "
            "WHERE id = %s",
            (course_id,),
        )
    return {
        "course": key,
        "items": len(items),
        "resolved": resolved,
        "carried_written": len(carried),
        "successor": successor if carried else None,
    }


# ----------------------------------------------------------------
# The population
# ----------------------------------------------------------------


def populate_working_list(conn, root: Path) -> dict:
    """Cross the working list whole into the rows, in the
    caller's transaction: the course row first, stating
    the plan's standing (parked), then the items of its
    item-carrying sections with their sections and order
    as the files state them, each standing open. A re-run
    over a standing population that matches the files
    writes nothing; a standing population that differs
    from the files refuses — the rows are worked through
    the write face from their crossing on, and the files
    retire only under a crossing that matches them."""
    parsed = parse_working_list(root)
    head = _course_head(conn, PLAN_KEY)
    if head is not None:
        current = read_course(conn, PLAN_KEY)
        same = (
            current["standing"] == PLAN_STANDING
            and all(
                i["standing"] == "open"
                for g in current["sections"]
                for i in g["items"]
            )
            and [
                (g["name"], [i["body"] for i in g["items"]])
                for g in current["sections"]
            ]
            == [
                (s["name"], s["items"]) for s in parsed["sections"]
            ]
        )
        if same:
            return {
                "courses": 0,
                "items": 0,
                "course": PLAN_KEY,
                "sections": [
                    (s["name"], len(s["items"]))
                    for s in parsed["sections"]
                ],
                "excluded": parsed["excluded"],
            }
        raise _refuse(
            f"The working rows under {PLAN_KEY!r} already "
            "stand and differ from the files: the "
            "population restates nothing over standing "
            "rows — the rows are the working surface from "
            "their crossing on, worked through the write "
            "face."
        )
    write_course(conn, PLAN_KEY, PLAN_TITLE, PLAN_STANDING)
    written = 0
    for section in parsed["sections"]:
        for ordinal, body in enumerate(section["items"]):
            write_item(
                conn,
                PLAN_KEY,
                section["name"],
                body,
                standing="open",
                ordinal=ordinal,
            )
            written += 1
    return {
        "courses": 1,
        "items": written,
        "course": PLAN_KEY,
        "sections": [
            (s["name"], len(s["items"]))
            for s in parsed["sections"]
        ],
        "excluded": parsed["excluded"],
    }
