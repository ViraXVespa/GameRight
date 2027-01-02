"""``gameright doc design-note`` / ``design-fact`` / ``design-fold``
/ ``design-cross`` / ``design-render``: the design database
(GR #2750; the fact route, GR #2852; the fold, GR #3032) — the
design corpus as an actual database, the repo docs as its
generated render, and design-note dispatch as a reflex.

- ``design-note`` is the write route: a design note dispatched in
  the act it arises, landing as a statement row with its home
  derived in the act (``store.dispatch_note``).
- ``design-fact`` is the fact stratum's edit route: one fact record
  stated or restated whole on its piece, as a section under an
  establishing statement, the render leg following in the same act
  (``store.state_section``).
- ``design-fold`` is the Document worker's fold route: a standing
  statement folded into the corpus as one section row on its
  piece, established by it, its provenance carried in the fold's
  head (``fold``) — one statement named, or the unfolded set
  whole at a stated floor.
- ``design-cross`` is the crossing: a tree's standing corpus gains
  its rows — every piece censused, the fact stratum's records
  crossed whole (``crossing.cross_tree``).
- ``design-render`` is the render leg: the database authors, the
  docs render — the fact pieces' files and the machine-readable
  snapshot, one direction only (``render``).
- ``design-protocol-populate`` is the protocol family's population
  act (GR #3056): the ten units' stated form — pieces, typed
  fields, sections, the variants register, the two routings —
  written whole through the stated data the package carries,
  restating only what differs, the render leg following in the
  same act (``protocolunits.populate``).
- ``design-routes-populate`` is the routes family's population
  act (GR #3063): the routes sections whose content is data —
  the doors and their jobs, the boot declarations, the worktree
  roles and routings, the file components, the gates, the
  indexes — derived from the current fact documents into the
  family's typed tables, restating only what differs, so a
  door/job lookup answers from rows alone; the triage weights'
  home stands in the family at zero rows, untouched by this act
  (``routes.populate``).
- ``design-state-populate`` is the State schema's population act
  (GR #3068): the firing record crossed from its authored file
  at test grain whole — the anchor's loader enumeration
  executed as the record's own elimination rule, reconciled
  against the file's stated totals per family or refused, the
  367 outside-population firings standing under their own
  standing — and the benchmark results crossed from their six
  files into the spine and the per-kind detail tables,
  reconciled per file by line count, restating only what
  differs (``statepopulate``).
- ``design-codemap-populate`` is the codemap family's
  population act (GR #3065): the crossing's seed act — the
  code-map's rows derived from the tree's fragments through the
  standing composition into the family's typed tables, the head
  piece's text restated from its file, the fragment pieces'
  registrations retired in the same act — restating only what
  differs, the render leg following in the same act, so the
  rows' file stands as the render of the piece and the table
  (``codemaprows.populate``).
- ``design-codemap-restate-head`` is the head piece's
  restatement leg (GR #3101; GR #3224's verdict): the head
  text restated whole under an establishing settlement the
  route writes in the same act — the fact route's two-row
  discipline one stratum over, beside the population act, not
  inside ``code-map patch`` (the head is not a row) — the
  render leg following in the same act; a stated text equal
  to the standing head writes nothing
  (``codemaprows.restate_head``).
- ``design-state-area-write`` / ``design-state-area-read``
  are the editable areas' faces (GR #3069): one current
  account per area in the State schema, keyed by its code-map
  row's slug — the write stating the body whole, rewritten in
  place, its last-write moment stamped by the act, the slug
  validated at the write against the row standing; the read
  answering at the asking, one area whole or every standing
  area (``stateareas``).
- ``design-state-working-course`` / ``design-state-working-write``
  / ``design-state-working-read`` / ``design-state-working-close``
  are the working state's faces (GR #3070): a course's own row
  opened or restated; one working item written or restated
  whole under its course; a course's list composed at the
  asking (or the standing courses named); and the closure as
  its own named act — every open item resolved in the act, a
  carried item written under the successor before the closing
  course's rows retire (``stateworking``).
- ``design-state-working-populate`` is the working state's
  population act (GR #3070): the Course Correction Plan's
  working list crossed whole from its files — the course row
  stating parked, then its four item-carrying sections' items
  in order, each standing open; the files' past-tense section
  crossing in neither form; a re-run over a matching standing
  population writing nothing (``stateworking``).
- ``design-state-view`` is State's composed view (GR #3071):
  one area composed at the asking from its editable account,
  the working state standing against it, and the derivations
  over its terrain — its divergence rows beside the accounts
  they judge and the as-of moment on its face, derived from
  the sources' own stamps; without a slug, the glance: the
  whole standing set rendered in the retired hand table's
  successor form (``stateview``).
- ``design-state-divergences`` is the divergence derivation's
  read (GR #3071): the area grain's rows and statement 121's
  step-grain comparison, each row carrying both sides'
  standings and its ground in words; an area with no row
  reads current, stated as the derivation's answer, never
  as a silence (``stateview``).

The schema, the store, and the file forms stand in their own
modules beside this one; this module is the handlers the registry
adapts.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import (
    codemaprows,
    crossing,
    fold,
    protocolunits,
    render,
    routes,
    schema,
    stateareas,
    statepopulate,
    stateschema,
    stateview,
    stateworking,
    store,
)


def _root(ctx) -> Path:
    raw = getattr(ctx.args, "root", None)
    return Path(raw) if raw else Path.cwd()


def _connect(ctx):
    """Open the design database for a handler, or answer with the
    refusal as the handler's result."""
    return store.connect(store.resolve_dsn())


#: The retryable class: the server aborted the transaction
#: whole, so nothing was written and the act may be re-run
#: entire — a deadlock's chosen victim (40P01), a
#: serialization failure (40001), or a lock wait that
#: outlived the apply's stated lock posture (55P03: the
#: class can arise only where a lock timeout stands, and
#: the only lock timeout in these transactions is the
#: apply's own, stated in ``formstamp``). Every other
#: failure keeps the standing form — it propagates or
#: refuses in its own words, never re-run: a connection
#: lost mid-commit, whose outcome the caller cannot know,
#: is never re-fired.
_ABORT_SQLSTATES = ("40P01", "40001", "55P03")

#: The apply-transaction's attempts under that class.
#: The bound is small on purpose: the retry answers a
#: transient lock cycle between concurrent design acts
#: (GR #3161), not a standing contention — a cycle that
#: outlives the bound is a failure to name, not to hide.
_APPLY_ATTEMPTS = 3


def _aborted_whole(exc: BaseException) -> bool:
    """The exception is the server's whole-transaction
    abort (its SQLSTATE says so), never a refusal the
    route stated or a failure of unknown outcome."""
    return getattr(exc, "sqlstate", None) in _ABORT_SQLSTATES


def _in_apply_transaction(conn, act, applies=None):
    """Run ``act(conn)`` in one transaction with the named
    schemas applied, under the bounded retry the class
    above states. Every handler in this module rides this
    form (GR #3165: the retry GR #3164 landed for the note
    and the render extends to the sibling handlers whole —
    the fact, the fold, the cross, the populations, the
    State faces — whose apply-transactions carried the
    same exposure).

    The apply inside the transaction takes the schema's
    locks in its stated order, and two design acts in
    flight — two dispatches, a dispatch against a fold, a
    render against the Document worker's re-read — can
    form a lock cycle the server's deadlock detector
    settles by aborting one whole (GR #3161: the live
    suite's protocol leg lost its note act to exactly
    that, its statement never written; that course's own
    render act died on the same cycle, named whole at the
    act). An aborted act is re-run entire, applies and
    all, so the act lands once or the failure stands named
    after the bound. Since GR #3165 the applies themselves
    stand down where the schema's form already stands (the
    form stamp, ``formstamp``), so the cycle's remaining
    ground is the transition window the retry covers."""
    if applies is None:
        applies = (schema.apply,)
    attempt = 0
    while True:
        attempt += 1
        try:
            with conn.transaction():
                for apply_schema in applies:
                    apply_schema(conn)
                return act(conn)
        except Exception as exc:
            if attempt >= _APPLY_ATTEMPTS or not _aborted_whole(exc):
                raise


def design_note(ctx) -> tuple[str, dict]:
    """Dispatch one note to the design database, in the act."""
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        note_id = _in_apply_transaction(
            conn,
            lambda c: store.dispatch_note(
                c,
                piece_path=ctx.args.piece,
                kind=ctx.args.kind,
                body=ctx.args.body,
                standing=getattr(ctx.args, "standing", None)
                or "standing",
                source=getattr(ctx.args, "source", None) or "",
                author=getattr(ctx.args, "author", None) or "",
                adoption=getattr(ctx.args, "adoption", None)
                or "boundary",
            ),
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "dispatch-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Dispatched to the design database: statement {note_id} "
        f"on {ctx.args.piece} ({ctx.args.kind})."
    )
    return "PASS", {"statement": note_id, "piece": ctx.args.piece}


def design_fact(ctx) -> tuple[str, dict]:
    """State or restate one fact record, the render following in
    the same act, so the tree's rendered corpus never stands
    behind the rows."""
    raw = ctx.args.record
    try:
        record = json.loads(raw)
    except (TypeError, ValueError):
        ctx.out.line(
            f"The record is not JSON: {raw!r}. A fact record is "
            "stated as JSON text, whole. Nothing was written."
        )
        return "FAIL", {"error": "malformed-record"}
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            stated = store.state_section(
                c,
                piece_path=ctx.args.piece,
                fact_key=ctx.args.key,
                record=record,
                ordinal=getattr(ctx.args, "ordinal", None),
                statement_kind=getattr(ctx.args, "statement_kind", None)
                or "note",
                statement_body=getattr(ctx.args, "statement_body", None)
                or "",
                source=getattr(ctx.args, "source", None) or "",
                author=getattr(ctx.args, "author", None) or "",
            )
            return stated, render.render_tree(c, root)

        stated, written = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "state-refused"}
    finally:
        conn.close()
    if stated["supersedes"] is None:
        ctx.out.line(
            f"Stated fact {stated['key']!r} on {stated['piece']} "
            f"(section {stated['id']}, under statement "
            f"{stated['statement']})."
        )
    else:
        ctx.out.line(
            f"Restated fact {stated['key']!r} on {stated['piece']} "
            f"(section {stated['id']}, under statement "
            f"{stated['statement']}), superseding the record that "
            "stood there."
        )
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the snapshot "
        f"({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "section": stated["id"],
        "statement": stated["statement"],
        "piece": stated["piece"],
        "key": stated["key"],
        "superseded": stated["supersedes"] is not None,
        "fact_files": written["fact_files"],
    }


def design_fold(ctx) -> tuple[str, dict]:
    """Fold a standing statement into the corpus — or the
    unfolded set whole, at the stated floor (GR #3032)."""
    statement = getattr(ctx.args, "statement", None)
    floor = getattr(ctx.args, "floor", None)
    if statement is None and floor is None:
        ctx.out.line(
            "Name the statement to fold, or the floor to fold "
            "the unfolded set from. Nothing was written."
        )
        return "FAIL", {"error": "no-fold-target"}
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            if statement is not None:
                landed = fold.fold_statement(
                    c,
                    int(statement),
                    source=getattr(ctx.args, "source", None) or None,
                    verbatim_origin=getattr(
                        ctx.args, "verbatim_origin", None
                    )
                    or "",
                )
                return [landed]
            return fold.fold_unfolded(c, floor_id=int(floor))

        folds = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "fold-refused"}
    finally:
        conn.close()
    for landed in folds:
        ctx.out.line(
            f"Folded statement {landed['statement']} into "
            f"{landed['piece']} (section {landed['section']}, "
            f"slug {landed['slug']})."
        )
    if not folds:
        ctx.out.line(
            "The unfolded set stands empty at the stated floor: "
            "nothing to fold."
        )
    return "PASS", {
        "folded": [landed["statement"] for landed in folds],
        "sections": [landed["section"] for landed in folds],
    }


def design_cross(ctx) -> tuple[str, dict]:
    """Stand a tree's corpus up in the design database."""
    root = _root(ctx)
    if not (root / "design").is_dir():
        ctx.out.line(f"No design/ folder stands under {root}. Nothing crossed.")
        return "FAIL", {"error": "no-design-folder"}
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        counts = _in_apply_transaction(
            conn, lambda c: crossing.cross_tree(c, root))
    finally:
        conn.close()
    ctx.out.line(
        f"Crossed {counts['pieces']} pieces "
        f"({counts['fact_pieces']} fact pieces, {counts['facts']} section rows, "
        f"{counts['statements']} comment-head statements)."
    )
    for rel in counts["unclassified"]:
        ctx.out.line(f"Unclassified by the census's stratum rule: {rel}")
    for rel, ground in counts["exceptions"]:
        ctx.out.line(f"Crossing exception: {rel} — {ground}")
    return "PASS", {
        "pieces": counts["pieces"],
        "facts": counts["facts"],
        "unclassified": len(counts["unclassified"]),
        "exceptions": len(counts["exceptions"]),
    }


def design_protocol_populate(ctx) -> tuple[str, dict]:
    """Populate the ten protocol units' stated form, the render
    following in the same act (GR #3056)."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            counts = protocolunits.populate(c)
            units = protocolunits.read_units(c)
            return counts, units, render.render_tree(c, root)

        counts, units, written = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Populated the protocol units: {counts['pieces']} pieces "
        f"stood up, {counts['units']} unit rows stated, "
        f"{counts['sections']} sections appended, "
        f"{counts['children']} child sets restated, "
        f"{counts['routings']} routings stated — "
        f"{len(units)} units read back."
    )
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the "
        f"snapshot ({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "pieces": counts["pieces"],
        "units": counts["units"],
        "sections": counts["sections"],
        "protocol_files": written["protocol_files"],
    }


def design_routes_populate(ctx) -> tuple[str, dict]:
    """Populate the routes family's typed tables from the
    current fact documents, the render following in the same
    act (GR #3063)."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            counts = routes.populate(c)
            family = routes.read_routes(c)
            return counts, family, render.render_tree(c, root)

        counts, family, written = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Populated the routes family: {counts['doors']} door rows "
        f"stated, {counts['door_children']} door sets restated, "
        f"{counts['boot']} boot tables restated, "
        f"{counts['roles']} role rows stated, "
        f"{counts['role_children']} role sets restated, "
        f"{counts['routings']} routing rows stated, "
        f"{counts['routing_steps']} routing step sets restated, "
        f"{counts['components']} component sets restated, "
        f"{counts['gates']} gate sets restated, "
        f"{counts['indexes']} index sets restated — "
        f"{len(family['doors'])} doors read back, "
        f"{len(family['triage_weights'])} triage weights standing."
    )
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the "
        f"snapshot ({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "doors": len(family["doors"]),
        "roles": len(family["roles"]),
        "routings": len(family["routings"]),
        "fact_files": written["fact_files"],
    }


def design_state_populate(ctx) -> tuple[str, dict]:
    """Populate the State schema (GR #3068): the firing record
    crossed from its authored file at test grain whole, the
    benchmark results crossed from their six files — each leg
    reconciled against its sources' stated figures or refused,
    nothing written on a refusal."""
    root = _root(ctx)
    firings_raw = getattr(ctx.args, "firings", None)
    work_raw = getattr(ctx.args, "work", None)
    record_path = root / statepopulate.FIRING_RECORD_REL
    try:
        if not firings_raw:
            raise store.DesignDbError(
                "The population names no mining record: the "
                "outside-population set's stated source is GR "
                "#2025's firings record, named at the act with "
                "--firings. Nothing was written."
            )
        if not record_path.is_file():
            raise store.DesignDbError(
                f"The firing record stands nowhere at "
                f"{record_path}. Nothing was written."
            )
        parsed = statepopulate.parse_firing_record(
            record_path.read_text(encoding="utf-8")
        )
        import tempfile

        work = (
            Path(work_raw)
            if work_raw
            else Path(tempfile.gettempdir())
            / "gameright-design-state-populate"
        )
        enumeration = statepopulate.enumerate_anchor(
            root, parsed["anchor"], work
        )
        derived = statepopulate.derive_firing(parsed, enumeration)
        outside = statepopulate.derive_outside(
            Path(firings_raw), parsed, derived["distinct"]
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            sources = (
                f"the record file ({statepopulate.FIRING_RECORD_REL} "
                f"at the tree named); the anchor enumeration "
                f"(loader at {parsed['anchor']}, environment built "
                f"from the anchor tree under {work}); the mining "
                f"record at {firings_raw}"
            )
            firing = statepopulate.populate_firing(
                c, parsed, derived, outside, sources
            )
            benches = statepopulate.populate_benchmarks(c, root)
            back = statepopulate.read_firing_record(c)
            return firing, benches, back

        firing, benches, back = _in_apply_transaction(
            conn, _act, applies=(stateschema.apply,))
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    finally:
        conn.close()
    classes = back["classes"]
    ctx.out.line(
        f"Populated the State schema's firing record: record "
        f"{back['record']} at anchor {back['anchor'][:12]} — "
        f"{back['distinct']} classified keys read back "
        f"((a) {classes['a']}, (b) {classes['b']}, "
        f"(c) {classes['c']}, unreached {classes['unreached']}), "
        f"{back['outside']['ids']} outside-population ids with "
        f"{back['outside']['firings']} firings; this act wrote "
        f"{firing['records']} record row, "
        f"{firing['classifications']} classifications, "
        f"{firing['outside']} outside rows."
    )
    for name, counts in benches.items():
        ctx.out.line(
            f"Benchmark results {name}: {counts['lines']} lines, "
            f"{counts['written']} rows written this act."
        )
    return "PASS", {
        "firing_record": back["record"],
        "classified": back["distinct"],
        "outside": back["outside"]["ids"],
        "benchmark_rows": sum(c["written"] for c in benches.values()),
    }


def design_state_area_write(ctx) -> tuple[str, dict]:
    """Write one editable area's current account whole, in
    the act (GR #3069): the slug validated against the
    code-map row standing, the body restated in place, the
    last-write moment stamped by the act."""
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        area = _in_apply_transaction(
            conn,
            lambda c: stateareas.write_area(
                c,
                getattr(ctx.args, "slug", None),
                getattr(ctx.args, "body", None),
            ),
            applies=(schema.apply, stateschema.apply),
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "write-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Wrote the editable area under {area['slug']} "
        f"({area['system']}): its current account stands, "
        f"as of {area['updated_at'].isoformat()}."
    )
    return "PASS", {
        "slug": area["slug"],
        "codemap_row": area["codemap_row"],
        "updated_at": area["updated_at"].isoformat(),
    }


def design_state_area_read(ctx) -> tuple[str, dict]:
    """Read the editable areas at the asking (GR #3069):
    one area whole under its slug, or every standing area
    in slug order. An area no worker has written yet, and
    the home standing empty, are answered in plain words."""
    slug = getattr(ctx.args, "slug", None)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            if slug:
                one = stateareas.read_area(c, slug)
                return one, [one] if one is not None else []
            return None, stateareas.read_areas(c)

        area, areas = _in_apply_transaction(
            conn, _act, applies=(schema.apply, stateschema.apply))
    finally:
        conn.close()
    if slug and area is None:
        ctx.out.line(
            f"No editable area stands under {slug}: no "
            "worker has written that area yet."
        )
        return "PASS", {"slug": slug, "stands": False}
    if not areas:
        ctx.out.line(
            "No editable areas stand: the home stands "
            "empty, and fills from real work."
        )
        return "PASS", {"areas": 0}
    for each in areas:
        ctx.out.line(
            f"Area {each['slug']} ({each['system']}), as of "
            f"{each['updated_at'].isoformat()}:"
        )
        ctx.out.line(each["body"])
    return "PASS", {
        "areas": len(areas),
        "slugs": [each["slug"] for each in areas],
    }


def design_state_working_course(ctx) -> tuple[str, dict]:
    """Open a working course's row, or restate it in place
    (GR #3070): its stated key, title and standing — a course
    is closed by the closure act, never restated closed
    here."""
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        course = _in_apply_transaction(
            conn,
            lambda c: stateworking.write_course(
                c,
                getattr(ctx.args, "course", None),
                getattr(ctx.args, "title", None),
                getattr(ctx.args, "standing", None) or "standing",
            ),
            applies=(stateschema.apply,),
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "write-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Course {course['key']} stands {course['standing']}: "
        f"{course['title']}."
    )
    return "PASS", {
        "course": course["key"],
        "standing": course["standing"],
    }


def design_state_working_write(ctx) -> tuple[str, dict]:
    """Write one working item whole under its course, or
    restate the item standing at its place (GR #3070): its
    section named exactly as the list states it, its
    account as one markdown body, its standing carried from
    the start and restated as the work moves."""
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        item = _in_apply_transaction(
            conn,
            lambda c: stateworking.write_item(
                c,
                getattr(ctx.args, "course", None),
                getattr(ctx.args, "section", None),
                getattr(ctx.args, "body", None),
                standing=getattr(ctx.args, "standing", None)
                or "open",
                ordinal=getattr(ctx.args, "ordinal", None),
                successor_key=getattr(ctx.args, "successor", None),
            ),
            applies=(stateschema.apply,),
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "write-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Wrote the working item in {item['section']} "
        f"(place {item['ordinal']}) under "
        f"{ctx.args.course}: it stands {item['standing']}."
    )
    return "PASS", {
        "course": ctx.args.course,
        "section": item["section"],
        "ordinal": item["ordinal"],
        "standing": item["standing"],
    }


def design_state_working_read(ctx) -> tuple[str, dict]:
    """Read the working state at the asking (GR #3070):
    with --course, the course's list composed in the files'
    own form — its sections and items in standing order;
    without, every standing course with its item count. A
    course that does not stand is answered in plain words,
    as is the home standing empty."""
    course_key = getattr(ctx.args, "course", None)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            if course_key:
                return stateworking.read_course(c, course_key), None
            return None, stateworking.read_courses(c)

        course, courses = _in_apply_transaction(
            conn, _act, applies=(stateschema.apply,))
    finally:
        conn.close()
    if course_key and course is None:
        ctx.out.line(
            f"No working course stands under {course_key}: "
            "no course has been opened under that key."
        )
        return "PASS", {"course": course_key, "stands": False}
    if courses is not None:
        if not courses:
            ctx.out.line(
                "No working courses stand: the home stands "
                "empty, and fills from real work."
            )
            return "PASS", {"courses": 0}
        for each in courses:
            ctx.out.line(
                f"Course {each['key']} ({each['title']}) "
                f"stands {each['standing']}: {each['items']} "
                "item(s)."
            )
        return "PASS", {
            "courses": len(courses),
            "keys": [each["key"] for each in courses],
        }
    ctx.out.line(
        f"Course {course['key']} ({course['title']}), "
        f"standing {course['standing']}, as of "
        f"{course['updated_at'].isoformat()}:"
    )
    ctx.out.line(course["text"])
    return "PASS", {
        "course": course["key"],
        "standing": course["standing"],
        "items": course["items"],
        "sections": [
            group["name"] for group in course["sections"]
        ],
    }


def design_state_working_close(ctx) -> tuple[str, dict]:
    """Close a working course (GR #3070): the closure act —
    every item still open resolved by its named disposition
    (the --dispositions JSON: {"Section|ordinal":
    "completed|struck|carried"}), a carried item written
    under the successor before the course's rows retire,
    the whole closure refused in plain words where an open
    item names no disposition."""
    raw = getattr(ctx.args, "dispositions", None)
    dispositions: dict = {}
    if raw:
        try:
            stated = json.loads(raw)
        except (TypeError, ValueError):
            ctx.out.line(
                f"The dispositions are not JSON: {raw!r}. "
                "They are stated as a JSON object keyed by "
                '"Section|ordinal". Nothing was written.'
            )
            return "FAIL", {"error": "malformed-dispositions"}
        if not isinstance(stated, dict):
            ctx.out.line(
                "The dispositions are a JSON object keyed by "
                '"Section|ordinal", not a list or a scalar. '
                "Nothing was written."
            )
            return "FAIL", {"error": "malformed-dispositions"}
        for name, disposition in stated.items():
            section, _, ordinal = name.rpartition("|")
            try:
                place = (section, int(ordinal))
            except ValueError:
                ctx.out.line(
                    f"The disposition key {name!r} names no "
                    "place: its form is \"Section|ordinal\". "
                    "Nothing was written."
                )
                return "FAIL", {"error": "malformed-dispositions"}
            dispositions[place] = disposition
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        closed = _in_apply_transaction(
            conn,
            lambda c: stateworking.close_course(
                c,
                getattr(ctx.args, "course", None),
                dispositions=dispositions,
                successor_key=getattr(ctx.args, "successor", None),
                successor_title=getattr(
                    ctx.args, "successor_title", None
                ),
            ),
            applies=(stateschema.apply,),
        )
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "close-refused"}
    finally:
        conn.close()
    resolved = closed["resolved"]
    ctx.out.line(
        f"Closed course {closed['course']}: {closed['items']} "
        f"item(s) — {resolved['completed']} completed, "
        f"{resolved['struck']} struck, {resolved['carried']} "
        "carried in this act; its rows are retired, and its "
        "account stands on its own record."
    )
    if closed["successor"]:
        ctx.out.line(
            f"Carried items stand written under "
            f"{closed['successor']}."
        )
    return "PASS", {
        "course": closed["course"],
        "items": closed["items"],
        "completed": resolved["completed"],
        "struck": resolved["struck"],
        "carried": resolved["carried"],
        "successor": closed["successor"],
    }


def design_state_working_populate(ctx) -> tuple[str, dict]:
    """Populate the working state (GR #3070): the Course
    Correction Plan's working list crossed whole from its
    files — the course row stating parked, then the items
    of its four item-carrying sections in order, each
    standing open; the past-tense section crossing in
    neither form. A re-run over a matching standing
    population writes nothing; a differing one refuses."""
    root = _root(ctx)
    try:
        parsed = stateworking.parse_working_list(root)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            counts = stateworking.populate_working_list(c, root)
            back = stateworking.read_course(
                c, stateworking.PLAN_KEY
            )
            return counts, back

        counts, back = _in_apply_transaction(
            conn, _act, applies=(stateschema.apply,))
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    finally:
        conn.close()
    sections = ", ".join(
        f"{name} {count}" for name, count in counts["sections"]
    )
    ctx.out.line(
        f"Populated the working state: course "
        f"{counts['course']} (parked) — this act wrote "
        f"{counts['courses']} course row and "
        f"{counts['items']} items ({sections}); "
        f"{back['items']} items read back."
    )
    for each in counts["excluded"]:
        ctx.out.line(
            f"Not crossed: {each['name']} — a past-tense "
            "roll-up whose accounts stand on their own "
            "records (statement 113's homing check)."
        )
    return "PASS", {
        "course": counts["course"],
        "items": back["items"],
        "written": counts["items"],
    }


def design_state_view(ctx) -> tuple[str, dict]:
    """Compose State's view at the asking (GR #3071):
    with --slug, one area whole — its account, the working
    state standing against it, the derivations over its
    terrain, its divergence rows, and the as-of moment on
    its face; without, the glance — the whole standing
    set in the retired hand table's successor form."""
    slug = getattr(ctx.args, "slug", None)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            if slug:
                return stateview.read_area_view(c, slug), None
            return None, stateview.read_glance(c)

        view, glance = _in_apply_transaction(
            conn, _act, applies=(schema.apply, stateschema.apply))
    finally:
        conn.close()
    if slug:
        if view is None:
            ctx.out.line(
                f"No code-map row names the slug {slug}: "
                "no area stands under it, and the view "
                "composes nothing."
            )
            return "PASS", {"slug": slug, "stands": False}
        for line in stateview.render_area(view):
            ctx.out.line(line)
        return "PASS", {
            "slug": slug,
            "currency": view["currency"],
            "divergences": len(view["divergences"]),
            "as_of": (
                view["as_of"].isoformat()
                if view["as_of"] is not None
                else None
            ),
        }
    for line in stateview.render_glance(glance):
        ctx.out.line(line)
    return "PASS", {
        "areas": len(glance["areas"]),
        "diverged": sum(
            1 for v in glance["areas"] if v["divergences"]
        ),
        "step_divergences": len(glance["steps"]),
        "as_of": (
            glance["as_of"].isoformat()
            if glance["as_of"] is not None
            else None
        ),
    }


def design_state_divergences(ctx) -> tuple[str, dict]:
    """Read the divergence derivation at the asking
    (GR #3071): the area grain's rows — one per area where
    a typed disagreement stands, its ground in words —
    and the step grain's rows, statement 121's comparison.
    An area with no row reads current, stated here as the
    derivation's answer."""
    slug = getattr(ctx.args, "slug", None)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            area_rows = stateview.read_area_divergences(
                c, slug
            )
            step_rows = (
                [] if slug else stateview.read_step_divergences(c)
            )
            stands = (
                stateview._current_row(c, slug)
                is not None
                or stateareas.read_area(c, slug) is not None
            ) if slug else None
            return area_rows, step_rows, stands

        area_rows, step_rows, stands = _in_apply_transaction(
            conn, _act, applies=(schema.apply, stateschema.apply))
    finally:
        conn.close()
    if slug and not stands and not area_rows:
        ctx.out.line(
            f"No area stands under {slug}: no code-map "
            "row names it and no account stands for it."
        )
        return "PASS", {"slug": slug, "stands": False}
    if slug and not area_rows:
        ctx.out.line(
            f"Area {slug}: current — no divergence row "
            "stands; that is the derivation's answer, not "
            "a silence."
        )
    for row in area_rows:
        ctx.out.line(
            f"Area {row['slug']} — {row['kind']}: "
            f"{row['ground']}"
        )
    if not slug:
        if not area_rows and not step_rows:
            ctx.out.line(
                "No divergence stands: every area reads "
                "current, and no stated job's record "
                "disagrees with its routing."
            )
        for row in step_rows:
            ctx.out.line(
                f"Job {row['worker']} under "
                f"{row['routing']} — {row['kind']}: "
                f"{row['ground']}"
            )
    return "PASS", {
        "area_divergences": len(area_rows),
        "step_divergences": len(step_rows),
    }


def design_codemap_populate(ctx) -> tuple[str, dict]:
    """Seed the codemap family's typed tables from the tree's
    fragments — the crossing's seed act — the render following
    in the same act (GR #3065)."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            counts = codemaprows.populate(c, root)
            family = codemaprows.read_codemap(c)
            return counts, family, render.render_tree(c, root)

        counts, family, written = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "populate-refused"}
    finally:
        conn.close()
    ctx.out.line(
        f"Populated the codemap family: {counts['rows']} rows "
        f"stated, {counts['paths']} path rows stated, "
        f"{counts['head']} head sections restated, "
        f"{counts['pieces_retired']} fragment registrations "
        f"retired — {len(family['rows'])} rows read back."
    )
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the "
        f"snapshot ({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "rows": len(family["rows"]),
        "fact_files": written["fact_files"],
    }


def design_codemap_restate_head(ctx) -> tuple[str, dict]:
    """Restate the codemap head piece's text whole, under an
    establishing settlement, the render following in the same
    act, so the tree's rendered corpus never stands behind the
    rows (GR #3101; GR #3224)."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        def _act(c):
            stated = codemaprows.restate_head(
                c,
                ctx.args.text,
                statement_body=getattr(ctx.args, "statement_body", None)
                or "",
                source=getattr(ctx.args, "source", None) or "",
                author=getattr(ctx.args, "author", None) or "",
                card=getattr(ctx.args, "card", None) or "",
            )
            if not stated["restated"]:
                return stated, None
            return stated, render.render_tree(c, root)

        stated, written = _in_apply_transaction(conn, _act)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "restate-refused"}
    finally:
        conn.close()
    if not stated["restated"]:
        ctx.out.line(
            f"The head text on {stated['piece']} already stands "
            "as stated: nothing was written."
        )
        return "PASS", {"restated": False, "piece": stated["piece"]}
    ctx.out.line(
        f"Restated the head text on {stated['piece']} "
        f"(section {stated['section']}, under statement "
        f"{stated['statement']})."
    )
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the snapshot "
        f"({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "restated": True,
        "section": stated["section"],
        "statement": stated["statement"],
        "piece": stated["piece"],
        "fact_files": written["fact_files"],
    }


def design_render(ctx) -> tuple[str, dict]:
    """Render the tree's docs from the database, or check the drift."""
    root = _root(ctx)
    try:
        conn = _connect(ctx)
    except store.DesignDbError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-design-db"}
    try:
        if getattr(ctx.args, "check", False):
            drift = _in_apply_transaction(
                conn, lambda c: render.check_renders(c, root))
            for line in drift:
                ctx.out.line(line)
            if drift:
                return "FAIL", {"drift": len(drift)}
            ctx.out.line(
                "The fact renders and the standing files agree as data."
            )
            return "PASS", {"drift": 0}
        written = _in_apply_transaction(
            conn, lambda c: render.render_tree(c, root))
    finally:
        conn.close()
    ctx.out.line(
        f"Rendered {written['fact_files']} fact files, "
        f"{written['protocol_files']} protocol files and the snapshot "
        f"({written['snapshot']}) from the design database."
    )
    return "PASS", {
        "fact_files": written["fact_files"],
        "protocol_files": written["protocol_files"],
    }
