"""The repo-orientation bundle (issue #615): every fact
derived fresh from the tree's declared sources, with
its source named — the version line and changelog
state (mode, pending pool, the derived label the next
entry must carry, withheld over a pool that did not
read clean), the landing declaration's check set
(resolved as the gate resolves it, parsed with the
gate's own parser, never run), the prove rules in
force (the declared ruleset, the standing baselines,
the declared cases' count; no ruleset names the
built-in defaults' home rather than copying them),
the degradation discipline (an undeclared source is a
named absence; a declared source that cannot be read
is a defect and fails the run; a tree declaring none
of the sources is refused — no vacuous pass), the
JSON form, and the MCP posture (a read).

Fixture trees are written into temporary directories;
no test touches a live tree or the network.
"""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusorient
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusorient import build_bundle, bundle_lines

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)

CHANGELOG = "# Changelog\n\n## 0.3.2 — 2026-12-14\n\n- A shipped thing.\n"

LANDING = """checks:
  changelog:
    run: gameright doc changelog check
    fix: Add the entry this change owes.
  caps:
    run: gameright prove file-cap
    fix: Cut the file or bank the growth.
"""

RULESET = """checks:
  docs-size:
    limit: 8000
  file-cap:
  catalogs:
    classes: [drift, stale]
  gd-load:
    enabled: false
"""

CASES = """cases:
  first-case:
    kind: exit
  second-case:
    kind: result
"""


def entry(label: str, slug: str, bump: str = "patch", ship: str = "yes") -> tuple[str, str]:
    return (
        f"changelog/unreleased/{label}-{slug}.md",
        f"bump: {bump}\nship: {ship}\n\nThe {slug} summary.\n",
    )


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_files(root, files)
    return tmp, root


def full_files() -> dict[str, str]:
    files = {
        "CHANGELOG.md": CHANGELOG,
        "changelog/mode": "mode: pooled\n",
        "design/landing.yaml": LANDING,
        "design/prove_rules.yaml": RULESET,
        "design/file-cap-baseline.json": '[{"path": "a.py", "bytes": 12000}]\n',
        "design/docs-baseline.json": (
            '[{"path": "CHANGELOG.md", "bytes": 480000},'
            ' {"path": "docs/x.md", "bytes": 9000}]\n'
        ),
        "design/prove_cases.yaml": CASES,
    }
    files.update(dict([entry("0.3.3", "alpha"), entry("0.3.3", "beta", ship="no")]))
    return files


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


class AnchoredChangelogSectionTests(unittest.TestCase):
    """Issue #783: the bundle's derived label reads the chain
    the way ``next`` and the change check read it — anchored
    to the discovered base ref's pool — so the label it tells
    an arriving agent to name an entry against cannot disagree
    with the denomination ``next`` prints on the same tree.
    A remote with no discoverable base makes the section
    unreadable rather than served from the partial pool."""

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root, "-c", "user.email=test@example.com", "-c",
            "user.name=Test", "commit", "-qm", message,
        )

    def _stale_tree(self, tmp: tempfile.TemporaryDirectory) -> Path:
        """A sequential tree checked out stale: its own pool
        ends at 0.3.0 while the chain at origin/main stands at
        0.17.3 over the 0.17.0 line."""
        root = Path(tmp.name)
        write_files(root, {
            "CHANGELOG.md": "# Changelog\n\n## 0.2.0 — 2026-11-01\n",
            **dict([entry("0.2.1", "old"), entry("0.3.0", "older")]),
        })
        self._git(root, "init", "-q")
        self._commit(root, "the stale checkout point")
        for rel in ("0.2.1-old.md", "0.3.0-older.md"):
            (root / "changelog" / "unreleased" / rel).unlink()
        write_files(root, {
            "CHANGELOG.md": "# Changelog\n\n## 0.17.0 — 2026-12-01\n",
            **dict([
                entry("0.17.1", "one"), entry("0.17.2", "two"),
                entry("0.17.3", "three"),
            ]),
        })
        self._commit(root, "the base chain stands at 0.17.3")
        self._git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        self._git(
            root, "symbolic-ref", "refs/remotes/origin/HEAD",
            "refs/remotes/origin/main",
        )
        self._git(root, "checkout", "-q", "HEAD~1")
        return root

    def test_the_derived_label_reads_the_base_pool(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self._stale_tree(tmp)
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "read")
        self.assertEqual(changelog["current"], "0.17.0")
        self.assertEqual(
            changelog["current_source"], "CHANGELOG.md at origin/main"
        )
        self.assertEqual(changelog["base_ref"], "origin/main")
        self.assertEqual(changelog["chain_head"], "0.17.3")
        self.assertEqual(changelog["derived"], "0.17.3")
        # The pending list stays this tree's own pool.
        self.assertEqual(changelog["pending_count"], 2)
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("the current line is 0.17.0", text)
        self.assertIn("the pool derives 0.17.3", text)
        self.assertIn("scope: derived from the pool at origin/main", text)

    def test_a_remote_without_a_base_is_unreadable(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(root, {
            "CHANGELOG.md": CHANGELOG,
            "changelog/mode": "mode: pooled\n",
            **dict([entry("0.3.3", "alpha")]),
        })
        self._git(root, "init", "-q")
        self._commit(root, "fixture")
        self._git(
            root, "remote", "add", "origin",
            "https://example.invalid/witness.git",
        )
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "unreadable")
        self.assertTrue(
            any("no base ref could be discovered" in p
                for p in changelog["problems"]),
            changelog["problems"],
        )
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("no base ref could be discovered", text)
        self.assertNotIn("name the next entry", text)


class HandlerTests(unittest.TestCase):
    def call(self, root: Path, **overrides):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        values = {
            "root": str(root),
            "requester": "",
            "config": "",
            "json": False,
        }
        values.update(overrides)
        args = SimpleNamespace(**values)
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statusorient.orient(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_full_tree_passes_with_its_facts_as_fields(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "served")
        self.assertEqual(fields["version"], "0.3.2")
        self.assertEqual(fields["derived"], "0.3.3")
        self.assertEqual(fields["landing_checks"], 2)
        self.assertEqual(fields["prove_checks"], 4)
        self.assertIn("orientation bundle for", text)

    def test_a_bare_tree_refuses_in_plain_words(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-orientation-sources")
        self.assertIn("orientation refused", text)
        self.assertIn("empty universe", text)

    def test_a_defective_tree_fails_with_the_error_named(self):
        files = full_files()
        files["design/landing.yaml"] = "checks:\n  a:\n    fix: y\n"
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "declared-source-unreadable")

    def test_the_json_form_is_the_bundle_itself(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        status, _fields, text = self.call(root, json=True)
        self.assertEqual(status, "PASS")
        bundle = json.loads(text)
        self.assertEqual(bundle["state"], "served")
        self.assertEqual(bundle["changelog"]["derived"], "0.3.3")
        self.assertEqual(bundle["landing"]["count"], 2)

    def test_config_names_the_declaration_directly(self):
        files = full_files()
        files["elsewhere.yaml"] = files.pop("design/landing.yaml")
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        status, fields, _text = self.call(
            root, config=str(root / "elsewhere.yaml")
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["landing_checks"], 2)


RULINGS = (
    '{"id": "music-is-bitter", "text": "The dungeon music '
    'is Bitter.", "author": "Vira", "recorded": "2026-12-01", '
    '"source": "issue #743", "status": "standing", '
    '"paths": ["music/*"]}\n'
    '{"id": "not-yet", "text": "A proposed rule.", '
    '"author": "Vira", "recorded": "2026-12-02", '
    '"source": "issue #743", "status": "proposed", '
    '"paths": ["music/*"]}\n'
)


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


class RegistryTests(unittest.TestCase):
    def test_the_command_is_registered_with_its_args(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        self.assertEqual(
            [arg.name for arg in command.args],
            ["root", "requester", "config", "path", "surface", "json"],
        )
        self.assertEqual(command.handler, "gameright.core.statusorient:orient")

    def test_access_classifies_the_bundle_as_a_read(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        self.assertEqual(mcp.ACCESS["status orient"], "read")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
