"""The packet's digest (issue #2723): a digest written beside
every packet, carrying the report's ordinary read — the counts,
the door block, the roadmap's headline, the named exceptions —
while the packet stands whole as the record.

The build specimens run through the kit's fixture gh, as the
family's do; the derivation specimens read planted packet
dicts, the standing artifact's shape in miniature. No specimen
runs a live packet: the derivation is a pure function, and a
build over fixtures proves the write."""
import json
import unittest
from pathlib import Path
from statuspacketkit import (
    CONFIG,
    NOW,
    clean_gh,
    make_tree,
    run_packet,
    seed_state,
)
from gameright.core import statuspacket
from gameright.core.statuspacket import digest_for_packet


def _planted_packet():
    """A packet dict in the standing artifact's shape: one read
    repo with a door block, misses and a source-state roadmap;
    one failed repo; a tool standing behind."""
    return {
        "kind": statuspacket.PACKET_KIND,
        "version": 1,
        "requester": "main",
        "mode": "rolling",
        "generated_at": "2026-01-16T12:00:00Z",
        "clocks": {"deadline": {"state": "none-declared"}},
        "tool": {
            "package": "gameright",
            "version": "0.3.9",
            "published": "0.4.0",
            "releases_behind": 1,
            "state": "behind",
        },
        "posture": {"source_control": "github", "read_only": False},
        "repos": [
            {
                "repo": "acme/widgets",
                "read": "ok",
                "window": {
                    "since": "2026-01-10T00:00:00Z",
                    "until": "2026-01-16T12:00:00Z",
                    "baseline": False,
                },
                "issues": {
                    "new": [{"number": 7, "title": "New one", "address": ""}],
                    "closed": [],
                    "new_count": 1,
                    "closed_count": 0,
                    "remaining_open": 4,
                },
                "prs": {
                    "merged": [{"number": 9, "title": "Merged", "address": ""}],
                    "open": [],
                    "merged_count": 1,
                    "open_count": 0,
                },
                "doors": {
                    "map": {"source": "db"},
                    "counts": {
                        "doc": {
                            "new_issues": 1,
                            "closed_issues": 0,
                            "open_issues": 2,
                            "merged_prs": 1,
                            "open_prs": 0,
                        }
                    },
                    "unaddressed": {
                        "new_issues": 0,
                        "closed_issues": 0,
                        "open_issues": 2,
                        "merged_prs": 0,
                        "open_prs": 0,
                    },
                    "misses": [
                        {"issue": 41, "kind": "door", "names": "supply"},
                        {"issue": 42, "kind": "row", "names": "supply"},
                        {"issue": 43, "kind": "door", "names": "router"},
                    ],
                },
                "roadmap": {
                    "mode": "pillars",
                    "done": 3,
                    "total": 5,
                    "percent": 60,
                    "holding_pen": {"items": 1, "done": 1},
                    "stretch": {"items": 0, "done": 0, "phase": False},
                    "derivation": {
                        "state": "source-state",
                        "reason": "a long prose reason that does not ride",
                    },
                },
            },
            {
                "repo": "acme/broken",
                "read": "failed",
                "problem": "db read for acme/broken: no design documents",
            },
        ],
        "claims": {"ledger": ["a body the digest names but never carries"]},
    }


class DigestDerivationTests(unittest.TestCase):
    def test_digest_carries_the_reports_read_and_not_the_item_lists(self):
        digest = digest_for_packet(_planted_packet(), packet_bytes=78453)
        self.assertEqual(digest["kind"], statuspacket.DIGEST_KIND)
        self.assertEqual(digest["packet_bytes"], 78453)
        repo = digest["repos"][0]
        self.assertEqual(
            repo["issues"], {"new": 1, "closed": 0, "remaining_open": 4}
        )
        self.assertEqual(repo["prs"], {"merged": 1, "open": 0})
        # The door block rides whole — the report's By Door
        # block renders from it.
        self.assertEqual(repo["doors"]["counts"]["doc"]["open_issues"], 2)
        self.assertEqual(repo["doors"]["source"], "db")
        # The misses ride as count and distinct names, never rows.
        self.assertEqual(
            repo["doors"]["misses"],
            {"count": 3, "names": ["supply", "router"]},
        )
        # The roadmap's headline rides; the derivation's prose
        # does not — its state does.
        self.assertEqual(repo["roadmap"]["percent"], 60)
        self.assertEqual(
            repo["roadmap"]["derivation"], {"state": "source-state"}
        )
        self.assertNotIn("reason", json.dumps(repo["roadmap"]))

    def test_exceptions_name_the_failures_a_report_carries(self):
        digest = digest_for_packet(_planted_packet())
        kinds = {(e["repo"], e["kind"]) for e in digest["exceptions"]}
        self.assertIn(("acme/broken", "read-failed"), kinds)
        self.assertIn(("acme/widgets", "roadmap-not-derived"), kinds)
        self.assertIn((None, "tool-behind"), kinds)
        failed = next(
            e for e in digest["exceptions"] if e["kind"] == "read-failed"
        )
        self.assertIn("no design documents", failed["detail"])

    def test_caller_sections_are_named_by_presence_and_size_only(self):
        digest = digest_for_packet(_planted_packet())
        self.assertEqual(set(digest["sections"]), {"claims"})
        body = json.dumps(digest)
        self.assertNotIn("a body the digest names but never carries", body)

    def test_a_live_derivation_and_a_current_tool_raise_no_exceptions(self):
        packet = _planted_packet()
        packet["repos"][0]["roadmap"]["derivation"] = {
            "state": "live",
            "changed": [],
        }
        packet["repos"] = packet["repos"][:1]
        packet["tool"]["releases_behind"] = 0
        digest = digest_for_packet(packet)
        self.assertEqual(digest["exceptions"], [])


class DigestWriteTests(unittest.TestCase):
    def test_rolling_run_writes_the_digest_beside_the_packet(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"default": {"acme/widgets": "2026-01-10T00:00:00Z"}})
        found, packet = run_packet(
            root, clean_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        packet_path = root / statuspacket.ROLLING_REL
        digest_path = root / "status-packet-digest.json"
        self.assertTrue(packet_path.is_file())
        self.assertTrue(digest_path.is_file())
        self.assertEqual(found.fields["digest"], str(digest_path))
        digest = json.loads(digest_path.read_text(encoding="utf-8"))
        self.assertEqual(digest["kind"], statuspacket.DIGEST_KIND)
        self.assertEqual(
            digest["packet_bytes"], len(packet_path.read_bytes())
        )
        section = packet["repos"][0]
        repo = digest["repos"][0]
        self.assertEqual(repo["issues"]["new"], section["issues"]["new_count"])
        self.assertEqual(
            repo["issues"]["closed"], section["issues"]["closed_count"]
        )
        self.assertEqual(
            repo["issues"]["remaining_open"],
            section["issues"]["remaining_open"],
        )
        self.assertEqual(repo["prs"]["merged"], section["prs"]["merged_count"])
        self.assertEqual(repo["prs"]["open"], section["prs"]["open_count"])
        # The digest is far under the packet it stands beside.
        self.assertLess(
            len(digest_path.read_bytes()), len(packet_path.read_bytes())
        )

    def test_archive_run_writes_a_stamped_digest_beside_its_packet(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"hub": {"acme/widgets": "2026-01-10T00:00:00Z"}})
        found, _packet = run_packet(root, clean_gh(), requester="hub")
        self.assertEqual(found.status, "PASS")
        packet_path = Path(found.fields["packet"])
        digest_path = Path(found.fields["digest"])
        self.assertEqual(digest_path.parent, packet_path.parent)
        self.assertEqual(
            digest_path.name,
            packet_path.stem + "-digest.json",
        )
        self.assertTrue(digest_path.is_file())

    def test_dry_run_writes_neither_packet_nor_digest(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"default": {"acme/widgets": "2026-01-10T00:00:00Z"}})
        found, _packet = run_packet(
            root, clean_gh(), repos_override=["acme/widgets"], dry_run=True
        )
        self.assertFalse((root / statuspacket.ROLLING_REL).exists())
        self.assertFalse((root / "status-packet-digest.json").exists())
        self.assertEqual(found.fields["packet"], "")
        self.assertNotIn("digest", found.fields)


if __name__ == "__main__":
    unittest.main()
