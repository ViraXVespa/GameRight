from __future__ import annotations
from pathlib import Path
from .marker import Item, KINDS, decl_span, declared_names, doc_span


def resolve(root: Path, it: Item) -> tuple[str, list[str]]:
    """(error, body lines) for one item. error '' when it resolves."""
    path, _, rest = it.ref.partition("#") if it.kind == "doc" else (it.ref, "", "")
    if it.kind == "func":
        path, _, name = it.ref.partition(":")
    path = path.strip()
    f = root / path
    if not f.is_file():
        return f"missing file {path}", []
    try:
        lines = f.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        return f"unreadable {path}: {exc}", []
    if it.kind == "func":
        span = decl_span(lines, name, path)
        if span is None:
            return f"no declaration {name} in {path}", []
        return "", [f"(L{span[0] + 1}-{span[1]})"] + lines[span[0]:span[1]]
    if it.kind == "doc" and rest:
        span = doc_span(lines, rest)
        if span is None:
            return f"no heading {rest!r} in {path}", []
        return "", [f"(L{span[0]}-{span[1]})"] + lines[span[0] - 1:span[1]]
    if it.kind == "names":
        names = declared_names(lines, path)
        return "", [", ".join(names) or "(none declared)"]
    if it.kind not in KINDS:
        return f"unknown kind {it.kind}", []
    a, b = it.lines or (1, len(lines))
    if a < 1 or b > len(lines) or a > b:
        return f"range L{a}-{b} outside {path} (1-{len(lines)})", []
    return "", [f"(L{a}-{b})"] + lines[a - 1:b]
