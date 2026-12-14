"""The verification-evidence records (issue #526,
design §2.3; incorporation slice 4): the claims
grammar (units, the map-moving vocabulary, the
evidence block in its dress forms), the judging
(a rendered record at full strength, a flag record
labelled weak permanently, an unrecorded claim, a
malformed block, a figure the substrate's re-read
disagrees with, a provenance that does not resolve,
a substrate this machine cannot reach), the
section's states (sound, weakened, defective,
unverified — never a pass over an empty universe),
and the handler's source resolution (--claims, the
configured claims: list, the checkpoint default,
and the refusal when nothing is named).

No test touches the live coordination tree, the
live boards, or the network: GitHub reads go
through the module's ``_gh_json`` seam, patched
here, and every claims source is a temporary file."""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusverify
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusverify import (
    parse_claims,
    run_verify_check,
    split_units,
)

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)

ISSUE_URL = "https://github.com/ViraXVespa/GameRight/issues/526"
ISSUE_PATH = "repos/ViraXVespa/GameRight/issues/526"
PULL_URL = "https://github.com/ViraXVespa/GameRight/pull/530"
PULL_PATH = "repos/ViraXVespa/GameRight/pulls/530"


def fake_gh(bodies):
    def _fake(*args):
        return bodies.get(args[-1])

    return _fake


CLOSED_ISSUE_GH = fake_gh({ISSUE_PATH: {"state": "closed"}})
MERGED_PULL_GH = fake_gh(
    {PULL_PATH: {"state": "closed", "merged_at": "2026-12-13T18:25:00Z"}}
)
NO_GH = fake_gh({})


def claim_text(
    lead="The gate stands verified against the live registry.",
    *,
    substrate=None,
    evidence=None,
    provenance=None,
    figure=None,
    bold=False,
):
    lines = [f"- {lead}"]
    fields = [
        ("substrate", substrate),
        ("evidence", evidence),
        ("provenance", provenance),
        ("figure", figure),
    ]
    for key, value in fields:
        if value is None:
            continue
        label = f"**{key}:**" if bold else f"{key}:"
        lines.append(f"  {label} {value}")
    return "\n".join(lines) + "\n"


def rendered_issue_claim(**overrides):
    values = {
        "substrate": f"the board at {ISSUE_URL}",
        "evidence": "rendered",
        "provenance": "read through gh by the desk, 2026-12-13T21:00:00Z",
        "figure": "closed",
    }
    values.update(overrides)
    return claim_text(**values)


class GrammarTests(unittest.TestCase):
    def test_units_split_on_bullets_headings_and_fences(self):
        text = (
            "# A heading that mentions nothing\n\n"
            "- The first claim stands verified.\n"
            "- The second claim is live.\n\n"
            "A paragraph claim: the build is green.\n\n"
            "```\n- verified inside a fence is no claim\n```\n"
        )
        units = split_units(text)
        self.assertEqual(len(units), 3)
        claims = parse_claims("s", text)
        self.assertEqual(len(claims), 3)

    def test_a_unit_with_no_map_moving_word_is_no_claim(self):
        claims = parse_claims("s", "- The desk met at noon.\n")
        self.assertEqual(claims, [])

    def test_the_block_parses_in_its_dress_forms(self):
        claims = parse_claims("s", rendered_issue_claim(bold=True))
        block = claims[0]["block"]
        self.assertEqual(block["kind"], "rendered")
        self.assertIn("526", block["substrate"])
        self.assertEqual(block["figure"], "closed")

    def test_the_kind_is_the_values_first_word(self):
        claims = parse_claims(
            "s",
            claim_text(
                substrate="x", evidence="flag read (a counter)",
                provenance="read 2026-12-13",
            ),
        )
        self.assertEqual(claims[0]["block"]["kind"], "flag")


class JudgeTests(unittest.TestCase):
    def run_check(self, text, gh=CLOSED_ISSUE_GH, extra_files=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        source = root / "claims.md"
        source.write_text(text, encoding="utf-8")
        for name, body in (extra_files or {}).items():
            (root / name).write_text(body, encoding="utf-8")
        with mock.patch.object(statusverify, "_gh_json", gh):
            return run_verify_check([source], root, now=NOW)

    def test_a_rendered_record_passes_at_full_strength(self):
        found, section = self.run_check(rendered_issue_claim())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["strong"], 1)
        self.assertTrue(
            any("agrees with the substrate" in line for line in found.lines)
        )

    def test_a_flag_record_is_weak_labelled_permanently(self):
        text = rendered_issue_claim(evidence="flag")
        found, section = self.run_check(text)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "weakened")
        self.assertEqual(section["counts"]["weak"], 1)
        self.assertEqual(section["counts"]["strong"], 0)
        self.assertTrue(any("WEAK" in line for line in found.lines))
        self.assertTrue(
            any("never presents as a rendered-state witness" in line
                for line in found.lines)
        )
        # The label derives from the record's own kind:
        # a second run over the same record labels it
        # again — it is never silently upgraded.
        found2, section2 = self.run_check(text)
        self.assertEqual(section2["state"], "weakened")
        self.assertEqual(section2["counts"]["weak"], 1)

    def test_an_unrecorded_claim_is_a_named_defect(self):
        found, section = self.run_check(
            "- The pool is drained and the work landed.\n"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("UNRECORDED" in line for line in found.lines)
        )

    def test_a_partial_block_is_malformed(self):
        found, section = self.run_check(
            claim_text(
                substrate=f"the board at {ISSUE_URL}",
                evidence="rendered",
            )
        )
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("MALFORMED" in line and "provenance" in line
                for line in found.lines)
        )

    def test_an_unknown_evidence_kind_is_malformed(self):
        found, section = self.run_check(
            rendered_issue_claim(evidence="vibes")
        )
        self.assertEqual(section["state"], "defective")
        self.assertTrue(any("MALFORMED" in line for line in found.lines))

    def test_a_figure_the_substrate_denies_disagrees(self):
        found, section = self.run_check(
            rendered_issue_claim(figure="open")
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("DISAGREES" in line for line in found.lines)
        )

    def test_a_pull_figure_reads_merged_from_the_reread(self):
        text = claim_text(
            "The signal gate PR stands merged.",
            substrate=f"the pull at {PULL_URL}",
            evidence="rendered",
            provenance="read through gh by the desk, 2026-12-13",
            figure="merged",
        )
        found, section = self.run_check(text, gh=MERGED_PULL_GH)
        self.assertEqual(section["state"], "sound")

    def test_a_provenance_with_no_instant_does_not_resolve(self):
        found, section = self.run_check(
            rendered_issue_claim(provenance="read through gh by the desk")
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unresolved"], 1)

    def test_a_substrate_gh_cannot_read_does_not_resolve(self):
        found, section = self.run_check(rendered_issue_claim(), gh=NO_GH)
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unresolved"], 1)

    def test_a_file_substrate_is_reread_in_the_tree(self):
        text = claim_text(
            "The registry file stands verified.",
            substrate="file:gates.md",
            evidence="rendered",
            provenance="read from disk by the desk, 2026-12-13",
        )
        found, section = self.run_check(
            text, extra_files={"gates.md": "# gates\n"}
        )
        self.assertEqual(section["state"], "sound")

    def test_an_unreachable_substrate_is_unreached_not_passed(self):
        text = claim_text(
            "The walk on her laptop stands verified.",
            substrate="the Author's screen, walked by hand",
            evidence="rendered",
            provenance="walked by the desk, 2026-12-13",
        )
        found, section = self.run_check(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unreached"], 1)

    def test_a_flag_read_over_an_unreached_substrate_is_not_weak(self):
        # No rendered read exists for the check to
        # reach, so the weakness rule does not bite —
        # the kind stands labelled and the claim is
        # unreached, never dressed as either kind of
        # strength.
        text = claim_text(
            "The walk on her laptop stands verified.",
            substrate="the Author's screen, walked by hand",
            evidence="flag",
            provenance="walked by the desk, 2026-12-13",
        )
        found, section = self.run_check(text)
        self.assertEqual(section["counts"]["weak"], 0)
        self.assertEqual(section["counts"]["unreached"], 1)
        self.assertTrue(
            any("a flag read" in line for line in found.lines)
        )

    def test_no_claims_is_unverified_never_a_pass(self):
        found, section = self.run_check("- The desk met at noon.\n")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("empty universe" in line for line in found.lines)
        )

    def test_a_missing_source_is_unverified_never_a_pass(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        found, section = run_verify_check(
            [root / "absent.md"], root, now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "verify-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusverify.verify_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", claims=[])
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_command_is_registered_and_read_only(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "verify-check")
        self.assertFalse(mcp.command_writes(command, {}))

    def test_the_claims_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "batch.md"
            source.write_text(rendered_issue_claim(), encoding="utf-8")
            with mock.patch.object(
                statusverify, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(
                        root=str(root), claims=[str(source)]
                    )
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_configured_claims_list_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "claims:\n  - the-batch.md\n", encoding="utf-8"
            )
            (root / "the-batch.md").write_text(
                rendered_issue_claim(), encoding="utf-8"
            )
            with mock.patch.object(
                statusverify, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(root=str(root))
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["claims"], 1)

    def test_the_checkpoint_is_the_default_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "checkpoint: the-checkpoint.md\n", encoding="utf-8"
            )
            (root / "the-checkpoint.md").write_text(
                rendered_issue_claim(), encoding="utf-8"
            )
            with mock.patch.object(
                statusverify, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(root=str(root))
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["sources"], 1)

    def test_no_source_named_anywhere_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, lines = self.dispatch(
                self.base_args(root=tmp)
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-claims-source")
        self.assertTrue(any("refused" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
