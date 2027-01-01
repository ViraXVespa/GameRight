"""``gameright.core.statusdoors`` database-form tests
(GR #3064): the composed read of the design database's
routes family — typed rows for the doors, the database's
own current fact records for the fact-only sections —
its triple (the DSN resolves, the database answers, the
family stands populated), the consumers' database-first
combination rule, the claim machinery's declared doors,
and routes.yaml's naming in verify-generated's read.
Pure: the designdb layer is stubbed at the guarded
import's seam, every other fixture is text in this file.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import statusclaimtext, statusdoors
from gameright.core.commitrender import verify_generated
from gameright.core.statusdoors import axis as axis_module
from gameright.core.statusdoors import reads

REPO = reads.DESIGN_INSTANCE_REPO
OTHER_REPO = "ViraXVespa/DepthDriver"

FAMILY = {
    "doors": [
        {
            "door": "signal",
            "piece": 12,
            "file": "design/signal.md",
            "read_when": "the signaling module",
            "systems": ["gameright-signal", "journal"],
            "jobs": [
                {
                    "job": "chain-record",
                    "path": "design/signal-chain-record.md",
                },
                {
                    "job": "domain-serve",
                    "path": "design/signal-domain-serve.md",
                },
            ],
        },
        {
            "door": "docs",
            "piece": 13,
            "file": "design/docs.md",
            "read_when": "the documentation",
            "systems": [],
            "jobs": [],
        },
    ]
}

SNAPSHOT = {
    "pieces": [
        {"id": 7, "path": "design/routes.yaml"},
        {"id": 9, "path": "design/other.md"},
    ],
    "facts": [
        {
            "piece_id": 7,
            "key": "doorless_systems",
            "record": ["root suite"],
            "ordinal": 0,
        },
        {"piece_id": 7, "key": "version", "record": 1, "ordinal": 0},
        {"piece_id": 9, "key": "version", "record": 99, "ordinal": 0},
    ],
    "statements": [],
}

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| gameright-signal — the signal system | `packages/gameright-signal/src/` |
| root suite | `tests/` |
"""


class _DesignDbError(Exception):
    pass


class _FakeConn:
    def close(self):
        pass


class _FakeStore:
    DesignDbError = _DesignDbError

    def __init__(self, snapshot=None, dsn_error=None):
        self._snapshot = SNAPSHOT if snapshot is None else snapshot
        self._dsn_error = dsn_error

    def resolve_dsn(self):
        if self._dsn_error is not None:
            raise _DesignDbError(self._dsn_error)
        return "postgresql://example.invalid/db"

    def connect(self, dsn):
        return _FakeConn()

    def read_snapshot(self, conn):
        return self._snapshot


class _FakeRoutes:
    def __init__(self, family=None):
        self._family = FAMILY if family is None else family

    def read_routes(self, conn):
        return self._family


def layer(family=None, snapshot=None, dsn_error=None):
    return (
        _FakeRoutes(family),
        _FakeStore(snapshot, dsn_error),
        "",
    )


class _FakeCodemap:
    """The codemap family's read surface (GR #3065): the
    composed text from the typed rows, or None where the
    family stands unpopulated."""

    def __init__(self, text=CODEMAP):
        self._text = text

    def composed_text(self, conn):
        return self._text


def codemap_layer(text=CODEMAP):
    return (_FakeCodemap(text), _FakeStore(), "")


class ComposedReadTests(unittest.TestCase):
    def test_the_map_composes_from_rows_and_fact_records(self):
        with mock.patch.object(reads, "_designdb_layer", return_value=layer()):
            routes, note = reads.read_routes_database(REPO)
        self.assertEqual(note, "")
        self.assertIsNotNone(routes)
        door = routes["doors"]["signal"]
        self.assertEqual(door["file"], "design/signal.md")
        self.assertEqual(door["read_when"], "the signaling module")
        self.assertEqual(
            door["systems"], ["gameright-signal", "journal"]
        )
        self.assertEqual(
            door["jobs"],
            {
                "chain-record": "design/signal-chain-record.md",
                "domain-serve": "design/signal-domain-serve.md",
            },
        )
        # The fact-only sections come from the routes
        # piece's own fact records — doorless_systems
        # among them — and no other piece's records leak.
        self.assertEqual(routes["doorless_systems"], ["root suite"])
        self.assertEqual(routes["version"], 1)
        door_map = statusdoors.DoorMap(routes, None)
        self.assertEqual(sorted(door_map.doors), ["docs", "signal"])
        self.assertEqual(
            door_map.doors["signal"]["jobs"],
            ("chain-record", "domain-serve"),
        )

    def test_the_provenance_names_the_database(self):
        # The interim form (GR #3065): the codemap family
        # stands unpopulated at this seam, so the rows ride
        # the GitHub leg and the provenance carries its sha.
        def fake_file(repo, path):
            if path.endswith("code-map-rows.md"):
                return None, None, True
            return CODEMAP, "blobsha", True

        with mock.patch.object(
            reads, "_designdb_layer", return_value=layer()
        ), mock.patch.object(
            reads,
            "_designdb_codemap_layer",
            return_value=codemap_layer(None),
        ), mock.patch.object(reads, "_github_file", side_effect=fake_file):
            door_map, provenance, note = reads.read_map_database(REPO)
        self.assertEqual(note, "")
        self.assertEqual(provenance["source"], "database")
        self.assertEqual(provenance["codemap_sha"], "blobsha")
        self.assertIsNotNone(door_map.rows)

    def test_another_repo_carries_no_map_here(self):
        consulted = []

        def spy():
            consulted.append(True)
            return layer()

        with mock.patch.object(reads, "_designdb_layer", side_effect=spy):
            routes, note = reads.read_routes_database(OTHER_REPO)
            door_map, provenance, map_note = reads.read_map_database(
                OTHER_REPO
            )
        self.assertEqual((routes, note), (None, ""))
        self.assertEqual((door_map, provenance, map_note), (None, None, ""))
        self.assertEqual(consulted, [])

    def test_a_missing_layer_is_a_plain_words_note(self):
        with mock.patch.object(
            reads,
            "_designdb_layer",
            return_value=(
                None,
                None,
                "the design database read layer "
                "(gameright-doc) is not installed",
            ),
        ):
            routes, note = reads.read_routes_database(REPO)
        self.assertIsNone(routes)
        self.assertIn("gameright-doc", note)

    def test_an_unresolved_dsn_is_a_plain_words_note(self):
        with mock.patch.object(
            reads,
            "_designdb_layer",
            return_value=layer(dsn_error="No design database is named."),
        ):
            routes, note = reads.read_routes_database(REPO)
        self.assertIsNone(routes)
        self.assertIn("No design database is named.", note)

    def test_an_unpopulated_family_composes_nothing(self):
        with mock.patch.object(
            reads,
            "_designdb_layer",
            return_value=layer(family={"doors": []}),
        ):
            routes, note = reads.read_routes_database(REPO)
        self.assertIsNone(routes)
        self.assertIn("unpopulated", note)


class CodemapLegTests(unittest.TestCase):
    """The rows leg of the database map read (GR #3065):
    composed from the typed tables where the codemap
    family stands populated — provenance {source:
    database} whole, no GitHub read riding the leg — and
    the standing GitHub leg where it does not."""

    def test_the_rows_come_from_the_tables(self):
        def no_github(repo, path):  # pragma: no cover - a call is the failure
            raise AssertionError(f"GitHub read on the database leg: {path}")

        with mock.patch.object(
            reads, "_designdb_layer", return_value=layer()
        ), mock.patch.object(
            reads, "_designdb_codemap_layer", return_value=codemap_layer()
        ), mock.patch.object(reads, "_github_file", side_effect=no_github):
            door_map, provenance, note = reads.read_map_database(REPO)
        self.assertEqual(note, "")
        self.assertEqual(provenance, {"source": "database"})
        self.assertIsNotNone(door_map.rows)
        slugs = [r.slug for r in door_map.rows]
        self.assertIn("gameright-signal", slugs)

    def test_an_unpopulated_family_rides_the_github_leg(self):
        def fake_file(repo, path):
            if path.endswith("code-map-rows.md"):
                return None, None, True
            return CODEMAP, "blobsha", True

        with mock.patch.object(
            reads, "_designdb_layer", return_value=layer()
        ), mock.patch.object(
            reads,
            "_designdb_codemap_layer",
            return_value=codemap_layer(None),
        ), mock.patch.object(reads, "_github_file", side_effect=fake_file):
            door_map, provenance, note = reads.read_map_database(REPO)
        self.assertEqual(note, "")
        self.assertEqual(provenance["source"], "database")
        self.assertEqual(provenance["codemap_sha"], "blobsha")
        self.assertIsNotNone(door_map.rows)


class DeclaredDoorsTests(unittest.TestCase):
    def test_the_database_form_answers(self):
        with mock.patch.object(reads, "_designdb_layer", return_value=layer()):
            doors, note = statusclaimtext.declared_doors(REPO)
        self.assertEqual(note, "")
        self.assertEqual(doors, {"docs", "signal"})

    def test_the_checkout_render_answers_where_configured(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp)
            (checkout / "design").mkdir()
            (checkout / "design" / "routes.yaml").write_text(
                "version: 1\n"
                "doors:\n"
                "  alpha:\n"
                "    file: design/alpha.md\n"
                "    jobs:\n"
                "      one: design/alpha-one.md\n",
                encoding="utf-8",
            )
            doors, note = statusclaimtext.declared_doors(
                OTHER_REPO, checkout
            )
        self.assertEqual(note, "")
        self.assertEqual(doors, {"alpha"})

    def test_neither_standing_is_a_plain_words_refusal(self):
        doors, note = statusclaimtext.declared_doors(OTHER_REPO)
        self.assertIsNone(doors)
        self.assertIn("no design database stands", note)


class SectionAxisTests(unittest.TestCase):
    def _inputs(self):
        door_map = statusdoors.DoorMap(
            {
                "doors": {
                    "signal": {
                        "file": "design/signal.md",
                        "jobs": {
                            "chain-record": (
                                "design/signal-chain-record.md"
                            )
                        },
                    }
                },
                "doorless_systems": [],
            },
            None,
        )
        records = {"issues": [], "prs": []}
        section = {
            "issues": {"new": [], "closed": []},
            "prs": {"merged": [], "open": []},
        }
        return door_map, records, section

    def test_the_database_form_is_read_first(self):
        door_map, records, section = self._inputs()
        github = mock.Mock(
            return_value=(None, None, "github must not answer")
        )
        with mock.patch.object(
            axis_module,
            "read_map_database",
            return_value=(door_map, {"source": "database"}, ""),
        ), mock.patch.object(axis_module, "read_map_github", github):
            axis, note = axis_module.section_axis(
                Path("."), None, REPO, "github", records, section
            )
        self.assertEqual(note, "")
        self.assertEqual(axis["map"]["source"], "database")
        github.assert_not_called()

    def test_the_github_transport_answers_where_no_database_stands(self):
        door_map, records, section = self._inputs()
        with mock.patch.object(
            axis_module,
            "read_map_database",
            return_value=(None, None, "no database stands"),
        ), mock.patch.object(
            axis_module,
            "read_map_github",
            return_value=(door_map, {"source": "github"}, ""),
        ) as github:
            axis, note = axis_module.section_axis(
                Path("."), None, REPO, "github", records, section
            )
        self.assertEqual(note, "")
        self.assertEqual(axis["map"]["source"], "github")
        github.assert_called_once_with(REPO)


class PacketDbAxisTests(unittest.TestCase):
    def test_the_packet_axis_composes_from_the_database(self):
        # The standing production configuration (the main
        # requester, read mode db): the axis answers from
        # the design database even where no routes document
        # stands landed — the documents composition is the
        # fallback, not the read.
        from gameright.core.statuspacket import roadmapdb

        composed = {
            "doors": {
                "signal": {
                    "file": "design/signal.md",
                    "read_when": "the signaling module",
                    "systems": ["gameright-signal"],
                    "jobs": {
                        "chain-record": (
                            "design/signal-chain-record.md"
                        )
                    },
                }
            },
            "doorless_systems": ["root suite"],
        }
        documents = [{"path": "design/code-map.md", "body": CODEMAP}]
        records = {
            "issues": [
                {
                    "number": 5,
                    "body": "Row: none — door:signal\n",
                    "state": "OPEN",
                }
            ],
            "prs": [],
        }
        section = {
            "issues": {"new": [{"number": 5}], "closed": []},
            "prs": {"merged": [], "open": []},
        }
        with mock.patch.object(
            statusdoors,
            "read_routes_database",
            return_value=(composed, ""),
        ):
            axis, problem = roadmapdb._db_axis(
                REPO, documents, records, section
            )
        self.assertEqual(problem, "")
        self.assertIsNotNone(axis)
        self.assertEqual(axis["map"]["source"], "database")
        self.assertIn("signal", axis["counts"])
        self.assertEqual(
            section["issues"]["new"][0]["address"], "signal"
        )


class VerifyGeneratedNamingTests(unittest.TestCase):
    def test_routes_yaml_is_named_publish_rendered_not_judged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            (tree / "design").mkdir()
            (tree / "design" / "routes.yaml").write_text(
                "version: 1\n", encoding="utf-8"
            )
            subprocess.run(
                ["git", "-C", str(tree), "init", "-q"], check=True
            )
            subprocess.run(
                ["git", "-C", str(tree), "add", "-A"], check=True
            )
            subprocess.run(
                [
                    "git", "-C", str(tree),
                    "-c", "user.name=Fixture",
                    "-c", "user.email=fixture@localhost",
                    "commit", "-q", "-m", "Fixture",
                ],
                check=True,
            )
            found = verify_generated(tree)
        self.assertEqual(found.status, "PASS", found.lines)
        report = "\n".join(found.lines)
        self.assertIn(
            "publish-rendered: design/routes.yaml", report
        )
        self.assertIn("design-render --check", report)


if __name__ == "__main__":
    unittest.main()
