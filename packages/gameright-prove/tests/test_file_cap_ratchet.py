from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapRaiseRatchetTestsBase  # noqa: E402,F401

class FileCapRaiseRatchetTests(FileCapRaiseRatchetTestsBase):
    def test_first_save_with_no_prior_baseline_is_allowed_bare(self):
        sized(self.root, "src/big.py", 5_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            self._records(), [{"path": "src/big.py", "bytes": 5_000}]
        )

    def test_raise_is_refused_in_plain_words_and_nothing_is_written(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big.py", 15_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big.py" in line and "12006 -> 15006" in line
                for line in found.lines
            ),
            found.lines,
        )
        # Issue #701: the refusal line names the check's
        # expected remedy — trim or split — with the raise
        # standing beside it as the named exception.
        self.assertTrue(
            any(
                "trim or split" in line and "the exception" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self._baseline_text(), before)

    def test_new_entry_is_refused(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big2.py", 13_206)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big2.py" in line and "new baseline entry" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self._baseline_text(), before)

    def test_refusal_result_fields_name_the_remedy(self):
        # Issue #561: the RESULT fields — the surface an agent
        # reads at the point of failure, and what the CI summary
        # renders — name the remedy (the two flags), not only
        # the bare error token.
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        remedy = found.fields["remedy"]
        self.assertIn("--allow-raise", remedy)
        self.assertIn("--raise-issue", remedy)
        # Issue #701: the RESULT remedy carries the same
        # naming as the refusal lines — trim or split is
        # the remedy, the raise the exception.
        self.assertIn("trim or split", remedy)
        self.assertIn("the exception", remedy)
        result = format_result(found.status, **found.fields)
        self.assertIn("--allow-raise", result)
        self.assertIn("--raise-issue", result)

    def test_new_entry_refusal_result_fields_name_the_remedy(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big2.py", 13_206)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        self.assertIn("--allow-raise", found.fields["remedy"])
        self.assertIn("--raise-issue", found.fields["remedy"])

    def test_malformed_allowance_refusal_fields_name_the_record_shape(self):
        # The refusal was the allowance's own shape: the RESULT
        # fields name the record shape the allowance must take.
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save(allow_raise=("grew on purpose", "472"))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        self.assertIn("--raise-issue #1234", found.fields["remedy"])

    def test_successful_save_fields_carry_no_remedy(self):
        # The success paths' RESULT shape does not change: no
        # error and no remedy rides a save that lands.
        sized(self.root, "src/big.py", 5_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("error", found.fields)
        self.assertNotIn("remedy", found.fields)

    def test_lowering_and_removal_pass_bare(self):
        sized(self.root, "src/big.py", 12_006)
        sized(self.root, "src/media.py", 13_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 11_006)
        (self.root / "src/media.py").unlink()
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            self._records(), [{"path": "src/big.py", "bytes": 11_006}]
        )

    def test_override_writes_the_record_and_succeeds(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save(
            allow_raise=("the fixture grew on purpose", "#472")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        (record,) = self._records()
        self.assertEqual(record["bytes"], 15_006)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 12_006,
                    "to": 15_006,
                    "reason": "the fixture grew on purpose",
                    "issue": "#472",
                }
            ],
        )

    def test_override_for_a_new_entry_records_from_null(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big2.py", 13_206)
        found = self._save(allow_raise=("new debt, recorded", "#472"))
        self.assertEqual(found.status, "PASS", found.lines)
        records = {r["path"]: r for r in self._records()}
        self.assertEqual(
            records["src/big2.py"]["raises"],
            [
                {
                    "from": None,
                    "to": 13_206,
                    "reason": "new debt, recorded",
                    "issue": "#472",
                }
            ],
        )
        self.assertNotIn("raises", records["src/big.py"])

    def test_an_allowance_without_a_reason_or_issue_is_refused(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big.py", 15_006)
        for allowance in (("", "#472"), ("a reason", "472"), ("a reason", "")):
            found = self._save(allow_raise=allowance)
            self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(self._baseline_text(), before)
