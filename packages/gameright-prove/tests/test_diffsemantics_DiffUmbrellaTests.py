from __future__ import annotations
from diffsemanticskit import *  # noqa: F401,F403
import unittest
from gameright.prove.diffprove import prove_diff
from diffsemanticskit import DiffRepoTests, write


class DiffUmbrellaTests(DiffRepoTests):
    def _drift_repo(self, ruleset: str | None) -> None:
        write(
            self.root,
            "lib_mod.py",
            "def helper_token():\n    return 1\n\n\ndef keep_me():\n    return 2\n",
        )
        write(
            self.root,
            "user_mod.py",
            "import lib_mod\n\n\nVALUE = lib_mod.helper_token()\n",
        )
        if ruleset is not None:
            write(self.root, "design/prove_rules.yaml", ruleset)
        self.commit()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")

    def test_no_ruleset_runs_the_detectors_by_default(self):
        self._drift_repo(None)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("check diff-drift: FAIL")
                for line in found.lines
            ),
            found.lines,
        )

    def test_ruleset_names_the_failed_class(self):
        self._drift_repo("checks:\n  selftests:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("failed_classes"), ["drift"])
        self.assertTrue(
            any(
                "check diff-drift: FAIL (drift, 1 finding(s))"
                in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_ruleset_can_disable_diff_drift(self):
        self._drift_repo(
            "checks:\n"
            "  selftests:\n"
            "    enabled: false\n"
            "  diff-drift:\n"
            "    enabled: false\n"
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS")

    def test_ruleset_allow_stands_the_drift_down(self):
        self._drift_repo(
            "checks:\n"
            "  selftests:\n"
            "    enabled: false\n"
            "  diff-drift:\n"
            '    allow: ["user_mod.py|helper_token"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS")

    def test_block_allow_keeps_the_release_marker_and_stands_drift(self):
        # Issue #1254: the marker stays on the line; the pair registers.
        rules = (
            "checks:\n  selftests:\n    enabled: false\n  diff-drift:\n    allow:\n"
            '      - "user_mod.py|helper_token"  # release-check: allow (deliberate)\n'
        )
        self._drift_repo(rules)
        raw = (self.root / "design/prove_rules.yaml").read_text(encoding="utf-8")
        self.assertIn("release-check: allow", raw)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_allow_on_a_check_without_one_refuses_the_ruleset(self):
        self._drift_repo(
            "checks:\n"
            "  catalogs:\n"
            '    allow: ["user_mod.py|helper_token"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "prove-rules-unusable")

    def _many_drift_repo(self, count: int) -> None:
        write(
            self.root,
            "lib_mod.py",
            "def helper_token():\n    return 1\n\n\ndef keep_me():\n    return 2\n",
        )
        for i in range(count):
            write(
                self.root,
                f"user_{i:02d}.py",
                "import lib_mod\n\n\nVALUE = lib_mod.helper_token()\n",
            )
        self.commit()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")

    def test_verdict_line_states_the_findings_count(self):
        # Issue #2126: the total stands on the verdict line — the
        # line every render of the umbrella preserves — so a
        # reader can always tell whether they hold the whole set.
        self._many_drift_repo(5)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "check diff-drift: FAIL (5 finding(s))" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_findings_arrive_whole_at_the_whole_body_budget(self):
        # Issue #2126: at the default contract budget the served
        # render slices an over-budget umbrella — a check's
        # finding lines carry no verdict word, so they stand in
        # the omitted middle and curing the served slice reveals
        # a disjoint next one. At the whole-body budget the
        # dispatchers serve `prove prove` at, the same body
        # arrives whole.
        import io
        import tempfile

        from gameright.core import contract, outputstore

        self._many_drift_repo(40)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        judged = [ln for ln in found.lines if "DRIFT" in ln]
        self.assertEqual(len(judged), 40)

        def serve(**budget):
            stream = io.StringIO()
            with tempfile.TemporaryDirectory() as logs:
                store = outputstore.OutputStore(
                    Path(logs) / outputstore.STORE_DIRNAME
                )

                def body(out):
                    out.extend(found.lines)
                    return found.status, found.fields

                contract.run(
                    body, stream=stream, store=store,
                    label="prove prove", **budget,
                )
            return stream.getvalue()

        sliced = serve()
        self.assertLess(
            len([ln for ln in sliced.splitlines() if "DRIFT" in ln]), 40
        )
        self.assertIn("line(s) omitted (stdout budget)", sliced)
        whole = serve(
            max_lines=contract.WHOLE_BODY_MAX_LINES,
            max_bytes=contract.WHOLE_BODY_MAX_BYTES,
        )
        self.assertEqual(
            len([ln for ln in whole.splitlines() if "DRIFT" in ln]), 40
        )
        self.assertNotIn("line(s) omitted", whole)


if __name__ == "__main__":
    unittest.main()
