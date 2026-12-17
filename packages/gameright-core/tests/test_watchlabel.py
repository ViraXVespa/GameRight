"""Tests for the label-staleness condition (issue
#669): a waiting PR whose claimed changelog label a
landing ahead of it has taken learns it as the named
"entry label stale" transition. The read runs over
real local git trees — a local bare remote stands in
for the host, the landing plan is the tree's own
changelog machinery (#655's changelogland, anchored
at the base ref) — and the core's fact/transition
pair is judged directly as well. No live GitHub
anywhere: #654's fixture shape, one condition over."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from gameright.core import definitions, watch, watchact, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry

REPO = "example/repo"
PR = 9


def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def _write(root, rel, text):
    target = Path(root) / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _entry(slug, prose):
    return f"bump: patch\nship: yes\n\n{prose}\n"


class LabelFixture(unittest.TestCase):
    """A sequential repo: a PR branch claims a label
    (or carries the versionless working name), and —
    in the sibling case — main lands an entry under
    the claimed label first."""

    sibling = True
    versionless = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchlabel-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(self.remote)],
            check=True, capture_output=True,
        )
        seed = self.tmp / "seed"
        subprocess.run(["git", "init", "-b", "main", str(seed)], check=True, capture_output=True)
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, "CHANGELOG.md", "# Changelog\n\n## 0.1.0\n\n- the first release.\n")
        _write(seed, "changelog/unreleased/.gitkeep", "")
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        # The PR branch: its entry, claimed or versionless.
        _git(seed, "checkout", "-b", "feature")
        name = "next-feature.md" if self.versionless else "0.1.1-feature.md"
        _write(seed, f"changelog/unreleased/{name}", _entry("feature", "The feature entry."))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        if self.sibling:
            _git(seed, "checkout", "main")
            _write(seed, "changelog/unreleased/0.1.1-sibling.md", _entry("sibling", "The sibling entry."))
            _git(seed, "add", "-A")
            _git(seed, "commit", "-m", "the sibling landing")
            _git(seed, "push", "origin", "main")
        # The read's checkout, standing on the PR branch.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        _git(self.work, "checkout", "feature")
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def check(self, **overrides):
        kwargs = {"checkout": self.work}
        kwargs.update(overrides)
        return watchact.label_check(self.state, self.entry, **kwargs)


class LabelStaleReadTests(LabelFixture):
    def test_a_taken_claim_fires_the_named_transition(self):
        events, outcome = self.check()
        self.assertTrue(outcome["checked"], outcome)
        self.assertEqual(
            outcome["stale"],
            [{"name": "0.1.1-feature.md", "claimed": "0.1.1", "assigned": "0.1.2"}],
        )
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["transition"], watchverdict.LABEL_STALE)
        self.assertEqual(event["title"], "entry label stale: the chain moved")
        self.assertEqual(event["head_sha"], self.feature_sha)
        self.assertEqual(event["verdict"], "")
        self.assertEqual(event["stale"], outcome["stale"])
        self.assertIn("doc changelog land", event["remedy"])
        self.assertIn("versionless", event["remedy"])
        self.assertEqual(event["destination"], "desk")
        self.assertEqual(event["source"], "label-check")

    def test_a_reread_at_the_same_head_fires_nothing(self):
        first, _ = self.check()
        self.assertEqual(len(first), 1)
        second, outcome = self.check()
        self.assertEqual(second, [])
        self.assertTrue(outcome["checked"])
        self.assertEqual(len(outcome["stale"]), 1)

    def test_a_new_head_with_the_claim_still_taken_fires_again(self):
        first, _ = self.check()
        self.assertEqual(len(first), 1)
        _write(self.work, "src.txt", "one\ntwo\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "the branch moves")
        new_sha = _git(self.work, "rev-parse", "HEAD")
        events, outcome = self.check()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["head_sha"], new_sha)
        self.assertNotEqual(new_sha, self.feature_sha)

    def test_the_read_writes_nothing_to_the_branch(self):
        self.check()
        self.assertEqual(_git(self.work, "rev-parse", "HEAD"), self.feature_sha)
        self.assertEqual(_git(self.work, "status", "--porcelain"), "")


class LabelFreeReadTests(LabelFixture):
    sibling = False

    def test_a_label_still_free_fires_nothing(self):
        events, outcome = self.check()
        self.assertTrue(outcome["checked"], outcome)
        self.assertEqual(outcome["stale"], [])
        self.assertEqual(events, [])


class VersionlessReadTests(LabelFixture):
    versionless = True

    def test_a_versionless_entry_claims_nothing_and_fires_nothing(self):
        events, outcome = self.check()
        self.assertTrue(outcome["checked"], outcome)
        self.assertEqual(outcome["stale"], [])
        self.assertEqual(events, [])


class LabelCheckCliTests(LabelFixture):
    def test_the_command_fires_into_the_sink(self):
        state_path = self.tmp / "watch.json"
        watch.save_state(state_path, self.state)
        sink = self.tmp / "sink.jsonl"
        registry = Registry()
        definitions.register(registry)
        command = registry.get("watch", "label-check")
        out = Reporter(io.StringIO())
        ctx = Context(
            command,
            SimpleNamespace(
                repo=REPO, pr=PR, checkout=str(self.work),
                base_ref="origin/main", state=str(state_path), sink=str(sink),
            ),
            out, registry,
        )
        self.assertEqual(command.handler, "gameright.core.watchact:label_check_command")
        result, fields = watchact.label_check_command(ctx)
        self.assertEqual(result, "PASS")
        self.assertTrue(fields["checked"])
        self.assertEqual(fields["stale"], 1)
        self.assertEqual(fields["transition"], watchverdict.LABEL_STALE)
        lines = [json.loads(line) for line in sink.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row.get("transition") for row in lines], [watchverdict.LABEL_STALE])
        text = "\n".join(out.buffered)
        self.assertIn("entry label stale: the chain moved", text)
        self.assertIn("claims 0.1.1, taken — the chain assigns 0.1.2", text)


class LabelStaleCoreTests(unittest.TestCase):
    """The core's pair, judged without git: the fact is
    recorded per head, and the transition fires on the
    recorded fact alone."""

    def setUp(self):
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        self.stale = [{"name": "0.1.1-feature.md", "claimed": "0.1.1", "assigned": "0.1.2"}]

    def test_the_transition_fires_on_the_recorded_fact(self):
        watchverdict.note_label_stale(self.state, REPO, PR, "sha-a", self.stale)
        events = watchverdict._label_stale_transition(self.state, self.entry, "sha-a", "label-check", None)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["stale"], self.stale)
        again = watchverdict._label_stale_transition(self.state, self.entry, "sha-a", "label-check", None)
        self.assertEqual(again, [])

    def test_a_fact_at_another_head_fires_nothing(self):
        watchverdict.note_label_stale(self.state, REPO, PR, "sha-a", self.stale)
        events = watchverdict._label_stale_transition(self.state, self.entry, "sha-b", "label-check", None)
        self.assertEqual(events, [])

    def test_an_empty_read_fires_nothing(self):
        watchverdict.note_label_stale(self.state, REPO, PR, "sha-a", [])
        events = watchverdict._label_stale_transition(self.state, self.entry, "sha-a", "label-check", None)
        self.assertEqual(events, [])
        self.assertEqual(watchverdict.label_stale_for(self.state, REPO, PR, "sha-a"), [])


if __name__ == "__main__":
    unittest.main()
