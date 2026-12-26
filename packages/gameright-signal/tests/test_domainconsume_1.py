from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)


class DomainConsumeShapeTests(unittest.TestCase):
    """The layer's form, no server: the channels are
    the design's two, the imports carry no GitHub
    reader and no journal, and no consumer's form
    carries the journal layer's cursor or its poll."""

    def test_channels_are_the_designs_two(self):
        self.assertEqual(
            domainconsume.BoardRouter.CHANNELS,
            (domainconsume.DOMAIN, domainconsume.CLAIMS),
        )
        self.assertEqual(domainconsume.DOMAIN, "gameright_domain")
        self.assertEqual(domainconsume.CLAIMS, "gameright_claims")
        for cls in (domainconsume.DomainReconciler,
                    domainconsume.WiringConsumer,
                    domainconsume.RefillConsumer):
            self.assertEqual(cls.CHANNELS, (domainconsume.DOMAIN,))

    def test_imports_carry_no_reader_and_no_journal(self):
        source = "".join(piece.read_text(encoding="utf-8") for piece in sorted(Path(domainconsume.__file__).parent.glob("*.py")))
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "router", "reconciler", "typedstore"):
            self.assertNotIn(absent, whole)

    def test_no_cursor_no_delta_vocabulary(self):
        source = "".join(piece.read_text(encoding="utf-8") for piece in sorted(Path(domainconsume.__file__).parent.glob("*.py")))
        for absent in ("from_seq", "def follow(", "subscribe("):
            self.assertNotIn(absent, source)
