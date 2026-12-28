from __future__ import annotations
import importlib
import pkgutil
import unittest
from pathlib import Path
from gameright.signal import domainread
from gameright.signal.domainread import (
    condition_responses,
    panel_views_board,
    wake_route_declare,
)
from gameright.signal.domainread.wake_route_declare import WakeRoute


class WakeRouteCompositionTests(unittest.TestCase):
    """GR #2468's specimens, entry 12: the wake
    view's routing CASE composes at view-build
    from the wake_route_* modules' declarations
    (GR #2207's ledger, entry 12) — no hand-kept
    CASE stands. These specimens pin the
    composition the view's consumers trust: every
    declared branch stands in the composed CASE
    in its declared order, discovery loses no
    family's routes, and a misdeclared branch
    refuses at the composition."""

    def test_every_family_module_stands_discovered(self):
        package = importlib.import_module("gameright.signal.domainread")
        declared = 0
        for info in pkgutil.iter_modules(package.__path__):
            if not info.name.startswith("wake_route_"):
                continue
            if info.name == "wake_route_declare":
                continue
            module = importlib.import_module(
                f".{info.name}", package.__name__)
            declared += len(module.ROUTES)
        routes = panel_views_board._discover_routes()
        self.assertEqual(len(routes), declared)
        self.assertEqual(
            [route.order for route in routes],
            list(range(1, declared + 1)))

    def test_the_composed_case_carries_each_branch_in_order(self):
        view = dict(panel_views_board._PANEL_VIEW_PART_1)[
            "standing_wake_entries"]
        routes = panel_views_board._discover_routes()
        self.assertEqual(
            view.count("\n           WHEN "), len(routes))
        at = -1
        for route in routes:
            first_line = "           " + route.sql.split("\n")[0]
            found = view.find(first_line, at + 1)
            self.assertGreater(found, at, route.sql[:40])
            at = found

    def test_a_duplicate_place_refuses(self):
        with self.assertRaises(ValueError):
            panel_views_board._compose_routes((
                WakeRoute(1, "WHEN e.kind = 'a' THEN 1"),
                WakeRoute(1, "WHEN e.kind = 'b' THEN 2"),
            ))

    def test_a_skipped_place_refuses(self):
        with self.assertRaises(ValueError):
            panel_views_board._compose_routes((
                WakeRoute(1, "WHEN e.kind = 'a' THEN 1"),
                WakeRoute(3, "WHEN e.kind = 'b' THEN 2"),
            ))

    def test_a_branch_without_its_when_refuses(self):
        with self.assertRaises(ValueError):
            panel_views_board._compose_routes((
                WakeRoute(1, "e.kind = 'a' THEN 1"),
            ))


class ConditionResponsesRenderTests(unittest.TestCase):
    """GR #2468's specimens, entry 13: the
    noticing doc's set enumeration stands as a
    rendered block composed from the condition
    branches' declared postures (GR #2207's
    ledger, entry 13). The pin: the committed
    block in design/signal-reconciler-condition-
    responses.md equals the render — a condition
    landing that changes the set re-renders the
    block in its own act, or this specimen reds."""

    def test_the_docs_block_is_the_render(self):
        root = Path(__file__).resolve().parents[3]
        doc = (root / "design"
               / "signal-reconciler-condition-responses.md"
               ).read_text()
        begin = doc.index(condition_responses.BEGIN)
        end = (doc.index(condition_responses.END)
               + len(condition_responses.END))
        self.assertEqual(
            doc[begin:end], condition_responses.responses_block())

    def test_the_render_names_every_declared_kind(self):
        block = condition_responses.responses_block()
        for branch in domainread.conditions_sql.CONDITION_BRANCHES:
            self.assertIn(branch.kind, block)


if __name__ == "__main__":
    unittest.main()
