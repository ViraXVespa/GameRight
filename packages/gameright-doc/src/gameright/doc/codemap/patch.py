from __future__ import annotations
import re
from pathlib import Path
from .. import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.found.codemaprows import (
    ROWS_FRAGMENTS_REL,
    codemap_fragments_stand,
    compose_rows_fragments,
    read_codemap_fragments,
    row_slug,
)
from . import dbrows
from .format import parse_rows, posix
from .loading import _missing_map, _unreadable_map, map_source_path
from .rewrite import _rewrite_row_line
from .paths import add_path, format_row, remove_path, rename_path
from .cm_rows import find_system, system_choices


def _parse_rename(raw: str) -> tuple[str, str] | None:
    old, _, new = raw.partition("=")
    old, new = old.strip(), new.strip()
    return (old, new) if old and new else None


def _listed_path_problem(raw: str) -> str:
    """Why a path may not be listed in the map, or '' when it may.

    The map lists tree-relative paths inside the tree. An absolute
    path, a path whose ``..`` steps climb out of the tree, or a path
    under ``.git`` names something the map must never list — doc
    patch refuses the same shapes for its write targets. The check
    runs on the raw text: posix() strips a leading '/', which would
    quietly rewrite /etc/passwd into a plausible in-tree path."""
    p = raw.strip().strip("`").strip()
    if not p:
        return "the path is empty"
    if p.startswith(("/", "\\")) or re.match(r"[A-Za-z]:[\\/]", p):
        return f"{raw!r} is an absolute path; the map lists tree-relative paths"
    parts = [seg for seg in p.replace("\\", "/").split("/") if seg not in ("", ".")]
    if not parts:
        return "the path is empty"
    depth = 0
    for seg in parts:
        if seg == "..":
            depth -= 1
            if depth < 0:
                return f"{raw!r} climbs out of the tree; the map lists paths inside it"
        else:
            depth += 1
    if ".git" in parts:
        return f"{raw!r} points under .git; the map never lists the VCS internals"
    return ""


def _unlistable(lines: list[str], fields0: dict, problem: str) -> Found:
    """The patch refusal for a path the map may not list: the
    whole patch is refused and the file is left exactly as it
    was, whichever validation (an add, a rename target) named
    the problem."""
    lines.append(f"refused: {problem}. Nothing was written.")
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields0, "error": "unlistable-path"},
    )


def _no_rows_refusal(system: str, remedy: str) -> list[str]:
    """The unknown-system lines when the map carries no rows at
    all: the systems list would render empty, which reads as a
    rendering bug (issue #585) — name the state and the
    hand-authoring remedy instead (the first row is hand-authored
    and the tools cannot create it; issue #539)."""
    return [
        f"No system row matches {system!r}: the code map has no rows.",
        "Author the first row by hand in the map's table (one row "
        f"per system, its paths ticked); {remedy}",
    ]


def _validate_ops(
    adds: list[str], renames: list[str], lines: list[str], fields0: dict
) -> Found | None:
    """The listability judgments, before anything mutates: an
    added path or a rename target the map may not list refuses
    the whole patch, whichever form carries it."""
    for p in adds:
        problem = _listed_path_problem(p)
        if problem:
            return _unlistable(lines, fields0, problem)
    for spec in renames:
        parsed = _parse_rename(spec)
        if parsed is not None:
            problem = _listed_path_problem(parsed[1])
            if problem:
                return _unlistable(lines, fields0, problem)
    return None


def _apply_ops(
    live: str,
    adds: list[str],
    removes: list[str],
    renames: list[str],
    lines: list[str],
) -> tuple[str, int, int, int, int, int]:
    """The mutation itself, on the row's live cell: removes,
    then renames, then adds (the demo's order). Returns the new
    cell and the (added, removed, renamed, skipped, failed)
    counts; the per-op lines are appended as the ops run."""
    added = removed = renamed = skipped = failed = 0
    for p in removes:
        live, resolved, action = remove_path(live, p)
        if action == "removed":
            removed += 1
            lines.append(f"removed: {resolved}")
        else:
            failed += 1
            lines.append(f"skip: {posix(p)} (not listed in this row)")
    for spec in renames:
        parsed = _parse_rename(spec)
        if parsed is None:
            failed += 1
            lines.append(f"skip: {spec} (bad rename: want old=new)")
            continue
        live, resolved, token, action = rename_path(live, *parsed)
        if action == "renamed":
            renamed += 1
            lines.append(f"renamed: {resolved} -> {token}")
        else:
            failed += 1
            lines.append(f"skip: {posix(parsed[0])} (not listed in this row)")
    for p in adds:
        live, token, action = add_path(live, p)
        if action == "added":
            added += 1
            lines.append(f"added: {posix(p)} as {token}")
        else:
            skipped += 1
            lines.append(f"skip: {posix(p)} (already listed)")
    return live, added, removed, renamed, skipped, failed


def _unknown_system(
    lines: list[str], fields0: dict, rows: list, system: str, remedy: str
) -> Found:
    if rows:
        choices = ", ".join(system_choices(rows, system))
        lines += [
            f"No system row matches {system!r}.",
            f"systems: {choices}",
        ]
    else:
        lines += _no_rows_refusal(system, remedy)
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields0, "error": "unknown-system"},
    )


def _retire_with_ops(lines: list[str], fields0: dict) -> Found:
    lines.append(
        "refused: a retirement carries no path operations — pass "
        "--retire alone, and the row stands retired whole. "
        "Nothing was written."
    )
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields0, "error": "retire-with-ops"},
    )


def _build_patch_database(
    root: Path,
    session,
    system: str,
    adds: list[str],
    removes: list[str],
    renames: list[str],
    *,
    retire: bool,
    dry_run: bool,
    fields0: dict,
) -> Found:
    """The patch on the database form (GR #3065): the row write
    through the standing route — a superseding row in the
    design database, the render following in the same act.
    Creation stands here: a system no row names is authored
    whole from its adds, the row only (its join decision is
    the routes family's act, and the created row stands
    undecided until it is made). A retirement appends the row
    carrying the terminal standing."""
    rows = session.rows
    lines = [
        f"# code-map patch: {system}",
        f"root: {root}",
        "form: the design database's typed rows — a write stands "
        "in the database, and the rows' file re-renders in the "
        "same act",
    ]
    row = find_system(rows, system)
    if retire:
        if adds or removes or renames:
            return _retire_with_ops(lines, fields0)
        if row is None:
            return _unknown_system(
                lines, fields0, rows, system,
                "patch maintains existing rows and cannot create "
                "the first.",
            )
        lines.append(f"matched: {row.system}")
        if not dry_run:
            dbrows.retire_row(root, session, row.system)
        lines.append(
            f"retired: {row.system} — the row stands retired in "
            "the design database, and the render carries the "
            "map without it"
        )
        if dry_run:
            lines.append("dry run: nothing was written")
        return Found(
            lines=lines,
            status="PASS",
            fields={**fields0, "system": row.system, "changed": 1},
        )
    if row is None:
        if not adds or removes or renames:
            return _unknown_system(
                lines, fields0, rows, system,
                "patch maintains existing rows and cannot create "
                "the first.",
            )
        refused = _validate_ops(adds, renames, lines, fields0)
        if refused is not None:
            return refused
        live, added, _r, _n, skipped, _f = _apply_ops(
            "", adds, [], [], lines
        )
        lines.append(
            f"created: {system} — the row stands authored in "
            "the design database; its join decision is the "
            "routes family's act, and the row stands undecided "
            "until it is made"
        )
        if not dry_run:
            dbrows.write_row(root, session, system, live)
        lines.append(f"live: {live}")
        if dry_run:
            lines.append("dry run: nothing was written")
        return Found(
            lines=lines,
            status="PASS",
            fields={
                **fields0,
                "system": system,
                "changed": 1,
                "added": added,
                "skipped": skipped,
            },
        )
    lines.append(f"matched: {row.system}")
    refused = _validate_ops(adds, renames, lines, fields0)
    if refused is not None:
        return refused
    live, added, removed, renamed, skipped, failed = _apply_ops(
        row.live, adds, removes, renames, lines
    )
    changed = int(live != row.live)
    if changed and not dry_run:
        dbrows.write_row(root, session, row.system, live)
    lines.append(f"live: {live}")
    lines.append(
        "measure: mutate one code-map row; the rest of the map stays unread"
    )
    if dry_run and changed:
        lines.append("dry run: nothing was written")
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            **fields0,
            "system": row.system,
            "changed": changed,
            "added": added,
            "removed": removed,
            "renamed": renamed,
            "skipped": skipped,
            "failed": failed,
        },
    )


def build_patch(
    root: Path,
    system: str,
    adds: list[str],
    removes: list[str],
    renames: list[str],
    *,
    dry_run: bool = False,
    retire: bool = False,
) -> Found:
    """Mutate one row: removes, then renames, then adds (the demo's
    order). Writes only when the row actually changed and this is not
    a dry run; the write restores the file's BOM and EOL. Where the
    design database stands for the tree (GR #3065), the write is
    the typed row write and creation and retirement stand in it;
    the file form below is the carried form for trees without an
    instance."""
    fields0: dict = {
        "action": "patch",
        "changed": 0,
        "added": 0,
        "removed": 0,
        "renamed": 0,
        "skipped": 0,
        "failed": 0,
        "dry_run": dry_run,
    }
    if not root.is_dir():
        return _missing_root(root, "a code-map patch")
    if not (adds or removes or renames or retire):
        return Found(
            lines=[
                "Nothing to do: pass at least one of --add, --remove, --rename, --retire.",
                "Example: `gameright doc code-map patch --system Debug --add scripts/x.gd`.",
            ],
            status="FAIL",
            fields={**fields0, "error": "no-ops"},
        )
    session = dbrows.open_rows(root)
    if session is not None:
        try:
            return _build_patch_database(
                root, session, system, adds, removes, renames,
                retire=retire, dry_run=dry_run, fields0=fields0,
            )
        finally:
            session.close()
    path = map_source_path(root)
    if not path.is_file():
        found = _missing_map(root, "patch")
        found.fields = {**fields0, "found": 0, "error": "missing-code-map"}
        return found
    try:
        doc = docio.read_text(path)
    except (OSError, UnicodeDecodeError) as exc:
        found = _unreadable_map(root, "patch", str(exc))
        found.fields = {**fields0, "found": 0, "error": "unreadable-code-map"}
        return found
    text = doc.text
    fragments_stand = codemap_fragments_stand(root)
    if fragments_stand:
        fragments, problem = read_codemap_fragments(root)
        if not problem:
            text, problem = compose_rows_fragments(text, fragments)
        if problem:
            return Found(
                lines=[
                    f"# code-map patch: {system}",
                    f"root: {root}",
                    problem,
                    "Nothing was written.",
                ],
                status="FAIL",
                fields={**fields0, "found": 0, "error": "rows-refused"},
            )
    rows = parse_rows(text)
    row = find_system(rows, system)
    lines = [f"# code-map patch: {system}", f"root: {root}"]
    if retire:
        if adds or removes or renames:
            return _retire_with_ops(lines, fields0)
        if row is None:
            return _unknown_system(
                lines, fields0, rows, system,
                "patch maintains existing rows and cannot create "
                "the first.",
            )
        lines.append(f"matched: {row.system}")
        if not dry_run:
            if fragments_stand:
                # The retirement's file form: the system's own
                # fragment leaves the tree; the head and every
                # other fragment stand untouched.
                frag_path = (
                    root / ROWS_FRAGMENTS_REL / f"{row_slug(row.system)}.md"
                )
                frag_path.unlink()
            else:
                kept = [
                    line
                    for i, line in enumerate(text.split("\n"))
                    if i != row.index
                ]
                docio.write_text(
                    path, "\n".join(kept), eol=doc.eol, bom=doc.bom
                )
        lines.append(
            f"retired: {row.system} — its fragment leaves the "
            "tree; the map carries the row no longer"
            if fragments_stand
            else f"retired: {row.system} — the map carries the "
            "row no longer"
        )
        if dry_run:
            lines.append("dry run: nothing was written")
        return Found(
            lines=lines,
            status="PASS",
            fields={**fields0, "system": row.system, "changed": 1},
        )
    if row is None:
        return _unknown_system(
            lines, fields0, rows, system,
            "patch maintains existing rows and cannot create "
            "the first.",
        )
    lines.append(f"matched: {row.system}")
    # Adds and rename targets are validated before anything mutates:
    # a path the map may not list refuses the whole patch, and the
    # file is left exactly as it was.
    refused = _validate_ops(adds, renames, lines, fields0)
    if refused is not None:
        return refused
    live, added, removed, renamed, skipped, failed = _apply_ops(
        row.live, adds, removes, renames, lines
    )
    changed = int(live != row.live)
    if changed and not dry_run:
        if fragments_stand:
            # The write form under fragments (GR #2493): the
            # changed row's line is rewritten in its own
            # system's fragment alone; the head and every
            # other fragment stand untouched.
            frag_path = (
                root / ROWS_FRAGMENTS_REL / f"{row_slug(row.system)}.md"
            )
            frag_doc = docio.read_text(frag_path)
            frag_index = next(
                i
                for i, line in enumerate(frag_doc.text.split("\n"))
                if line.strip()
            )
            new_frag = _rewrite_row_line(
                frag_doc.text, frag_index, format_row(row.system, live)
            )
            if not new_frag.endswith("\n"):
                new_frag += "\n"
            docio.write_text(
                frag_path, new_frag, eol=frag_doc.eol, bom=frag_doc.bom
            )
        else:
            new_text = _rewrite_row_line(text, row.index, format_row(row.system, live))
            if not new_text.endswith("\n"):
                new_text += "\n"  # the demo's write ensured a trailing newline
            docio.write_text(path, new_text, eol=doc.eol, bom=doc.bom)
    lines.append(f"live: {live}")
    lines.append("measure: mutate one code-map row; the rest of the map stays unread")
    if dry_run and changed:
        lines.append("dry run: nothing was written")
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            **fields0,
            "system": row.system,
            "changed": changed,
            "added": added,
            "removed": removed,
            "renamed": renamed,
            "skipped": skipped,
            "failed": failed,
        },
    )
