from __future__ import annotations
"""DD #3131: the landing course's assignment — the
merge act run by the machinery at and after the merge.

The seam specimens judge the act's second half over
injected seams: on a landing with a checkout root
standing, the assignment runs on the merged tree and
its outcome is stated on the PR's face where it
assigned or refused; with no root it stands down by
name in the outcome, and no face record rides it. The
invocation reader's specimens judge the standing
invocation's own answer forms. The paired-landing
specimen at the end is the card's discharge: two
claims-form PRs landing in sequence against a moving
main on a scratch remote — the first through the
consumer's own merge course (the act with its real
assignment performance), the second through a plain
merge the post-merge leg then assigns — entries
unnumbered at their heads, consecutive numbers
assigned by the machinery, no hand touching a number.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gameright.core.watchact import landingact, landingassign


def _run(name, conclusion="success", status="completed"):
    return {"name": name, "status": status,
            "conclusion": conclusion, "head_sha": "abc123"}


def _facts(**over):
    facts = {
        "number": 3131, "state": "open", "draft": False,
        "labels": [], "body": "The work.\n\nRefs #3131\n",
        "head_sha": "abc123", "base_ref": "main",
        "runs": [_run("tests"), _run("prove"),
                 _run("changelog-entry")],
        "required": ["tests", "prove", "changelog-entry"],
        "cards": {}, "changes_requested": False,
        "sweep_labels": {"block": "ci-suppressed",
                         "cure": "cure-ready"},
        "mergeable": True, "mergeable_state": "clean",
    }
    facts.update(over)
    return facts


def _seams(assign_answer):
    calls = {"records": [], "assigns": []}

    def board(repo, pr):
        return _facts()

    def record(repo, pr, text):
        calls["records"].append(text)
        return True

    def merge(repo, pr, sha):
        return True, "merge-sha"

    def face(repo, pr):
        return []

    def assign(repo, base_ref, tree_sha, *, checkout_root):
        calls["assigns"].append(
            (repo, base_ref, tree_sha, checkout_root))
        return assign_answer

    return calls, board, record, merge, face, assign


_ENTRY = {"repo": "ViraXVespa/DepthDriver", "pr": 3131,
          "destination": "watch-land", "branch": ""}


class ActAssignmentTests(unittest.TestCase):
    def test_an_assignment_in_course_is_stated_on_the_face(self):
        answer = {"form": "assigned",
                  "assigned": ["0.4.1-alpha.md"],
                  "commit": "assign-sha", "ground": ""}
        calls, board, record, merge, face, assign = _seams(answer)
        events, outcome = landingact.run_land(
            {}, _ENTRY, board=board, record=record, merge=merge,
            face=face, assign=assign, checkout_root="/roots")
        self.assertTrue(outcome["acted"])
        self.assertEqual(
            calls["assigns"],
            [("ViraXVespa/DepthDriver", "main", "merge-sha",
              "/roots")])
        self.assertEqual(outcome["assignment"]["form"],
                         "assigned")
        self.assertEqual(len(calls["records"]), 2)
        self.assertIn("the merge act's assignment",
                      calls["records"][1])
        self.assertIn("0.4.1-alpha.md", calls["records"][1])
        self.assertEqual(
            events[0]["assignment"]["assigned"],
            ["0.4.1-alpha.md"])

    def test_a_refused_assignment_stands_on_the_face(self):
        answer = {"form": "refused", "assigned": [],
                  "ground": "the invocation refused: a problem"}
        calls, board, record, merge, face, assign = _seams(answer)
        events, outcome = landingact.run_land(
            {}, _ENTRY, board=board, record=record, merge=merge,
            face=face, assign=assign, checkout_root="/roots")
        # The landing stands; the refusal is the leg's
        # work item, stated — never a silent swallow.
        self.assertTrue(outcome["acted"])
        self.assertEqual(len(calls["records"]), 2)
        self.assertIn("assignment refused", calls["records"][1])
        self.assertIn("post-merge leg", calls["records"][1])
        # And the sink event carries the ground beside
        # the form (GR #2912): a refused leg is legible
        # from the caller's records, not only the face.
        self.assertEqual(
            events[0]["assignment"]["ground"],
            "the invocation refused: a problem")

    def test_no_root_stands_the_assignment_down_by_name(self):
        calls, board, record, merge, face, assign = _seams(
            {"form": "assigned", "assigned": ["x"]})
        events, outcome = landingact.run_land(
            {}, _ENTRY, board=board, record=record, merge=merge,
            face=face, assign=assign)
        self.assertTrue(outcome["acted"])
        self.assertEqual(calls["assigns"], [])
        self.assertEqual(outcome["assignment"]["form"],
                         "stood-down")
        self.assertIn("post-merge leg",
                      outcome["assignment"]["ground"])
        self.assertEqual(len(calls["records"]), 1)

    def test_nothing_to_assign_posts_no_second_record(self):
        answer = {"form": "none", "assigned": [], "ground": ""}
        calls, board, record, merge, face, assign = _seams(answer)
        events, outcome = landingact.run_land(
            {}, _ENTRY, board=board, record=record, merge=merge,
            face=face, assign=assign, checkout_root="/roots")
        self.assertTrue(outcome["acted"])
        self.assertEqual(outcome["assignment"]["form"], "none")
        self.assertEqual(len(calls["records"]), 1)


class MergeActReadTests(unittest.TestCase):
    def _runner(self, code, out):
        def run(argv, *, cwd=None, timeout=600):
            self.assertEqual(
                argv[1:], ["doc", "changelog", "land", "--merged"])
            return code, out
        return run

    def test_assign_lines_are_the_assignments(self):
        outcome = landingassign.run_merge_act(
            "/tree", gameright="gameright",
            run=self._runner(
                0, "assign: next-a.md -> 0.4.1-a.md\n"
                   "assign: next-b.md -> 0.4.2-b.md\n"))
        self.assertEqual(outcome["form"], "assigned")
        self.assertEqual(outcome["assigned"],
                         ["0.4.1-a.md", "0.4.2-b.md"])

    def test_a_quiet_answer_is_nothing_to_assign(self):
        outcome = landingassign.run_merge_act(
            "/tree", gameright="gameright",
            run=self._runner(0, "nothing stands\n"))
        self.assertEqual(outcome["form"], "none")

    def test_a_pooled_refusal_is_the_derivations_stand_down(self):
        outcome = landingassign.run_merge_act(
            "/tree", gameright="gameright",
            run=self._runner(
                1, "landing assigns chain numbers; this repo "
                   "derives pooled — its entries ride "
                   "versionless"))
        self.assertEqual(outcome["form"], "stood-down")

    def test_a_refusal_names_its_ground(self):
        outcome = landingassign.run_merge_act(
            "/tree", gameright="gameright",
            run=self._runner(
                1, "the first problem\nthe second problem\n"
                   "RESULT FAIL action=land merged=yes"))
        self.assertEqual(outcome["form"], "refused")
        self.assertEqual(
            outcome["ground"],
            "the first problem; the second problem")

    def _capturing(self, code=0, out="nothing stands\n"):
        argv_seen = []

        def run(argv, *, cwd=None, timeout=600):
            argv_seen.append(list(argv))
            return code, out

        return argv_seen, run

    def test_the_standing_program_is_the_own_interpreter(self):
        # GR #3103: the unnamed program resolves from
        # the invoking process's own environment — its
        # interpreter in module form — never the bare
        # name against the host's PATH.
        self.assertEqual(
            landingassign.standing_program(),
            [sys.executable, "-m", "gameright"])

    def test_an_unnamed_program_rides_the_standing_program(self):
        argv_seen, run = self._capturing()
        outcome = landingassign.run_merge_act("/tree", run=run)
        self.assertEqual(outcome["form"], "none")
        self.assertEqual(
            argv_seen,
            [[sys.executable, "-m", "gameright",
              "doc", "changelog", "land", "--merged"]])

    def test_a_named_sequence_rides_as_its_words(self):
        argv_seen, run = self._capturing()
        landingassign.run_merge_act(
            "/tree", gameright=["/estate/python", "-m",
                                "gameright"], run=run)
        self.assertEqual(
            argv_seen[0][:3],
            ["/estate/python", "-m", "gameright"])


# -- the paired-landing specimen (the card's discharge) --

GAMERIGHT = Path(sys.executable).with_name("gameright")

ENTRY = "bump: patch\nship: yes\nkind: fixed\n\n{prose}\n"


def _git(cwd, *args, check=True):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} refused: {proc.stderr}")
    return proc


def _seed_repo(base: Path):
    """A scratch weekly repo on a bare remote: main
    carrying the weekly declaration, an epoch, a
    changelog with one landed release, and one
    standing numbered entry in its pool."""
    remote = base / "remote.git"
    subprocess.run(["git", "init", "--bare", str(remote)],
                   capture_output=True, check=True)
    work = base / "work"
    subprocess.run(["git", "clone", str(remote), str(work)],
                   capture_output=True, check=True)
    _git(work, "config", "user.name", "Specimen")
    _git(work, "config", "user.email", "specimen@example")
    _git(work, "checkout", "-b", "main")
    (work / "CHANGELOG.md").write_text(
        "# Changelog\n\n## 0.2.0 — 2026-12-08\n\nFoundation.\n")
    pool = work / "changelog" / "unreleased"
    pool.mkdir(parents=True)
    (work / "changelog" / "mode").write_text("mode: weekly\n")
    (work / "changelog" / "epoch").write_text("epoch: 2026-12-08\n")
    (pool / "0.2.1-standing.md").write_text(
        ENTRY.format(prose="The standing entry."))
    (work / "README.md").write_text("scratch\n")
    _git(work, "add", "-A")
    _git(work, "commit", "-m", "the standing tree")
    _git(work, "push", "origin", "main")
    return remote, work


def _branch_with_entry(work, remote, branch, slug):
    _git(work, "checkout", "main")
    _git(work, "pull", "--ff-only", "origin", "main")
    _git(work, "checkout", "-b", branch)
    pool = work / "changelog" / "unreleased"
    (pool / f"next-{slug}.md").write_text(
        ENTRY.format(prose=f"The {slug} entry."))
    (work / f"{slug}.txt").write_text(f"{slug}\n")
    _git(work, "add", "-A")
    _git(work, "commit", "-m", f"the {slug} change")
    _git(work, "push", "origin", branch)
    head = _git(work, "rev-parse", "HEAD").stdout.strip()
    _git(work, "checkout", "main")
    return head


def _remote_pool(remote):
    proc = subprocess.run(
        ["git", "--git-dir", str(remote), "ls-tree",
         "--name-only", "main", "changelog/unreleased/"],
        capture_output=True, text=True)
    return sorted(
        line.rsplit("/", 1)[-1]
        for line in proc.stdout.splitlines() if line.strip())


@unittest.skipUnless(
    GAMERIGHT.exists(), "the suite's gameright stands beside it")
class PairedLandingSpecimen(unittest.TestCase):
    """Two claims-form PRs landing in sequence against
    a moving main: the first through the landing act's
    own merge course with the real assignment
    performance, the second through a plain merge the
    post-merge leg then assigns. Consecutive numbers,
    in landing order, no hand touching a number."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.remote, self.work = _seed_repo(base)
        # The machinery's standing clone, seeded from
        # the scratch remote as a deployment's stands.
        self.root = base / "checkouts"
        self.root.mkdir()
        slug = "ViraXVespa-DepthDriver"
        subprocess.run(
            ["git", "clone", str(self.remote),
             str(self.root / slug)],
            capture_output=True, check=True)
        _git(self.root / slug, "config", "user.name",
             "Marty (Muse for Vira)")
        _git(self.root / slug, "config", "user.email",
             "muse@viraxvespa.local")
        self.repo = "ViraXVespa/DepthDriver"

    def _admin_merge(self, branch):
        """A plain merge of the branch into main on the
        remote, performed by an admin clone: GitHub's
        merge in local form. Returns the merge sha."""
        admin = Path(self.tmp.name) / "admin"
        if not admin.exists():
            subprocess.run(
                ["git", "clone", str(self.remote), str(admin)],
                capture_output=True, check=True)
            _git(admin, "config", "user.name", "Admin")
            _git(admin, "config", "user.email", "a@example")
        _git(admin, "checkout", "main")
        _git(admin, "pull", "--ff-only", "origin", "main")
        _git(admin, "fetch", "origin", branch)
        _git(admin, "merge", "--no-ff", f"origin/{branch}",
             "-m", f"Merge {branch}")
        sha = _git(admin, "rev-parse", "HEAD").stdout.strip()
        _git(admin, "push", "origin", "main")
        return sha

    def test_the_paired_landing(self):
        # PR one: a branch carrying its entry unnumbered.
        head_one = _branch_with_entry(
            self.work, self.remote, "pr-one", "alpha")

        def board(repo, pr):
            return _facts(head_sha=head_one)

        records = []

        def record(repo, pr, text):
            records.append(text)
            return True

        def merge(repo, pr, sha):
            return True, self._admin_merge("pr-one")

        def face(repo, pr):
            return []

        def assign(repo, base_ref, tree_sha, *, checkout_root):
            return landingassign.default_assign(
                repo, base_ref, tree_sha,
                checkout_root=checkout_root,
                gameright=str(GAMERIGHT))

        events, outcome = landingact.run_land(
            {}, _ENTRY, board=board, record=record, merge=merge,
            face=face, assign=assign, checkout_root=self.root)
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(outcome["assignment"]["form"],
                         "assigned", outcome["assignment"])
        assigned_one = outcome["assignment"]["assigned"]
        self.assertEqual(len(assigned_one), 1)
        self.assertTrue(
            assigned_one[0].endswith("-alpha.md"),
            assigned_one)
        self.assertIn(assigned_one[0], _remote_pool(self.remote))
        self.assertTrue(
            any(assigned_one[0] in text for text in records),
            records)

        # Main moves under no landing: an unrelated commit.
        _git(self.work, "pull", "--ff-only", "origin", "main")
        (self.work / "drift.txt").write_text("drift\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "an unrelated move")
        _git(self.work, "push", "origin", "main")

        # PR two lands by a plain merge — no consumer
        # drives it — and its entry stands unnumbered.
        _branch_with_entry(
            self.work, self.remote, "pr-two", "beta")
        self._admin_merge("pr-two")
        pool = _remote_pool(self.remote)
        self.assertIn("next-beta.md", pool)

        # The post-merge leg runs the identical merge act
        # over the merged tree at its standing tip.
        tip = subprocess.run(
            ["git", "--git-dir", str(self.remote),
             "rev-parse", "main"],
            capture_output=True, text=True).stdout.strip()
        leg = landingassign.default_assign(
            self.repo, "main", tip, checkout_root=self.root,
            gameright=str(GAMERIGHT))
        self.assertEqual(leg["form"], "assigned", leg)
        self.assertEqual(len(leg["assigned"]), 1)
        self.assertTrue(
            leg["assigned"][0].endswith("-beta.md"), leg)

        # Consecutive numbers, in landing order: alpha
        # took the week's first count standing, beta the
        # next, and no working name remains in the pool.
        def count(name):
            return int(name.split("-")[0].split(".")[2])

        self.assertEqual(
            count(leg["assigned"][0]),
            count(assigned_one[0]) + 1)
        pool = _remote_pool(self.remote)
        self.assertNotIn("next-beta.md", pool)
        self.assertNotIn("next-alpha.md", pool)
        self.assertIn(leg["assigned"][0], pool)


# -- the machinery identity's forms (GR #2815, leg 2) --

from gameright.core.watchact import appcredential


class _FakeRun:
    """The performance's invocations, recorded: the
    clone and fetches answered as standing, the merge
    act answering one assignment, the push answered
    as landed. Every argv stands in ``calls`` for the
    specimen to read."""

    def __init__(self):
        self.calls = []

    def __call__(self, argv, *, cwd=None, timeout=600):
        self.calls.append(list(argv))
        if argv[0] != "git":
            return 0, ("assign: next-a.md -> 0.4.1-a.md\n")
        words = [word for word in argv if word != "-c"
                 and not word.startswith("credential.helper")]
        if "rev-parse" in words:
            return 0, "abc123\n"
        return 0, ""

    def git_calls(self, verb):
        return [call for call in self.calls
                if call[0] == "git" and verb in call]


class MachineryIdentityTests(unittest.TestCase):
    def _assign(self, credential):
        run = _FakeRun()
        with tempfile.TemporaryDirectory() as root:
            outcome = landingassign.default_assign(
                "ViraXVespa/WhatDwellsBelow", "main", "abc123",
                checkout_root=root, gameright="gameright",
                run=run, credential=credential)
        return run, outcome

    def test_a_standing_identity_carries_the_whole_act(self):
        with tempfile.TemporaryDirectory() as root:
            key = Path(root) / "gameright-signal-app.pem"
            key.write_text("specimen key material\n")
            cred = appcredential.AppCredential(key, "123456")
            run, outcome = self._assign(cred)
        self.assertEqual(outcome["form"], "assigned")
        for verb in ("clone", "fetch", "push"):
            for call in run.git_calls(verb):
                self.assertIn("credential.helper=", call)
                helper = next(
                    word for word in call
                    if word.startswith("credential.helper=!"))
                self.assertIn("appcredential", helper)
        configs = [call for call in run.calls
                   if "config" in call and "user.name" in call]
        self.assertEqual(configs[-1][-1], "gameright-signal[bot]")

    def test_a_configured_identity_not_standing_refuses_the_push(self):
        with tempfile.TemporaryDirectory() as root:
            missing = Path(root) / "gameright-signal-app.pem"
            cred = appcredential.AppCredential(missing, "123456")
            run, outcome = self._assign(cred)
        self.assertEqual(outcome["form"], "refused")
        self.assertEqual(outcome["assigned"], ["0.4.1-a.md"])
        self.assertIn("machinery identity does not stand",
                      outcome["ground"])
        # No push was attempted, and no invocation
        # borrowed the host's credential in its place:
        # no credential configuration stands anywhere.
        self.assertEqual(run.git_calls("push"), [])
        for call in run.calls:
            self.assertNotIn("credential.helper=", call)

    def test_no_configuration_keeps_the_standing_form(self):
        run, outcome = self._assign(None)
        self.assertEqual(outcome["form"], "assigned")
        for call in run.calls:
            self.assertNotIn("credential.helper=", call)
        configs = [call for call in run.calls
                   if "config" in call and "user.name" in call]
        self.assertEqual(configs[-1][-1], "Marty (Muse for Vira)")


# -- the preparation's re-stand (GR #2912) --

class PreparationRestandTests(unittest.TestCase):
    """The merged checkout's preparation, run against
    a scratch remote in the deployment's standing
    shape: a standing clone under a checkout root,
    the -merged worktree re-stood per act. The
    re-stand is idempotent whole — over its own
    standing worktree, over an orphan directory a
    crashed act left at the path, and over a locked
    registration an interrupted add left standing."""

    REPO = "ViraXVespa/DepthDriver"
    SLUG = "ViraXVespa-DepthDriver"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.remote = base / "remote.git"
        subprocess.run(["git", "init", "--bare",
                        str(self.remote)],
                       capture_output=True, check=True)
        seed = base / "seed"
        subprocess.run(["git", "clone", str(self.remote),
                        str(seed)],
                       capture_output=True, check=True)
        _git(seed, "config", "user.name", "Specimen")
        _git(seed, "config", "user.email", "specimen@example")
        _git(seed, "checkout", "-b", "main")
        (seed / "tree.txt").write_text("one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the first tree")
        _git(seed, "push", "origin", "main")
        self.seed = seed
        self.root = base / "checkouts"
        self.root.mkdir()
        subprocess.run(
            ["git", "clone", str(self.remote),
             str(self.root / self.SLUG)],
            capture_output=True, check=True)
        self.work = self.root / f"{self.SLUG}-merged"

    def _tip(self):
        proc = subprocess.run(
            ["git", "--git-dir", str(self.remote),
             "rev-parse", "main"],
            capture_output=True, text=True)
        return proc.stdout.strip()

    def _advance(self):
        _git(self.seed, "pull", "--ff-only", "origin", "main")
        (self.seed / "tree.txt").write_text("two\n")
        _git(self.seed, "add", "-A")
        _git(self.seed, "commit", "-m", "the second tree")
        _git(self.seed, "push", "origin", "main")
        return self._tip()

    def _head(self, path):
        return _git(path, "rev-parse", "HEAD").stdout.strip()

    def test_a_preparation_run_twice_stands_both_times(self):
        first = landingassign.prepare_merged_checkout(
            self.root, self.REPO, "main", self._tip())
        self.assertEqual(first, self.work)
        self.assertEqual(self._head(first), self._tip())
        # The second act stands over the first's
        # standing worktree, at the moved tree.
        tip = self._advance()
        second = landingassign.prepare_merged_checkout(
            self.root, self.REPO, "main", tip)
        self.assertEqual(self._head(second), tip)

    def test_a_preparation_over_an_orphan_directory(self):
        # A crashed act's leavings: the path stands as
        # a plain directory, no registration naming it
        # — the live DepthDriver state that refused
        # every cycle as "already exists".
        self.work.mkdir()
        (self.work / "stale.txt").write_text("leavings\n")
        stood = landingassign.prepare_merged_checkout(
            self.root, self.REPO, "main", self._tip())
        self.assertEqual(self._head(stood), self._tip())
        self.assertFalse((self.work / "stale.txt").exists())

    def test_a_preparation_over_a_locked_registration(self):
        # An interrupted add's standing: the worktree
        # registered and locked "initializing" — the
        # live GameRight state a single --force
        # refuses to remove.
        stood = landingassign.prepare_merged_checkout(
            self.root, self.REPO, "main", self._tip())
        gitdir = (self.root / self.SLUG / ".git"
                  / "worktrees" / self.work.name)
        (gitdir / "locked").write_text("initializing\n")
        listing = _git(self.root / self.SLUG, "worktree",
                       "list", "--porcelain").stdout
        self.assertIn("locked initializing", listing)
        tip = self._advance()
        restood = landingassign.prepare_merged_checkout(
            self.root, self.REPO, "main", tip)
        self.assertEqual(self._head(restood), tip)


class PushGroundTests(unittest.TestCase):
    """A push refusal's ground is the remote's whole
    answer — its problem lines, not only its last
    line (GR #2912): the tail alone ("failed to push
    some refs") names nothing, and the leg's records
    are where its desk reads."""

    def test_the_push_refusal_carries_the_remote_lines(self):
        def run(argv, *, cwd=None, timeout=600):
            if "push" in argv:
                return 1, (
                    "remote: error: GH006: Protected "
                    "branch update failed\n"
                    " ! [remote rejected] HEAD -> main "
                    "(protected branch hook declined)\n"
                    "error: failed to push some refs to "
                    "'https://github.com/x.git'")
            if argv[0] != "git":
                return 0, "assign: next-a.md -> 0.4.1-a.md\n"
            if "rev-parse" in argv:
                return 0, "abc123\n"
            return 0, ""

        with tempfile.TemporaryDirectory() as root:
            outcome = landingassign.default_assign(
                "ViraXVespa/WhatDwellsBelow", "main",
                "abc123", checkout_root=root,
                gameright="gameright", run=run)
        self.assertEqual(outcome["form"], "refused")
        self.assertEqual(outcome["assigned"], ["0.4.1-a.md"])
        self.assertIn("GH006", outcome["ground"])
        self.assertIn("remote rejected", outcome["ground"])
        self.assertIn("failed to push some refs",
                      outcome["ground"])


if __name__ == "__main__":
    unittest.main()
