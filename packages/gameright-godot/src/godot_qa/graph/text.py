from __future__ import annotations
import subprocess
from pathlib import Path
from .patterns import IDENT, IDENT_ONLY_RE, SKIP_PARTS, STR_RE


def code_of(raw: str) -> str:
    """The line with comments cut and string literal contents blanked (quotes and positions kept).

    Deliberately NOT unused.code_of, which shares this scan's
    shape: that one blanks the whole literal including its
    quotes (its callers count names, so a literal must leave no
    trace) and passes triple-quoted lines through untouched.
    This one keeps the quotes and the literal's width because
    the graph's analyses read string positions and shapes.
    Two readers, two truths — the split is a decision, not a
    copy waiting to be merged."""
    out, i, n = [], 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch == "#":
            break
        if ch in "\"'":
            j = i + 1
            while j < n and raw[j] != ch:
                j += 2 if raw[j] == "\\" else 1
            width = min(j, n - 1) + 1 - i
            out.append(ch + " " * (width - 2) + ch if width >= 2 else " " * width)
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def mask_multiline(text: str) -> tuple[list[str], set[int], list[tuple[int, str]]]:
    """Lines with every string that spans lines (triple-quoted, or a quote continued by a backslash) blanked to spaces,
    keeping line count and columns. Returns (lines, indices of its continuation lines, [(index, word)] inside them).
    Single-line strings stay as written: code_of/strings_of handle those per line. Comments end at the newline."""
    out, ml, words = [], set(), []
    buf, i, n, line = [], 0, len(text), 0
    while i < n:
        ch = text[i]
        if ch == "\n":
            out.append("".join(buf))
            buf, line, i = [], line + 1, i + 1
            continue
        if ch == "#":
            j = text.find("\n", i)
            j = n if j < 0 else j
            buf.append(text[i:j])
            i = j
            continue
        if ch in "\"'":
            q = text[i:i + 3] if text[i:i + 3] in ('"""', "'''") else ch
            j = i + len(q)
            while j < n and text[j:j + len(q)] != q and (len(q) == 3 or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            end = min(n, j + len(q))
            lit = text[i:end]
            if "\n" not in lit:
                buf.append(lit)
            else:
                first = True
                for part in lit.split("\n"):
                    if not first:
                        out.append("".join(buf))
                        buf, line = [], line + 1
                    if not first:
                        ml.add(line)
                    words.extend((line, w) for w in IDENT.findall(part))
                    keep = part[:len(q)] if first else ""
                    tail = part[-len(q):] if part.endswith(q) and not first else ""
                    buf.append(keep + " " * (len(part) - len(keep) - len(tail)) + tail)
                    first = False
            i = end
            continue
        buf.append(ch)
        i += 1
    out.append("".join(buf))
    if text.endswith("\n"):
        out.pop()
    return out, ml, words


def strings_of(raw: str) -> list[str]:
    head = raw
    cut = code_of(raw)
    if "#" in raw and len(cut) < len(raw):
        head = raw[:len(cut)]
    return [a or b for a, b in STR_RE.findall(head)]


def _split_top(text: str) -> list[str]:
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return [x for x in parts if x.strip()]


def _arity(line: str) -> tuple[int, int]:
    """(required, max) params of a one-line def; (0, 99) when it cannot tell."""
    code = code_of(line)
    a = code.find("(")
    depth, b = 0, -1
    for j in range(a, len(code)):
        if code[j] == "(":
            depth += 1
        elif code[j] == ")":
            depth -= 1
            if depth == 0:
                b = j
                break
    if a < 0 or b < 0:
        return (0, 99)
    params = _split_top(code[a + 1:b])
    if any(x.strip().startswith("...") for x in params):
        return (len([x for x in params if "=" not in x and not x.strip().startswith("...")]), 99)
    return (len([x for x in params if "=" not in x]), len(params))


def _call_args(code: str, at: int) -> int:
    """Argument count of the call starting at code[at] ('(' expected), -1 when it is not a call or spans lines."""
    j = at
    while j < len(code) and code[j] in " \t":
        j += 1
    if j >= len(code) or code[j] != "(":
        return -1
    depth = 0
    for k in range(j, len(code)):
        if code[k] in "([{":
            depth += 1
        elif code[k] in ")]}":
            depth -= 1
            if depth == 0:
                return len(_split_top(code[j + 1:k]))
    return -2


def _paren_text(lines: list[str], start_idx: int, start_col: int):
    """Inner text of the '(' at lines[start_idx][start_col], across lines. None if unclosed."""
    depth, inner, i, col = 0, [], start_idx, start_col
    while i < len(lines):
        code = code_of(lines[i])
        j = col if i == start_idx else 0
        while j < len(code):
            ch = code[j]
            if ch in "([{":
                depth += 1
                if depth > 1 or ch != "(":
                    inner.append(ch)
            elif ch in ")]}":
                depth -= 1
                if depth == 0:
                    return i, j + 1, "".join(inner)
                inner.append(ch)
            elif depth:
                inner.append(ch)
            j += 1
        if depth:
            inner.append("\n")
        i += 1
        col = 0
    return None


def _bindable_param_type(typ: str) -> bool:
    """True for params call-site unions may type: GDScript, Array, or Array[T] of those."""
    t = typ.strip()
    if t in ("GDScript", "Array"):
        return True
    if t.startswith("Array[") and t.endswith("]"):
        inner = t[6:-1].strip()
        return inner in ("GDScript", "Array", "")
    return False


def _param_parts(inner: str) -> list[tuple[str, str]]:
    """(name, type-or-empty) for each parameter in a func signature inner string."""
    out = []
    for raw in _split_top(inner):
        bit = raw.strip().lstrip(".")
        if bit.startswith("..."):
            bit = bit[3:].lstrip()
        if not bit or bit in ("self", "cls"):
            continue
        name = bit.split(":")[0].split("=")[0].strip()
        typ = ""
        if ":" in bit:
            typ = bit.split(":", 1)[1].split("=")[0].strip().split()[0] if bit.split(":", 1)[1].split("=")[0].strip() else ""
        if name and IDENT_ONLY_RE.match(name):
            out.append((name, typ))
    return out


def listing(root: Path) -> list[Path]:
    """Every tracked or untracked-but-not-ignored file (git), else a walk that skips vendor/cache folders.
    Directories named like files (node_modules/sql.js) are never returned."""
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, capture_output=True, check=True)
        names = [n for n in out.stdout.decode("utf-8", "replace").split("\0") if n]
        if names:
            return sorted(p for n in names if not SKIP_PARTS.intersection(n.split("/")) for p in [root / n] if p.is_file())
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(p for p in root.rglob("*") if p.is_file() and not SKIP_PARTS.intersection(p.relative_to(root).parts))
