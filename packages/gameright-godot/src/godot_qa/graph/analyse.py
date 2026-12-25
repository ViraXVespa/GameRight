from __future__ import annotations
import re
from collections import defaultdict
from .patterns import IDENT, STRONG, WEAK
from .config import VIRTUAL
from .text import code_of, strings_of


class GraphAnalyse:
    def analyse(self) -> dict:
        strong = self.reach(self.file_reach, STRONG)
        full = self.reach(self.file_reach, STRONG + WEAK)
        ship_files = self.file_ship
        ship = self.reach(ship_files, STRONG + WEAK)
        rows = defaultdict(list)
        refs_in = defaultdict(list)
        for src, outs in self.edges.items():
            for t, n, k, ln in outs:
                if (t, n) != src:
                    refs_in[(t, n)].append((src, k, ln))
        tokens = defaultdict(int)
        for rel, s in self.scripts.items():
            for raw in s.lines:
                for w in IDENT.findall(code_of(raw)):
                    tokens[w] += 1
        other_words = defaultdict(list)
        for rel, text in self.other.items():
            if rel.endswith(".uid") or rel == self.config.hold_rel or rel.startswith(self.config.text_skip_prefixes):
                continue
            for w in set(IDENT.findall(text)):
                other_words[w].append(rel)
        seen_miss = set()
        for rel, name, nargs, cands in self.arity_miss:
            if (rel, name, nargs) in seen_miss:
                continue
            seen_miss.add((rel, name, nargs))
            ln = next((i + 1 for i, raw in enumerate(self.scripts[rel].lines) if re.search(r"\." + name + r"[ \t]*\(", code_of(raw))), 0)
            src_fn = self.scripts[rel].owner_of(ln - 1) if ln else "<file>"
            if (rel, src_fn) not in full and src_fn != "<file>":
                continue
            sig = ", ".join(f"{c}({self.scripts[c].arity[name][0]}..{self.scripts[c].arity[name][1]})" for c in cands[:3])
            rows["arity_mismatch"].append(dict(rel=rel, line=ln, name=name, bytes=self.scripts[rel].size, scope=self.scope(rel), conf="medium",
                                               why=f"untyped call .{name}() with {nargs} arg(s) matches no def's arity ({sig}); likely a broken call or a target the sweep cannot see"))
        orphan = sorted(r for r in self.scripts if r not in self.file_reach)
        for rel in orphan:
            s = self.scripts[rel]
            stem = rel.rsplit("/", 1)[-1][:-3]
            mention = [r for r, s2 in self.scripts.items() if r != rel and (any(stem == x for raw in s2.lines for x in strings_of(raw))
                       or any(w == stem for _l, w in s2.ml_words) or ("res://" + rel) in "\n".join(s2.raw))]
            mention += [r for r, t in self.other.items() if rel in t and not r.endswith(".uid")]
            conf = "medium" if mention else "high"
            why = "never loaded: no preload/load/res:// path, uid, class_name, extends or Dbg/dir loader reaches it from project.godot, scenes or tool roots"
            if mention:
                why += "; name appears in " + ", ".join(mention[:3])
            rows["orphan_file"].append(dict(rel=rel, line=1, name=rel.rsplit("/", 1)[-1], bytes=s.size, conf=conf,
                                             scope=self.scope(rel), why=why, funcs=sorted(s.funcs)))
        for rel, s in self.scripts.items():
            if rel not in self.file_reach:
                continue
            for name, (ln, _a, _b) in s.funcs.items():
                if name in VIRTUAL:
                    continue
                key = (rel, name)
                base = dict(rel=rel, line=ln, name=name, bytes=s.size, scope=self.scope(rel))
                if key in strong:
                    if key not in ship and rel in ship_files:
                        k, via, _ = strong[key]
                        rows["debug_only"].append(dict(base, conf="info", why=f"shipped script, reached only from debug/tool code (first via {via}, {k})"))
                    continue
                if key in full:
                    callers = [f"{a[0][0]}:{a[2]}" for a in refs_in[key] if a[0] in full and a[1] in WEAK]
                    rows["ambiguous"].append(dict(base, conf="low", why=f"reached only through untyped receivers or ambiguous strings: {', '.join(callers[:4]) or full[key][1]}"))
                    continue
                inn = refs_in[key]
                weak_s = self.weak_strings.get(name, [])
                elsewhere = other_words.get(name, [])
                extra = ""
                if weak_s:
                    extra += f"; plain string \"{name}\" at {', '.join(weak_s[:3])}"
                if elsewhere:
                    extra += f"; word in {', '.join(elsewhere[:3])}"
                conf = "medium" if (weak_s or elsewhere) else "high"
                selfrec = [e for e in self.edges.get(key, ()) if (e[0], e[1]) == key]
                if not inn:
                    own_tokens = tokens[name] - len(self.defs[name]) - len(selfrec)
                    if selfrec and own_tokens <= 0:
                        rows["unused"].append(dict(base, conf=conf, why="only calls itself (self-recursion); nothing else references it" + extra))
                    elif own_tokens <= 0:
                        rows["unused"].append(dict(base, conf=conf, why="no reference anywhere" + extra))
                    else:
                        other = [r for r in self.defs[name] if r != rel]
                        rows["shadowed"].append(dict(base, conf=conf, why=f"name used {own_tokens}x but every use resolves to another def ({', '.join(other[:3]) or 'a var/local'})" + extra))
                else:
                    srcs = sorted({f"{a[0][0]}:{a[2]}({a[0][1]})" for a in inn})
                    weak_in = any(a[1] in WEAK for a in inn)
                    rows["dead_chain"].append(dict(base, conf="medium" if weak_in else conf,
                                                   why="only called from unreachable code: " + ", ".join(srcs[:4]) + extra,
                                                   callers=[[a[0][0], a[0][1]] for a in inn]))
        self._cycles(rows["dead_chain"])
        for (rel, v), line in ((k, ln) for rel, s in self.scripts.items() for k, ln in (((rel, v), ln) for v, ln in s.vars.items())):
            if rel not in self.file_reach or v in self.scripts[rel].exported:
                continue
            uses = self.var_uses.get((rel, v), [])
            s = self.scripts[rel]
            base = dict(rel=rel, line=line, name=v, bytes=s.size, scope=self.scope(rel))
            strs = self.weak_strings.get(v, []) + other_words.get(v, [])
            if not uses:
                rows["unused_var"].append(dict(base, conf="medium" if strs else "high", why="declared, never read or written" + (f"; word also in {', '.join(strs[:3])}" if strs else "")))
            elif all(u[2] == "w" for u in uses):
                firsts = ", ".join(f"{u[0]}:{u[1]}" for u in uses[:3])
                note = f"; name also a string/word at {', '.join(strs[:2])} (reflective access possible)" if strs else ""
                rows["write_only_var"].append(dict(base, conf="low" if strs else "medium", why=f"assigned ({firsts}) but never read; the assignment and its initializer stay live (side effects){note}"))
            else:
                writers = {(u[0], u[4]) for u in uses if u[2] == "w"}
                if writers and any(u[5] for u in uses) and all((u[0], u[4]) in writers for u in uses):
                    init = ", ".join(sorted(f"{a}:{b}" for a, b in writers))
                    live = [w for w in writers if w in full]
                    rows["init_only_var"].append(dict(base, conf="low" if strs else "medium",
                        why=f"built and configured only inside its initializer ({init}){' which IS called (live)' if live else ''}; no other code reads it; the node/value is created but has no consumer, so this is not a zero-caller function"))
        for k in rows:
            rows[k].sort(key=lambda r: (r["rel"], r["line"]))
        self.full, self.strong = full, strong
        return rows
