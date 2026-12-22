"""Prove static-check tests, generic half: builders, failure cases,
degradation, dispatch.

The Godot half's tests (script-cap, the runtime gates, the godot-qa
bridges) stay in the root distribution's tests/test_prove.py and
tests/test_gates.py until step 5, mirroring the split."""
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, generate
from gameright.core.found import Found, RootRefusal
from gameright.core.registry import GROUP_NAMES, Arg, Command, Registry, load_registry
from gameright.prove.prove import (
    DEFAULT_PROVE_RULES,
    PROVE_CHECK_NAMES,
    PROVE_RULES_FILE,
    catalogs,
    catalogs_check,
    contracts_check,
    discover_selftests,
    docs_size,
    file_cap,
    load_graph,
    prove_diff,
    prove_ruleset,
    selftests_run,
)
from gameright.prove.ruleset import gate_off, measured_not_blocking


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    The catalogs tests below assert that references to other
    groups' commands are checked — and can fail. With only this
    package installed those groups do not exist for the check to
    see, so the tests skip there (the step-7 independence legs)
    and run in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


def stub_godot_toolset(testcase, *, script_cap=None, gd_load=None) -> None:
    """Install a fake ``gameright.godot`` toolset in sys.modules.

    The umbrella's optional-import seam is exercised by standing in
    for the real toolset (gameright-godot, landed in step 5) so the
    umbrella's routing is tested without a Godot binary. The stubs
    are removed again when the test ends."""
    pkg = types.ModuleType("gameright.godot")
    pkg.__path__ = []
    prove_mod = types.ModuleType("gameright.godot.prove")
    if script_cap is not None:
        prove_mod.script_cap = script_cap
    gates_mod = types.ModuleType("gameright.godot.gates")
    if gd_load is not None:
        gates_mod.gd_load = gd_load
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    sys.modules["gameright.godot"] = pkg
    sys.modules["gameright.godot.prove"] = prove_mod
    sys.modules["gameright.godot.gates"] = gates_mod

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


def block_godot_toolset(testcase) -> None:
    """Simulate a gameright-prove install without gameright-godot.

    Since step 5 the real toolset is installed alongside in the full
    test environment, so absence is simulated by shadowing its
    modules with None (an import then raises ImportError, exactly
    what the umbrella's seam treats as "not installed"). Restored
    when the test ends."""
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    for name in names:
        sys.modules[name] = None

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


class DocsSizeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_over_limit_docs_are_listed(self):
        write(self.root, "design/big.md", "x" * 9_000)
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["files"], 2)
        self.assertTrue(any("OVER design/big.md" in line for line in found.lines))
        self.assertFalse(any("small.md" in line for line in found.lines))

    def test_changelog_docs_are_skipped(self):
        write(self.root, "design/changelog/2026.md", "x" * 9_000)
        found = docs_size(self.root)
        self.assertEqual(found.fields["files"], 0)

    def test_all_lists_small_docs_too(self):
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root, list_all=True)
        self.assertTrue(any("design/small.md" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(docs_size(self.root / "gone").status, "INFO")

    def test_negative_limit_refused(self):
        # Round-14 audit F1: --limit -1 was accepted and echoed —
        # every doc is at or over a negative limit, so the sweep
        # reported the whole tree as over. It refuses plainly now,
        # in the shape of the other negative numeric options.
        write(self.root, "design/big.md", "x" * 9_000)
        found = docs_size(self.root, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        self.assertIn("--limit must be 0 or more", found.lines[0])
        # Control: the same tree sweeps normally at a sane limit.
        self.assertEqual(docs_size(self.root, limit=8000).fields["over"], 1)

    def test_no_tiers_output_is_the_longstanding_sweep(self):
        # Back-compat pin (issue #279): with no tiers declared
        # the check is the flat sweep exactly as it has always
        # read — same lines, same INFO, same fields.
        write(self.root, "design/big.md", "x" * 9_000)
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(
            found.lines,
            [
                "docs-size: 2 docs, 1 at or over 8000 bytes",
                "OVER design/big.md bytes=9000",
            ],
        )
        self.assertEqual(found.fields, {"files": 2, "over": 1, "limit": 8000})

    def test_tiered_budget_fails_and_names_each_tier(self):
        # Issue #279: with tiers declared the sweep is a budget.
        # The manual is claimed by its own tier before the broad
        # guide tier can judge it; the design doc no tier claims
        # falls to the default tier (the flat limit).
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "docs/manual.md", "x" * 9_000)
        write(self.root, "design/notes.md", "x" * 9_000)
        write(self.root, "docs/small.md", "tiny\n")
        tiers = (
            ("manual", 20_000, ("docs/manual.md",)),
            ("guide", 12_000, ("docs/*.md",)),
        )
        found = docs_size(self.root, tiers=tiers)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 2)
        self.assertEqual(found.fields["files"], 4)
        self.assertEqual(
            found.fields["over_by_tier"], {"guide": 1, "default": 1}
        )
        self.assertIn(
            "OVER docs/guide.md bytes=13000 (tier guide, budget 12000)",
            found.lines,
        )
        self.assertIn(
            "OVER design/notes.md bytes=9000 (tier default, budget 8000)",
            found.lines,
        )
        # The manual stands within its own tier's budget, so the
        # budget does not list it (and never judges it at 12000).
        self.assertFalse(any("manual.md" in line for line in found.lines))

    def test_first_declared_tier_wins(self):
        # Declaration order is the semantics: the same doc is
        # over or within depending on which matching tier the
        # tree declared first.
        write(self.root, "docs/manual.md", "x" * 9_000)
        broad_first = (
            ("broad", 4_000, ("docs/*.md",)),
            ("specific", 20_000, ("docs/manual.md",)),
        )
        found = docs_size(self.root, tiers=broad_first)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "OVER docs/manual.md bytes=9000 (tier broad, budget 4000)",
            found.lines,
        )
        specific_first = (
            ("specific", 20_000, ("docs/manual.md",)),
            ("broad", 4_000, ("docs/*.md",)),
        )
        found = docs_size(self.root, tiers=specific_first)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["over"], 0)

    def test_tiered_all_within_budget_passes(self):
        write(self.root, "docs/guide.md", "x" * 9_000)
        tiers = (("guide", 12_000, ("docs/*.md",)),)
        found = docs_size(self.root, tiers=tiers)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.lines[-1], "no docs over budget")
        self.assertEqual(found.fields["tiers"], ["guide"])

    def test_tiered_list_all_annotates_every_row(self):
        write(self.root, "docs/guide.md", "x" * 9_000)
        write(self.root, "docs/small.md", "tiny\n")
        tiers = (("guide", 12_000, ("docs/*.md",)),)
        found = docs_size(self.root, tiers=tiers, list_all=True)
        self.assertIn(
            "docs/small.md bytes=5 (tier guide, budget 12000)", found.lines
        )
        self.assertIn(
            "docs/guide.md bytes=9000 (tier guide, budget 12000)", found.lines
        )

    def test_negative_tier_limit_refused(self):
        write(self.root, "docs/guide.md", "x" * 100)
        found = docs_size(
            self.root, tiers=(("guide", -1, ("docs/*.md",)),)
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-tier-limit")
        self.assertEqual(found.fields["tier"], "guide")

    # -- the size baseline over the tier judgement (issue #283) --

    TIERS = (("guide", 12_000, ("docs/*.md",)),)

    def _save_docs_baseline(self, **kwargs) -> None:
        found = docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline="design/docs-baseline.json",
            **kwargs,
        )
        self.assertEqual(found.status, "PASS", found.lines)

    def test_saved_baseline_acquits_standing_over_budget_docs(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 0)
        self.assertTrue(
            any("OVER docs/guide.md" in line for line in found.lines),
            found.lines,
        )

    def test_new_and_grown_docs_fail_against_the_baseline(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        write(self.root, "docs/guide.md", "x" * 14_000)
        write(self.root, "docs/other.md", "x" * 13_000)
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 2)
        self.assertTrue(
            any(line.startswith("GREW\t") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(line.startswith("NEW\t") for line in found.lines),
            found.lines,
        )

    def test_shrunk_doc_is_stale_until_the_baseline_is_resaved(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        write(self.root, "docs/guide.md", "x" * 12_500)
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self._save_docs_baseline()
        self.assertEqual(
            docs_size(self.root, tiers=self.TIERS).status, "PASS"
        )

    def test_resave_carries_an_entry_note_forward(self):
        # Issue #463: the size-baseline writer shares the cap
        # writer's round trip — a re-save must carry the user's
        # own keys (a "note", any extra annotation) forward,
        # updating only the measured "bytes".
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            json.dumps(
                [
                    {
                        "path": "docs/guide.md",
                        "bytes": 12_000,
                        "note": "release-check: allow",
                        "owner": "docs",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        # The re-save raises the entry (12000 -> 13000), so under
        # #472 it lands only with the raise allowance; the
        # allowance's record rides the entry it authorises.
        self._save_docs_baseline(
            allow_raise=("the guide grew on purpose", "#472")
        )
        records = json.loads(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            records,
            [
                {
                    "path": "docs/guide.md",
                    "bytes": 13_000,
                    "note": "release-check: allow",
                    "owner": "docs",
                    "raises": [
                        {
                            "from": 12_000,
                            "to": 13_000,
                            "reason": "the guide grew on purpose",
                            "issue": "#472",
                        }
                    ],
                }
            ],
        )

    def test_resave_preserves_an_unchanged_entrys_form(self):
        # Issue #562: the size writer shares the cap writer's
        # form preservation — an entry the re-save does not
        # change keeps its standing text byte for byte, here a
        # single-line entry standing in an expanded file,
        # while the entry the save does change is re-rendered.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "docs/other.md", "x" * 13_500)
        noted = (
            '{"path": "docs/other.md", "bytes": 13500, '
            '"note": "release-check: allow"}'
        )
        write(
            self.root,
            "design/docs-baseline.json",
            "[\n"
            "  {\n"
            '    "path": "docs/guide.md",\n'
            '    "bytes": 14000\n'
            "  },\n"
            f"  {noted}\n"
            "]\n",
        )
        self._save_docs_baseline()
        text = (self.root / "design/docs-baseline.json").read_text(
            encoding="utf-8"
        )
        self.assertIn(f"  {noted}\n", text)
        records = {r["path"]: r for r in json.loads(text)}
        self.assertEqual(records["docs/guide.md"]["bytes"], 13_000)
        self.assertEqual(records["docs/other.md"]["bytes"], 13_500)
        self.assertEqual(
            records["docs/other.md"]["note"], "release-check: allow"
        )

    def test_unchanged_docs_resave_rewrites_the_file_as_itself(self):
        # Issue #562: with nothing to change, the re-save is
        # the identity — the file comes back byte for byte,
        # single-line entries and all.
        write(self.root, "docs/guide.md", "x" * 13_000)
        before = '[\n  {"path": "docs/guide.md", "bytes": 13000}\n]\n'
        write(self.root, "design/docs-baseline.json", before)
        self._save_docs_baseline()
        self.assertEqual(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            ),
            before,
        )

    def test_resave_refuses_a_raise_bare(self):
        # Issue #472: the docs-size writer shares the never-up
        # enforcement — a bare re-save that would raise the
        # recorded entry is refused and writes nothing.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            json.dumps(
                [{"path": "docs/guide.md", "bytes": 12_000}], indent=2
            )
            + "\n",
        )
        before = (self.root / "design/docs-baseline.json").read_text(
            encoding="utf-8"
        )
        found = docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline="design/docs-baseline.json",
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "docs/guide.md" in line and "12000 -> 13000" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            ),
            before,
        )

    def test_flat_sweep_never_ratchets(self):
        # The baseline belongs to the tier judgement: the flat
        # sweep stays the long-standing INFO listing even with a
        # baseline file standing in the tree.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            '[{"path": "docs/guide.md", "bytes": 13000}]\n',
        )
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertNotIn("baseline", found.fields)

    def test_malformed_docs_baseline_fails_plainly(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "design/docs-baseline.json", "{broken\n")
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")


class LandingBaselineTests(unittest.TestCase):
    """Issue #661: a baseline re-derived at landing, not carried
    as branch content. Two branches bank growth on the same
    baseline from the same base; the second landing recomputes
    the baseline on the merged tree through the check's own
    save, judged against the union of the two landings' claims,
    so the sibling landing is an ordinary event — and growth
    beyond every claim is refused in the standing words."""

    TIERS = (("guide", 12_000, ("docs/*.md",)),)
    DOCS_BASELINE = "design/docs-baseline.json"
    CAP_BASELINE = "design/file-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Landing Test")
        self._git("config", "user.email", "landing@example.invalid")

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def _records(self, rel):
        data = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return {
            record.get("path") or record.get("dupe"): record
            for record in data
        }

    # -- the docs-size fixture: two branches, one baseline ----

    def _docs_save(self, **kwargs):
        return docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline=self.DOCS_BASELINE,
            **kwargs,
        )

    def _two_branch_docs_tree(self):
        write(self.root, "docs/shared.md", "x" * 12_500)
        write(self.root, "docs/alpha.md", "x" * 5_000)
        write(self.root, "docs/beta.md", "x" * 5_000)
        write(
            self.root,
            self.DOCS_BASELINE,
            json.dumps(
                [
                    {
                        "path": "docs/shared.md",
                        "bytes": 12_500,
                        "note": "standing debt",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "docs/alpha.md", "x" * 13_000)
        found = self._docs_save(
            allow_raise=("alpha grew for branch A", "#111")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: alpha grows")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "docs/beta.md", "x" * 14_000)
        found = self._docs_save(
            allow_raise=("beta grew for branch B", "#222")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: beta grows")
        self._git("checkout", "main")

    def _land_docs_branch(self, first, second):
        self._git("merge", "--no-ff", "-m", f"land {first}", first)
        self._git("checkout", second)
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        found = self._docs_save(landing_with="MERGE_HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        self.assertTrue(
            any("re-derived at landing" in line for line in found.lines),
            found.lines,
        )
        self._commit_all(f"land {second}")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", f"take {second}", second)

    def _expected_docs_records(self):
        return {
            "docs/shared.md": {
                "path": "docs/shared.md",
                "bytes": 12_500,
                "note": "standing debt",
            },
            "docs/alpha.md": {
                "path": "docs/alpha.md",
                "bytes": 13_000,
                "raises": [
                    {
                        "from": None,
                        "to": 13_000,
                        "reason": "alpha grew for branch A",
                        "issue": "#111",
                    }
                ],
            },
            "docs/beta.md": {
                "path": "docs/beta.md",
                "bytes": 14_000,
                "raises": [
                    {
                        "from": None,
                        "to": 14_000,
                        "reason": "beta grew for branch B",
                        "issue": "#222",
                    }
                ],
            },
        }

    def test_two_docs_landings_in_either_order_derive_one_baseline(self):
        outcomes = []
        for first, second in (
            ("branch-a", "branch-b"),
            ("branch-b", "branch-a"),
        ):
            self._two_branch_docs_tree()
            self._land_docs_branch(first, second)
            records = self._records(self.DOCS_BASELINE)
            self.assertEqual(records, self._expected_docs_records())
            # The landed baseline is the recomputation over the
            # merged tree: a plain save of the same tree writes
            # the same measured sizes.
            found = docs_size(
                self.root,
                tiers=self.TIERS,
                save_baseline="design/recomputed.json",
            )
            self.assertEqual(found.status, "PASS", found.lines)
            recomputed = self._records("design/recomputed.json")
            self.assertEqual(
                {p: r["bytes"] for p, r in recomputed.items()},
                {p: r["bytes"] for p, r in records.items()},
            )
            # And the landed tree judges clean against it.
            found = docs_size(self.root, tiers=self.TIERS)
            self.assertEqual(found.status, "PASS", found.lines)
            outcomes.append(records)
            if first == "branch-a":
                # Rebuild the fixture from scratch for the
                # opposite landing order.
                self._tmp = tempfile.TemporaryDirectory()
                self.addCleanup(self._tmp.cleanup)
                self.root = Path(self._tmp.name) / "tree"
                self.root.mkdir()
                self._git("init", "-b", "main")
                self._git("config", "user.name", "Landing Test")
                self._git(
                    "config", "user.email", "landing@example.invalid"
                )
        self.assertEqual(outcomes[0], outcomes[1])

    def test_landing_refuses_growth_beyond_every_claim(self):
        write(self.root, "docs/shared.md", "x" * 12_500)
        write(
            self.root,
            self.DOCS_BASELINE,
            json.dumps(
                [{"path": "docs/shared.md", "bytes": 12_500}], indent=2
            )
            + "\n",
        )
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "docs/shared.md", "x" * 13_000)
        found = self._docs_save(allow_raise=("branch A growth", "#111"))
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: shared grows")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "docs/shared.md", "x" * 12_800)
        found = self._docs_save(allow_raise=("branch B growth", "#222"))
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: shared grows")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land branch-b", "branch-b")
        self._git("checkout", "branch-a")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        # The merge's combined content stands at more than either
        # landing measured — growth no claim covers.
        write(self.root, "docs/shared.md", "x" * 13_500)
        before = (self.root / self.DOCS_BASELINE).read_bytes()
        found = self._docs_save(landing_with="MERGE_HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "baseline-raise-refused")
        self.assertTrue(
            any(
                "docs/shared.md" in line and "13000 -> 13500" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any("--allow-raise" in line for line in found.lines),
            found.lines,
        )
        # Issue #701: the landing derivation's beyond-claim
        # refusal names the remedy in its own text — trim
        # or split the page to within its recorded claim,
        # the raise the named exception.
        self.assertTrue(
            any(
                "trim or split" in line and "the exception" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(
            (self.root / self.DOCS_BASELINE).read_bytes(), before
        )
        # Under an allowance the move lands, recorded on the
        # entry beside both landings' own records.
        found = self._docs_save(
            landing_with="MERGE_HEAD",
            allow_raise=("the merge combined both growths", "#661"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        record = self._records(self.DOCS_BASELINE)["docs/shared.md"]
        self.assertEqual(record["bytes"], 13_500)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 12_500,
                    "to": 13_000,
                    "reason": "branch A growth",
                    "issue": "#111",
                },
                {
                    "from": 12_500,
                    "to": 12_800,
                    "reason": "branch B growth",
                    "issue": "#222",
                },
                {
                    "from": 13_000,
                    "to": 13_500,
                    "reason": "the merge combined both growths",
                    "issue": "#661",
                },
            ],
        )

    def test_landing_with_an_unresolvable_ref_refuses_plainly(self):
        self._two_branch_docs_tree()
        before = (self.root / self.DOCS_BASELINE).read_bytes()
        found = self._docs_save(landing_with="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "landing-claims-unreadable"
        )
        self.assertTrue(
            any("no-such-ref" in line for line in found.lines),
            found.lines,
        )
        self.assertEqual(
            (self.root / self.DOCS_BASELINE).read_bytes(), before
        )

    # -- the file-cap fixture: sizes and dupes in one file ----

    def test_file_cap_landing_unions_size_and_dupe_claims(self):
        write(self.root, "scripts/big.py", "x" * 11_000)
        write(self.root, "scripts/x/tool.gd", "x" * 100)
        write(self.root, "scripts/y/tool.gd", "x" * 100)
        found = file_cap(
            self.root, save_baseline=self.CAP_BASELINE
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "scripts/z/tool.gd", "x" * 100)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            allow_raise=("tool.gd gains its third home", "#111"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: a third tool.gd")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "scripts/big.py", "x" * 12_000)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            allow_raise=("big.py grew", "#222"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: big.py grows")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land branch-b", "branch-b")
        self._git("checkout", "branch-a")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            landing_with="MERGE_HEAD",
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        records = self._records(self.CAP_BASELINE)
        self.assertEqual(
            records["scripts/big.py"],
            {
                "path": "scripts/big.py",
                "bytes": 12_000,
                "raises": [
                    {
                        "from": 11_000,
                        "to": 12_000,
                        "reason": "big.py grew",
                        "issue": "#222",
                    }
                ],
            },
        )
        self.assertEqual(
            records["tool.gd"],
            {
                "dupe": "tool.gd",
                "paths": [
                    "scripts/x/tool.gd",
                    "scripts/y/tool.gd",
                    "scripts/z/tool.gd",
                ],
                "raises": [
                    {
                        "from": [
                            "scripts/x/tool.gd",
                            "scripts/y/tool.gd",
                        ],
                        "to": [
                            "scripts/x/tool.gd",
                            "scripts/y/tool.gd",
                            "scripts/z/tool.gd",
                        ],
                        "reason": "tool.gd gains its third home",
                        "issue": "#111",
                    }
                ],
            },
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)


class LandingDerivationPayloadTests(unittest.TestCase):
    """Issue #735: the derivation's idempotence property, at
    the payload level the writers verify before writing — a
    derived baseline, taken as its own claims, derives to
    itself, records and all."""

    def test_cap_payload_is_a_fixed_point_under_its_own_claims(self):
        from gameright.prove.baselines import (
            _claims_from_payload,
            _landing_cap_payload,
        )

        claims = _claims_from_payload([
            {
                "path": "src/big.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "earlier",
                     "issue": "#9"}
                ],
            }
        ])
        payload, refused, defect = _landing_cap_payload(
            "design/file-cap-baseline.json", claims,
            {"src/big.py": 260}, {},
            allowance=("deliberate growth", "#735"),
        )
        self.assertIsNotNone(payload, refused + defect)
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        again, refused, defect = _landing_cap_payload(
            "design/file-cap-baseline.json",
            _claims_from_payload(payload), {"src/big.py": 260}, {},
        )
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        self.assertEqual(again, payload)

    def test_size_payload_is_a_fixed_point_under_its_own_claims(self):
        from gameright.prove.baselines import (
            _claims_from_payload,
            _landing_size_payload,
        )

        claims = _claims_from_payload(
            [{"path": "docs/a.md", "bytes": 1200}]
        )
        payload, refused, defect = _landing_size_payload(
            "design/docs-baseline.json", claims, {"docs/a.md": 1500},
            allowance=("deliberate growth", "#735"),
        )
        self.assertIsNotNone(payload, refused + defect)
        again, refused, defect = _landing_size_payload(
            "design/docs-baseline.json",
            _claims_from_payload(payload), {"docs/a.md": 1500},
        )
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        self.assertEqual(again, payload)

    def test_idempotence_defect_names_the_differing_entry(self):
        from gameright.prove.baselines import _landing_idempotence_defect

        self.assertEqual(
            _landing_idempotence_defect(
                "design/file-cap-baseline.json",
                [{"path": "a.py", "bytes": 5}],
                [{"path": "a.py", "bytes": 5}],
            ),
            [],
        )
        defect = _landing_idempotence_defect(
            "design/file-cap-baseline.json",
            [{"path": "a.py", "bytes": 5}],
            [{"path": "a.py", "bytes": 6}],
        )
        self.assertTrue(defect)
        self.assertIn("a.py", defect[0])


ROUTES = (
    "version: 1\n"
    "gates:\n"
    "  tunables:\n"
    "    file: design/tunables.md\n"
    "    when: numbers_change\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes"\n'
    "    jobs:\n"
    "      melee: design/combat-melee.md\n"
    "  ui:\n"
    "    file: design/ui.md\n"
    '    read_when: "menus"\n'
    "    jobs:\n"
    "      pause: design/ui-pause.md\n"
)

ROUTED_DOCS = (
    "design/tunables.md",
    "design/combat.md",
    "design/combat-melee.md",
    "design/ui.md",
    "design/ui-pause.md",
)


class LoadGraphTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")

    def test_consistent_routes_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["doors"], 2)
        self.assertEqual(found.fields["jobs"], 2)

    def test_missing_routed_doc_fails(self):
        (self.root / "design/combat-melee.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("combat-melee" in line for line in found.lines))

    def test_unrouted_doc_fails(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("orphan" in line for line in found.lines))

    def test_duplicate_door_file_fails(self):
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace("file: design/ui.md", "file: design/combat.md"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("duplicate door file" in line for line in found.lines))

    def test_no_routes_degrades_to_info(self):
        bare = self.root / "bare"
        bare.mkdir()
        self.assertEqual(load_graph(bare).status, "INFO")

    def test_protocol_doc_named_by_routes_is_existence_checked(self):
        # The two-folder split (issue #95): routes name protocol
        # docs in boot/requires/gates/indexes, and a named file is
        # existence-checked like a design one (the starter's
        # skeleton, issue #139, routes protocol docs from birth).
        write(self.root, "protocol/work-cycle.md", "# Cycle\n")
        write(
            self.root,
            "design/routes.yaml",
            ROUTES + "\nboot:\n  paths:\n    default: protocol/work-cycle.md\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        (self.root / "protocol/work-cycle.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("work-cycle" in line for line in found.lines))

    def test_unrouted_protocol_doc_is_not_a_problem(self):
        # Protocol docs are reached through the protocol index,
        # not the routes (docs/doc.md): an unrouted one is fine,
        # where an unrouted design doc fails (test_unrouted_doc_fails).
        write(self.root, "protocol/extra-law.md", "# Extra\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_broken_routes_in_a_docless_tree_fail(self):
        # Round-13 audit F1: a routes.yaml that does not parse was
        # read as an empty mapping, so a tree with no docs at all
        # passed problems=0 over a file that was never read.
        bare = self.root / "docless"
        (bare / "design").mkdir(parents=True)
        (bare / "design" / "routes.yaml").write_text(
            "doors: [a, b\n", encoding="utf-8")
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertTrue(any("routes.yaml" in line for line in found.lines))

    def test_binary_routes_fail(self):
        bare = self.root / "binary"
        (bare / "design").mkdir(parents=True)
        (bare / "design" / "routes.yaml").write_bytes(b"\xff\xfe\x00\x01")
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)

    def test_routes_directory_fails_not_info(self):
        # Round-13 audit F12 (load-graph half): a routes.yaml that
        # is a directory is present but unreadable, not absent.
        bare = self.root / "dirfile"
        (bare / "design" / "routes.yaml").mkdir(parents=True)
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)

    def _routes_with_jobs(self, jobs_block: str) -> Path:
        # A minimal tree (one door, one doc) so the jobs shape is the
        # only thing that can move the verdict.
        root = Path(self._tmp.name) / "minimal"
        write(root, "design/ui.md", "# UI\n")
        write(
            root,
            "design/routes.yaml",
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            + jobs_block,
        )
        return root

    def test_flow_list_jobs_fail_instead_of_counting_characters(self):
        # jobs: [pause, settings] read as a mapping is the string
        # "[pause, settings]" iterated per character — 17 phantom
        # jobs and a green verdict whose docs were never checked.
        found = load_graph(self._routes_with_jobs("    jobs: [pause, settings]\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["jobs"], 0)
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_block_list_jobs_fail_instead_of_vanishing(self):
        found = load_graph(self._routes_with_jobs("    jobs:\n      - pause\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_scalar_jobs_fail(self):
        found = load_graph(self._routes_with_jobs("    jobs: pause\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_empty_list_jobs_pass_as_no_jobs(self):
        found = load_graph(self._routes_with_jobs("    jobs: []\n"))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["jobs"], 0)


VOCAB_ROUTES = (
    "version: 1\n"
    "indexes:\n"
    "  topics: design/README.md\n"
    "  protocol: protocol/README.md\n"
    "boot:\n"
    "  paths:\n"
    "    default: protocol/work-cycle.md\n"
    "doors:\n"
    "  overview:\n"
    "    file: design/overview.md\n"
)

DESIGN_INDEX = (
    "# Design index\n"
    "\n"
    "Status: index\n"
    "\n"
    "## Status key\n"
    "\n"
    "Kinds (the `Status:` header in a design doc): `current plan`\n"
    "(a design the project is building to), `index` (a front door\n"
    "like this one), `record` (a measured record).\n"
    "\n"
    "Lifecycle (the Status column in this index's tables):\n"
    "`settled` (decided and in force), `in build` (decided, being\n"
    "built), `open` (questions still the owner's to answer).\n"
    "\n"
    "## Topics\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| design/overview.md | purpose and scope | settled |\n"
)

PROTOCOL_INDEX = (
    "# Agent protocol\n"
    "\n"
    "## Status key\n"
    "\n"
    "A protocol doc's Status line carries its *lifecycle*, one of\n"
    "a closed set: `settled` (decided and in force), `in build`\n"
    "(decided, being built), `open` (questions still the owner's\n"
    "to answer). A doc's *kind* is a separate axis, stated in its\n"
    "Covers line here. The vocabulary is declared here and in\n"
    "`design/README.md` and nowhere else.\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| protocol/work-cycle.md | the work cycle | open |\n"
)


class LoadGraphVocabularyTests(unittest.TestCase):
    """Issue #178: the Status headers and index lifecycle values
    against the vocabularies the folder indexes declare."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", VOCAB_ROUTES)
        write(self.root, "design/README.md", DESIGN_INDEX)
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        write(self.root, "protocol/README.md", PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            "# Work cycle\n\nStatus: open — decided by the owner, 2026-01-01\n",
        )

    def test_declared_vocabularies_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["problems"], 0)

    def test_drifted_kind_fails(self):
        write(self.root, "design/overview.md", "# Overview\n\nStatus: final-ish\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/overview.md" in line and "final-ish" in line
                and "current plan" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_missing_status_header_fails(self):
        write(self.root, "design/overview.md", "# Overview\n\nNo header here.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/overview.md" in line and "no Status header" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_index_lifecycle_drift_fails(self):
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "| done-ish |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/README.md" in line and "done-ish" in line
                and "design/overview.md" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_empty_index_status_cell_fails(self):
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "|  |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names no lifecycle status" in line for line in found.lines),
            found.lines,
        )

    def test_protocol_status_line_drift_fails(self):
        write(
            self.root,
            "protocol/work-cycle.md",
            "# Work cycle\n\nStatus: final-ish — decided by the owner, 2026-01-01\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/work-cycle.md" in line and "final-ish" in line
                # The declared list is exactly the key's list: the
                # closing sentence's `design/README.md` cross-
                # reference is not a fourth lifecycle word.
                and "settled, in build, open)" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_protocol_missing_status_line_fails(self):
        write(self.root, "protocol/work-cycle.md", "# Work cycle\n\nNo line.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/work-cycle.md" in line and "no Status line" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_protocol_index_row_drift_fails(self):
        write(
            self.root,
            "protocol/README.md",
            PROTOCOL_INDEX.replace("| open |", "| done-ish |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/README.md" in line and "done-ish" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_axes_stay_separate(self):
        # A lifecycle word in a design doc's kind slot is not a
        # kind, and a kind word in an index's Status column is not
        # a lifecycle: each surface is judged on its own axis.
        write(self.root, "design/overview.md", "# Overview\n\nStatus: settled\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names kind 'settled'" in line for line in found.lines),
            found.lines,
        )
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "| record |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries lifecycle status 'record'" in line for line in found.lines),
            found.lines,
        )

    def test_tree_is_judged_by_its_own_declared_words(self):
        # Nothing is hardcoded: a tree declaring different words is
        # judged by them, and the starter's words fail there.
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("`current plan`", "`draft`")
            .replace("`settled`", "`alive`")
            .replace("| settled |", "| alive |"),
        )
        write(self.root, "design/overview.md", "# Overview\n\nStatus: draft\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names kind 'current plan'" in line for line in found.lines),
            found.lines,
        )

    def test_undeclared_vocabulary_degrades_to_a_note(self):
        # No indexes at all: the surfaces exist (a design doc with
        # a free-text header, a routed protocol doc) but nothing
        # declares the words, so nothing is judged — and the check
        # says so instead of passing silently.
        bare = self.root / "bare"
        write(
            bare,
            "design/routes.yaml",
            "version: 1\n"
            "boot:\n"
            "  paths:\n"
            "    default: protocol/work-cycle.md\n"
            "doors:\n"
            "  overview:\n"
            "    file: design/overview.md\n",
        )
        write(bare, "design/overview.md", "# Overview\n\nStatus: anything goes\n")
        write(bare, "protocol/work-cycle.md", "# Cycle\n\nStatus: whatever\n")
        found = load_graph(bare)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("Status headers are not judged" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("Status lines are not judged" in line for line in found.lines),
            found.lines,
        )

    def test_missing_protocol_index_degrades_its_axis_only(self):
        # With the protocol index gone, its axis degrades to a note
        # (the routed protocol doc's Status line is not judged),
        # while the design axes — declared by the design index,
        # which is still there — keep judging. The FAIL here is
        # the pre-existing existence failure: the routes name the
        # missing index file.
        (self.root / "protocol/README.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")  # routes names the missing index
        self.assertTrue(
            any("Status lines are not judged" in line for line in found.lines),
            found.lines,
        )


BUCKET_ROUTES = (
    "version: 1\n"
    "boot:\n"
    "  agents: AGENTS.md\n"
    "  paths:\n"
    "    default: protocol/work-cycle.md\n"
    "requires:\n"
    "  default:\n"
    "    - design/constraints.md\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes, melee weapons, damage"\n'
    "    jobs:\n"
    "      melee: design/combat-melee.md\n"
    "  ui:\n"
    "    file: design/ui.md\n"
    '    read_when: "menus, pause screens"\n'
    "    jobs: {}\n"
    "gates:\n"
    "  tunables:\n"
    "    file: design/tunables.md\n"
    "    when: numbers_change\n"
    "conflicts_with:\n"
    "  combat:\n"
    "    - ui\n"
    "boot_max:\n"
    "  default:\n"
    "    - AGENTS.md\n"
    "    - protocol/work-cycle.md\n"
    "    - design/constraints.md\n"
    "boot_budgets:\n"
    "  files:\n"
    "    AGENTS.md: 100\n"
    "    protocol/work-cycle.md: 500\n"
    "    design/constraints.md: 500\n"
    "fetch_ban:\n"
    "  design/combat.md:\n"
    "    - reopen the agents file\n"
)

BUCKET_DOCS = (
    "design/constraints.md",
    "design/combat.md",
    "design/combat-melee.md",
    "design/ui.md",
    "design/tunables.md",
)


class LoadGraphBucketTests(unittest.TestCase):
    """Issue #187: the routes buckets the starter declares —
    conflicts_with, boot_max, fetch_ban, and the boot_budgets
    section — are enforced by load-graph, restoring the demo
    checker's parity. An undeclared bucket judges nothing."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._lay(BUCKET_ROUTES)

    def _lay(self, routes: str):
        write(self.root, "design/routes.yaml", routes)
        write(self.root, "AGENTS.md", "x" * 50)
        write(
            self.root,
            "protocol/work-cycle.md",
            "Read design/constraints.md and AGENTS.md first.\n",
        )
        for rel in BUCKET_DOCS:
            write(self.root, rel, "# Doc\n")

    def _fails(self, found) -> list[str]:
        return [line for line in found.lines if line.startswith("FAIL")]

    def test_declared_buckets_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 4)

    def _plain_tree(self, routes: str) -> Path:
        # A fresh tree carrying only the LoadGraphTests fixture, so
        # the bucket declarations are the only variable.
        root = self.root / "plain"
        write(root, "design/routes.yaml", routes)
        for rel in ROUTED_DOCS:
            write(root, rel, "# Doc\n")
        return root

    def test_undeclared_buckets_are_silent(self):
        found = load_graph(self._plain_tree(ROUTES))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 0)

    def test_empty_buckets_count_as_undeclared(self):
        found = load_graph(
            self._plain_tree(
                ROUTES + "conflicts_with: {}\nboot_max: {}\nfetch_ban: {}\nboot_budgets: {}\n"
            )
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 0)

    def test_conflicts_unknown_source_fails(self):
        self._lay(BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  sideways:\n    - ui\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with" in line and "sideways" in line for line in self._fails(found)))

    def test_conflicts_unknown_target_fails(self):
        self._lay(BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  combat:\n    - sideways\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with" in line and "sideways" in line for line in self._fails(found)))

    def test_conflicts_shared_token_fails(self):
        self._lay(BUCKET_ROUTES.replace("menus, pause screens", "menus, damage screens"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("share read_when tokens: damage" in line for line in self._fails(found)))

    def test_conflicts_shared_token_is_stemmed(self):
        # The demo's stemming folds plurals: "screens" and "screen"
        # are one trigger.
        self._lay(BUCKET_ROUTES.replace("damage", "screen"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("share read_when tokens: screen" in line for line in self._fails(found)))

    def test_conflicts_stopword_overlap_passes(self):
        # Sharing only function words is not sharing a trigger.
        self._lay(
            BUCKET_ROUTES.replace("strikes, melee weapons, damage", "the strikes")
            .replace("menus, pause screens", "the menus")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_conflicts_job_takes_its_doors_tokens(self):
        # GameRight routes carry no per-job phrase (the demo read a
        # separate job_read_when map): a job's tokens are its door's.
        self._lay(
            BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  melee:\n    - ui\n")
            .replace("menus, pause screens", "menus, damage screens")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("melee and ui" in line for line in self._fails(found)))

    def test_conflicts_doc_path_takes_its_routing_doors_tokens(self):
        self._lay(
            BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  design/combat.md:\n    - ui\n")
            .replace("menus, pause screens", "menus, damage screens")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("design/combat.md and ui" in line for line in self._fails(found)))

    def test_boot_max_unknown_key_fails(self):
        self._lay(BUCKET_ROUTES.replace("boot_max:\n  default:", "boot_max:\n  sideways:"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_max: sideways is not a boot path" in line for line in self._fails(found)))

    def test_boot_max_missing_entry_for_a_boot_path_fails(self):
        routes = BUCKET_ROUTES.replace(
            "    default: protocol/work-cycle.md\n",
            "    default: protocol/work-cycle.md\n    alt: protocol/alt.md\n",
        )
        self._lay(routes)
        write(self.root, "protocol/alt.md", "# Alt\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot path alt has no boot_max entry" in line for line in self._fails(found)))

    def test_boot_max_entry_must_list_boot_doc_and_agents(self):
        routes = BUCKET_ROUTES.replace(
            "    - AGENTS.md\n    - protocol/work-cycle.md\n    - design/constraints.md\n",
            "    - design/constraints.md\n",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        fails = self._fails(found)
        self.assertTrue(any("must list the boot doc itself" in line for line in fails))
        self.assertTrue(any("must list the agents file" in line for line in fails))

    def test_boot_max_listed_missing_root_doc_fails(self):
        # A root doc is not covered by the generic routed-doc check,
        # so the bucket reports it itself.
        routes = BUCKET_ROUTES.replace(
            "    - design/constraints.md\n", "    - design/constraints.md\n    - BOT.md\n"
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_max" in line and "BOT.md" in line for line in self._fails(found)))

    def test_boot_containment_fails_on_an_outside_citation(self):
        write(self.root, "protocol/work-cycle.md", "Read design/ui.md too.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("outside its boot_max set: design/ui.md" in line for line in self._fails(found)))

    def test_boot_containment_ignores_negated_lines(self):
        # A line that forbids a read is not an instruction to read.
        write(self.root, "protocol/work-cycle.md", "Do not read design/ui.md for this.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_boot_containment_allows_gate_citations(self):
        # Gates stand outside any one boot read (the demo's allowed
        # set): citing the tunables gate's doc is not an escape.
        write(self.root, "protocol/work-cycle.md", "Numbers live in design/tunables.md.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_budgets_declared_means_no_budget_verdict(self):
        routes = BUCKET_ROUTES.replace(
            "boot_budgets:\n  files:\n    AGENTS.md: 100\n"
            "    protocol/work-cycle.md: 500\n    design/constraints.md: 500\n",
            "",
        )
        self._lay(routes)
        write(self.root, "AGENTS.md", "x" * 5000)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 3)

    def test_budget_over_file_cap_fails(self):
        write(self.root, "AGENTS.md", "x" * 150)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot file over its byte budget: AGENTS.md is 150 bytes, budget 100" in line for line in self._fails(found)))

    def test_budget_missing_for_a_boot_file_fails(self):
        routes = BUCKET_ROUTES.replace("    protocol/work-cycle.md: 500\n", "")
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no byte budget declared for boot file protocol/work-cycle.md" in line for line in self._fails(found)))

    def test_budget_unbudgeted_exempts_a_boot_file(self):
        routes = BUCKET_ROUTES.replace("    protocol/work-cycle.md: 500\n", "").replace(
            "fetch_ban:", "  unbudgeted:\n    - protocol/work-cycle.md\nfetch_ban:"
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_budget_set_over_cap_fails(self):
        routes = BUCKET_ROUTES.replace(
            "fetch_ban:",
            "  sets:\n    default_boot:\n      bytes: 60\n"
            "      files: [AGENTS.md, protocol/work-cycle.md]\nfetch_ban:",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot read set over its byte budget: default_boot" in line for line in self._fails(found)))

    def test_budget_set_within_cap_passes(self):
        routes = BUCKET_ROUTES.replace(
            "fetch_ban:",
            "  sets:\n    default_boot:\n      bytes: 10000\n"
            "      files: [AGENTS.md, protocol/work-cycle.md]\nfetch_ban:",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_fetch_ban_phrase_fails_case_insensitively(self):
        write(self.root, "design/combat.md", "Never REOPEN THE AGENTS FILE here.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("fetch_ban: design/combat.md contains the banned phrase" in line for line in self._fails(found)))

    def test_fetch_ban_missing_root_doc_fails(self):
        routes = BUCKET_ROUTES.replace("  design/combat.md:\n    - reopen the agents file\n", "  BOT.md:\n    - reopen the agents file\n")
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("fetch_ban: BOT.md is not in the tree" in line for line in self._fails(found)))

    def test_malformed_bucket_fails_plainly(self):
        self._lay(BUCKET_ROUTES.replace("conflicts_with:\n  combat:\n    - ui\n", "conflicts_with: combat\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with must be a mapping" in line for line in self._fails(found)))

    def test_malformed_budget_fails_plainly(self):
        self._lay(BUCKET_ROUTES.replace("    AGENTS.md: 100\n", "    AGENTS.md: plenty\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_budgets" in line and "whole number of bytes" in line for line in self._fails(found)))


INDEX_ROUTES = (
    "doors:\n"
    "  index:\n"
    "    file: design/README.md\n"
    "  overview:\n"
    "    file: design/overview.md\n"
    "  combat:\n"
    "    file: design/combat.md\n"
)

AGREEMENT_DESIGN_INDEX = (
    "# Design index\n\n"
    "| Doc | What it is |\n"
    "|---|---|\n"
    "| design/overview.md | The project's purpose |\n"
    "| design/combat.md | The combat design |\n\n"
    "| When the work is about\u2026 | File |\n"
    "|---|---|\n"
    "| strikes | design/combat.md |\n"
)

AGREEMENT_PROTOCOL_INDEX = (
    "# Agent protocol\n\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| AGENTS.md | The root router | open |\n"
    "| protocol/work-cycle.md | The work cycle | open |\n"
)


class IndexAgreementTests(unittest.TestCase):
    """Issue #179: load-graph's index half — the design/protocol
    index tables against the filesystem."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", INDEX_ROUTES)
        write(self.root, "design/README.md", AGREEMENT_DESIGN_INDEX)
        write(self.root, "design/overview.md", "# Overview\n")
        write(self.root, "design/combat.md", "# Combat\n")
        write(self.root, "AGENTS.md", "# Router\n")
        write(self.root, "protocol/README.md", AGREEMENT_PROTOCOL_INDEX)
        write(self.root, "protocol/work-cycle.md", "# Cycle\n")

    def test_indexes_in_agreement_pass(self):
        # combat is named by both the foundation table and the
        # topic lookup: the prescribed shape, not a duplicate.
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["indexes"], 2)
        self.assertEqual(found.fields["index_rows"], 5)

    def test_index_row_naming_a_missing_doc_fails(self):
        write(
            self.root,
            "design/README.md",
            AGREEMENT_DESIGN_INDEX.replace(
                "| design/combat.md | The combat design |",
                "| design/combat.md | The combat design |\n"
                "| design/gone.md | Deleted last week |",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("gone.md" in line for line in found.lines))

    def test_unrowed_doc_fails(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        # Route the orphan so the routes half stays green and the
        # failure is the index half's alone.
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES + "  orphan:\n    file: design/orphan.md\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries no row" in line and "orphan" in line for line in found.lines),
            found.lines,
        )

    def test_duplicate_row_in_one_table_fails(self):
        write(
            self.root,
            "design/README.md",
            AGREEMENT_DESIGN_INDEX.replace(
                "| design/combat.md | The combat design |",
                "| design/combat.md | The combat design |\n"
                "| design/combat.md | The same doc, claimed twice |",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("one row per doc" in line for line in found.lines))

    def test_no_index_degrades_to_a_plain_line_not_a_failure(self):
        (self.root / "design/README.md").unlink()
        (self.root / "protocol/README.md").unlink()
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES.replace(
                "  index:\n    file: design/README.md\n", ""
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["indexes"], 0)
        self.assertTrue(any("not present" in line for line in found.lines))

    def test_exempt_buckets_and_subfolder_indexes_are_not_docs(self):
        # Tasks, refs and changelog files are exempt buckets (the
        # routes rule's list, not a second one), and a subfolder's
        # README is an index itself: none of them needs a row.
        write(self.root, "design/tasks/a-task.md", "# Task\n")
        write(self.root, "design/refs/shot.md", "# Ref\n")
        write(self.root, "design/changelog/a-note.md", "# Note\n")
        write(self.root, "design/benchmarks/README.md", "# Benchmarks\n")
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES.replace(
                "  combat:\n    file: design/combat.md\n",
                "  combat:\n    file: design/combat.md\n"
                "  benchmarks:\n    file: design/benchmarks/README.md\n",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_protocol_row_naming_a_missing_doc_fails(self):
        (self.root / "protocol/work-cycle.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("work-cycle" in line for line in found.lines))

    def test_unrowed_protocol_doc_fails(self):
        write(self.root, "protocol/extra-law.md", "# Extra law\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries no row" in line and "extra-law" in line for line in found.lines),
            found.lines,
        )

    def test_index_as_directory_fails(self):
        (self.root / "design/README.md").unlink()
        (self.root / "design/README.md").mkdir()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("is a directory" in line for line in found.lines))


TRUTH_ROUTES = (
    "version: 1\n"
    "indexes:\n"
    "  design: design/README.md\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes"\n'
    "    jobs: {}\n"
)

# The starter's Status key shape (gameright.core.starter): the
# closed lifecycle vocabulary, declared in the index.
TRUTH_DESIGN_INDEX = (
    "# Design index\n"
    "\n"
    "Status: index\n"
    "\n"
    "## Status key\n"
    "\n"
    "Kinds (the `Status:` header in a design doc): `current plan`,\n"
    "`index`, `record`.\n"
    "\n"
    "Lifecycle (the Status column in this index's tables):\n"
    "`settled` (decided and in force), `in build` (decided, being\n"
    "built), `open` (questions still the owner's to answer).\n"
    "\n"
    "## Topics\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| design/combat.md | Melee and damage | open |\n"
)

TRUTH_PROTOCOL_INDEX = (
    "# Agent protocol\n"
    "\n"
    "## Status key\n"
    "\n"
    "A protocol doc's Status line carries its *lifecycle*, one of\n"
    "a closed set: `settled` (decided and in force), `in build`\n"
    "(decided, being built), `open` (questions still the owner's\n"
    "to answer).\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| protocol/work-cycle.md | The work cycle | open |\n"
)

# The starter's protocol template, unfilled (starter._protocol_doc):
# Status open over the placeholder Decided entry.
TRUTH_PROTOCOL_PLACEHOLDER = (
    "# Work cycle\n"
    "\n"
    "Status: open — decided by <the project owner>, <YYYY-MM-DD>\n"
    "Read when: doing the work\n"
    "\n"
    "The cycle, in plain words.\n"
    "\n"
    "## Decided\n"
    "\n"
    "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
    "made it. Delete this section if the doc rests on no dated "
    "owner decision.>\n"
)

TRUTH_RULING = "- 2026-12-09 — The cycle is survey, then build, then prove. Decided by the owner.\n"


class LoadGraphStatusTruthTests(unittest.TestCase):
    """Issue #181: status truthfulness — a doc declared with the
    vocabulary's not-started word (an index row, or a protocol
    doc's own Status line) whose body carries a filled-in Decided
    record (a dated, placeholder-free ruling) is a contradiction
    load-graph fails. The starter's unfilled template, a doc
    merely discussing options, and trees with no declared
    not-started word are never flagged."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", TRUTH_ROUTES)
        write(self.root, "design/README.md", TRUTH_DESIGN_INDEX)
        write(self.root, "design/combat.md", "# Combat\n\nStatus: current plan\n\nThe settled design.\n")

    def _fails(self, found) -> list[str]:
        return [line for line in found.lines if line.startswith("FAIL")]

    def _truth_fails(self, found) -> list[str]:
        return [line for line in self._fails(found) if "status truthfulness" in line]

    def test_starter_placeholder_does_not_flag(self):
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(self.root, "protocol/work-cycle.md", TRUTH_PROTOCOL_PLACEHOLDER)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_protocol_status_line_open_over_ruling_fails(self):
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            TRUTH_PROTOCOL_PLACEHOLDER.replace(
                "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
                "made it. Delete this section if the doc rests on no dated "
                "owner decision.>\n",
                TRUTH_RULING,
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["untruthful"], 1)
        line = self._truth_fails(found)[0]
        self.assertIn("protocol/work-cycle.md", line)
        self.assertIn("open", line)
        self.assertIn("2026-12-09", line)

    def test_protocol_index_row_alone_flags(self):
        # The Status line says settled; the index row still says
        # open. Either declaration standing over a ruling is the
        # contradiction — the row is a declaration too.
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            TRUTH_PROTOCOL_PLACEHOLDER.replace(
                "Status: open", "Status: settled"
            ).replace(
                "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
                "made it. Delete this section if the doc rests on no dated "
                "owner decision.>\n",
                TRUTH_RULING,
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("index row" in line for line in self._truth_fails(found)))

    def test_design_index_row_open_over_ruling_fails(self):
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\nThe design.\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous, not turn-based. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["untruthful"], 1)
        self.assertIn("design/combat.md", self._truth_fails(found)[0])

    def test_settled_doc_with_ruling_passes(self):
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| settled |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_in_build_doc_with_ruling_passes(self):
        # Decided, being built: rulings are its honest contents.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| in build |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_open_doc_discussing_options_does_not_flag(self):
        # Options discussed, questions open, no Decided record at
        # all — and an undated, placeholder-free Decided entry is
        # not the template's filled-in shape either.
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Open questions\n\n"
            "- Simultaneous or turn-based? The owner has not ruled.\n"
            "- We could also consider phased initiative.\n\n"
            "## Decided\n\n"
            "- Nothing yet — the owner is still weighing the options above.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_open_doc_with_empty_decided_section_does_not_flag(self):
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\nA stub naming the questions.\n\n## Decided\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_dated_but_placeholder_entry_does_not_flag(self):
        # A real date beside a still-bracketed decision is the
        # template half-filled, not a ruling: the bracket is the
        # placeholder signal and the bar is deliberately high.
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — <the melee ruling, to be written up>\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_index_declares_nothing(self):
        # No indexes at all: no vocabulary, no judgement — the
        # same tree that fails above passes silently here.
        (self.root / "design/README.md").unlink()
        write(
            self.root,
            "design/routes.yaml",
            TRUTH_ROUTES.replace("indexes:\n  design: design/README.md\n", ""),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: open\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_vocabulary_without_not_started_word_judges_nothing(self):
        # The tree's declared vocabulary contains no not-started
        # word at all, so nothing is judged — the check never
        # invents a default vocabulary. (The row carries `in build`,
        # a declared word: under the vocabulary check (issue #178)
        # a row naming an undeclared word — `open` here, once the
        # key stops declaring it — is a failure of its own, so the
        # undeclared-`open` shape cannot stand as this test's tree.)
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace(
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built), `open` (questions still the owner's to answer).",
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built).",
            ).replace("| open |", "| in build |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_tree_chosen_not_started_word_is_honoured(self):
        # The vocabulary is the tree's own: a tree whose key calls
        # its earliest state `not started` (the demo era's word)
        # is judged by that word, in its index row and Status line.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace(
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built), `open` (questions still the owner's to answer).",
                "`settled` (decided and in force), `not started`\n"
                "(queued — a stub naming the questions).",
            ).replace("| open |", "| not started |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not started", self._truth_fails(found)[0])

    def test_design_status_line_is_kind_not_lifecycle(self):
        # A design doc's Status line carries its KIND (docs/doc.md:
        # the axes stay separate). `record` is a kind word, never a
        # lifecycle judgement — and a design doc is judged only by
        # its index row, which here says settled.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| settled |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: record\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)


class ContractsTests(unittest.TestCase):
    def test_the_real_registry_passes(self):
        found = contracts_check(load_registry())
        self.assertEqual(found.status, "PASS", found.lines)

    def test_unresolvable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler does not exist.",
                handler="wdbtools.nope:nope",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("does not import" in line for line in found.lines))

    def test_non_callable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler is data, not a function.",
                handler="gameright.core.contract:STATUSES",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("not callable" in line for line in found.lines))

    def test_missing_help_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="",
                handler="gameright.core.definitions:about",
                args=(Arg("verbose", kind="flag"),),
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("missing help" in line for line in found.lines))


class CatalogsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = load_registry()
        generate.write_all(self.root, self.registry)

    def test_current_surfaces_and_good_refs_pass(self):
        write(self.root, "README.md", "Run `gameright look route` for a card.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["refs"], 1)

    def test_stale_generated_surface_is_a_regeneration_note(self):
        # Issue #732: the surfaces are derived content, so a
        # stale one earns the regeneration note — the landing
        # regeneration's office — and the check still passes;
        # only authored defects (a dead reference) fail it.
        catalog = self.root / "generated" / "catalog.md"
        catalog.write_text(catalog.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], 1)
        self.assertEqual(found.fields["problems"], 0)
        self.assertTrue(
            any(
                "catalog.md is stale" in line
                and "no regeneration is owed in this change" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("FAIL") for line in found.lines),
            found.lines,
        )

    @requires_full_surface
    def test_dead_command_reference_fails(self):
        write(self.root, "guide.md", "Then run `gameright look nosuch` to see it.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("nosuch" in line for line in found.lines))

    @requires_full_surface
    def test_previously_unchecked_groups_are_checked(self):
        # The reference pattern's group set comes from the registry:
        # media / lint / img references count — and can fail — like
        # any other group's. (The hardcoded list this replaces never
        # saw them.)
        write(
            self.root,
            "guide.md",
            "Cut with `gameright media clip`, tidy with `gameright lint "
            "blanks`, inspect with `gameright img info`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["refs"], 3)
        write(self.root, "guide2.md", "Then run `gameright media nosuch`.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("nosuch" in line for line in found.lines))

    @requires_full_surface
    def test_retired_command_in_release_history_passes(self):
        # Round-13 audit F2: CHANGELOG.md's assembled release
        # sections are history, not current state — a command named
        # there because its retirement was recorded must not fail
        # the check (GameRight's own tree failed on exactly this).
        write(
            self.root,
            "CHANGELOG.md",
            "# Changelog\n\n"
            "## [0.1.1] - 2026-12-01\n\n"
            "- Retired `gameright ship hash`; use `gameright prove contracts`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)

    @requires_full_surface
    def test_retired_command_in_a_live_doc_still_fails(self):
        # The F2 fix keeps its teeth: the same dead reference in a
        # current doc is genuinely stale and still fails.
        write(self.root, "guide.md", "Run `gameright ship hash` first.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ship hash" in line for line in found.lines))

    @requires_full_surface
    def test_retired_command_in_an_unreleased_entry_still_fails(self):
        # Unreleased changelog entries are current material being
        # written now, so they are scanned in full like live docs.
        write(
            self.root,
            "changelog/unreleased/0.1.2-note.md",
            "bump: patch\nship: no\n\nMentions `gameright ship hash`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ship hash" in line for line in found.lines))

    def test_tree_without_generated_dir_passes_with_a_note(self):
        bare = self.root / "bare"
        bare.mkdir()
        write(bare, "README.md", "No commands mentioned here.\n")
        found = catalogs_check(bare, self.registry)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("does not apply" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(catalogs_check(self.root / "gone", self.registry).status, "INFO")

    def test_absent_jobs_index_fails_once(self):
        (self.root / "generated" / generate.JOBS_FILE).unlink()
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL", found.lines)
        absent = [
            line for line in found.lines if "jobs index is absent" in line
        ]
        self.assertEqual(len(absent), 1, found.lines)
        self.assertFalse(
            any("carries no row" in line for line in found.lines),
            found.lines,
        )

    def test_row_naming_no_command_fails(self):
        path = self.root / "generated" / generate.JOBS_FILE
        path.write_text(
            path.read_text(encoding="utf-8")
            + "| `gameright look nosuch` | Nothing. | look |\n",
            encoding="utf-8",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names no command: gameright look nosuch" in line
                for line in found.lines),
            found.lines,
        )

    def test_command_with_no_index_row_fails(self):
        path = self.root / "generated" / generate.JOBS_FILE
        kept = "\n".join(
            line for line in path.read_text(encoding="utf-8").splitlines()
            if "gameright setup about" not in line
        ) + "\n"
        path.write_text(kept, encoding="utf-8")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("no row for gameright setup about" in line
                for line in found.lines),
            found.lines,
        )

    def test_stale_job_prose_stays_a_note(self):
        path = self.root / "generated" / generate.JOBS_FILE
        path.write_text(
            path.read_text(encoding="utf-8") + "\n<!-- edited -->\n",
            encoding="utf-8",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["stale"], 1)
        self.assertEqual(found.fields["problems"], 0)

    @requires_full_surface
    def test_gameright_own_tree_passes_catalogs(self):
        # Round-13 audit F2's acceptance shape: the check run on
        # GameRight's own tree — whose CHANGELOG.md records retired
        # commands in its release history — passes.
        repo = Path(__file__).resolve().parents[3]
        if not (repo / "CHANGELOG.md").is_file():
            self.skipTest("not running inside the GameRight tree")
        found = catalogs_check(repo, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)


SELFTEST_OK = (
    "import sys\n"
    "\n"
    "if '--selftest' in sys.argv:\n"
    "    print('RESULT PASS')\n"
    "    raise SystemExit(0)\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    pass\n"
)

SELFTEST_BAD = SELFTEST_OK.replace("RESULT PASS", "RESULT FAIL").replace(
    "SystemExit(0)", "SystemExit(1)"
)

SELFTEST_MISSING_MODULE = (
    "import argparse\n"
    "import no_such_module_wdb\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    parser = argparse.ArgumentParser()\n"
    "    parser.add_argument('--selftest', action='store_true')\n"
    "    parser.parse_args()\n"
)


class SelftestsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))

    def test_passing_unittest_suite_and_script(self):
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        write(self.root, "tools/selfy.py", SELFTEST_OK)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["run"], 2)
        self.assertEqual(found.fields["passed"], 2)

    def test_failing_unittest_suite_fails(self):
        write(self.root, "tests/test_bad.py",
              "import unittest\n\n\nclass Bad(unittest.TestCase):\n"
              "    def test_bad(self):\n        self.assertTrue(False)\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_failing_script_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_BAD)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")

    def test_missing_module_is_a_skip_not_a_fail(self):
        write(self.root, "tools/selfy.py", SELFTEST_MISSING_MODULE)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)

    def test_a_script_that_dirties_the_tree_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_OK.replace(
            "print('RESULT PASS')",
            "open('sweep-leftover.txt', 'w').write('x')\n    print('RESULT PASS')",
        ))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("changed the working tree" in line for line in found.lines))

    def test_no_selftests_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["run"], 0)

    def test_negative_timeout_refused(self):
        # Round-14 audit F1 sweep: --timeout -1 expired instantly
        # and the suite was reported as timed out — a timeout that
        # never happened. It refuses plainly now; the passing-suite
        # tests above are the control.
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        found = selftests_run(self.root, timeout=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")
        self.assertIn("--timeout must be 0 or more", found.lines[0])

    def test_git_tree_run_reports_the_guard_ran(self):
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["tree_guard"], "git")
        self.assertFalse(any("did not run" in line for line in found.lines))

    def test_non_git_tree_says_the_guard_did_not_run(self):
        # The same file-writing sweep that FAILs in a git tree (the
        # guard reads git status) passes outside one — the result
        # must carry that caveat instead of an unmarked PASS.
        plain_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(plain_tmp.cleanup)
        plain = Path(plain_tmp.name) / "plain"
        write(plain, "tests/test_dirty.py",
              "import pathlib, unittest\n\n\nclass T(unittest.TestCase):\n"
              "    def test_writes(self):\n"
              "        pathlib.Path('tests/dirty.txt').write_text('x')\n")
        found = selftests_run(plain, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["tree_guard"], "none")
        self.assertTrue(
            any("dirty-tree guard did not run" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue((plain / "tests" / "dirty.txt").is_file())

    def test_prose_mentions_are_not_discovered(self):
        # A module that merely talks about --selftest and __main__ in its
        # docs (the way prove.py itself does) is not a selftest script.
        write(self.root, "tools/mention.py",
              '"""Talks about the --selftest flag and __main__ blocks."""\n'
              "VALUE = 1\n")
        self.assertEqual(discover_selftests(self.root), [])

    def test_nested_tests_dirs_are_not_discovered(self):
        # A test file under a NESTED tests/ folder (packages/<pkg>/tests/)
        # whose fixtures merely embed --selftest text is a unittest file,
        # not a standalone script: discovery excludes any tests path
        # component, not just a leading tests/ prefix.
        write(self.root, "packages/pkg/tests/test_fixture.py", SELFTEST_OK)
        write(self.root, "deep/tests/helper.py", SELFTEST_OK)
        self.assertEqual(discover_selftests(self.root), [])
        # Control: the same content outside any tests/ folder IS found.
        write(self.root, "tools/selfy.py", SELFTEST_OK)
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/selfy.py"])

    def test_dispatchers_are_not_discovered(self):
        # An entry dispatcher names its subcommands' --selftest in its
        # COMMANDS table; the flag lives in the modules it dispatches to.
        write(self.root, "tools/entry.py",
              'COMMANDS = [("sub", "mod", "does things; --selftest")]\n'
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        self.assertEqual(discover_selftests(self.root), [])

    def test_declared_script_is_discovered_without_inferred_shapes(self):
        # Issue #308: a script declares itself with the declaration
        # comment and is discovered on the declaration alone — this
        # one's flag shape (sys.argv.count) and missing __main__
        # block are shapes the inference does not read.
        write(self.root, "tools/selfy.py",
              "# gameright: selftest\n"
              "import sys\n"
              "\n"
              "if sys.argv.count('--selftest'):\n"
              "    print('RESULT PASS')\n")
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/selfy.py"])
        run = selftests_run(self.root, timeout=60)
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(run.fields["passed"], 1)

    def test_declaration_overrules_the_dispatcher_exclusion(self):
        # A dispatcher-shaped file that declares ITSELF a selftest
        # is discovered: the declaration is the author's statement
        # about this file, not an inferred shape.
        write(self.root, "tools/entry.py",
              "# gameright: selftest\n"
              'COMMANDS = [("sub", "mod", "does things")]\n'
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/entry.py"])

    def test_result_fail_at_exit_zero_fails(self):
        # The declared verdict rules: a script that declares RESULT
        # FAIL and exits 0 is a failure — the old classifier read
        # the clean exit and reported PASS.
        write(self.root, "tools/selfy.py",
              SELFTEST_OK.replace("RESULT PASS", "RESULT FAIL"))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_malformed_output_is_refused_in_plain_words(self):
        # Issue #308's pinned refusal: a script whose output carries
        # no RESULT verdict and no traceback cannot be classified —
        # the row fails in plain words instead of the old guessed
        # detail (the output's last line, presented as the reason).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    print('banana')\n"
              "    print('more banana')\n"
              "    raise SystemExit(3)\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)
        self.assertTrue(
            any("cannot classify its output" in line for line in found.lines),
            found.lines,
        )

    def test_unknown_result_word_is_refused_in_plain_words(self):
        # A RESULT line naming no known verdict is malformed output
        # too — refused, not read as a pass on its clean exit.
        write(self.root, "tools/selfy.py",
              SELFTEST_OK.replace("RESULT PASS", "RESULT MAYBE"))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("cannot classify its output" in line for line in found.lines),
            found.lines,
        )

    def test_module_shaped_text_does_not_mask_a_failure(self):
        # Output merely quoting a ModuleNotFoundError line (no
        # traceback — the suite printed it as text) is not a skip:
        # the old substring scan read it as one and masked the
        # failure. The interpreter's own exception line still skips
        # (test_missing_module_is_a_skip_not_a_fail is the control).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    print(\"ModuleNotFoundError: No module named 'x' \"\n"
              "          'was expected here')\n"
              "    raise SystemExit(1)\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["skipped"], 0)

    def test_missing_file_crash_is_a_fail_not_a_skip(self):
        # A crash on a missing file — even one whose path names a
        # known executable — is a failure with the exception named:
        # the classifier no longer guesses that a missing file was
        # an optional executable. A suite that may skip declares it
        # (the next test is that half).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    open('/nonexistent/godot-bin')\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["skipped"], 0)
        self.assertTrue(
            any("FileNotFoundError" in line for line in found.lines),
            found.lines,
        )

    def test_declared_skip_for_a_missing_executable_is_a_skip(self):
        # The declarative route for the missing-executable case:
        # the suite checks for its executable itself and declares
        # RESULT SKIP when it is absent.
        write(self.root, "tools/selfy.py",
              "import shutil\n"
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    if shutil.which('godot-missing-x') is None:\n"
              "        print('RESULT SKIP godot-missing-x is not installed')\n"
              "    else:\n"
              "        print('RESULT PASS')\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)


class ProveDiffTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")

    def test_negative_timeout_refused(self):
        # Round-14 audit F1 sweep: the umbrella's --timeout gets the
        # same refusal as selftests' — a negative timeout would have
        # every selected check report a timeout that never happened.
        found = prove_diff(self.root, timeout=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")

    def test_gd_change_degrades_script_cap_without_the_godot_toolset(self):
        # script-cap lives on the Godot side of the split; with
        # gameright-godot absent (simulated by blocking its modules —
        # since step 5 it is installed alongside in the full test
        # environment) the umbrella selects it, cannot reach it, and
        # says so in plain words instead of crashing or silently
        # passing.
        block_godot_toolset(self)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        # The verdict is PASS, not the INFO of the pre-#546
        # selection: the change also selects diff-drift and
        # diff-claim, which run and pass on it. The degrade
        # itself is unchanged — script-cap reports INFO in
        # plain words, as the lines below pin.
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check script-cap: INFO" in line for line in found.lines))
        self.assertTrue(
            any("needs the Godot toolset (gameright-godot)" in line for line in found.lines)
        )

    def test_gd_change_runs_script_cap_when_the_godot_toolset_is_present(self):
        def fake_script_cap(root, *, limit=10_000):
            return Found(
                lines=["script-cap: stubbed", "DUPE\ta.gd\tscripts/a.gd | scripts/deep/A.gd"],
                status="FAIL",
                fields={"dupes": 1},
            )

        stub_godot_toolset(self, script_cap=fake_script_cap)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check script-cap: FAIL" in line for line in found.lines))

    def test_gates_flag_degrades_gd_load_without_the_godot_toolset(self):
        block_godot_toolset(self)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60, gates=True)
        # PASS for the same reason as the script-cap degrade
        # above: diff-drift and diff-claim also run on the
        # change and pass; gd-load's own degrade is the INFO
        # line pinned below.
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check gd-load: INFO" in line for line in found.lines))
        self.assertTrue(
            any("needs the Godot toolset (gameright-godot)" in line for line in found.lines)
        )

    def test_gates_flag_runs_gd_load_when_the_godot_toolset_is_present(self):
        def fake_script_cap(root, *, limit=10_000):
            return Found(lines=["script-cap: stubbed"], status="PASS", fields={})

        def fake_gd_load(root, *, base=None, timeout=120):
            return Found(lines=["gd-load: stubbed"], status="PASS", fields={})

        stub_godot_toolset(self, script_cap=fake_script_cap, gd_load=fake_gd_load)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60, gates=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check gd-load: PASS" in line for line in found.lines))

    def test_doc_change_selects_load_graph_and_passes(self):
        write(self.root, "design/combat.md", "# Combat\n\nMore design.\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check load-graph: PASS" in line for line in found.lines))

    def test_range_form_proves_committed_changes(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "orphan")
        found = prove_diff(self.root, range_spec="HEAD~1...HEAD", timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check load-graph: FAIL" in line for line in found.lines))

    def test_no_changes_is_info(self):
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checks"], 0)

    def test_bad_range_is_info(self):
        found = prove_diff(self.root, range_spec="nope...nah", timeout=60)
        self.assertEqual(found.status, "INFO")

    def test_non_git_tree_is_info(self):
        plain = self.root / "plain"
        plain.mkdir()
        self.assertEqual(prove_diff(plain).status, "INFO")


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_contracts_dispatches(self):
        code, lines = self.run_cli(["prove", "contracts"])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))


class CatalogsRootRefusalTests(unittest.TestCase):
    """prove catalogs with no --root outside any project tree
    refuses (issue #137): the old default resolved a pip install's
    site-packages as the root, and the check PASSed vacuously over
    the empty universe it found there — 0 refs, 0 stale. A check
    that cannot find its tree must never report PASS."""

    def test_catalogs_refuses_outside_any_tree(self):
        ctx = types.SimpleNamespace(
            args=types.SimpleNamespace(root=None),
            registry=None,
            out=None,
        )
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(RootRefusal):
                    catalogs(ctx)
            finally:
                os.chdir(cwd)


class ProveRulesetTests(unittest.TestCase):
    """The umbrella under a tree's own prove ruleset (issue #277):
    design/prove_rules.yaml as per-repo data — selection overrides,
    failure classes, plain-words refusals — over the default ruleset
    a tree without the file has always run."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))
        write(self.root, "design/routes.yaml", "code_roots: [scripts]\n")
        write(self.root, "scripts/base.py", "x = 1\n")
        write(
            self.root,
            "README.md",
            "# Tree\n\nDocs invoke `gameright prove catalogs` here.\n",
        )
        write(self.root, "generated/catalog.md", "placeholder\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        # The change set: a .py edit (file-cap, selftests, and the
        # tools-shaped pair) and a doc edit naming a command that
        # does not exist (catalogs FAILs on the reference).
        write(self.root, "scripts/base.py", "x = 2\n")
        write(
            self.root,
            "README.md",
            "# Tree\n\nDocs invoke `gameright prove nosuchcheck` here.\n",
        )

    def _rules(self, text: str) -> None:
        write(self.root, PROVE_RULES_FILE, text)

    def test_no_ruleset_is_the_default_verdict(self):
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("check catalogs: FAIL", found.lines)
        self.assertFalse(
            any("(drift" in line or "(claim" in line or "(stale" in line
                for line in found.lines),
            found.lines,
        )
        self.assertNotIn("ruleset", found.fields)
        self.assertTrue(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )

    def test_ruleset_disables_a_check(self):
        self._rules("checks:\n  selftests:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )
        # 9, not the 5 of the pre-#546 selection: the change set
        # also selects the three diff-semantic checks and, since
        # #843, floor-check on the .py trigger — none of which
        # the one override touches.
        self.assertEqual(found.fields["checks"], 9)
        self.assertEqual(found.fields["ruleset"], PROVE_RULES_FILE)
        # The rest of the selection is untouched by the one override.
        self.assertIn("check catalogs: FAIL (drift)", found.lines)

    def test_ruleset_reclasses_a_failure(self):
        self._rules("checks:\n  catalogs:\n    classes: [claim]\n")
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check catalogs: FAIL (claim)", found.lines)
        self.assertEqual(found.fields["failed_classes"], ["claim"])
        self.assertTrue(
            any(line.startswith("ruleset: ") for line in found.lines),
            found.lines,
        )

    def test_when_patterns_replace_the_trigger(self):
        self._rules('checks:\n  selftests:\n    when: ["*.toml"]\n')
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )
        write(self.root, "data.toml", "x = 1\n")
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )

    def test_gd_load_stays_behind_the_gates_flag(self):
        # A ruleset can widen gd-load's path trigger, but --gates is
        # the operator's switch for a runtime gate: patterns alone
        # never switch it on.
        self._rules('checks:\n  gd-load:\n    when: ["*"]\n')
        write(self.root, "scripts/base.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check gd-load:") for line in found.lines),
            found.lines,
        )

    def test_no_matching_trigger_explains_the_ruleset_drove_it(self):
        text = "checks:\n" + "".join(
            f"  {name}:\n    enabled: false\n" for name in PROVE_CHECK_NAMES
        )
        self._rules(text)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.fields["checks"], 0)
        self.assertEqual(found.fields["ruleset"], PROVE_RULES_FILE)
        self.assertTrue(
            any("drove the selection" in line for line in found.lines),
            found.lines,
        )

    def test_ruleset_merges_over_the_defaults(self):
        self._rules("checks:\n  docs-size:\n    limit: 100\n")
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        self.assertEqual(rules["docs-size"]["limit"], 100)
        self.assertEqual(rules["catalogs"]["classes"], ("drift",))
        self.assertEqual(rules["load-graph"]["classes"], ("claim", "drift"))
        self.assertTrue(rules["selftests"]["enabled"])
        self.assertIsNone(rules["selftests"]["when"])

    def test_absent_ruleset_reads_as_none(self):
        rules, problem = prove_ruleset(self.root)
        self.assertIsNone(rules)
        self.assertEqual(problem, "")

    def test_tiers_parse_in_declaration_order_beside_the_limit(self):
        # Issue #279: docs-size's tiers live in the ruleset beside
        # its limit — the limit stays the default tier's budget,
        # and the tiers land as (name, limit, patterns) in the
        # order the tree declared them (first match wins, so the
        # order is part of the meaning).
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    limit: 7000\n"
            "    tiers:\n"
            "      manual:\n"
            "        limit: 20000\n"
            '        when: ["docs/manual.md"]\n'
            "      guide:\n"
            "        limit: 12000\n"
            '        when: ["docs/*.md"]\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(rules["docs-size"]["limit"], 7000)
        self.assertEqual(
            rules["docs-size"]["tiers"],
            (
                ("manual", 20000, ("docs/manual.md",)),
                ("guide", 12000, ("docs/*.md",)),
            ),
        )
        # A check with no tiers keeps the empty default.
        self.assertEqual(rules["catalogs"]["tiers"], ())

    def test_tiered_docs_size_fails_the_umbrella(self):
        # The umbrella runs docs-size under the tree's tiers: the
        # changed README is judged under its door tier, and the
        # budget failure is the umbrella's failure too.
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("check docs-size: FAIL", found.lines)
        self.assertTrue(
            any("(tier door, budget 10)" in line for line in found.lines),
            found.lines,
        )

    def test_tiered_docs_size_within_budget_passes_the_umbrella(self):
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 100000\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check docs-size: PASS", found.lines)

    def test_baseline_base_declared_per_baseline_check(self):
        # Issue #828: the declaration surface — a per-check
        # baseline-base ref beside limit/tiers, on exactly the
        # checks that take the flag.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    baseline-base: "origin/main"\n'
            "  docs-size:\n"
            '    baseline-base: "origin/main"\n'
            "  script-cap:\n"
            '    baseline-base: "HEAD~1"\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["baseline_base"], "origin/main")
        self.assertEqual(rules["docs-size"]["baseline_base"], "origin/main")
        self.assertEqual(rules["script-cap"]["baseline_base"], "HEAD~1")
        self.assertIsNone(rules["contracts"]["baseline_base"])

    def test_baseline_base_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    baseline-base: \"origin/main\"\n",
                "only docs-size, file-cap and script-cap take --baseline-base",
            ),
            (
                "checks:\n  file-cap:\n    baseline-base: \"two refs\"\n",
                "write one git ref",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_change_base_declared_per_baseline_check(self):
        # Issue #873: the change judgement's declaration
        # surface — a per-check change-base ref on exactly
        # the checks that take the flag, read beside
        # baseline-base's.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    change-base: "origin/main"\n'
            "  docs-size:\n"
            '    change-base: "origin/main"\n'
            "  script-cap:\n"
            '    change-base: "HEAD~1"\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["change_base"], "origin/main")
        self.assertEqual(rules["docs-size"]["change_base"], "origin/main")
        self.assertEqual(rules["script-cap"]["change_base"], "HEAD~1")
        self.assertIsNone(rules["contracts"]["change_base"])

    def test_change_base_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    change-base: \"origin/main\"\n",
                "only docs-size, file-cap and script-cap take --change-base",
            ),
            (
                "checks:\n  file-cap:\n    change-base: \"two refs\"\n",
                "write one git ref",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_gate_declared_per_size_check(self):
        # Issue #1751: the gate state — a per-check `gate`
        # on exactly the size checks, standing at "on"
        # unless a size check declares it off.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            "    gate: off\n"
            "  docs-size:\n"
            "    gate: off\n"
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["gate"], "off")
        self.assertEqual(rules["docs-size"]["gate"], "off")
        self.assertEqual(rules["script-cap"]["gate"], "on")
        self.assertEqual(rules["contracts"]["gate"], "on")

    def test_gate_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    gate: off\n",
                "only docs-size, file-cap and script-cap carry a gate",
            ),
            (
                "checks:\n  file-cap:\n    gate: maybe\n",
                "write on or off",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_gate_off_reads_the_declaration(self):
        self.assertFalse(gate_off(self.root, "file-cap"))
        self._rules("checks:\n  file-cap:\n    gate: off\n")
        self.assertTrue(gate_off(self.root, "file-cap"))
        self.assertFalse(gate_off(self.root, "docs-size"))

    def test_measured_not_blocking_wraps_a_measured_failure(self):
        found = Found(
            lines=["OVER\tsrc/big.py\t200 over the cap"],
            status="FAIL",
            fields={"checked": 3},
        )
        wrapped = measured_not_blocking(found, "file-cap")
        self.assertEqual(wrapped.status, "PASS")
        self.assertEqual(wrapped.fields["gate"], "off")
        self.assertEqual(wrapped.fields["measured_status"], "FAIL")
        self.assertEqual(wrapped.fields["checked"], 3)
        self.assertEqual(wrapped.lines[0], found.lines[0])
        self.assertIn("measured, not blocking", wrapped.lines[-1])
        self.assertIn("off by configuration", wrapped.lines[-1])

    def test_measured_not_blocking_stands_a_refusal_down(self):
        # A refusal is the instrument never judging: the
        # gate stands down size verdicts, not the
        # instrument, so an errored found stays a FAIL.
        found = Found(
            lines=["nothing was judged"],
            status="FAIL",
            fields={"error": "change-base-without-tiers"},
        )
        self.assertIs(measured_not_blocking(found, "docs-size"), found)
        passing = Found(lines=["fine"], status="PASS", fields={})
        self.assertIs(measured_not_blocking(passing, "docs-size"), passing)

    def test_gate_off_umbrella_carries_the_failure_apart(self):
        # Issue #1751 under the umbrella: docs-size fails
        # its door tier, its gate stands down by
        # configuration, and the run's verdict carries the
        # failure apart — measured, not blocking — while
        # the one standing failure (catalogs, its gate on)
        # still fails the run and keeps its class.
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    gate: off\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn(
            "check docs-size: FAIL (gate off by configuration"
            " — measured, not blocking)",
            found.lines,
        )
        self.assertEqual(found.fields["gate_off"], "docs-size")
        self.assertEqual(found.fields["failed"], 1)
        self.assertIn("check catalogs: FAIL (drift)", found.lines)
        self.assertTrue(
            any(
                line.startswith("gate off by configuration: docs-size")
                for line in found.lines
            ),
            found.lines,
        )

    def test_gate_off_umbrella_green_when_nothing_standing_fails(self):
        # The same tree with the one standing failure
        # disabled: the gate-off failure alone leaves the
        # run green, its measurement printed in full.
        self._rules(
            "checks:\n"
            "  catalogs:\n"
            "    enabled: false\n"
            "  docs-size:\n"
            "    gate: off\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)
        self.assertEqual(found.fields["gate_off"], "docs-size")
        self.assertTrue(
            any("(tier door, budget 10)" in line for line in found.lines),
            found.lines,
        )

    def test_umbrella_carries_declared_baseline_base(self):
        # The declared ref reaches the selected check: this
        # tree stands no file-cap baseline, so a baseline-base
        # judgement fails in the check's own words (the ref
        # resolves to nothing) — the umbrella carried the
        # flag, it did not drop it.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    baseline-base: "no-such-ref"\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check file-cap: FAIL", found.lines)
        self.assertTrue(
            any("baseline base" in line for line in found.lines), found.lines
        )

    def test_malformed_rulesets_refuse_in_plain_words(self):
        cases = {
            "unknown check": (
                "checks:\n  scritp-cap:\n    enabled: false\n",
                "not a prove check",
            ),
            "unknown class": (
                "checks:\n  catalogs:\n    classes: [bogus]\n",
                "not one of the classes",
            ),
            "unknown setting": (
                "checks:\n  catalogs:\n    bogus: true\n",
                "not a prove-rules setting",
            ),
            "limit on a check without one": (
                "checks:\n  file-cap:\n    limit: 5\n",
                "docs-size is the only check with a limit",
            ),
            "limit not a number": (
                "checks:\n  docs-size:\n    limit: many\n",
                "whole number of bytes",
            ),
            "tiers on a check without them": (
                "checks:\n  file-cap:\n    tiers:\n      door:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n",
                "docs-size is the only check with tiered budgets",
            ),
            "tiers not a mapping": (
                "checks:\n  docs-size:\n    tiers: [door]\n",
                "no tiers key at all",
            ),
            "tier not a mapping": (
                "checks:\n  docs-size:\n    tiers:\n      door: 4000\n",
                "not a mapping of settings",
            ),
            "tier unknown setting": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n"
                "        bogus: 1\n",
                "not a tier setting",
            ),
            "tier without a limit": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        when: [\"*.md\"]\n",
                "sets no limit",
            ),
            "tier limit not a number": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: many\n        when: [\"*.md\"]\n",
                "whole number of bytes",
            ),
            "tier without patterns": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: 4000\n",
                "claims no docs",
            ),
            "tier named default": (
                "checks:\n  docs-size:\n    tiers:\n      default:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n",
                "that name is taken",
            ),
            "when not a list": (
                'checks:\n  selftests:\n    when: "*.py"\n',
                "list of path patterns",
            ),
            "enabled not a boolean": (
                "checks:\n  selftests:\n    enabled: maybe\n",
                "write true or false",
            ),
            "entry not a mapping": (
                "checks:\n  catalogs: yes\n",
                "not a mapping of settings",
            ),
            "checks not a mapping": (
                "checks: [a, b]\n",
                "not a mapping of check names",
            ),
            "unknown top-level key": (
                "bogus:\n  x: 1\nchecks:\n  catalogs:\n",
                "the only top-level key is 'checks'",
            ),
            "no checks mapping": (
                "other: 1\n",
                "the only top-level key is 'checks'",
            ),
            "unreadable line": (
                "this is not an entry at all\n",
                "not a prove-rules entry",
            ),
        }
        for name, (text, needle) in cases.items():
            with self.subTest(case=name):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(PROVE_RULES_FILE, problem)
                self.assertIn(needle, problem)

    def test_unusable_ruleset_refuses_the_umbrella_run(self):
        self._rules("checks:\n  scritp-cap:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "prove-rules-unusable")
        self.assertEqual(found.fields["checks"], 0)
        self.assertFalse(
            any(line.startswith("check ") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("no checks were run" in line for line in found.lines),
            found.lines,
        )

    def test_this_trees_own_ruleset_validates(self):
        # The dogfood ruleset (issue #277): this repo's own
        # design/prove_rules.yaml parses, validates, and declares
        # the default class mapping it runs under.
        root = Path(__file__).resolve().parents[3]
        self.assertTrue((root / PROVE_RULES_FILE).is_file())
        rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        self.assertEqual(rules["catalogs"]["classes"], ("drift",))
        self.assertEqual(rules["load-graph"]["classes"], ("claim", "drift"))
        self.assertEqual(rules["docs-size"]["limit"], 8000)
        # The dogfood tiers (issue #279): this repo budgets its
        # docs by kind, in first-match order.
        self.assertEqual(
            [name for name, _limit, _when in rules["docs-size"]["tiers"]],
            ["record", "manual", "door", "guide"],
        )

    def test_starter_ruleset_declares_exactly_the_defaults(self):
        # Issue #274: the starter lays design/prove_rules.yaml
        # down with the default selection written out in full.
        # That text lives in gameright-core's starter; this
        # package owns the defaults it claims to declare. The
        # two are held to the same selection here: a default
        # that moves on either side fails this test until the
        # other side moves with it.
        from gameright.core.starter import _prove_rules_text

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, PROVE_RULES_FILE, _prove_rules_text())
            rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        for name in PROVE_CHECK_NAMES:
            entry = rules[name]
            default = DEFAULT_PROVE_RULES[name]
            self.assertTrue(entry["enabled"], name)
            self.assertIsNone(entry["when"], name)
            self.assertEqual(
                entry["classes"], tuple(default.get("classes", ())), name
            )
            self.assertEqual(entry["limit"], default.get("limit"), name)
            self.assertEqual(
                entry["tiers"], tuple(default.get("tiers", ())), name
            )


if __name__ == "__main__":
    unittest.main()
