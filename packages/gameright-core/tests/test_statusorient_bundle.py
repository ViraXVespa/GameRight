from statusorientkit import *  # noqa: F401,F403
import unittest
from gameright.core.statusorient import build_bundle, bundle_lines
from statusorientkit import CHANGELOG, NOW, RULINGS, entry, full_files, make_tree


class BundleTests(unittest.TestCase):
    def test_the_full_tree_serves_every_section(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["state"], "served")
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "read")
        self.assertEqual(changelog["current"], "0.3.2")
        self.assertEqual(changelog["current_source"], "CHANGELOG.md")
        self.assertEqual(changelog["mode"], "pooled")
        self.assertEqual(changelog["pending_count"], 2)
        self.assertEqual(changelog["derived"], "0.3.3")
        landing = bundle["landing"]
        self.assertEqual(landing["state"], "read")
        self.assertEqual(
            [(c["name"], c["run"]) for c in landing["checks"]],
            [
                ("changelog", "gameright doc changelog check"),
                ("caps", "gameright prove file-cap"),
            ],
        )
        prove = bundle["prove"]
        self.assertEqual(prove["state"], "read")
        checks = {c["name"]: c for c in prove["ruleset"]["checks"]}
        self.assertEqual(
            list(checks), ["docs-size", "file-cap", "catalogs", "gd-load"]
        )
        self.assertTrue(checks["file-cap"]["enabled"])
        self.assertFalse(checks["gd-load"]["enabled"])
        self.assertEqual(checks["catalogs"]["classes"], ["drift", "stale"])
        self.assertEqual(prove["ruleset"]["docs_size"]["limit"], 8000)
        self.assertEqual(prove["baselines"]["file_cap"]["banked"], 1)
        self.assertEqual(prove["baselines"]["file_cap"]["cap_bytes"], 10000)
        self.assertEqual(prove["baselines"]["docs_size"]["banked"], 2)
        self.assertEqual(prove["cases"]["count"], 2)

    def test_the_lines_name_the_next_entry_and_the_sources(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        text = "\n".join(bundle_lines(build_bundle(root, moment=NOW)))
        self.assertIn("the current line is 0.3.2", text)
        self.assertIn("name the next entry 0.3.3-<slug>.md", text)
        self.assertIn("scope: no base ref stands for this tree", text)
        self.assertIn("design/prove_rules.yaml", text)
        self.assertIn("design/file-cap-baseline.json", text)
        self.assertIn("provenance: every fact above was derived fresh", text)

    def test_sequential_mode_derives_the_chain_end(self):
        files = {"CHANGELOG.md": CHANGELOG}
        files.update(
            dict([entry("0.3.3", "alpha"), entry("0.3.4", "beta")])
        )
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["mode"], "sequential")
        self.assertEqual(changelog["chain_head"], "0.3.4")
        self.assertEqual(changelog["derived"], "0.3.4")
        self.assertEqual(bundle["state"], "served")

    def test_an_empty_pooled_pool_derives_no_label(self):
        tmp, root = make_tree(
            {"CHANGELOG.md": CHANGELOG, "changelog/mode": "mode: pooled\n"}
        )
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertIsNone(bundle["changelog"]["derived"])
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("the pool is empty, so no next label is derived", text)

    def test_no_landing_declaration_is_a_named_absence(self):
        files = full_files()
        del files["design/landing.yaml"]
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["landing"]["state"], "undeclared")
        self.assertEqual(bundle["state"], "served")
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("no landing declaration stands in this tree", text)
        self.assertIn("none is invented", text)

    def test_a_malformed_landing_declaration_is_defective(self):
        files = full_files()
        files["design/landing.yaml"] = (
            "checks:\n  changelog:\n    run: gameright doc changelog check\n"
        )
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["landing"]["state"], "unreadable")
        self.assertTrue(
            any("no fix:" in p for p in bundle["landing"]["problems"])
        )
        self.assertEqual(bundle["state"], "defective")

    def test_an_unparseable_entry_withholds_the_derived_label(self):
        files = full_files()
        files["changelog/unreleased/not-a-version.md"] = (
            "bump: patch\nship: yes\n\nBroken.\n"
        )
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "unreadable")
        self.assertIsNone(changelog["derived"])
        self.assertTrue(changelog["problems"])
        self.assertEqual(bundle["state"], "defective")

    def test_a_malformed_mode_declaration_is_named(self):
        files = full_files()
        files["changelog/mode"] = "mode: sideways\n"
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["changelog"]["state"], "unreadable")
        self.assertTrue(
            any("mode" in p for p in bundle["changelog"]["problems"])
        )

    def test_no_ruleset_names_the_built_in_defaults_home(self):
        files = full_files()
        del files["design/prove_rules.yaml"]
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["prove"]["state"], "default")
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("the built-in default ruleset in gameright-prove", text)

    def test_an_unreadable_baseline_is_a_defect(self):
        files = full_files()
        files["design/file-cap-baseline.json"] = "not json\n"
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["prove"]["state"], "unreadable")
        self.assertEqual(bundle["state"], "defective")

    def test_a_bare_tree_is_empty(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["state"], "empty")
        self.assertEqual(bundle["changelog"]["state"], "undeclared")
        self.assertEqual(bundle["landing"]["state"], "undeclared")


class RulingsBundleTests(unittest.TestCase):
    def test_a_rulings_only_tree_serves(self):
        tmp, root = make_tree({"design/rulings.jsonl": RULINGS})
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["state"], "served")
        rulings = bundle["rulings"]
        self.assertEqual(rulings["state"], "read")
        self.assertEqual(
            [r["id"] for r in rulings["governing"]],
            ["music-is-bitter"],
        )
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("The dungeon music is Bitter.", text)
        self.assertIn("1 proposed ruling(s) govern nothing", text)

    def test_the_point_of_work_scopes_the_section(self):
        tmp, root = make_tree({"design/rulings.jsonl": RULINGS})
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(
            root, moment=NOW, paths=("src/main.py",)
        )
        self.assertEqual(bundle["rulings"]["governing"], [])
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("govern src/main.py", text)

    def test_an_unreadable_record_makes_the_bundle_defective(self):
        tmp, root = make_tree(
            {"design/rulings.jsonl": '{"id": "x"}\n'}
        )
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["state"], "defective")
        self.assertEqual(bundle["rulings"]["state"], "unreadable")

    def test_an_undeclared_record_is_a_named_absence(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        bundle = build_bundle(root, moment=NOW)
        self.assertEqual(bundle["rulings"]["state"], "undeclared")
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("no design/rulings.jsonl stands", text)
