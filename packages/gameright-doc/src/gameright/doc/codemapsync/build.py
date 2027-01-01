from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, code_roots
from gameright.core.found.codemaprows import (
    codemap_fragments_stand,
    compose_rows_fragments,
    read_codemap_fragments,
)
from .. import docio
from ..codemap import dbrows
from ..codemap.paths import _iter_ticks
from ..codemap import (
    MAP_REL,
    Row,
    _coverage,
    _missing_map,
    _parent,
    _rewrite_row_line,
    _unreadable_map,
    add_path,
    format_row,
    listed_file_paths,
    live_code,
    map_source_path,
    map_source_rel,
    parse_rows,
    posix,
    remove_path,
)
from .plan import _plan


def _collapse_doubled_rows(
    rows: list[Row], text: str
) -> tuple[list[Row], str, list[str]]:
    """The source-pure row set: (rows, text, collapsed systems).

    The derivation reads the authored row set, never the
    file's line multiplicity (GR #2027, DD #2882): a merge
    keeping both copies of one row leaves it standing twice.
    Rows sharing a system name are one row (GR #2052) — the
    grammar refuses a name standing twice — so the copies
    collapse, as the union of their live cells in
    first-standing tick order, into the first copy's line;
    the rows re-parse from the collapsed text. Ticks are
    placed by ``add_path``'s own rules, so a tick one copy
    lacks stands healed in; the first copy's prose stands.
    Distinct systems sharing a file stand untouched.
    """
    groups: dict[str, list[Row]] = {}
    for row in rows:
        groups.setdefault(row.system, []).append(row)
    doubled = [c for c in groups.values() if len(c) > 1]
    if not doubled:
        return rows, text, []
    lines, drop, names = text.splitlines(), set(), []
    for copies in doubled:
        first, live = copies[0], copies[0].live
        for copy in copies[1:]:
            for _m, _t, path in _iter_ticks(copy.live):
                live = add_path(live, path)[0]
            drop.add(copy.index)
        if live != first.live:
            lines[first.index] = format_row(first.system, live)
        names.append(first.system)
    new_text = "\n".join(
        line for i, line in enumerate(lines) if i not in drop)
    if text.endswith("\n"):
        new_text += "\n"
    return parse_rows(new_text), new_text, names


def build_sync(root: Path, *, dry_run: bool = False) -> Found:
    """Reconcile the map's ticks with the tree's live code files."""
    fields0: dict = {
        "action": "sync", "added": 0, "removed": 0, "standing": 0,
        "duplicate": 0, "changed": 0, "deduped": 0, "dry_run": dry_run,
    }
    if not root.is_dir():
        return _missing_root(root, "a code-map sync")
    path = map_source_path(root)
    if not path.is_file():
        found = _missing_map(root, "sync")
        found.fields = {**fields0, "found": 0, "error": "missing-code-map"}
        return found
    try:
        doc = docio.read_text(path)
    except (OSError, UnicodeDecodeError) as exc:
        found = _unreadable_map(root, "sync", str(exc))
        found.fields = {**fields0, "found": 0, "error": "unreadable-code-map"}
        return found
    text = doc.text
    loaded = dbrows.load_rows(root)
    if loaded is not None:
        # The database form (GR #3065): where the design
        # database stands for this tree, the rows the sync
        # reconciles are its typed rows, rendered; the
        # derivation against the live tree below is unchanged,
        # and the sync's write stays the render alone.
        text = loaded[1]
    elif codemap_fragments_stand(root):
        # The sync composes the rows it reconciles (GR #2493);
        # its write stays the render alone, as the split's
        # form already stood.
        fragments, problem = read_codemap_fragments(root)
        if not problem:
            text, problem = compose_rows_fragments(text, fragments)
        if problem:
            return Found(
                lines=[
                    f"# code-map sync: {MAP_REL}",
                    f"root: {root}",
                    problem,
                    "Nothing was written.",
                ],
                status="FAIL",
                fields={**fields0, "found": 0, "error": "rows-refused"},
            )
    rows = parse_rows(text)
    rows, text, deduped = _collapse_doubled_rows(rows, text)
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                f"# code-map sync: {MAP_REL}",
                f"root: {root}",
                "design/routes.yaml declares the code roots this sync "
                f"reconciles against, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was written.",
            ],
            status="FAIL",
            fields={**fields0, "found": 0, "error": "code-roots-unreadable"},
        )
    scripts = live_code(root, roots)
    unmapped, missing, dupes = _coverage(rows, scripts, root)
    removals, additions, standing = _plan(rows, unmapped, missing)

    new_live = {row.index: row.live for row in rows}
    removed_done: list[tuple[Row, str]] = []
    for row, p in removals:
        live, resolved, action = remove_path(new_live[row.index], p)
        if action == "removed":
            new_live[row.index] = live
            removed_done.append((row, resolved))
        else:
            standing.append((
                p,
                f"listed in {row.system} but its tick could not be "
                "dropped mechanically",
            ))
    added_done: list[tuple[Row, str]] = []
    for row, script in additions:
        live, _token, action = add_path(new_live[row.index], script)
        if action == "added":
            new_live[row.index] = live
            added_done.append((row, script))
        else:
            standing.append((
                script,
                f"its name is already listed in {row.system} under "
                "another path — exact coverage is the check's law, "
                "so the row choice is a decision",
            ))

    new_text = text
    changed_rows = [r for r in rows if new_live[r.index] != r.live]
    for row in changed_rows:
        new_text = _rewrite_row_line(
            new_text, row.index, format_row(row.system, new_live[row.index])
        )

    # Verify before reporting: re-diff the reconciled map. What
    # remains must be exactly the plan's standing items plus the
    # duplicates — any other derivable finding left behind is
    # this sync's defect, and nothing is written over it.
    rows2 = parse_rows(new_text)
    unmapped2, missing2, dupes2 = _coverage(rows2, scripts, root)
    standing_paths = {p for p, _reason in standing}
    residue = [s for s in unmapped2 if s not in standing_paths]
    if residue or missing2 or set(dupes2) != set(dupes):
        lines = [
            f"# code-map sync: {MAP_REL}",
            f"root: {root}",
            "the reconciliation did not take — after the planned "
            "changes the map still shows derivable findings:",
        ]
        lines += [f"UNMAPPED {s}" for s in residue]
        lines += [f"MISSING {p}" for p in missing2]
        lines.append("Nothing was written; the map stands as it was.")
        return Found(
            lines=lines, status="FAIL",
            fields={**fields0, "found": 1, "error": "sync-did-not-take"},
        )

    # The write target is the map itself (MAP_REL): where the
    # tree carries the source/render split, the rows file was
    # the read and this write is the render's materialization
    # — owed even when no row changed, if the render does not
    # stand yet; where it does not, read and write are the
    # one file, maintained in place as they always were.
    out_path = root / MAP_REL
    written = bool(changed_rows or deduped) or (
        path != out_path and not out_path.is_file()
    )
    if written and not dry_run:
        if not new_text.endswith("\n"):
            new_text += "\n"  # patch's write ensures a trailing newline
        docio.write_text(out_path, new_text, eol=doc.eol, bom=doc.bom)

    standing_total = len(standing) + len(dupes)
    lines = [
        f"# code-map sync: {MAP_REL}",
        f"root: {root}",
        f"rows: {len(rows)}  scripts: {len(scripts)}  "
        f"added: {len(added_done)}  removed: {len(removed_done)}  "
        f"standing: {standing_total}",
        "measure: reconcile the map's ticks with the live tree — "
        "a missing tick is removed, an unmapped file joins the "
        "one row listing its folder's files; the rest stand",
    ]
    lines += [
        f"collapsed: {system} — the row stood twice; the "
        "copies collapse to the union of their live cells "
        "in the first copy's line (GR #2052)"
        for system in deduped
    ]
    lines += [f"added: {s} -> {row.system}" for row, s in added_done]
    lines += [f"removed: {p} (from {row.system})" for row, p in removed_done]
    lines += [f"standing: {p} — {reason}" for p, reason in standing]
    lines += [
        f"standing: DUPLICATE {s} rows={' | '.join(owners)} — "
        "which row owns it is a decision"
        for s, owners in dupes.items()
    ]
    if dry_run and written:
        lines.append("dry run: nothing was written")
    elif written:
        lines.append(f"map written: {MAP_REL}")
    else:
        lines.append("the map already stands reconciled: nothing was written")
    fields = {
        **fields0,
        "found": 1,
        "added": len(added_done),
        "removed": len(removed_done),
        "standing": standing_total,
        "duplicate": len(dupes),
        "deduped": len(deduped),
        "changed": int(written),
    }
    if not scripts and not removed_done and not standing_total:
        # Nothing live to reconcile and nothing reconciled: a PASS
        # would be vacuous, as check's is (issue #64).
        lines.append(
            "no live code files (.gd or .py) under the code roots: "
            "the sync examined nothing, so this is not a PASS."
        )
        return Found(lines=lines, status="INFO", fields=fields)
    return Found(
        lines=lines,
        status="INFO" if standing_total else "PASS",
        fields=fields,
    )
