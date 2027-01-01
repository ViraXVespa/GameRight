import unittest
from gameright.core.statusprsubmit.scaffold import (
    branch_facts,
    repo_from_remote,
    scaffold_text,
    slug_for,
    uncompleted_sites,
)
from statusprsubmitkit import COMPLETED_ENTRY


class BranchFactsTests(unittest.TestCase):
    def test_the_seat_form(self):
        self.assertEqual(
            branch_facts("seat/3035-pr-submit"), (3035, "pr-submit")
        )

    def test_the_build_form(self):
        self.assertEqual(
            branch_facts("build/3026-assignment-notation"),
            (3026, "assignment-notation"),
        )

    def test_a_branch_without_a_number(self):
        self.assertEqual(branch_facts("fix-typo"), (None, "fix-typo"))


class SlugTests(unittest.TestCase):
    def test_the_slug_is_the_words_with_the_issue_behind(self):
        self.assertEqual(
            slug_for("seat/3035-pr-submit"), ("pr-submit-3035", 3035)
        )

    def test_an_override_names_the_slug_outright(self):
        self.assertEqual(
            slug_for("seat/3035-pr-submit", "my-own-words"),
            ("my-own-words", 3035),
        )

    def test_no_issue_and_no_override_names_no_slug(self):
        self.assertEqual(slug_for("fix-typo"), (None, None))

    def test_a_slug_outside_the_working_shape_names_none(self):
        self.assertEqual(
            slug_for("seat/3035-pr-submit", "Not A Slug"), (None, 3035)
        )


class CompletionTests(unittest.TestCase):
    def test_the_scaffold_stands_wholly_uncompleted(self):
        self.assertEqual(
            uncompleted_sites(scaffold_text(3035)),
            ["bump", "ship", "kind", "summary"],
        )

    def test_a_completed_entry_carries_no_site(self):
        self.assertEqual(uncompleted_sites(COMPLETED_ENTRY), [])


class RemoteTests(unittest.TestCase):
    def test_the_remote_shapes(self):
        for url in (
            "https://github.com/specimen/repo.git",
            "https://github.com/specimen/repo",
            "git@github.com:specimen/repo.git",
            "ssh://git@github.com/specimen/repo.git",
        ):
            self.assertEqual(repo_from_remote(url), "specimen/repo", url)

    def test_a_local_path_names_no_repo(self):
        self.assertIsNone(repo_from_remote("/tmp/specimen/remote.git"))
        self.assertIsNone(repo_from_remote(""))


if __name__ == "__main__":
    unittest.main()
