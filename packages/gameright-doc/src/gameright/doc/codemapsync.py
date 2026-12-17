"""``gameright doc code-map sync``: the code map's landing
regeneration (issue #734).

The map's rows are authored — a system's name and its job are
decisions — but its tick coverage is derived content: which
files exist and which row's folder they live in is a pure
function of the tree, and derived content carries no decisions,
so it pays no adjudication (issue #731). Until this build, a
structure-moving PR hand-carried the map and two such PRs in
flight conflicted over the one shared file. Now upkeep is
machine-carried:

- a MISSING tick (a listed file that no longer exists) is
  removed from its row;
- an UNMAPPED file (a live file no row covers) joins the one
  row that lists files in its folder, placed by codemap's own
  ``add_path`` rules — the folder's owner row is a derivation,
  not a choice;
- what only a decision can settle is left standing, named:
  a DUPLICATE (which row owns a file is authored intent), a
  file whose folder no row claims or two rows claim, a file
  whose name another row already lists under a different path
  (exact coverage is the check's law, issue #147, so the loose
  name-match never silently places it).

The sync verifies its own reconciliation before it reports:
the rewritten map is re-parsed and re-diffed, and a derivable
finding left behind is the sync's defect, reported as a FAIL.
It is idempotent: a second sync over a reconciled tree changes
nothing. The landing machinery runs it — the auto-render on
push to the default branch (cisetup's RENDER_COMMANDS) and the
watcher's reconcile act when a merge conflicts on the map —
and ``doc code-map check`` names its derivable findings as
this sync's input instead of taxing a PR for them. The authored
remainder (a new system's row, a duplicate's owner) is the
author-code-map-row skill's province, not this module's —
and since issue #1007 the check fails that remainder at PR
time: an unmapped script in a folder no row claims is named
there as a failure, before it can land, because this sync can
never derive its place.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found, _missing_root, code_roots

from . import docio
from .codemap import (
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
    parse_rows,
    posix,
    remove_path,
)


def _plan(
    rows: list[Row], unmapped: list[str], missing: list[str]
) -> tuple[list[tuple[Row, str]], list[tuple[Row, str]], list[tuple[str, str]]]:
    """The reconciliation plan: (removals, additions, standing).
    Pure — the caller applies the plan to the rows' cells."""
    per_row = {row.index: listed_file_paths([row]) for row in rows}
    removals = [
        (row, p) for p in missing for row in rows if p in per_row[row.index]
    ]
    additions: list[tuple[Row, str]] = []
    standing: list[tuple[str, str]] = []
    for script in unmapped:
        parent = _parent(posix(script))
        candidates = [
            row
            for row in rows
            if any(_parent(p) == parent for p in per_row[row.index])
        ]
        if len(candidates) == 1:
            additions.append((candidates[0], script))
        elif not rows:
            standing.append((
                script,
                "the map has no rows — the first row is hand-authored, "
                "and sync maintains rows that exist",
            ))
        elif not candidates:
            standing.append((
                script,
                f"no row lists a file in {parent}/ — a new "
                "system's row is authored, not derived",
            ))
        else:
            names = ", ".join(r.system for r in candidates)
            standing.append((
                script,
                f"rows {names} all list files in {parent}/ — "
                "the owner is a decision",
            ))
    return removals, additions, standing


def build_sync(root: Path, *, dry_run: bool = False) -> Found:
    """Reconcile the map's ticks with the tree's live code files."""
    fields0: dict = {
        "action": "sync", "added": 0, "removed": 0, "standing": 0,
        "duplicate": 0, "changed": 0, "dry_run": dry_run,
    }
    if not root.is_dir():
        return _missing_root(root, "a code-map sync")
    path = root / MAP_REL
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
    rows = parse_rows(text)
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

    if changed_rows and not dry_run:
        if not new_text.endswith("\n"):
            new_text += "\n"  # patch's write ensures a trailing newline
        docio.write_text(path, new_text, eol=doc.eol, bom=doc.bom)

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
    lines += [f"added: {s} -> {row.system}" for row, s in added_done]
    lines += [f"removed: {p} (from {row.system})" for row, p in removed_done]
    lines += [f"standing: {p} — {reason}" for p, reason in standing]
    lines += [
        f"standing: DUPLICATE {s} rows={' | '.join(owners)} — "
        "which row owns it is a decision"
        for s, owners in dupes.items()
    ]
    if dry_run and changed_rows:
        lines.append("dry run: nothing was written")
    elif changed_rows:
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
        "changed": int(bool(changed_rows)),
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
