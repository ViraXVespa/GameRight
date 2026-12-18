"""The sweep handler (issue #676): the API door driven
through a fake ``gh`` seam — the block excised and
read-back verified, the queue classes untouched, a
tampered read-back a hard stop, a dry run writing
nothing. No test touches a live repo's public surfaces,
by the feature's own boundary.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, sweep, sweepapi
from gameright.core.registry import Registry

GRANT = "You have my blanket approval for the Lantern archive."
RECORD = "blanket approval for the Lantern archive and the Beacon archive, as well"
CORPUS = f"grant\t{GRANT}\nrecord\t{RECORD}\n"


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text):
        self.lines.append(text)


class FakeGh:
    """The gh seam, faked: a tiny repo in dicts. PATCH
    records its payloads and applies them, so the
    handler's read-back sees the edited body — unless
    ``corrupt_readback`` is set, for the hard-stop test."""

    def __init__(self, issues, comments, corrupt_readback=False):
        self.issues = {entry["number"]: dict(entry) for entry in issues}
        self.comments = {entry["id"]: dict(entry) for entry in comments}
        self.patches = []
        self.corrupt = corrupt_readback

    def __call__(self, *args):
        if args[:2] == ("api", "--paginate"):
            endpoint = args[2]
            if "issues/comments" in endpoint:
                return json.dumps(list(self.comments.values()))
            return json.dumps(list(self.issues.values()))
        if args[:2] == ("api", "--method"):  # PATCH
            endpoint, payload = args[3], Path(args[5])
            body = json.loads(payload.read_text(encoding="utf-8"))["body"]
            self.patches.append((endpoint, body))
            if "/comments/" in endpoint:
                cid = int(endpoint.rsplit("/", 1)[-1])
                self.comments[cid]["body"] = body
            else:
                self.issues[int(endpoint.rsplit("/", 1)[-1])]["body"] = body
            return "{}"
        if args[:1] == ("api",):  # a single read (the read-back)
            endpoint = args[1]
            if "/comments/" in endpoint:
                entry = self.comments[int(endpoint.rsplit("/", 1)[-1])]
            else:
                entry = self.issues[int(endpoint.rsplit("/", 1)[-1])]
            body = entry["body"] + (" TAMPERED" if self.corrupt else "")
            return json.dumps({"body": body})
        return None


def run_handler(fake, tmp, **overrides):
    args = SimpleNamespace(
        repo="example/repo",
        patterns=str(Path(tmp) / "corpus.txt"),
        history=False,
        clone="",
        dry_run=False,
        log=str(Path(tmp) / "log.jsonl"),
    )
    for key, value in overrides.items():
        setattr(args, key, value)
    ctx = SimpleNamespace(args=args, out=_Out())
    real_gh, real_on_path = sweepapi._gh, sweep._gh_on_path
    sweepapi._gh, sweep._gh_on_path = fake, lambda: True
    try:
        return sweep.surface(ctx), ctx
    finally:
        sweepapi._gh, sweep._gh_on_path = real_gh, real_on_path


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        Path(self.tmp.name, "corpus.txt").write_text(CORPUS, encoding="utf-8")
        self.issues = [
            {"number": 1, "body": f"Work stands.\n\n{GRANT}\n"},
            {"number": 2, "body": f"The body quoted it — \"{GRANT}\" — in passing.\n", "pull_request": {}},
            {"number": 3, "body": "Clean.\n"},
        ]
        self.comments = [
            {"id": 9, "issue_url": "https://api.github.com/repos/example/repo/issues/1",
             "body": f"Her ruling stands: \"{RECORD}.\"\n"},
        ]

    def tearDown(self):
        self.tmp.cleanup()

    def test_applies_only_the_block_and_queues_the_rest(self):
        fake = FakeGh(self.issues, self.comments)
        (status, fields), ctx = run_handler(fake, self.tmp.name)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["excised"], 1)
        self.assertEqual(fields["queued"], 2)  # the woven PR body + the record comment
        self.assertEqual(len(fake.patches), 1)
        endpoint, body = fake.patches[0]
        self.assertEqual(endpoint, "repos/example/repo/issues/1")
        self.assertEqual(body, "Work stands.\n")
        log = Path(self.tmp.name, "log.jsonl").read_text(encoding="utf-8")
        records = [json.loads(line) for line in log.splitlines()]
        self.assertEqual(
            {(r["item"], r["action"]) for r in records},
            {("#1", "excised"), ("#2", "queued"), ("#1 comment 9", "queued")},
        )
        self.assertTrue(all(r["verified"] for r in records if r["action"] == "excised"))

    def test_dry_run_writes_nothing(self):
        fake = FakeGh(self.issues, self.comments)
        (status, fields), _ = run_handler(fake, self.tmp.name, dry_run=True)
        self.assertEqual(status, "PASS")
        self.assertEqual(fake.patches, [])
        self.assertEqual(fields["excised"], 1)  # planned, and the fields say dry_run
        self.assertTrue(fields["dry_run"])

    def test_readback_mismatch_is_a_hard_stop(self):
        fake = FakeGh(self.issues, self.comments, corrupt_readback=True)
        (status, fields), ctx = run_handler(fake, self.tmp.name)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "readback-mismatch")
        self.assertTrue(any("HARD STOP" in line for line in ctx.out.lines))

    def test_history_without_a_clone_refuses(self):
        fake = FakeGh(self.issues, self.comments)
        (status, fields), _ = run_handler(fake, self.tmp.name, history=True, clone="")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-clone")
        self.assertEqual(fake.patches, [])


GITHUB_TOKEN = "ghp_0123456789abcdefghijklmnopqrstuvwxyz"
CRED_CORPUS = "class\tcredential-shaped\n" + CORPUS


class CredentialClassTests(unittest.TestCase):
    """The credential-shaped class through the handler
    (issue #999): off by default, and enabled only by the
    corpus's class line — its leads file under the
    class's own denomination, masked, and edit nothing."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.issues = [
            {"number": 1, "body": f"Work stands.\n\n{GRANT}\n"},
            {"number": 4, "body": f"leaked in a comment thread: {GITHUB_TOKEN}\n"},
        ]
        self.comments = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, corpus):
        Path(self.tmp.name, "corpus.txt").write_text(corpus, encoding="utf-8")
        fake = FakeGh(self.issues, self.comments)
        return fake, run_handler(fake, self.tmp.name)

    def log_records(self):
        log = Path(self.tmp.name, "log.jsonl")
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    def test_off_by_default_the_class_is_never_consulted(self):
        fake, ((status, fields), ctx) = self.run_with(CORPUS)
        self.assertEqual(status, "PASS")
        self.assertNotIn("credential", fields)
        self.assertFalse(any("credential-shaped" in line for line in ctx.out.lines))
        self.assertFalse(any(r.get("class") == "credential-shaped" for r in self.log_records()))

    def test_enabled_the_lead_files_masked_and_edits_nothing(self):
        fake, ((status, fields), ctx) = self.run_with(CRED_CORPUS)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["credential"], 1)
        self.assertEqual(fields["excised"], 1)  # the prose block still excises
        self.assertEqual(len(fake.patches), 1)  # and only the prose block is edited
        lead_lines = [line for line in ctx.out.lines if "credential-shaped" in line]
        self.assertTrue(any("github-token" in line and "#4" in line for line in lead_lines))
        # The matched string itself is copied nowhere: not
        # the output, not the log.
        self.assertFalse(any(GITHUB_TOKEN in line for line in ctx.out.lines))
        log_text = Path(self.tmp.name, "log.jsonl").read_text(encoding="utf-8")
        self.assertNotIn(GITHUB_TOKEN, log_text)
        (record,) = [r for r in self.log_records() if r.get("class") == "credential-shaped"]
        self.assertEqual(record["shape"], "github-token")
        self.assertEqual(record["action"], "reported")
        self.assertEqual(record["item"], "#4")

    def test_enabled_with_no_shapes_present_files_no_leads(self):
        Path(self.tmp.name, "corpus.txt").write_text(CRED_CORPUS, encoding="utf-8")
        fake = FakeGh([{"number": 3, "body": "Clean.\n"}], [])
        (status, fields), ctx = run_handler(fake, self.tmp.name)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["credential"], 0)
        self.assertFalse(any("leads" in line for line in ctx.out.lines))


class RegistrationTests(unittest.TestCase):
    def test_the_sweep_group_registers_its_commands(self):
        registry = Registry()
        definitions.register(registry)
        ids = {command.id for command in registry.commands("sweep")}
        self.assertEqual(ids, {"sweep about", "sweep read-back", "sweep retire-act", "sweep retire-restore", "sweep retire-verify", "sweep stale", "sweep surface"})


if __name__ == "__main__":
    unittest.main()
