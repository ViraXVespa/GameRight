from __future__ import annotations
import re
from .patterns import CALL_RES_RE, HOSTS, WRAP_LOAD_RE


class GraphReceivers:
    def _unresolved(
self, rel: str, name: str, is_fn: bool, var_owners, recv: list[str], nargs: int = -1) -> tuple[list[str], str]:
        cands = list(self.defs[name]) if is_fn else []
        if nargs >= 0 and cands:
            fit = [c for c in cands if self.scripts[c].arity[name][0] <= nargs <= self.scripts[c].arity[name][1]]
            if not fit:
                # No def takes this many args: an engine/inner-class method of the same name (e.g. Vector3.dot).
                # Only private names are worth a warning; public ones get no edge.
                if name.startswith("_"):
                    self.arity_miss.append((rel, name, nargs, cands))
                    return cands, "arity_mismatch"
                return [], ""
            cands = fit
        cands += [r for r in var_owners.get(name, ()) if r not in cands]
        if not cands:
            return [], ""
        if len(recv) == 1 and recv[0] in HOSTS:
            near = self.related(rel)
            close = [c for c in cands if c in near]
            if close:
                return [(c, "host" if c in close else "unresolved") for c in cands], ""
        return cands, "unresolved"

    @staticmethod
    def _receiver(code: str, toks: list, ti: int, raw: str = ""):
        """None for a bare name; else the dotted receiver chain before it (['?'] when it ends in ) or ])."""
        a = toks[ti][0]
        j = a - 1
        while j >= 0 and code[j] in " \t":
            j -= 1
        if j < 0 or code[j] != ".":
            return None
        chain = []
        k = ti
        pos = j
        while True:
            q = pos - 1
            while q >= 0 and code[q] in " \t":
                q -= 1
            if q < 0 or not (code[q].isalnum() or code[q] == "_"):
                if q >= 0 and code[q] == ")":
                    m = CALL_RES_RE.search(raw[:q + 1]) or WRAP_LOAD_RE.search(raw[:q + 1])
                    if m:
                        return ["@" + m.group(1)] + chain
                    m = re.search(r"(?<![\w.])([A-Za-z_]\w*)[ \t]*\.[ \t]*new\([^()]*\)$", code[:q + 1])
                    if m:
                        return [m.group(1)] + chain
                    m = re.search(r"(?<![\w.])([A-Za-z_]\w*)\(\s*\)$", code[:q + 1])
                    if m:
                        return ["#" + m.group(1)] + chain
                    # `load("res://x.gd")._helper().fn(..)`: whatever x.gd's `_helper()` returns (`return load(..)`).
                    m = re.search(r"\b(?:pre)?load\([ \t]*\"res://([^\"]+\.gd)\"[ \t]*\)[ \t]*\.[ \t]*([A-Za-z_]\w*)\([ \t]*\)$", raw[:q + 1])
                    if m:
                        return ["&" + m.group(1) + "::" + m.group(2)] + chain
                return ["?"] + chain if q >= 0 and code[q] in ")]\"'" else (chain or ["?"])
            k -= 1
            while k >= 0 and toks[k][1] != q + 1:
                k -= 1
            if k < 0:
                return ["?"]
            chain.insert(0, toks[k][2])
            p = toks[k][0] - 1
            while p >= 0 and code[p] in " \t":
                p -= 1
            if p < 0 or code[p] != ".":
                return chain
            pos = p
