from __future__ import annotations
from serverconfigkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path

from gameright.signal import serverapply, serverconfig  # noqa: E402


class ServerConfigShapeTests(unittest.TestCase):
    """The declared lines' reading and the refusals —
    no server stands for these; the file forms and
    their plain words are the whole subject."""

    def test_no_declared_file_refuses_and_names_it(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(serverconfig.ServerConfigRefusal) as caught:
                serverconfig.load_declared(root)
        self.assertIn("server-config.json", str(caught.exception))

    def test_no_admin_drop_refuses_and_names_the_cure(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(serverconfig.ServerConfigRefusal) as caught:
                serverconfig.read_admin_dsn(root)
        self.assertIn("admin-dsn.txt", str(caught.exception))
        self.assertIn("bootstrap window", str(caught.exception))

    def test_the_declared_form_reads_whole(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "server-config.json").write_text(json.dumps({
                "service": "postgresql-x64-15",
                "restart_argv": ["powershell.exe", "-NoProfile",
                                 "-Command", "Restart-Service x"],
                "settings": {"shared_preload_libraries": "pg_stat_statements"},
                "extensions": [{
                    "name": "pg_stat_statements",
                    "grants": [{"role": "gameright_signal",
                                "membership": "pg_read_all_stats"}],
                }],
            }), encoding="utf-8")
            declared = serverconfig.load_declared(root)
        self.assertEqual(declared.service, "postgresql-x64-15")
        self.assertEqual(declared.restart_argv[0], "powershell.exe")
        self.assertEqual(
            declared.settings,
            {"shared_preload_libraries": "pg_stat_statements"})
        self.assertEqual(len(declared.extensions), 1)
        self.assertEqual(declared.extensions[0].name, "pg_stat_statements")
        self.assertEqual(
            declared.extensions[0].grants,
            (("gameright_signal", "pg_read_all_stats"),))

    def test_the_drop_reads_in_process(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "admin-dsn.txt").write_text(
                "postgresql://stand-in", encoding="utf-8")
            self.assertEqual(
                serverconfig.read_admin_dsn(root), "postgresql://stand-in")


class ServerConfigPostgres_part1:
    """The apply over a real PostgreSQL server (GR
    #2420): the lines stood from bare, the second
    apply's idempotence, and the owed-restart refusal.
    The class's runner (test_serverconfig_2) stands the
    scratch database and the grant's scratch role; the
    restart specimens stand only where the run names a
    restart route for the server it spends. The
    declared extension is the one the house's scratch
    server carries (its bundled build carries no
    contrib, pg_stat_statements among it): the
    mechanics are the subject here — pg_stat_statements'
    own install stands proved on the live deployment
    by the window's act, on GR #2420's face."""

    DECLARED = None  # built by each specimen from the scratch role

    def _declared(self):
        return serverconfig.DeclaredServer(
            service="specimen",
            settings={"shared_preload_libraries": "vector"},
            extensions=(serverconfig.DeclaredExtension(
                name="vector",
                grants=((self.READER, "pg_read_all_stats"),)),),
        )

    def test_1_apply_from_bare_stands_the_lines(self):
        restart = self._restart_callable()
        if restart is None:
            raise unittest.SkipTest(
                "no restart route stands named for this server — "
                "the from-bare apply owes a restart by construction")
        # The specimen stands its own bare state: the
        # declared line reset and the server restarted
        # onto it, so neither the pending nor the running
        # value carries an earlier specimen's act.
        conn = self._connect()
        conn.execute(
            "ALTER SYSTEM RESET shared_preload_libraries")
        conn.close()
        restart()
        conn = self._connect()
        bare = conn.execute(
            "SELECT setting FROM pg_settings"
            " WHERE name = 'shared_preload_libraries'"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(bare, "")
        result = serverapply.apply_server_config(
            self._connect, self._declared(), restart=restart)
        self.assertEqual(len(result.changed), 3, result.changed)
        self.assertTrue(result.restart_taken)
        self.assertEqual(
            result.settings["shared_preload_libraries"], "vector")
        conn = self._connect()
        expected = conn.execute(
            "SELECT default_version FROM pg_available_extensions"
            " WHERE name = 'vector'").fetchone()[0]
        conn.close()
        self.assertEqual(result.extensions["vector"], expected)
        self.assertEqual(
            result.grants, [(self.READER, "pg_read_all_stats", True)])

    def test_2_second_apply_takes_no_change_and_no_restart(self):
        conn = self._connect()
        row = conn.execute(
            "SELECT extversion FROM pg_extension"
            " WHERE extname = 'vector'").fetchone()
        conn.close()
        if row is None:
            raise unittest.SkipTest(
                "the lines do not stand — the from-bare specimen "
                "did not run on this server")
        calls: list[int] = []
        result = serverapply.apply_server_config(
            self._connect, self._declared(),
            restart=lambda: calls.append(1))
        self.assertEqual(result.changed, [])
        self.assertEqual(result.restart_taken, "")
        self.assertEqual(calls, [])

    def test_3_an_owed_restart_with_no_route_refuses_in_plain_words(self):
        restart = self._restart_callable()
        if restart is None:
            raise unittest.SkipTest(
                "no restart route stands named for this server — "
                "the refusal specimen must first reset the line")
        conn = self._connect()
        conn.execute("ALTER SYSTEM RESET shared_preload_libraries")
        conn.close()
        restart()
        with self.assertRaises(serverconfig.ServerConfigRefusal) as caught:
            serverapply.apply_server_config(
                self._connect, self._declared(), restart=None)
        self.assertIn("restart is owed", str(caught.exception))
        # The applied line stands applied, as the refusal
        # states; the routed apply completes the act and
        # leaves the server as the class found it whole.
        result = serverapply.apply_server_config(
            self._connect, self._declared(), restart=restart)
        self.assertTrue(result.restart_taken)
