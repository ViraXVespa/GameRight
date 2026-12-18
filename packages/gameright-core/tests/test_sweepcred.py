"""The sweep's credential-shaped class (issue #999):
its own matcher, fenced from the prose corpus — the
shapes fire on credential-shaped material, benign prose
fires nothing, and the fence holds both ways (no corpus
entry becomes a class pattern; no class shape enters
the prose corpus).

Every specimen value is synthetic or a published
example — structurally right, materially false. No real
credential stands in this file, and a lead never
carries a whole match: the masked form is all a finding
ever shows.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import sweepcore, sweepcred

# AWS's own documented example access key: published as
# an example, not a credential.
AWS_EXAMPLE = "AKIAIOSFODNN7EXAMPLE"
GITHUB_TOKEN = "ghp_0123456789abcdefghijklmnopqrstuvwxyz"
SLACK_TOKEN = "xoxb-000000000000-FAKEFAKEFAKE"
# The jwt.io example token: published as an example.
JWT_EXAMPLE = (
    "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0"
    ".dozjgNryP4J3jVmNHl0w5N_XgL0n3AAA"
)
ENTROPY_RUN = "qWeRtY1uI3oP5aB3dF6hJ9kL2mN5pQ8rS1tV4wX7y"
EMPTY_SHA1 = "da39a3ee5e6b4b0d3255bfef95601890afd80709"

GRANT = "You have my blanket approval for the Lantern archive."
CORPUS = f"grant\t{GRANT}\nrecord\tblanket approval for the Lantern archive\n"
PATTERNS, PROBLEM = sweepcore.parse_patterns(CORPUS)
assert not PROBLEM


def shapes(text):
    return [lead.shape for lead in sweepcred.find_leads(text)]


class ShapeTests(unittest.TestCase):
    def test_aws_access_key(self):
        self.assertEqual(shapes(f"the key is {AWS_EXAMPLE} ok"), ["aws-access-key"])

    def test_github_token(self):
        self.assertEqual(shapes(f"token: {GITHUB_TOKEN}"), ["github-token"])

    def test_slack_token(self):
        self.assertEqual(shapes(f"slack {SLACK_TOKEN} here"), ["slack-token"])

    def test_private_key_header(self):
        self.assertEqual(shapes("-----BEGIN RSA PRIVATE KEY-----\n"), ["private-key"])
        self.assertEqual(shapes("-----BEGIN PRIVATE KEY-----\n"), ["private-key"])

    def test_jwt(self):
        self.assertEqual(shapes(f"auth {JWT_EXAMPLE} done"), ["jwt"])

    def test_credential_assignment_with_a_mixed_value(self):
        self.assertEqual(
            shapes('api_key = "FAKE0EXAMPLE1KEY23456789"'), ["credential-assignment"]
        )

    def test_high_entropy_run(self):
        self.assertEqual(shapes(f"blob {ENTROPY_RUN} end"), ["high-entropy"])

    def test_a_named_format_claims_its_span_over_the_entropy_shape(self):
        text = f"qWeRtY1uI3oPx{AWS_EXAMPLE}zX2cV4bN6mK8jH"
        self.assertEqual(shapes(text), ["aws-access-key"])

    def test_leads_stand_in_text_order_with_their_lines(self):
        text = f"first line\nsecond {SLACK_TOKEN}\nthird {AWS_EXAMPLE}\n"
        leads = sweepcred.find_leads(text)
        self.assertEqual(
            [(lead.shape, lead.line) for lead in leads],
            [("slack-token", 2), ("aws-access-key", 3)],
        )


class BenignTests(unittest.TestCase):
    def test_plain_prose_fires_nothing(self):
        text = (
            "The desk swept the surfaces and queued the rest for judgement.\n"
            "Nothing in this paragraph is shaped like a credential at all.\n"
        )
        self.assertEqual(shapes(text), [])

    def test_a_commit_sha_is_hex_and_never_a_lead(self):
        self.assertEqual(shapes(f"fixed in {EMPTY_SHA1} yesterday"), [])

    def test_a_uuid_fires_nothing(self):
        self.assertEqual(shapes("id 123e4567-e89b-12d3-a456-426614174000 stands"), [])

    def test_a_password_phrase_is_not_an_assignment(self):
        self.assertEqual(shapes("the password is correcthorsebatterystaple, obviously"), [])
        self.assertEqual(shapes("password: correcthorsebatterystaple"), [])

    def test_a_long_lowercase_word_fires_nothing(self):
        self.assertEqual(shapes("antidisestablishmentarianism floccinaucinihilipilification"), [])


class MaskingTests(unittest.TestCase):
    def test_a_lead_shows_only_the_head_and_the_length(self):
        (lead,) = sweepcred.find_leads(f"token: {GITHUB_TOKEN}")
        self.assertTrue(lead.masked.startswith("ghp_"))
        self.assertIn(str(len(GITHUB_TOKEN)), lead.masked)
        self.assertNotIn(GITHUB_TOKEN, lead.masked)
        self.assertLess(len(lead.masked), len(GITHUB_TOKEN))


class FenceTests(unittest.TestCase):
    def test_corpus_content_is_not_a_class_pattern(self):
        # The prose corpus's own literals are prose: the
        # class matcher fires nothing on them.
        self.assertEqual(shapes(f"{GRANT}\n"), [])

    def test_an_invented_corpus_literal_teaches_the_class_nothing(self):
        # A corpus author invents a token-shaped literal;
        # a *different* string of the same invented shape
        # is no lead — the class's shapes are shipped, not
        # learned from the corpus.
        self.assertEqual(shapes("the desk wrote token-ZYXWVUTS in a comment"), [])

    def test_class_shapes_are_not_in_the_prose_corpus(self):
        # The prose matcher, over credential-shaped
        # material, finds only its literals: nothing.
        text = f"leaked {GITHUB_TOKEN} and {AWS_EXAMPLE}\n"
        self.assertEqual(sweepcore.find_hits(text, PATTERNS), [])

    def test_the_class_name_is_the_grammars_known_class(self):
        self.assertIn(sweepcred.CLASS_NAME, sweepcore.CLASSES)


if __name__ == "__main__":
    unittest.main()
