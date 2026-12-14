import unittest

from tidepool.samples import SampleLog


class TestSampleLog(unittest.TestCase):
    def test_mean_over_recorded_counts(self):
        log = SampleLog()
        log.add("north-cove", "anemone", 4)
        log.add("south-cove", "anemone", 8)
        self.assertEqual(log.mean_count("anemone"), 6.0)

    def test_mean_without_samples_is_an_error(self):
        log = SampleLog()
        with self.assertRaises(ValueError):
            log.mean_count("anemone")

    def test_negative_count_refused(self):
        log = SampleLog()
        with self.assertRaises(ValueError):
            log.add("north-cove", "anemone", -1)


if __name__ == "__main__":
    unittest.main()
