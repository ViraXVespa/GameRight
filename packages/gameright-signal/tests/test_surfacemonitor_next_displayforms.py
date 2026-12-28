from __future__ import annotations
import json
import unittest
from gameright.signal.surfacemonitor import activity_summary


def call(name: str, arguments: dict) -> dict:
    return {"name": name, "arguments": json.dumps(arguments)}


class ReadFormTests(unittest.TestCase):
    """A read states `read {filename}` — her specimen's
    form — over the argument the rule names: the file
    tools state the path they act on under target_file
    (the standing specimen's key, which no digest key
    named) or path."""

    def test_a_read_states_its_filename(self):
        self.assertEqual(
            activity_summary(call("muse.read", {"path": "a/b.md"})),
            "read b.md")
        self.assertEqual(
            activity_summary(call("read_file",
                                  {"target_file": "docs/x.md"})),
            "read x.md")
        self.assertEqual(
            activity_summary(call("read", {"path": "~/w/design.md"})),
            "read design.md")

    def test_a_filename_stands_over_either_separator(self):
        self.assertEqual(
            activity_summary(call(
                "read_file",
                {"target_file": "C:\\Users\\Vira\\signal\\serve.py"})),
            "read serve.py")

    def test_a_trailing_separator_names_the_directory_it_ends_at(self):
        self.assertEqual(
            activity_summary(call("muse.read", {"path": "/abs/dir/"})),
            "read dir")

    def test_a_root_path_with_no_filename_keeps_the_generic_form(self):
        self.assertEqual(
            activity_summary(call("muse.read", {"path": "/"})),
            "muse.read: /")

    def test_a_read_with_no_path_states_its_name_alone(self):
        self.assertEqual(activity_summary(call("read_file", {})),
                         "read_file")


class ExecFormTests(unittest.TestCase):
    """An exec states its command's head in short form:
    the first segment carrying the act, cut at the
    separators standing outside quotes and at ten words
    where the segment runs longer."""

    def test_a_plain_command_states_itself(self):
        self.assertEqual(
            activity_summary(call("muse.exec",
                                  {"command": "git status --short"})),
            "git status --short")
        self.assertEqual(
            activity_summary(call("run_terminal_command",
                                  {"command": "prove"})),
            "prove")

    def test_a_leading_cd_segment_is_passed_over(self):
        self.assertEqual(
            activity_summary(call(
                "run_terminal_command",
                {"command": "cd ~/workspace/GameRight && gh issue view"
                            " 2422 --repo ViraXVespa/GameRight"})),
            "gh issue view 2422 --repo ViraXVespa/GameRight")

    def test_a_command_standing_as_navigation_states_itself(self):
        self.assertEqual(
            activity_summary(call("muse.exec",
                                  {"command": "cd ~/workspace"})),
            "cd ~/workspace")

    def test_the_head_cuts_at_a_pipe(self):
        self.assertEqual(
            activity_summary(call(
                "run_terminal_command",
                {"command": "Get-NetTCPConnection -LocalPort 8790"
                            " | Select-Object LocalAddress"})),
            "Get-NetTCPConnection -LocalPort 8790")

    def test_a_separator_inside_quotes_is_not_a_cut(self):
        self.assertEqual(
            activity_summary(call(
                "muse.exec",
                {"command": 'py -3.11 -c "import ast; print(1)"'})),
            'py -3.11 -c "import ast; print(1)"')

    def test_leading_assignments_are_passed_over(self):
        self.assertEqual(
            activity_summary(call(
                "exec", {"command": "FOO=bar python3 -m pytest -x"})),
            "python3 -m pytest -x")

    def test_an_argv_list_states_its_join(self):
        self.assertEqual(
            activity_summary(call(
                "exec", {"command": ["git", "log", "--oneline", "-3"]})),
            "git log --oneline -3")

    def test_the_head_cuts_at_ten_words(self):
        command = " ".join(f"w{i}" for i in range(14))
        self.assertEqual(
            activity_summary(call("muse.exec", {"command": command})),
            " ".join(f"w{i}" for i in range(10)))


class SearchFormTests(unittest.TestCase):
    """A search states its query as the call's statement:
    the rule reads the pattern (or the query) itself,
    where the generic digest's key order read a grep's
    path first and stated the directory instead."""

    def test_a_grep_states_its_pattern_over_its_path(self):
        self.assertEqual(
            activity_summary(call("grep", {"pattern": "signal deliver",
                                           "path": "packages/"})),
            "grep signal deliver")

    def test_a_search_tool_states_its_query(self):
        self.assertEqual(
            activity_summary(call("search_tool",
                                  {"query": "gameright look changed"})),
            "search gameright look changed")

    def test_a_grep_with_no_pattern_keeps_the_generic_form(self):
        self.assertEqual(
            activity_summary(call("grep", {"path": "packages/"})),
            "grep: packages/")


class PathFamilyFormTests(unittest.TestCase):
    """The cheap tail rules, in the read rule's shape:
    write, edit, and list state their verb and the
    filename they act on."""

    def test_the_tail_forms(self):
        self.assertEqual(
            activity_summary(call("muse.write", {"path": "a/b/c.py"})),
            "write c.py")
        self.assertEqual(
            activity_summary(call("search_replace",
                                  {"target_file": "x/y.md"})),
            "edit y.md")
        self.assertEqual(
            activity_summary(call("list_dir",
                                  {"path": "/home/hatch/workspace"})),
            "list workspace")


class WithholdingTests(unittest.TestCase):
    """A withheld call stays name-alone under every form,
    the withholding stated: the screen runs over the
    argument the rule names, as it runs over the generic
    digest, and no form routes around it."""

    def test_a_ruled_call_the_screen_withholds(self):
        self.assertEqual(
            activity_summary(call(
                "grep", {"pattern": "token = abcdefgh12345678"})),
            "grep — detail withheld by the reader screen")

    def test_an_over_cap_argument_is_withheld(self):
        self.assertEqual(
            activity_summary(call(
                "search_tool", {"query": "x" * 121})),
            "search_tool — detail withheld by the reader screen")


class GenericFormStandingTests(unittest.TestCase):
    """A tool no rule names keeps the generic form whole:
    the tool's name and its screened digest, the spawn's
    brief by the source's stated extraction."""

    def test_an_unruled_tool_keeps_the_generic_form(self):
        self.assertEqual(
            activity_summary(call("muse.memory_search",
                                  {"query": "gist route"})),
            "muse.memory_search: gist route")

    def test_a_spawn_keeps_its_brief_form(self):
        self.assertEqual(
            activity_summary(call("subagent.spawn",
                                  {"message": "TASK: Do the thing"})),
            "subagent.spawn: TASK: Do the thing")


if __name__ == "__main__":
    unittest.main()
