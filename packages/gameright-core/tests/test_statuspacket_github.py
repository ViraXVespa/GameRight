from statuspacketkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import BLOB_SHA, DERIVE_BOARD_ISSUES, DERIVE_ROADMAP_SOURCE, EndlessGh, LATER, NOW_ISO, ROADMAP_SOURCE, T0, WINDOW_ROADMAP_SOURCE, WindowedGhApi, clean_gh, derive_gh, github_api, github_gh, issue, make_tree, read_state, run_packet, seed_state


class GithubRoadmapTests(unittest.TestCase):
    """Issue #216: with `read: github` the roadmap comes from the
    repo's default branch on GitHub — a stale local checkout
    cannot freeze the numbers — with the source named in the
    section's provenance, and a failed GitHub read holding the
    watermark like any failed read."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def _stale_checkout(self):
        checkout = self.root / "stale"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        return checkout

    def _summary(self, found):
        return next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )

    def test_github_mode_reads_the_roadmap_and_names_its_source(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 2)
        self.assertEqual(roadmap["total"], 3)
        self.assertEqual(roadmap["percent"], 67)
        self.assertEqual(
            roadmap["github"], {"ref": "main", "sha": BLOB_SHA}
        )
        self.assertNotIn("checkout", roadmap)
        self.assertNotIn("notes", section)
        self.assertIn(
            "— github main@1a8e1eddb513", self._summary(found)
        )
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_github_mode_never_consults_a_stale_checkout(self):
        # The issue's acceptance case: the wired checkout carries
        # the OLD roadmap (50%); GitHub carries the current one
        # (67%). The packet must report GitHub's numbers.
        checkout = self._stale_checkout()
        self._write_config(
            "read: github\ncheckouts:\n  acme/widgets: "
            + str(checkout) + "\n"
        )
        found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertNotIn("checkout", section["roadmap"])
        self.assertTrue(
            any("not used" in n for n in section["notes"]), section
        )

    def test_no_roadmap_on_github_omits_the_section_silently(self):
        api = {
            "repos/acme/widgets": {"default_branch": "main"},
            "repos/acme/widgets/contents/design": [
                {"name": "index.md", "type": "file"}
            ],
        }
        self._write_config("read: github\n")
        _found, packet = run_packet(
            self.root, github_gh(api), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertNotIn("notes", section)
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_failed_github_read_degrades_and_holds_the_watermark(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, github_gh({}), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["advanced"], 0)
        (section,) = packet["repos"]
        # The issue/PR read still landed; only the roadmap degraded.
        self.assertEqual(section["issues"]["remaining_open"], 3)
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("roadmap not read" in n for n in section["notes"]),
            section,
        )
        self.assertTrue(
            any("watermark did not move" in line for line in found.lines),
            found.lines,
        )
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], T0)  # unmoved

    def test_read_override_flips_a_checkout_config_for_one_run(self):
        checkout = self._stale_checkout()
        self._write_config(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertIn("checkout", section["roadmap"])
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"],
            read_override="github", now=LATER,
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertIn("github", section["roadmap"])

    def test_read_override_back_to_checkout(self):
        checkout = self._stale_checkout()
        self._write_config(
            "read: github\ncheckouts:\n  acme/widgets: "
            + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"],
            read_override="checkout",
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertIn("checkout", section["roadmap"])
        self.assertNotIn("notes", section)

    def test_profile_read_source(self):
        self._write_config(
            "requesters:\n  hub:\n    read: github\n    repos:\n"
            "      - acme/widgets\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), requester="hub"
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertIn("github", section["roadmap"])

    def test_per_repo_read_map_mixes_sources(self):
        checkout = self._stale_checkout()
        self._write_config(
            "read:\n  default: checkout\n  acme/widgets: github\n"
            "checkouts:\n  acme/widgets: " + str(checkout)
            + "\n  acme/gadgets: " + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(),
            repos_override=["acme/widgets", "acme/gadgets"],
        )
        sections = {s["repo"]: s for s in packet["repos"]}
        widgets = sections["acme/widgets"]["roadmap"]
        self.assertEqual(widgets["percent"], 67)
        self.assertIn("github", widgets)
        gadgets = sections["acme/gadgets"]["roadmap"]
        self.assertEqual(gadgets["percent"], 50)
        self.assertIn("checkout", gadgets)

    def test_bad_read_value_refuses(self):
        tmp, root = make_tree({"design/status.yaml": "read: banana\n"})
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(
            root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)

    def test_bad_per_repo_read_value_refuses(self):
        tmp, root = make_tree(
            {"design/status.yaml": "read:\n  acme/widgets: banana\n"}
        )
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(
            root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)
