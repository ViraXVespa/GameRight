from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, _rel
from .args import ACTIONS, _Refused, _arg_text
from .write import _body_text, op_replace_file, op_write
from .apply import op_apply, op_check
from .replace import op_ensure_line, op_replace, op_set_read_when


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
