from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, task_owners
from gameright.core.doclayout import tree_path
from .model import _no_folder, ACTIONS, ID_RE, README, TASKS_REL, _Refused, load_tasks, split_needs
from .edits import _add_bullet, _body_arg, ensure_head, set_head, set_section, skeleton
from .owners import _declared_owners, _index_owner_order, _read_task_file, _require_task
from .index import index_lines, task_problems, write_index


def build_task(root: Path, action: str, opts: dict) -> Found:
    """Run one task action against ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a task tree")
    dry = bool(opts.get("dry_run"))
    try:
        return _dispatch(root, action, opts, dry)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _dispatch(root: Path, action: str, opts: dict, dry: bool) -> Found:
    folder = tree_path(root, TASKS_REL)
    tid = str(opts.get("id") or "")

    if action == "list":
        if not folder.is_dir():
            return Found(
                lines=[
                    f"No {TASKS_REL}/ folder under {root}.",
                    "Task files live in a tree's design/tasks/ folder; this tree has none.",
                ],
                fields={"count": 0},
            )
        tasks = load_tasks(root)
        owner = str(opts.get("owner") or "")
        rows = {k: v for k, v in tasks.items() if not owner or v.get("owner") == owner}
        lines = [f"# tasks under {root} ({len(rows)} open" + (f", owner {owner}" if owner else "") + ")"]
        lines += index_lines(rows, _index_owner_order(root))
        return _pass(lines, count=len(rows))

    if action == "index":
        if not folder.is_dir() or not (folder / README).is_file():
            return Found(
                lines=[f"No task README under {root}/{TASKS_REL}; there is no index to refresh."],
                fields={"changed": 0},
            )
        changed = write_index(root, dry_run=dry)
        verb = "would refresh" if dry and changed else "refreshed" if changed else "already current"
        return _pass([f"index {verb}: {TASKS_REL}/{README}"], changed=1 if changed else 0, dry_run=dry)

    if action == "check":
        if not folder.is_dir():
            return _no_folder(
                root,
                "the tasks surface is not adopted here and there "
                "is nothing to check",
                tasks=0, problems=0,
            )
        problems = task_problems(root)
        if problems:
            lines = [f"{len(problems)} task problem(s) under {root}:"] + [f"- {p}" for p in problems]
            return _fail(lines, tasks=len(load_tasks(root)), problems=len(problems))
        return _pass([f"tasks ok: {len(load_tasks(root))} open task(s), index current"], tasks=len(load_tasks(root)), problems=0)

    if action == "show" and not folder.is_dir():
        # A read on a tree that never adopted the surface degrades
        # like list/check (issue #160); the write actions below
        # keep refusing — they were asked to change a named task.
        return _no_folder(
            root,
            f"there is no task {tid or '(none named)'} to show",
            id=tid,
        )

    # Everything below names one task. show presents it, update
    # mutates it, done deletes it — all three first prove the file
    # is a task (a notes file or binary junk in the folder is not,
    # and done must never unlink what it has not validated).
    if action in ("show", "update", "done"):
        _require_task(root, tid)

    if action == "show":
        t = load_tasks(root)[tid]
        lines = [f"{k}: {t[k]}" for k in ("title", "owner", "status", "needs", "done-when") if t.get(k)]
        if t.get("resume"):
            lines.append(f"resume: {t['resume']}")
        lines.append(f"file: {t['path']} (read it whole; it is the task)")
        return _pass(lines, id=tid)

    if action == "new":
        owner = str(opts.get("owner") or "")
        title = str(opts.get("title") or "")
        done_when = str(opts.get("done_when") or "")
        resume = str(opts.get("resume") or "")
        if not ID_RE.match(tid):
            raise _Refused(f"{tid or '(no id)'} must be a new lowercase kebab id (letters, digits, dashes).")
        if tid in load_tasks(root):
            raise _Refused(f"task {tid} already exists; pick a new id or update it.")
        declared = _declared_owners(root)
        if not ID_RE.match(owner):
            raise _Refused(
                f"--owner {owner!r} must be a lowercase kebab name "
                "(letters, digits, dashes)."
            )
        if declared is not None and owner not in declared:
            raise _Refused(
                f"--owner {owner} is not one of this tree's declared owners "
                f"({', '.join(declared)}); add it to task_owners in "
                "design/routes.yaml, or pick a declared one."
            )
        missing = [name for name, val in (("--title", title), ("--done-when", done_when), ("--resume", resume)) if not val]
        if missing:
            raise _Refused(f"task new needs {', '.join(missing)}.")
        needs = split_needs(str(opts.get("needs") or ""))
        unknown = [n for n in needs if n not in load_tasks(root)]
        if unknown:
            raise _Refused(f"--needs names no open task: {', '.join(unknown)}.")
        body = _body_arg(opts, root)
        path = tree_path(root, TASKS_REL) / f"{tid}.md"
        lines = [f"{'would write' if dry else 'wrote'} {TASKS_REL}/{tid}.md and the README index"]
        if not dry:
            docio.write_text(path, skeleton(tid, owner, title, done_when, resume, needs, body))
            write_index(root)
        return _pass(lines, id=tid, changed=0 if dry else 1, dry_run=dry)

    if action == "update":
        tasks = load_tasks(root)
        path, _before = _read_task_file(root, tid)
        status = str(opts.get("status") or "")
        needs = split_needs(str(opts["needs"])) if opts.get("needs") is not None else None
        section = str(opts.get("section") or "")
        body = _body_arg(opts, root)
        if needs is not None:
            unknown = [n for n in needs if n not in tasks or n == tid]
            if unknown:
                raise _Refused(f"--needs names no open task (or the task itself): {', '.join(unknown)}.")
        if section and not body.strip():
            raise _Refused("--section needs a body (--body or --body-file).")
        if not (status or needs is not None or section):
            raise _Refused("update needs --status, --needs (open task ids), or --section with a body.")
        changed: list[str] = []
        if not dry:
            if status and (set_head(root, path, "status", status) or ensure_head(root, path, "status", status)):
                changed.append("status")
            if needs is not None:
                val = ", ".join(needs) or "none"
                if set_head(root, path, "needs", val) or ensure_head(root, path, "needs", val):
                    changed.append("needs")
            if section and set_section(root, path, section, body):
                changed.append(section)
            if changed:
                write_index(root)
        note = ", ".join(changed) or ("would update" if dry else "no change")
        return _pass([f"{TASKS_REL}/{tid}.md: {note}"], id=tid, changed=len(changed), dry_run=dry)

    if action == "done":
        tasks = load_tasks(root)
        t = tasks[tid]
        title = t.get("title") or tid
        path = root / t["path"]
        lines = [f"deleted {t['path']}"]
        changelog_rel = str(opts.get("changelog") or "")
        if changelog_rel:
            lines.append(f"changelog {changelog_rel}: - Finished task {tid}: {title}.")
        for oid, other in tasks.items():
            if oid == tid:
                continue
            needs = split_needs(other.get("needs", ""))
            if tid in needs:
                rest = [n for n in needs if n != tid]
                note = f"{oid}: needs {', '.join(rest) or 'none'}"
                if not rest and other.get("status") == "blocked":
                    note += "; status open"
                lines.append(note)
                if not dry:
                    opath = root / other["path"]
                    set_head(root, opath, "needs", ", ".join(rest) or "none")
                    if not rest and other.get("status") == "blocked":
                        set_head(root, opath, "status", "open")
        cpath: Path | None = None
        if changelog_rel:
            cpath = docio.resolve_under(root, changelog_rel)
            if cpath is None:
                raise _Refused(f"refused: changelog {changelog_rel} is outside the tree (or under .git).")
        if not dry:
            cbefore = docio.TextFile(text="")
            if cpath is not None and cpath.is_file():
                try:
                    cbefore = docio.read_text(cpath)
                except (OSError, UnicodeDecodeError):
                    raise _Refused(
                        f"changelog {changelog_rel} is not readable UTF-8 text; refusing to edit it."
                    ) from None
            path.unlink()
            if cpath is not None:
                bullet = f"- Finished task {tid}: {title}."
                docio.write_text(cpath, _add_bullet(cbefore.text, bullet), eol=cbefore.eol, bom=cbefore.bom)
            write_index(root)
        return _pass(lines, id=tid, changed=0 if dry else 1, dry_run=dry)

    if action == "compact":
        from ..taskcompact import task_compact

        return task_compact(root, tid, dry)

    return _fail([f"unknown task action {action!r} (one of {', '.join(ACTIONS)})."], action=action, changed=0)
