"""Tests for the reconciliation act (watchact): the
green-unmergeable transition's trigger, performed over
real local git trees — a local bare remote stands in
for the host, the PR record is a captured seam, and
the baseline re-derivation is injected except where a
test judges the label correction, which runs the real
#655 seam (plan_label_corrections) against the tree's
own changelog machinery. The waiting-conflicted
trigger (issue #1576) stands here too: the same hands
serving a head no verdict stands fired for. No live
GitHub anywhere."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from gameright.core import definitions, watch, watchact, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry

REPO = "example/repo"
PR = 7
BASELINE = '[{"path": "docs/a.md", "bytes": %d, "raises": []}]\n'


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


def _runs(sha, conclusion):
    return {
        "check_runs": [
            {"name": "ci", "status": "completed", "conclusion": conclusion, "head_sha": sha},
            {"name": "lint", "status": "completed", "conclusion": "success", "head_sha": sha},
        ]
    }


class ActFixture(unittest.TestCase):
    """A repo whose main moves under a green PR branch:
    the sibling landing takes the entry label the branch
    claimed and banks its own baseline growth."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-"))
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
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "docs/a.md", "a\n")
        _write(seed, "src.txt", "one\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        # The PR branch: baseline growth banked, label 0.1.1 claimed.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        _write(seed, "changelog/unreleased/0.1.1-feature.md", _entry("feature", "The feature entry."))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: a sibling takes 0.1.1 and banks its own growth.
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        _write(seed, "changelog/unreleased/0.1.1-sibling.md", _entry("sibling", "The sibling entry."))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        # The act's checkout.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        # The watch state: registered, settled green at the branch head.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.rederive_refs: list = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        self.rederive_refs.append(landing_with)
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class RoutineActTests(ActFixture):
    def test_the_routine_case_reconciles_without_a_flag(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertNotEqual(new_head, self.feature_sha)
        self.assertEqual(self._remote_head("feature"), new_head)
        transitions = [e.get("transition") for e in events]
        self.assertIn("green-unmergeable", transitions)
        self.assertIn("reconciled", transitions)
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        # The merged tree: the sibling's entry stands, the branch's
        # entry carries the corrected label, the baseline is the
        # re-derived one.
        names = sorted(p.name for p in (self.work / "changelog" / "unreleased").glob("*.md"))
        self.assertEqual(names, ["0.1.1-sibling.md", "0.1.2-feature.md"])
        self.assertEqual(
            (self.work / "design" / "docs-baseline.json").read_text(encoding="utf-8"),
            BASELINE % 20,
        )
        # The act stands on the PR's record, with its evidence.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("merged origin/main", text)
        self.assertIn(
            "changelog/unreleased/0.1.1-feature.md → changelog/unreleased/0.1.2-feature.md",
            text,
        )
        self.assertIn("baselines re-derived at landing", text)
        self.assertIn(new_head, text)
        # And the reconciled head is remembered for the red judgement.
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_red_on_the_reconciled_head_flags_the_valid_issue(self):
        _, outcome = self.act()
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _runs(outcome["head"], "failure")
        )
        self.assertEqual([e["verdict"] for e in fired if e["verdict"]], ["red"])
        flags = [e for e in fired if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["flag"], watchverdict.FLAG_RED_ON_RECONCILED)
        self.assertIn("checks red on the reconciled tree", flags[0]["issue"])

    def test_red_on_an_ordinary_head_flags_nothing(self):
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _runs(self.feature_sha, "failure")
        )
        self.assertEqual([e["verdict"] for e in fired], ["red"])
        self.assertFalse(any(e.get("transition") == watchverdict.FLAG_TRANSITION for e in fired))


class RegistryRegenActTests(ActFixture):
    """Issue #732: a conflict in the registry surfaces is not a
    content conflict — the act regenerates the surfaces from the
    merged tree and reconciles. A regeneration refusal flags
    the conflict it could not resolve."""

    def _registry_conflict(self):
        seed = self.tmp / "seed"
        _git(seed, "checkout", "feature")
        _write(seed, "generated/catalog.md", "feature's catalog\n")
        _write(seed, "generated/mcp_tools.json", "feature's tools\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "feature regenerates")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "generated/catalog.md", "main's catalog\n")
        _write(seed, "generated/mcp_tools.json", "main's tools\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main regenerates")
        _git(seed, "push", "origin", "main")
        # Re-fire the green at the new head and re-read the PR.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.pr_read = dict(self.pr_read)
        self.pr_read["head"] = {"ref": "feature", "sha": self.feature_sha}

    def test_a_registry_conflict_reconciles_by_regeneration(self):
        self._registry_conflict()
        calls = []

        def regenerate(checkout):
            calls.append(checkout)
            _write(checkout, "generated/catalog.md", "regenerated catalog\n")
            # The act stages every registry surface, the job index
            # included, so the file has to stand even though the
            # event records the list this callback returns.
            _write(checkout, "generated/jobs.md", "regenerated jobs\n")
            _write(checkout, "generated/mcp_tools.json", "regenerated tools\n")
            return ["generated/catalog.md", "generated/mcp_tools.json"], None

        events, outcome = self.act(regenerate=regenerate)
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(calls, [self.work])
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(
            reconciled[0]["regenerated"],
            ["generated/catalog.md", "generated/mcp_tools.json"],
        )
        self.assertIn("registry surfaces regenerated at landing", self.records[0])
        self.assertEqual(
            (self.work / "generated" / "catalog.md").read_text(encoding="utf-8"),
            "regenerated catalog\n",
        )

    def test_a_regeneration_refusal_flags_the_content_conflict(self):
        self._registry_conflict()
        refusal = (
            "the registry regeneration at landing refused: "
            "the tree does not carry the registry's source"
        )

        def regenerate_refusing(checkout):
            return None, refusal

        events, outcome = self.act(regenerate=regenerate_refusing)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("refused", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])


class FlagTests(ActFixture):
    def test_a_content_conflict_flags_and_pushes_nothing(self):
        seed = self.tmp / "seed"
        _git(seed, "checkout", "feature")
        _write(seed, "src.txt", "ONE-feature\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "feature edits the line")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "src.txt", "ONE-main\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main edits the line")
        _git(seed, "push", "origin", "main")
        # Re-fire the green at the new head and re-read the PR.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.pr_read = dict(self.pr_read)
        self.pr_read["head"] = {"ref": "feature", "sha": self.feature_sha}
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("src.txt", flags[0]["issue"])
        # The clearing-act remedy rides the beyond-growth
        # record only (issue #701); other flag classes
        # carry none.
        self.assertNotIn("remedy", flags[0])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(watchverdict.reconcile_failure_count(self.state, REPO, PR), 1)
        self.assertEqual(self.records, [])

    def test_a_baseline_refusal_flags_beyond_growth(self):
        refusal = (
            "the docs-size baseline re-derivation at landing refused: "
            "RESULT FAIL docs-size grew beyond the measured growth"
        )

        def rederive_refusing(checkout):
            return [], [], refusal

        events, outcome = self.act(rederive=rederive_refusing)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_BASELINE_BEYOND_GROWTH)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["issue"], refusal)
        # Issue #701: the flag record names its clearing
        # act — the page trimmed or split to within the
        # union of the claims, a raise under the standing
        # override the named exception.
        self.assertIn("trimmed or split", flags[0]["remedy"])
        self.assertIn("union of the claims", flags[0]["remedy"])
        self.assertIn("the named exception", flags[0]["remedy"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_repeated_failure_stops_the_act(self):
        watchverdict.note_reconcile_failure(self.state, REPO, PR, "content-conflict")
        watchverdict.note_reconcile_failure(self.state, REPO, PR, "content-conflict")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_REPEATED_FAILURE)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("failed 2 times", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_no_trigger_no_act(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        events, outcome = watchact.reconcile_act(
            state, entry, pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-triggered")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)

    def test_a_clean_pr_read_stands_down(self):
        read = dict(self.pr_read)
        read["mergeable"] = True
        read["mergeable_state"] = "clean"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(events, [])


class ReconcileActCliTests(ActFixture):
    def test_the_command_reconciles_and_writes_the_sink(self):
        state_path = self.tmp / "watch.json"
        watch.save_state(state_path, self.state)
        read_path = self.tmp / "pr-read.json"
        read_path.write_text(json.dumps(self.pr_read), encoding="utf-8")
        sink = self.tmp / "sink.jsonl"
        registry = Registry()
        definitions.register(registry)
        command = registry.get("watch", "reconcile-act")
        out = Reporter(io.StringIO())
        ctx = Context(
            command,
            SimpleNamespace(
                repo=REPO, pr=PR, checkout=str(self.work),
                pr_read=str(read_path), state=str(state_path), sink=str(sink),
            ),
            out, registry,
        )
        with mock.patch.object(watchact, "default_rederive", self._rederive_ok), \
                mock.patch.object(watchact, "default_record", self._record):
            result, fields = watchact.reconcile_act_command(ctx)
        self.assertEqual(result, "PASS")
        self.assertTrue(fields["acted"])
        self.assertEqual(fields["head"], self._remote_head("feature"))
        # The act's default re-derivation is #661's landing
        # derivation, judged against the incoming side it
        # merged in — the base ref rides the seam.
        self.assertEqual(self.rederive_refs, ["origin/main"])
        lines = [json.loads(line) for line in sink.read_text(encoding="utf-8").splitlines()]
        self.assertIn("reconciled", [row.get("transition") for row in lines])
        self.assertIn("reconciled:", "\n".join(out.buffered))


class DefaultRederiveTests(unittest.TestCase):
    """The baseline seam's re-point at #661's landing
    derivation: the default re-derivation runs each
    baseline's owning check's save with --landing-with
    naming the incoming side, and a refusing save comes
    back as the refusal text. The derivation itself is
    #661's, judged in its own suites; here the seam's
    composition is what stands under test."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-rederive-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        _write(self.tmp, "design/docs-baseline.json", "[]\n")
        _write(self.tmp, "design/file-cap-baseline.json", "[]\n")
        self.commands: list[list[str]] = []

    def _run(self, stdout="RESULT PASS\n", rc=0):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=rc, stdout=stdout, stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            return watchact.default_rederive(self.tmp, "origin/main")

    def test_the_saves_carry_the_landing_ref(self):
        derived, skipped, refusal = self._run()
        self.assertIsNone(refusal)
        self.assertEqual(
            derived,
            ["design/docs-baseline.json", "design/file-cap-baseline.json"],
        )
        self.assertEqual(skipped, [])
        self.assertEqual(len(self.commands), 2)
        for command in self.commands:
            self.assertIn("--save-baseline", command)
            landing = command.index("--landing-with")
            self.assertEqual(command[landing + 1], "origin/main")

    def test_without_a_ref_the_saves_run_plain(self):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=0, stdout="RESULT PASS\n", stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            watchact.default_rederive(self.tmp)
        for command in self.commands:
            self.assertNotIn("--landing-with", command)

    def test_a_refusing_save_comes_back_as_the_refusal(self):
        # The refusal carries the save's reason, not its
        # verdict line (issue #1874): the RESULT line is
        # the verdict, and a flag wearing it names nothing.
        _derived, _skipped, refusal = self._run(
            stdout="docs-size grew beyond every recorded claim\nRESULT FAIL\n"
        )
        self.assertIsNotNone(refusal)
        self.assertIn("docs-size", refusal)
        self.assertIn("grew beyond every recorded claim", refusal)
        self.assertNotIn("RESULT FAIL", refusal)

    def test_a_refusal_escaping_to_stderr_comes_back_with_its_words(self):
        # Issue #1874's specimen: a save whose refusal
        # escapes as an exception writes nothing to stdout;
        # the seam reads the refusal whole — stderr's last
        # line is the exception's own words — so the flag
        # carries the reason instead of "no output".
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(
                returncode=1,
                stdout="",
                stderr=(
                    "Traceback (most recent call last):\n"
                    "ValueError: design/docs-baseline.json: the "
                    "records for path CHANGELOG.md cannot be "
                    "resolved by recording\n"
                ),
            )

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            _derived, _skipped, refusal = watchact.default_rederive(
                self.tmp, "origin/main"
            )
        self.assertIsNotNone(refusal)
        self.assertIn("cannot be resolved by recording", refusal)
        self.assertNotIn("no output", refusal)


class DefaultRegenerateTests(unittest.TestCase):
    def test_a_tree_without_the_source_comes_back_as_the_refusal(self):
        # The default seam runs the tree's own generator; a tree
        # that does not carry it refuses in plain words, and the
        # refusal is the seam's return, never an exception.
        with tempfile.TemporaryDirectory() as tmp:
            files, refusal = watchact.default_regenerate(Path(tmp))
        self.assertEqual(files, [])
        self.assertIn(
            "the registry regeneration at landing refused", refusal
        )


class BaselineUnionTests(unittest.TestCase):
    def test_the_union_keeps_every_entry_and_its_records(self):
        ours = json.dumps([{"path": "a", "bytes": 20, "raises": [{"from": 10, "to": 20, "reason": "r1", "issue": "#1"}]}])
        theirs = json.dumps([
            {"path": "a", "bytes": 15, "raises": [{"from": 10, "to": 15, "reason": "r2", "issue": "#2"}]},
            {"path": "b", "bytes": 5, "raises": []},
        ])
        merged = json.loads(watchact._union_baseline(ours, theirs))
        by_path = {row["path"]: row for row in merged}
        self.assertEqual(by_path["a"]["bytes"], 20)
        self.assertEqual(len(by_path["a"]["raises"]), 2)
        self.assertEqual(by_path["b"]["bytes"], 5)

    def test_a_non_baseline_shape_is_refused(self):
        self.assertIsNone(watchact._union_baseline('{"x": 1}', "[]"))
        self.assertIsNone(watchact._union_baseline("not json", "[]"))


MAP_V1 = (
    "# Live code map\n\n"
    "| System | Live files |\n"
    "|--------|------------|\n"
    "| Alpha | the alpha system: `scripts/a.gd` |\n"
    "| Beta | the beta system: `scripts/b.gd` |\n"
)


class CodeMapUnionTests(unittest.TestCase):
    def test_tick_only_differences_union_to_ours(self):
        ours = MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`")
        theirs = MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a3.gd`")
        # The ticks are the sync's to re-derive; the union is
        # ours' text standing, prose agreement being the test.
        self.assertEqual(watchact._union_map_text(ours, theirs), ours)

    def test_a_row_only_theirs_carries_is_appended(self):
        theirs = MAP_V1 + "| Gamma | the gamma system: `scripts/g.gd` |\n"
        merged = watchact._union_map_text(MAP_V1, theirs)
        self.assertIn("| Gamma |", merged)
        self.assertLess(merged.index("| Beta |"), merged.index("| Gamma |"))

    def test_differing_row_prose_is_refused(self):
        theirs = MAP_V1.replace("the alpha system", "the renamed alpha system")
        self.assertIsNone(watchact._union_map_text(MAP_V1, theirs))

    def test_differing_prose_outside_the_table_is_refused(self):
        theirs = MAP_V1.replace("# Live code map", "# The live code map")
        self.assertIsNone(watchact._union_map_text(MAP_V1, theirs))

    def test_default_sync_map_without_a_map_is_trivial(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(watchact.default_sync_map(tmp), (0, None))


class CodeMapActFixture(unittest.TestCase):
    """A repo whose main and a green PR branch both edit the
    code map's Alpha row: the merge conflicts on the map and
    nothing else."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-map-"))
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
        _write(seed, "design/code-map.md", MAP_V1)
        _write(seed, "scripts/a.gd", "extends Node\n")
        _write(seed, "scripts/b.gd", "extends Node\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main moves")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, "scripts/a2.gd", "extends Node\n")
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`"),
        )

    def _main_edit(self, seed):
        _write(seed, "scripts/a3.gd", "extends Node\n")
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a3.gd`"),
        )

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def _sync_ok(self, checkout):
        # The seam's contract, faked at its boundary: the
        # reconciled map carries both sides' ticks, and one
        # item stands for a decision.
        _write(
            checkout, "design/code-map.md",
            MAP_V1.replace(
                "`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`, `scripts/a3.gd`"
            ),
        )
        return 1, None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "sync_map": self._sync_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class CodeMapActTests(CodeMapActFixture):
    def test_a_tick_only_map_conflict_is_reconciled_and_synced(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(reconciled[0]["codemap_standing"], 1)
        text = (self.work / "design" / "code-map.md").read_text(encoding="utf-8")
        self.assertIn("`scripts/a2.gd`", text)
        self.assertIn("`scripts/a3.gd`", text)
        self.assertEqual(len(self.records), 1)
        self.assertIn("code map reconciled at landing", self.records[0])
        self.assertIn("1 item(s) left standing", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class CodeMapProseActTests(CodeMapActFixture):
    def _main_edit(self, seed):
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("the alpha system", "the renamed alpha system"),
        )

    def test_differing_row_prose_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertIn("the code map", flags[0]["issue"])
        # The merge was aborted: the checkout stands clean at
        # the branch head, nothing pushed.
        self.assertEqual(_git(self.work, "rev-parse", "HEAD"), self.feature_sha)
        self.assertEqual(_git(self.work, "status", "--porcelain"), "")


class CodeMapDeleteActTests(CodeMapActFixture):
    def _main_edit(self, seed):
        (seed / "design" / "code-map.md").unlink()

    def test_a_delete_against_modify_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)


ARTIFACT_V1 = '{\n  "producer": "v1"\n}\n'


class ShotActFixture(unittest.TestCase):
    """A repo carrying the shot protocol artifact: the
    branch re-emitted it for its protocol change, and
    main's own landing re-emitted it too, so the merge
    conflicts on the artifact and nothing else."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-shot-"))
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
        _write(seed, watchact.SHOT_ARTIFACT_REL, ARTIFACT_V1)
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main moves")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "feature"\n}\n')

    def _main_edit(self, seed):
        _write(seed, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "main"\n}\n')

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def _reemit_ok(self, checkout):
        # The seam's contract, faked at its boundary: the
        # merged tree's generator renders fresh bytes over
        # whichever side the conflict resolution left.
        _write(checkout, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "fresh"\n}\n')
        return True, None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "reemit_shot": self._reemit_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class ShotActTests(ShotActFixture):
    def test_an_artifact_conflict_is_taken_by_neither_side(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertTrue(reconciled[0]["shot_reemitted"])
        text = (self.work / watchact.SHOT_ARTIFACT_REL).read_text(encoding="utf-8")
        self.assertIn('"fresh"', text)
        self.assertEqual(len(self.records), 1)
        self.assertIn("shot protocol artifact re-emitted at landing", self.records[0])
        self.assertIn("neither side was taken", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class ShotDeleteActTests(ShotActFixture):
    def _main_edit(self, seed):
        (seed / watchact.SHOT_ARTIFACT_REL).unlink()

    def test_a_delete_against_modify_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)


class DefaultReemitShotTests(unittest.TestCase):
    """The default seam over real and planted trees."""

    def test_no_artifact_is_trivial(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(watchact.default_reemit_shot(tmp), (False, None))

    def _plant_tree(self, tmp: Path, protocolgen: str | None = None):
        """A checkout carrying the artifact and the two
        source trees the seam puts on PYTHONPATH: the
        repo's real sources, or a planted protocolgen."""
        root = Path(__file__).resolve().parents[3]
        for rel in watchact.SHOT_SRC_RELS:
            dest = tmp / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(root / rel, dest)
        if protocolgen is not None:
            target = tmp / watchact.SHOT_SRC_RELS[0] / "gameright" / "godot_shot" / "protocolgen.py"
            target.write_text(protocolgen, encoding="utf-8")
        _write(tmp, watchact.SHOT_ARTIFACT_REL, ARTIFACT_V1)
        return tmp / watchact.SHOT_ARTIFACT_REL

    def test_the_real_generator_reemits_and_settles(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = self._plant_tree(Path(tmp))
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertEqual((reemitted, refusal), (True, None))
            fresh = artifact.read_bytes()
            self.assertNotEqual(fresh, ARTIFACT_V1.encode("utf-8"))
            self.assertIn(b'"producer"', fresh)
            # A second run over the settled tree changes
            # nothing and still reports the re-emission.
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertEqual((reemitted, refusal), (True, None))
            self.assertEqual(artifact.read_bytes(), fresh)

    def test_a_failing_generator_is_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._plant_tree(Path(tmp), protocolgen="import sys\nsys.exit(3)\n")
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertFalse(reemitted)
            self.assertIn("failed to emit", refusal)

    def test_a_non_idempotent_generator_is_a_refusal(self):
        # The counter lives in a file beside the artifact:
        # each emission is a fresh process, so the count
        # must survive across processes for the second
        # emission to differ from the first.
        planted = (
            "import argparse, sys\n"
            "from pathlib import Path\n"
            "def main(argv=None):\n"
            "    p = argparse.ArgumentParser()\n"
            "    p.add_argument('--emit', type=Path, default=None)\n"
            "    p.add_argument('--check', action='store_true')\n"
            "    a = p.parse_args(argv)\n"
            "    if a.emit is not None:\n"
            "        counter = a.emit.parent / 'counter.txt'\n"
            "        n = int(counter.read_text()) if counter.exists() else 0\n"
            "        counter.write_text(str(n + 1))\n"
            "        a.emit.write_text(str(n), encoding='utf-8')\n"
            "    return 0\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(main())\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            self._plant_tree(Path(tmp), protocolgen=planted)
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertFalse(reemitted)
            self.assertIn("not idempotent", refusal)


ROWS_REL = "benchmarks/results/packs.jsonl"
BASE_ROWS = '{"run": "base-1"}\n{"run": "base-2"}\n'


class RowsUnionTests(unittest.TestCase):
    """Issue #739: the append-only union the reconcile act
    takes a benchmark rows conflict by — mechanical while
    both sides only appended, refused the moment a side
    rewrote a standing row."""

    def test_two_appends_union_in_order(self):
        union = watchact._union_rows_text(
            BASE_ROWS,
            BASE_ROWS + '{"run": "feature-1"}\n',
            BASE_ROWS + '{"run": "main-1"}\n',
        )
        self.assertEqual(
            union,
            BASE_ROWS + '{"run": "feature-1"}\n{"run": "main-1"}\n',
        )

    def test_a_row_both_sides_recorded_stands_once(self):
        union = watchact._union_rows_text(
            BASE_ROWS,
            BASE_ROWS + '{"run": "shared"}\n{"run": "feature-1"}\n',
            BASE_ROWS + '{"run": "shared"}\n{"run": "main-1"}\n',
        )
        self.assertEqual(
            union,
            BASE_ROWS
            + '{"run": "shared"}\n{"run": "feature-1"}\n{"run": "main-1"}\n',
        )

    def test_an_add_add_conflict_unions_over_an_empty_base(self):
        union = watchact._union_rows_text(
            None, '{"run": "feature-1"}\n', '{"run": "main-1"}\n'
        )
        self.assertEqual(union, '{"run": "feature-1"}\n{"run": "main-1"}\n')

    def test_a_rewritten_standing_row_is_refused(self):
        rewritten = '{"run": "base-1-rewritten"}\n{"run": "base-2"}\n'
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, rewritten + '{"run": "feature-1"}\n',
                BASE_ROWS + '{"run": "main-1"}\n',
            )
        )
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, BASE_ROWS + '{"run": "feature-1"}\n',
                rewritten + '{"run": "main-1"}\n',
            )
        )

    def test_a_deleted_standing_row_is_refused(self):
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, '{"run": "base-1"}\n',
                BASE_ROWS + '{"run": "main-1"}\n',
            )
        )


class BenchmarkActFixture(unittest.TestCase):
    """A repo whose two landings each append a row to the
    same rows file: the file conflicts on the merge, and
    the conflict carries no decision."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-benchmarks-"))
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
        _write(seed, ROWS_REL, BASE_ROWS)
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature batch")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling batch")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, ROWS_REL, BASE_ROWS + '{"run": "feature-1"}\n')

    def _main_edit(self, seed):
        _write(seed, ROWS_REL, BASE_ROWS + '{"run": "main-1"}\n')

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class BenchmarkActTests(BenchmarkActFixture):
    def test_rows_union_lands_without_adjudication(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        # The rows landed unioned: base, then the branch's
        # append, then the sibling's — no row adjudicated.
        self.assertEqual(
            (self.work / ROWS_REL).read_text(encoding="utf-8"),
            BASE_ROWS + '{"run": "feature-1"}\n{"run": "main-1"}\n',
        )
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(reconciled[0]["rows_unioned"], [ROWS_REL])
        self.assertEqual(len(self.records), 1)
        self.assertIn("benchmark rows unioned at landing", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class BenchmarkRewriteActTests(BenchmarkActFixture):
    """A side that rewrote a standing row did not append:
    the union refuses, and the conflict flags as content."""

    def _feature_edit(self, seed):
        _write(
            seed, ROWS_REL,
            '{"run": "base-1-rewritten"}\n{"run": "base-2"}\n'
            '{"run": "feature-1"}\n',
        )

    def test_a_rewritten_row_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("append-only union cannot take", flags[0]["issue"])
        self.assertEqual(self.records, [])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, self.feature_sha)


CAP_REL = "design/file-cap-baseline.json"
LEDGER_REL = "design/baseline-growth.json"
LEDGER_SEED = {
    "baseline": CAP_REL,
    "path": "src/old.py",
    "from": 120,
    "to": 150,
    "reason": "the seed landing's growth",
    "issue": "#100",
}
BIG_RAISE = {"from": 150, "to": 200, "reason": "alpha growth", "issue": "#111"}
OTHER_RAISE = {"from": None, "to": 180, "reason": "beta entry", "issue": "#222"}


def _baseline_text(entries):
    return json.dumps(entries) + "\n"


def _ledger_text(records):
    return json.dumps(records, indent=2) + "\n"


class LedgerUnionTests(unittest.TestCase):
    """The ledger union (issue #760): ours stands
    verbatim, theirs' new records append after it; a
    record both sides carry stands once; a side that is
    not a list of records is refused."""

    def test_two_appends_union_in_order(self):
        ours = _ledger_text([LEDGER_SEED, {**LEDGER_SEED, "path": "src/a.py"}])
        theirs = _ledger_text([LEDGER_SEED, {**LEDGER_SEED, "path": "src/b.py"}])
        merged = watchact._union_ledger_text(ours, theirs)
        records = json.loads(merged)
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/a.py", "src/b.py"],
        )
        # Ours' standing bytes are history: the union is
        # ours' text through its last standing record,
        # with the new record appended after it.
        self.assertTrue(merged.startswith(ours[: ours.rfind("}") + 1]))

    def test_a_record_both_sides_carry_stands_once(self):
        text = _ledger_text([LEDGER_SEED])
        self.assertEqual(watchact._union_ledger_text(text, text), text)

    def test_a_side_that_is_not_a_ledger_is_refused(self):
        good = _ledger_text([LEDGER_SEED])
        self.assertIsNone(watchact._union_ledger_text(good, '{"not": "a list"}\n'))
        self.assertIsNone(watchact._union_ledger_text(good, "not json\n"))
        self.assertIsNone(watchact._union_ledger_text(good, '["a string"]\n'))


class DefaultAssembleLedgerTests(unittest.TestCase):
    """The assembly seam's composition (issue #760): the
    dispatch is the prove side's own assembly against
    the landing's merge base; a tree with no ledger
    dispatches nothing."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-ledger-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.commands: list[list[str]] = []

    def _run(self, stdout="", rc=0):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=rc, stdout=stdout, stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            return watchact.default_assemble_ledger(self.tmp, "base-sha")

    def test_no_ledger_dispatches_nothing(self):
        def forbidden(command, **kwargs):
            raise AssertionError("no dispatch without a ledger")

        with mock.patch.object(watchact.subprocess, "run", forbidden):
            self.assertEqual(
                watchact.default_assemble_ledger(self.tmp, "base-sha"),
                ([], None),
            )

    def test_the_dispatch_carries_the_merge_base(self):
        _write(self.tmp, LEDGER_REL, "[]\n")
        stdout = (
            "growth ledger: appended design/file-cap-baseline.json: "
            "src/big.py 150 -> 200 — alpha growth (#111)\n"
            "growth ledger: 1 record(s) assembled at landing\n"
            "RESULT PASS\n"
        )
        appended, refusal = self._run(stdout=stdout)
        self.assertIsNone(refusal)
        self.assertEqual(
            appended,
            ["design/file-cap-baseline.json: src/big.py 150 -> 200 "
             "— alpha growth (#111)"],
        )
        self.assertEqual(len(self.commands), 1)
        command = self.commands[0]
        self.assertIn("--assemble-ledger", command)
        self.assertEqual(command[command.index("--assemble-ledger") + 1], "base-sha")

    def test_a_refusing_assembly_comes_back_as_the_refusal(self):
        _write(self.tmp, LEDGER_REL, "[]\n")
        stdout = (
            "growth ledger: the assembly at landing refused, and "
            "nothing was written:\n"
            "design/file-cap-baseline.json: src/big.py rose from "
            "150 bytes to 200 bytes, and no raise record standing "
            "on the entry covers the move\n"
            "RESULT FAIL\n"
        )
        _appended, refusal = self._run(stdout=stdout, rc=1)
        self.assertIsNotNone(refusal)
        self.assertIn("the growth ledger assembly at landing refused", refusal)
        self.assertIn("no raise record standing on the entry", refusal)


class LedgerActFixture(unittest.TestCase):
    """A repo declaring a growth ledger, whose two
    landings each bank baseline growth with the authored
    half standing on the entry — and neither touches the
    ledger. The baseline conflict is the union's, the
    re-derivation is injected at its settled output, and
    the assembly seam is injected at its boundary: the
    fake performs the assembly's settled output (the two
    records appended through core's own append, the
    descriptions returned), because the assembly itself
    is the prove side's, pinned in its own suite — this
    suite stands alone with core installed, where no
    prove CLI exists to dispatch to."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-ledger-act-"))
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
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED]))
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.base_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature landing")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
        ]))

    def _main_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        # The derivation's settled output over the merged
        # tree: both landings' entries, each carrying its
        # authored half.
        _write(checkout, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))
        return [CAP_REL], [], None

    def _assemble_ok(self, checkout):
        # The assembly's settled output, faked at the
        # seam's boundary: the two landings' records
        # appended to the standing ledger through core's
        # own textual append, their descriptions returned
        # the way the prove side's report names them.
        records = [
            {"baseline": CAP_REL, "path": "src/big.py",
             "from": 150, "to": 200,
             "reason": "alpha growth", "issue": "#111"},
            {"baseline": CAP_REL, "path": "src/other.py",
             "from": None, "to": 180,
             "reason": "beta entry", "issue": "#222"},
        ]
        target = Path(checkout) / LEDGER_REL
        merged = watchact._append_ledger_records_text(
            target.read_text(encoding="utf-8"), records
        )
        self.assertIsNotNone(merged)
        target.write_text(merged, encoding="utf-8")
        return [
            "design/file-cap-baseline.json: src/big.py 150 -> 200 "
            "— alpha growth (#111)",
            "design/file-cap-baseline.json: src/other.py None -> 180 "
            "— beta entry (#222)",
        ], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "assemble_ledger": self._assemble_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class LedgerActTests(LedgerActFixture):
    def test_the_act_assembles_both_landings_records(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        records = json.loads((self.work / LEDGER_REL).read_text(encoding="utf-8"))
        self.assertEqual(
            [(r["path"], r["from"], r["to"]) for r in records],
            [
                ("src/old.py", 120, 150),
                ("src/big.py", 150, 200),
                ("src/other.py", None, 180),
            ],
        )
        self.assertEqual(records[1]["reason"], "alpha growth")
        self.assertEqual(records[2]["issue"], "#222")
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        self.assertEqual(len(self.records), 1)
        self.assertIn("growth ledger assembled at landing", self.records[0])
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(len(reconciled[0]["ledger_appended"]), 2)


class LedgerConflictActFixture(LedgerActFixture):
    """The old world's shape: both landings hand-appended
    their records to the ledger's tail, so the ledger
    itself conflicts on the merge. The union takes both;
    the assembly then finds every record already
    standing and appends nothing."""

    FEATURE_RECORD = {
        "baseline": CAP_REL, "path": "src/big.py",
        "from": 150, "to": 200,
        "reason": "alpha growth", "issue": "#111",
    }
    MAIN_RECORD = {
        "baseline": CAP_REL, "path": "src/other.py",
        "from": None, "to": 180,
        "reason": "beta entry", "issue": "#222",
    }

    def _feature_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED, self.FEATURE_RECORD]))

    def _main_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED, self.MAIN_RECORD]))

    def _assemble_ok(self, checkout):
        # Both records already stand — the union carried
        # them — so the assembly appends nothing.
        return [], None


class LedgerConflictActTests(LedgerConflictActFixture):
    def test_a_hand_carried_ledger_conflict_unions_without_a_flag(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        records = json.loads((self.work / LEDGER_REL).read_text(encoding="utf-8"))
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/big.py", "src/other.py"],
        )
        transitions = [e.get("transition") for e in events]
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        self.assertIn("growth ledger reconciled at landing", self.records[0])


WF_REL = ".github/workflows/gameright.yml"


class WorkflowsRegenActTests(ActFixture):
    """Issue #738: the workflows regeneration runs on every
    act, and a refusal flags like any other valid issue."""

    def test_every_act_regenerates_and_records_nothing_when_settled(self):
        calls = []

        def settled(checkout):
            calls.append(checkout)
            return False, None

        events, outcome = self.act(regenerate_workflows=settled)
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(len(calls), 1)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertNotIn("workflows_regenerated", reconciled[0])
        self.assertNotIn("CI workflows regenerated", self.records[0])


class WorkflowsConflictActTests(BenchmarkActFixture):
    """Both landings regenerated the checks workflow their
    own way: the conflict is taken by neither side, and the
    landing regeneration's fresh pair is what lands."""

    def _feature_edit(self, seed):
        super()._feature_edit(seed)
        _write(seed, WF_REL, "name: feature workflows\n")

    def _main_edit(self, seed):
        super()._main_edit(seed)
        _write(seed, WF_REL, "name: main workflows\n")

    def _regen_fresh(self, checkout):
        _write(checkout, WF_REL, "name: fresh workflows\n")
        return True, None

    def act(self, **overrides):
        overrides.setdefault("regenerate_workflows", self._regen_fresh)
        return super().act(**overrides)

    def test_the_workflow_conflict_is_taken_by_neither_side(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(
            (self.work / WF_REL).read_text(encoding="utf-8"),
            "name: fresh workflows\n",
        )
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertTrue(reconciled[0]["workflows_regenerated"])
        self.assertIn("CI workflows regenerated at landing", self.records[0])
        self.assertIn("neither side was taken", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class DefaultWorkflowsSeamTests(unittest.TestCase):
    """The default seam (issue #738): a tree carrying no
    generated workflow regenerates nothing, trivially; a
    tree whose generator cannot settle the workflows
    refuses in plain words."""

    def test_a_tree_with_no_workflows_regenerates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            regenerated, refusal = watchact.default_regenerate_workflows(tmp)
        self.assertFalse(regenerated)
        self.assertIsNone(refusal)

    def test_an_unsettleable_workflow_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workflows = root / ".github" / "workflows"
            workflows.mkdir(parents=True)
            (workflows / "gameright.yml").write_text(
                "name: Fixture checks\n", encoding="utf-8"
            )
            # The generator stands on the tree's
            # declarations: an unreadable one refuses the
            # regeneration, and the seam names the refusal.
            design = root / "design"
            design.mkdir()
            (design / "routes.yaml").write_text(
                "just words, no entries\n", encoding="utf-8"
            )
            regenerated, refusal = watchact.default_regenerate_workflows(tmp)
        self.assertFalse(regenerated)
        self.assertIn(
            "the CI workflow regeneration at landing refused", refusal
        )


def _catalog(src, docs):
    return f"catalog\nsrc: {src}\nmiddle\ndocs: {docs}\nend\n"


def _generated_runs(sha):
    return {
        "check_runs": [
            {"name": "generated", "status": "completed", "conclusion": "failure", "head_sha": sha},
            {"name": "ci", "status": "completed", "conclusion": "success", "head_sha": sha},
        ]
    }


class GeneratedActFixture(unittest.TestCase):
    """A repo whose main lands a source change under a
    PR branch standing red on the generated check alone:
    the branch's catalog stands stale against the merged
    sources. In the plain form the merge composes (the
    two sides edited different lines of the catalog);
    in the conflict form both sides rewrote the same
    line, and the merge conflicts on the surface."""

    conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-gen-"))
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
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "generated/catalog.md", _catalog("one", "a"))
        _write(seed, "src.txt", "one\n")
        _write(seed, "docs/a.md", "a\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.seed_sha = _git(seed, "rev-parse", "HEAD")
        # The PR branch: its own docs work, its catalog
        # regenerated for that work.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "docs/a.md", "a\nb\n")
        if self.conflict:
            _write(seed, "generated/catalog.md", _catalog("one branch", "a b"))
        else:
            _write(seed, "generated/catalog.md", _catalog("one", "a b"))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: the landing changes the source and
        # regenerates its own catalog.
        _git(seed, "checkout", "main")
        _write(seed, "src.txt", "one\ntwo\n")
        _write(seed, "generated/catalog.md", _catalog("one two", "a"))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        # The act's checkout.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        # The watch state: registered; the generated-only
        # red settled at the branch head, and the base
        # fact — read from the compare — shows the base
        # moved under it, so the transition stands fired.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _generated_runs(self.feature_sha),
            base_fact={
                "head_sha": self.feature_sha,
                "base_head": self.main_sha,
                "merge_base": self.seed_sha,
            },
        )
        self.assertIn(
            watchverdict.GENERATED_STALE,
            [e.get("transition") for e in fired],
        )
        self.records: list[str] = []
        self.regen_calls: list = []
        self.verify_calls: list = []
        if self.conflict:
            self.pr_read = {
                "number": PR,
                "mergeable": False,
                "mergeable_state": "dirty",
                "head": {"ref": "feature", "sha": self.feature_sha},
                "base": {"ref": "main", "sha": self.main_sha},
            }
        else:
            self.pr_read = {
                "number": PR,
                "mergeable": True,
                "mergeable_state": "behind",
                "head": {"ref": "feature", "sha": self.feature_sha},
                "base": {"ref": "main", "sha": self.main_sha},
            }

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _regenerate_ok(self, checkout):
        self.regen_calls.append(checkout)
        _write(checkout, "generated/catalog.md",
               "catalog\nsrc: one two\nmiddle\ndocs: a b\nend\ncomposed\n")
        # The tree's generator materializes every registry
        # surface; the act stages them by name.
        _write(checkout, "generated/mcp_tools.json", "{}\n")
        _write(checkout, "generated/jobs.md", "jobs\n")
        return sorted(watchact.REGISTRY_SURFACES), None

    def _verify_ok(self, checkout):
        self.verify_calls.append(checkout)
        return True, [], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "regenerate": self._regenerate_ok,
            "verify": self._verify_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class GeneratedActTests(GeneratedActFixture):
    def test_the_generated_stale_act_cures_a_clean_pr(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertEqual(self._remote_head("feature"), new_head)
        # The regeneration ran on a clean merge — no
        # surface conflict stood to trigger it — and the
        # verify read judged the composed tree.
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        catalog = _git(self.work, "show", f"{new_head}:generated/catalog.md")
        self.assertIn("composed", catalog)
        transitions = [e.get("transition") for e in events]
        self.assertIn("reconciled", transitions)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "generated-stale")
        self.assertEqual(reconciled["mergeable"], "clean")
        # The record names the transition and the landing.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("on the generated-stale transition", text)
        self.assertIn("the landing that caused it", text)
        self.assertIn(self.seed_sha, text)
        self.assertIn(self.main_sha, text)
        self.assertIn("read clean by the verify read", text)
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_a_tree_still_stale_after_regeneration_flags_and_pushes_nothing(self):
        def verify_stale(checkout):
            return False, ["catalog"], None

        events, outcome = self.act(verify=verify_stale)
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "flagged")
        self.assertEqual(outcome["flag"], watchverdict.FLAG_GENERATED_STILL_STALE)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("catalog", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_a_verify_read_that_cannot_judge_flags_and_pushes_nothing(self):
        def verify_refused(checkout):
            return False, [], "the verify read over the composed tree refused: boom"

        events, outcome = self.act(verify=verify_refused)
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        self.assertEqual(self._remote_head("feature"), self.feature_sha)

    def test_without_the_transition_the_act_stands_down(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(state, REPO, PR, _generated_runs(self.feature_sha))
        events, outcome = watchact.reconcile_act(
            state, entry,
            pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, regenerate=self._regenerate_ok,
            verify=self._verify_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)


class GeneratedActConflictTests(GeneratedActFixture):
    conflict = True

    def test_the_generated_stale_act_serves_a_conflicting_pr(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "generated-stale")
        self.assertEqual(reconciled["mergeable"], "conflicting")
        self.assertIn("the conflict resolved by regeneration", self.records[0])


class WaitingActFixture(unittest.TestCase):
    """Issue #1576: a PR still waiting on its checks —
    no verdict stands fired for its head — standing
    conflicting. Main moved under it the same way the
    green fixture's did; the transition stands fired
    through the reconcile read, its runs unsettled."""

    content_conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-waiting-"))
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
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "docs/a.md", "a\n")
        _write(seed, "src.txt", "one\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.seed_sha = _git(seed, "rev-parse", "HEAD")
        # The PR branch: baseline growth banked, label 0.1.1 claimed.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        _write(seed, "changelog/unreleased/0.1.1-feature.md", _entry("feature", "The feature entry."))
        if self.content_conflict:
            _write(seed, "src.txt", "feature\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: a sibling takes 0.1.1 and banks its own growth.
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        _write(seed, "changelog/unreleased/0.1.1-sibling.md", _entry("sibling", "The sibling entry."))
        if self.content_conflict:
            _write(seed, "src.txt", "sibling\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        # The act's checkout.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }
        # The watch state: registered; the head's checks
        # stand in progress and the reconcile read carries
        # the conflicting fact — the waiting-conflicted
        # transition stands fired, and no verdict does.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        unsettled = {"check_runs": [
            {"name": "ci", "status": "in_progress", "conclusion": None,
             "head_sha": self.feature_sha},
            {"name": "lint", "status": "queued", "conclusion": None,
             "head_sha": self.feature_sha},
        ]}
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, unsettled, pr_read=self.pr_read)
        self.assertIn(
            watchverdict.WAITING_CONFLICTED,
            [e.get("transition") for e in fired],
        )
        self.assertFalse(any(e.get("verdict") for e in fired))
        self.records: list[str] = []
        self.regen_calls: list = []
        self.verify_calls: list = []

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _regenerate_ok(self, checkout):
        self.regen_calls.append(checkout)
        return [], None

    def _verify_ok(self, checkout):
        self.verify_calls.append(checkout)
        return True, [], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "regenerate": self._regenerate_ok,
            "verify": self._verify_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class WaitingActTests(WaitingActFixture):
    def test_the_waiting_act_reconciles_in_place(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertNotEqual(new_head, self.feature_sha)
        self.assertEqual(self._remote_head("feature"), new_head)
        # The generated form's course: regeneration over
        # the merged tree, the verify read before the push.
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        transitions = [e.get("transition") for e in events]
        self.assertIn("reconciled", transitions)
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "waiting-conflicted")
        # The record names the transition and the landing.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("on the waiting-conflicted transition", text)
        self.assertIn("stood waiting on its checks", text)
        self.assertIn(self.seed_sha, text)
        self.assertIn(self.main_sha, text)
        self.assertIn("read clean by the verify read", text)
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_a_pr_no_longer_conflicting_is_a_no_op(self):
        read = dict(self.pr_read)
        read["mergeable"] = True
        read["mergeable_state"] = "clean"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_an_unreadable_mergeable_fact_stands_down(self):
        read = dict(self.pr_read)
        read["mergeable"] = None
        read["mergeable_state"] = "unknown"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "mergeable-unknown")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(
            watchverdict.reconcile_failure_count(self.state, REPO, PR), 0)

    def test_without_the_transition_the_act_stands_down(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        events, outcome = watchact.reconcile_act(
            state, entry,
            pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, regenerate=self._regenerate_ok,
            verify=self._verify_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-triggered")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)


class WaitingActContentConflictTests(WaitingActFixture):
    content_conflict = True

    def test_a_content_conflict_flags_to_the_holder(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "flagged")
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("src.txt", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])


if __name__ == "__main__":
    unittest.main()
