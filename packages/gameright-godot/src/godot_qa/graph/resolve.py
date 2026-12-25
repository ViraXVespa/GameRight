from __future__ import annotations
import re


class GraphResolve:
    def resolve_all(self, rel: str, recv: list[str], depth: int = 0, fn: str = ""):
        """Scripts a receiver may name: a list of paths, None if unknown, False if a known non-script."""
        if not recv or recv[0] == "?":
            return None
        s = self.scripts[rel]
        head = recv[0]
        if fn and head in s.locals.get(fn, ()) and len(recv) == 1:
            sc = s.fn_scope.get(fn, {})
            union = sc.get("scripts", {}).get(head)
            if union:
                return [p for p in union if p in self.scripts]
            lname = sc.get("list", {}).get(head)
            if lname:
                paths = self.script_lists.get(rel, {}).get(lname) or sc.get("scripts", {}).get(lname)
                if paths:
                    return [p for p in paths if p in self.scripts]
        one = self.resolve(rel, recv, depth, fn)
        if one:
            return [one]
        if one is None:
            return False
        return None

    def resolve(self, rel: str, recv: list[str], depth: int = 0, fn: str = ""):
        """Script a receiver chain names: '' = unknown (untyped), None = known non-script (engine/global)."""
        if not recv or recv[0] == "?":
            return ""
        s = self.scripts[rel]
        head = recv[0]
        cur = None
        if head.startswith("@"):
            cur = head[1:]
        elif head.startswith("&"):
            path, f = head[1:].split("::")
            own = self.find(path, f) if path in self.scripts else ""
            cur = self.scripts[own].func_ret.get(f, "") if own else ""
            if not cur:
                return ""
        elif head.startswith("#"):
            own = self.find(rel, head[1:])
            cur = self.scripts[own].func_ret.get(head[1:], "") if own else ""
            if not cur:
                return ""
        elif head == "self":
            cur = rel
        elif fn and head in s.locals.get(fn, ()):
            sc = s.fn_scope.get(fn, {})
            if head in sc.get("alias", {}):
                cur = sc["alias"][head]
            elif head in sc.get("dbg", {}):
                cur = f"{self.config.debug_dir}/{sc['dbg'][head]}.gd"
            elif head in sc.get("type", {}):
                t = sc["type"][head]
                cur = sc.get("alias", {}).get(t) or s.aliases.get(t) or self.klass.get(t) or self._typed(rel, t, depth) or ""
            elif head in sc.get("ret", {}):
                path, f = sc["ret"][head].split("::")
                own = self.find(path, f) if path in self.scripts else ""
                cur = self.scripts[own].func_ret.get(f, "") if own else ""
            elif head in sc.get("helper", {}):
                own = self.find(rel, sc["helper"][head])
                cur = self.scripts[own].func_ret.get(sc["helper"][head], "") if own else ""
            elif head in sc.get("chain", {}) and depth < 3:
                cur = self.resolve(rel, sc["chain"][head].split("."), depth + 1, fn) or ""
            if not cur:
                return ""
        elif any(head in self.scripts[r].aliases for r in self.chain(rel)):
            cur = next(self.scripts[r].aliases[head] for r in self.chain(rel) if head in self.scripts[r].aliases)
        elif head in self.klass:
            cur = self.klass[head]
        elif head in self.autoload:
            cur = self.autoload[head]
        elif any(head in self.scripts[r].dbg_aliases for r in self.chain(rel)):
            cur = self.config.debug_dir + "/" + next(self.scripts[r].dbg_aliases[head] for r in self.chain(rel) if head in self.scripts[r].dbg_aliases) + ".gd"
        else:
            cur = self._typed(rel, head, depth)
            if not cur:
                if not hasattr(s, "locals_"):
                    s.locals_ = set(re.findall(r"\b(?:var|const|for)[ \t]+([A-Za-z_]\w*)", "\n".join(s.lines)))
                local = head in s.locals_
                return None if head[:1].isupper() and head not in self.defs and not local else ""
        for name in recv[1:]:
            if cur not in self.scripts:
                return ""
            nxt = ""
            for r in self.chain(cur):
                sc = self.scripts[r]
                if name in sc.aliases:
                    nxt = sc.aliases[name]
                    break
                t = self._typed(r, name, depth)
                if t:
                    nxt = t
                    break
            if not nxt:
                return ""
            cur = nxt
        return cur if cur in self.scripts else ""

    def _typed(self, rel: str, var: str, depth: int = 0) -> str:
        for r in self.chain(rel):
            sc = self.scripts[r]
            t = sc.var_type.get(var)
            if t:
                return sc.aliases.get(t) or self.klass.get(t) or ""
            c = sc.var_chain.get(var)
            if c and depth < 3:
                got = self.resolve(r, c.split("."), depth + 1)
                if got:
                    return got
        return ""

    def _overrides(self):
        for rel in self.scripts:
            ch = self.chain(rel)
            for up in ch[1:]:
                for name in self.scripts[rel].funcs:
                    if name in self.scripts[up].funcs:
                        yield (up, name, rel)
