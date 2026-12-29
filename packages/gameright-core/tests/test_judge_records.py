"""Judging-install metadata tests (issue #515): dist_records.

The derivation in the judge tests (judgekit.py) fixtures DistRecords directly;
these pin the read that builds them — one distribution's metadata
sightings merge (files unioned, the editable root the first
sighting that names one), so an egg-info a build left in a source
tree cannot shadow the installed dist-info and leave a healthy
host with no nameable judge.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import judge


class _FakeDist:
    """One importlib.metadata sighting, as dist_records reads it."""

    def __init__(self, name, version="1.2.3", files=(), direct_url=None):
        self.metadata = {"Name": name}
        self.version = version
        self.files = list(files)
        self._direct_url = direct_url

    def read_text(self, name):
        if name == "direct_url.json":
            return self._direct_url
        return None


class _MetadataLessDist:
    """One sighting whose metadata cannot be read: a dist-info
    with no METADATA file standing on the path. Python 3.15's
    importlib.metadata raises MetadataNotFound for the read
    where earlier versions return an empty message
    (issue #2727)."""

    @property
    def metadata(self):
        import importlib.metadata as metadata_module

        raise metadata_module.MetadataNotFound(
            "No package metadata was found."
        )

    version = "1.2.3"
    files = ()

    def read_text(self, name):
        return None


class DistRecordMergeTests(unittest.TestCase):
    """dist_records over fixtured metadata sightings: one
    distribution's sightings merge, so a ghost cannot shadow it."""

    def _records(self, dists):
        import importlib.metadata as metadata_module

        with mock.patch.object(
            metadata_module, "distributions", lambda: iter(dists)
        ):
            return judge.dist_records()

    def test_egg_info_ghost_does_not_shadow_the_installed_record(self):
        # A build leaves an egg-info in its source tree; a run
        # whose path reaches the tree sights it FIRST — no file
        # list, no direct_url. The installed dist-info sighted
        # after it must still speak: files unioned onto the one
        # record. (CI's tests job runs this exact shape and the
        # gate refused a healthy install before the merge.)
        ghost = _FakeDist("gameright-core", files=())
        real = _FakeDist(
            "gameright-core", files=["gameright/core/deps.py"]
        )
        records = self._records([ghost, real])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].name, "gameright-core")
        self.assertIn("gameright/core/deps.py", records[0].files)

    def test_non_candidate_sightings_are_not_records(self):
        records = self._records([_FakeDist("requests")])
        self.assertEqual(records, [])

    def test_a_metadata_less_sighting_does_not_break_the_census(self):
        # A metadata-less dist-info standing on the path — the
        # shape test_judge_4's moved-landscape test plants — must
        # not break the census whole on Python 3.15, where the
        # metadata read raises instead of returning an empty
        # message: the sighting names no candidate and is
        # skipped, and the healthy sightings still record
        # (issue #2727).
        broken = _MetadataLessDist()
        real = _FakeDist(
            "gameright-core", files=["gameright/core/deps.py"]
        )
        records = self._records([broken, real])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].name, "gameright-core")
        self.assertIn("gameright/core/deps.py", records[0].files)



if __name__ == "__main__":
    unittest.main()
