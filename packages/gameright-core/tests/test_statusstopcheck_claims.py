from statusstopcheckkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.statusstopcheck import run_stop_check
from statusstopcheckkit import (
    NOW,
    WORKFLOW_ENFORCING,
    classify_record,
    gates_record,
    queue_rows,
    state_doc,
    write_record,
    write_tree,
)


def run(root: Path, data, **kwargs):
    kwargs.setdefault("now", NOW)
    record = write_record(root, data)
    return run_stop_check(record, root, **kwargs)


class GatesClaimTests(unittest.TestCase):
    def test_read_and_render_agreeing_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(root, gates_record())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")

    def test_a_gate_reading_on_does_not_stand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), gate="on")
            found, section = run(root, gates_record())
        self.assertEqual(found.status, "FAIL")
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("read-not-stood-down", kinds)

    def test_a_render_still_enforcing_does_not_stand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), workflow=WORKFLOW_ENFORCING)
            found, section = run(root, gates_record())
        self.assertEqual(found.status, "FAIL")
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("render-not-stood-down", kinds)


class ClassifyClaimTests(unittest.TestCase):
    def test_the_list_covering_its_header_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(root, classify_record())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")

    def test_a_kind_the_header_names_unclaimed_narrows_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            data = classify_record(kinds={"words": ["docs/"]})
            found, section = run(root, data)
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("claim-narrows-header", kinds)

    def test_a_pattern_the_list_omits_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            data = classify_record()
            data["stand_downs"][0]["claims"][0]["kinds"][
                "generated surfaces"
            ].append("design/baseline-records/")
            found, section = run(root, data)
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("list-omits-named-kind", kinds)


class RouteClaimTests(unittest.TestCase):
    def record(self, invocations):
        return {
            "stand_downs": [
                {
                    "subject": "A derivation stood down",
                    "act": "GR #2212, 2026-12-22",
                    "claims": [
                        {
                            "class": "route",
                            "derivation": "the journal read",
                            "invocations": invocations,
                        }
                    ],
                }
            ]
        }

    def test_no_surface_invoking_it_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, _section = run(
                root, self.record(["gameright signal journal-read"])
            )
        self.assertEqual(found.status, "PASS")

    def test_a_surface_still_invoking_it_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            extra = Path(tmp) / "cron-body.md"
            extra.write_text(
                "run: gameright signal journal-read --all\n",
                encoding="utf-8",
            )
            found, section = run(
                root,
                self.record(["gameright signal journal-read"]),
                surfaces=(extra,),
            )
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("route-still-runs", kinds)


class RecordLevelTests(unittest.TestCase):
    def test_a_missing_record_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, section = run_stop_check(
                Path(tmp) / "nope.json", Path(tmp), now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_an_empty_record_is_defective_never_an_empty_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found, section = run(root, {"stand_downs": []})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")

    def test_an_uncited_act_is_a_defect(self):
        data = gates_record()
        data["stand_downs"][0]["act"] = "in the chat"
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(root, data)
        kinds = [
            defect["kind"]
            for defect in section["stand_downs"][0]["defects"]
        ]
        self.assertIn("uncited-act", kinds)


if __name__ == "__main__":
    unittest.main()
