"""The State schema's editable areas: the write and read
faces (GR #3069, Course 4 step 2 under GR #3067; the SQL
Design desk's verdict Beautiful — land as proposed, with
one mechanism precision on the area key, GR #3069 comment
8291032467).

An editable area is one current account of an area's
in-flight work — investigations in progress and working
findings, the matter that otherwise floods Issue comments
or stacks onto design docs (statement 113). Its home is
``state.editable_areas``: one row per area, its body one
text carried whole, rewritten in place as the work
restates it, the last-write moment stamped by the write
act standing as the as-of source the composed view states
on its face. No revision history stands beside the row:
State is present-tense, and an area's past text is
past-tense matter, whose home is git and the archive.

The area key is the code-map row's slug — the identity
that survives restatement (statements 64 and 115; GR
#3065's settled form: a row's door/jobs derive at read,
and the row itself is the stored identity). The reference
names the row by its slug, not by a version row's id:
``codemap_rows`` is append-only, a patch supersedes, and
an id-keyed reference would strand the area on history at
the first restatement. So the write validates at the
write that the slug names a code-map row standing —
refusing in plain words where no row names the slug, and
where the row under it stands retired — and the reads
join to the current row by slug, so an area written
against a slug reads against the row's current state
after any patch. A subject with no code-map row gets its
row created first through the standing code-map route
(GR #3065's boundary: creation inside the patch, the row
only); this route creates no code-map row itself.

Writes travel only through this route (statement 122),
never direct table writes by seats; the reads answer at
the asking. A write fires the state notice (GR #3072;
statement 112's end form) through the trigger standing
on the table itself — this face calls no firing, as the
design schema's faces call none: the trigger stands on
the table, not on any route, and fires for every writer.
No population crossed at the home's landing: the
table stood empty and fills from real work.
"""
from __future__ import annotations

from . import schema, stateschema
from .store import DesignDbError

SCHEMA = stateschema.SCHEMA
DESIGN = schema.SCHEMA

#: The read face's fields, stated once: the area's slug,
#: the current code-map row it keys on (its system, its
#: standing, its row id), its body whole, and its
#: last-write moment.
AREA_FIELDS: tuple[str, ...] = (
    "slug", "system", "standing", "codemap_row", "body",
    "updated_at",
)

_READ_SQL = (
    f"SELECT a.slug, c.system, c.standing, c.id, a.body, "
    f"a.updated_at FROM {SCHEMA}.editable_areas a "
    f"JOIN {DESIGN}.current_codemap_rows c ON c.slug = a.slug"
)


def _refuse(message: str) -> DesignDbError:
    return DesignDbError(message + " Nothing was written.")


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _area_dict(row: tuple) -> dict:
    return dict(zip(AREA_FIELDS, row))


def _current_codemap_row(conn, slug: str) -> dict | None:
    """The code-map row a slug currently names — its id,
    system and standing, from the design schema's own
    current derivation — or None where no row stands under
    the slug at all."""
    found = _rows(
        conn,
        f"SELECT id, system, standing FROM {DESIGN}."
        f"current_codemap_rows WHERE slug = %s",
        (slug,),
    )
    if not found:
        return None
    row_id, system, standing = found[0]
    return {"id": row_id, "system": system, "standing": standing}


def write_area(conn, slug: str, body: str) -> dict:
    """Write one area's current account whole, in the
    caller's transaction: the slug validated against the
    code-map's current row first — a slug no row names, or
    whose row stands no longer standing, is refused in
    plain words and nothing is written — then the area's
    row stated, or restated in place where one stands, its
    last-write moment stamped by this act. Returns the
    area read back from the tables."""
    if not slug or not slug.strip():
        raise _refuse(
            "The write names no area: an editable area is "
            "keyed by its code-map row's slug, stated."
        )
    if body is None:
        raise _refuse(
            f"The write under {slug!r} states no body: an "
            "area's account is stated whole, as text."
        )
    current = _current_codemap_row(conn, slug)
    if current is None:
        raise _refuse(
            f"No code-map row names the slug {slug!r}: an "
            "editable area keys on a standing code-map row "
            "(statement 115), and where its subject has none "
            "the row is created first through the code-map "
            "route (gameright doc code-map patch) — this "
            "route creates no code-map row."
        )
    if current["standing"] != "standing":
        raise _refuse(
            f"The code-map row under {slug!r} stands "
            f"{current['standing']}: an editable area keys "
            "on a row standing, and no new writing stands "
            "under a slug whose row stands so."
        )
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {SCHEMA}.editable_areas "
            "(slug, body, updated_at) VALUES (%s, %s, now()) "
            "ON CONFLICT (slug) DO UPDATE SET "
            "body = EXCLUDED.body, updated_at = now()",
            (slug, body),
        )
    return read_area(conn, slug)


def read_area(conn, slug: str) -> dict | None:
    """One area read at the asking: its slug, the current
    code-map row it keys on (the row's system, standing and
    id, joined by slug — the row's current state after any
    patch, never the version the area was written against),
    its body whole, and its last-write moment. None where
    no area stands under the slug."""
    found = _rows(conn, _READ_SQL + " WHERE a.slug = %s", (slug,))
    return _area_dict(found[0]) if found else None


def read_areas(conn) -> list[dict]:
    """Every standing area, read at the asking, in slug
    order — the editable-area source the composition
    (GR #3071) draws on."""
    return [
        _area_dict(row)
        for row in _rows(conn, _READ_SQL + " ORDER BY a.slug")
    ]
