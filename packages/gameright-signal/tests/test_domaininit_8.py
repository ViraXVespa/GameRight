from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import REPO


class SetupActPostgres_part2:
    def test_a_serve_start_takes_no_initialization_step(self):
        from gameright.core import cli
        from gameright.signal import commands

        config = {
            "domain": self.dsn, "surfaces": str(
                Path(self._root) / "surfaces.json"),
            "webhook_secret": "specimen", "host": "127.0.0.1",
            "port": 8799, "repos": [REPO], "claim_boards": {},
            "domain_init": True,
        }
        (Path(self._root) / "deployment.json").write_text(
            json.dumps(config), encoding="utf-8")

        def no_fetcher():
            raise AssertionError(
                "a serve start constructed the corpus fetcher — "
                "population stood in the startup path")

        served = []
        with mock.patch.object(domaininit, "GhCorpusFetcher",
                               no_fetcher), \
            mock.patch.object(
                commands.setup, "serve_domain",
                lambda *a, **k: served.append((a, k))), \
            mock.patch.object(commands.setup, "serve",
                              lambda *a, **k: served.append("journal")):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "serve",
                                 "--deployment", self._root])
        self.assertEqual(code, 0)
        # The start dispatched to the domain serve, once,
        # on the deployment's declared database — and
        # stood nothing on the empty database it polled:
        # no schema, no read layer, no pull. The state
        # was the setup act's to stand, and it did not
        # stand here.
        self.assertEqual(len(served), 1)
        self.assertEqual(served[0][0][0], self.dsn)
        self.assertEqual(self._domain_tables_standing(), 0)
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM information_schema.views"
                " WHERE table_schema = 'public'"
                " AND table_name = 'standing_issues'")[0], 0)
