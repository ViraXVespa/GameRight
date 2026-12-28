from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import json
from clidispatchkit import _run


class CliDispatch_part3:
    def test_queue_commands_via_cli(self):
        """The resource queue system (GR #1726) driven through
        the CLI surface: the entries listed, a job submitted,
        admitted by a runner pass, waited on to its outcome,
        and the queue's face read. (The monitor's fold read
        off the carriage journal stood as the last leg until
        GR #2037 archived the carriage's store; the fold is
        judged in the resource-monitor suite.)"""
        logs = self.tmp_path / "logs"
        config = self.tmp_path / "queues.json"
        config.write_text(json.dumps({"resources": [{
            "name": "gpu", "state_dir": "gpu-state", "cap": 1,
            "enforcement": "on", "classes": [{"name": "gpu"}],
            "journal": str(self.tmp_path / "journal.db")}]}),
            encoding="utf-8")
        base = ["--config", str(config), "--resource", "gpu"]

        code, out = _run(["signal", "queue-resources", "--config", str(config)], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("gpu: cap 1", out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "cli job",
                          "--by", "seat", "--job-class", "gpu",
                          "--job-command", "echo carried"], logs)
        self.assertEqual(code, 0, out)
        job = next(line.split()[1] for line in out.splitlines()
                   if line.startswith("submitted "))

        code, out = _run(["signal", "queue-wait", *base, "--job", job,
                          "--timeout", "30"], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded", out)

        code, out = _run(["signal", "queue-status", *base], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded 1", out)

        code, out = _run(["signal", "queue-run", *base], logs)
        self.assertEqual(code, 0, out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "bad",
                          "--by", "seat", "--job-class", "nope",
                          "--job-command", "true"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("unknown class 'nope'", out)

    def test_adopt_schema_refuses_without_a_dsn_via_cli(self):
        """GR #2048's command, named in the suites by its
        standing refusal: with no DSN named by flag,
        deployment, or environment, `signal adopt-schema`
        answers in plain words naming the DSN routes and
        lands nothing — the rehearsal form's guard, proved
        without a server. (The adoption itself is proved
        against scratch databases in the domainschema
        suites and stands proved live by the deployment's
        own cycle.)"""
        import os
        logs = self.tmp_path / "logs"
        saved = os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        try:
            code, out = _run(["signal", "adopt-schema"], logs)
        finally:
            if saved is not None:
                os.environ["GAMERIGHT_DOMAIN_DSN"] = saved
        self.assertEqual(code, 1, out)
        self.assertIn("PostgreSQL: name its DSN", out)

    def test_blocked_refuses_a_card_that_is_not_a_ref(self):
        """GR #2316: --issue and --by each carry
        OWNER/REPO#N, and text that does not is refused
        whole before any connection is attempted."""
        logs = self.tmp_path / "logs"
        code, out = _run(
            ["signal", "blocked", "--issue", "not a card",
             "--by", "ViraXVespa/GameRight#1",
             "--desk", "Grok Build"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("OWNER/REPO#N", out)

    def test_blocked_refuses_without_a_dsn_via_cli(self):
        """GR #2316's command, named by its standing
        refusal: with the wait named and no DSN named
        by flag, deployment, or environment, `signal
        blocked` answers in plain words naming the DSN
        routes and lands nothing."""
        import os
        logs = self.tmp_path / "logs"
        saved = os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        try:
            code, out = _run(
                ["signal", "blocked",
                 "--issue", "ViraXVespa/GameRight#2249",
                 "--by", "ViraXVespa/DepthDriver#3014",
                 "--desk", "Grok Build"], logs)
        finally:
            if saved is not None:
                os.environ["GAMERIGHT_DOMAIN_DSN"] = saved
        self.assertEqual(code, 1, out)
        self.assertIn("PostgreSQL: name its DSN", out)

    def test_deliver_refuses_without_a_dsn_via_cli(self):
        """GR #2269's command, named in the suites by its
        standing refusal: with no DSN named by flag,
        deployment, or environment, `signal deliver`
        answers in plain words naming the DSN routes and
        lands nothing — the guard, proved without a
        server. (The write itself is proved against a
        scratch database in the domaindelivery suite
        and stands proved live by its specimen delivery
        to a listener-watched desk.)"""
        import os
        logs = self.tmp_path / "logs"
        saved = os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        try:
            code, out = _run(
                ["signal", "deliver", "--to", "grok-build",
                 "--summary", "a notice"], logs)
        finally:
            if saved is not None:
                os.environ["GAMERIGHT_DOMAIN_DSN"] = saved
        self.assertEqual(code, 1, out)
        self.assertIn("PostgreSQL: name its DSN", out)

    def test_deliver_refuses_a_non_integer_reply_to_via_cli(self):
        """GR #2271 slice 3's reply guard: --reply-to
        carries the answered delivery's id, a whole
        number, and text that does not parse as one is
        refused whole in plain words — before any
        connection is attempted, so no reply can land
        half-formed. (The reply write itself is proved
        against a scratch database in the
        domaindelivery suite.)"""
        logs = self.tmp_path / "logs"
        code, out = _run(
            ["signal", "deliver", "--summary", "an answer",
             "--reply-to", "not-a-number"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("does not parse as one", out)

    def test_deliver_refuses_the_retired_desk_argument_via_cli(self):
        """GR #2271 slice 4's refusal at the surface: the
        desk argument retired whole at the crossing's
        end — `signal deliver --desk` is no argument the
        registry carries, so the call is refused at the
        argument form, naming the retired flag, before
        any write is attempted."""
        import contextlib
        import io

        logs = self.tmp_path / "logs"
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as caught:
                _run(["signal", "deliver", "--desk", "Grok Build",
                      "--summary", "Addressed to a desk alone."],
                     logs)
        self.assertNotEqual(caught.exception.code, 0)
        self.assertIn("--desk", err.getvalue())

    def test_deliver_refuses_unparseable_refs_via_cli(self):
        """GR #2269's refs guard: --refs carries JSON,
        the form the deliveries rows stand in, and text
        that does not parse is refused whole in plain
        words — before any connection is attempted, so
        no row can land half-formed."""
        logs = self.tmp_path / "logs"
        code, out = _run(
            ["signal", "deliver", "--to", "grok-build",
             "--summary", "a notice", "--refs", "not json"],
            logs)
        self.assertEqual(code, 1, out)
        self.assertIn("does not parse as JSON", out)

    def test_stamp_cycle_refuses_without_a_dsn_via_cli(self):
        """GR #2255's command, named in the suites by its
        standing refusal: with no DSN named by flag,
        deployment, or environment, `signal stamp-cycle`
        answers in plain words naming the DSN routes and
        lands nothing — the rehearsal form's guard, proved
        without a server. (The stamp itself is proved
        against scratch databases in the domainconditions
        suites and stands proved live by the deployment's
        own cycle.)"""
        import os
        logs = self.tmp_path / "logs"
        saved = os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        try:
            code, out = _run(
                ["signal", "stamp-cycle", "--result", "current"],
                logs)
        finally:
            if saved is not None:
                os.environ["GAMERIGHT_DOMAIN_DSN"] = saved
        self.assertEqual(code, 1, out)
        self.assertIn("PostgreSQL: name its DSN", out)
