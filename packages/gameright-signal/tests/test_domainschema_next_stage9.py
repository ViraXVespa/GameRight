from __future__ import annotations
import importlib
import pkgutil
import re
import unittest
from gameright.signal.domainschema import ddl, migrations
from gameright.signal.domainschema import apply as schema_apply


class TablesCompositionTests(unittest.TestCase):
    """GR #2468's specimens, entry 14 (the tables):
    TABLES composes by discovery from the
    tables_* modules' declared parts, in their
    declared standing order (GR #2207's ledger,
    entry 14) — no hand-kept composition line
    stands. These specimens pin the composition
    the schema's consumers trust: the composed
    tables are the parts concatenated in declared
    order, read independently here, and a part
    lost from the order refuses at the
    composition."""

    def _parts_independently(self):
        package = importlib.import_module(
            "gameright.signal.domainschema")
        found = {}
        for info in pkgutil.iter_modules(package.__path__):
            if not info.name.startswith("tables_"):
                continue
            module = importlib.import_module(
                f".{info.name}", package.__name__)
            for name, value in vars(module).items():
                match = re.fullmatch(r"_TABLES_PART_(\d+)", name)
                if match is not None:
                    found[int(match.group(1))] = value
        return found

    def test_tables_are_the_parts_in_declared_order(self):
        found = self._parts_independently()
        expected = tuple(
            spec for place in sorted(found)
            for spec in found[place])
        self.assertEqual(ddl.TABLES, expected)

    def test_a_skipped_place_refuses(self):
        with self.assertRaises(ValueError):
            ddl._compose_tables({0: (), 2: ()})


class MigrationTailCompositionTests(unittest.TestCase):
    """GR #2468's specimens, entry 14 (the
    migrations tail): the carried-forward
    migrations stand as per-landing fragment
    modules (migrations_*), each declaring its
    landing order and its statements, and the
    tail composes by discovery in declared order
    — no migration's tuple or composition line
    stands in apply.py or migrations.py. These
    specimens pin the tail the schema applies:
    the composed tail is the fragments in
    declared order, read independently here; two
    fragments declaring one order refuse at the
    composition; and SCHEMA_STATEMENTS carries
    the composed tail as its carried-forward
    segment, the surface seed behind it."""

    def _fragments_independently(self):
        package = importlib.import_module(
            "gameright.signal.domainschema")
        found = []
        for info in pkgutil.iter_modules(package.__path__):
            if not info.name.startswith("migrations_"):
                continue
            module = importlib.import_module(
                f".{info.name}", package.__name__)
            found.append((module.ORDER, module.STATEMENTS))
        return found

    def test_the_tail_is_the_fragments_in_declared_order(self):
        found = self._fragments_independently()
        expected = tuple(
            statement
            for _order, statements in sorted(found)
            for statement in statements)
        self.assertEqual(migrations.MIGRATION_TAIL, expected)

    def test_a_duplicate_order_refuses(self):
        with self.assertRaises(ValueError):
            migrations._compose_tail(((1, ("a",)), (1, ("b",))))

    def test_the_statements_carry_the_composed_tail(self):
        statements = schema_apply.SCHEMA_STATEMENTS
        tail = migrations.MIGRATION_TAIL
        self.assertTrue(tail)
        at = statements.index(tail[0])
        self.assertEqual(statements[at:at + len(tail)], tail)
        from gameright.signal.domainschema.tables_surfaces import (
            _SURFACE_SEED,
            _TYPES_SEED,
        )
        seeds = _TYPES_SEED + _SURFACE_SEED
        self.assertEqual(
            statements[at + len(tail):at + len(tail) + len(seeds)],
            seeds)


if __name__ == "__main__":
    unittest.main()
