"""GR #2872's machinery proof: the lane's two
derivations stand in the served read — the page
state's composition carries the enrolment standing
and the surface activity (the serve access record's
standing read) as members beside the standing set,
because a derivation the Monitor makes stands in
the Monitor's read or it stands nowhere a consumer
reads. Planted rows over the course's own scratch
database, read back through read_page_state, in the
domain suites' form."""
from __future__ import annotations

import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class PageStateBindingsPostgresTests(unittest.TestCase):

    _scratch = "gr_2872_test_pagestate"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)

    def test_the_lane_derivations_stand_in_the_read(self):
        from gameright.signal import domainread

        self.db.execute(
            "INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " VALUES ('muse', 'enrolled',"
            " '2026-12-30T01:00:00-05:00'::timestamptz,"
            " 'registry', 'specimen:muse:enrolled:1')")
        self.db.execute(
            "INSERT INTO serve_access (surface, route)"
            " VALUES ('muse', 'publish')")
        self.db.commit()

        state = domainread.read_page_state(self.db)["state"]
        enrolments = state["enrolments"]
        muse = [r for r in enrolments if r["surface"] == "muse"]
        self.assertEqual(len(muse), 1)
        self.assertEqual(muse[0]["standing"], "enrolled")
        self.assertEqual(muse[0]["source"], "registry")

        activity = state["surface_activity"]
        publish = [r for r in activity
                   if r["surface"] == "muse"
                   and r["route"] == "publish"]
        self.assertEqual(len(publish), 1)
        self.assertTrue(publish[0]["recorded"])
        self.assertIsNotNone(publish[0]["last_act"])


if __name__ == "__main__":
    unittest.main()
