from flowstopskit import *  # noqa: F401,F403
import unittest
from flowstopskit import PARK_UNPROVED, SHIPPED, TABLE, problems_of


class RowShapeTests(unittest.TestCase):
    def test_an_unknown_disposition_refuses(self):
        text = SHIPPED + TABLE.replace("failed: retry", "failed: bounce", 1)
        problems = problems_of(text)
        self.assertTrue(any("not a disposition" in p for p in problems), problems)

    def test_retry_carries_no_payload(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed:\n      route: retry\n      step: implement\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("carries no payload" in p for p in problems), problems)

    def test_reenter_names_no_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "    fail:\n      route: re-enter\n      step: implement\n",
            "    fail:\n      route: re-enter\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("names no step" in p for p in problems), problems)

    def test_reenter_an_undeclared_step_refuses(self):
        text = SHIPPED + TABLE.replace("step: implement", "step: sweep")
        problems = problems_of(text)
        self.assertTrue(
            any("'sweep'" in p and "does not declare" in p for p in problems),
            problems,
        )

    def test_reenter_its_own_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  implement:\n    failed: retry\n",
            "  implement:\n    failed:\n      route: re-enter\n      step: implement\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("its own step" in p for p in problems), problems)

    def test_reenter_a_later_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed:\n      route: re-enter\n      step: prove\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("declared" in p and "after" in p for p in problems), problems)

    def test_park_missing_a_part_refuses(self):
        text = SHIPPED + TABLE.replace(
            "      deadline: Before the change is called proved.\n", ""
        )
        problems = problems_of(text)
        self.assertTrue(
            any("no deadline" in p for p in problems), problems
        )

    def test_a_bare_park_refuses_for_its_missing_parts(self):
        text = SHIPPED + TABLE.replace(PARK_UNPROVED, "    unproved: park\n")
        problems = problems_of(text)
        self.assertTrue(any("no question" in p for p in problems), problems)

    def test_a_row_of_no_shape_refuses(self):
        text = SHIPPED + TABLE.replace("failed: retry", "failed: [retry]", 1)
        problems = problems_of(text)
        self.assertTrue(any("one word" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
