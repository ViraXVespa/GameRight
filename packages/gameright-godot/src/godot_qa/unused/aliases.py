from __future__ import annotations
import re
from collections import Counter, defaultdict
from pathlib import Path
from .config import DEFAULT_CONFIG, UnusedConfig
from .scan import files_of, scan


ALIAS_RE = re.compile(r"^(?:static[ \t]+)?const[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"']")


def code_of(raw: str) -> str:
    """Line with comments and string literals blanked (whole-identifier literals are kept as dynamic refs elsewhere).

    Deliberately NOT graph.code_of, which shares this scan's
    shape: that one keeps the quotes and the literal's width
    (its analyses read string positions); this one blanks the
    whole literal including quotes (its callers count names,
    so a literal must leave no trace) and passes a line
    carrying a triple-quote marker through untouched, since a
    multiline string's extent is not this line's to judge.
    Two readers, two truths — the split is a decision, not a
    copy waiting to be merged."""
    if '"""' in raw or "'''" in raw:
        return raw
    out = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == "#":
            break
        if ch in "\"'":
            j = i + 1
            while j < n and raw[j] != ch:
                j += 2 if raw[j] == "\\" else 1
            out.append(" " * (j + 1 - i))
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def dead_aliases(root: Path, known: list, config: UnusedConfig = DEFAULT_CONFIG) -> list[tuple[str, int, str, int]]:
    """`const X := preload(...)` aliases never used in their own file and never read as `.X` elsewhere
    (the bare-name count cannot see these when other files reuse the alias name)."""
    texts: dict[str, list[str]] = {}
    for path in files_of(root):
        if path.suffix == ".gd":
            texts[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8", errors="replace").splitlines()
    dotted: set[str] = set()
    for lines in texts.values():
        for raw in lines:
            dotted.update(re.findall(r"\.[ \t]*([A-Za-z_]\w*)", code_of(raw)))
    seen = {(r, ln) for r, ln, _n, _s in known}
    dead = []
    # scan() runs once per line per file, not per line per alias:
    # the first candidate in a file builds its per-line name counts;
    # an alias's uses are the file total minus its own line's count.
    counts: dict[str, tuple[list[Counter], Counter]] = {}
    for rel, lines in texts.items():
        for lineno, raw in enumerate(lines, 1):
            matched = ALIAS_RE.match(raw.split("#", 1)[0])
            if not matched or (rel, lineno) in seen or rel in config.keep_decls:
                continue
            name = matched.group(1)
            if name in dotted:
                continue
            if rel not in counts:
                per_line = [Counter(n for n, _q in scan(ln)) for ln in lines]
                counts[rel] = (per_line, sum(per_line, Counter()))
            per_line, total = counts[rel]
            uses = total[name] - per_line[lineno - 1][name]
            if uses == 0:
                dead.append((rel, lineno, name, 0))
    return dead
