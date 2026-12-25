from __future__ import annotations
import re
from .patterns import CALLISH, FUNC_RE, IDENT_ONLY_RE
from .text import _bindable_param_type, _param_parts, _paren_text, _split_top, code_of, strings_of


class GraphParams:
    def _bind_params(self) -> None:
        """Bind a GDScript/Array parameter to a script union only when every seen call site passes a resolved script/list value.

        An untyped or string/`call("name")` site for the same function name taints every def: better to leave
        the param unresolved than to treat a real dynamic callee as a known list member. List-valued arguments
        and `for x in list` bindings propagate until stable so `apply(host, SKINS)` can type `skin`.
        """
        sources: dict[tuple[str, str, str], set[str]] = {}
        tainted: set[tuple[str, str, str]] = set()
        sites: list[tuple[str, str, str, str, str, str]] = []
        dyn = set()
        for rel, s in self.scripts.items():
            for raw in s.lines:
                for hit in strings_of(raw):
                    if hit in self.defs and CALLISH.search(code_of(raw)):
                        dyn.add(hit)
        for rel, s in self.scripts.items():
            i, n = 0, len(s.lines)
            while i < n:
                code = code_of(s.lines[i])
                owner = s.owner_of(i)
                if FUNC_RE.match(code.split("#", 1)[0]):
                    i += 1
                    continue
                for m in re.finditer(r"(?:(?P<recv>[A-Za-z_]\w*)[ \t]*\.[ \t]*)?(?P<fn>[A-Za-z_]\w*)[ \t]*\(", code):
                    fname = m.group("fn")
                    if fname not in self.defs or fname in ("if", "elif", "while", "for", "match", "when", "func"):
                        continue
                    paren = _paren_text(s.lines, i, m.end() - 1)
                    if not paren:
                        continue
                    args = _split_top(paren[2])
                    recv_name = m.group("recv")
                    callees: list[tuple[str, str]] = []
                    fn_owner = owner if owner != "<file>" else ""
                    if recv_name:
                        base = self.resolve(rel, [recv_name], 0, fn_owner)
                        if base:
                            callees = [(base, fname)] if fname in self.scripts[base].funcs else []
                        elif base == "":
                            for t in self.defs[fname]:
                                for pname in self.scripts[t].locals.get(fname, ()):
                                    tainted.add((t, fname, pname))
                            continue
                        else:
                            continue
                    else:
                        t = self.find(rel, fname)
                        callees = [(t, fname)] if t else []
                    if fname in dyn:
                        for t, fn in (callees or [(d, fname) for d in self.defs[fname]]):
                            for pname in self.scripts[t].locals.get(fn, ()):
                                tainted.add((t, fn, pname))
                    for t, fn in callees:
                        head = code_of(self.scripts[t].lines[self.scripts[t].funcs[fn][1]])
                        pa = head.find("(")
                        got = _paren_text(self.scripts[t].lines, self.scripts[t].funcs[fn][1], pa) if pa >= 0 else None
                        # Call-site unions are only for GDScript/Array params (preload skin lists).
                        # A `pt: Node` annotation stays unresolved even if every visible site passes a script value.
                        parts = _param_parts(got[2] if got else "")
                        for idx, arg in enumerate(args):
                            if idx >= len(parts):
                                break
                            pname, ptyp = parts[idx]
                            if not _bindable_param_type(ptyp):
                                continue
                            sites.append((rel, fn_owner, t, fn, pname, arg))
                i += 1

        def lookup(rel: str, fn: str, expr: str):
            got = self._arg_scripts(rel, fn, expr)
            if got is not None:
                return got
            name = expr.strip()
            if not IDENT_ONLY_RE.match(name):
                return None
            sc = self.scripts[rel].fn_scope.get(fn, {}) if fn else {}
            keys = []
            if fn:
                keys.append((rel, fn, name))
                lname = sc.get("list", {}).get(name)
                if lname:
                    keys.append((rel, fn, lname))
            acc: set[str] = set()
            wait = False
            for key in keys:
                if key in tainted:
                    return None
                if key in sources:
                    acc.update(sources[key])
                elif key[2] in self.script_lists.get(rel, {}):
                    acc.update(self.script_lists[rel][key[2]])
                else:
                    wait = True
            if acc:
                return acc
            return "pending" if wait else None

        def propagate() -> bool:
            changed = False
            for rel, s in self.scripts.items():
                for fn, sc in s.fn_scope.items():
                    for local, lname in sc.get("list", {}).items():
                        src, dst = (rel, fn, lname), (rel, fn, local)
                        if src in tainted:
                            if dst not in tainted:
                                tainted.add(dst)
                                changed = True
                            continue
                        acc = set(sources.get(src, ()))
                        acc.update(self.script_lists.get(rel, {}).get(lname, ()))
                        if not acc:
                            continue
                        before = len(sources.get(dst, ()))
                        sources.setdefault(dst, set()).update(acc)
                        if len(sources[dst]) > before:
                            changed = True
            return changed

        changed = True
        while changed:
            changed = propagate()
            for rel, owner, t, fn, pname, arg in sites:
                key = (t, fn, pname)
                if key in tainted:
                    continue
                got = lookup(rel, owner, arg)
                if got == "pending":
                    continue
                if got is None:
                    tainted.add(key)
                    changed = True
                elif got:
                    before = len(sources.get(key, ()))
                    sources.setdefault(key, set()).update(got)
                    if len(sources[key]) > before:
                        changed = True
            if propagate():
                changed = True

        for (t, fn, pname), acc in sources.items():
            if (t, fn, pname) in tainted or not acc:
                continue
            sc = self.scripts[t].fn_scope.setdefault(fn, {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            sc.setdefault("scripts", {})[pname] = sorted(p for p in acc if p in self.scripts)
