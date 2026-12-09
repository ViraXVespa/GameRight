"""``gameright doc task``: shared task files in a tree's ``design/tasks/``.

The demo's ``docs.py task`` is how Web, Build, and Bot sessions hand
work to each other across sittings: one open task is one
``design/tasks/<id>.md`` whose header (the lines before the first
``## ``) holds ``key: value`` fields — id, owner, status, done-when,
resume, needs — and whose folder README carries a generated index
between ``<!-- tasks:begin -->`` / ``<!-- tasks:end -->`` markers.
This is that lifecycle rebuilt on the registry:

    list     the open tasks (the README index lines), optionally by owner
    show     one task's header fields and where its file lives
    new      write a task file and refresh the index
    update   change status / needs, or replace one ``## `` section
    done     delete the file, unblock its dependants, refresh the index
    index    regenerate the README index block
    check    lint the task files (the demo's load-graph ran the same)

The surface is à la carte (issue #160): a tree with no
``design/tasks/`` has not adopted it, so the read-side actions
(list, show, index) and ``check`` degrade to a plain-words INFO
there — the posture of the sibling surfaces (doc prune with no
``_logs/``, doc roadmap with no roadmap). FAIL is reserved for a
folder that exists but breaks the format, and for the write
actions (update, done) naming a task that is not there.

The invariants are the demo's: ids are lowercase kebab and equal the
file name; status is open/active/blocked;
done-when must be filled (no ``<fill`` placeholders); needs names open
tasks only; a blocked task must name what it waits on; finishing a
task deletes it (there is no archive) and a dependant left with no
needs becomes open again.

One demo invariant does not survive the move either: its closed
owner vocabulary (build/web/bot — that project's own worker roles,
issue #163). An owner here is any lowercase kebab name, the
project's own to choose; a tree that wants the names held can
declare them as ``task_owners`` in design/routes.yaml, and then
``new`` refuses any other name and ``check`` flags any task file
naming one (the declaration is read through
``gameright.core.found.task_owners``, the code_roots pattern).
The declaration orders the generated index too (issue #203):
declared owners list in declaration order, any other owner after
them alphabetically, and a tree that declares nothing gets a
plain alphabetical index — the demo's built-in build/web/bot
priority does not survive the move; a tree that wants that order
declares those names in that order and keeps it.

Two demo behaviors are deliberately not carried over. The demo's
``done`` wrote its line into the game repo's legacy
``design/changelog/X.Y.Z.md`` bullet file; here that is an explicit
opt-in — ``done --changelog <file>`` appends the same
``- Finished task <id>: <title>.`` bullet to any markdown file named —
because this repo's changelog mechanics are entry files
(`gameright doc changelog`), and a game repo chooses its own record. And the
demo's resume/command lint (which validated a Build task's launch line
against that repo's routes.yaml and tool table) is game-repo wiring,
not task format; ``check`` here validates the format only.
``task compact`` (the demo's slice-compaction pass) is slice tooling,
not ported.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import docio
from gameright.core.found import Found, _missing_root, _root, task_owners

TASKS_REL = "design/tasks"
README = "README.md"
BEGIN, END = "<!-- tasks:begin -->", "<!-- tasks:end -->"
STATUSES = ("open", "active", "blocked")
KEYS = (
    "id", "title", "owner", "status", "done-when", "resume", "needs",
    "area", "door", "job", "units", "done", "from",
)
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")
FILL = "<fill"
ACTIONS = ("list", "show", "new", "update", "done", "index", "check")


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _fail(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="FAIL", fields=fields)


def _pass(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="PASS", fields=fields)


def split_needs(raw: str) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip() and p.strip() != "none"]


def parse_head(text: str) -> dict[str, str]:
    """Header fields of a task file; `title` falls back to the `# ` heading."""
    out: dict[str, str] = {}
    for line in text.split("\n"):
        if line.startswith("## "):
            break
        if line.startswith("# ") and "heading" not in out:
            out["heading"] = line[2:].strip()
            continue
        m = re.match(r"([a-z-]+):\s*(.*)$", line)
        if m and m.group(1) in KEYS and m.group(1) not in out:
            out[m.group(1)] = m.group(2).strip()
    out.setdefault("title", out.get("heading", ""))
    return out


def task_files(root: Path) -> list[Path]:
    folder = root / TASKS_REL
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name != README)


def load_tasks(root: Path) -> dict[str, dict[str, str]]:
    tasks: dict[str, dict[str, str]] = {}
    for path in task_files(root):
        try:
            head = parse_head(docio.read_text(path).text)
        except (OSError, UnicodeDecodeError):
            head = {}
        tasks[path.stem] = {**head, "path": f"{TASKS_REL}/{path.name}"}
    return tasks


def _owner_ok(owner: str, declared: list[str] | None) -> bool:
    """Whether an owner name is usable in this tree.

    The shape is the tool's only standing demand — a lowercase kebab
    name, the id shape. When the tree declares its owners
    (task_owners in design/routes.yaml) the name must also be one of
    them; undeclared, any well-shaped name passes."""
    if not ID_RE.match(owner or ""):
        return False
    return declared is None or owner in declared


def _declared_owners(root: Path) -> list[str] | None:
    """The tree's declared task owners, or None when it declares none.

    A broken declaration raises _Refused with the problem in plain
    words: the actions that judge an owner against the declaration
    (new, and the shape proof behind show/update/done) stand on it,
    so none of them proceeds past a declaration it cannot read.
    `check` reports the same problem as a lint line instead (see
    task_problems)."""
    declared, problem = task_owners(root)
    if problem:
        raise _Refused(problem)
    return declared


def _index_owner_order(root: Path) -> list[str] | None:
    """The declared owners as the index's ordering, or None.

    Ordering is presentation, not judgement, so unlike
    _declared_owners it never refuses: a declaration that cannot
    be read orders nothing (task_problems reports the breakage),
    and the index falls back to plain alphabetical."""
    declared, problem = task_owners(root)
    return None if problem else declared


def _task_shape_problem(tid: str, head: dict[str, str], declared: list[str] | None) -> str:
    """Why a parsed header is not a task's own shape, or '' when it is.

    design/tasks/ holds one task per file, but any .md file can land
    there — notes, a stray doc, binary junk. load_tasks reads them
    all (check's job is to report them), so the actions that present,
    mutate, or DELETE a file must first prove the target parses as a
    task: an `id:` naming the file, a known owner and status, and a
    filled done-when — the same core shape task_problems lints."""
    problems: list[str] = []
    if head.get("id") != tid:
        if "id" in head:
            problems.append(f"its `id:` says {head['id']!r}, not the file name")
        else:
            problems.append("it has no `id:` header")
    if not _owner_ok(head.get("owner") or "", declared):
        problems.append("it has no valid `owner:` header")
    if head.get("status") not in STATUSES:
        problems.append("it has no valid `status:` header")
    if not head.get("done-when") or FILL in head.get("done-when", ""):
        problems.append("it has no filled `done-when:` header")
    return "; ".join(problems)


def _require_task(root: Path, tid: str) -> dict[str, str]:
    """The named task, proven to be one — or a plain-words refusal.

    show/update/done act on exactly one file; done deletes it. A
    target that is not a task file is refused before anything is
    read for editing, stamped, or unlinked."""
    tasks = load_tasks(root)
    if tid not in tasks:
        raise _Refused(
            f"no task {tid or '(none named)'}; open tasks: "
            f"{', '.join(tasks) or 'none'}."
        )
    try:
        docio.read_text(root / TASKS_REL / f"{tid}.md")
    except (OSError, UnicodeDecodeError):
        raise _Refused(
            f"task {tid} is not readable UTF-8 text; refusing to act on it."
        ) from None
    problem = _task_shape_problem(tid, tasks[tid], _declared_owners(root))
    if problem:
        raise _Refused(
            f"{TASKS_REL}/{tid}.md is not a task file ({problem}); "
            "refusing to act on it. `gameright doc task check` lists "
            "what a task file needs."
        )
    return tasks[tid]


def _read_task_file(root: Path, tid: str) -> tuple[Path, docio.TextFile]:
    path = root / TASKS_REL / f"{tid}.md"
    if not path.is_file():
        raise _Refused(f"no task {tid}; open tasks: {', '.join(load_tasks(root)) or 'none'}.")
    try:
        return path, docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"task {tid} is not readable UTF-8 text; refusing to edit it.") from None


def set_head(root: Path, path: Path, key: str, value: str) -> bool:
    """Replace one header line `key: ...`; True when the file changed."""
    before = docio.read_text(path)
    lines = before.text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("## "):
            break
        if re.match(re.escape(key) + r":\s*", line):
            new = f"{key}: {value}"
            if new == line:
                return False
            lines[i] = new
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            return True
    return False


def ensure_head(root: Path, path: Path, key: str, value: str) -> bool:
    """Add header line `key: value` after `id:` when the file has none."""
    if parse_head(docio.read_text(path).text).get(key):
        return False
    before = docio.read_text(path)
    lines = before.text.split("\n")
    at = next((i + 1 for i, line in enumerate(lines) if line.startswith("id:")), 1)
    lines.insert(at, f"{key}: {value}")
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    return True


def set_section(root: Path, path: Path, title: str, body: str) -> bool:
    """Replace the body of `## title` (added at the end when missing)."""
    before = docio.read_text(path)
    lines = before.text.rstrip("\n").split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.strip() == f"## {title}"), -1)
    new_body = body.strip("\n").split("\n")
    if start < 0:
        out = lines + ["", f"## {title}"] + new_body
    else:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        tail = [""] + lines[end:] if end < len(lines) else []
        out = lines[: start + 1] + new_body + tail
    new = "\n".join(out) + "\n"
    if new == before.text:
        return False
    docio.write_text(path, new, eol=before.eol, bom=before.bom)
    return True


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
    path = root / TASKS_REL / README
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


def skeleton(tid: str, owner: str, title: str, done_when: str, resume: str, needs: list[str], body: str) -> str:
    lines = [
        f"# {title}",
        "",
        f"id: {tid}",
        f"owner: {owner}",
        f"status: {'blocked' if needs else 'open'}",
        f"done-when: {done_when}",
    ]
    if needs:
        lines.append("needs: " + ", ".join(needs))
    body_text = (body.strip() or "## Notes\nnone yet").rstrip()
    if resume:
        body_text += f"\n\n## Next Steps (User Only)\n{resume}"
    return "\n".join(lines + ["", body_text, ""])


def task_problems(root: Path) -> list[str]:
    """The format lint: every way the tree's task files break the rules."""
    folder = root / TASKS_REL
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


def _add_bullet(text: str, bullet: str) -> str:
    """The bullet after the entry's last `- ` line (before `Summary:`), else at the end."""
    lines = text.rstrip("\n").split("\n") if text.strip() else []
    if lines and lines[0].startswith("## ") and (len(lines) == 1 or lines[1] != ""):
        lines.insert(1, "")
    last = max((i for i, ln in enumerate(lines) if ln.startswith("- ")), default=-1)
    if last < 0:
        last = next((i - 1 for i, ln in enumerate(lines) if ln.startswith("Summary:")), len(lines) - 1)
    return "\n".join(lines[: last + 1] + [bullet] + lines[last + 1:]) + "\n"


def _body_arg(opts: dict, root: Path) -> str:
    body_file = opts.get("body_file")
    if body_file:
        cand = Path(str(body_file))
        path = cand if cand.is_absolute() else root / cand
        if not path.is_file():
            path = cand
        if not path.is_file():
            raise _Refused(f"--body-file {body_file} is not a file.")
        try:
            return docio.read_text(path).text
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"--body-file {body_file} is not readable UTF-8 text.") from None
    body = str(opts.get("body") or "")
    if "\\n" in body and "\n" not in body:
        return body.replace("\\n", "\n")
    return body


def build_task(root: Path, action: str, opts: dict) -> Found:
    """Run one task action against ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a task tree")
    dry = bool(opts.get("dry_run"))
    try:
        return _dispatch(root, action, opts, dry)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _no_folder(root: Path, tail: str, **fields: object) -> Found:
    """The not-adopted result (issue #160): a tree with no
    design/tasks/ has not taken up the tasks surface, so the
    read-side actions and check say so in plain words at INFO —
    the sibling surfaces' posture — instead of failing. `tail`
    finishes the second line for the calling action."""
    return Found(
        lines=[
            f"No {TASKS_REL}/ folder under {root}.",
            "Task files live in a tree's design/tasks/ folder; "
            f"this tree has none, so {tail}.",
        ],
        fields=fields,
    )


def _dispatch(root: Path, action: str, opts: dict, dry: bool) -> Found:
    folder = root / TASKS_REL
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
        path = root / TASKS_REL / f"{tid}.md"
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

    return _fail([f"unknown task action {action!r} (one of {', '.join(ACTIONS)})."], action=action, changed=0)


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def task(ctx) -> tuple[str, dict]:
    args = ctx.args
    opts = {
        name: getattr(args, name, None)
        for name in (
            "id", "owner", "title", "status", "needs", "done_when", "resume",
            "section", "body", "body_file", "changelog", "dry_run",
        )
    }
    found = build_task(_root(ctx), str(getattr(args, "action", "") or ""), opts)
    ctx.out.extend(found.lines)
    return found.status, {"action": str(getattr(args, "action", "") or ""), **found.fields}
