"""The per-command test-coverage map (issue #310, audit finding F-100).

F-100's observation: the root suite's method count fell while the
registry grew (98 methods / 80 commands on main vs 120 / 76 in the
audit's round 1), "with the difference carried by the packages' own
suites" — a claim nobody could check in one place, because which test
references which command was written down nowhere. This module is
that one place: it builds the combined map (root suite + every
package suite) from the test sources themselves and asserts the claim
the map makes measurable — every registered command is
*test-referenced*.

What counts as a reference, in the three forms the suites use:

- the command id as a string (``"doc changelog"`` — the package
  guards' pinned id lists, the federation tests, MCP access tests);
- the argv pair (``["doc", "changelog", ...]`` — a CLI dispatch);
- the MCP tool name (``gameright_doc_changelog``).

Files are classed by role. The root package guards (and the
metapackage test) pin each distribution's standalone registry by
listing its ids: a reference there proves the command *registers*,
nothing about its behaviour. Every other test file is a *suite* file.
A command whose only references are guard references is guard-only,
and this module holds it to the issue's rule: a guard-only command
carries either a behavioural reference by the time this test runs
(a dispatch test in its package suite) or a named reason in
``NAMED_REASONS`` below, stating where its behaviour is in fact
carried. The reasons are pinned current by a test: a reason for a
command that has gained a suite reference, or for a command that no
longer exists, fails.

The map measures *named references*, not depth of exercise: a suite
reference can be anything from a full dispatch over fixtures to a
registration pin inside a suite test (the federation lists). What
the map refuses is invisibility — a command no test names anywhere,
or one named only by a guard with no stated reason.

This file is excluded from its own scan: its strings are the
measurement apparatus (the reasons name commands), not references.

Run the file directly to print the map before the tests run:
``python tests/test_command_coverage.py``.
"""
from __future__ import annotations

import io
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "gameright-core" / "src"))

from gameright.core.registry import load_registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SELF = "tests/test_command_coverage.py"

#: Root-suite files whose job is pinning a distribution's shape —
#: their id lists prove registration, not behaviour.
GUARD_FILES = {
    "tests/test_metapackage.py",
    "tests/test_gameright_core_package.py",
    "tests/test_gameright_doc_package.py",
    "tests/test_gameright_godot_package.py",
    "tests/test_gameright_godot_shot_package.py",
    "tests/test_gameright_img_package.py",
    "tests/test_gameright_look_package.py",
    "tests/test_gameright_media_package.py",
    "tests/test_gameright_prove_package.py",
}

#: Guard-only commands and where their behaviour is in fact carried.
#: Each reason names the carrying suite and what it drives; the
#: command's handler is in every case a thin adapter from argv to
#: the named surface, and its registration is pinned by the guard
#: named in the map. A reason is a claim a reader can check in the
#: named file — keep it that way when adding one.
NAMED_REASONS: dict[str, str] = {
    "look changed": (
        "gameright-look's test_look.py drives changed_list directly over "
        "real git fixtures — plain, --since, --history, --scope, and the "
        "unknown-revision refusal. The handler adapts argv to changed_list."
    ),
    "look facade": (
        "gameright-godot's test_look.py tests the facade survey directly "
        "(test_facade_cluster_collects_folder_and_loose_helpers and the "
        "scenes/inventory tests around it). The handler adapts argv to "
        "that survey."
    ),
    "look scripts": (
        "gameright-godot's test_look.py tests the scripts inventory "
        "directly (test_inventory_lists_funcs_largest_first, "
        "test_gd_funcs_sizes). The handler adapts argv to that inventory."
    ),
    "look stat": (
        "gameright-look's test_look.py tests the stat reading directly "
        "(test_stat_reports_shape_without_a_body). The handler adapts "
        "argv to that reading."
    ),
    "prove build": (
        "gameright-godot's test_gates.py drives build_gate directly, "
        "including the relative-root case "
        "(test_build_relative_root_passes). build_cmd adapts argv to "
        "build_gate."
    ),
    "prove catalogs": (
        "gameright-prove's test_prove.py calls the catalogs check "
        "directly over fixture trees, and the repo's generated CI "
        "workflow runs `gameright prove prove` — which composes "
        "catalogs — over this tree on every PR. The handler adapts argv "
        "to the check."
    ),
    "prove docs-size": (
        "gameright-prove's test_prove.py calls docs_size directly over "
        "fixture trees (plain, tiered, and the --dupes mode's home in "
        "test_doc_dupes.py), and the generated CI workflow's prove-prove "
        "run composes docs-size over this tree on every PR. The handler "
        "adapts argv to the check."
    ),
    "prove extract": (
        "gameright-godot's test_extract.py drives the extract engine "
        "(extract.run) and its gate (extract_check) over fixture trees, "
        "refusals included. extract_cmd adapts argv to that engine."
    ),
    "prove gd-load": (
        "gameright-godot's test_gates.py drives gd_load directly — "
        "good, broken, all-files, and changed cases "
        "(test_gd_load_good_and_broken, test_gd_load_all_and_changed). "
        "gd_load_cmd adapts argv to gd_load."
    ),
    "prove prove": (
        "The composition command: every constituent check is "
        "unit-tested in its own suite, and the repo's generated CI "
        "workflow runs `gameright prove prove` over this tree on every "
        "PR — the command is dispatched end-to-end in CI by design."
    ),
    "prove selftests": (
        "Discovery and verdict classification are unit-tested in "
        "gameright-prove's test_prove.py (SelftestsTests, including the "
        "malformed-output refusal), and the generated CI workflow's "
        "prove-prove run composes selftests over this tree on every PR. "
        "The handler adapts argv to the runner."
    ),
    "prove warnscan": (
        "gameright-godot's test_gates.py drives warnscan directly, "
        "including the baseline round-trip and area scoping "
        "(test_warnscan_baseline_roundtrip). warnscan_cmd adapts argv "
        "to warnscan."
    ),
}


def _test_files() -> list[Path]:
    files = sorted(ROOT.glob("tests/*.py"))
    files += sorted(ROOT.glob("packages/*/tests/**/*.py"))
    return [p for p in files if "__pycache__" not in p.parts]


def _patterns(commands):
    ids = sorted((c.id for c in commands), key=len, reverse=True)
    id_alt = "|".join(re.escape(i) for i in ids)
    id_re = re.compile(r"""["'](""" + id_alt + r""")["']""")
    pair_alt = "|".join(
        r"""["']""" + re.escape(c.group) + r"""["']\s*,\s*["']""" + re.escape(c.name) + r"""["']"""
        for c in commands
    )
    pair_re = re.compile(pair_alt)
    pair_group = {}
    for c in commands:
        pair_group.setdefault(c.group, {})[c.name] = c.id
    mcp_alt = "|".join(
        re.escape("gameright_" + c.group + "_" + c.name.replace("-", "_")) for c in commands
    )
    mcp_re = re.compile(r"\b(" + mcp_alt + r")\b")
    mcp_ids = {"gameright_" + c.group + "_" + c.name.replace("-", "_"): c.id for c in commands}
    return id_re, pair_re, mcp_re, pair_group, mcp_ids


def build_map() -> dict[str, dict[str, list[str]]]:
    """command id -> {"suite": [files], "guard": [files]}."""
    commands = load_registry().commands()
    id_re, pair_re, mcp_re, pair_group, mcp_ids = _patterns(commands)
    found: dict[str, dict[str, set[str]]] = {
        c.id: {"suite": set(), "guard": set()} for c in commands
    }
    for path in _test_files():
        rel = str(path.relative_to(ROOT))
        if rel == SELF:
            continue
        kind = "guard" if rel in GUARD_FILES else "suite"
        text = path.read_text(encoding="utf-8")
        hits: set[str] = set()
        hits.update(m.group(1) for m in id_re.finditer(text))
        for m in pair_re.finditer(text):
            # Resolve the matched pair by its two literals.
            lits = re.findall(r"""["']([^"']*)["']""", m.group(0))
            if len(lits) == 2 and lits[0] in pair_group and lits[1] in pair_group[lits[0]]:
                hits.add(pair_group[lits[0]][lits[1]])
        for m in mcp_re.finditer(text):
            hits.add(mcp_ids[m.group(1)])
        for cid in hits:
            found[cid][kind].add(rel)
    return {
        cid: {"suite": sorted(v["suite"]), "guard": sorted(v["guard"])}
        for cid, v in sorted(found.items())
    }


def render_map(mapping: dict[str, dict[str, list[str]]]) -> str:
    out = io.StringIO()
    out.write(f"per-command test-coverage map: {len(mapping)} commands\n")
    for cid, refs in mapping.items():
        suite, guard = refs["suite"], refs["guard"]
        if suite:
            state = f"suite-referenced ({len(suite)} file(s))"
            detail = ", ".join(suite)
        elif cid in NAMED_REASONS:
            state = "guard-only — named reason"
            detail = NAMED_REASONS[cid]
        else:
            state = "guard-only — NO REASON"
            detail = ""
        out.write(f"\n{cid}\n  {state}\n")
        if guard:
            out.write(f"  guard: {', '.join(guard)}\n")
        if detail:
            out.write(f"  {detail}\n")
    return out.getvalue()


class CommandCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = build_map()

    def test_every_command_is_named_in_the_combined_suites(self):
        unnamed = [cid for cid, refs in self.map.items() if not refs["suite"] and not refs["guard"]]
        self.assertEqual(
            unnamed,
            [],
            "commands no test names anywhere (see the map in this module): "
            + ", ".join(unnamed),
        )

    def test_every_command_is_suite_referenced_or_carries_a_named_reason(self):
        bare = [
            cid
            for cid, refs in self.map.items()
            if not refs["suite"] and cid not in NAMED_REASONS
        ]
        self.assertEqual(
            bare,
            [],
            "guard-only commands with neither a suite reference nor a "
            "named reason in NAMED_REASONS: " + ", ".join(bare),
        )

    def test_named_reasons_are_current(self):
        problems = []
        for cid, reason in NAMED_REASONS.items():
            if cid not in self.map:
                problems.append(f"{cid}: no such command in the registry")
            elif self.map[cid]["suite"]:
                problems.append(
                    f"{cid}: now suite-referenced ({', '.join(self.map[cid]['suite'])}); "
                    "remove the stale reason"
                )
            if not reason.strip():
                problems.append(f"{cid}: the reason is empty")
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    print(render_map(build_map()))
    unittest.main()
