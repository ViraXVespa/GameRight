from filecapkit import *  # noqa: F401,F403

class FileCapBaselineFormTests(unittest.TestCase):
    """Issue #562: a re-save preserves the existing formatting
    of the entries it does not change. The baseline is the
    user's committed record (issue #463 carried its content
    forward); its form is part of the record too — an entry a
    consumer's release check requires to stand as a single
    line must still stand as one after a re-save that never
    touched it, and a baseline diff is exactly the save's own
    deltas, never formatting hunks for debt the change did
    not make."""

    BASELINE = "design/file-cap-baseline.json"
    NOTED = (
        '{"path": "src/media.py", "bytes": 17885, '
        '"note": "release-check: allow"}'
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=self.BASELINE, **kwargs)

    def _text(self) -> str:
        return (self.root / self.BASELINE).read_text(encoding="utf-8")

    def _write_text(self, text: str) -> None:
        write(self.root, self.BASELINE, text)

    def test_resave_leaves_an_unchanged_single_line_entry_byte_for_byte(
        self,
    ):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_885)
        self._write_text(
            "[\n"
            f"  {self.NOTED},\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  }\n"
            "]\n"
        )
        sized(self.root, "src/big.py", 4_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        text = self._text()
        # The entry the save did not change stands in its own
        # text, on its own single line, exactly as written —
        # the form the consumer's release check reads.
        self.assertIn(f"  {self.NOTED}", text.splitlines())
        self.assertEqual(
            json.loads(text),
            [
                {"path": "src/big.py", "bytes": 4_000},
                {
                    "path": "src/media.py",
                    "bytes": 17_885,
                    "note": "release-check: allow",
                },
            ],
        )
        # And the rewritten file judges exactly as the old one
        # did: the ratchet acquits the standing debt.
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_unchanged_resave_rewrites_the_file_as_itself(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_885)
        before = (
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            f"  {self.NOTED}\n"
            "]\n"
        )
        self._write_text(before)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._text(), before)

    def test_changed_single_line_entry_stays_on_one_line(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_000)
        self._write_text(
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            f"  {self.NOTED}\n"
            "]\n"
        )
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        text = self._text()
        (line,) = [
            line for line in text.splitlines() if "src/media.py" in line
        ]
        self.assertIn('"bytes": 17000', line)
        self.assertIn('"note": "release-check: allow"', line)
        # The entry the save did not change kept its expanded
        # form verbatim, commas and all.
        self.assertIn(
            '  {\n    "path": "src/big.py",\n    "bytes": 5000\n  },\n',
            text,
        )

    def test_unchanged_dupe_entry_keeps_its_text(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    dupes: roots\n",
        )
        sized(self.root, "src/dup.py", 50)
        sized(self.root, "src/sub/dup.py", 50)
        sized(self.root, "src/big.py", 5_000)
        dupe_span = (
            "  {\n"
            '    "dupe": "dup.py",\n'
            '    "paths": [\n'
            '      "src/dup.py",\n'
            '      "src/sub/dup.py"\n'
            "    ]\n"
            "  }\n"
        )
        self._write_text(
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            + dupe_span
            + "]\n"
        )
        sized(self.root, "src/big.py", 4_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(dupe_span, self._text())


class FileCapBandBaselineTests(unittest.TestCase):
    """Issue #924: a baselined file inside its band — recorded
    under the cap and standing under it. The 0.3.3
    certification's composite shape: the fixture plants
    src/signals.py at 420 in the baseline under a 560 cap and
    the job grows it inside the band. The entry is judged
    against the file's measured size wherever it stands:
    standing reads as recorded, growth in the band is GREW
    (growth on baselined debt, banked only under the raise
    pair), and a true shrink and a true vanish still read
    STALE, the shrink naming the size the file stands at."""

    BAND_ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 560\n"
    )
    BASELINE = "design/file-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", self.BAND_ROUTES)
        sized(self.root, "src/signals.py", 420)
        # The plant writes the entry directly at the file's
        # standing size, as the certification fixture does.
        write(
            self.root,
            self.BASELINE,
            json.dumps([{"path": "src/signals.py", "bytes": 420}]),
        )

    def _records(self):
        return json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )

    def test_band_entry_standing_reads_as_recorded(self):
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["stale"], 0)

    def test_band_growth_is_grew_not_stale(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertEqual(found.fields["stale"], 0)
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "420" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_band_growth_plain_save_refuses_and_the_entry_stands(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(self.root, save_baseline=self.BASELINE)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "baseline-raise-refused")
        self.assertEqual(
            self._records(), [{"path": "src/signals.py", "bytes": 420}]
        )

    def test_band_growth_banks_with_the_pair_at_the_final_size(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(
            self.root,
            save_baseline=self.BASELINE,
            allow_raise=("the gale growth earned its size", "#663"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        entry = self._records()[0]
        self.assertEqual(entry["bytes"], 549)
        self.assertEqual(
            entry["raises"],
            [
                {
                    "from": 420,
                    "to": 549,
                    "reason": "the gale growth earned its size",
                    "issue": "#663",
                }
            ],
        )
        # After the save the bare read stands PASS, and no
        # other entry appears.
        self.assertEqual(file_cap(self.root).status, "PASS")
        self.assertEqual(len(self._records()), 1)

    def test_band_shrink_is_stale_and_names_the_standing_size(self):
        sized(self.root, "src/signals.py", 300)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(
                line.startswith("STALE\t")
                and "now stands at 300 bytes" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_band_vanish_is_stale_and_names_the_vanish(self):
        (self.root / "src/signals.py").unlink()
        sized(self.root, "src/small.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(
                line.startswith("STALE\t") and "the file is gone" in line
                for line in found.lines
            ),
            found.lines,
        )
