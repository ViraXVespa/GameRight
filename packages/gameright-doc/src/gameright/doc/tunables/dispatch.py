from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass
from .parse import ACTIONS, Hit, LIST_SHOWN, _Refused, _norm, insert_row, set_live_cell
from .systems import _all_rows, _files_for, _find, _format_hit, _no_tunables, _rel, _unreadable_found


def build_tunable(root: Path, action: str, opts: dict) -> Found:
    """Run one tunable action against ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a tunables tree")
    try:
        return _dispatch(root, action, opts)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _dispatch(root: Path, action: str, opts: dict) -> Found:
    system = str(opts.get("system") or "")
    names, anchor = _files_for(root, system)
    key = str(opts.get("key") or "")
    dry = bool(opts.get("dry_run"))

    if action == "list":
        rows, exists, unreadable = _all_rows(root, names)
        if unreadable:
            return _unreadable_found(root, unreadable, rows=len(rows), total=len(rows))
        if not exists:
            return _no_tunables(anchor, root, rows=0, total=0)
        shown = rows
        if key:
            want = key.lower()
            shown = [(p, h) for p, h in rows if any(want in a.lower() for a in h.aliases)]
        lines = [f"# tunables under {root} ({len(shown)} of {len(rows)} row(s))"]
        for path, hit in shown[:LIST_SHOWN]:
            lines.append(f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]")
        if len(shown) > LIST_SHOWN:
            lines.append(f"... and {len(shown) - LIST_SHOWN} more row(s); narrow with --key or --system")
        return _pass(lines, rows=len(shown), total=len(rows))

    if action == "diff":
        rows, exists, unreadable = _all_rows(root, names)
        if unreadable:
            return _unreadable_found(root, unreadable, rows=len(rows), conflicts=0)
        if not exists:
            return _no_tunables(anchor, root, rows=0, conflicts=0)
        by_key: dict[str, list[tuple[Path, Hit]]] = {}
        for path, hit in rows:
            by_key.setdefault(_norm(hit.key_cell), []).append((path, hit))
        conflicts: list[str] = []
        for norm_key, group in sorted(by_key.items()):
            lives = {h.live_cell for _p, h in group}
            if len(group) > 1 and len(lives) > 1:
                where = ", ".join(f"{_rel(root, p)}:{h.index + 1} = {h.live_cell}" for p, h in group)
                conflicts.append(f"drift: `{norm_key}` has {len(lives)} different Live values — {where}")
        if conflicts:
            lines = [f"{len(conflicts)} tunable conflict(s) under {root}:"] + [f"- {c}" for c in conflicts]
            return _fail(lines, rows=len(rows), conflicts=len(conflicts))
        dupes = sum(1 for g in by_key.values() if len(g) > 1)
        return _pass(
            [f"tunables agree: {len(rows)} row(s), {len(by_key)} key(s), {dupes} consistent duplicate(s), no drift"],
            rows=len(rows), conflicts=0,
        )

    if action == "range":
        from ..tunablerange import tunable_range

        return tunable_range(root, opts)

    # get / set / add all name a key.
    if not key:
        raise _Refused(f"tunable {action}: pass --key (example: `gameright doc tunable {action} --key move_speed`).")

    if action == "get":
        found, exists, unreadable = _find(root, key, names)
        if unreadable:
            return _unreadable_found(root, unreadable, matches=len(found))
        if not exists:
            return _no_tunables(anchor, root, matches=0)
        if not found:
            return _fail(
                [f"no tunable row matches {key!r}; --key matches a name or alias in design/tunables*.md (try a shorter fragment)"],
                matches=0,
            )
        lines = [f"# tunable {key}: {len(found)} match(es)"]
        if bool(opts.get("verbose")):
            for path, hit in found:
                lines += _format_hit(root, path, hit)
        else:
            for path, hit in found:
                lines.append(f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]")
        return _pass(lines, matches=len(found))

    if action == "set":
        value = opts.get("set")
        if value is None:
            raise _Refused("tunable set: pass --set with the new Live cell text.")
        value = str(value)
        found, exists, unreadable = _find(root, key, names)
        if unreadable:
            path, detail = unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no match is safe to patch. Nothing was written."
            )
        if not exists:
            raise _Refused(f"no design/{anchor} under {root} — this tree has no tunables doc layer.")
        if len(found) != 1:
            where = ", ".join(f"{_rel(root, p)} [{h.section}]" for p, h in found) or "nowhere"
            raise _Refused(
                f"tunable set needs exactly one row for {key!r}; found {len(found)} ({where}). "
                "Name the row exactly, or narrow with --system."
            )
        path, hit = found[0]
        if hit.live_cell == value:
            return _pass([f"skip {_rel(root, path)}:{hit.index + 1} (Live already {value})"], matches=1, changed=0, dry_run=dry)
        before = docio.read_text(path)
        lines = before.text.split("\n")
        lines[hit.index] = set_live_cell(lines[hit.index], hit.live_col, value)
        report = [
            f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell}: Live {hit.live_cell} -> {value}  [{hit.section}]",
        ]
        if dry:
            report.append("dry run: nothing written")
        else:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            report.append(f"wrote {_rel(root, path)}")
        return _pass(report, matches=1, changed=1, dry_run=dry)

    if action == "add":
        value = opts.get("set")
        after_key = str(opts.get("after") or "")
        if value is None:
            raise _Refused("tunable add: pass --set with the new row's Live cell text.")
        if not after_key:
            raise _Refused("tunable add: pass --after with the key of the row to insert below.")
        existing, exists, unreadable = _find(root, key, names)
        if unreadable:
            path, detail = unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no match is safe to patch. Nothing was written."
            )
        if not exists:
            raise _Refused(f"no design/{anchor} under {root} — this tree has no tunables doc layer.")
        if existing:
            where = ", ".join(f"{_rel(root, p)}:{_h.index + 1}" for p, _h in existing)
            return _pass([f"skip: a row for {key!r} already exists ({where})"], matches=len(existing), changed=0, dry_run=dry)
        anchors, _, anchor_unreadable = _find(root, after_key, names)
        if anchor_unreadable:
            path, detail = anchor_unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no anchor is safe to use. Nothing was written."
            )
        if len(anchors) != 1:
            raise _Refused(f"tunable add needs exactly one anchor row for {after_key!r}; found {len(anchors)}.")
        path, hit = anchors[0]
        before = docio.read_text(path)
        lines = insert_row(before.text.split("\n"), hit, f"`{key}`", str(value))
        report = [
            f"{_rel(root, path)}: new row `{key}` = {value} after line {hit.index + 1} [{hit.section}]; other cells are `-` — fill them with `gameright doc patch replace`",
        ]
        if dry:
            report.append("dry run: nothing written")
        else:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            report.append(f"wrote {_rel(root, path)}")
        return _pass(report, matches=0, changed=1, dry_run=dry)

    return _fail([f"unknown tunable action {action!r} (one of {', '.join(ACTIONS)})."], action=action, changed=0)


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def tunable(ctx) -> tuple[str, dict]:
    return _action_result(
        ctx, build_tunable, ("key", "set", "after", "system", "verbose", "dry_run", "min", "max", "step")
    )
