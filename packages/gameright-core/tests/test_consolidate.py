"""The consolidation act's tests (issue #1403), on fixture
git repos: the stamp leg runs the tree's real changelog
machinery, the settle measure is the machinery's own
digest read, the commit leg runs real git, and the
render dispatch is a fixture standing in commitrender's
seam — the renders themselves carry their own suites;
what stands under test here is the act's sequencing:
stamps first, every declared surface rendered ungated
and judged settled, the exclusions named, a refusal
stopping the act in its own words, and the commit
carrying exactly the act's outputs under the tool
identity.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import commitrender, consolidate as consolidate_mod
from gameright.core import mergeregen
from gameright.core.consolidate import COMMIT_MESSAGE, consolidate_run
from gameright.core.found import Found
from gameright.core.mergeregen import GeneratedSurface


def git(cwd, *args, check=True):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True, text=True,
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def commit_all(cwd, message):
    git(cwd, "add", "-A")
    git(
        cwd,
        "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
        "commit", "-q", "-m", message,
    )


CHANGELOG = "# Changelog\n\n## 0.2.0\n\nNewer.\n\n## 0.1.0\n\nOlder.\n"
PYPROJECT = '[project]\nname = "fixture"\nversion = "0.1.0"\n'

DECLARED = {
    key: GeneratedSurface(
        key, (f"generated/{key}.txt",), (f"generated/{key}.txt",), ()
    )
    for key in ("alpha", "beta", "benchmark-summaries")
}


class FakeRender:
    """commitrender's dispatch, fixtured: each surface's
    render writes its declared output; `content` may vary
    by pass to stand an unsettled render; `failures` names
    surfaces by the output their failed render ends with."""

    def __init__(self, content=None, failures=None):
        self.calls: list[str] = []
        self.content = content or (lambda key, n: "rendered\n")
        self.failures = failures or {}

    def __call__(self, root, key, *, board_snapshot, board_pass, claims_ref):
        self.calls.append(key)
        if key in self.failures:
            return 1, self.failures[key]
        rel = f"generated/{key}.txt"
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.content(key, board_pass), encoding="utf-8")
        return 0, ""


class ConsolidateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        (self.root / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
        (self.root / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
        commit_all(self.root, "the standing tree")

    def _run(self, fake: FakeRender, **kwargs) -> Found:
        with mock.patch.object(
            commitrender, "_render_surface", fake
        ), mock.patch.object(
            mergeregen, "surface_generated",
            return_value=(dict(DECLARED), []),
        ):
            return consolidate_run(self.root, **kwargs)

    def test_stamps_align_and_every_declared_surface_renders(self):
        fake = FakeRender()
        found = self._run(fake)
        self.assertEqual(found.status, "PASS", found.lines)
        # The stamp leg moved pyproject to the newest
        # recorded version.
        self.assertIn(
            'version = "0.2.0"',
            (self.root / "pyproject.toml").read_text(encoding="utf-8"),
        )
        # Every covered surface rendered, twice (the settle
        # judgment); the excluded surface never rendered
        # and stands named in the report.
        for name in ("alpha", "beta"):
            self.assertEqual(fake.calls.count(name), 2, name)
            self.assertTrue((self.root / f"generated/{name}.txt").is_file())
        self.assertNotIn("benchmark-summaries", fake.calls)
        self.assertTrue(
            any(
                "benchmark-summaries" in line and "outside the act" in line
                for line in found.lines
            ),
            found.lines,
        )
        # No commit was asked or made.
        self.assertEqual(
            git(self.root, "rev-list", "--count", "HEAD").stdout.strip(), "1"
        )

    def test_a_stamp_with_no_record_stops_the_act(self):
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "fixture"\nversion = "9.9.9"\n',
            encoding="utf-8",
        )
        commit_all(self.root, "an unrecorded stamp")
        fake = FakeRender()
        found = self._run(fake)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "stamp-without-record")
        self.assertEqual(fake.calls, [])
        self.assertTrue(
            any("9.9.9" in line for line in found.lines), found.lines
        )

    def test_an_unsettled_render_refuses(self):
        fake = FakeRender(content=lambda key, n: f"pass {n}\n")
        found = self._run(fake)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "render-not-idempotent")

    def test_a_render_refusal_stops_in_its_own_words(self):
        fake = FakeRender(
            failures={"alpha": "the derivation refused in words\nRESULT FAIL\n"}
        )
        found = self._run(fake)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "render-failed")
        self.assertTrue(
            any("the derivation refused in words" in line
                for line in found.lines),
            found.lines,
        )

    def test_the_commit_carries_exactly_the_acts_outputs(self):
        fake = FakeRender()
        with mock.patch.object(
            commitrender, "verify_generated",
            return_value=Found(lines=[], status="PASS", fields={}),
        ):
            found = self._run(fake, commit=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            git(self.root, "log", "-1", "--format=%an <%ae>").stdout.strip(),
            "gameright setup ci <setup-ci@localhost>",
        )
        self.assertEqual(
            git(self.root, "log", "-1", "--format=%s").stdout.strip(),
            COMMIT_MESSAGE,
        )
        names = git(
            self.root, "show", "--name-only", "--format=", "HEAD"
        ).stdout.split()
        self.assertIn("pyproject.toml", names)
        self.assertTrue(
            all(
                name == "pyproject.toml" or name.startswith("generated/")
                for name in names
            ),
            names,
        )
        self.assertEqual(
            git(self.root, "status", "--porcelain").stdout.strip(), ""
        )
        # A second act over the consolidated tree commits
        # nothing and passes.
        with mock.patch.object(
            commitrender, "verify_generated",
            return_value=Found(lines=[], status="PASS", fields={}),
        ):
            found = self._run(FakeRender(), commit=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            git(self.root, "rev-list", "--count", "HEAD").stdout.strip(), "2"
        )

    def test_commit_over_a_dirty_tree_refuses(self):
        (self.root / "notes.txt").write_text("standing work\n", encoding="utf-8")
        found = self._run(FakeRender(), commit=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "commit-over-dirty-tree")

    def test_the_command_dispatches_through_the_cli(self):
        # The registration itself, driven as a caller drives
        # it: `gameright setup consolidate` over the fixture
        # tree, with the render dispatch fixtured as above.
        import io

        from gameright.core import cli

        fake = FakeRender()
        stream = io.StringIO()
        with mock.patch.object(
            commitrender, "_render_surface", fake
        ), mock.patch.object(
            mergeregen, "surface_generated",
            return_value=(dict(DECLARED), []),
        ):
            code = cli.main(
                ["setup", "consolidate", "--root", str(self.root)],
                stream=stream,
                log_root=self.root,
            )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
        self.assertTrue((self.root / "generated/alpha.txt").is_file())

    def test_a_failed_verify_after_commit_fails_the_act(self):
        with mock.patch.object(
            commitrender, "verify_generated",
            return_value=Found(
                lines=["generated/alpha.txt: stale"],
                status="FAIL", fields={},
            ),
        ):
            found = self._run(FakeRender(), commit=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "verify-failed")
        # The commit stands, named — cured forward, never
        # rewritten.
        self.assertEqual(
            git(self.root, "rev-list", "--count", "HEAD").stdout.strip(), "2"
        )
        self.assertTrue(found.fields["commit"])


if __name__ == "__main__":
    unittest.main()
