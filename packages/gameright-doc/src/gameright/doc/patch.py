"""``gameright doc patch``: bounded, idempotent doc edits — the sanctioned edit route.

The tools audit calls the demo's ``docs.py patch`` *the* doc-editing
route for web/chat sessions: small, named edits instead of raw file
dumps and whole-file rewrites from memory. This is that engine rebuilt
on the registry — the demo's operations, with its safety invariants
kept and its failure style changed to the contract (a refusal is a
plain-words FAIL line and a RESULT line, never a traceback):

    replace        first occurrence of --old becomes --new
    ensure-line    add --line if missing (end of file, or after --after)
    set-read-when  set a doc's ``Read when:`` header line
    write          create/overwrite a file from --text/--text-file/--b64
    replace-file   rewrite an existing file whole (BOM and EOL kept)
    apply          run a JSON plan of the ops above, validated up front

Safety, all of it inherited from the demo's invariants:

- Idempotency: an edit whose result is already in the file is a skip
  (PASS, changed=0), so a plan can be re-run safely.
- Presentation is preserved: a file's BOM and line endings survive
  every edit; ``.gd`` text is normalized to tab indentation the way
  the demo's writer did; a ``.py`` result that does not compile — or
  that pushes ``from __future__`` off the first code line — is refused
  before anything is written.
- No blanking: write and replace-file refuse an empty body.
- Targets resolve under ``--root``; a path escaping the tree or
  pointing into ``.git`` is refused. ``--dry-run`` validates and
  reports without writing.

Two demo operations are not carried over: ``patch changelog`` and
``patch next-label`` belonged to the demo's own ``design/changelog``
label system — this repo's changelog mechanics are `gameright doc changelog`
(PR #3), and the game repos' current scheme rides on that, not on
labels. The demo's GDScript function surgery (replace-func /
upsert-func) is code editing, not doc editing, and belongs to the
hygiene tooling, not this group.
"""
from __future__ import annotations

import base64
import binascii
import collections
import json
import re
from pathlib import Path

from . import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, _rel

ACTIONS = ("replace", "ensure-line", "set-read-when", "write", "replace-file", "apply", "check")
_WRITE_OPS = ("replace", "ensure-line", "set-read-when", "write", "replace-file")


def _arg_text(inline: str | None, file_arg: str | None, root: Path, what: str) -> str:
    """Text from --<what>-file (under root, else as given) or the inline value.

    Inline values take the demo's escape: a literal ``\\n`` sequence in
    an otherwise single-line value stands for a newline, so a shell
    caller can pass multi-line text without a scratch file.
    """
    if file_arg:
        cand = Path(file_arg)
        path = cand if cand.is_absolute() else root / cand
        if not path.is_file() and not cand.is_absolute():
            path = cand
        if not path.is_file():
            raise _Refused(f"--{what}-file {file_arg} is not a file.")
        try:
            return docio.read_text(path).text
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"--{what}-file {file_arg} is not readable UTF-8 text.") from None
    if inline is None:
        raise _Refused(f"pass --{what} or --{what}-file.")
    if "\\n" in inline and "\n" not in inline:
        return inline.replace("\\n", "\n")
    return inline


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _gd_tabs(text: str) -> str:
    """Leading runs of four spaces become tabs (the demo's .gd writer rule)."""
    out: list[str] = []
    for line in text.split("\n"):
        raw = line.lstrip(" ")
        spaces = len(line) - len(raw)
        if spaces and spaces % 4 == 0 and raw[:1] != " ":
            line = "\t" * (spaces // 4) + raw
        out.append(line)
    return "\n".join(out)


def _py_problem(path: Path, text: str) -> str:
    """'' when the text is acceptable Python for this file, else the problem."""
    if path.suffix != ".py":
        return ""
    try:
        compile(text, str(path), "exec")
    except SyntaxError as exc:
        return f"python syntax error at line {exc.lineno}: {exc.msg}"
    if "from __future__ import" not in text:
        return ""
    lines = text.split("\n")
    i = 0
    if lines and lines[0].startswith("#!"):
        i = 1
    while i < len(lines) and (not lines[i].strip() or lines[i].lstrip().startswith("#")):
        i += 1
    if i < len(lines):
        mark = lines[i][:3]
        if mark in ('"""', "'''"):
            if lines[i].count(mark) < 2:
                i += 1
                while i < len(lines) and mark not in lines[i]:
                    i += 1
            i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or not lines[i].startswith("from __future__ import"):
        return "the `from __future__` import is no longer the first statement"
    return ""


def _near(lines: list[str], needle: str) -> str:
    """A near-miss hint: the existing line sharing the longest prefix."""
    want = needle.strip()
    best, score = 0, -1
    for i, ln in enumerate(lines):
        got = ln.strip()
        n = 0
        for ch_a, ch_b in zip(got, want):
            if ch_a != ch_b:
                break
            n += 1
        if n > score:
            score, best = n, i
    lo, hi = max(0, best - 1), min(len(lines), best + 2)
    shown = " | ".join(lines[j].strip() for j in range(lo, hi))
    return f"line {best + 1}: {shown}"


def _load_target(root: Path, rel: str) -> tuple[Path, docio.TextFile]:
    """Resolve and read an existing target file, or raise _Refused."""
    path = docio.resolve_under(root, rel)
    if path is None:
        raise _Refused(f"refused: {rel} is outside the tree (or under .git); nothing was written.")
    if not path.is_file():
        raise _Refused(
            f"{rel} does not exist under {root}. This operation edits an existing "
            "file; use `gameright doc patch write` to create one."
        )
    try:
        return path, docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{rel} is not readable UTF-8 text; refusing to edit it.") from None


def _commit(
    root: Path,
    path: Path,
    before: docio.TextFile | None,
    new_text: str,
    *,
    dry_run: bool,
    force_bom: bool = False,
) -> list[str]:
    """Validate and write one file's new text; returns the report lines."""
    rel = _rel(root, path)
    if path.suffix == ".gd":
        new_text = _gd_tabs(new_text)
    problem = _py_problem(path, new_text)
    if problem:
        raise _Refused(f"refused: the edit would leave {rel} broken — {problem}. Nothing was written.")
    if before is not None and new_text == before.text:
        return [f"skip {rel} (already applied)"]
    eol = before.eol if before is not None else "\n"
    bom = (before.bom if before is not None else False) or force_bom
    size = len(docio.render(new_text, eol=eol, bom=bom))
    if dry_run:
        return [f"would write {rel} ({size} bytes)"]
    docio.write_text(path, new_text, eol=eol, bom=bom)
    return [f"wrote {rel} ({size} bytes)"]


def _replace_in(text: str, old: str, new: str, rel: str) -> tuple[str, bool]:
    """(new text, changed?) for one idempotent first-occurrence replace."""
    if old in text:
        return text.replace(old, new, 1), True
    if new in text:
        return text, False
    near = _near(text.split("\n"), old)
    raise _Refused(
        f"patch miss in {rel}: {old[:96]!r} is not in the file (nearest: {near}). "
        "Copy the exact text — BOM and line endings are handled for you."
    )


def op_replace(root: Path, file: str, old: str, new: str, *, dry_run: bool) -> Found:
    path, before = _load_target(root, file)
    rel = _rel(root, path)
    text, changed = _replace_in(before.text, old, new, rel)
    lines = _commit(root, path, before, text, dry_run=dry_run) if changed else [f"skip {rel} (already applied)"]
    return _pass(lines, file=rel, changed=1 if changed else 0, dry_run=dry_run)


def op_ensure_line(root: Path, file: str, line: str, after: str | None, *, dry_run: bool) -> Found:
    path, before = _load_target(root, file)
    rel = _rel(root, path)
    needle = line.rstrip("\n")
    body_lines = before.text.split("\n")
    if any(ln.strip() == needle.strip() for ln in body_lines):
        return _pass([f"skip {rel} ensure-line (already applied)"], file=rel, changed=0, dry_run=dry_run)
    if after is None:
        text = before.text.rstrip("\n") + "\n" + needle + "\n"
    else:
        hit = next((i for i, ln in enumerate(body_lines) if after.strip() in ln or ln.strip() == after.strip()), -1)
        if hit < 0:
            raise _Refused(
                f"ensure-line anchor miss in {rel}: {after[:96]!r} (nearest: {_near(body_lines, after)})."
            )
        body_lines.insert(hit + 1, needle)
        text = "\n".join(body_lines)
    lines = _commit(root, path, before, text, dry_run=dry_run)
    return _pass(lines, file=rel, changed=1, dry_run=dry_run)


def op_set_read_when(root: Path, file: str, value: str, *, dry_run: bool) -> Found:
    path, before = _load_target(root, file)
    rel = _rel(root, path)
    new_line = f"Read when: {value.rstrip()}"
    text, n = re.subn(r"^Read when:.*$", new_line, before.text, count=1, flags=re.M)
    if n == 0:
        raise _Refused(f"{rel} has no `Read when:` line to set.")
    if text == before.text:
        return _pass([f"skip {rel} Read when (already applied)"], file=rel, changed=0, dry_run=dry_run)
    lines = _commit(root, path, before, text, dry_run=dry_run)
    return _pass(lines, file=rel, changed=1, dry_run=dry_run)


def _body_text(ctx_text: str | None, ctx_file: str | None, ctx_b64: str | None, root: Path, what: str) -> str:
    if ctx_b64 is not None:
        try:
            raw = base64.b64decode(ctx_b64, validate=True)
        except binascii.Error:
            raise _Refused("--b64 is not valid base64.") from None
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise _Refused("--b64 does not decode to UTF-8 text.") from None
    return _arg_text(ctx_text, ctx_file, root, what)


def op_write(
    root: Path,
    file: str,
    body: str,
    *,
    dry_run: bool,
    bom: bool = False,
    append: bool = False,
) -> Found:
    path = docio.resolve_under(root, file)
    if path is None:
        raise _Refused(f"refused: {file} is outside the tree (or under .git); nothing was written.")
    if path.is_dir():
        raise _Refused(f"{file} is a folder; name a file to write.")
    rel = _rel(root, path)
    if not body.strip():
        raise _Refused(f"refused: empty body — `write` will not blank {rel}.")
    before = None
    if path.is_file():
        try:
            before = docio.read_text(path)
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"{rel} exists but is not readable UTF-8 text; refusing to overwrite it.") from None
    text = body.replace("\r\n", "\n")
    if append and before is not None:
        text = before.text.rstrip("\n") + "\n" + text
    elif not text.endswith("\n"):
        text += "\n"
    lines = _commit(root, path, before, text, dry_run=dry_run, force_bom=bom)
    changed = 0 if lines[0].startswith("skip") else 1
    return _pass(lines, file=rel, changed=changed, dry_run=dry_run)


def op_replace_file(root: Path, file: str, body: str, *, dry_run: bool) -> Found:
    path, before = _load_target(root, file)
    rel = _rel(root, path)
    if not body.strip():
        raise _Refused(f"refused: empty body — `replace-file` will not blank {rel}.")
    text = body.replace("\r\n", "\n")
    old_lines, new_lines = before.text.split("\n"), text.split("\n")
    added = sum((collections.Counter(new_lines) - collections.Counter(old_lines)).values())
    removed = sum((collections.Counter(old_lines) - collections.Counter(new_lines)).values())
    lines = _commit(root, path, before, text, dry_run=dry_run)
    changed = 0 if lines[0].startswith("skip") else 1
    return _pass(lines, file=rel, changed=changed, added=added, removed=removed, dry_run=dry_run)


def _json_kind(value: object) -> str:
    """The JSON shape of a plan value, for refusal wording."""
    if isinstance(value, bool):
        return "a boolean"
    if isinstance(value, str):
        return "a string"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "an object"
    return "null"


def _plan_ops(plan_text: str) -> list[dict]:
    try:
        plan = json.loads(plan_text)
    except json.JSONDecodeError as exc:
        raise _Refused(f"the plan is not valid JSON ({exc.msg} at line {exc.lineno}).") from None
    ops = plan.get("ops") if isinstance(plan, dict) else plan
    if not isinstance(ops, list) or not ops:
        raise _Refused("the plan holds no ops: expected a list, or an object with an \"ops\" list.")
    required = {
        "replace": ("file", "old", "new"),
        "ensure-line": ("file", "line"),
        "set-read-when": ("file", "value"),
        "write": ("file", "text"),
        "replace-file": ("file", "text"),
    }
    for i, op in enumerate(ops, 1):
        if not isinstance(op, dict) or op.get("op") not in required:
            kinds = ", ".join(sorted(required))
            raise _Refused(f"plan op {i}: unknown op {op.get('op') if isinstance(op, dict) else op!r} (one of {kinds}).")
        missing = [key for key in required[op["op"]] if key not in op]
        if missing:
            raise _Refused(f"plan op {i} ({op['op']}): missing {', '.join(missing)}.")
        # Every required field is a text field. A wrong-typed value must
        # refuse here, in validation — the ops coerce with str() as they
        # run, so an unchecked list or number would be written into the
        # target document as its Python repr and reported as a success.
        # Validating the whole plan before op 1 runs also keeps a plan
        # with one bad op from writing anything at all.
        for key in required[op["op"]]:
            if not isinstance(op[key], str):
                raise _Refused(
                    f"plan op {i} ({op['op']}): \"{key}\" must be a string, got {_json_kind(op[key])}."
                )
        if op["op"] == "ensure-line" and op.get("after") is not None and not isinstance(op["after"], str):
            raise _Refused(
                f"plan op {i} (ensure-line): \"after\" must be a string, got {_json_kind(op['after'])}."
            )
    return ops


def op_apply(root: Path, plan_text: str, *, dry_run: bool) -> Found:
    ops = _plan_ops(plan_text)
    # Validate every target up front, the way the demo's callers relied
    # on: a plan that names a missing file fails before anything moves.
    for i, op in enumerate(ops, 1):
        if op["op"] in ("replace", "ensure-line", "set-read-when", "replace-file"):
            try:
                _load_target(root, str(op["file"]))
            except _Refused as exc:
                raise _Refused(f"plan op {i}: {exc}") from None
        elif docio.resolve_under(root, str(op["file"])) is None:
            raise _Refused(f"plan op {i}: refused: {op['file']} is outside the tree (or under .git).")
    lines: list[str] = []
    changed = 0
    for i, op in enumerate(ops, 1):
        kind = op["op"]
        try:
            if kind == "replace":
                found = op_replace(root, str(op["file"]), str(op["old"]), str(op["new"]), dry_run=dry_run)
            elif kind == "ensure-line":
                found = op_ensure_line(root, str(op["file"]), str(op["line"]), op.get("after"), dry_run=dry_run)
            elif kind == "set-read-when":
                found = op_set_read_when(root, str(op["file"]), str(op["value"]), dry_run=dry_run)
            elif kind == "write":
                found = op_write(root, str(op["file"]), str(op["text"]), dry_run=dry_run)
            else:
                found = op_replace_file(root, str(op["file"]), str(op["text"]), dry_run=dry_run)
        except (_Refused, docio.WriteError) as exc:
            lines.append(f"op {i} ({kind}): {exc}")
            lines.append(f"ops 1-{i - 1} were already applied; the plan stopped here.")
            return _fail(lines, ops=len(ops), applied=i - 1, changed=changed, dry_run=dry_run)
        changed += int(found.fields.get("changed", 0))
        lines.extend(f"op {i} ({kind}): {line}" for line in found.lines)
    return _pass(lines, ops=len(ops), changed=changed, dry_run=dry_run)


def op_check(root: Path) -> Found:
    """The demo's post-edit routing check: run prove load-graph."""
    try:
        from gameright.prove.loadgraph import load_graph
    except ImportError:
        return _fail(
            ["patch check runs gameright prove load-graph, and the "
             "gameright-prove package is not installed here."],
            action="check",
        )
    found = load_graph(root)
    lines = ["patch check: gameright prove load-graph"] + list(found.lines)
    fields = dict(found.fields)
    fields["action"] = "check"
    return Found(status=found.status, lines=lines, fields=fields)


def build_patch(root: Path, action: str, opts: dict) -> Found:
    """Run one patch action against ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a patch target")
    try:
        if action == "replace":
            old = _arg_text(opts.get("old"), opts.get("old_file"), root, "old")
            new = _arg_text(opts.get("new"), opts.get("new_file"), root, "new")
            return op_replace(root, str(opts.get("file") or ""), old, new, dry_run=bool(opts.get("dry_run")))
        if action == "ensure-line":
            if not opts.get("line"):
                raise _Refused("pass --line with the line to add.")
            line = _arg_text(opts.get("line"), None, root, "line")
            return op_ensure_line(root, str(opts.get("file") or ""), line, opts.get("after"), dry_run=bool(opts.get("dry_run")))
        if action == "set-read-when":
            return op_set_read_when(root, str(opts.get("file") or ""), str(opts.get("value") or ""), dry_run=bool(opts.get("dry_run")))
        if action == "write":
            body = _body_text(opts.get("text"), opts.get("text_file"), opts.get("b64"), root, "text")
            return op_write(
                root, str(opts.get("file") or ""), body,
                dry_run=bool(opts.get("dry_run")), bom=bool(opts.get("bom")), append=bool(opts.get("append")),
            )
        if action == "replace-file":
            body = _body_text(opts.get("text"), opts.get("text_file"), opts.get("b64"), root, "text")
            return op_replace_file(root, str(opts.get("file") or ""), body, dry_run=bool(opts.get("dry_run")))
        if action == "apply":
            plan_arg = str(opts.get("plan") or "")
            if not plan_arg:
                raise _Refused("pass --plan with the JSON plan file.")
            cand = Path(plan_arg)
            plan_path = cand if cand.is_absolute() else root / cand
            if not plan_path.is_file():
                plan_path = cand
            if not plan_path.is_file():
                raise _Refused(f"plan file {plan_arg} is not a file.")
            try:
                plan_text = docio.read_text(plan_path).text
            except (OSError, UnicodeDecodeError):
                raise _Refused(f"plan file {plan_arg} is not readable UTF-8 text.") from None
            return op_apply(root, plan_text, dry_run=bool(opts.get("dry_run")))
        if action == "check":
            return op_check(root)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)
    return _fail([f"unknown patch action {action!r} (one of {', '.join(ACTIONS)})."], action=action, changed=0)


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def patch(ctx) -> tuple[str, dict]:
    return _action_result(
        ctx,
        build_patch,
        (
            "file", "old", "old_file", "new", "new_file", "line", "after",
            "value", "text", "text_file", "b64", "plan", "bom", "append", "dry_run",
        ),
    )
