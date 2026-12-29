from generatekit import *  # noqa: F401,F403
import io
import json
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
from gameright.core import __version__, generate
from gameright.core.generate import stamps as generate_stamps
from gameright.core.registry import GROUP_NAMES, Command, Registry, load_registry
from generatekit import REPO_ROOT


class ProducerStampTests(unittest.TestCase):
    """R4: every generated surface carries its producer identity —
    the gameright version plus a fingerprint of the registry it was
    generated from — and --check verifies the stamp from the file
    itself, so a stale or partial-registry regen is caught by what
    the artefact says produced it."""

    def setUp(self):
        self.registry = load_registry()
        self.stamp = generate.producer_stamp(self.registry)

    def _truncated_registry(self) -> Registry:
        """The 2026-12-09 failure, simulated: a partial install's
        registry, missing the last few commands of the full one."""
        commands = self.registry.commands()
        drop = 6 if len(commands) >= 12 else 1
        registry = Registry()
        for command in commands[:-drop]:
            registry.register(command)
        return registry

    def test_stamp_names_version_count_and_fingerprint(self):
        self.assertEqual(self.stamp["gameright"], __version__)
        self.assertEqual(self.stamp["commands"], len(self.registry.commands()))
        self.assertRegex(self.stamp["registry_sha256"], r"^[0-9a-f]{64}$")

    def test_fingerprint_is_deterministic(self):
        self.assertEqual(
            generate.registry_fingerprint(load_registry()),
            self.stamp["registry_sha256"],
        )
        self.assertEqual(
            generate.render_all(load_registry()),
            generate.render_all(self.registry),
        )

    def test_every_surface_carries_the_stamp(self):
        rendered = generate.render_all(self.registry)
        self.assertEqual(
            generate.file_stamp(
                generate.CATALOG_FILE, rendered[generate.CATALOG_FILE]
            ),
            self.stamp,
        )
        self.assertEqual(
            generate.file_stamp(
                generate.JOBS_FILE, rendered[generate.JOBS_FILE]
            ),
            self.stamp,
        )
        document = json.loads(rendered[generate.MCP_FILE])
        self.assertEqual(document["producer"], self.stamp)
        # The document's tools are the generator's own rendering.
        self.assertEqual(document["tools"], generate.mcp_tools(self.registry))
        self.assertEqual(
            generate.file_stamp(generate.MCP_FILE, rendered[generate.MCP_FILE]),
            self.stamp,
        )

    def test_render_all_derives_the_stamp_once(self):
        # The stamp is a pure function of the registry, so one
        # render derives it once for all three surfaces — the
        # surfaces' own derivations were the same value derived
        # three times (issue #2655).
        with mock.patch.object(
            generate_stamps,
            "registry_fingerprint",
            wraps=generate_stamps.registry_fingerprint,
        ) as derivation:
            rendered = generate.render_all(self.registry)
        self.assertEqual(derivation.call_count, 1)
        # The threaded surfaces are the bare calls' own, byte for
        # byte: each bare call still derives its own stamp.
        self.assertEqual(
            rendered[generate.CATALOG_FILE],
            generate.catalog_md(self.registry),
        )
        self.assertEqual(
            rendered[generate.JOBS_FILE],
            generate.jobs_md(self.registry),
        )
        document = json.loads(rendered[generate.MCP_FILE])
        self.assertEqual(document["producer"], self.stamp)
        self.assertEqual(document["tools"], generate.mcp_tools(self.registry))

    def test_stamp_report_derives_the_stamp_once(self):
        # The report already derives the current stamp for its
        # comparisons; its render reads that stamp, not a second
        # derivation (issue #2655).
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, self.registry)
            with mock.patch.object(
                generate_stamps,
                "registry_fingerprint",
                wraps=generate_stamps.registry_fingerprint,
            ) as derivation:
                report = generate._stamp_report(root, self.registry)
            self.assertEqual(report, [])
            self.assertEqual(derivation.call_count, 1)

    def test_check_fails_on_a_truncated_regen_naming_both_fingerprints(self):
        truncated = self._truncated_registry()
        truncated_stamp = generate.producer_stamp(truncated)
        # The truncated stamp differs — the premise named below.
        self.assertNotEqual(
            truncated_stamp["registry_sha256"], self.stamp["registry_sha256"]
        )
        self.assertLess(truncated_stamp["commands"], self.stamp["commands"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Surfaces written by the partial install, checked by the full one.
            generate.write_all(root, truncated)
            report = generate._stamp_report(root, self.registry)
            self.assertEqual(len(report), len(generate.REGISTRY_FILES))
            for _name, line in report:
                self.assertIn("different registry", line)
                self.assertIn(truncated_stamp["registry_sha256"], line)
                self.assertIn(self.stamp["registry_sha256"], line)
            # And the other way: full surfaces, partial checker.
            generate.write_all(root, self.registry)
            report = generate._stamp_report(root, truncated)
            self.assertEqual(len(report), len(generate.REGISTRY_FILES))
            for _name, line in report:
                self.assertIn("different registry", line)
                self.assertIn(self.stamp["registry_sha256"], line)
                self.assertIn(truncated_stamp["registry_sha256"], line)

    def test_unstamped_files_fail_check_as_unstamped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, self.registry)
            self.assertEqual(generate._stamp_report(root, self.registry), [])
            # Strip the stamps back to the pre-stamp shapes.
            catalog = (root / "generated" / generate.CATALOG_FILE).read_text(
                encoding="utf-8"
            )
            lines = [
                line for line in catalog.splitlines()
                if not line.startswith("Producer: ")
            ]
            (root / "generated" / generate.CATALOG_FILE).write_text(
                "\n".join(lines) + "\n", encoding="utf-8"
            )
            (root / "generated" / generate.MCP_FILE).write_text(
                json.dumps(generate.mcp_tools(self.registry), indent=2) + "\n",
                encoding="utf-8",
            )
            for name in (generate.CATALOG_FILE, generate.MCP_FILE):
                text = (root / "generated" / name).read_text(encoding="utf-8")
                self.assertIsNone(generate.file_stamp(name, text))
            report = generate._stamp_report(root, self.registry)
            self.assertEqual(len(report), 2)
            for _name, line in report:
                self.assertIn("unstamped", line)
                self.assertIn("carries no producer stamp", line)

    def test_regeneration_is_byte_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, self.registry)
            first = {
                name: (root / "generated" / name).read_bytes()
                for name in generate.render_all(self.registry)
            }
            generate.write_all(root, load_registry())
            second = {
                name: (root / "generated" / name).read_bytes()
                for name in generate.render_all(self.registry)
            }
            self.assertEqual(first, second)
            self.assertEqual(generate._stamp_report(root, self.registry), [])

    def test_main_check_reports_the_truncated_case(self):
        truncated = self._truncated_registry()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, truncated)
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = generate.main(["--check", "--root", str(root)])
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", out)
            self.assertIn(
                generate.producer_stamp(truncated)["registry_sha256"], out
            )
            self.assertIn(self.stamp["registry_sha256"], out)
            generate.write_all(root, self.registry)
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = generate.main(["--check", "--root", str(root)])
            self.assertEqual(code, 0)
            self.assertIn("generated surfaces are current", stream.getvalue())


class JobIndexTests(unittest.TestCase):
    def test_job_line_is_the_first_sentence(self):
        self.assertEqual(
            generate.job_line("One sentence. Two sentence."),
            "One sentence.",
        )
        self.assertEqual(
            generate.job_line("No period here"),
            "No period here",
        )
        self.assertEqual(
            generate.job_line("Pipes | break | tables."),
            "Pipes / break / tables.",
        )
        self.assertEqual(
            generate.job_line("  spaced\nwords. Next."),
            "spaced words.",
        )
        self.assertEqual(
            generate.job_line("See e.g. the manifest. Next."),
            "See e.g. the manifest.",
        )

    def _tiny(self) -> Registry:
        registry = Registry()
        registry.register(Command(
            "populate", "signal",
            "Corpus population at initialization, with a manifest "
            "stating the measured cost. Later, populate a new server.",
            "gameright.core.definitions:about",
        ))
        registry.register(Command(
            "register", "watch",
            "Register a PR with the watcher. The settled event is "
            "green or red.",
            "gameright.core.definitions:about",
        ))
        registry.register(Command(
            "changed", "look",
            "Git-changed paths with sizes.",
            "gameright.core.definitions:about",
        ))
        return registry

    def test_a_fresh_index_agrees_with_its_registry(self):
        registry = self._tiny()
        text = generate.jobs_md(registry)
        self.assertEqual(generate.jobs_disagreements(text, registry), [])
        self.assertEqual(
            generate.file_stamp(generate.JOBS_FILE, text),
            generate.producer_stamp(registry),
        )
        # The specimen: the first sentence does not contain the
        # command word; the command cell does.
        populate = next(
            command for command in registry.commands("signal")
            if command.name == "populate"
        )
        self.assertNotIn("populate", generate.job_line(populate.help))
        self.assertIn("`gameright signal populate`", text)

    def test_a_row_naming_no_command_and_a_missing_row_disagree(self):
        registry = self._tiny()
        text = generate.jobs_md(registry)
        extra = text + "| `gameright look nosuch` | Nothing. | look |\n"
        problems = generate.jobs_disagreements(extra, registry)
        self.assertTrue(
            any("names no command: gameright look nosuch" in line
                for line in problems),
            problems,
        )
        kept = "\n".join(
            line for line in text.splitlines()
            if "gameright signal populate" not in line
        ) + "\n"
        problems = generate.jobs_disagreements(kept, registry)
        self.assertTrue(
            any("no row for gameright signal populate" in line
                for line in problems),
            problems,
        )

    def test_retrieval_reads_the_command_cell_and_the_group_menu(self):
        registry = self._tiny()
        catalog = generate.catalog_md(registry)
        jobs = generate.jobs_md(registry)
        # The command word is on the index row even though the first
        # sentence says "population", not "populate".
        report = generate.compare_retrieval(
            catalog, jobs, registry,
            jobs_spec=(
                ("populate the corpus", "populate", "signal", "populate"),
            ),
        )
        self.assertTrue(report["jobs"][0]["index_found"])
        self.assertTrue(report["jobs"][0]["catalog_found"])
        # A word that lives only past the first sentence: the catalog
        # body names the command, the index row does not, and the
        # group heading does not either.
        report = generate.compare_retrieval(
            catalog, jobs, registry,
            jobs_spec=(
                ("the later sentence", "Later", "signal", "populate"),
            ),
        )
        self.assertFalse(report["jobs"][0]["index_found"])
        self.assertTrue(report["jobs"][0]["catalog_found"])
        # A word that lives only on the group heading: both methods
        # fall through to that group's menu and find the command.
        report = generate.compare_retrieval(
            catalog, jobs, registry,
            jobs_spec=(
                ("the group charter", "append-only", "signal", "populate"),
            ),
        )
        self.assertTrue(report["jobs"][0]["index_found"])
        self.assertTrue(report["jobs"][0]["catalog_found"])
        self.assertGreater(report["jobs"][0]["catalog_bytes"], 0)
        self.assertGreater(report["jobs"][0]["index_bytes"], 0)

    def test_verdict_prefers_the_index_only_when_it_is_strictly_better(self):
        same = {"index_found": True, "catalog_found": True}
        self.assertEqual(
            generate.retrieval_verdict([
                {**same, "index_bytes": 10, "catalog_bytes": 40},
            ]),
            "index",
        )
        self.assertEqual(
            generate.retrieval_verdict([
                {**same, "index_bytes": 40, "catalog_bytes": 10},
            ]),
            "grep",
        )
        self.assertEqual(
            generate.retrieval_verdict([
                {**same, "index_bytes": 10, "catalog_bytes": 10},
            ]),
            "grep",
        )
        self.assertEqual(
            generate.retrieval_verdict([
                {
                    "index_found": False, "catalog_found": True,
                    "index_bytes": 1, "catalog_bytes": 50,
                },
            ]),
            "grep",
        )
        self.assertEqual(
            generate.retrieval_verdict([
                {
                    "index_found": True, "catalog_found": False,
                    "index_bytes": 80, "catalog_bytes": 10,
                },
            ]),
            "index",
        )

    @requires_full_surface
    def test_fixed_set_finds_the_populate_specimen_on_the_index(self):
        registry = load_registry()
        rendered = generate.render_all(registry)
        report = generate.compare_retrieval(
            rendered[generate.CATALOG_FILE],
            rendered[generate.JOBS_FILE],
            registry,
        )
        labels = [row["label"] for row in report["jobs"]]
        self.assertIn("populate the corpus", labels)
        populate = next(
            row for row in report["jobs"]
            if row["label"] == "populate the corpus"
        )
        self.assertEqual(populate["owner"], "gameright signal populate")
        self.assertTrue(populate["index_found"])
        self.assertGreater(report["index_bytes"], 0)
        self.assertGreater(report["index_lines"], 0)
        self.assertIn(report["verdict"], {"index", "grep"})
        help_text = next(
            command.help for command in registry.commands("signal")
            if command.name == "populate"
        )
        self.assertNotIn("populate", generate.job_line(help_text))


class VersionTests(unittest.TestCase):
    def test_pyproject_version_matches_package_version(self):
        data = tomllib.loads(
            (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(data["project"]["version"], __version__)


if __name__ == "__main__":
    unittest.main()
