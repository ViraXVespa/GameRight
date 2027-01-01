"""The routes family's stated form, and the population act that
writes it (GR #3063; design §4, statement 134; the SQL Design
desk's verdict Beautiful, land it as proposed, both weighed lines
included).

The routes sections whose content is data stand in two forms, as
the protocol family's do (GR #3056): the authored sections in the
fact stratum — piece ``design/routes.yaml`` and the door pieces
under ``design/routes.d/`` — and the typed lookup rows in the
routes family of tables (:mod:`gameright.doc.designdb.schema`),
which this module's population act derives from the current fact
documents and restates only where they differ. A door/job lookup
answers from the rows alone (:func:`lookup_door_job`); nothing
parses a document to find a door. Consumption's re-point — the
readers that still parse the file form — is GR #3064's step, not
this one; ``routes.yaml`` remains the facts' render, unchanged.

The derivation states the harness's own records: the authored
sections carry no level or owner, so the family's record-bearing
heads (doors, roles, routings, weights) state this population's —
level ``harness``, owner ``GameRight`` — as the protocol
population states its own (statement 134). The boot tables carry
neither: the surface column states whose declaration each row is,
and the boot section's letterhead (``boot.owner`` /
``boot.agents``) stands in the authored section as its
provenance, never as rows — nothing predicates on it, and typing
it would build a lookup home for a letterhead (the verdict's
weighed line, standing).

``routes_triage_weights`` stands at zero rows under this
population: no per-repo weights stand declared anywhere today,
and the authored form this act derives from carries no weights
section — so the act states nothing about weights and writes
none. The table stands as the home §4 and §2.3 T name; the first
declared weight is a population, not a migration, and a weight
a Triage declaration lands stands until that declaration
restates it (the verdict's second weighed line).

The routing correspondence stands in two families now: the
protocol family's ``protocol_routing_steps`` states the routings
at unit grain, this family states the authored step names. The
population reads them together before it writes (GR #3058's
ground, the verdict's precision): a routing both families state
whose sequences disagree — or a step name that names no unit —
is refused here in plain words, the disagreement stated, nothing
written. A disagreement is a defect to file on sight, never a
tie broken silently at a reader or at this writer.

The population act (:func:`populate`) is idempotent by reading,
in the protocol act's form: it derives the stated form whole
from the current fact documents, then restates only what
differs — a head row inserted or updated where its fields
differ, a child set rewritten where its rows differ, a head the
documents no longer state retired with its children. Run
against a standing population that already carries the stated
form, it writes nothing.
"""
from __future__ import annotations

from . import schema, sections
from .store import DesignDbError

#: The routes piece whose sections carry the family's
#: declarations beside the doors.
ROUTES_PIECE = "design/routes.yaml"

#: The door pieces' directory: a door's piece stands at
#: ``design/routes.d/<door>.yaml``, and the door's name is the
#: piece path's stem.
DOOR_PREFIX = "design/routes.d/"

#: The level and owner this population states on the family's
#: record-bearing heads — the harness's own records, as the
#: protocol population states its own (statement 134).
LEVEL = "harness"
OWNER = "GameRight"

#: The routes piece's sections this step types, in their
#: standing order. Sections outside §4's enumeration stay
#: fact-only in this step, named on GR #3063's card.
MAIN_SECTIONS: tuple[str, ...] = (
    "boot",
    "boot_max",
    "boot_budgets",
    "requires",
    "file_components",
    "indexes",
    "gates",
    "worktree_roles",
    "worktree_routings",
)


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _current_records(conn, piece_id: int) -> dict[str, object]:
    """A piece's current sections as values — slug to the
    record the section carries (its document parsed, or its
    body's JSON text parsed), in the sections module's form."""
    records: dict[str, object] = {}
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT slug, body, document::text
                FROM {schema.SCHEMA}.current_sections
                WHERE piece_id = %s ORDER BY ordinal""",
            (piece_id,),
        )
        for slug, body, document in cur.fetchall():
            records[slug] = sections.row_to_value(body, document)
    return records


def _piece(conn, path: str) -> tuple[int, str] | None:
    rows = _rows(
        conn,
        f"SELECT id, stratum FROM {schema.SCHEMA}.pieces WHERE path = %s",
        (path,),
    )
    return (rows[0][0], rows[0][1]) if rows else None


def _refuse(message: str) -> DesignDbError:
    return DesignDbError(message + " Nothing was written.")


def _mapping(value: object, where: str) -> dict:
    if not isinstance(value, dict):
        raise _refuse(
            f"{where} stands as a {type(value).__name__}, not the "
            "mapping the routes family's stated form carries."
        )
    return value


def _list(value: object, where: str) -> list:
    if not isinstance(value, list):
        raise _refuse(
            f"{where} stands as a {type(value).__name__}, not the "
            "list the routes family's stated form carries."
        )
    return value


def _text(value: object, where: str) -> str:
    if not isinstance(value, str):
        raise _refuse(
            f"{where} stands as a {type(value).__name__}, not the "
            "text the routes family's stated form carries."
        )
    return value


def _door_name(path: str) -> str:
    stem = path.rsplit("/", 1)[-1]
    return stem.rsplit(".", 1)[0] if "." in stem else stem


def _derive_doors(conn) -> list[dict]:
    """The doors as stated by the door pieces' current sections:
    each piece's file and read-when as text, its systems and
    jobs as documents — a door piece carrying no systems or jobs
    section states an empty set, as one standing door does."""
    doors = []
    for piece_id, path, stratum in _rows(
        conn,
        f"""SELECT id, path, stratum FROM {schema.SCHEMA}.pieces
            WHERE path LIKE %s ORDER BY path""",
        (DOOR_PREFIX + "%",),
    ):
        door = _door_name(path)
        if stratum != "fact":
            raise _refuse(
                f"The door piece {path} stands as a {stratum} piece: "
                "a door's sections are fact records, and a crossed "
                "piece is not a population target."
            )
        records = _current_records(conn, piece_id)
        doors.append(
            {
                "door": door,
                "piece_id": piece_id,
                "piece": path,
                "file": _text(records["file"], f"{path}'s file section")
                if "file" in records
                else "",
                "read_when": _text(
                    records["read_when"], f"{path}'s read_when section"
                )
                if "read_when" in records
                else "",
                "systems": [
                    _text(item, f"{path}'s systems")
                    for item in _list(records.get("systems", []),
                                      f"{path}'s systems section")
                ],
                "jobs": [
                    (job, _text(target, f"{path}'s jobs"))
                    for job, target in _mapping(
                        records.get("jobs", {}), f"{path}'s jobs section"
                    ).items()
                ],
            }
        )
    return doors


def _derive_main(conn) -> dict:
    """The routes piece's enumerated sections, as the stated
    form the typed tables carry: the boot declarations (their
    letterhead left standing in the section), the file
    components, the indexes, the gates, the worktree roles and
    routings."""
    found = _piece(conn, ROUTES_PIECE)
    if found is None:
        raise _refuse(
            f"The piece {ROUTES_PIECE} does not stand: the routes "
            "family's population derives from its sections, and "
            "there is nothing to derive from."
        )
    piece_id, stratum = found
    if stratum != "fact":
        raise _refuse(
            f"The piece {ROUTES_PIECE} stands as a {stratum} piece: "
            "the routes family's sections are fact records."
        )
    records = _current_records(conn, piece_id)
    for slug in MAIN_SECTIONS:
        if slug not in records:
            raise _refuse(
                f"The piece {ROUTES_PIECE} carries no {slug} section: "
                "the routes family's stated form names it, and this "
                "act does not invent it."
            )
    boot = _mapping(records["boot"], "the boot section")
    boot_paths = [
        (surface, _text(path, "the boot section's paths"))
        for surface, path in _mapping(
            boot.get("paths", {}), "the boot section's paths"
        ).items()
    ]
    boot_files = [
        (surface, _text(item, "the boot_max section"), ordinal)
        for surface, files in _mapping(
            records["boot_max"], "the boot_max section"
        ).items()
        for ordinal, item in enumerate(
            _list(files, "the boot_max section")
        )
    ]
    budgets_doc = _mapping(records["boot_budgets"],
                           "the boot_budgets section")
    budgets = [
        (file, int(bytes_))
        for file, bytes_ in _mapping(
            budgets_doc.get("files", {}), "the boot_budgets files"
        ).items()
    ]
    budget_sets = []
    budget_set_files = []
    for name, stated in _mapping(
        budgets_doc.get("sets", {}), "the boot_budgets sets"
    ).items():
        stated = _mapping(stated, "the boot_budgets sets")
        budget_sets.append((name, int(stated["bytes"])))
        budget_set_files.extend(
            (name, _text(item, "the boot_budgets sets"), ordinal)
            for ordinal, item in enumerate(
                _list(stated.get("files", []), "the boot_budgets sets")
            )
        )
    requires = [
        (surface, _text(item, "the requires section"), ordinal)
        for surface, files in _mapping(
            records["requires"], "the requires section"
        ).items()
        for ordinal, item in enumerate(
            _list(files, "the requires section")
        )
    ]
    components = []
    for component, stated in _mapping(
        records["file_components"], "the file_components section"
    ).items():
        stated = _mapping(stated, "the file_components section")
        components.append(
            (
                component,
                [
                    _text(item, "the file_components section")
                    for item in _list(
                        stated.get("paths", []),
                        "the file_components section",
                    )
                ],
            )
        )
    indexes = [
        (topic, _text(path, "the indexes section"))
        for topic, path in _mapping(
            records["indexes"], "the indexes section"
        ).items()
    ]
    gates = []
    for gate, stated in _mapping(
        records["gates"], "the gates section"
    ).items():
        stated = _mapping(stated, "the gates section")
        gates.append(
            (
                gate,
                _text(stated.get("file", ""), "the gates section"),
                _text(stated.get("when", ""), "the gates section"),
            )
        )
    roles = []
    for role, stated in _mapping(
        records["worktree_roles"], "the worktree_roles section"
    ).items():
        if isinstance(stated, list):
            units, files = [], stated
        else:
            stated = _mapping(stated, "the worktree_roles section")
            units = _list(stated.get("units", []),
                          "the worktree_roles section")
            files = _list(stated.get("files", []),
                          "the worktree_roles section")
        roles.append(
            (
                role,
                [_text(u, "the worktree_roles section") for u in units],
                [_text(f, "the worktree_roles section") for f in files],
            )
        )
    routings = []
    for name, phases in _mapping(
        records["worktree_routings"], "the worktree_routings section"
    ).items():
        steps = []
        for role, names in _mapping(
            phases, "the worktree_routings section"
        ).items():
            steps.extend(
                (
                    role,
                    _text(step, "the worktree_routings section"),
                )
                for step in _list(names, "the worktree_routings section")
            )
        routings.append((name, steps))
    return {
        "boot_paths": boot_paths,
        "boot_files": boot_files,
        "budgets": budgets,
        "budget_sets": budget_sets,
        "budget_set_files": budget_set_files,
        "requires": requires,
        "components": components,
        "indexes": indexes,
        "gates": gates,
        "roles": roles,
        "routings": routings,
    }


def _check_routings(conn, routings: list) -> None:
    """The two families' statements of a routing, read together
    before anything is written: every step name names a unit,
    and a routing both families state carries the same sequence
    in both — a disagreement is refused here, stated, never
    silently carried (the verdict's precision; GR #3058 reads
    them together the same way)."""
    letters = {
        name.lower(): letter
        for letter, name in _rows(
            conn,
            f"SELECT letter, name FROM {schema.SCHEMA}.protocol_units",
        )
    }
    stated_here: dict[str, list[str]] = {}
    for name, steps in routings:
        sequence = []
        for _role, step in steps:
            letter = letters.get(step.lower())
            if letter is None:
                raise _refuse(
                    f"The routing {name} states the step {step!r}, "
                    "which names no protocol unit: the two "
                    "families' correspondence cannot be read, and "
                    "this act does not invent the letter."
                )
            sequence.append(letter)
        stated_here[name] = sequence
    for routing, in _rows(
        conn,
        f"SELECT name FROM {schema.SCHEMA}.protocol_routings",
    ):
        if routing not in stated_here:
            continue
        theirs = [
            unit
            for unit, in _rows(
                conn,
                f"""SELECT unit FROM {schema.SCHEMA}."""
                f"""protocol_routing_steps
                    WHERE routing = %s ORDER BY ordinal""",
                (routing,),
            )
        ]
        if theirs != stated_here[routing]:
            raise _refuse(
                f"The routing {routing} stands stated two ways: "
                f"the routes sections state "
                f"{', '.join(stated_here[routing])} and the "
                f"protocol family states {', '.join(theirs)}. "
                "The disagreement is a defect to file, not a tie "
                "this act breaks."
            )


def _restate_set(conn, table: str, columns: str, stated: list[tuple],
                 order: str) -> bool:
    """One table's whole row set, restated where it differs: the
    standing rows read, the stated set compared as data — as
    sets, since a set's rows carry their order in their ordinal
    column, not in the read's — and the table rewritten only
    where the two differ, in the stated order. Returns True
    where a write stood."""
    standing = _rows(
        conn,
        f"SELECT {columns} FROM {schema.SCHEMA}.{table} ORDER BY {order}",
    )
    if sorted(tuple(r) for r in standing) == sorted(
        tuple(r) for r in stated
    ):
        return False
    with conn.cursor() as cur:
        cur.execute(f"DELETE FROM {schema.SCHEMA}.{table}")
        if stated:
            cur.executemany(
                f"INSERT INTO {schema.SCHEMA}.{table} ({columns}) "
                f"VALUES ({', '.join(['%s'] * len(stated[0]))})",
                stated,
            )
    return True


def _restate_children(conn, table: str, parent_column: str,
                      parent: str, columns: str,
                      stated: list[tuple]) -> bool:
    """One child table's rows for a parent, restated where their
    set differs — the protocol act's form, under this family's
    parent columns. Returns True where a write stood."""
    standing = _rows(
        conn,
        f"SELECT {columns} FROM {schema.SCHEMA}.{table} "
        f"WHERE {parent_column} = %s ORDER BY ordinal",
        (parent,),
    )
    if [tuple(r) for r in standing] == [tuple(r) for r in stated]:
        return False
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {schema.SCHEMA}.{table} "
            f"WHERE {parent_column} = %s",
            (parent,),
        )
        if stated:
            cur.executemany(
                f"INSERT INTO {schema.SCHEMA}.{table} "
                f"({parent_column}, {columns}) VALUES (%s, "
                + ", ".join(["%s"] * len(columns.split(",")))
                + ")",
                [(parent, *row) for row in stated],
            )
    return True


def _restate_head(conn, table: str, key_column: str, key: str,
                  columns: str, stated: tuple) -> bool:
    """One head row, inserted where absent and updated where its
    fields differ. Returns True where a write stood."""
    standing = _rows(
        conn,
        f"SELECT {columns} FROM {schema.SCHEMA}.{table} "
        f"WHERE {key_column} = %s",
        (key,),
    )
    if standing and tuple(standing[0]) == tuple(stated):
        return False
    with conn.cursor() as cur:
        if not standing:
            cur.execute(
                f"INSERT INTO {schema.SCHEMA}.{table} "
                f"({key_column}, {columns}) VALUES (%s, "
                + ", ".join(["%s"] * len(stated))
                + ")",
                (key, *stated),
            )
        else:
            assignments = ", ".join(
                f"{c.strip()} = %s" for c in columns.split(",")
            )
            cur.execute(
                f"UPDATE {schema.SCHEMA}.{table} SET {assignments} "
                f"WHERE {key_column} = %s",
                (*stated, key),
            )
    return True


def _retire_heads(conn, table: str, key_column: str,
                  stated_keys: set, child_tables: tuple) -> int:
    """Head rows the stated form no longer carries, retired with
    their children — the typed tables state what the documents
    state, and a head the documents retired does not stand as a
    lookup row over a corpus that no longer carries it."""
    retired = 0
    for (key,) in _rows(
        conn, f"SELECT {key_column} FROM {schema.SCHEMA}.{table}"
    ):
        if key in stated_keys:
            continue
        with conn.cursor() as cur:
            for child_table, child_column in child_tables:
                cur.execute(
                    f"DELETE FROM {schema.SCHEMA}.{child_table} "
                    f"WHERE {child_column} = %s",
                    (key,),
                )
            cur.execute(
                f"DELETE FROM {schema.SCHEMA}.{table} "
                f"WHERE {key_column} = %s",
                (key,),
            )
        retired += 1
    return retired


def populate(conn) -> dict:
    """Write the stated form whole, in the caller's transaction:
    the doors with their systems and jobs, the boot declarations,
    the worktree roles and routings, the file components, the
    gates, and the indexes — derived from the current fact
    documents and restated only where they differ, so a second
    run over a standing population writes nothing. The triage
    weights table is untouched: its home stands, and this act's
    stated form carries no weights. Returns the counts of what
    the act did."""
    doors = _derive_doors(conn)
    main = _derive_main(conn)
    _check_routings(conn, main["routings"])
    counts = {
        "doors": 0, "door_children": 0, "boot": 0, "roles": 0,
        "role_children": 0, "routings": 0, "routing_steps": 0,
        "components": 0, "gates": 0, "indexes": 0,
    }
    # Doors: heads first (their children reference them), then
    # each door's sets, then the retirements.
    for door in doors:
        if _restate_head(
            conn, "routes_doors", "door", door["door"],
            "piece_id, file, read_when, level, owner",
            (door["piece_id"], door["file"], door["read_when"],
             LEVEL, OWNER),
        ):
            counts["doors"] += 1
    for door in doors:
        if _restate_children(
            conn, "routes_door_systems", "door", door["door"],
            "system, ordinal",
            [(system, i) for i, system in enumerate(door["systems"])],
        ):
            counts["door_children"] += 1
        if _restate_children(
            conn, "routes_door_jobs", "door", door["door"],
            "job, path, ordinal",
            [(job, path, i) for i, (job, path) in enumerate(door["jobs"])],
        ):
            counts["door_children"] += 1
    counts["doors"] += _retire_heads(
        conn, "routes_doors", "door", {d["door"] for d in doors},
        (("routes_door_systems", "door"), ("routes_door_jobs", "door")),
    )
    # The boot declarations and the singleton families restate
    # as whole sets.
    if _restate_set(
        conn, "routes_boot_paths", "surface, path",
        sorted(main["boot_paths"]), "surface",
    ):
        counts["boot"] += 1
    if _restate_set(
        conn, "routes_boot_files", "surface, file, ordinal",
        sorted(main["boot_files"]), "surface, ordinal",
    ):
        counts["boot"] += 1
    if _restate_set(
        conn, "routes_boot_budgets", "file, bytes",
        sorted(main["budgets"]), "file",
    ):
        counts["boot"] += 1
    if _restate_set(
        conn, "routes_boot_budget_sets", "name, bytes",
        sorted(main["budget_sets"]), "name",
    ):
        counts["boot"] += 1
    if _restate_set(
        conn, "routes_boot_budget_set_files", "set_name, file, ordinal",
        sorted(main["budget_set_files"]), "set_name, ordinal",
    ):
        counts["boot"] += 1
    if _restate_set(
        conn, "routes_requires", "surface, file, ordinal",
        sorted(main["requires"]), "surface, ordinal",
    ):
        counts["boot"] += 1
    # Roles and routings: heads, then children, then retirements
    # (a routing step names its role, so the roles stand first).
    for role, _units, _files in main["roles"]:
        if _restate_head(
            conn, "routes_worktree_roles", "role", role,
            "level, owner", (LEVEL, OWNER),
        ):
            counts["roles"] += 1
    for role, units, files in main["roles"]:
        if _restate_children(
            conn, "routes_worktree_role_units", "role", role,
            "unit, ordinal",
            [(unit, i) for i, unit in enumerate(units)],
        ):
            counts["role_children"] += 1
        if _restate_children(
            conn, "routes_worktree_role_files", "role", role,
            "file, ordinal",
            [(file, i) for i, file in enumerate(files)],
        ):
            counts["role_children"] += 1
    for name, _steps in main["routings"]:
        if _restate_head(
            conn, "routes_worktree_routings", "name", name,
            "level, owner", (LEVEL, OWNER),
        ):
            counts["routings"] += 1
    for name, steps in main["routings"]:
        if _restate_children(
            conn, "routes_worktree_routing_steps", "routing", name,
            "role, step, ordinal",
            [(role, step, i) for i, (role, step) in enumerate(steps)],
        ):
            counts["routing_steps"] += 1
    counts["routings"] += _retire_heads(
        conn, "routes_worktree_routings", "name",
        {name for name, _steps in main["routings"]},
        (("routes_worktree_routing_steps", "routing"),),
    )
    counts["roles"] += _retire_heads(
        conn, "routes_worktree_roles", "role",
        {role for role, _u, _f in main["roles"]},
        (
            ("routes_worktree_role_units", "role"),
            ("routes_worktree_role_files", "role"),
        ),
    )
    # File components: the component set is its paths' keys, and
    # the paths reference their component — the two tables
    # restate together, paths compared per component and the
    # pair rewritten whole where either side differs, children
    # deleted before their heads.
    components_stated = sorted(
        component for component, _paths in main["components"]
    )
    components_standing = [
        r[0]
        for r in _rows(
            conn,
            f"SELECT component FROM {schema.SCHEMA}."
            f"routes_file_components ORDER BY component",
        )
    ]
    paths_differ = components_stated != components_standing
    if not paths_differ:
        for component, paths in main["components"]:
            standing_paths = _rows(
                conn,
                f"""SELECT path, ordinal FROM {schema.SCHEMA}."""
                f"""routes_file_component_paths
                    WHERE component = %s ORDER BY ordinal""",
                (component,),
            )
            if [tuple(r) for r in standing_paths] != [
                (path, i) for i, path in enumerate(paths)
            ]:
                paths_differ = True
                break
    if paths_differ:
        with conn.cursor() as cur:
            cur.execute(
                f"DELETE FROM {schema.SCHEMA}."
                f"routes_file_component_paths"
            )
            cur.execute(
                f"DELETE FROM {schema.SCHEMA}.routes_file_components"
            )
            cur.executemany(
                f"INSERT INTO {schema.SCHEMA}.routes_file_components "
                f"(component) VALUES (%s)",
                [(c,) for c in components_stated],
            )
            cur.executemany(
                f"INSERT INTO {schema.SCHEMA}."
                f"routes_file_component_paths (component, path, ordinal) "
                f"VALUES (%s, %s, %s)",
                [
                    (component, path, i)
                    for component, paths in main["components"]
                    for i, path in enumerate(paths)
                ],
            )
        counts["components"] += 1
    if _restate_set(
        conn, "routes_gates", "gate, file, when_text",
        sorted(main["gates"]), "gate",
    ):
        counts["gates"] += 1
    if _restate_set(
        conn, "routes_indexes", "topic, path",
        sorted(main["indexes"]), "topic",
    ):
        counts["indexes"] += 1
    return counts


def read_door(conn, door: str) -> dict | None:
    """One door read back from the typed rows alone: its piece,
    file, read-when, level and owner, its systems in order, and
    its jobs as (job, path) pairs in order. None where the door
    does not stand."""
    rows = _rows(
        conn,
        f"""SELECT d.door, p.path, d.file, d.read_when, d.level,
                   d.owner
            FROM {schema.SCHEMA}.routes_doors d
            JOIN {schema.SCHEMA}.pieces p ON p.id = d.piece_id
            WHERE d.door = %s""",
        (door,),
    )
    if not rows:
        return None
    name, piece, file, read_when, level, owner = rows[0]
    return {
        "door": name,
        "piece": piece,
        "file": file,
        "read_when": read_when,
        "level": level,
        "owner": owner,
        "systems": [
            r[0]
            for r in _rows(
                conn,
                f"""SELECT system FROM {schema.SCHEMA}."""
                f"""routes_door_systems
                    WHERE door = %s ORDER BY ordinal""",
                (door,),
            )
        ],
        "jobs": [
            {"job": r[0], "path": r[1]}
            for r in _rows(
                conn,
                f"""SELECT job, path FROM {schema.SCHEMA}."""
                f"""routes_door_jobs
                    WHERE door = %s ORDER BY ordinal""",
                (door,),
            )
        ],
    }


def lookup_door_job(conn, door: str, job: str | None = None) -> dict | None:
    """The card's acceptance read: a door/job lookup answering
    from the typed rows alone — no document parsed, no section
    read. With a job named, the answer is that job's row (its
    door's file and read-when beside it); without one, the
    door's whole record. None where the door — or the job —
    does not stand."""
    record = read_door(conn, door)
    if record is None or job is None:
        return record
    for entry in record["jobs"]:
        if entry["job"] == job:
            return {
                "door": record["door"],
                "job": entry["job"],
                "path": entry["path"],
                "file": record["file"],
                "read_when": record["read_when"],
            }
    return None


def read_routes(conn) -> dict:
    """The family read back whole, for the population's record:
    every door with its sets, the boot declarations, the roles
    and routings with their children, the components, gates,
    indexes, and the triage weights as they stand."""
    return {
        "doors": [
            read_door(conn, r[0])
            for r in _rows(
                conn,
                f"SELECT door FROM {schema.SCHEMA}.routes_doors "
                f"ORDER BY door",
            )
        ],
        "boot_paths": [
            {"surface": r[0], "path": r[1]}
            for r in _rows(
                conn,
                f"SELECT surface, path FROM {schema.SCHEMA}."
                f"routes_boot_paths ORDER BY surface",
            )
        ],
        "boot_files": [
            {"surface": r[0], "file": r[1]}
            for r in _rows(
                conn,
                f"SELECT surface, file FROM {schema.SCHEMA}."
                f"routes_boot_files ORDER BY surface, ordinal",
            )
        ],
        "boot_budgets": [
            {"file": r[0], "bytes": r[1]}
            for r in _rows(
                conn,
                f"SELECT file, bytes FROM {schema.SCHEMA}."
                f"routes_boot_budgets ORDER BY file",
            )
        ],
        "boot_budget_sets": [
            {
                "name": r[0],
                "bytes": r[1],
                "files": [
                    f[0]
                    for f in _rows(
                        conn,
                        f"""SELECT file FROM {schema.SCHEMA}."""
                        f"""routes_boot_budget_set_files
                            WHERE set_name = %s ORDER BY ordinal""",
                        (r[0],),
                    )
                ],
            }
            for r in _rows(
                conn,
                f"SELECT name, bytes FROM {schema.SCHEMA}."
                f"routes_boot_budget_sets ORDER BY name",
            )
        ],
        "requires": [
            {"surface": r[0], "file": r[1]}
            for r in _rows(
                conn,
                f"SELECT surface, file FROM {schema.SCHEMA}."
                f"routes_requires ORDER BY surface, ordinal",
            )
        ],
        "roles": [
            {
                "role": r[0],
                "level": r[1],
                "owner": r[2],
                "units": [
                    u[0]
                    for u in _rows(
                        conn,
                        f"""SELECT unit FROM {schema.SCHEMA}."""
                        f"""routes_worktree_role_units
                            WHERE role = %s ORDER BY ordinal""",
                        (r[0],),
                    )
                ],
                "files": [
                    f[0]
                    for f in _rows(
                        conn,
                        f"""SELECT file FROM {schema.SCHEMA}."""
                        f"""routes_worktree_role_files
                            WHERE role = %s ORDER BY ordinal""",
                        (r[0],),
                    )
                ],
            }
            for r in _rows(
                conn,
                f"SELECT role, level, owner FROM {schema.SCHEMA}."
                f"routes_worktree_roles ORDER BY role",
            )
        ],
        "routings": [
            {
                "name": r[0],
                "level": r[1],
                "owner": r[2],
                "steps": [
                    {"role": s[0], "step": s[1]}
                    for s in _rows(
                        conn,
                        f"""SELECT role, step FROM {schema.SCHEMA}."""
                        f"""routes_worktree_routing_steps
                            WHERE routing = %s ORDER BY ordinal""",
                        (r[0],),
                    )
                ],
            }
            for r in _rows(
                conn,
                f"SELECT name, level, owner FROM {schema.SCHEMA}."
                f"routes_worktree_routings ORDER BY name",
            )
        ],
        "components": [
            {
                "component": r[0],
                "paths": [
                    p[0]
                    for p in _rows(
                        conn,
                        f"""SELECT path FROM {schema.SCHEMA}."""
                        f"""routes_file_component_paths
                            WHERE component = %s ORDER BY ordinal""",
                        (r[0],),
                    )
                ],
            }
            for r in _rows(
                conn,
                f"SELECT component FROM {schema.SCHEMA}."
                f"routes_file_components ORDER BY component",
            )
        ],
        "gates": [
            {"gate": r[0], "file": r[1], "when": r[2]}
            for r in _rows(
                conn,
                f"SELECT gate, file, when_text FROM {schema.SCHEMA}."
                f"routes_gates ORDER BY gate",
            )
        ],
        "indexes": [
            {"topic": r[0], "path": r[1]}
            for r in _rows(
                conn,
                f"SELECT topic, path FROM {schema.SCHEMA}."
                f"routes_indexes ORDER BY topic",
            )
        ],
        "triage_weights": [
            {"repo": r[0], "weight": r[1], "level": r[2], "owner": r[3]}
            for r in _rows(
                conn,
                f"SELECT repo, weight, level, owner FROM "
                f"{schema.SCHEMA}.routes_triage_weights ORDER BY repo",
            )
        ],
    }
