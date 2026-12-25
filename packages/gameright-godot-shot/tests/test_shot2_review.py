from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from fakebin import executable_form
from gameright.core import platformfact
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from shot2kit import _RunCliMixin, solid, write_png


FAKE_REVIEWER = """#!/usr/bin/env python3
from pathlib import Path
Path("report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""


FAKE_REVIEWER_DIR = """#!/usr/bin/env python3
import sys
from pathlib import Path
(Path(sys.argv[1]) / "report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""


class ReviewTests(unittest.TestCase):
    def test_turn_budget(self):
        self.assertEqual(images.review_turn_budget(1, 0), 8)
        self.assertEqual(images.review_turn_budget(4, 0), 10)
        self.assertEqual(images.review_turn_budget(4, 2), 14)
        self.assertEqual(images.review_turn_budget(30, 0), 16)
        self.assertEqual(images.review_turn_budget(1, 0, requested=12), 12)

    def test_job_text_contract(self):
        text = images.review_job_text("Is it red?", "", ["01-a.png"], "somewhere")
        self.assertIn("VERDICT: PASS", text)
        self.assertIn("report.md", text)
        self.assertIn("Is it red?", text)

    def test_run_review_with_fake_reviewer(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(FAKE_REVIEWER, encoding="utf-8")
            found = images.run_review(
                [png], Path(td) / "stage", f"{sys.executable} {script}", [],
                "Is it red?", "", 60)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["verdict"], "PASS")

    def test_run_review_splits_the_reviewer_by_the_windows_grammar(self):
        # Issue #946: the reviewer command is split with the
        # platform's grammar — under the Windows grammar a
        # quoted backslash path arrives as one argument with
        # its backslashes intact (the POSIX split eats them).
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(
                "import sys\n"
                "from pathlib import Path\n"
                "Path('argv.txt').write_text(repr(sys.argv[1:]), "
                "encoding='utf-8')\n"
                "Path('report.md').write_text("
                "'Looks right.\\n\\nVERDICT: PASS\\n')\n",
                encoding="utf-8")
            stage = Path(td) / "stage"
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                found = images.run_review(
                    [png], stage,
                    f'{sys.executable} {script} "C:\\reviews\\final check.py"',
                    [], "Is it red?", "", 60)
            self.assertEqual(found.status, "PASS")
            argv = (stage / "argv.txt").read_text(encoding="utf-8")
            self.assertEqual(
                argv, repr(["C:\\reviews\\final check.py", str(stage.resolve())]))

    def test_run_review_without_reviewer_fails_in_words(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            found = images.run_review([png], Path(td) / "stage", "", [], "Q?", "", 60)
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(any("No reviewer" in ln for ln in found.lines))

    def test_run_review_failed_reviewer(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            found = images.run_review(
                [png], Path(td) / "stage", f"{sys.executable} -c \"import sys; sys.exit(3)\"",
                [], "Q?", "", 60)
            self.assertEqual(found.status, "FAIL")

    def test_run_review_relative_out_dir_is_not_doubled(self):
        # The reviewer subprocess runs with cwd=out_dir and is handed
        # out_dir as its {dir} argument: a relative out_dir was
        # applied twice (relstage/relstage), so a reviewer that wrote
        # its report into {dir} "left no report.md" and the review
        # failed. The staged folder is resolved before either use.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(FAKE_REVIEWER_DIR, encoding="utf-8")
            cwd = os.getcwd()
            os.chdir(td)
            try:
                found = images.run_review(
                    [png], Path("relstage"),
                    f"{sys.executable} {script} {{dir}}",
                    [], "Is it red?", "", 60)
            finally:
                os.chdir(cwd)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["verdict"], "PASS")
            self.assertTrue((Path(td) / "relstage" / "report.md").is_file())
            self.assertFalse((Path(td) / "relstage" / "relstage").exists())
