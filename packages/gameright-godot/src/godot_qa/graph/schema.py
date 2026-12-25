from __future__ import annotations
from .patterns import DYN_PROP_RE, FLOW_PROP_RE, SCHEMA_KEY_RE
from .text import code_of


class GraphSchema:
    def _mark_flow_props(self) -> None:
        """Shot-flow `script:debug/foo.plant_x` reads property `plant_x` on scripts/debug/foo.gd (shot_tool get()).

        These are live visual-check getters; without this they look like unused_var even though the flow
        instantiates the script and reads the property (and the getter has side effects).
        """
        for rel, text in self.other.items():
            for ln, line in enumerate(text.splitlines(), 1):
                for m in FLOW_PROP_RE.finditer(line):
                    gd = f"{self.config.script_root}/{m.group(1)}.gd"
                    name = m.group(2)
                    t = self.find(gd, name) if gd in self.scripts else ""
                    if not t:
                        continue
                    if name in self.scripts[t].vars:
                        self.var_uses[(t, name)].append((rel, ln, "r", "flow", "<flow>", False))
                    elif name in self.scripts[t].funcs:
                        self.edges[(rel, "<file>")].append((t, name, "flow", ln))

    def _schema_keys(self, rel: str, depth: int = 0, seen: set | None = None) -> set[str]:
        """String keys from `["name", ...]` rows in this script and its preload aliases (schema facades)."""
        seen = seen if seen is not None else set()
        if not rel or rel in seen or rel not in self.scripts or depth > 3:
            return set()
        seen.add(rel)
        s = self.scripts[rel]
        keys = {m.group(1) for raw in s.lines for m in SCHEMA_KEY_RE.finditer(raw)}
        for tgt in s.aliases.values():
            keys |= self._schema_keys(tgt, depth + 1, seen)
        return keys

    def _has_dyn_prop(self, rel: str) -> bool:
        """True when this script reads or writes a property by a `name` variable (`host.get(name)` / `get(name)`)."""
        if rel not in self.scripts:
            return False
        return any(DYN_PROP_RE.search(code_of(raw)) for raw in self.scripts[rel].lines)

    def _mark_schema_uses(self) -> None:
        """Vars listed as schema row keys are live when a host getv/get(name) (or a preloaded Access helper) reads them.

        This is the Balance / App.bal.getv / snapshot path: keys live in schema_*.gd, values on the vars_*.gd
        chain, and Access.getv does host.get(name). Without this, those vars look unused even though the
        debug menu, telemetry, and Balance.f/getv all go through the schema.
        """
        for rel, s in self.scripts.items():
            keys = self._schema_keys(rel)
            dyn = self._has_dyn_prop(rel) or any(self._has_dyn_prop(t) for t in s.aliases.values())
            if not keys or not dyn:
                continue
            src_ln = next((i + 1 for i, raw in enumerate(s.lines) if DYN_PROP_RE.search(code_of(raw))), 1)
            helper = next((t for t in s.aliases.values() if self._has_dyn_prop(t)), rel)
            if helper in self.scripts:
                src_ln = next((i + 1 for i, raw in enumerate(self.scripts[helper].lines) if DYN_PROP_RE.search(code_of(raw))), src_ln)
            for r in self.chain(rel):
                for v in self.scripts[r].vars:
                    if v in keys:
                        self.var_uses[(r, v)].append((helper, src_ln, "r", "dynamic", "<schema>", False))
