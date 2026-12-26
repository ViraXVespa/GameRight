from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.signal import domainschema, domainwrite  # noqa: E402
from domainwritekit import REPO


class DomainWriteShapeTests(unittest.TestCase):
    """The denomination and the boundary, no server: the
    payloads are keys in the channels' own form, and the
    write side carries no outbound GitHub reader — the
    boundary law as an import fact."""

    def test_domain_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainwrite.domain_payload("issues", 7, f"{REPO}#1765"),
            '{"id":7,"key":"ViraXVespa/GameRight#1765","table":"issues"}',
        )

    def test_claim_payload_names_the_movement(self):
        self.assertEqual(
            domainwrite.claim_payload(REPO, 1765, "seat-a", "taken", 12.5),
            '{"action":"taken","at":12.5,"number":1765,'
            '"repo":"ViraXVespa/GameRight","worker":"seat-a"}',
        )

    def test_module_imports_no_outbound_reader(self):
        source = "".join(
            piece.read_text(encoding="utf-8")
            for piece in sorted(Path(domainwrite.__file__).parent.glob("*.py")))
        for forbidden in ("github_live", "ghaccess", "subprocess",
                          "GhGitHubSource", "urllib"):
            self.assertNotIn(forbidden, source)
