from __future__ import annotations
import re
from collections import defaultdict
from pathlib import Path
from .config import DEFAULT_CONFIG, GraphConfig
from .patterns import IDENT, RES_RE, UID_RE
from .script import Script
from .text import code_of, listing, strings_of
from .edges import GraphEdges
from .receivers import GraphReceivers
from .binding import GraphBinding
from .params import GraphParams
from .resolve import GraphResolve
from .reach import GraphReach
from .analyse import GraphAnalyse
from .schema import GraphSchema


class Graph(GraphEdges, GraphReceivers, GraphBinding, GraphParams, GraphResolve, GraphReach, GraphAnalyse, GraphSchema):
    def __init__(self, root: Path, files: list[Path] | None = None, config: GraphConfig = DEFAULT_CONFIG):
        self.root = root
        self.config = config
        self.scripts: dict[str, Script] = {}
        self.other: dict[str, str] = {}
        for p in files if files is not None else listing(root):
            rel = p.relative_to(root).as_posix()
            if rel.endswith(".gd"):
                if rel.startswith(config.script_prefixes) or "/" not in rel:
                    self.scripts[rel] = Script(rel, p.read_text(encoding="utf-8", errors="replace"))
            elif p.suffix in (".tscn", ".tres", ".godot", ".py", ".json", ".js", ".html", ".yml", ".yaml", ".cfg", ".uid", ".sh"):
                self.other[rel] = p.read_text(encoding="utf-8", errors="replace")
        self.klass = {s.klass: r for r, s in self.scripts.items() if s.klass}
        self.autoload = {}
        for m in re.finditer(r"^(\w+)=\"\*?res://([^\"]+\.gd)\"", self.other.get("project.godot", ""), re.M):
            self.autoload[m.group(1)] = m.group(2)
        self.uid_file = {}
        for rel, text in self.other.items():
            if rel.endswith(".gd.uid"):
                self.uid_file[text.strip()] = rel[:-4]
        self._near: dict[str, set[str]] = {}
        self.defs = defaultdict(list)
        for rel, s in self.scripts.items():
            for name in s.funcs:
                self.defs[name].append(rel)
        self._build_files()
        self._resolve_lists()
        self._bind_load_lists()
        self._bind_params()
        self._build_edges()

    # ---- files -------------------------------------------------------------------------------------------
    def _parent(self, rel: str) -> str:
        p = self.scripts[rel].parent if rel in self.scripts else ""
        return p if p.endswith(".gd") and p in self.scripts else self.klass.get(p, "")

    def chain(self, rel: str) -> list[str]:
        out = []
        while rel and rel not in out:
            out.append(rel)
            rel = self._parent(rel)
        return out

    def _build_files(self) -> None:
        self.file_edges: dict[str, set[str]] = defaultdict(set)
        self.loaders: dict[str, set[str]] = defaultdict(set)
        stems = defaultdict(set)
        for rel, s in self.scripts.items():
            for lit in (x for raw in s.lines for x in strings_of(raw)):
                stems[lit].add(rel)
        self.dyn_loaded: dict[str, str] = {}
        for rel, s in self.scripts.items():
            tgt = set(s.loads) | s.alias_targets | {self.uid_file[u] for u in s.uids if u in self.uid_file}
            p = self._parent(rel)
            if p:
                tgt.add(p)
            words = set(IDENT.findall("\n".join(code_of(x) for x in s.lines)))
            tgt |= {self.klass[w] for w in words if w in self.klass}
            tgt |= {self.autoload[w] for w in words if w in self.autoload}
            for name in s.dbg_names | s.dbg_targets:
                cand = f"{self.config.debug_dir}/{name}.gd"
                if cand in self.scripts:
                    tgt.add(cand)
            for prefix in s.dir_prefixes:
                for other in self.scripts:
                    if other.startswith(prefix) and other.endswith(".gd"):
                        stem = other[len(prefix):-3]
                        if stem in stems or other in tgt:
                            tgt.add(other)
                            self.dyn_loaded.setdefault(other, rel)
            tgt.discard(rel)
            self.file_edges[rel] = tgt
            for t in tgt:
                self.loaders[t].add(rel)
        for rel, text in self.other.items():
            if rel.endswith((".tscn", ".tres")):
                tgt = set(RES_RE.findall(text)) | {self.uid_file[u] for u in UID_RE.findall(text) if u in self.uid_file}
                self.file_edges[rel] = tgt
        game = set()
        proj = self.other.get("project.godot", "")
        game |= set(RES_RE.findall(proj))
        tools = set()
        for rel, text in self.other.items():
            if rel.endswith((".tscn", ".tres", ".uid")) or rel == "project.godot":
                continue
            found = set(RES_RE.findall(text))
            found |= {f"{self.config.script_root}/{m}.gd" for m in re.findall(r"script:([\w/]+)", text)}
            tools |= {f for f in found if f in self.scripts or f in self.other}
        self.roots_game, self.roots_tool = game, tools
        self.file_reach = self._walk_files(game | tools, set())
        self.file_ship = self._walk_files(game, {r for r in self.scripts if r.startswith(self.config.debug_dir + "/")})
        self.file_game = self._walk_files(game, set())

    def _walk_files(self, start: set[str], block: set[str]) -> set[str]:
        seen, todo = set(), [s for s in start if s not in block]
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            todo.extend(t for t in self.file_edges.get(f, ()) if t not in seen and t not in block)
        return seen

    def related(self, rel: str) -> set[str]:
        if rel in self._near:
            return self._near[rel]
        near = set(self.chain(rel)) | self.file_edges.get(rel, set()) | self.loaders.get(rel, set())
        for up in list(self.loaders.get(rel, ())):
            near |= self.file_edges.get(up, set())
        for other, s in self.scripts.items():
            if rel in self.chain(other):
                near.add(other)
        self._near[rel] = near
        return near

    # ---- edges -------------------------------------------------------------------------------------------
    def find(self, rel: str, name: str) -> str:
        for r in self.chain(rel):
            if name in self.scripts[r].funcs or name in self.scripts[r].vars:
                return r
        return ""


            # also mark vars on scripts this one extends *from* already in chain; children that extend H:
            # Balance is the host; vars live on parent files in chain. Good.
