from __future__ import annotations
from feedroutekit import *  # noqa: F401,F403
import time
from gameright.signal.envelope import make_event  # noqa: E402
from feedroutekit import HOUR


class FeedRoute_part2:
    def test_feed_serves_an_extracted_line_with_its_provenance(self):
        now = time.time()
        self.journal.append(make_event(
            "issue.updated", occurred_at=now - HOUR, observed_at=now - HOUR,
            provenance="observed", source_key="feed:extracted", source_record={},
            ingress="test", repo="ViraXVespa/GameRight",
            summary="## The download page works again for every visitor",
        ))
        _, _, body = self.get_feed()
        (served,) = body["events"]
        self.assertEqual(served["line"], "The download page works again for every visitor")
        self.assertEqual(served["line_source"], "extracted")

    def test_feed_serves_no_line_fields_where_no_line_exists(self):
        now = time.time()
        self.journal.append(make_event(
            "issue.updated", occurred_at=now - HOUR, observed_at=now - HOUR,
            provenance="observed", source_key="feed:plain", source_record={},
            ingress="test", repo="ViraXVespa/GameRight",
            # Twenty words with no clause boundary anywhere: the
            # source cannot cut clean, so the item carries no line.
            summary=" ".join(["word"] * 20),
        ))
        _, _, body = self.get_feed()
        (served,) = body["events"]
        self.assertNotIn("line", served)
        self.assertNotIn("line_source", served)

    def test_feed_counts_its_reader_as_a_viewer(self):
        _, _, body = self.get_feed()
        self.assertEqual(body["viewers"], 1)

    def test_feed_viewers_are_distinct_forwarded_identities(self):
        # The stated form (#951): an identity is the first
        # X-Forwarded-For entry when a proxy set one. Two
        # identities count two; one identity polling again
        # counts once; an unforwarded read is the peer's own
        # identity, distinct from both.
        _, _, first = self.get_feed(forwarded_for="203.0.113.7")
        self.assertEqual(first["viewers"], 1)
        _, _, second = self.get_feed(forwarded_for="198.51.100.9, 10.0.0.1")
        self.assertEqual(second["viewers"], 2)
        _, _, again = self.get_feed(forwarded_for="203.0.113.7")
        self.assertEqual(again["viewers"], 2)
        _, _, direct = self.get_feed()
        self.assertEqual(direct["viewers"], 3)
