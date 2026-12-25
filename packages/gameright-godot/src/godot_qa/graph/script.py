from __future__ import annotations
import re
from .patterns import ALIAS_RE, ASSIGN_ALIAS_RE, CHAIN_RE, CLASS_RE, DBG_ALIAS_RE, DBG_CALL_RE, DIR_PREFIX_RE, EXTENDS_RE, FOR_IN_RE, FOR_LOAD_LIST_RE, FUNC_RE, INNER_DECL_RE, INNER_RE, LOCAL_HELPER_RE, LOCAL_RE, NEW_INIT_RE, PATH_CONST_RE, REBIND_ALIAS_RE, RES_RE, RETCALL_RE, RET_LOAD_RE, SELF_NEW_RE, TYPE_RE, UID_RE, VAR_RE
from .text import _arity, _param_parts, _paren_text, code_of, mask_multiline
from .lists import ScriptLists


class Script(ScriptLists):
    def __init__(self, rel: str, text: str):
        self.rel = rel
        self.raw = text.splitlines()
        self.lines, self.ml_lines, self.ml_words = mask_multiline(text)
        self.inner: list[tuple[str, int, int, set[str]]] = []  # inner classes: (name, start idx, end idx, names declared inside)
        self.size = len(text.encode("utf-8"))
        self.funcs: dict[str, tuple[int, int, int]] = {}  # name -> (lineno, start idx, end idx)
        self.vars: dict[str, int] = {}
        self.exported: set[str] = set()
        self.parent = ""
        self.klass = ""
        self.aliases: dict[str, str] = {}
        self.dbg_aliases: dict[str, str] = {}
        self.loads: set[str] = set()
        self.dbg_names: set[str] = set()
        self.dir_prefixes: set[str] = set()
        self.uids: set[str] = set()
        self.var_type: dict[str, str] = {}
        self.var_chain: dict[str, str] = {}
        self.alias_targets: set[str] = set()
        self.dbg_targets: set[str] = set()
        self.list_idents: dict[str, list[str]] = {}
        self.path_consts: dict[str, str] = {}
        self.fn_scope: dict[str, dict[str, dict[str, str]]] = {}
        pend = []
        starts = []
        for i, raw in enumerate(self.lines):
            head = raw.split("#", 1)[0]
            m = FUNC_RE.match(head)
            if m:
                starts.append((i, m.group(1)))
            is_func = bool(m)
            m = VAR_RE.match(head)
            if m and not raw[:1].isspace():
                self.vars.setdefault(m.group(1), i + 1)
                if "@export" in head:
                    self.exported.add(m.group(1))
            m = EXTENDS_RE.match(head)
            if m:
                self.parent = m.group(1) or m.group(2)
            m = CLASS_RE.match(head)
            if m:
                self.klass = m.group(1)
            inner = raw[:1].isspace()
            for m in ALIAS_RE.finditer(head):
                self.alias_targets.add(m.group(2))
                if inner:
                    pend.append((i, "alias", m.group(1), m.group(2)))
                else:
                    self.aliases[m.group(1)] = m.group(2)
            for m in RETCALL_RE.finditer(head):
                self.alias_targets.add(m.group(2))
                pend.append((i, "ret", m.group(1), m.group(2) + "::" + m.group(3)))
            m = CHAIN_RE.match(head)
            if m:
                if inner:
                    pend.append((i, "chain", m.group(1), m.group(2)))
                else:
                    self.var_chain.setdefault(m.group(1), m.group(2))
            # Func signatures are parsed into fn_scope after spans are known; do not leak params
            # into file-level var_type (a `pt: Node` parameter must not type every `pt` in the file).
            if not is_func:
                m = NEW_INIT_RE.search(head)  # `var g: Node3D = PickupS.new()`: the instance is PickupS, not just Node3D
                if m:
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2))
                for m in TYPE_RE.finditer(head):
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2) or m.group(3)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2) or m.group(3))
                m = ASSIGN_ALIAS_RE.search(head)
                if m:
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2))
                elif not head.lstrip().startswith(("const", "var", "for")):
                    m = REBIND_ALIAS_RE.match(head)
                    if m and inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
            m = LOCAL_HELPER_RE.match(head) if inner else None
            if m:
                pend.append((i, "helper", m.group(1), m.group(2)))
            m = FOR_IN_RE.search(head)
            if m:
                pend.append((i, "list", m.group(1), m.group(2)))
            m = SELF_NEW_RE.match(head)
            if m:
                pend.append((i, "alias", m.group(1), rel))
            m = FOR_LOAD_LIST_RE.search(head)
            if m:
                pend.append((i, "loadlist", m.group(1), f"{m.group(2) or '@' + m.group(3)}|{m.group(4)}"))
            m = PATH_CONST_RE.match(head)
            if m:
                self.path_consts[m.group(1)] = m.group(2)
            for m in DBG_ALIAS_RE.finditer(head):
                self.dbg_targets.add(m.group(2))
                if inner:
                    pend.append((i, "dbg", m.group(1), m.group(2)))
                else:
                    self.dbg_aliases[m.group(1)] = m.group(2)
            for m in DBG_CALL_RE.finditer(head):
                self.dbg_names.add(m.group(1))
            for m in RES_RE.finditer(raw):
                self.loads.add(m.group(1))
            for m in DIR_PREFIX_RE.finditer(raw):
                self.dir_prefixes.add(m.group(1))
            self.uids.update(UID_RE.findall(raw))
        self.arity: dict[str, tuple[int, int]] = {}
        for i, name in starts:
            self.arity.setdefault(name, _arity(self.lines[i]))
        for i, raw in enumerate(self.lines):
            m = INNER_RE.match(raw)
            if m:
                end = i + 1
                while end < len(self.lines) and (not self.lines[end].strip() or self.lines[end][:1].isspace() or self.lines[end].startswith("#") or end in self.ml_lines):
                    end += 1
                names = set()
                for ln in self.lines[i + 1:end]:
                    names.update(INNER_DECL_RE.findall(ln))
                self.inner.append((m.group(1), i, end, names))
        for k, (i, name) in enumerate(starts):
            end = i + 1
            while end < len(self.lines):
                ln = self.lines[end]
                if ln and not ln[0].isspace() and not ln.startswith("#") and end not in self.ml_lines:
                    break
                end += 1
            self.funcs.setdefault(name, (i + 1, i, end))
        # Lookup indexes for inner_at/owner_of, built once here: the
        # spans are disjoint and start-ordered by construction (each
        # ends at the next top-level line; a masked multiline line
        # never starts one), so lookups bisect instead of scanning.
        self._func_spans = sorted((s, e, n) for n, (_l, s, e) in self.funcs.items())
        self._func_starts = [s for s, _e, _n in self._func_spans]
        self._inner_spans = sorted(self.inner, key=lambda c: c[1])
        self._inner_starts = [c[1] for c in self._inner_spans]
        self._parse_list_idents()
        for i, kind, name, val in pend:
            sc = self.fn_scope.setdefault(self.owner_of(i), {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            sc.setdefault(kind, {}).setdefault(name, val)
        self.locals: dict[str, set[str]] = {}
        self.func_ret: dict[str, str] = {}
        for name, (_ln, a, e) in self.funcs.items():
            head = code_of(self.lines[a])
            pa = head.find("(")
            got = _paren_text(self.lines, a, pa) if pa >= 0 else None
            inner = got[2] if got else (head[pa + 1:head.rfind(")")] if 0 <= pa < head.rfind(")") else "")
            names = {n for n, _t in _param_parts(inner)}
            sc = self.fn_scope.setdefault(name, {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            for pname, ptyp in _param_parts(inner):
                if ptyp:
                    sc["type"].setdefault(pname, ptyp)
            body = [code_of(x) for x in self.lines[a + 1:e]]
            for ln in body:
                names.update(LOCAL_RE.findall(ln))
            self.locals[name] = {n for n in names if n}
            real = [x.strip() for x in body if x.strip()]
            if len(real) == 1:
                m = RET_LOAD_RE.match(self.lines[a + 1 + body.index(next(x for x in body if x.strip()))].strip())
                if m:
                    self.func_ret[name] = m.group(1)
            elif real and re.fullmatch(r"return[ \t]+([A-Za-z_]\w*)", real[-1]):
                # lazy cache: `if _s == null: _s = load("res://x.gd")` ... `return _s` (one literal path only)
                var = real[-1].split()[-1]
                raws = [self.lines[a + 1 + k] for k, x in enumerate(body) if x.strip()]
                paths = {m.group(1) for r in raws for m in re.finditer(r"\b" + re.escape(var) + r"[ \t]*=[ \t]*(?:pre)?load\([ \t]*\"res://([^\"]+\.gd)\"", r)}
                if len(paths) == 1 and not any(re.search(r"\b" + re.escape(var) + r"[ \t]*=(?!=)", x) and "load(" not in x for x in real):
                    self.func_ret[name] = paths.pop()
