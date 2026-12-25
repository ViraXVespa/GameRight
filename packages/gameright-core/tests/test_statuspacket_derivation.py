from statuspacketkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import BLOB_SHA, DERIVE_BOARD_ISSUES, DERIVE_ROADMAP_SOURCE, EndlessGh, LATER, NOW_ISO, ROADMAP_SOURCE, T0, WINDOW_ROADMAP_SOURCE, WindowedGhApi, clean_gh, derive_gh, github_api, github_gh, issue, make_tree, read_state, run_packet, seed_state


class PacketDerivationTests(unittest.TestCase):
    """Issue #264 at the packet level: in github read mode the
    roadmap section's counts are derived from the same run's
    issue read, and the summary line carries the derivation's
    own line next to the provenance — a non-derived figure is
    named source-state where it is printed, never silently
    covered by the `github main@<sha>` beside it."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def _summary(self, found):
        return next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )

    def test_github_mode_derives_from_the_runs_issue_read(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, derive_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["total"], 4)
        self.assertEqual(roadmap["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            roadmap["derivation"],
            {
                "state": "live",
                "changed": [
                    "landed-piece", "half-piece", "open-piece",
                    "pen-piece",
                ],
            },
        )
        summary = self._summary(found)
        self.assertIn("roadmap 1 of 4 done (25%)", summary)
        self.assertIn("— github main@1a8e1eddb513", summary)
        self.assertIn(
            "state derived live from GitHub issues: 4 item(s) "
            "differ from the source's stored status "
            "(landed-piece, half-piece, open-piece, pen-piece)",
            summary,
        )

    def test_github_mode_partial_read_labels_the_figure_source_state(self):
        board = [rec for rec in DERIVE_BOARD_ISSUES if rec["number"] != 14]
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, derive_gh(board), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        # Stored counts stand (open-piece done, pen not done)…
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["holding_pen"], {"items": 1, "done": 0})
        # …and the section + the line both name them underived.
        self.assertEqual(roadmap["derivation"]["state"], "source-state")
        self.assertIn(
            "item open-piece (issue 14)", roadmap["derivation"]["reason"]
        )
        summary = self._summary(found)
        self.assertIn("— github main@1a8e1eddb513", summary)
        self.assertIn("state NOT derived:", summary)
        self.assertIn(
            "source-state, UNMEASURED against the board", summary
        )

    def test_checkout_mode_labels_the_figure_source_state(self):
        checkout = self.root / "checkout"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            DERIVE_ROADMAP_SOURCE, encoding="utf-8"
        )
        self._write_config(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n"
        )
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["derivation"]["state"], "source-state")
        summary = self._summary(found)
        self.assertIn("state NOT derived:", summary)
        self.assertIn(
            "source-state, UNMEASURED against the board", summary
        )


class PacketWindowTests(unittest.TestCase):
    """Issue #876: the repo read's list window. A `gh` list
    call answers the newest `--limit` records; the packet's
    read once stood on a single 1000-record window, so on a
    repo past 1000 issues every older cited issue was silently
    absent from the board and the roadmap derivation degraded
    as though the issue did not exist. The read now grows its
    window until a short read proves the set whole — and a
    window that never comes back short is a problem, never a
    partial board."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def test_cited_issue_beyond_the_list_window_is_still_read(self):
        # 1005 issues: the opening window (1000) surfaces only
        # #6..#1005, so old-piece's citation (#3, closed) stands
        # below the window's floor on the first read.
        board = [
            issue(n, state="CLOSED", closed="2026-01-11T00:00:00Z")
            if n == 3 else issue(n)
            for n in range(1, 1006)
        ]
        gh = WindowedGhApi(
            issues={"acme/widgets": board},
            prs={"acme/widgets": []},
            api=github_api(WINDOW_ROADMAP_SOURCE),
        )
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(
            roadmap["derivation"],
            {"state": "live", "changed": ["old-piece"]},
        )
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["total"], 2)
        # The window grew: the first read filled it exactly, so
        # the read was made again with a wider window, and the
        # section's counts stand on the whole set.
        self.assertEqual(gh.limits["issue"], [1000, 4000])
        self.assertEqual(section["issues"]["remaining_open"], 1004)

    def test_window_that_never_comes_back_short_is_a_problem(self):
        gh = EndlessGh()
        with mock.patch.object(found, "_gh", gh), mock.patch.object(
            statuspacket.ghseam, "_gh_on_path", lambda: True
        ), mock.patch.object(statuspacket.roadmapread, "_LIST_WINDOW_CEILING", 4000):
            _section, problem, states = statuspacket._read_repo(
                "acme/widgets", None
            )
        self.assertIn("still fills a 4000-record window", problem)
        self.assertIn("cannot prove it covers the repo whole", problem)
        self.assertEqual(states, {})
