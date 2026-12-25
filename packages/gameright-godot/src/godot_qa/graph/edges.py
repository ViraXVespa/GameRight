from __future__ import annotations
import re
from collections import defaultdict
from .patterns import CALLISH, FMT_RE, FUNC_RE, IDENT, LOAD_CALL_RE, METHOD_POS_RE, PREFIX_RE, RECV_CALL_RE, SUFFIX_RE, TOKEN_RE, VAR_RE, WRITE_AFTER
from .text import _call_args, code_of, strings_of


class GraphEdges:
    def _build_edges(self) -> None:
        """edges[(rel, fn)] = [(target_rel, name, kind, lineno)]; fn '<file>' is top-level code."""
        self.edges: dict[tuple[str, str], list] = defaultdict(list)
        self.patterns: list[tuple[str, str, str, str, int]] = []  # (src_rel, src_fn, 'prefix'|'suffix', text, lineno)
        self.weak_strings: dict[str, list[str]] = defaultdict(list)
        self.arity_miss: list = []
        self.var_uses: dict[tuple[str, str], list] = defaultdict(list)  # (rel, var) -> [(src rel, lineno, 'r'|'w')]
        all_names = set(self.defs)
        self.lit_all = {lit for s0 in self.scripts.values() for ln in s0.lines for lit in strings_of(ln) if IDENT.fullmatch(lit)}
        var_owners = defaultdict(set)
        for rel, s in self.scripts.items():
            for v in s.vars:
                var_owners[v].add(rel)
        for rel, s in self.scripts.items():
            for ln, w in s.ml_words:  # names inside multi-line strings (JS/GLSL/text): a mention, never code
                if w in all_names or w in var_owners:
                    self.weak_strings[w].append(f"{rel}:{ln + 1}")
            near = None
            for idx, raw in enumerate(s.lines):
                src = (rel, s.owner_of(idx))
                head = raw.split("#", 1)[0]
                fdef = FUNC_RE.match(head)
                code = code_of(raw)
                callish = CALLISH.search(code) is not None
                mpos = {x for m in METHOD_POS_RE.finditer(raw) for x in m.groups() if x} if callish else set()
                lcall = {m.group(2): m.group(1) for m in LOAD_CALL_RE.finditer(raw)} if callish else {}
                rcall: dict[str, list[str]] = {}
                for m in (RECV_CALL_RE.finditer(raw) if callish else ()):
                    union = self.resolve_all(rel, [m.group(1)], 0, src[1]) if m.group(1) not in ("self", "load", "preload") else None
                    hits = [t for t in (self.find(p, m.group(2)) for p in union or ()) if t]
                    if hits:
                        rcall[m.group(2)] = hits
                for lit in strings_of(raw):
                    if IDENT.fullmatch(lit) and lit in var_owners and lit not in all_names:
                        self.weak_strings[lit].append(f"{rel}:{idx + 1}")
                    if IDENT.fullmatch(lit) and lit in all_names:
                        own = self.find(rel, lit)
                        if own and not callish:
                            # a literal naming a func of its own script (dispatch table, e.g. TABS [..., "_inv"])
                            self.edges[src].append((own, lit, "dynamic", idx + 1))
                        elif callish and lit in rcall:
                            self.edges[src].extend((t, lit, "recv_call", idx + 1) for t in rcall[lit])
                        elif callish and lit in lcall and lcall[lit] in self.scripts and self.find(lcall[lit], lit):
                            self.edges[src].append((self.find(lcall[lit], lit), lit, "load_call", idx + 1))
                        elif callish and (not mpos or lit in mpos):
                            own = self.find(rel, lit)
                            if own:
                                self.edges[src].append((own, lit, "dynamic", idx + 1))
                            else:
                                kind = "dynamic" if len(self.defs[lit]) == 1 else "dynamic_ambiguous"
                                self.edges[src].extend((t, lit, kind, idx + 1) for t in self.defs[lit])
                        else:
                            self.weak_strings[lit].append(f"{rel}:{idx + 1}")
                if callish:
                    for m in PREFIX_RE.finditer(raw):
                        self.patterns.append((rel, src[1], "prefix", m.group(1), idx + 1))
                    for m in SUFFIX_RE.finditer(raw):
                        self.patterns.append((rel, src[1], "suffix", m.group(1), idx + 1))
                    for m in FMT_RE.finditer(raw):
                        if m.group(1):
                            self.patterns.append((rel, src[1], "prefix", m.group(1), idx + 1))
                        if m.group(2):
                            self.patterns.append((rel, src[1], "suffix", m.group(2), idx + 1))
                vdef = VAR_RE.match(head) if not raw[:1].isspace() else None
                toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN_RE.finditer(code)]
                for ti, (a, b, name) in enumerate(toks):
                    if code[a - 1:a].isdigit():
                        continue
                    if fdef and name == fdef.group(1) and a == code.find(fdef.group(1)):
                        continue
                    if vdef and name == vdef.group(1) and a == code.find(name):
                        continue
                    is_fn, is_var = name in all_names, name in var_owners
                    if not (is_fn or is_var):
                        continue
                    recv = self._receiver(code, toks, ti, raw)
                    targets, kind = [], ""
                    if recv is None and name in s.locals.get(src[1], ()):
                        continue
                    if src[1].startswith("<class:") and (recv is None or recv == ["self"]) and name in s.inner_at(idx)[3]:
                        continue
                    if recv is None or recv == ["self"]:
                        t = self.find(rel, name)
                        targets, kind = ([t], "call") if t else ([], "")
                    elif recv == ["super"]:
                        p = self._parent(rel)
                        t = self.find(p, name) if p else ""
                        targets, kind = ([t], "super") if t else ([], "")
                    else:
                        bases = self.resolve_all(rel, recv, 0, src[1])
                        if bases:
                            targets = [t for t in (self.find(base, name) for base in bases) if t]
                            kind = "alias"
                        elif bases is False:
                            targets, kind = [], ""
                        elif bases is None:
                            base = ""
                            nargs = _call_args(code, b)
                            if nargs == -1 and re.match(r"[ \t]*\.[ \t]*(?!(?:bind|unbind|call|call_deferred|callv|get_method|is_valid|get_object)\b)\w", code[b:]):
                                chained = True
                            else:
                                chained = False
                            if nargs == -1 and (chained or (not callish and (is_var or name in self.lit_all))):
                                if not is_var:
                                    continue
                                targets, kind = self._unresolved(rel, name, False, var_owners, recv)
                            else:
                                targets, kind = self._unresolved(rel, name, is_fn, var_owners, recv, nargs)
                    if not targets:
                        continue
                    after = code[b:]
                    for t in targets:
                        t, k2 = (t if isinstance(t, tuple) else (t, kind))
                        if name in self.scripts[t].funcs:
                            self.edges[src].append((t, name, k2, idx + 1))
                        else:
                            w = "w" if WRITE_AFTER.match(after) else "r"
                            self.var_uses[(t, name)].append((rel, idx + 1, w, k2, src[1], bool(re.search(r"\.new\(|instantiate\(|duplicate\(", after)) if w == "w" else False))
        for (src_rel, src_fn, how, text, ln) in self.patterns:
            hits = [(r, n) for n, rs in self.defs.items() for r in rs
                    if (n.startswith(text) if how == "prefix" else n.endswith(text))]
            kind = "dynamic" if len({n for _r, n in hits}) <= 8 else "dynamic_ambiguous"
            self.edges[(src_rel, src_fn)].extend((r, n, kind, ln) for r, n in hits)

        self._mark_schema_uses()
        self._mark_flow_props()
