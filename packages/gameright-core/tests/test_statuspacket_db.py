from statuspacketkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core.doclayout import tree_path
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.registry import Context, Registry
from statuspacketkit import NOW_ISO, T0, _DB_READ_AT, _db_success_records, make_tree, read_stamps, read_state, run_packet, seed_state


class DbReadTests(unittest.TestCase):
    """Issue #1845: the packet's db read counts the window from
    the prepared views. The reader is injected, so the test
    never opens PostgreSQL and never calls gh."""

    def setUp(self):
        self.tmp, self.root = make_tree({"design/status.yaml": (
                "read: db\n"
                "db:\n"
                "  deployment: \"C:/not/a/deployment\"\n"
            ),
        })
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _run(self, reader, gh=None):
        if gh is None:
            def gh(*_args):
                raise AssertionError("gh was called on a db read")
        with mock.patch.object(statuspacket.dbrecords, "_db_reader", reader):
            return run_packet(
                self.root, gh, repos_override=["acme/widgets"],
            )

    def test_window_roadmap_and_doors_come_from_the_views(self):
        seen = []

        def reader(deployment, repo):
            seen.append((deployment, repo))
            return _db_success_records()

        found, packet = self._run(reader)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(seen, [("C:/not/a/deployment", "acme/widgets")])
        self.assertEqual(found.fields["stamps_reused"], 0)
        text = "\n".join(found.lines)
        self.assertIn(
            "db gameright_signal@2026-01-16T12:00:01Z", text,
        )
        self.assertIn("by door:", text)
        (section,) = packet["repos"]
        self.assertEqual(section["read"], "ok")
        self.assertEqual(section["db"]["database"], "gameright_signal")
        self.assertEqual(section["db"]["read_at"], _DB_READ_AT)
        issues = section["issues"]
        self.assertEqual([e["number"] for e in issues["new"]], [2])
        self.assertEqual([e["number"] for e in issues["closed"]], [3])
        self.assertEqual(issues["remaining_open"], 3)
        prs = section["prs"]
        self.assertEqual([e["number"] for e in prs["merged"]], [10])
        self.assertEqual([e["number"] for e in prs["open"]], [11, 13])
        self.assertEqual(section["roadmap"]["derivation"]["state"], "live")
        self.assertEqual(
            section["roadmap"]["derivation"]["changed"], ["only-piece"],
        )
        self.assertEqual(section["doors"]["map"]["source"], "db")
        self.assertGreaterEqual(
            section["doors"]["counts"]["status"]["new_issues"], 1,
        )
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], NOW_ISO,
        )
        self.assertEqual(read_stamps(self.root), {})

    def test_a_missing_moment_fails_named_and_ignores_the_stamp(self):
        path = tree_path(self.root, "design/status-watermarks.json")
        state = json.loads(path.read_text(encoding="utf-8"))
        state["version"] = 3
        state["roadmaps"] = {
            "default": {
                "acme/widgets": {"done": 999, "total": 999, "percent": 999},
            },
        }
        state["stamps"] = {
            "default": {
                "acme/widgets": {
                    "open_total": 999,
                    "section": {
                        "issues": {"remaining_open": 999},
                        "roadmap": {"done": 999, "total": 999, "percent": 999},
                    },
                },
            },
        }
        path.write_text(json.dumps(state), encoding="utf-8")

        def reader(_deployment, _repo):
            records = _db_success_records()
            records["issues"][2]["closed_at"] = None
            return records

        found, packet = self._run(reader)
        self.assertEqual(found.status, "INFO")
        rendered = "\n".join(found.lines) + json.dumps(packet)
        self.assertIn("no closed_at", rendered)
        self.assertNotIn("999", rendered)
        self.assertEqual(found.fields["stamps_reused"], 0)
        self.assertEqual(packet["repos"][0]["read"], "failed")
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], T0,
        )

    def test_an_empty_document_listing_fails_named(self):
        def reader(_deployment, _repo):
            records = _db_success_records()
            records["documents"] = []
            return records

        found, packet = self._run(reader)
        self.assertEqual(found.status, "INFO")
        rendered = "\n".join(found.lines)
        self.assertIn("standing_status_documents", rendered)
        self.assertIn("no design documents", rendered)
        self.assertEqual(packet["repos"][0]["read"], "failed")
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], T0,
        )

    def test_routes_not_landed_fails_named(self):
        def reader(_deployment, _repo):
            records = _db_success_records()
            records["documents"] = [
                doc for doc in records["documents"]
                if doc["path"] != "design/routes.yaml"
            ]
            return records

        found, packet = self._run(reader)
        self.assertEqual(found.status, "INFO")
        rendered = "\n".join(found.lines)
        self.assertIn("design/routes.yaml", rendered)
        self.assertIn(
            "has not landed in standing_status_documents", rendered,
        )
        self.assertEqual(packet["repos"][0]["read"], "failed")
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], T0,
        )

    def test_the_read_choice_names_db(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("packet", "report", "populate"):
            command = registry.get("status", name)
            read = next(arg for arg in command.args if arg.name == "read")
            self.assertIn("db", read.choices)
            self.assertIn("never falls back to a stamp", read.help)


if __name__ == "__main__":
    unittest.main()
