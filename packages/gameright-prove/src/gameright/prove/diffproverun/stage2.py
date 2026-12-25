from __future__ import annotations
from ..diffprove import (
    CaseOutcome,
    Found,
    PROVE_RULES_FILE,
    Path,
    Registry,
    SIZE_CHECKS,
    _base_tree,
    _changed_paths,
    _git,
    _godot_missing,
    _godot_tool,
    _missing_root,
    _negative_timeout,
    case_addresses,
    case_universe,
    catalogs_check,
    changed_statuses,
    check_addresses,
    code_map_coverage,
    contracts_check,
    default_file_types,
    diff_claim,
    diff_drift,
    diff_stale,
    docs_size,
    execute_cases,
    file_cap,
    file_types,
    floor_check,
    fnmatch,
    gate_off_for,
    load_graph,
    load_registry,
    outcome_lines,
    plan_cases,
    prove_ruleset,
    reached_cases,
    routes_jobs_by_door,
    routes_join,
    run_one_case,
    selftests_run,
    surface_quiet,
    word_ban,
)


class _ProveDiffRunStage2:
    def _stage2(self) -> bool:
        # file-cap (issue #101) is selected by the tree's configured
        # file types: a change touching a configured extension runs it.
        # The .gd overlap is script-cap's, not file-cap's: when a
        # script-cap command is registered in this registry (the Godot
        # toolset is installed), .gd changes are already script-cap's
        # selection above — and when .gd changes are in the set at all,
        # that selection has run (or degraded) on them — so file-cap
        # never double-runs .gd inside the umbrella. A standalone
        # `prove file-cap` still covers .gd under the default types.
        # A malformed file_types declaration falls back to the default
        # extensions for *selection* only: selecting file-cap then
        # surfaces the declaration problem as its FAIL.
        self.configured, self.ft_problem = file_types(self.root)
        if self.ft_problem:
            self.configured = default_file_types()
        self.cap_exts = {ext for entry in self.configured for ext in entry.extensions}
        self.script_cap_registered = any(
            c.group == "prove" and c.name == "script-cap" for c in self.registry.commands()
        )
        if self.script_cap_registered or self.has_gd:
            self.cap_exts.discard(".gd")
        self.has_cap = any(
            Path(path).suffix.lower() in self.cap_exts for path in self.changed
        )
        # A tools-shaped tree carries the registry surfaces the contracts /
        # catalogs checks apply to. The sniff used to test only for a
        # generated/ folder or the old src/wdbtools layout; since step 4
        # the toolsets live in packages/gameright-* beside the root
        # distribution, so a packages/ row of them is the same signal.
        # (The src/wdbtools clause went with issue #98: the root
        # distribution is a pure metapackage now and lives nowhere.)
        self.packages_dir = self.root / "packages"
        self.tools_shaped = (
            (self.root / "generated").is_dir()
            or (self.packages_dir.is_dir() and any(self.packages_dir.glob("gameright-*")))
        )

        self.tools_trigger = self.tools_shaped and (
            self.has_py or any(p.startswith("generated/") for p in self.changed)
        )


        self.plan: list[tuple[str, Found]] = []


        if self._selected("script-cap", self.has_gd):
            self.script_cap = _godot_tool("gameright.godot.prove", "script_cap")
            if self.script_cap is None:
                self.run("script-cap", _godot_missing("script-cap"))
            else:
                self._sc_kw: dict[str, str] = {}
                if self._base_for("script-cap") is not None:
                    self._sc_kw["baseline_base"] = self._base_for("script-cap")
                if self._change_for("script-cap") is not None:
                    self._sc_kw["change_base"] = self._change_for("script-cap")
                self.run("script-cap", self.script_cap(self.root, **self._sc_kw))
        if self._selected("gd-load", self.has_gd) and self.gates:
            self.gd_load = _godot_tool("gameright.godot.gates", "gd_load")
            if self.gd_load is None:
                self.run("gd-load", _godot_missing("gd-load"))
            else:
                self.run(
                    "gd-load",
                    self.gd_load(self.root, base=self.range_spec, timeout=self.timeout),
                )
        if self._selected("file-cap", self.has_cap):
            self._fc_kw: dict[str, str] = {}
            if self._base_for("file-cap") is not None:
                self._fc_kw["baseline_base"] = self._base_for("file-cap")
            if self._change_for("file-cap") is not None:
                self._fc_kw["change_base"] = self._change_for("file-cap")
            self.run("file-cap", file_cap(self.root, **self._fc_kw))
        return False
