from __future__ import annotations
from domainorderkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.signal import (domainconsume, domainorder,
                              domainread, domainschema,
                              domainshadow, domainwrite)


class DomainOrderShapeTests(unittest.TestCase):
    """The machinery's form, no server: the term
    vocabulary is the board's colon form, the
    mechanics reading honours the record's field
    line and defaults to the specimen's mechanic,
    and the module's imports carry no journal, no
    GitHub reader, and no writer — the order reads
    the domain tables alone and authors nothing."""

    def test_the_term_vocabulary_is_the_boards_colon_form(self):
        self.assertEqual(domainorder.ORDER_LABEL, "house-order")
        self.assertEqual(domainorder.POOL_PREFIX, "pool:")
        self.assertEqual(domainorder.SCOPE_PREFIX, "scope:")
        self.assertEqual(domainorder.EXCEPT_PREFIX, "except:")
        self.assertEqual(domainorder.LIFT_PREFIX, "lift:")

    def test_mechanics_reads_the_records_field_line(self):
        self.assertEqual(
            domainorder.mechanics_of(
                "The order.\n\nMechanics: immediate\n"),
            "immediate")
        self.assertEqual(
            domainorder.mechanics_of("Mechanics: finish-current"),
            "finish-current")

    def test_mechanics_defaults_to_the_specimens_mechanic(self):
        self.assertEqual(
            domainorder.mechanics_of("no field line stands"),
            "finish-current")
        self.assertEqual(
            domainorder.mechanics_of("Mechanics: sideways"),
            "finish-current")
        self.assertEqual(domainorder.mechanics_of(""), "finish-current")

    def test_imports_carry_no_journal_and_no_writer(self):
        source = Path(domainorder.__file__).read_text(encoding="utf-8")
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "domainwrite", "domainread"):
            self.assertNotIn(absent, whole)
