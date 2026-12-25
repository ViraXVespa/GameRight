from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, _rel
from .args import _Refused, _commit, _load_target, _near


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
