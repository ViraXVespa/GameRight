from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import copy
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import FIXTURE, FixtureFetcher, GapFetcher, REPO


def _record(number, **fields):
    base = copy.deepcopy(FIXTURE["issues"][2])  # #1765's shape
    base.update({
        "number": number, "id": 999000 + number,
        "labels": [], "milestone": None,
        "url": ("https://api.github.com/repos/"
                f"ViraXVespa/GameRight/issues/{number}"),
        "html_url": ("https://github.com/ViraXVespa/"
                     f"GameRight/issues/{number}"),
    })
    base.pop("pull_request", None)
    base.update(fields)
    return base


def standing_corpus() -> dict:
    """The corpus as the layer stands it: the fixture,
    with issue #1760 carrying its sub-issue summary
    (one child standing on the board) and the child
    #1901 standing closed among the issues — landed by
    the populate like every record, its parentage
    landed by nothing, because no corpus record
    carries a relation."""
    corpus = copy.deepcopy(FIXTURE)
    for item in corpus["issues"]:
        if item["number"] == 1760:
            item["sub_issues_summary"] = {
                "total": 1, "completed": 1, "percent_completed": 100}
    corpus["issues"].append(_record(
        1901, title="the refused relation's child",
        state="closed",
        created_at="2026-12-22T08:00:00Z",
        updated_at="2026-12-22T08:00:00Z",
        closed_at="2026-12-22T08:00:00Z"))
    return corpus


def board_corpus(relations) -> dict:
    """The platform's corpus as it stands after the
    relation's delivery met the dead serve and was
    never redelivered (GR #2870's specimen): the
    records exactly as the standing corpus carries
    them — no stamp moved, nothing for a bound to ask
    for — and the board's own relations stated in the
    corpus's ``relations`` mapping, where the leg's
    read finds them."""
    corpus = standing_corpus()
    corpus["relations"] = relations
    return corpus


class DomainInitPostgres_part6:
    """The relations leg (GR #2870): the catch-up's
    fourth leg — the sub-issue parentage a refused
    delivery dropped, read from the board's own
    sub-issue lists against the standing rows and
    landed as the delivery that was refused."""

    def _standing_parent(self, child):
        rows = self.db.execute(
            "SELECT p.number FROM issues i"
            " JOIN issues p ON p.id = i.parent_id"
            " WHERE i.number = %s", (child,)).fetchall()
        self.db.commit()
        return rows[0][0] if rows else None

    def test_catch_up_lands_the_refused_relation(self):
        """The specimen as it stood live: the relation
        stands on the board, its delivery was refused,
        the layer holds the child parentless — and the
        catch-up's own act lands it, through the
        standing sub-issues handler, with the manifest
        stating the leg whole."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        self.assertIsNone(self._standing_parent(1901))
        fetcher = GapFetcher(board_corpus({1760: [1901]}), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        rel = manifest["relations"]
        self.assertEqual(rel["form"], "standing-parentage")
        self.assertEqual(rel["standing_parented"], 0)
        self.assertEqual(rel["board_parents_read"], 1)
        self.assertEqual(rel["divergent"], [1901])
        self.assertEqual(rel["absent_on_platform"], [])
        self.assertEqual(rel["healed"], [1901])
        self.assertEqual(rel["remaining_divergent"], [])
        self.assertTrue(rel["reconciled"])
        # The read the leg made stands in the act's
        # own request record, counted with every
        # request the act issued.
        self.assertIn(
            (f"repos/{REPO}/issues/1760/sub_issues?per_page=100", 1),
            fetcher.requests)
        self.assertEqual(manifest["cost"]["requests_issued"],
                         len(fetcher.requests))
        # The parentage stands in the layer, landed by
        # the machinery's re-read — the child parented
        # under #1760, its own row otherwise as it
        # stood.
        self.assertEqual(self._standing_parent(1901), 1760)
        row = self._one(
            "SELECT state, title FROM issues WHERE number = 1901")
        self.assertEqual(row[0], "closed")
        self.assertEqual(row[1], "the refused relation's child")

    def test_catch_up_clears_a_relation_the_board_removed(self):
        """The other direction: the relation stood in
        the layer, the board removed it, and the
        clearing delivery was the refused one — the
        leg reads the removal off the same lists (the
        standing parent is a candidate though the
        board's summary now states no children) and
        clears the standing parentage in its act."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        domaininit.initialize(
            self.db, REPO,
            GapFetcher(board_corpus({1760: [1901]}), page_size=2),
            catch_up=True)
        self.assertEqual(self._standing_parent(1901), 1760)
        corpus = board_corpus({})
        for item in corpus["issues"]:
            if item["number"] == 1760:
                item["sub_issues_summary"] = {
                    "total": 0, "completed": 0,
                    "percent_completed": 0}
        fetcher = GapFetcher(corpus, page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        rel = manifest["relations"]
        self.assertEqual(rel["standing_parented"], 1)
        self.assertEqual(rel["divergent"], [1901])
        self.assertEqual(rel["healed"], [1901])
        self.assertEqual(rel["remaining_divergent"], [])
        self.assertTrue(rel["reconciled"])
        self.assertIsNone(self._standing_parent(1901))

    def test_catch_up_in_agreement_reads_and_lands_nothing(self):
        """The standing case: the board's parentage and
        the layer's agree — the leg still reads its
        candidates (the relation stands in no corpus
        record, so agreement is read, never assumed),
        finds nothing divergent, and lands nothing."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        domaininit.initialize(
            self.db, REPO,
            GapFetcher(board_corpus({1760: [1901]}), page_size=2),
            catch_up=True)
        fetcher = GapFetcher(board_corpus({1760: [1901]}),
                             page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        rel = manifest["relations"]
        self.assertEqual(rel["standing_parented"], 1)
        self.assertEqual(rel["divergent"], [])
        self.assertEqual(rel["healed"], [])
        self.assertEqual(rel["remaining_divergent"], [])
        self.assertTrue(rel["reconciled"])
        self.assertEqual(self._standing_parent(1901), 1760)
