from __future__ import annotations
import re
from collections import defaultdict
from .patterns import FLOW_OBJ_RE, FLOW_RE, METHOD_RE
from .config import VIRTUAL


class GraphReach:
    # ---- reachability ------------------------------------------------------------------------------------
    def roots(self, files: set[str]) -> list[tuple[tuple[str, str], str]]:
        out = []
        for rel in files:
            if rel not in self.scripts:
                continue
            out.append(((rel, "<file>"), "file"))
            out.extend(((rel, f"<class:{c[0]}>"), "file") for c in self.scripts[rel].inner)
            for name in self.scripts[rel].funcs:
                if name in VIRTUAL:
                    out.append(((rel, name), "hook"))
        for rel, text in self.other.items():
            if rel.endswith(".tscn"):
                for m in METHOD_RE.finditer(text):
                    for t in self.defs.get(m.group(1), []):
                        if t in files:
                            out.append(((t, m.group(1)), "scene"))
            elif not rel.endswith((".uid", ".godot")):
                for m in FLOW_RE.finditer(text):
                    path, meth = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
                    t = f"{self.config.script_root}/{path}.gd"
                    if t in self.scripts and t in files:
                        f = self.find(t, meth)
                        if f:
                            out.append(((f, meth), "flow"))
                if rel.startswith(self.config.flow_dirs):
                    for m in FLOW_OBJ_RE.finditer(text):
                        defs = self.defs.get(m.group(1), [])
                        tm = re.search(r"\"target\"\s*:\s*\"([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*)*)\"", m.group(0))
                        if tm and tm.group(1) in self.autoload and self.autoload[tm.group(1)] in self.scripts:
                            # `"target": "App.prog"`: the autoload's typed var chain names the script
                            t = self.resolve(self.autoload[tm.group(1)], ["self"] + [x for x in tm.group(2).split(".") if x])
                            f = self.find(t, m.group(1)) if t else ""
                            if f and f in files:
                                out.append(((f, m.group(1)), "flow"))
                                continue
                        if "script:" not in m.group(0) and len(defs) == 1 and defs[0] in files:
                            out.append(((defs[0], m.group(1)), "flow"))
        return out

    def reach(self, files: set[str], kinds: tuple[str, ...]) -> dict[tuple[str, str], tuple]:
        over = defaultdict(list)
        for up, name, child in self._overrides():
            over[(up, name)].append(child)
        seen: dict[tuple[str, str], tuple] = {}
        todo = []
        for node, why in self.roots(files):
            if node not in seen:
                seen[node] = (why, "", 0)
                todo.append(node)
        while todo:
            node = todo.pop()
            nxt = [(t, n, k, ln) for t, n, k, ln in self.edges.get(node, ()) if k in kinds]
            nxt += [(c, node[1], "override", 0) for c in over.get(node, ())]
            for t, n, k, ln in nxt:
                if t not in files:
                    continue
                key = (t, n)
                if key not in seen:
                    seen[key] = (k, f"{node[0]}:{ln}" if ln else node[0], ln)
                    todo.append(key)
        return seen

    def _cycles(self, chain_rows: list[dict]) -> None:
        dead = {(r["rel"], r["name"]) for r in chain_rows}
        adj = {n: {(t, m) for t, m, _k, _l in self.edges.get(n, ()) if (t, m) in dead and (t, m) != n} for n in dead}
        for r in chain_rows:
            start = (r["rel"], r["name"])
            seen, todo = set(), list(adj[start])
            while todo:
                n = todo.pop()
                if n == start:
                    r["why"] = "cycle among unreachable funcs; " + r["why"]
                    break
                if n in seen:
                    continue
                seen.add(n)
                todo.extend(adj.get(n, ()))

    def scope(self, rel: str) -> str:
        if rel.startswith(self.config.debug_dir + "/"):
            return "debug"
        if rel in self.file_ship:
            return "ship"
        if rel in self.file_game:
            return "game"
        return "tool"
