from __future__ import annotations
import base64
import binascii
import collections
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, _rel
from .args import _Refused, _arg_text, _commit, _load_target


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
