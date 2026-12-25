from statuspacketkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import ROADMAP_SOURCE, _git, clean_gh, make_git_checkout, make_tree, run_packet


class RoadmapReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        self.checkout = self.root / "checkout"
        (self.checkout / "design").mkdir(parents=True)

    def _config_with_checkout(self, target):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            "checkouts:\n  acme/widgets: " + target + "\n", encoding="utf-8"
        )

    def test_section_from_configured_checkout(self):
        (tree_path(self.checkout, "design/roadmap.yaml")).write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        self._config_with_checkout(str(self.checkout))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertIn("roadmap", section)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertNotIn("notes", section)

    def test_no_roadmap_file_omits_section_and_note(self):
        self._config_with_checkout(str(self.checkout))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertNotIn("notes", section)

    def test_no_checkout_configured_is_a_note(self):
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("no local checkout" in n for n in section["notes"]),
            section,
        )

    def test_missing_checkout_directory_is_a_note(self):
        self._config_with_checkout(str(self.root / "not-there"))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("not a directory" in n for n in section["notes"]), section
        )


class CheckoutProvenanceTests(unittest.TestCase):
    """Issue #171: a roadmap section names the checkout copy it
    was read from — HEAD, branch, and whether the roadmap file
    itself has uncommitted changes — so a stale copy wired into
    checkouts: is visible in the packet, not hidden by a PASS."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)

    def _packet_for(self, checkout):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n",
            encoding="utf-8",
        )
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        summary = next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )
        return section, summary

    def test_clean_git_checkout_reports_head_branch_and_clean(self):
        repo, head = make_git_checkout(self.root)
        prov = statuspacket._checkout_provenance(repo)
        self.assertEqual(
            prov,
            {
                "versioned": True, "head": head, "branch": "main",
                "roadmap_dirty": False,
            },
        )
        section, summary = self._packet_for(repo)
        self.assertEqual(section["roadmap"]["checkout"], prov)
        self.assertIn(f"— checkout main@{head}, clean", summary)

    def test_dirty_scope_is_the_roadmap_file_not_the_tree(self):
        repo, _head = make_git_checkout(self.root)
        # Unrelated work in progress does not stale the roadmap.
        (repo / "other.txt").write_text("wip\n", encoding="utf-8")
        prov = statuspacket._checkout_provenance(repo)
        self.assertFalse(prov["roadmap_dirty"])
        # The roadmap file itself carrying uncommitted changes does.
        source = tree_path(repo, "design/roadmap.yaml")
        source.write_text(
            source.read_text(encoding="utf-8") + "\n# edited\n",
            encoding="utf-8",
        )
        prov = statuspacket._checkout_provenance(repo)
        self.assertTrue(prov["roadmap_dirty"])
        section, summary = self._packet_for(repo)
        self.assertTrue(section["roadmap"]["checkout"]["roadmap_dirty"])
        self.assertIn("roadmap file has uncommitted changes", summary)

    def test_detached_head_reports_no_branch(self):
        repo, head = make_git_checkout(self.root)
        _git(repo, "checkout", head)
        prov = statuspacket._checkout_provenance(repo)
        self.assertEqual(prov["head"], head)
        self.assertIsNone(prov["branch"])
        self.assertFalse(prov["roadmap_dirty"])
        _section, summary = self._packet_for(repo)
        self.assertIn(f"— checkout detached@{head}, clean", summary)

    def test_non_git_folder_is_unversioned_and_still_reads(self):
        checkout = self.root / "plain"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        self.assertEqual(
            statuspacket._checkout_provenance(checkout),
            {"versioned": False},
        )
        section, summary = self._packet_for(checkout)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertEqual(
            section["roadmap"]["checkout"], {"versioned": False}
        )
        self.assertIn("— checkout unversioned", summary)

    def test_failed_probe_degrades_to_unknown_not_a_failed_section(self):
        checkout = self.root / "broken-git"
        (checkout / "design").mkdir(parents=True)
        (checkout / ".git").mkdir()  # a .git that no probe can read
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        prov = statuspacket._checkout_provenance(checkout)
        self.assertTrue(prov["versioned"])
        self.assertIsNone(prov["head"])
        self.assertIsNone(prov["branch"])
        self.assertIsNone(prov["roadmap_dirty"])
        section, summary = self._packet_for(checkout)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertEqual(section["roadmap"]["checkout"], prov)
        self.assertIn("— checkout provenance unknown", summary)
