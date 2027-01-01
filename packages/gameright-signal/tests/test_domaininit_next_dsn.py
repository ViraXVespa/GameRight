from __future__ import annotations
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from gameright.signal import commands  # noqa: E402
from gameright.signal.domaininit import names_domain_database  # noqa: E402
from gameright.signal.setup import (  # noqa: E402
    DSN_ENV, discovered_dsn, env_file_dsn,
)


class NamesDomainDatabaseTests(unittest.TestCase):
    """The eligibility read (GR #3076): what a reference
    names, read from the reference alone — the package's
    standing classifier's verdict, never the driver's
    parser, so the answer stands the same whether or
    not psycopg stands in the install."""

    def test_uri_forms_name_the_domain_database(self):
        self.assertTrue(names_domain_database(
            "postgres://user@host:5432/domain"))
        self.assertTrue(names_domain_database(
            "postgresql://user@host/domain"))
        self.assertTrue(names_domain_database(
            "postgres://host:15432/domain?sslmode=disable"))

    def test_keyword_conninfo_names_the_domain_database(self):
        self.assertTrue(names_domain_database(
            "host=127.0.0.1 port=15432 dbname=domain"))
        self.assertTrue(names_domain_database(
            "dbname=domain user=signal"))

    def test_other_stores_references_name_nothing_here(self):
        self.assertFalse(names_domain_database(
            "/home/x/journal.db"))
        self.assertFalse(names_domain_database("journal.sqlite3"))
        self.assertFalse(names_domain_database(
            "/home/x/signal-deployment"))
        self.assertFalse(names_domain_database("journal.jsonl"))

    def test_empty_references_name_nothing(self):
        self.assertFalse(names_domain_database(""))
        self.assertFalse(names_domain_database("   "))
        self.assertFalse(names_domain_database(None))

    def test_the_answer_stands_without_the_driver(self):
        # The unmasking specimen: with psycopg's import
        # refused, the eligibility of a good DSN stands —
        # the absent driver is the connect call's refusal
        # to state, not this read's.
        with mock.patch.dict(sys.modules, {"psycopg": None}):
            self.assertTrue(names_domain_database(
                "postgres://user@host/domain"))
            self.assertFalse(names_domain_database(
                "/home/x/journal.db"))


class DiscoveryTests(unittest.TestCase):
    """The discovery (GR #3076, in GR #3038's form): the
    deployment's env file, sought in the deployment's
    standing places, fills a DSN's absence — and never
    overrides a presence."""

    def _home(self) -> Path:
        return Path(tempfile.mkdtemp())

    def _env(self, home: Path) -> dict:
        return {"HOME": str(home)}

    def _write_env_file(self, directory: Path, dsn: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "domain-pg.env").write_text(
            f"# the deployment's standing environment\n"
            f"export GAMERIGHT_DOMAIN_DSN={dsn}\n",
            encoding="utf-8")

    def test_env_file_dsn_reads_only_the_domain_name(self):
        directory = self._home()
        path = directory / "domain-pg.env"
        path.write_text(
            "GAMERIGHT_DESIGN_DSN=postgres://example/design\n"
            "GAMERIGHT_DOMAIN_DSN='postgres://example/domain'\n",
            encoding="utf-8")
        self.assertEqual(
            env_file_dsn(path), "postgres://example/domain")
        self.assertIsNone(env_file_dsn(directory / "absent.env"))

    def test_the_named_deployment_dir_is_sought_first(self):
        home = self._home()
        named = home / "named-deployment"
        self._write_env_file(named, "postgres://example/named")
        declared = home / "declared-deployment"
        self._write_env_file(declared, "postgres://example/declared")
        env = self._env(home)
        env["GAMERIGHT_SIGNAL_DEPLOYMENT"] = str(declared)
        self.assertEqual(
            discovered_dsn(env, str(named)),
            "postgres://example/named")
        self.assertEqual(
            discovered_dsn(env), "postgres://example/declared")

    def test_the_coordination_place_is_sought(self):
        home = self._home()
        place = home / "workspace" / "coordination" / "signal-deployment"
        self._write_env_file(place, "postgres://example/coordination")
        self.assertEqual(
            discovered_dsn(self._env(home)),
            "postgres://example/coordination")

    def test_no_place_naming_one_discovers_nothing(self):
        self.assertEqual(discovered_dsn(self._env(self._home())), "")

    def test_relay_resolution_discovers_behind_presences(self):
        home = self._home()
        place = home / "workspace" / "coordination" / "signal-deployment"
        self._write_env_file(place, "postgres://example/discovered")
        ctx = SimpleNamespace(
            args=SimpleNamespace(deployment=None, dsn=None))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(DSN_ENV, None)
            os.environ.pop("GAMERIGHT_SIGNAL_DEPLOYMENT", None)
            os.environ["HOME"] = str(home)
            # The absence filled: the discovery supplies.
            self.assertEqual(
                commands._relay_dsn(ctx),
                "postgres://example/discovered")
            # A presence stands: the environment variable
            # is never overridden by the discovery.
            os.environ[DSN_ENV] = "postgres://example/named-by-env"
            self.assertEqual(
                commands._relay_dsn(ctx),
                "postgres://example/named-by-env")


class RelayConnectTests(unittest.TestCase):
    """The connect's two refusals, each speaking its own
    cause (GR #3076): a DSN that names nothing is refused
    as a DSN; a good DSN in a driver-less install is
    refused as a driver — never the first refusal wearing
    the second's cause."""

    def _ctx(self, dsn: str):
        return SimpleNamespace(
            args=SimpleNamespace(deployment=None, dsn=dsn),
            out=None)

    def test_a_good_dsn_without_the_driver_names_the_extra(self):
        from gameright.signal.commands.relay import _relay_connect

        with mock.patch.dict(sys.modules, {"psycopg": None}):
            db, refusal = _relay_connect(
                self._ctx("postgres://user@host/domain"))
        self.assertIsNone(db)
        self.assertIsNotNone(refusal)
        spoken = " ".join(refusal.lines)
        self.assertIn("psycopg is not installed", spoken)
        self.assertIn("gameright-signal[postgres]", spoken)

    def test_a_good_dsn_with_the_driver_connects(self):
        from gameright.signal.commands.relay import _relay_connect

        sentinel = object()
        fake = types.ModuleType("psycopg")
        fake.connect = lambda dsn: sentinel
        with mock.patch.dict(sys.modules, {"psycopg": fake}):
            db, refusal = _relay_connect(
                self._ctx("postgres://user@host/domain"))
        self.assertIs(db, sentinel)
        self.assertIsNone(refusal)

    def test_a_reference_naming_no_database_is_refused_as_a_dsn(self):
        from gameright.signal.commands.relay import _relay_connect

        db, refusal = _relay_connect(self._ctx("/home/x/journal.db"))
        self.assertIsNone(db)
        self.assertIsNotNone(refusal)
        spoken = " ".join(refusal.lines)
        self.assertIn("name its DSN", spoken)
        self.assertIn("standing", spoken)


if __name__ == "__main__":
    unittest.main()
