from __future__ import annotations
import re
from .patterns import IDENT_ONLY_RE


class GraphBinding:
    def _resolve_lists(self) -> None:
        """Turn identifier arrays into unions of script paths when every element is a known alias/class/autoload."""
        self.script_lists: dict[str, dict[str, list[str]]] = {}
        for rel, s in self.scripts.items():
            out: dict[str, list[str]] = {}
            for name, idents in s.list_idents.items():
                paths = []
                ok = True
                for ident in idents:
                    path = s.aliases.get(ident) or self.klass.get(ident) or self.autoload.get(ident) or ""
                    if not path or path not in self.scripts:
                        ok = False
                        break
                    paths.append(path)
                if ok and paths:
                    out[name] = paths
            self.script_lists[rel] = out

    def _bind_load_lists(self) -> None:
        """`for x in (load(P) as GDScript).get("L")`: bind x to P's resolved preload list L (else leave it unknown)."""
        for rel, s in self.scripts.items():
            for sc in s.fn_scope.values():
                for var, spec in sc.get("loadlist", {}).items():
                    path, lname = spec.split("|", 1)
                    path = s.path_consts.get(path[1:], "") if path.startswith("@") else path
                    paths = self.script_lists.get(path, {}).get(lname)
                    if paths:
                        sc.setdefault("scripts", {}).setdefault(var, list(paths))

    def _arg_scripts(self, rel: str, fn: str, expr: str):
        """Scripts an argument names, or None if the value cannot be typed (taints the callee param)."""
        expr = expr.strip()
        if not expr:
            return set()
        m = re.match(r"(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)", expr)
        if m:
            return {m.group(1)} if m.group(1) in self.scripts else None
        if IDENT_ONLY_RE.match(expr):
            if expr == "self":
                return {rel}
            paths = self.script_lists.get(rel, {}).get(expr)
            if paths:
                return set(paths)
            sc = self.scripts[rel].fn_scope.get(fn, {})
            lname = sc.get("list", {}).get(expr)
            if lname:
                paths = self.script_lists.get(rel, {}).get(lname) or sc.get("scripts", {}).get(lname)
                if paths:
                    return set(paths)
            path = self.scripts[rel].aliases.get(expr) or self.klass.get(expr) or self.autoload.get(expr) or ""
            if path in self.scripts:
                return {path}
            bound = sc.get("scripts", {}).get(expr)
            if bound:
                return set(bound)
            typ = sc.get("type", {}).get(expr) or self.scripts[rel].var_type.get(expr) or ""
            if typ:
                path = self.scripts[rel].aliases.get(typ) or self.klass.get(typ) or self.autoload.get(typ) or ""
                return {path} if path in self.scripts else None
            return None
        m = re.match(r"([A-Z]\w+)\.new\s*\(", expr)
        if m:
            path = self.scripts[rel].aliases.get(m.group(1)) or self.klass.get(m.group(1)) or ""
            return {path} if path in self.scripts else None
        return None
