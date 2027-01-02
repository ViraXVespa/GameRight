"""The dispatch leg's DSN resolution (GR #3162):
``domaindispatch.dispatch_dsn``, in the relay
resolution's standing order — a deployment declaring
the domain layer first, then the domain DSN's
environment variable, then the discovery (the
deployment's env file in its standing places, in
GR #3038's form). The discovery fills an absence;
it never overrides a presence. Before this cure the
dispatch leg carried no discovery, so a bare
invocation whose own connection the discovery
carried — the live suite's, in run 20270102-010420 —
refused at the queue leg's specimen start while
every other resolution in the same process stood.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.domaindispatch import dispatch_dsn  # noqa: E402
from gameright.signal.setup import DSN_ENV  # noqa: E402


class DispatchDsnTests(unittest.TestCase):
    """The resolution's order, read at its face: no
    database stands behind these specimens — the
    question is only which route names the DSN."""

    def _home(self) -> Path:
        return Path(tempfile.mkdtemp())

    def _deployment(self, home: Path, name: str, *,
                    declare: bool = False,
                    dsn: str = "") -> Path:
        directory = home / name
        directory.mkdir(parents=True, exist_ok=True)
        config: dict = {}
        if declare:
            config = {"domain_init": True, "domain": dsn}
        (directory / "deployment.json").write_text(
            json.dumps(config), encoding="utf-8")
        return directory

    def _write_env_file(self, directory: Path, dsn: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "domain-pg.env").write_text(
            f"export {DSN_ENV}={dsn}\n", encoding="utf-8")

    def _resolve(self, home: Path, deployment: str = "",
                 env_dsn: str | None = None) -> str:
        env = {"HOME": str(home)}
        if env_dsn is not None:
            env[DSN_ENV] = env_dsn
        with mock.patch.dict(os.environ, env, clear=True):
            return dispatch_dsn(deployment)

    def test_the_declaration_names_first(self):
        home = self._home()
        dep = self._deployment(
            home, "dep", declare=True,
            dsn="postgres://example/declared")
        self._write_env_file(dep, "postgres://example/discovered")
        self.assertEqual(
            self._resolve(home, str(dep),
                          env_dsn="postgres://example/env"),
            "postgres://example/declared")

    def test_the_environment_variable_names_behind_it(self):
        home = self._home()
        dep = self._deployment(home, "dep")
        self._write_env_file(dep, "postgres://example/discovered")
        self.assertEqual(
            self._resolve(home, str(dep),
                          env_dsn="postgres://example/env"),
            "postgres://example/env")

    def test_the_discovery_fills_the_absence(self):
        home = self._home()
        dep = self._deployment(home, "dep")
        self._write_env_file(dep, "postgres://example/discovered")
        self.assertEqual(
            self._resolve(home, str(dep)),
            "postgres://example/discovered")

    def test_an_undeclared_deployment_names_nothing_by_itself(self):
        # A `domain` value without the layer's
        # declaration is not the declaration leg's to
        # read — the discovery still fills behind it.
        home = self._home()
        dep = self._deployment(home, "dep")
        config = {"domain": "postgres://example/undeclared"}
        (dep / "deployment.json").write_text(
            json.dumps(config), encoding="utf-8")
        self._write_env_file(dep, "postgres://example/discovered")
        self.assertEqual(
            self._resolve(home, str(dep)),
            "postgres://example/discovered")

    def test_no_route_naming_one_resolves_nothing(self):
        home = self._home()
        dep = self._deployment(home, "dep")
        self.assertEqual(self._resolve(home, str(dep)), "")
        self.assertEqual(self._resolve(home), "")


if __name__ == "__main__":
    unittest.main()
