"""The design route's DSN discovery (GR #3038): the route finds
its standing env where the deployment keeps it.

``resolve_dsn`` is pure — no database stands in these specimens.
The environment is a planted dict and the deployment's places are
planted directories; every DSN value below is a specimen string,
never a real credential.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc.designdb import store

DESIGN = "postgresql://specimen.invalid/design"
DOMAIN = "postgresql://specimen.invalid/domain"
FILE_DOMAIN = "postgresql://specimen.invalid/from-file"


class ResolveDsnTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()

    def plant_env_file(self, directory: Path, text: str) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "domain-pg.env"
        path.write_text(text, encoding="utf-8")
        return path

    def bare_env(self, **extra):
        env = {"HOME": str(self.home)}
        env.update(extra)
        return env

    def test_explicit_design_dsn_is_honoured(self):
        env = self.bare_env(GAMERIGHT_DESIGN_DSN=DESIGN)
        self.assertEqual(store.resolve_dsn(env), DESIGN)

    def test_explicit_domain_dsn_stands_in(self):
        env = self.bare_env(GAMERIGHT_DOMAIN_DSN=DOMAIN)
        self.assertEqual(store.resolve_dsn(env), DOMAIN)

    def test_explicit_env_wins_over_a_planted_file(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(
            deployment, f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n"
        )
        env = self.bare_env(
            GAMERIGHT_DESIGN_DSN=DESIGN,
            GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment),
        )
        self.assertEqual(store.resolve_dsn(env), DESIGN)

    def test_bare_env_resolves_through_the_named_deployment(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(
            deployment, f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n"
        )
        env = self.bare_env(GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment))
        self.assertEqual(store.resolve_dsn(env), FILE_DOMAIN)

    def test_bare_env_resolves_through_the_guided_default_place(self):
        self.plant_env_file(
            self.home / "signal-deployment",
            f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n",
        )
        self.assertEqual(store.resolve_dsn(self.bare_env()), FILE_DOMAIN)

    def test_bare_env_resolves_through_the_coordination_place(self):
        self.plant_env_file(
            self.home / "workspace" / "coordination" / "signal-deployment",
            f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n",
        )
        self.assertEqual(store.resolve_dsn(self.bare_env()), FILE_DOMAIN)

    def test_the_files_own_precedence_is_design_first(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(
            deployment,
            f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n"
            f"GAMERIGHT_DESIGN_DSN={DESIGN}\n",
        )
        env = self.bare_env(GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment))
        self.assertEqual(store.resolve_dsn(env), DESIGN)

    def test_export_prefix_and_quotes_are_tolerated(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(
            deployment, f'export GAMERIGHT_DOMAIN_DSN="{FILE_DOMAIN}"\n'
        )
        env = self.bare_env(GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment))
        self.assertEqual(store.resolve_dsn(env), FILE_DOMAIN)

    def test_no_home_anywhere_refuses_naming_the_places(self):
        with self.assertRaises(store.DesignDbError) as caught:
            store.resolve_dsn(self.bare_env())
        message = str(caught.exception)
        self.assertIn("No design database is named", message)
        self.assertIn("domain-pg.env", message)
        self.assertIn(str(self.home / "signal-deployment"), message)
        self.assertIn("Nothing was written", message)

    def test_a_file_naming_no_dsn_refuses_the_same_way(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(deployment, "SOME_OTHER_NAME=specimen\n")
        env = self.bare_env(GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment))
        with self.assertRaises(store.DesignDbError) as caught:
            store.resolve_dsn(env)
        self.assertIn("No design database is named", str(caught.exception))

    def test_the_refusal_carries_no_dsn_value(self):
        deployment = Path(self.tmp.name) / "deployment"
        self.plant_env_file(
            deployment, f"GAMERIGHT_DOMAIN_DSN={FILE_DOMAIN}\n"
        )
        # The named deployment's file is found, so this refusal is
        # the empty-file one: plant a DSN-less file at the first
        # place and none elsewhere, then read the refusal whole.
        deployment2 = Path(self.tmp.name) / "deployment2"
        self.plant_env_file(deployment2, "SOME_OTHER_NAME=specimen\n")
        env = self.bare_env(GAMERIGHT_SIGNAL_DEPLOYMENT=str(deployment2))
        with self.assertRaises(store.DesignDbError) as caught:
            store.resolve_dsn(env)
        self.assertNotIn(FILE_DOMAIN, str(caught.exception))
        self.assertNotIn("specimen.invalid", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
