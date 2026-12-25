from __future__ import annotations
import re
from dataclasses import dataclass
from .. import docio


MAIN_FILE = "tunables.md"


# The demo's systems keep their shipped relative order in a merged
# read (the old hardcoded list read combat, then world, then
# economy — not alphabetical); any further system a tree declares
# sorts after them, suffix-alphabetical, so a merged read over a
# demo-shaped tree is byte-for-byte the read it has always been.
PREFERRED_ORDER = ("combat", "world", "economy")


ACTIONS = ("get", "set", "add", "list", "diff", "range")


KEY_RE = re.compile(r"`([^`]+)`")


SLASH_RE = re.compile(r"\s*/\s*")


LIST_SHOWN = 40


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


@dataclass
class Hit:
    key_cell: str
    live_cell: str
    aliases: list[str]
    section: str
    index: int  # 0-based line index in its file
    live_col: int
    n_cols: int


def _aliases(key_cell: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def add(raw: str) -> None:
        token = raw.strip().strip("`")
        if not token:
            return
        if token.lower() not in seen:
            seen.add(token.lower())
            out.append(token)

    for tick in KEY_RE.findall(key_cell):
        add(tick)
        for part in SLASH_RE.split(tick):
            add(part)
    plain = KEY_RE.sub(r"\1", key_cell)
    for part in SLASH_RE.split(plain):
        add(part)
    add(key_cell)
    return out


def parse_hits(text: str) -> list[Hit]:
    """Every tunables row in a doc's text, in file order."""
    hits: list[Hit] = []
    section = ""
    headers: list[str] | None = None
    live_col, key_col = 1, 0
    for i, line in enumerate(text.split("\n")):
        if line.startswith("## "):
            section = line[3:].strip()
            headers = None
            continue
        if not line.startswith("|"):
            headers = None
            continue
        cells = docio.table_cells(line)
        if not cells or set(cells[0]) <= set("-: "):
            continue
        low = [c.lower() for c in cells]
        if "key" in low or "parameter" in low:
            headers = low
            key_col = low.index("key") if "key" in low else low.index("parameter")
            if "live default" in low:
                live_col = low.index("live default")
            elif "live" in low:
                live_col = low.index("live")
            else:
                live_col = min(1, len(cells) - 1)
            continue
        if headers is None or key_col >= len(cells) or live_col >= len(cells):
            continue
        hits.append(
            Hit(
                key_cell=cells[key_col],
                live_cell=cells[live_col],
                aliases=_aliases(cells[key_col]),
                section=section,
                index=i,
                live_col=live_col,
                n_cols=len(cells),
            )
        )
    return hits


def _norm(token: str) -> str:
    return token.strip().strip("`").lower()


def find_hits(hits: list[Hit], needle: str) -> list[Hit]:
    """Exact alias match, then substring, then token-set (the demo's order)."""
    want = _norm(needle)
    if not want:
        return []
    exact = [h for h in hits if any(_norm(a) == want for a in h.aliases)]
    if exact:
        return exact
    sub = [h for h in hits if any(want in _norm(a) or _norm(a) in want for a in h.aliases)]
    if sub:
        return sub
    toks = {t.rstrip("s") for t in re.split(r"[^a-z0-9]+", needle.lower()) if t}
    return [
        h
        for h in hits
        if toks and any(toks <= {t.rstrip("s") for t in re.split(r"[^a-z0-9]+", a.lower()) if t} for a in h.aliases)
    ]


def set_live_cell(line: str, live_col: int, value: str) -> str:
    """One table row with its Live cell replaced (line ending untouched)."""
    cells = docio.table_cells(line)
    while len(cells) <= live_col:
        cells.append("")
    cells[live_col] = value
    return "| " + " | ".join(cells) + " |"


def insert_row(lines: list[str], after: Hit, key_cell: str, live: str) -> list[str]:
    """A new row after ``after`` in the same table; other cells are `-`."""
    cells = ["-"] * after.n_cols
    cells[0] = key_cell
    cells[after.live_col] = live
    row = "| " + " | ".join(cells) + " |"
    return lines[: after.index + 1] + [row] + lines[after.index + 1:]
