"""The merge-up road's positive specimen, re-staged on the cured
stage-2 install gate (issues #2607, #2208): the conflictor half of
an add/add pair.

This file exists to stage the specimen, not to judge a product
surface. It lands on main with this content while the vehicle's
branch carries the same path with different content, so the
merge-up of main into the vehicle's branch conflicts on this
path and its resolution carries content neither parent holds —
the head the standing composition cannot judge whole, on which
the merge-up road speaks. This half stands on main only until
the specimen is read; its removal follows in the same course,
named as the specimen's cleanup.
"""
import unittest

SPECIMEN_LINE = "the conflictor's half of the pair"


class MergeUpSpecimenStage2ConflictorTests(unittest.TestCase):
    def test_the_conflictor_line_stands(self):
        self.assertEqual(SPECIMEN_LINE, "the conflictor's half of the pair")


if __name__ == "__main__":
    unittest.main()
