from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.doclayout import tree_path
from . import dbrows
from .format import CM_MAP_REL, Row, posix
from .cm_rows import CM_STATUSES, parse_cm_rows
from .loading import _MapUnreadable, _RowsRefused, _coverage, _load_rows, _missing_map, _refused_map, _unreadable_map, map_source_rel
from .paths import _parent, listed_file_paths
from .live import live_code


def unplaceable_scripts(
    rows: list[Row], unmapped: list[str], roots: list[str]
) -> list[str]:
    """The unmapped scripts the landing sync cannot place: no row
    lists a file in the script's folder, so that folder is claimed
    by no system and the script's place is authored, not derived —
    the sync leaves exactly these standing ("a new system's row
    is authored, not derived", codemapsync's own words). An
    unmapped script in a claimed folder is the sync's derivable
    input, and one sitting in a code root itself is upkeep among
    the rows that live beneath that root; one in an unclaimed
    folder below the roots never reconciles, so the check fails
    it (issue #1007), as it fails a duplicate."""
    per_row = {row.index: listed_file_paths([row]) for row in rows}
    out: list[str] = []
    for script in unmapped:
        parent = _parent(posix(script))
        if parent in roots:
            continue
        if not any(
            _parent(p) == parent
            for row in rows
            for p in per_row[row.index]
        ):
            out.append(script)
    return out


def ambiguous_scripts(
    rows: list[Row], unmapped: list[str]
) -> list[tuple[str, list[str]]]:
    """The unmapped scripts the landing sync cannot place either:
    their folder is claimed by more than one row (the same
    candidate computation codemapsync's plan makes), so which row
    owns the file is a decision, and the sync leaves the script
    standing with the rows named ("the owner is a decision").
    The check fails these too (issue #2021), as it fails a
    duplicate: a decision the sync cannot take is named here,
    before it lands — calling it a regeneration note instead
    certified a placement the machinery never makes, and the
    file stood unmapped landing after landing."""
    per_row = {row.index: listed_file_paths([row]) for row in rows}
    out: list[tuple[str, list[str]]] = []
    for script in unmapped:
        parent = _parent(posix(script))
        candidates = [
            row.system
            for row in rows
            if any(_parent(p) == parent for p in per_row[row.index])
        ]
        if len(candidates) > 1:
            out.append((script, candidates))
    return out


def build_cm_check(root: Path) -> Found:
    """Judge a tree's CM- codemap (issue #1473): the
    design/codemap.md table in its own grammar — row shape,
    the CM- ID form, the status vocabulary, duplicate IDs.
    The grammar's Code column is prose by its own rule, so
    there is no tick diff to run: the check reports the
    rows it read and refuses a malformed row by name."""
    if not root.is_dir():
        return _missing_root(root, "a code-map check")
    path = tree_path(root, CM_MAP_REL)
    try:
        text = docio.read_text(path).text
    except (OSError, UnicodeDecodeError) as exc:
        return Found(
            lines=[
                f"The codemap at {CM_MAP_REL} under {root} is not "
                f"readable UTF-8 text: {exc}",
                "The codemap is a hand-authored markdown file; "
                "re-save it as UTF-8 and try again.",
                "Nothing was read or changed.",
            ],
            status="FAIL",
            fields={
                "action": "check", "found": 0,
                "error": "unreadable-cm-codemap",
            },
        )
    rows, problems = parse_cm_rows(text)
    lines = [
        f"# code-map check: {CM_MAP_REL} (the CM- grammar)",
        f"root: {root}",
        "measure: the CM table's own form — five cells a row, "
        "the `CM-<area>-<name>` ID form, the status vocabulary "
        "(planned, active, retired), no ID twice; the Code "
        "column is prose by the grammar's own rule and is not "
        "tick-diffed",
    ]
    if problems:
        lines += problems
        lines.append(
            "the CM table is judged in its own grammar: a "
            "malformed row is a named refusal, not silence — "
            "correct the row and re-run"
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "action": "check", "found": 0, "rows": len(rows),
                "error": "malformed-cm-codemap",
            },
        )
    counts = {
        status: sum(1 for r in rows if r.status == status)
        for status in CM_STATUSES
    }
    lines.append(
        f"rows: {len(rows)} — planned {counts['planned']}, "
        f"active {counts['active']}, retired {counts['retired']}"
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "action": "check", "found": 1, "rows": len(rows),
            "grammar": "cm",
        },
    )


def build_check(root: Path) -> Found:
    """Diff the tree's live code files (.gd, .py) against the map's ticks."""
    found, _unplaceable, _ambiguous = build_check_sets(root)
    return found


def build_check_sets(
    root: Path,
) -> tuple[Found, frozenset, frozenset]:
    """``build_check`` with the drift sets it judged beside the
    Found: the unplaceable scripts (an UNMAPPED finding in a
    folder no row claims) and the ambiguous scripts (an
    UNMAPPED finding in a folder two rows claim), as path sets.
    The command boundary shapes its served body from these
    (codemap/bodyform.py, issue #2720); the Found itself —
    lines and fields — is the machine record and stands whole
    for the API's readers. Every refusal and the CM-grammar
    form return with both sets empty.

    The authored side is the design database where it stands
    for the tree (GR #3066, the reversal): the typed rows at
    current standing, composed by the design database's own
    read and taken through the standing parse — the database
    is the authored side, the tree the checked side. Where
    no database stands (no DSN, the database dark, the family
    unpopulated, the tree's head differing from the
    database's — CI among them), the file form answers whole,
    as it answers for every family act since GR #3065, and
    its refusals stand whole. The header names the authored
    side's source and the fields carry it ({source: database}
    on the database path, GR #3064's settled form)."""
    if not root.is_dir():
        return _missing_root(root, "a code-map check"), frozenset(), frozenset()
    try:
        # The database form first (GR #3065's seam, as the row
        # and sweep reads stand on): the seam never refuses —
        # every leg's failure is None and the file form
        # answers, with its own refusals, below.
        db_loaded = dbrows.load_rows(root)
        loaded = db_loaded or _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "check", str(exc)), frozenset(), frozenset()
    except _RowsRefused as exc:
        return _refused_map(root, "check", str(exc)), frozenset(), frozenset()
    if loaded is None:
        if (tree_path(root, CM_MAP_REL)).is_file():
            return build_cm_check(root), frozenset(), frozenset()
        return _missing_map(root, "check"), frozenset(), frozenset()
    rows, _text = loaded
    source = "database" if db_loaded else "file"
    source_label = (
        "the design database (codemap rows)"
        if db_loaded
        else map_source_rel(root)
    )
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                f"# code-map check: {source_label}",
                f"root: {root}",
                "design/routes.yaml declares the code roots this check "
                f"diffs against, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={
                "action": "check", "found": 0,
                "error": "code-roots-unreadable", "source": source,
            },
        ), frozenset(), frozenset()
    scripts = live_code(root, roots)
    unmapped, missing, dupes = _coverage(rows, scripts, root)
    unplaceable = unplaceable_scripts(rows, unmapped, roots)
    ambiguous = ambiguous_scripts(rows, unmapped)
    mapped = len(scripts) - len(unmapped)
    roots_label = ", ".join(r + "/" for r in roots)
    lines = [
        f"# code-map check: {source_label}",
        f"root: {root}",
        f"rows: {len(rows)}  scripts: {len(scripts)}  mapped: {mapped}",
        f"measure: live code .gd/.py ({roots_label}) vs code-map ticks; "
        "a script is covered by its exact listed path or a folder tick "
        "above it; a script in two rows is a duplicate",
    ]
    lines += [f"UNMAPPED {s}" for s in unmapped]
    lines += [f"MISSING {p}" for p in missing]
    lines += [f"DUPLICATE {s} rows={' | '.join(owners)}" for s, owners in dupes.items()]
    lines += [
        f"AMBIGUOUS {s} rows={' | '.join(owners)}"
        for s, owners in ambiguous
    ]
    # UNMAPPED in a folder exactly one row claims and MISSING
    # are derived from the tree, so they are the landing
    # regeneration's input, named here as notes — never this
    # check's failure (issue #734). A DUPLICATE is a decision
    # the sync cannot take, so it still fails, with its remedy.
    # An UNMAPPED script in a folder no row claims is the same
    # species — the sync leaves it standing, its row authored,
    # not derived — so it fails too (issue #1007): a whole
    # system the map does not name must stand in a landing's
    # way here, not pass as a note forever. An UNMAPPED script
    # in a folder more than one row claims is the same species
    # again (issue #2021) — the sync leaves it standing with
    # the rows named, so it fails here with the rows named,
    # not as a note certifying a placement that never happens.
    failed = bool(dupes) or bool(unplaceable) or bool(ambiguous)
    not_derivable = {s for s in unplaceable} | {s for s, _o in ambiguous}
    derivable = [s for s in unmapped if s not in not_derivable]
    if derivable or missing:
        lines.append(
            "note: the UNMAPPED lines above whose folder exactly "
            "one row claims, and the MISSING lines, are regeneration "
            "notes, not failures — the map's tick coverage "
            "derives from the tree, and the sync "
            "(`gameright doc code-map sync`, run at the Pages "
            "publish and on demand) reconciles them mechanically "
            "in the render; `code-map patch` by hand only to "
            "place a file in a different row than its folder's owner"
        )
    if unplaceable:
        folders = sorted({_parent(posix(s)) for s in unplaceable})
        lines.append(
            "next: UNMAPPED -> the "
            f"{len(unplaceable)} script(s) above in folders no row "
            f"claims ({', '.join(folders)}) cannot be placed by "
            "the landing sync — a new system's row is authored, "
            "not derived (the author-code-map-row skill) — so "
            "they are named here, before they land"
        )
    if dupes:
        lines.append(
            "next: DUPLICATE -> keep one row, `--remove` it from the "
            "others (name it there without backticks) — which row "
            "owns the file is a decision the landing sync leaves "
            "standing, so it is named here, before it lands"
        )
    if ambiguous:
        lines.append(
            "next: AMBIGUOUS -> the "
            f"{len(ambiguous)} script(s) above sit in folders "
            "claimed by more than one row (the rows are named on "
            "their AMBIGUOUS lines) — the landing sync leaves "
            "them standing because which row owns the file is a "
            "decision, so place each one with `code-map patch` "
            "into its owning row, before it lands"
        )
    fields = {
        "action": "check",
        "source": source,
        "rows": len(rows),
        "scripts": len(scripts),
        "mapped": mapped,
        "unmapped": len(unmapped),
        "unplaceable": len(unplaceable),
        "ambiguous": len(ambiguous),
        "missing": len(missing),
        "duplicate": len(dupes),
        "roots": ",".join(roots),
        "found": 1,
    }
    if not scripts and not failed:
        # The live half of the diff examined nothing: a PASS here
        # would be vacuous. Report it plainly instead (issue #64).
        lines += [
            f"no live code files (.gd or .py) under the code roots "
            f"({roots_label}): "
            "the UNMAPPED half of this check examined nothing, so this "
            "is not a PASS.",
            "If the project keeps its scripts elsewhere, declare "
            "code_roots in design/routes.yaml (a top-level list of "
            "tree-relative directories); without a declaration the "
            "roots are scripts/ and tools/data/.",
        ]
        return (
            Found(lines=lines, status="INFO", fields=fields),
            frozenset(unplaceable),
            frozenset(s for s, _owners in ambiguous),
        )
    return (
        Found(
            lines=lines,
            status="FAIL" if failed else "PASS",
            fields=fields,
        ),
        frozenset(unplaceable),
        frozenset(s for s, _owners in ambiguous),
    )
