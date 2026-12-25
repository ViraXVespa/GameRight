from __future__ import annotations
import json
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, _rel
from .args import _Refused, _load_target
from .replace import op_ensure_line, op_replace, op_set_read_when
from .write import op_replace_file, op_write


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
