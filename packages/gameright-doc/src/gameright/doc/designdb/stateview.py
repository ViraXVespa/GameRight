"""The State schema's composed view and divergence
derivation: the read faces (GR #3071, Course 4 step 4
under GR #3067; the SQL Design desk's verdict Beautiful —
land as proposed, all six questions as proposed,
GR #3071 comment 8292655794).

State's product is the view: for an area, how things
currently stand, composed at the asking from the
derivations, the editable areas, and the working state —
its as-of moment on its face, derived from the sources'
own stamps, no provenance carried (statement 113). The
divergence derivation is the whole of the currency
question: no separate check apparatus stands beside it,
and no hand-stated divergence row stands in it — a stated
row would be a second currency apparatus, freezing a
judgment as data past the moment it stops being true,
where the typed forms restate themselves at every read.

The derivation stands as views in the schema
(``stateschema``), in two named reads of one family:

- The area grain (``state.area_divergences``): where
  State's account of an area and Design's record of it
  disagree in the typed facts that stand — the design
  record moved after the account's last write, or an
  account standing for an area whose row stands retired.
  The vocabulary claims no third fact: the hand-carried
  table's prose judgments did not cross into it — they
  are not typed disagreements, and their home is the
  area's editable account itself.
- The step grain (``state.step_divergences``): statement
  121's comparison, read in place — the design schema's
  stated routing steps against the layer's worker record,
  in the statement's own terms. Its only subject is jobs
  whose routing is stated as data; where no routing is
  stated, it states nothing.

The composition itself is this face, not a view: one of
its legs — the working state naming an area — is a prose
naming the design refuses to parse (GR #3070's settled
form), and a SQL view encoding that naming as a text
match would stand in the schema as a pretended join.
This face composes honestly at the asking: it carries
the items whole at their own grain beside the area, and
states the naming as a naming every time it presents it.
The negative is stated through this face, never left to
silence: an area with no divergence row reads *current*
as the derivation's answer.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone

from . import schema, stateareas, stateschema, stateworking

SCHEMA = stateschema.SCHEMA
DESIGN = schema.SCHEMA

#: The area derivation's read fields, stated once: the
#: area, the divergence's kind, both sides' typed
#: standings and moments the kind rests on (the design
#: row's standing and version moment; the statement's id
#: and moment where the move is a statement's; the
#: account's last-write moment), and the ground in words.
AREA_DIVERGENCE_FIELDS: tuple[str, ...] = (
    "slug", "kind", "system", "row_standing", "row_at",
    "statement_id", "statement_at", "account_at", "ground",
)

#: The step derivation's read fields, stated once: the
#: job (the worker record's identity), its stated
#: routing, the step (its ordinal and unit) and the
#: step's stated standing, the actual the record states,
#: the divergence's kind in statement 121's terms, and
#: the ground in words. An unstated-by-routing row
#: carries no ordinal and no stated standing: the routing
#: states nothing for that step.
STEP_DIVERGENCE_FIELDS: tuple[str, ...] = (
    "worker_id", "worker", "routing", "ordinal", "unit",
    "step_standing", "actual_steps", "kind", "ground",
)


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _moment(stamp) -> datetime | None:
    """A source's stamp promoted to a comparable moment:
    a moment stands as it stands; a date (the benchmark
    family's grain) stands at its day's opening, in UTC —
    the promotion is for the as-of derivation alone; the
    face states each source's stamp in its own form."""
    if stamp is None:
        return None
    if isinstance(stamp, datetime):
        return stamp
    if isinstance(stamp, date):
        return datetime.combine(
            stamp, time.min, tzinfo=timezone.utc
        )
    return None


def _as_of(stamps: dict) -> object:
    """The composed view's as-of moment (statement 113,
    GR #3071's Q6): the latest stamp among the sources
    composed, returned in the winning source's own form.
    None where no source carries a stamp."""
    best = None
    best_moment = None
    for stamp in stamps.values():
        moment = _moment(stamp)
        if moment is not None and (
            best_moment is None or moment > best_moment
        ):
            best = stamp
            best_moment = moment
    return best


def _stamp_text(stamp) -> str:
    if stamp is None:
        return "unstated"
    return stamp.isoformat()


# ----------------------------------------------------------------
# The derivation's reads
# ----------------------------------------------------------------


def read_area_divergences(
    conn, slug: str | None = None
) -> list[dict]:
    """The area derivation read at the asking: one row
    per area where a divergence stands in the stated
    vocabulary, or one area's rows under its slug. An
    area absent from the read reads current — the
    negative is the derivation's answer, stated by the
    faces that present it."""
    sql = (
        f"SELECT {', '.join(AREA_DIVERGENCE_FIELDS)} FROM "
        f"{SCHEMA}.area_divergences"
    )
    if slug is None:
        found = _rows(conn, sql + " ORDER BY slug, kind, "
                        "statement_at NULLS FIRST")
    else:
        found = _rows(
            conn,
            sql + " WHERE slug = %s ORDER BY kind, "
            "statement_at NULLS FIRST",
            (slug,),
        )
    return [dict(zip(AREA_DIVERGENCE_FIELDS, r)) for r in found]


def read_step_divergences(conn) -> list[dict]:
    """The step derivation read at the asking (statement
    121's comparison): one row per (stated job, step)
    where the worker record and the stated pattern
    disagree. The read stands empty where no job states
    a routing — the absence of a stated pattern is not
    a divergence."""
    found = _rows(
        conn,
        f"SELECT {', '.join(STEP_DIVERGENCE_FIELDS)} FROM "
        f"{SCHEMA}.step_divergences ORDER BY worker, "
        "routing, ordinal NULLS LAST, unit",
    )
    return [dict(zip(STEP_DIVERGENCE_FIELDS, r)) for r in found]


# ----------------------------------------------------------------
# The composition's sources
# ----------------------------------------------------------------


def _current_row(conn, slug: str) -> dict | None:
    """The area's current code-map row: its id, the system
    cell whole and its name (the cell's head, the firing
    suite's naming), its standing and its version's
    moment. None where no row names the slug."""
    found = _rows(
        conn,
        f"SELECT id, system, standing, created_at FROM "
        f"{DESIGN}.current_codemap_rows WHERE slug = %s",
        (slug,),
    )
    if not found:
        return None
    row_id, system, standing, created_at = found[0]
    return {
        "id": row_id,
        "system": system,
        "name": system.split(" — ", 1)[0],
        "standing": standing,
        "created_at": created_at,
    }


def _piece_statement_moment(conn, slug: str):
    """The latest moment a statement stands created on
    the area's own design piece, or None where the piece
    stands nowhere or carries no statement."""
    found = _rows(
        conn,
        f"SELECT max(s.created_at) FROM {DESIGN}.statements s "
        f"JOIN {DESIGN}.pieces p ON p.id = s.piece_id "
        "WHERE p.path = %s",
        (f"design/code-map-rows.d/{slug}.md",),
    )
    return found[0][0] if found else None


def _firing_panel(conn, suite: str) -> dict | None:
    """The firing standings for one suite, with the
    current record's moment — the derivation standing
    over the area whose system names the suite. None
    where no suite names it: no panel stands, and the
    face states the absence rather than inventing a join."""
    found = _rows(
        conn,
        f"SELECT standing, a, b, c, unreached FROM "
        f"{SCHEMA}.firing_standings WHERE suite = %s",
        (suite,),
    )
    if not found:
        return None
    record = _rows(
        conn,
        f"SELECT anchor, recorded_at FROM "
        f"{SCHEMA}.current_firing_record",
    )
    standing, a, b, c, unreached = found[0]
    return {
        "suite": suite,
        "standing": standing,
        "a": a,
        "b": b,
        "c": c,
        "unreached": unreached,
        "anchor": record[0][0] if record else None,
        "recorded_at": record[0][1] if record else None,
    }


def _benchmark_panel(conn) -> dict:
    """The benchmark family's standings at their own
    subject grain, carried as the composition's derived
    panel: no area join stands for them, and the face
    states them at the grain they stand at. Its stamp is
    the family's latest run date."""
    standings = [
        dict(zip(("kind", "arm", "rows", "first_date",
                  "last_date"), r))
        for r in _rows(
            conn,
            f"SELECT kind, arm, rows, first_date, last_date "
            f"FROM {SCHEMA}.benchmark_standings "
            "ORDER BY kind, arm NULLS FIRST",
        )
    ]
    subjects = [
        dict(zip(("subject", "kind", "rows", "last_date"), r))
        for r in _rows(
            conn,
            f"SELECT subject, kind, rows, last_date FROM "
            f"{SCHEMA}.benchmark_latest_by_subject "
            "ORDER BY subject, kind",
        )
    ]
    latest = _rows(
        conn,
        f"SELECT max(run_date) FROM {SCHEMA}.benchmark_results",
    )
    return {
        "standings": standings,
        "subjects": subjects,
        "last_date": latest[0][0] if latest else None,
    }


def _working_index(conn, slugs: list[str]) -> dict[str, list[dict]]:
    """The working state standing against the areas
    named: every standing course's items whose accounts
    name an area's slug. The naming is the items' own
    prose — this index carries the items whole at their
    own grain beside the area they name; it parses
    nothing, and the face states the naming as a naming
    every time it presents it."""
    index: dict[str, list[dict]] = {slug: [] for slug in slugs}
    for course in stateworking.read_courses(conn):
        full = stateworking.read_course(conn, course["key"])
        if full is None:
            continue
        for group in full["sections"]:
            for item in group["items"]:
                for slug in slugs:
                    if slug in item["body"]:
                        index[slug].append(
                            {
                                "course": course["key"],
                                "course_standing":
                                    course["standing"],
                                "section": item["section"],
                                "ordinal": item["ordinal"],
                                "standing": item["standing"],
                                "body": item["body"],
                                "updated_at":
                                    item["updated_at"],
                            }
                        )
    return index


# ----------------------------------------------------------------
# The composed view
# ----------------------------------------------------------------


def read_area_view(
    conn, slug: str, working: dict | None = None
) -> dict | None:
    """One area composed at the asking, whole: its
    current code-map row; its editable account where one
    stands; the working state standing against it (the
    items naming it, carried whole); the derivations
    standing over its terrain — the firing standings for
    the suite its system names, where that join stands,
    and the benchmark family's panel at its own grain;
    its divergence rows beside the accounts they judge,
    with the currency stated as the derivation's answer
    (current where no row stands); and the as-of moment
    on the face — the latest stamp among the sources
    composed, each source's own stamp carried beside its
    part. None where no code-map row names the slug."""
    row = _current_row(conn, slug)
    if row is None:
        return None
    account = stateareas.read_area(conn, slug)
    divergences = read_area_divergences(conn, slug)
    if working is None:
        working = _working_index(conn, [slug])
    items = working.get(slug, [])
    firing = _firing_panel(conn, row["name"])
    benchmarks = _benchmark_panel(conn)
    design_moments = [
        m
        for m in (row["created_at"],
                  _piece_statement_moment(conn, slug))
        if m is not None
    ]
    stamps = {
        "design": max(design_moments) if design_moments else None,
        "account": account["updated_at"] if account else None,
        "working": max(
            (i["updated_at"] for i in items), default=None
        ),
        "firing": firing["recorded_at"] if firing else None,
        "benchmarks": benchmarks["last_date"],
    }
    return {
        "slug": slug,
        "system": row["system"],
        "name": row["name"],
        "row": row,
        "account": (
            {
                "body": account["body"],
                "updated_at": account["updated_at"],
            }
            if account
            else None
        ),
        "working": items,
        "firing": firing,
        "benchmarks": benchmarks,
        "divergences": divergences,
        "currency": "diverged" if divergences else "current",
        "stamps": stamps,
        "as_of": _as_of(stamps),
    }


def read_glance(conn) -> dict:
    """The whole standing set composed at the asking —
    the retired hand table's successor form: every area
    with any source standing (every current code-map
    row's area), each composed whole, and the step
    derivation's rows beside them. The glance's as-of is
    the latest of its areas' as-of moments."""
    slugs = [
        r[0]
        for r in _rows(
            conn,
            f"SELECT slug FROM {DESIGN}.current_codemap_rows "
            "ORDER BY slug",
        )
    ]
    working = _working_index(conn, slugs)
    areas = [
        view
        for slug in slugs
        if (view := read_area_view(conn, slug, working))
        is not None
    ]
    return {
        "areas": areas,
        "steps": read_step_divergences(conn),
        "as_of": _as_of(
            {view["slug"]: view["as_of"] for view in areas}
        ),
    }


# ----------------------------------------------------------------
# The faces' renders
# ----------------------------------------------------------------


def _divergence_lines(row: dict) -> list[str]:
    lines = [
        f"Divergence — {row['kind']}: {row['ground']}",
        f"  Design: the row's standing is "
        f"{row['row_standing']}, its version of "
        f"{_stamp_text(row['row_at'])}"
        + (
            f"; statement {row['statement_id']} of "
            f"{_stamp_text(row['statement_at'])}"
            if row["statement_id"] is not None
            else ""
        )
        + f". Account: last written "
        f"{_stamp_text(row['account_at'])}.",
    ]
    return lines


def render_area(view: dict) -> list[str]:
    """One area's composition in the face's text form:
    every part stated with its own stamp beside it, the
    naming of working items stated as a naming, and the
    currency stated as the derivation's answer."""
    lines = [
        f"Area {view['slug']} ({view['system']}), as of "
        f"{_stamp_text(view['as_of'])}:",
        f"Design (as of {_stamp_text(view['stamps']['design'])}): "
        f"the code-map row's standing is "
        f"{view['row']['standing']}, its version of "
        f"{_stamp_text(view['row']['created_at'])}.",
    ]
    account = view["account"]
    if account is None:
        lines.append(
            "Account: no editable account stands for this "
            "area."
        )
    else:
        lines.append(
            f"Account (as of "
            f"{_stamp_text(account['updated_at'])}):"
        )
        lines.append(account["body"])
    items = view["working"]
    if not items:
        lines.append(
            "Working state: no standing course's item "
            "names this area."
        )
    else:
        lines.append(
            "Working state standing against this area — "
            "the items naming it in their own prose, "
            "carried whole at their own grain (the naming "
            "is a naming, never parsed):"
        )
        for item in items:
            lines.append(
                f"- [{item['course']} · {item['section']} · "
                f"standing {item['standing']}, as of "
                f"{_stamp_text(item['updated_at'])}] "
                f"{item['body']}"
            )
    firing = view["firing"]
    if firing is None:
        lines.append(
            f"Firing standings: no firing suite names this "
            f"area's system ({view['name']}); no panel "
            "stands."
        )
    else:
        lines.append(
            f"Firing standings for the suite "
            f"{firing['suite']} (the record of "
            f"{_stamp_text(firing['recorded_at'])}, anchor "
            f"{(firing['anchor'] or '')[:12]}): "
            f"{firing['standing']} standing — "
            f"(a) {firing['a']}, (b) {firing['b']}, "
            f"(c) {firing['c']}, unreached "
            f"{firing['unreached']}."
        )
    bench = view["benchmarks"]
    if not bench["standings"]:
        lines.append(
            "Benchmarks: no benchmark results stand."
        )
    else:
        kinds = ", ".join(
            f"{s['kind']} {s['rows']}"
            for s in bench["standings"]
        )
        lines.append(
            f"Benchmarks (at their own subject grain; no "
            f"area join stands): {kinds} — latest "
            f"{_stamp_text(bench['last_date'])}."
        )
    if not view["divergences"]:
        lines.append(
            "Divergence: current — no divergence row "
            "stands for this area; that is the "
            "derivation's answer, not a silence."
        )
    else:
        for row in view["divergences"]:
            lines.extend(_divergence_lines(row))
    return lines


def render_glance(glance: dict) -> list[str]:
    """The glance in the retired table's successor form:
    area | stands now | divergence, one row per area,
    then the step derivation's rows — the whole standing
    set, rendered at the asking, authored nowhere."""
    lines = [
        f"The standing set, as of "
        f"{_stamp_text(glance['as_of'])}:",
        "| Area | Stands now | Divergence |",
        "|---|---|---|",
    ]
    for view in glance["areas"]:
        stands = []
        if view["account"] is not None:
            stands.append(
                f"account as of "
                f"{_stamp_text(view['account']['updated_at'])}"
            )
        if view["working"]:
            stands.append(
                f"{len(view['working'])} working item(s) "
                "naming it"
            )
        if view["firing"] is not None:
            stands.append(
                f"firing suite {view['firing']['suite']}"
            )
        stands_text = (
            "; ".join(stands)
            if stands
            else "the code-map row alone"
        )
        divergence = (
            "current"
            if not view["divergences"]
            else "; ".join(
                row["kind"] for row in view["divergences"]
            )
        )
        lines.append(
            f"| {view['slug']} | {stands_text} | "
            f"{divergence} |"
        )
    steps = glance["steps"]
    if not steps:
        lines.append(
            "Step divergences: none stand — where a job "
            "states a routing, its record agrees with it; "
            "where none is stated, the derivation states "
            "nothing."
        )
    else:
        lines.append("Step divergences (statement 121):")
        for row in steps:
            lines.append(
                f"- {row['worker']} under "
                f"{row['routing']}: {row['kind']} — "
                f"{row['ground']}"
            )
    return lines
