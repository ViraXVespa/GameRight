"""The merge-up road's positive specimen, re-staged on the cured
stage-2 install gate (issues #2607, #2208): the merge-up's
resolution — both halves of the add/add pair, combined.

This file is the resolution's content, which neither parent
holds: the vehicle's half and the conflictor's half standing in
one file. It exists only on the vehicle's branch, pushed as the
merge-up's head so the road judges it; the branch is closed
unmerged once the specimen is read, and nothing of this file
lands.
"""
import unittest

VEHICLE_LINE = "the vehicle's half of the pair"
CONFLICTOR_LINE = "the conflictor's half of the pair"


class MergeUpSpecimenStage2VehicleTests(unittest.TestCase):
    def test_the_vehicle_line_stands(self):
        self.assertEqual(VEHICLE_LINE, "the vehicle's half of the pair")


class MergeUpSpecimenStage2ConflictorTests(unittest.TestCase):
    def test_the_conflictor_line_stands(self):
        self.assertEqual(CONFLICTOR_LINE, "the conflictor's half of the pair")


if __name__ == "__main__":
    unittest.main()
