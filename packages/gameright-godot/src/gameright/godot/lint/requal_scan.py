from __future__ import annotations
import re
from bisect import bisect_right
from pathlib import Path
from gameright.doc import docio


# Cluster-folder naming rule (the demo's design/refactor.md "Cluster
# folders"): helper `<stem>_<rest>.gd` lives at `<dir>/<stem>/<name>.gd`
# with the repeated stem trimmed (`<rest>`), unless `<rest>` is generic
# or too short or collides with another basename in the repo; then a
# qualifier is kept (last stem token, then more tokens, up to the full
# old name).
GENERIC = frozenset(
    "util utils parts misc core data base common helper helpers main types fx io act view flow text build host node page pages "
    "ui hub sub api ready near best late early step walk door draw kit norm make town bag req use meta prog roll geo quad span "
    "fold args pose rim spec emit dump set run stream bake val lock tick pack gate cells web desk pool anim chest prompt".split()
)


def helper_basenames(stem: str, keys: list[str], taken: set[str]) -> dict[str, str]:
    """{key: file basename without .gd} for helper keys in cluster folder `<stem>/`.

    `taken` = basenames (no .gd) already in the repo that these must not
    equal (facades, loose scripts, other helpers).
    """
    toks = stem.split("_")
    rest = {k: (k[len(stem) + 1 :] if k.startswith(stem + "_") else k) for k in keys}
    level = {k: (1 if rest[k] in GENERIC or len(rest[k]) <= 2 else 0) for k in keys}

    def cand(k: str) -> str:
        n = level[k]
        if n == 0:
            return rest[k]
        return "_".join(toks[-n:] + [rest[k]]) if n <= len(toks) else stem + "_" + rest[k]

    for _ in range(len(toks) + 3):
        groups: dict[str, list[str]] = {}
        for k in keys:
            groups.setdefault(cand(k), []).append(k)
        bump = False
        for name, ks in groups.items():
            if len(ks) > 1 or name in taken:
                for k in ks:
                    if level[k] <= len(toks):
                        level[k] += 1
                        bump = True
        if not bump:
            break
    return {k: cand(k) for k in keys}


DEF = re.compile(r"^(?:static\s+)?func\s+(\w+)|^const\s+(\w+)|^(?:static\s+)?var\s+(\w+)", re.M)


def kinds(text: str) -> list[str]:
    """Per-char class: c code, m comment, s string (single-line and triple quotes)."""
    out = ["c"] * len(text)
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "#":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out[i:j] = "m" * (j - i)
            i = j
        elif ch in "\"'":
            tri = text.startswith(ch * 3, i)
            q = ch * 3 if tri else ch
            j = i + len(q)
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text.startswith(q, j):
                    j += len(q)
                    break
                if not tri and text[j] == "\n":
                    break
                j += 1
            j = min(j, n)
            out[i:j] = "s" * (j - i)
            i = j
        else:
            i += 1
    return out


def defs(text: str) -> dict[str, str]:
    """name -> 'f' (func) or 'v' (const/var), top level only."""
    d = {}
    for m in DEF.finditer(text):
        d[m.group(1) or m.group(2) or m.group(3)] = "f" if m.group(1) else "v"
    return d


def find(text: str, name: str, cls: list[str], call: bool) -> dict[str, list[int]]:
    hits: dict[str, list[int]] = {"c": [], "m": [], "s": []}
    for m in re.finditer(r"(?<![\w.])" + re.escape(name) + (r"(?=\()" if call else r"\b"), text):
        ls = text.rfind("\n", 0, m.start()) + 1
        if re.match(r"\s*(static\s+)?(func|var|const)\s+$", text[ls : m.start()]):
            continue
        hits[cls[m.start()]].append(m.start())
    return hits


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _line_starts(text: str) -> list[int]:
    """Offsets where each line of TEXT starts, built in one pass:
    _line_at(starts, pos) == line_of(text, pos), without rescanning
    the text per position."""
    return [0] + [m.end() for m in re.finditer("\n", text)]


def _line_at(starts: list[int], pos: int) -> int:
    return bisect_right(starts, pos)


def _read_from(path: Path, overlay: dict[Path, str] | None) -> str | None:
    """A file's text, from the overlay (unwritten outputs) when present."""
    if overlay is not None and path.resolve() in overlay:
        return overlay[path.resolve()]
    if not path.is_file():
        return None
    try:
        return docio.read_text(path).text
    except (OSError, UnicodeDecodeError):
        return None


def modules(
    text: str, path: Path, root: Path, overlay: dict[Path, str] | None = None
) -> dict[str, dict[str, str]]:
    """{preload alias: defs} for FILE's own preloads in its folder or cluster folder."""
    mods = {}
    for m in re.finditer(r'^const\s+(\w+)\s*(?::[^=]*)?:?=\s*preload\("res://([^"]+)"\)', text, re.M):
        f = root / m.group(2)
        here = path.resolve().parent
        body = _read_from(f, overlay)
        if body is not None and f.resolve() != path.resolve() and f.parent.resolve() in (here, here / path.stem):
            mods[m.group(1)] = defs(body)
    return mods


def auto_syms(
    text: str, path: Path, root: Path, overlay: dict[Path, str] | None = None
) -> tuple[list[tuple[str, str, bool]], list[str]]:
    """(name, module, call-only) triples a bare name should be qualified with."""
    own, mods = defs(text), modules(text, path, root, overlay)
    owners: dict[str, list[str]] = {}
    for mod, d in mods.items():
        for n in d:
            if n not in own:
                owners.setdefault(n, []).append(mod)
    cls = kinds(text)
    syms, notes = [], []
    for n, mm in sorted(owners.items()):
        kind = {mods[m][n] for m in mm}
        call = kind == {"f"}
        hits = find(text, n, cls, call)
        if not hits["c"] and not any(hits[k] for k in "ms"):
            continue
        if len(mm) > 1:
            notes.append(f"ambiguous {n}: {', '.join(mm)} (use --sym)")
            continue
        syms.append((n, mm[0], call))
    return syms, notes
