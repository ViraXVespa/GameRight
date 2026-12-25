"""The checkpoint mechanism gate (issue #505): the step-line
grammar and its references, the substrate reads, the section's
verdicts — live, spent, unresolved, unverified, human, bare —
the standalone run's refusals and its untouched watermarks,
and the report path's structured section.

Every GitHub read is fixture output injected by patching the
gh seams, as in test_statusactive; substrate commands are
patched at the module's own seam, except one test that runs a
real command. Windows are pinned by passing an explicit run
instant. No test touches the network.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, platformfact, statusmechanism, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statusmechanism import (
    compute_section,
    extract_references,
    parse_next_steps,
    resolve_references,
    run_mechanism_check,
)
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number, "title": f"PR {number}", "state": state,
        "createdAt": created, "mergedAt": merged,
    }


class FakeGh:
    """The seams' fixture: list reads by repo (issues, PRs,
    and comment-carrying open issues, known by the --json
    field list), and single-number views for the probe,
    keyed (verb, repo, number) — a view the fixture does not
    carry answers None, as a failed gh call does."""

    def __init__(self, issues=None, prs=None, comments=None, views=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}
        self.views = views or {}

    def __call__(self, *args):
        verb, action = args[0], args[1]
        repo = args[args.index("--repo") + 1]
        if action == "view":
            record = self.views.get((verb, repo, int(args[2])))
            return json.dumps(record) if record is not None else None
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if verb == "issue" and "comments" in fields:
            data = self.comments.get(repo, [])
        elif verb == "issue":
            data = self.issues.get(repo, [])
        else:
            data = self.prs.get(repo, [])
        return json.dumps(data)


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }

def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def fake_substrates(outputs):
    """Patch the substrate seam: {command: (output, problem)}."""

    def run(command, root):
        return outputs.get(
            command, (None, "no such command in the fixture")
        )

    return mock.patch.object(statusmechanism, "_substrate_output", run)


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def board(repo, prs=(), issues=(), claims=0, problem=""):
    return {
        "repo": repo,
        "open_prs": set(prs) if problem == "" else None,
        "open_issues": set(issues) if problem == "" else None,
        "live_claims": claims if problem == "" else None,
        "problem": problem,
    }


def substrates(**kinds):
    """A substrates read by hand: each kind maps to a
    (command, output, problem) triple; an undeclared kind is
    the default empty entry."""
    out = {}
    for kind in statuspacket.MECHANISM_KINDS:
        command, output, problem = kinds.get(kind, ("", None, ""))
        out[kind] = {
            "command": command, "output": output, "problem": problem,
        }
    return out


def section_for(text, boards, subs=None, resolutions=None):
    steps = parse_next_steps(text)
    if resolutions is None:
        resolutions = resolve_references(steps, boards)
    return compute_section(
        steps, boards, resolutions, subs or substrates(), "prov"
    )


CHECKPOINT = """\
# Driver checkpoint

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge, with laptop-queue jobs behind it.

## Program 2 — Gadgets
Next step (live mechanism): Vira's review pass decides the gadgets question.
"""

CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
    mechanisms:
      queue: queue-status
      worker: worker-list
"""

QUEUE_LIVE = ("queue-status", "pending: 1 file(s)\nrunning: 1 file(s)\ndone: 3 file(s)\n", "")
WORKERS_LIVE = ("worker-list", "worker-a\nworker-b\n", "")


def check_tree(config=CONFIG, checkpoint=CHECKPOINT):
    files = {"design/status.yaml": config}
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    return make_tree(files)


def run_check(root, gh, sub_patch=None, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        if sub_patch is None:
            return run_mechanism_check(root, **kwargs)
        with sub_patch:
            return run_mechanism_check(root, **kwargs)


class GrammarTests(unittest.TestCase):
    def test_step_lines_parse_with_their_headings(self):
        steps = parse_next_steps(CHECKPOINT)
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[0]["context"], "Program 1 — Widgets")
        self.assertEqual(steps[1]["context"], "Program 2 — Gadgets")
        self.assertTrue(steps[0]["text"].startswith("the running worker"))

    def test_only_step_lines_are_steps(self):
        text = (
            "# Checkpoint\n\nThe next step is obvious.\n\n"
            "- Next step: a bullet is not a step line.\n\n"
            "Next steps are discussed here.\n"
        )
        self.assertEqual(parse_next_steps(text), [])

    def test_board_references_dedupe_and_keep_order(self):
        refs = extract_references(
            "advancing PRs #10/#11 toward merge, and #10 again, "
            "plus acme/widgets#12"
        )
        boards = [r for r in refs if r["kind"] == "board"]
        self.assertEqual(
            [(r["repo"], r["number"]) for r in boards],
            [("", 10), ("", 11), ("acme/widgets", 12)],
        )

    def test_queue_e_is_not_a_queue_reference(self):
        refs = extract_references("then five-games sweep → Queue E → ship prep")
        self.assertNotIn("queue", [r["kind"] for r in refs])

    def test_the_queue_spellings_match(self):
        for text in ("laptop-queue jobs behind it", "the queue job runs", "a laptop queue read"):
            kinds = [r["kind"] for r in extract_references(text)]
            self.assertIn("queue", kinds, text)

    def test_one_reference_per_kind(self):
        refs = extract_references("the workers wait on the other workers and the loop's loop")
        kinds = [r["kind"] for r in refs]
        self.assertEqual(kinds.count("worker"), 1)
        self.assertEqual(kinds.count("loop"), 1)


class ConfigTests(unittest.TestCase):
    def test_an_unknown_mechanism_kind_is_a_config_problem(self):
        config = CONFIG.replace("queue: queue-status", "flux: flux-status")
        tmp, root = make_tree({"design/status.yaml": config})
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(any("flux" in p for p in problems), problems)

    def test_profile_mechanisms_replace_the_top_level_map(self):
        text = (
            "repos:\n  - acme/widgets\nmechanisms:\n  queue: top-queue\n"
            "requesters:\n  hub:\n    mechanisms:\n      worker: hub-workers\n"
        )
        tmp, root = make_tree({"design/status.yaml": text})
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "", "")
        self.assertEqual(watch.mechanisms, {"worker": "hub-workers"})
        watch = statuspacket.resolve_watch(config, "other", None, "", "")
        self.assertEqual(watch.mechanisms, {"queue": "top-queue"})


class ComputeTests(unittest.TestCase):
    def test_live_board_reference_is_ok(self):
        section = section_for(
            "## P\nNext step: advancing PR #10 toward merge.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["steps"][0]["verdict"], "ok")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "live"
        )

    def test_spent_reference_is_dead(self):
        steps = parse_next_steps("## P\nNext step: advancing PR #10.\n")
        resolutions = {
            ("", 10): {
                "state": "spent", "repo": "acme/widgets",
                "via": "pr", "merged": True,
            }
        }
        section = section_for(
            "## P\nNext step: advancing PR #10.\n",
            [board("acme/widgets")],
            resolutions=resolutions,
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "spent"
        )
        self.assertEqual(section["steps"][0]["verdict"], "dead")
        self.assertEqual(section["state"], "defective")

    def test_unresolved_reference_is_dead(self):
        steps = parse_next_steps("## P\nNext step: advancing #99.\n")
        resolutions = {
            ("", 99): {
                "state": "absent", "repo": "", "via": "", "merged": False,
            }
        }
        section = section_for(
            "## P\nNext step: advancing #99.\n",
            [board("acme/widgets")],
            resolutions=resolutions,
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "unresolved"
        )
        self.assertEqual(section["steps"][0]["verdict"], "dead")

    def test_unread_board_leaves_the_reference_unverified(self):
        section = section_for(
            "## P\nNext step: advancing PR #10 toward merge.\n",
            [board("acme/widgets", problem="could not read")],
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "unverified"
        )
        self.assertEqual(section["steps"][0]["verdict"], "unverified")
        self.assertEqual(section["state"], "partial")

    def test_bare_step_is_the_r6_defect(self):
        section = section_for(
            "## P\nNext step: keep going carefully.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["steps"][0]["verdict"], "bare")
        self.assertEqual(section["state"], "defective")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("mechanism-less" in line for line in lines))

    def test_queue_live_empty_and_undeclared(self):
        text = "## P\nNext step: laptop-queue jobs carry it.\n"
        boards = [board("acme/widgets")]
        live = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "pending: 2 file(s)\nrunning: 0 file(s)\n", "")),
        )
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        empty = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "pending: 0 file(s)\nrunning: 0 file(s)\n", "")),
        )
        self.assertEqual(
            empty["steps"][0]["references"][0]["verdict"], "not-live"
        )
        self.assertEqual(empty["steps"][0]["verdict"], "dead")
        undeclared = section_for(text, boards)
        self.assertEqual(
            undeclared["steps"][0]["references"][0]["verdict"],
            "unverified",
        )
        self.assertEqual(undeclared["state"], "partial")
        self.assertEqual(
            undeclared["substrates"]["queue"]["state"], "undeclared"
        )

    def test_queue_failed_and_unreadable_output_are_unverified(self):
        text = "## P\nNext step: laptop-queue jobs carry it.\n"
        boards = [board("acme/widgets")]
        failed = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", None, "the command exited 1")),
        )
        self.assertEqual(
            failed["steps"][0]["references"][0]["verdict"], "unverified"
        )
        self.assertEqual(failed["substrates"]["queue"]["state"], "failed")
        odd = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "all quiet here\n", "")),
        )
        self.assertEqual(
            odd["steps"][0]["references"][0]["verdict"], "unverified"
        )

    def test_worker_substrate_live_and_empty(self):
        text = "## P\nNext step: the running worker carries it.\n"
        boards = [board("acme/widgets")]
        live = section_for(
            text, boards,
            subs=substrates(worker=("worker-list", "worker-a\n", "")),
        )
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        empty = section_for(
            text, boards,
            subs=substrates(worker=("worker-list", "\n", "")),
        )
        self.assertEqual(empty["steps"][0]["verdict"], "dead")

    def test_loop_reads_the_boards(self):
        text = "## P\nNext step: HQ's own claim loop carries it.\n"
        live = section_for(text, [board("acme/widgets", claims=1)])
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        by_prs = section_for(text, [board("acme/widgets", prs={5})])
        self.assertEqual(by_prs["steps"][0]["verdict"], "ok")
        quiet = section_for(text, [board("acme/widgets")])
        self.assertEqual(
            quiet["steps"][0]["references"][0]["verdict"], "not-live"
        )
        unread = section_for(
            text, [board("acme/widgets", problem="could not read")]
        )
        self.assertEqual(
            unread["steps"][0]["references"][0]["verdict"], "unverified"
        )

    def test_the_owner_is_a_human_gate_not_a_verification(self):
        section = section_for(
            "## P\nNext step: Vira's release lifts the hold.\n",
            [board("acme/widgets")],
        )
        step = section["steps"][0]
        self.assertEqual(step["verdict"], "human-gated")
        self.assertEqual(step["references"][0]["verdict"], "human")
        self.assertEqual(section["state"], "sound")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(
            any("cannot verify a person" in line for line in lines)
        )

    def test_unverified_outranks_the_human_gate(self):
        section = section_for(
            "## P\nNext step: the worker runs until Vira reviews.\n",
            [board("acme/widgets")],
        )
        self.assertEqual(section["steps"][0]["verdict"], "unverified")
        self.assertEqual(section["state"], "partial")

    def test_no_steps_is_a_named_state(self):
        section = section_for(
            "# Checkpoint\n\nNo step lines here.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["state"], "no-steps")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("no next steps" in line for line in lines))

    def test_a_live_reference_carries_a_step_with_unverified_company(self):
        section = section_for(
            "## P\nNext step: the worker advances PR #10.\n",
            [board("acme/widgets", prs={10})],
        )
        step = section["steps"][0]
        self.assertEqual(step["verdict"], "ok")
        self.assertEqual(section["state"], "sound")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("not verified" in line for line in lines))


class StandaloneTests(unittest.TestCase):
    def test_sound_passes_and_writes_nothing(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        state = root / "design" / "status-watermarks.json"
        state.write_text('{"version": 2, "watermarks": {}}\n', encoding="utf-8")
        before = state.read_bytes()
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        found, section = run_check(root, gh, subs)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse((root / "status-packet.json").exists())

    def test_bare_step_fails(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: keep going.\n"
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertEqual(found.fields["problems"], 1)

    def test_spent_reference_fails_through_the_probe(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: advancing PR #10.\n"
        )
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            views={
                ("pr", "acme/widgets", 10): {
                    "state": "MERGED",
                    "mergedAt": "2026-01-15T00:00:00Z",
                }
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "spent"
        )

    def test_no_steps_fails_as_its_named_state(self):
        tmp, root = check_tree(checkpoint="# C\n\nNothing here.\n")
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "no-steps")

    def test_no_checkpoint_configured_refuses(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-checkpoint")
        self.assertIsNone(section)

    def test_missing_checkpoint_file_refuses(self):
        tmp, root = check_tree(checkpoint=None)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "checkpoint-missing")
        self.assertIsNone(section)

    def test_a_real_substrate_command_runs(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: laptop-queue jobs carry it.\n",
        )
        self.addCleanup(tmp.cleanup)
        script = root / "queue_status.py"
        script.write_text(
            "print('pending: 2 file(s)')\nprint('running: 1 file(s)')\n",
            encoding="utf-8",
        )
        config = CONFIG.replace(
            "queue: queue-status", f"queue: {sys.executable} {script}"
        )
        (root / "design" / "status.yaml").write_text(
            config, encoding="utf-8"
        )
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            found, section = run_mechanism_check(
                root, requester="hub", now=NOW
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "live"
        )

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "mechanism-check")
        self.assertFalse(mcp.command_writes(command, {}))
        args = SimpleNamespace(root=str(root), requester="hub", repo=None)
        stream = io.StringIO()
        ctx = Context(command, args, Reporter(stream), registry)
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        gh_patch, path_patch, pypi_patch = patched(FakeGh(prs={"acme/widgets": [pr(10)]}))
        with gh_patch, path_patch, pypi_patch, subs:
            status, fields = statusmechanism.mechanism_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")


ROADMAP = """\
items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""

REPORT_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
    deadlines:
      game release: 2026-01-20T00:00:00Z
    checkpoint: checkpoint.md
checkouts:
  acme/widgets: checkout
"""

REPORT_CHECKPOINT = """\
# Driver checkpoint

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge.

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""


def report_tree(checkpoint=REPORT_CHECKPOINT):
    tmp, root = make_tree(
        {
            "design/status.yaml": REPORT_CONFIG,
            "checkout/design/roadmap.yaml": ROADMAP,
            "checkpoint.md": checkpoint,
        }
    )
    state = {
        "version": 2,
        "watermarks": {"hub": {"acme/widgets": "2026-01-15T12:00:00Z"}},
        "roadmaps": {
            "hub": {
                "acme/widgets": {"done": 1, "total": 2, "percent": 50}
            }
        },
    }
    (root / "design" / "status-watermarks.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    return tmp, root


class PacketSectionTests(unittest.TestCase):
    def test_plain_packet_carries_no_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(root, requester="hub", now=NOW)
        self.assertNotIn("mechanisms", packet)

    def test_packet_with_steps_carries_the_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        steps = parse_next_steps(CHECKPOINT)
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch, subs:
            _found, packet = build_packet(
                root, requester="hub", now=NOW, next_steps=steps
            )
        section = packet["mechanisms"]
        self.assertEqual(section["state"], "sound")
        self.assertEqual(
            [s["verdict"] for s in section["steps"]],
            ["ok", "human-gated"],
        )
        json.dumps(packet)  # the section is packet-shaped: JSON-safe

    def test_report_renders_the_gate_and_carries_its_fields(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mechanism_check"], "sound")
        self.assertEqual(found.fields["mechanism_problems"], 0)
        self.assertIn("Next-step check:", text)
        self.assertIn("not verified", text)

    def test_report_names_a_defective_step(self):
        checkpoint = REPORT_CHECKPOINT.replace(
            "the running worker advances PR #10 toward merge",
            "wrap up the loose ends",
        )
        tmp, root = report_tree(checkpoint=checkpoint)
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mechanism_check"], "defective")
        self.assertEqual(found.fields["mechanism_problems"], 1)
        self.assertIn("mechanism-less", text)


class SubstrateSplitPlatformTests(unittest.TestCase):
    """Issue #946: a declared substrate command is split
    with the platform's grammar — under the Windows
    grammar a backslash path argument arrives intact."""

    def test_a_backslash_argument_arrives_intact_on_windows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "echo_arg.py"
            script.write_text(
                "import sys\nprint(sys.argv[1])\n", encoding="utf-8")
            command = (
                f'{sys.executable} {script} "C:\\queue\\status.py"')
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                output, problem = statusmechanism._substrate_output(
                    command, root)
            self.assertEqual(problem, "")
            self.assertEqual(output.strip(), "C:\\queue\\status.py")


if __name__ == "__main__":
    unittest.main()
