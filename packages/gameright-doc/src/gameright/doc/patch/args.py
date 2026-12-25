from __future__ import annotations
from pathlib import Path
from .. import docio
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
