"""The `signal worktrees` command in its domain form
(GR #1958), driven through the real CLI surface over a
scratch repo and database: prepare stands a prepped
row, list reads it back, and the retired assign action
refuses in plain words — the assignment is the draw's
act. The scratch world is test_domainpool's.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainschema  # noqa: E402
from gameright.signal.domaindispatch import (  # noqa: E402
    create_course_tree,
)
from gameright.signal.worktreepool import (  # noqa: E402
    PoolConfig, RepoPool,
)
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO, _scratch_repo,
)


class WorktreesCommandDomainTests(unittest.TestCase):
    """The command itself, driven through the real CLI
    surface (``signal worktrees``) over the scratch
    repo and database: prepare, then list — the fill's
    surface in its domain form."""

    @classmethod
    def setUpClass(cls):
        DomainPoolWorld.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        DomainPoolWorld.tearDownClass.__func__(cls)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.close()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.origin, self.clone = _scratch_repo(self.root)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        (self.workspace / "worktrees").mkdir()
        self.config = self.root / "pools.json"
        self.pool_root = self.workspace / "worktrees" / "GameRight"
        self.config.write_text(json.dumps({"repos": {REPO: {
            "clone": str(self.clone),
            "pool_root": str(self.pool_root),
            "size": 1}}}))
        self._old_dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN")
        os.environ["GAMERIGHT_DOMAIN_DSN"] = self.dsn

    def tearDown(self):
        if self._old_dsn is None:
            os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        else:
            os.environ["GAMERIGHT_DOMAIN_DSN"] = self._old_dsn
        self._tmp.cleanup()

    def _run(self, *argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(
            ["signal", "worktrees", *argv,
             "--config", str(self.config),
             "--workspace", str(self.workspace)],
            stream=stream, log_root=self.root / "logs")
        return code, stream.getvalue()

    def test_the_command_drives_the_domain_fill(self):
        code, out = self._run("prepare", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        code, out = self._run("list", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("prepped, standing free", out)
        code, out = self._run("assign", "--repo", REPO)
        self.assertNotEqual(code, 0)
        self.assertIn("the assignment itself is the draw's act",
                      out)

    def test_the_cycle_stands_under_the_full_name_against_a_short_keyed_config(self):
        # GR #3167: the config keys its pools by the
        # clones' short names; the command's acts name
        # the repo by the domain's full name, and the
        # lookup resolves it — where the exact-key form
        # refused the cycle outright.
        self.config.write_text(json.dumps({"repos": {
            "GameRight": {
                "clone": str(self.clone),
                "pool_root": str(self.pool_root),
                "size": 1}}}))
        code, out = self._run("cycle", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("standing", out)
        code, out = self._run("list", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("prepped, standing free", out)

    def test_a_dispatchs_take_releases_under_the_full_name(self):
        # GR #3167, the record's side: a take the
        # dispatch wrote under the resolved key (the
        # short-keyed config's partition of the
        # repositories record) is the same row the
        # pool's acts read under the full name — the
        # release finds it by its path, where the
        # split record refused the release for naming
        # no taken tree.
        import psycopg

        short = PoolConfig(repos={"GameRight": RepoPool(
            repo="GameRight", clone=str(self.clone),
            pool_root=str(self.pool_root), size=1)})
        db = psycopg.connect(self.dsn)
        try:
            tree = create_course_tree(
                db, repo=REPO, course="aligned-course",
                worker="seat-a", at=1000.0, config=short)
        finally:
            db.close()
        self.config.write_text(json.dumps({"repos": {
            "GameRight": {
                "clone": str(self.clone),
                "pool_root": str(self.pool_root),
                "size": 1}}}))
        code, out = self._run("list", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("taken by", out)
        self.assertIn("aligned-course", out)
        code, out = self._run(
            "release", "--repo", REPO, "--path", tree["path"])
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("released", out)

    def test_the_list_reads_a_dispatchs_take(self):
        import psycopg

        db = psycopg.connect(self.dsn)
        try:
            config = PoolConfig(repos={REPO: RepoPool(
                repo=REPO, clone=str(self.clone),
                pool_root=str(self.pool_root), size=1)})
            create_course_tree(
                db, repo=REPO, course="listed-course",
                worker="seat-a", at=1000.0, config=config)
        finally:
            db.close()
        code, out = self._run("list", "--repo", REPO)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("taken by", out)
        self.assertIn("listed-course", out)



if __name__ == "__main__":
    unittest.main()
