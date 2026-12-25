from __future__ import annotations
from bisect import bisect_right
from .patterns import IDENT_ONLY_RE, LIST_HEAD_RE
from .text import _split_top, code_of


class ScriptLists:
    def _parse_list_idents(self) -> None:
        """Record const/var arrays whose every element is a bare identifier (preload/class aliases later)."""
        i, n = 0, len(self.lines)
        while i < n:
            head = code_of(self.lines[i])
            m = LIST_HEAD_RE.match(head)
            if not m:
                i += 1
                continue
            name, rest = m.group(1), m.group(2)
            depth = 1
            for ch in rest:
                if ch == "[":
                    depth += 1
                elif ch == "]":
                    depth -= 1
            buf, j = rest, i
            while depth > 0 and j + 1 < n:
                j += 1
                nxt = code_of(self.lines[j])
                buf += " " + nxt
                for ch in nxt:
                    if ch == "[":
                        depth += 1
                    elif ch == "]":
                        depth -= 1
            if depth != 0 or "]" not in buf:
                i += 1
                continue
            inner = buf[:buf.rfind("]")]
            elems = [x.strip() for x in _split_top(inner)]
            if elems and all(IDENT_ONLY_RE.match(e) for e in elems):
                self.list_idents.setdefault(name, elems)
            i = j + 1

    def inner_at(self, idx: int):
        i = bisect_right(self._inner_starts, idx) - 1
        if i >= 0:
            c = self._inner_spans[i]
            if c[1] <= idx < c[2]:
                return c
        return None

    def owner_of(self, idx: int) -> str:
        c = self.inner_at(idx)
        if c:
            return f"<class:{c[0]}>"
        i = bisect_right(self._func_starts, idx) - 1
        if i >= 0:
            s, e, name = self._func_spans[i]
            if s <= idx < e:
                return name
        return "<file>"
