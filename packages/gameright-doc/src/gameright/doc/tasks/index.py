from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, task_owners
from gameright.core.doclayout import tree_path
from .model import BEGIN, END, FILL, ID_RE, README, STATUSES, TASKS_REL, _Refused, load_tasks, split_needs
from .owners import _index_owner_order


def index_lines(tasks: dict[str, dict[str, str]], declared: list[str] | None = None) -> list[str]:
    """The generated index rows for `tasks`.

    Owners order the rows (issue #203): the tree's declared owners
    (task_owners in design/routes.yaml) in declaration order, any
    other owner after them alphabetically, tasks by id within an
    owner. A tree that declares nothing gets a plain alphabetical
    index — no built-in owner priority survives in the generic
    path; a tree that wants the demo's build/web/bot order
    declares those names in that order and keeps it."""
    if not tasks:
        return ["(no open tasks)"]
    rows = ["id | owner | status | title | needs", "--- | --- | --- | --- | ---"]
    order = {name: i for i, name in enumerate(declared or ())}
    for tid, t in sorted(
        tasks.items(),
        key=lambda kv: (
            order.get(kv[1].get("owner", ""), len(order)),
            kv[1].get("owner", "") if kv[1].get("owner", "") not in order else "",
            kv[0],
        ),
    ):
        needs = ", ".join(split_needs(t.get("needs", ""))) or "-"
        rows.append(f"{tid} | {t.get('owner', '')} | {t.get('status', '')} | {t.get('title', '')} | {needs}")
    return rows


def write_index(root: Path, *, dry_run: bool = False) -> bool:
    """Regenerate the README marker block; True when it changed (or would).

    A missing README is created holding just the marker block: `new`
    promises the index alongside the task file, and without a creation
    path a fresh tree could never reach a passing `check`."""
    path = tree_path(root, TASKS_REL) / README
    block = "\n".join([BEGIN] + index_lines(load_tasks(root), _index_owner_order(root)) + [END])
    if not path.is_file():
        if not dry_run:
            docio.write_text(path, f"# Tasks\n\n{block}\n")
        return True
    try:
        before = docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{TASKS_REL}/{README} is not readable UTF-8 text; refusing to edit it.") from None
    i, j = before.text.find(BEGIN), before.text.find(END)
    if i < 0 or j < i:
        return False
    new = before.text[:i] + block + before.text[j + len(END):]
    if new == before.text:
        return False
    if not dry_run:
        docio.write_text(path, new, eol=before.eol, bom=before.bom)
    return True


def task_problems(root: Path) -> list[str]:
    """The format lint: every way the tree's task files break the rules."""
    folder = tree_path(root, TASKS_REL)
    if not folder.is_dir():
        return [f"{TASKS_REL}/ is missing"]
    out: list[str] = []
    if not (folder / README).is_file():
        out.append(f"{TASKS_REL}/README.md is missing")
    for entry in sorted(folder.iterdir()):
        if entry.is_dir() or entry.suffix != ".md":
            out.append(f"{TASKS_REL}/{entry.name}: tasks are <id>.md files")
    declared, decl_problem = task_owners(root)
    if decl_problem:
        # The declaration is broken; membership cannot be judged
        # against it, so it is reported once, here, and the per-file
        # owner checks below fall back to the shape alone.
        out.append(decl_problem)
        declared = None
    tasks = load_tasks(root)
    for tid, t in tasks.items():
        where = t["path"]
        if not ID_RE.match(tid):
            out.append(f"{where}: file name must be a lowercase kebab id")
        if t.get("id") != tid:
            out.append(f"{where}: `id:` must equal the file name ({tid})")
        owner = t.get("owner") or ""
        if not ID_RE.match(owner):
            out.append(f"{where}: `owner:` must be a lowercase kebab name (letters, digits, dashes), got {owner!r}")
        elif declared is not None and owner not in declared:
            out.append(f"{where}: `owner:` must be one of {', '.join(declared)} (the task_owners declared in design/routes.yaml)")
        if t.get("status") not in STATUSES:
            out.append(f"{where}: `status:` must be one of {', '.join(STATUSES)} (a done task is deleted: `gameright doc task done --id {tid}`)")
        if not t.get("done-when") or FILL in t.get("done-when", ""):
            out.append(f"{where}: `done-when:` is empty or unfilled")
        needs = split_needs(t.get("needs", ""))
        for n in needs:
            if n not in tasks:
                out.append(f"{where}: needs {n}, which is not an open task")
        if t.get("status") == "blocked" and not needs:
            out.append(f"{where}: blocked with no `needs:` (name what it waits on, or make it open)")
    readme = folder / README
    if readme.is_file():
        try:
            text = docio.read_text(readme).text
        except (OSError, UnicodeDecodeError):
            text = ""
        i, j = text.find(BEGIN), text.find(END)
        if i < 0 or j < i:
            out.append(f"{TASKS_REL}/README.md has no {BEGIN} ... {END} index")
        else:
            want = "\n".join([BEGIN] + index_lines(tasks, declared) + [END])
            if text[i:j + len(END)] != want:
                out.append(f"{TASKS_REL}/README.md index is stale: run `gameright doc task index`")
    return out
