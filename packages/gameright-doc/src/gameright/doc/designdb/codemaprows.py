"""The codemap family's stated form, the population act that
seeds it, the row write, and the reads (GR #3065; design §5,
statement 64; the SQL Design desk's verdict Beautiful, land it
as proposed, all four questions as proposed).

The code-map's rows stood as files — the head
``design/code-map-rows.md`` and one fragment per system under
``design/code-map-rows.d/``, composed per read — and in the
database as registration only: the crossing censused the files
as prose pieces and carried none of their content. They stand
now as a typed family in the design schema
(:mod:`gameright.doc.designdb.schema`): ``codemap_rows``, one
row per authored state of a system's row, keyed by the slug —
the fragment name the board's records already carry — with
``codemap_row_paths`` beneath it, the tick as authored beside
its resolved path and the separator that follows it in the
cell, so the composed table renders from the rows
byte-for-byte as it rendered from the fragments.

The family is append-only, as the schema's authored records
are: this table IS the authored record, nothing stands behind
it to re-derive from (the routes family's difference, named at
its verdict — its tables restate in place because the fact
records behind them remain standing). A restatement appends a
superseding row; a system's retirement appends a row carrying
the terminal standing, ``retired``; the current standings
compose the map. Door and jobs are derived at read, never
authored here: a row's door is the routes family's own
statement (``routes_door_systems`` names the governing door,
the routes piece's ``doorless_systems`` record names the
ungoverned by decision), its jobs that door's jobs — statement
64's one identity, stated once, in the routes family's home.
A row no decision governs reads as undecided, stated as such:
the join's completeness is the standing checks' to enforce (an
undecided row already fails the roadmap check), never a silent
empty this read papers over.

The population (:func:`populate`) is the crossing's seed act,
not a standing derivation — stated plainly, as its verdict
states it: it derives the rows from the tree's fragments
through the standing composition, whose plain-words refusals
carry whole, and restates the head piece's text from the
tree's head file; once the fragments retire, nothing in the
tree remains to derive from, which is the retirement's point.
(The routes population differs exactly there: its source, the
fact records, remains standing in the database.) Run over a
standing population it restates only what differs. The act
also retires the fragments' registrations: the fragment
pieces' standing becomes ``retired`` in the same transaction —
the corpus's own lifecycle, a standing change, never a
delete, so the registration stands readable as history beside
the table that succeeds it.

The head's restatement leg (:func:`restate_head`) stands
beside the population, not inside the patch route (GR #3101;
the SQL Design desk's verdict on GR #3224, Beautiful — the
proposed form, its three questions answered as the function
states them): the seed derives from the fragments or not at
all, so once the fragments retire it cannot restate the head,
and the head is a standing piece whose prose a settlement may
restate again. The leg is the fact route's two-row discipline
one stratum over — an establishing settlement and a newer
head section established by it, in one transaction, the
render following in the handler's act — where the population's
head row stands statement-less, the seed being established by
nothing.

The write face is the standing patch route, re-pointed at
these tables by the codemap family itself: a row write
(:func:`write_row`) supersedes, resolving the new cell's ticks
by the standing parse in the same act — nothing writes paths
except the row write that resolves them. Creation stands
inside the same route: a patch naming an unstanding system
authors its row whole (name and gloss, its ticks judged by the
same listability validations), and creates the row only — the
join decision remains the routes family's act, and the created
row stands undecided until that statement is made. A row write
fires the design notice through the schema's trigger, as
every write in the schema travels.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found.codemaprows import (
    ROWS_FRAGMENTS_REL,
    ROWS_REL,
    compose_rows_fragments,
    read_codemap_fragments,
    row_slug,
)
from gameright.doc.codemap.format import TICK_RE, _resolve_ticks, parse_rows

from . import routes, schema
from .store import DesignDbError, dispatch_note

#: The rows' head piece: the prose standing above the table,
#: whose file (design/code-map-rows.md) becomes the render of
#: the piece plus the composed table.
HEAD_PIECE = ROWS_REL

#: The head text's slug on its piece: the piece's prose stands
#: as one section under this slug, restated as the head file
#: restates.
HEAD_SLUG = "head"

#: The fragment pieces' path prefix: the registrations the
#: crossing act retires.
FRAGMENT_PREFIX = ROWS_FRAGMENTS_REL + "/"

#: The standing a current row carries, and the terminal
#: standing a retirement records — the schema's vocabulary
#: (schema.CODEMAP_STANDINGS), stated here once for the write
#: routes' use.
STANDING = "standing"
RETIRED = "retired"


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _refuse(message: str) -> DesignDbError:
    return DesignDbError(message + " Nothing was written.")


def _slug_of(system: str) -> str:
    return row_slug(system)


def cell_paths(live: str) -> list[tuple[str, str, str]]:
    """A live cell's path children, as the family carries them:
    (tick as authored, resolved path, separator following it in
    the cell), in cell order. The resolution is the standing
    parse's (the doc format's own resolver, folder ticks
    standing as themselves); the separator is the cell's own
    text between this tick and the next — comma, semicolon, or
    nothing — carried as authored so the render reproduces the
    cell byte-for-byte."""
    resolved = [
        (token, path)
        for _m, token, path, _inherited in _resolve_ticks(live)
    ]
    authored: list[tuple[str, int, int]] = []
    for match in TICK_RE.finditer(live):
        token = match.group(1).strip()
        if token:
            authored.append((match.group(1), match.start(), match.end()))
    out: list[tuple[str, str, str]] = []
    for i, ((raw, _start, end), (_token, path)) in enumerate(
        zip(authored, resolved)
    ):
        stop = authored[i + 1][1] if i + 1 < len(authored) else len(live)
        out.append((raw, path, live[end:stop]))
    return out


def compose_live(paths: list[dict]) -> str:
    """A live cell from its path children: each tick wrapped as
    authored, its separator following it — the render's inverse
    of :func:`cell_paths`."""
    return "".join(f"`{p['tick']}`{p['separator']}" for p in paths)


def derive_rows(root: Path) -> tuple[str, list[dict]]:
    """(head text, rows) derived from a tree's standing
    fragments through the standing composition: the head file's
    text whole, and one stated row per system — its slug, its
    system cell as authored, its path children. The
    composition's refusals carry whole, in plain words; a tree
    whose head does not stand, or whose fragments do not stand,
    is refused the same way — the seed act derives from the
    fragments or not at all."""
    head_path = root / ROWS_REL
    if not head_path.is_file():
        raise _refuse(
            f"The rows' head {ROWS_REL} does not stand under "
            f"{root}: the codemap population derives from the "
            "head and its fragments, and there is nothing to "
            "derive from."
        )
    try:
        head_text = head_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise _refuse(
            f"The rows' head at {ROWS_REL} under {root} is not "
            f"readable UTF-8 text: {exc}."
        ) from exc
    fragments, problem = read_codemap_fragments(root)
    if problem:
        raise _refuse(problem)
    if not fragments:
        raise _refuse(
            f"No fragments stand under {ROWS_FRAGMENTS_REL} "
            f"under {root}: the codemap population is the "
            "crossing's seed act, and its source — the "
            "fragments — does not stand in this tree."
        )
    composed, problem = compose_rows_fragments(head_text, fragments)
    if problem:
        raise _refuse(problem)
    rows = []
    seen: dict[str, str] = {}
    for row in parse_rows(composed):
        slug = _slug_of(row.system)
        if slug in seen:
            raise _refuse(
                f"The systems {seen[slug]!r} and {row.system!r} "
                f"both name the slug {slug!r}: the family keys "
                "its rows by the slug, and two rows cannot "
                "stand under one key."
            )
        seen[slug] = row.system
        rows.append(
            {
                "slug": slug,
                "system": row.system,
                "paths": [
                    {"tick": tick, "resolved": resolved,
                     "separator": separator, "ordinal": i}
                    for i, (tick, resolved, separator) in enumerate(
                        cell_paths(row.live)
                    )
                ],
            }
        )
    return head_text, rows


def _head_piece(conn) -> tuple[int, str] | None:
    rows = _rows(
        conn,
        f"SELECT id, stratum FROM {schema.SCHEMA}.pieces WHERE path = %s",
        (HEAD_PIECE,),
    )
    return (rows[0][0], rows[0][1]) if rows else None


def _current_head_text(conn, piece_id: int) -> str | None:
    rows = _rows(
        conn,
        f"""SELECT body FROM {schema.SCHEMA}.current_sections
            WHERE piece_id = %s AND slug = %s""",
        (piece_id, HEAD_SLUG),
    )
    return rows[0][0] if rows else None


def _restate_head(conn, piece_id: int, head_text: str) -> bool:
    """The head piece's text, restated where it differs: a
    newer section row under the head slug, sections being
    append-only, the current set the derivation's. Returns
    True where a write stood."""
    if _current_head_text(conn, piece_id) == head_text:
        return False
    ordinal = _rows(
        conn,
        f"""SELECT COALESCE(MAX(ordinal), -1) + 1
            FROM {schema.SCHEMA}.sections WHERE piece_id = %s""",
        (piece_id,),
    )[0][0]
    with conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.sections
                (piece_id, slug, ordinal, body, document, statement_id)
                VALUES (%s, %s, %s, %s, NULL, NULL)""",
            (piece_id, HEAD_SLUG, ordinal, head_text),
        )
    return True


def _current_row(conn, slug: str) -> dict | None:
    """One slug's current row, with its path children: the
    latest row under the slug, whatever its standing."""
    rows = _rows(
        conn,
        f"""SELECT id, system, standing FROM {schema.SCHEMA}."""
        f"""current_codemap_rows WHERE slug = %s""",
        (slug,),
    )
    if not rows:
        return None
    row_id, system, standing = rows[0]
    return {
        "id": row_id,
        "slug": slug,
        "system": system,
        "standing": standing,
        "paths": [
            {"tick": r[0], "resolved": r[1], "separator": r[2],
             "ordinal": r[3]}
            for r in _rows(
                conn,
                f"""SELECT tick, resolved, separator, ordinal
                    FROM {schema.SCHEMA}.codemap_row_paths
                    WHERE row_id = %s ORDER BY ordinal""",
                (row_id,),
            )
        ],
    }


def _append_row(conn, slug: str, system: str, standing: str,
                paths: list[dict]) -> int:
    """Append one row state under a slug, superseding the
    standing current row where one stands: the prior row's
    standing becomes `superseded` where the new row stands
    `standing` or `retired` over it — history kept, currency
    derived. Returns the new row's id. The schema's trigger
    fires the design notice at the insert."""
    current = _current_row(conn, slug)
    with conn.cursor() as cur:
        if current is not None and current["standing"] == STANDING:
            cur.execute(
                f"UPDATE {schema.SCHEMA}.codemap_rows "
                f"SET standing = 'superseded' WHERE id = %s",
                (current["id"],),
            )
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.codemap_rows
                (slug, system, standing) VALUES (%s, %s, %s)
                RETURNING id""",
            (slug, system, standing),
        )
        row_id = cur.fetchone()[0]
        if paths:
            cur.executemany(
                f"""INSERT INTO {schema.SCHEMA}.codemap_row_paths
                    (row_id, tick, resolved, separator, ordinal)
                    VALUES (%s, %s, %s, %s, %s)""",
                [
                    (row_id, p["tick"], p["resolved"], p["separator"],
                     p["ordinal"])
                    for p in paths
                ],
            )
    return row_id


def _same_paths(a: list[dict], b: list[dict]) -> bool:
    key = lambda p: (p["tick"], p["resolved"], p["separator"], p["ordinal"])
    return [key(p) for p in a] == [key(p) for p in b]


def populate(conn, root: Path) -> dict:
    """Seed the family from a tree's standing fragments, in the
    caller's transaction: the head piece's text restated from
    the head file, one row stated per system the composition
    carries — appended only where the current row differs —
    and the fragment pieces' registrations retired. Returns
    the counts of what the act did. Where the tree's fragments
    do not stand, the act is refused in plain words before
    anything is written: the seed act derives from the
    fragments or not at all."""
    found = _head_piece(conn)
    if found is None:
        raise _refuse(
            f"The piece {HEAD_PIECE} does not stand: the "
            "codemap family's head is that piece, and its text "
            "is the render's prose — stand the piece up by the "
            "census first."
        )
    piece_id, stratum = found
    if stratum != "prose":
        raise _refuse(
            f"The piece {HEAD_PIECE} stands as a {stratum} "
            "piece: the rows' head is prose."
        )
    head_text, derived = derive_rows(root)
    counts = {"rows": 0, "paths": 0, "head": 0, "pieces_retired": 0}
    if _restate_head(conn, piece_id, head_text):
        counts["head"] = 1
    for row in derived:
        current = _current_row(conn, row["slug"])
        if (
            current is not None
            and current["standing"] == STANDING
            and current["system"] == row["system"]
            and _same_paths(current["paths"], row["paths"])
        ):
            continue
        _append_row(conn, row["slug"], row["system"], STANDING,
                    row["paths"])
        counts["rows"] += 1
        counts["paths"] += len(row["paths"])
    with conn.cursor() as cur:
        cur.execute(
            f"""UPDATE {schema.SCHEMA}.pieces
                SET standing = 'retired', updated_at = now()
                WHERE path LIKE %s AND standing = 'standing'""",
            (FRAGMENT_PREFIX + "%",),
        )
        counts["pieces_retired"] = cur.rowcount
    return counts


def restate_head(
    conn,
    head_text: str,
    *,
    statement_body: str = "",
    source: str = "",
    author: str = "",
    card: str = "",
) -> dict:
    """Restate the head piece's text whole, under an establishing
    settlement (GR #3101; the SQL Design desk's verdict on
    GR #3224, Beautiful — the proposed form stands, its three
    shape questions answered as follows).

    The population is the crossing's seed act: it derives from
    the fragments or not at all, so once the fragments retire
    it cannot restate the head — and the head is a standing
    piece, its prose restated whenever a settlement touches the
    map. This leg is that restatement, in the fact route's
    two-row discipline one stratum over: the restated text
    stated whole by the caller; in the caller's transaction,
    an establishing statement (kind ``settlement``) on the
    piece and a newer section row under the head slug
    established by it. Sections are append-only; the current
    set is the derivation's.

    The section carries its establishing statement (the
    verdict's second answer): the population's head row stands
    statement-less because the seed is established by nothing,
    its NULL the honest record of that — but a restatement
    happens because a settlement stands, and a statement-less
    restated head would read as the seed's row still, its
    restatement invisible at the face and hidden from the
    derivations that read statements on the piece.

    The statement's body (the verdict's first answer): the
    caller's stated body stands primary — the statement is the
    settlement record of why the head was restated, and a
    caller carrying a ground states it. Where the caller names
    none, the act's mechanical body names the act and its
    commissioning card (``card``); an act naming neither a body
    nor a card is refused in plain words — a mechanical body
    naming nothing is a content-free row, not a fallback.

    The notices are the schema's triggers' (the verdict's
    third answer): the statement and the section fire
    ``gameright_design`` as every design piece's writes travel;
    the codemap family's row notice does not fire — no row
    write stands in this act, the head not being a row. (An act
    restating the head and writing rows would fire each
    family's notice for its own writes; this act writes no
    rows.)

    A stated text equal to the standing head writes nothing
    and reports so. Returns the act's outcome: ``{"restated",
    "statement", "section", "piece"}`` — the ids None where
    nothing was written. Runs in the caller's transaction.
    """
    found = _head_piece(conn)
    if found is None:
        raise _refuse(
            f"The piece {HEAD_PIECE} does not stand: the "
            "codemap family's head is that piece, and its text "
            "is the render's prose — stand the piece up by the "
            "census first."
        )
    piece_id, stratum = found
    if stratum != "prose":
        raise _refuse(
            f"The piece {HEAD_PIECE} stands as a {stratum} "
            "piece: the rows' head is prose."
        )
    if not head_text or not head_text.strip():
        raise _refuse(
            "The restated head text is empty: the head is the "
            "render's prose standing above the table, and a "
            "restatement states it whole."
        )
    if _current_head_text(conn, piece_id) == head_text:
        return {
            "restated": False,
            "statement": None,
            "section": None,
            "piece": HEAD_PIECE,
        }
    body = statement_body or (
        f"Restated the code-map rows' head text on "
        f"{HEAD_PIECE} through the design-codemap-restate-head "
        f"route, under {card}."
        if card
        else ""
    )
    if not body:
        raise _refuse(
            "No statement body stands, and no commissioning "
            "card is named: the act's mechanical body must name "
            "the act and its commissioning card — a mechanical "
            "body naming nothing is a content-free row, not a "
            "fallback. State the settlement's body, or name its "
            "card."
        )
    statement_id = dispatch_note(
        conn,
        piece_path=HEAD_PIECE,
        kind="settlement",
        body=body,
        source=source,
        author=author,
    )
    ordinal = _rows(
        conn,
        f"""SELECT COALESCE(MAX(ordinal), -1) + 1
            FROM {schema.SCHEMA}.sections WHERE piece_id = %s""",
        (piece_id,),
    )[0][0]
    with conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.sections
                (piece_id, slug, ordinal, body, document, statement_id)
                VALUES (%s, %s, %s, %s, NULL, %s) RETURNING id""",
            (piece_id, HEAD_SLUG, ordinal, head_text, statement_id),
        )
        section_id = cur.fetchone()[0]
    return {
        "restated": True,
        "statement": statement_id,
        "section": section_id,
        "piece": HEAD_PIECE,
    }


def write_row(conn, system: str, live: str) -> dict:
    """State one system's row whole from its live cell — the
    patch route's write, in the caller's transaction: the
    cell's ticks resolved by the standing parse in this act,
    appended as a superseding row under the system's slug. A
    system with no standing row is created by this same act
    (creation inside the row write, the verdict's boundary:
    the row only — no join decision rides it). Returns the
    stated row, read back from the tables."""
    slug = _slug_of(system)
    paths = [
        {"tick": tick, "resolved": resolved, "separator": separator,
         "ordinal": i}
        for i, (tick, resolved, separator) in enumerate(cell_paths(live))
    ]
    _append_row(conn, slug, system, STANDING, paths)
    return _current_row(conn, slug)


def retire_row(conn, system: str) -> dict:
    """Retire one system: a superseding row carrying the
    terminal standing over the row's standing content — never
    a delete. A system with no standing row is refused in
    plain words. Returns the retired row, read back."""
    slug = _slug_of(system)
    current = _current_row(conn, slug)
    if current is None or current["standing"] != STANDING:
        raise _refuse(
            f"No standing row names {system!r}: a retirement "
            "records over a standing row, and there is none."
        )
    _append_row(conn, slug, current["system"], RETIRED,
                current["paths"])
    return _current_row(conn, slug)


def _join_index(conn) -> tuple[dict[str, str], dict[str, list], set[str]]:
    """The routes family's join, read once: slug → its
    governing door, door → its jobs as (job, path) pairs, and
    the doorless slugs — the routes piece's own declaration,
    read from its current fact record. Slugs throughout: the
    core map's rule, the name before any gloss, normalized."""
    family = routes.read_routes(conn)
    door_of: dict[str, str] = {}
    jobs_of: dict[str, list] = {}
    for door in family["doors"]:
        jobs_of[door["door"]] = [
            (j["job"], j["path"]) for j in door["jobs"]
        ]
        for system in door["systems"]:
            door_of[row_slug(system)] = door["door"]
    routes_piece = _piece_id(conn, routes.ROUTES_PIECE)
    records = (
        routes._current_records(conn, routes_piece)
        if routes_piece is not None
        else {}
    )
    declared = records.get("doorless_systems", [])
    doorless = {
        row_slug(system)
        for system in (declared if isinstance(declared, list) else [])
        if isinstance(system, str)
    }
    return door_of, jobs_of, doorless


def _piece_id(conn, path: str) -> int | None:
    rows = _rows(
        conn,
        f"SELECT id FROM {schema.SCHEMA}.pieces WHERE path = %s",
        (path,),
    )
    return rows[0][0] if rows else None


def read_codemap(conn) -> dict:
    """The family read back whole: the head piece's standing
    text, and the current rows composing the map — each row's
    slug, system, live cell composed from its children, its
    paths, and its door and jobs derived through the routes
    family's join (door None and doorless False where no
    decision governs the row — the undecided state, stated).
    Rows stand in the composition's own order: the order the
    standing composition sorts the fragments by — the
    fragment name with its extension, under which a
    hyphenated extension of a name precedes the name itself
    (gameright-godot-shot before gameright-godot, as the
    files sorted) — so the render from the rows stands
    byte-identical to the render from the fragments."""
    found = _head_piece(conn)
    head = (
        _current_head_text(conn, found[0]) if found is not None else None
    )
    door_of, jobs_of, doorless = _join_index(conn)
    slugs = sorted(
        (
            slug
            for (slug,) in _rows(
                conn,
                f"""SELECT slug FROM {schema.SCHEMA}."""
                f"""current_codemap_rows WHERE standing = 'standing'""",
            )
        ),
        key=lambda slug: f"{slug}.md",
    )
    rows = []
    for slug in slugs:
        current = _current_row(conn, slug)
        door = door_of.get(slug)
        rows.append(
            {
                "slug": slug,
                "system": current["system"],
                "live": compose_live(current["paths"]),
                "paths": current["paths"],
                "door": door,
                "jobs": jobs_of.get(door, []) if door else [],
                "doorless": slug in doorless,
            }
        )
    return {"head": head, "rows": rows}


def composed_text(conn) -> str | None:
    """The composed rows text from the tables alone — the head
    piece's text with the current rows' lines appended in slug
    order, the standing composition's own form — or None where
    the family does not stand (no head text, or no rows): the
    no-instance state the consumption rule reads as the file
    form's to answer."""
    family = read_codemap(conn)
    if family["head"] is None or not family["rows"]:
        return None
    text = family["head"]
    if text and not text.endswith("\n"):
        text += "\n"
    lines = [
        f"| {row['system']} | {row['live']} |" for row in family["rows"]
    ]
    return text + "\n".join(lines) + "\n"
