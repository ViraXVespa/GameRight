"""The row: label cache drift check (issue #522): the
record grammar and the family's precedence (body
first, then the first record-carrying comment), the
vocabulary read from a board's code-map, the drift
classes (disagreement, record-without-label,
label-without-record, multi-label, undeclared), the
out-of-scope silence, the unread board's unverified
verdict, and the handler's plain-words refusals.

Every GitHub read is fixture output injected by
patching the family's `gh` seam, as in
test_statusclaims. No test touches a live board."""
import base64
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statusrows
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusrows import (
    compute_section,
    find_record,
    issue_entry,
    parse_record,
    parse_vocabulary,
    run_rows_check,
)

NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=timezone.utc)

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| Core store & flow | `depthdriver/core/` |
| CLI | `depthdriver/cli/` |
| gameright-core — the CLI framework | `packages/gameright-core/` |
"""

VOCAB = {"core-store-flow", "cli", "gameright-core"}

CONFIG = """\
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
"""


def record_body(slug="core-store-flow", satellites=None):
    text = f"Row (predicted): {slug}\n"
    if satellites:
        text += f"Satellites: {satellites}\n"
    return text + "Basis: the filing pass.\n"


def issue(number, body="", comments=(), labels=()):
    return {
        "number": number,
        "body": body,
        "comments": [{"body": c} for c in comments],
        "labels": [{"name": name} for name in labels],
    }


class FakeGh:
    """The seams' fixture: open-issue reads by repo, and
    the contents API for a board's code-map and its
    design listing. A repo mapped to None in `issues`
    answers the JSON null, as a failed read parses; a
    repo absent from `codemaps` answers no content, and
    its design listing follows `design_listings`."""

    def __init__(self, issues=None, codemaps=None, design_listings=None):
        self.issues = issues or {}
        self.codemaps = codemaps or {}
        self.design_listings = design_listings or {}

    def __call__(self, *args):
        verb = args[0]
        if verb == "issue":
            repo = args[args.index("--repo") + 1]
            data = self.issues.get(repo, [])
            return json.dumps(data)
        if verb == "api":
            path = args[1]
            repo = path.split("/")[1] + "/" + path.split("/")[2]
            if path.endswith("contents/design/code-map.md"):
                text = self.codemaps.get(repo)
                if text is None:
                    return json.dumps({"message": "Not Found"})
                return json.dumps(
                    {
                        "content": base64.b64encode(
                            text.encode("utf-8")
                        ).decode("ascii")
                    }
                )
            if path.endswith("contents/design"):
                names = self.design_listings.get(repo)
                if names is None:
                    return json.dumps({"message": "Not Found"})
                return json.dumps([{"name": n} for n in names])
        return json.dumps(None)


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statusrows, "_gh_on_path", lambda: True),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def check_tree(config=CONFIG):
    return make_tree({"design/status.yaml": config})


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch = patched(gh)
    with gh_patch, path_patch:
        return run_rows_check(root, **kwargs)


def kinds(entry):
    return [finding["kind"] for finding in entry["findings"]]


class GrammarTests(unittest.TestCase):
    def test_a_predicted_record_parses_with_its_satellites(self):
        rec = parse_record(record_body(satellites="cli, ops"))
        self.assertEqual(rec["kind"], "row")
        self.assertEqual(rec["slug"], "core-store-flow")
        self.assertEqual(rec["satellites"], ("cli", "ops"))

    def test_a_none_record_parses_either_dash(self):
        for text in ("Row: none — door:docs\n", "Row: none - programme\n"):
            rec = parse_record(text)
            self.assertEqual(rec["kind"], "none")
            self.assertTrue(rec["reason"])

    def test_a_record_stands_anywhere_in_the_text(self):
        rec = parse_record("Some prose first.\n" + record_body())
        self.assertEqual(rec["slug"], "core-store-flow")

    def test_a_claim_comment_is_not_a_derivation_record(self):
        claim = (
            "/claim\nAgent: A desk — account acme\n"
            "Row: core-store-flow — batch: solo\nDate: 2026-12-13\n"
        )
        self.assertIsNone(parse_record(claim))

    def test_prose_without_a_record_parses_to_none(self):
        self.assertIsNone(parse_record("just some prose\n"))
        self.assertIsNone(parse_record(""))
        self.assertIsNone(parse_record(None))


class PrecedenceTests(unittest.TestCase):
    def test_the_body_record_wins_over_a_comment_record(self):
        rec = find_record(
            record_body("cli"),
            [record_body("core-store-flow")],
        )
        self.assertEqual(rec["slug"], "cli")
        self.assertEqual(rec["source"], "body")

    def test_the_first_record_carrying_comment_wins(self):
        rec = find_record(
            "no record here",
            ["plain comment", record_body("cli"),
             record_body("core-store-flow")],
        )
        self.assertEqual(rec["slug"], "cli")
        self.assertEqual(rec["source"], "comment")

    def test_no_record_anywhere_is_none(self):
        self.assertIsNone(find_record("prose", ["more prose"]))


class VocabularyTests(unittest.TestCase):
    def test_the_systems_table_derives_slugs(self):
        self.assertEqual(parse_vocabulary(CODEMAP), VOCAB)

    def test_a_text_without_the_table_has_no_vocabulary(self):
        self.assertIsNone(parse_vocabulary("# Notes\n\nno table\n"))
        self.assertIsNone(parse_vocabulary(""))
        self.assertIsNone(parse_vocabulary(None))


class IssueEntryTests(unittest.TestCase):
    def entry(self, **kwargs):
        kwargs.setdefault("number", 7)
        kwargs.setdefault("body", "")
        kwargs.setdefault("comments", [])
        kwargs.setdefault("label_names", [])
        kwargs.setdefault("vocabulary", VOCAB)
        return issue_entry(**kwargs)

    def test_agreement_record_and_matching_label(self):
        entry = self.entry(
            body=record_body(), label_names=["row:core-store-flow"]
        )
        self.assertEqual(entry["findings"], [])
        self.assertTrue(entry["in_scope"])

    def test_agreement_none_record_and_no_label(self):
        entry = self.entry(body="Row: none — programme\n")
        self.assertEqual(entry["findings"], [])
        self.assertTrue(entry["in_scope"])

    def test_disagreement_record_and_other_label(self):
        entry = self.entry(
            body=record_body(), label_names=["row:cli"]
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertIn("row:cli", entry["findings"][0]["detail"])
        self.assertIn("core-store-flow", entry["findings"][0]["detail"])

    def test_disagreement_none_record_and_a_label(self):
        entry = self.entry(
            body="Row: none — door:docs\n", label_names=["row:cli"]
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertIn("door:docs", entry["findings"][0]["detail"])

    def test_record_without_label(self):
        entry = self.entry(body=record_body())
        self.assertEqual(kinds(entry), ["record-without-label"])

    def test_label_without_record(self):
        entry = self.entry(label_names=["row:cli"])
        self.assertEqual(kinds(entry), ["label-without-record"])

    def test_multiple_labels_are_their_own_class(self):
        entry = self.entry(
            body=record_body(),
            label_names=["row:core-store-flow", "row:cli"],
        )
        self.assertEqual(kinds(entry), ["multi-label"])

    def test_multiple_labels_without_a_record_name_both_facts(self):
        entry = self.entry(label_names=["row:cli", "row:ops"])
        self.assertEqual(
            kinds(entry),
            ["multi-label", "label-without-record", "undeclared"],
        )

    def test_out_of_scope_silence(self):
        entry = self.entry(body="an ordinary issue body")
        self.assertEqual(entry["findings"], [])
        self.assertFalse(entry["in_scope"])

    def test_an_undeclared_record_slug_is_named(self):
        entry = self.entry(
            body=record_body("core-store"),
            label_names=["row:core-store"],
        )
        self.assertEqual(kinds(entry), ["undeclared", "undeclared"])

    def test_an_undeclared_label_slug_is_named(self):
        entry = self.entry(
            body=record_body(), label_names=["row:core-store"]
        )
        self.assertEqual(
            kinds(entry), ["disagreement", "undeclared"]
        )

    def test_no_vocabulary_no_undeclared_judgement(self):
        entry = self.entry(
            body=record_body("core-store"),
            label_names=["row:core-store"],
            vocabulary=None,
        )
        self.assertEqual(entry["findings"], [])

    def test_a_comment_record_governs_when_the_body_has_none(self):
        entry = self.entry(
            comments=[{"body": record_body("cli")}],
            label_names=["row:core-store-flow"],
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertEqual(entry["record"]["source"], "comment")


def board(repo, issues, verdict="read", vocabulary="read", problem=""):
    entry = {
        "repo": repo,
        "verdict": verdict,
        "issues": issues,
        "vocabulary": vocabulary,
    }
    if problem:
        entry["problem"] = problem
    return entry


class SectionTests(unittest.TestCase):
    def test_a_clean_board_passes(self):
        issues = [
            issue_entry(1, record_body(), [], ["row:core-store-flow"], VOCAB),
            issue_entry(2, "ordinary prose", [], [], VOCAB),
        ]
        section = compute_section([board("acme/widgets", issues)], NOW)
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["agreements"], 1)
        self.assertEqual(section["counts"]["in_scope"], 1)

    def test_drift_fails_the_section(self):
        issues = [issue_entry(1, record_body(), [], [], VOCAB)]
        section = compute_section([board("acme/widgets", issues)], NOW)
        self.assertEqual(section["state"], "drifted")
        self.assertEqual(section["counts"]["record-without-label"], 1)

    def test_an_unread_board_is_unverified_never_clean(self):
        unread = board(
            "acme/gadgets", [], verdict="unverified",
            vocabulary="unread", problem="gh read failed",
        )
        section = compute_section([unread], NOW)
        self.assertEqual(section["state"], "unverified")


class RunTests(unittest.TestCase):
    def test_a_clean_sweep_passes(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(1, body=record_body(),
                          labels=["row:core-store-flow"]),
                    issue(2, body="ordinary"),
                ],
                "acme/gadgets": [issue(3, body="Row: none — programme\n")],
            },
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(found.fields["in_scope"], 2)

    def test_drift_is_named_with_its_issue(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(9, body=record_body(), labels=["row:cli"])
                ],
                "acme/gadgets": [],
            },
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "drifted")
        self.assertTrue(
            any("#9" in line and "disagree" in line
                for line in found.lines)
        )

    def test_an_unread_board_fails_unverified(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": None},
            codemaps={"acme/widgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("unverified" in line for line in found.lines)
        )

    def test_a_board_without_a_codemap_names_its_vocabulary_absent(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(1, body=record_body("core-store"),
                          labels=["row:core-store"])
                ],
                "acme/gadgets": [],
            },
            codemaps={},
            design_listings={"acme/widgets": ["routes.yaml"]},
        )
        found, section = run_check(root, gh)
        widgets = section["repos"][0]
        self.assertEqual(widgets["vocabulary"], "absent")
        self.assertEqual(found.fields["undeclared"], 0)
        self.assertEqual(section["state"], "clean")

    def test_a_bad_config_refuses_in_plain_words(self):
        tmp, root = make_tree(
            {"design/status.yaml": "nonsense: [unclosed\n"}
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)
        self.assertTrue(
            any("did not run" in line for line in found.lines)
        )

    def test_an_empty_pool_refuses_in_plain_words(self):
        tmp, root = make_tree({"design/status.yaml": "mode: rolling\n"})
        self.addCleanup(tmp.cleanup)
        found, _section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")

    def test_the_run_writes_nothing_and_moves_no_watermark(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": []},
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, _section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            sorted(p.name for p in root.rglob("*") if p.is_file()),
            ["status.yaml"],
        )
        self.assertFalse(
            (root / "design" / "status-watermarks.json").exists()
        )


class HandlerTests(unittest.TestCase):
    def dispatch(self, args, gh):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "rows-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        gh_patch, path_patch = patched(gh)
        with gh_patch, path_patch:
            status, fields = statusrows.rows_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", repo=None)
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": []},
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        status, fields, _lines = self.dispatch(
            self.base_args(root=str(root), requester="hub"), gh
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clean")
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "rows-check")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
