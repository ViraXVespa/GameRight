"""The decisions check and the lag check
(incorporation slice 5, issue #534; the programme is
#526, design §2.4 and §4): the register parse (the
entry grammar, subjects, quotes, section-date
inheritance), the citation verdicts (a pointer that
resolves, the register's own verbatim, the named
defect classes, the unverified state), the Open
entries against the record (already-decided,
stale-decided, the thread-moved note), the card use
(the falsified "undecided", the genuinely undecided,
the unresolvable claim), the lag stamps (fresh,
stale past the declared bound, unstamped, malformed,
unreadable), the path resolution (the --register
override, the config's decisions: setting), and the
handlers' plain-words refusals.

Fixture registers are written in the register's own
shape, modelled on the live open-decisions.md. Board
reads go through the module's ``_gh_json`` seam,
patched here. No test touches the live register or
the live boards; the handler tests run over
temporary trees."""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusdecisions, statuspacket
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusdecisions import (
    parse_register,
    parse_stamp,
    run_cards,
    run_decisions_check,
    run_lag_check,
)

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)

ISSUE_PATH = "repos/acme/widgets/issues/9"
COMMENTS_PATH = "repos/acme/widgets/issues/9/comments?per_page=100&page=1"
COMMENT_PATH = "repos/acme/widgets/issues/comments/42424242"

SOUND = """\
# Open Decisions — the register

## Open

- **The host-path question (GameRight #486).** Opened
  2026-12-10; awaits the Author's ruling on the general
  question.

## Decided 2026-12-13

- **The mode question (Vira, 2026-12-13): "Shadow
  first."** Settled in the main chat.
- **The widget question (acme/widgets#9).** Ruled
  2026-12-12 — the record stands at
  https://github.com/acme/widgets/issues/9#issuecomment-42424242.
"""

SOUND_GH = None  # built below, once fake_gh exists


def fake_gh(bodies):
    def _fake(*args):
        # args: ("api", "repos/acme/widgets/issues/9")
        return bodies.get(args[-1])

    return _fake


SOUND_GH = fake_gh(
    {
        COMMENT_PATH: {"body": "The ruling stands here."},
        ISSUE_PATH: {"state": "open", "body": "The widget question."},
        COMMENTS_PATH: [],
    }
)


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run_register(text, gh=SOUND_GH, files=None):
    """(found, section) for a register written into a
    temp tree, the board seam patched for the run."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_tree(root, {"open-decisions.md": text, **(files or {})})
    with mock.patch.object(statusdecisions, "_gh_json", gh):
        found, section = run_decisions_check(
            root / "open-decisions.md", now=NOW, root=root
        )
    tmp.cleanup()
    return found, section


def defects_of(section):
    return [
        defect["kind"]
        for entry in section["entries"]
        for defect in entry["defects"]
    ]


class ParseRegisterTests(unittest.TestCase):
    def test_entries_sections_and_inherited_dates(self):
        register = parse_register(SOUND)
        entries = register["entries"]
        self.assertEqual(
            [e["section"] for e in entries],
            ["open", "decided", "decided"],
        )
        # Both decided entries carry their own dates
        # (the widget entry's text names 2026-12-12);
        # inheritance from the heading is pinned by
        # the mode entry of the citation tests' bare
        # fixtures and by the parse below.
        self.assertEqual(entries[1]["date"], "2026-12-13")
        self.assertEqual(entries[2]["date"], "2026-12-12")
        self.assertEqual(entries[0]["date"], "2026-12-10")

    def test_subjects_and_quotes(self):
        register = parse_register(SOUND)
        open_entry, mode_entry, widget_entry = register["entries"]
        # A desk-word reference names a bare subject.
        self.assertEqual(
            [(s["repo"], s["number"]) for s in open_entry["subjects"]],
            [(None, 486)],
        )
        self.assertEqual(mode_entry["quotes"], ["Shadow first."])
        self.assertEqual(
            [(s["repo"], s["number"]) for s in widget_entry["subjects"]],
            [("acme/widgets", 9)],
        )

    def test_numbered_and_decided_lines_are_entries(self):
        text = (
            "## Decided 2026-12-09\n\n"
            "0. **DECIDED 2026-12-09 — the first thing.**\n\n"
            "DECIDED — 12. **The twelfth thing (Vira,\n"
            "2026-12-09).**\n\n"
            "- **The undated thing.** It carries no date "
            "of its own.\n"
        )
        register = parse_register(text)
        self.assertEqual(len(register["entries"]), 3)
        self.assertTrue(
            all(e["section"] == "decided" for e in register["entries"])
        )
        # An entry with no date of its own inherits
        # its section heading's.
        self.assertEqual(register["entries"][2]["date"], "2026-12-09")


class CitationTests(unittest.TestCase):
    def test_the_sound_register_passes(self):
        found, section = run_register(SOUND)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["cited"], 2)
        decided = [e for e in section["entries"] if e["section"] == "decided"]
        self.assertEqual(decided[0]["citation"], "in-register")
        self.assertEqual(decided[1]["citation"], "pointer")

    def test_uncited_decision_is_a_defect(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The orphan ruling.** Ruled 2026-12-12 in "
            "the main chat, they said.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["uncited-decision"])

    def test_a_decided_entry_with_no_date_is_uncited(self):
        text = (
            "## Decided\n\n"
            '- **The timeless ruling (Vira): "Ship it."**\n'
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["uncited-decision"])

    def test_a_bare_reference_is_an_unresolvable_citation(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The bare ruling.** Ruled 2026-12-12 — see "
            "DD #1234 for the record.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            defects_of(section), ["unresolvable-citation"]
        )

    def test_a_pointer_that_cannot_be_read_is_unverified(self):
        found, section = run_register(SOUND, gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        widget = section["entries"][2]
        self.assertTrue(widget["unverifiable"])

    def test_a_quote_its_source_does_not_carry_is_a_defect(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The misquoted ruling (acme/widgets#9).** "
            'Ruled 2026-12-12: "Never ship on a Friday." '
            "Record: https://github.com/acme/widgets/"
            "issues/9#issuecomment-42424242.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["unresolved-quote"])

    def test_a_quote_its_source_carries_resolves(self):
        gh = fake_gh(
            {COMMENT_PATH: {"body": "Ruling: Never ship on a Friday."}}
        )
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The quoted ruling (acme/widgets#9).** "
            'Ruled 2026-12-12: "Never ship on a Friday." '
            "Record: https://github.com/acme/widgets/"
            "issues/9#issuecomment-42424242.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["entries"][0]["citation"], "pointer")

    def test_a_file_citation_resolves_against_the_tree(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The filed ruling.** Ruled 2026-12-12: "
            '"Keep the gate." Record: '
            "file:notes/ruling.md#L1-L2.\n"
        )
        found, section = run_register(
            text,
            files={"notes/ruling.md": "Keep the gate.\nSo recorded.\n"},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["entries"][0]["citation"], "pointer")

    def test_an_empty_register_is_defective_never_passed(self):
        found, section = run_register("# Open Decisions\n\n## Open\n")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")

    def test_a_missing_register_is_unverified(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        found, section = run_decisions_check(
            Path(tmp.name) / "open-decisions.md", now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class OpenEntryTests(unittest.TestCase):
    def test_an_open_entry_over_a_decided_subject_is_already_decided(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n\n"
            "## Decided 2026-12-12\n\n"
            "- **The widget question (acme/widgets#9).** "
            'Ruled 2026-12-12 (Vira): "Ship it."\n'
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["already-decided"])

    def test_an_open_entry_over_a_closed_issue_is_stale(self):
        gh = fake_gh({ISSUE_PATH: {"state": "closed", "body": "Done."}})
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["stale-decided"])

    def test_thread_movement_is_a_note_not_a_defect(self):
        gh = fake_gh(
            {
                ISSUE_PATH: {"state": "open", "body": "The question."},
                COMMENTS_PATH: [
                    {
                        "body": "Any news on this?",
                        "created_at": "2026-12-12T00:00:00Z",
                    }
                ],
            }
        )
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "PASS")
        notes = [
            note["kind"]
            for entry in section["entries"]
            for note in entry["notes"]
        ]
        self.assertEqual(notes, ["thread-moved"])

    def test_an_open_entry_whose_issue_cannot_be_read_is_unverified(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class CardTests(unittest.TestCase):
    def cards(self, text, issues, gh=SOUND_GH):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        write_tree(root, {"open-decisions.md": text})
        with mock.patch.object(statusdecisions, "_gh_json", gh):
            found, summary = run_cards(
                root / "open-decisions.md", issues, now=NOW, root=root
            )
        tmp.cleanup()
        return found, summary

    def test_a_card_whose_undecided_claim_is_falsified(self):
        # The 2026-12-11 re-ask, pinned: the register
        # records the ruling, its citation resolves,
        # and the card may not be presented as open.
        found, summary = self.cards(SOUND, ["acme/widgets#9"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "already-decided")
        self.assertTrue(
            any("ALREADY DECIDED" in line for line in found.lines)
        )

    def test_a_genuinely_undecided_card_passes(self):
        gh = fake_gh(
            {
                "repos/acme/widgets/issues/77": {
                    "state": "open",
                    "body": "A fresh question.",
                }
            }
        )
        found, summary = self.cards(SOUND, ["acme/widgets#77"], gh=gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(summary["worst"], "undecided")

    def test_a_claimed_ruling_that_does_not_resolve_is_unverified(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The widget question (acme/widgets#9).** "
            "Ruled 2026-12-12 — the record stands at "
            "https://github.com/acme/widgets/issues/9"
            "#issuecomment-42424242.\n"
        )
        found, summary = self.cards(text, ["acme/widgets#9"], gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "unverified")

    def test_a_card_for_a_closed_issue_is_already_decided(self):
        gh = fake_gh({ISSUE_PATH: {"state": "closed", "body": "Done."}})
        found, summary = self.cards(
            "# Register\n\n## Open\n", ["acme/widgets#9"], gh=gh
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "already-decided")

    def test_a_card_already_open_on_the_register_is_not_new(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, summary = self.cards(text, ["acme/widgets#9"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(summary["worst"], "registered-open")

    def test_a_bare_card_is_refused(self):
        found, summary = self.cards(SOUND, ["#9"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "unverified")


class LagTests(unittest.TestCase):
    def lag(self, files, names):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        write_tree(root, files)
        found, section = run_lag_check(
            [root / name for name in names], now=NOW
        )
        tmp.cleanup()
        return found, section

    def test_a_fresh_stamp_passes(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "# Surface\n\n<!-- lag-stamp: reconciled "
                    "2026-12-13T20:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["rows"][0]["state"], "fresh")

    def test_a_stamp_past_its_declared_bound_is_stale(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "# Surface\n\n<!-- lag-stamp: reconciled "
                    "2026-12-10T00:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "stale")

    def test_an_unstamped_surface_is_a_defect(self):
        found, section = self.lag(
            {"surface.md": "# Surface\n\nNo stamp here.\n"},
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "unstamped")

    def test_a_malformed_stamp_is_a_defect(self):
        stamp, problem = parse_stamp(
            "<!-- lag-stamp: reconciled recently against "
            "the board; bound a while -->\n"
        )
        self.assertIsNone(stamp)
        self.assertIsNotNone(problem)
        stamp, problem = parse_stamp(
            "<!-- lag-stamp: reconciled 2026-12-13T20:00:00Z "
            "against the board; bound 1d -->\n"
            "<!-- lag-stamp: reconciled 2026-12-13T21:00:00Z "
            "against the board; bound 1d -->\n"
        )
        self.assertIsNone(stamp)
        self.assertIn("2 stamp lines", problem)

    def test_a_future_stamp_is_malformed(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "<!-- lag-stamp: reconciled "
                    "2026-12-14T00:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "malformed-stamp")

    def test_a_missing_surface_is_unverified(self):
        found, section = self.lag({}, ["absent.md"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class ConfigAndHandlerTests(unittest.TestCase):
    def make_ctx(self, command_id, args):
        registry = Registry()
        definitions.register(registry)
        group, name = command_id.split(" ", 1)
        command = registry.get(group, name)
        out = Reporter(io.StringIO())
        return Context(command, args, out, registry), out

    def test_the_decisions_path_layers_like_gates(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_tree(
            root,
            {
                "design/status.yaml": (
                    "decisions: reg/top.md\n"
                    "requesters:\n"
                    "  hub:\n"
                    "    decisions: reg/hub.md\n"
                )
            },
        )
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        self.assertEqual(config.decisions, "reg/top.md")
        watch = statuspacket.resolve_watch(config, "hub", None, "", "")
        self.assertEqual(watch.decisions, "reg/hub.md")
        watch = statuspacket.resolve_watch(config, "other", None, "", "")
        self.assertEqual(watch.decisions, "reg/top.md")

    def test_handler_reads_the_configured_register(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_tree(
            root,
            {
                "design/status.yaml": "decisions: reg/custom.md\n",
                "reg/custom.md": SOUND,
            },
        )
        ctx, out = self.make_ctx(
            "status decisions-check",
            SimpleNamespace(
                root=str(root), requester="", register="", issue=[]
            ),
        )
        with mock.patch.object(statusdecisions, "_gh_json", SOUND_GH):
            status, fields = statusdecisions.decisions_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")
        self.assertIn(str(Path("reg") / "custom.md"), out.buffered[0])

    def test_handler_register_override_skips_the_config(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        register = root / "elsewhere.md"
        register.write_text(SOUND, encoding="utf-8")
        ctx, out = self.make_ctx(
            "status decisions-check",
            SimpleNamespace(
                root="", requester="", register=str(register), issue=[]
            ),
        )
        with mock.patch.object(statusdecisions, "_gh_json", SOUND_GH):
            status, _fields = statusdecisions.decisions_check(ctx)
        self.assertEqual(status, "PASS")

    def test_lag_handler_refuses_no_surfaces(self):
        ctx, out = self.make_ctx(
            "status lag-check", SimpleNamespace(surface=[])
        )
        status, fields = statusdecisions.lag_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-surface")
        self.assertTrue(
            any("REFUSED" in line for line in out.buffered)
        )


class RegistrationTests(unittest.TestCase):
    def test_both_commands_are_registered(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("decisions-check", "lag-check"):
            command = registry.get("status", name)
            self.assertEqual(command.group, "status")
            self.assertEqual(mcp.ACCESS[f"status {name}"], "read")


if __name__ == "__main__":
    unittest.main()
