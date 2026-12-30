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


def _pr_record(number, **fields):
    base = copy.deepcopy(FIXTURE["issues"][1])  # #1718's shape
    base.update({
        "number": number, "id": 999000 + number,
        "url": ("https://api.github.com/repos/"
                f"ViraXVespa/GameRight/issues/{number}"),
        "html_url": ("https://github.com/ViraXVespa/"
                     f"GameRight/pull/{number}"),
    })
    base["pull_request"] = dict(base["pull_request"])
    base.update(fields)
    return base


def _commit(subject):
    return {"sha": f"sha-{subject[:12]}",
            "commit": {"message": subject}}


def standing_corpus() -> dict:
    """The corpus as the layer stands it: the fixture,
    plus the batch landing's three cards (#1902,
    #1903, #1904) standing as issues — the cards the
    batch's commits will name — and the two merged
    pull requests standing in their rows, their merge
    deliveries received and processed in the ordinary
    course: #1910 the batch (merged at 08:50, its body
    naming its cards in prose and leg headings only),
    #1911 an older batch merged before the link's era
    opened. No entry stands for either: #1910's body
    named no card on a reference line, and #1911's
    merge predates the machinery."""
    corpus = copy.deepcopy(FIXTURE)
    for number in (1902, 1903, 1904):
        corpus["issues"].append(_record(
            number, title=f"the batch's card {number}",
            state="closed",
            created_at="2026-12-22T08:00:00Z",
            updated_at="2026-12-22T08:00:00Z",
            closed_at="2026-12-22T08:00:00Z"))
    corpus["issues"].append(_pr_record(
        1910, title="the batch landing",
        state="closed",
        created_at="2026-12-22T08:40:00Z",
        updated_at="2026-12-22T08:50:00Z",
        closed_at="2026-12-22T08:50:00Z",
        body=("The batch: three legs.\n\n"
              "## Leg one — GR #1902's work\n"
              "Prose naming #1903 and #1904 as well.\n"),
        merge_commit_sha="batchmergesha1910"))
    corpus["issues"][-1]["pull_request"]["merged_at"] = \
        "2026-12-22T08:50:00Z"
    corpus["issues"].append(_pr_record(
        1911, title="the pre-era batch",
        state="closed",
        created_at="2026-12-22T01:00:00Z",
        updated_at="2026-12-22T01:30:00Z",
        closed_at="2026-12-22T01:30:00Z",
        body="An older batch, prose only.\n",
        merge_commit_sha="batchmergesha1911"))
    corpus["issues"][-1]["pull_request"]["merged_at"] = \
        "2026-12-22T01:30:00Z"
    return corpus


def board_corpus() -> dict:
    """The platform's corpus as it stands at the
    catch-up (GR #2869's specimen): the standing
    corpus, #1765's retitle landed through the live
    path after the batch merged — carrying the
    watermark to 09:15, past the batch's stamp, so no
    bound can ask for the landing again — and the
    commits the board stands for the two pull
    requests, in the corpus's ``pull_commits``
    mapping, where the leg's read finds them. The
    single-card contrast stands in the layer already:
    #1718's merge, entered by a hand-written entry
    the test stands directly, as the record of the
    form that writes the link."""
    corpus = standing_corpus()
    for item in corpus["issues"]:
        if item["number"] == 1765:
            item.update({
                "title": "the gap retitle",
                "updated_at": "2026-12-22T09:15:00Z"})
    corpus["pull_commits"] = {
        1910: [_commit("GR #1902: the first leg"),
               _commit("GR #1903: the second leg"),
               _commit("#1904: the third leg"),
               _commit("the batch's own tidy (GR #1902)")],
        1911: [_commit("GR #1902: a pre-era leg")],
    }
    return corpus


class DomainInitPostgres_part7:
    """The landing leg (GR #2869): the catch-up's fifth
    leg — the card-to-PR link a batch landing's merge
    delivery never wrote, derived from the re-read of
    the landing itself: its body's naming lines and
    its commits' head naming."""

    def _stand_the_layer(self):
        """The standing corpus populated, the contrast
        entry stood by hand as the record of the
        single-card form (an entry for #1718's merge,
        entered now — the era's opening), and #1765's
        retitle landed through the standing landing,
        carrying the watermark past the batch's merge."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        pr = self._one(
            "SELECT id FROM pull_requests WHERE number = 1718")
        issue = self._one(
            "SELECT id FROM issues WHERE number = 952")
        self.db.execute(
            "INSERT INTO issue_verifications"
            " (issue_id, pull_request_id, merge_sha, entered_at)"
            " VALUES (%s, %s, 'contrastsha',"
            " '2026-12-22T02:08:42Z')",
            (issue[0], pr[0]))
        self.db.commit()
        board = board_corpus()
        retitle = [item for item in board["issues"]
                   if item["number"] == 1765]
        domaininit.populate(self.db, REPO, {
            "issues": retitle, "comments": [],
            "requests": [], "rate_before": None,
            "rate_after": None, "seconds": 0.0})

    def _entries_for(self, pr_number):
        rows = self.db.execute(
            "SELECT i.number, v.merge_sha FROM issue_verifications v"
            " JOIN issues i ON i.id = v.issue_id"
            " JOIN pull_requests p ON p.id = v.pull_request_id"
            " WHERE p.number = %s ORDER BY i.number",
            (pr_number,)).fetchall()
        self.db.commit()
        return [(int(n), str(sha)) for n, sha in rows]

    def test_catch_up_links_the_batch_from_its_commits(self):
        """The specimen as it stood live: the batch's
        merge delivery was received and processed, its
        body named no card on a reference line, and no
        entry stands — the catch-up's own act writes
        the three entries from the commits' naming,
        the merge sha the board's record states, and
        the manifest states the leg whole. The pre-era
        batch stands untouched: its merge predates the
        era the first standing entry opened."""
        self._stand_the_layer()
        self.assertEqual(self._entries_for(1910), [])
        fetcher = GapFetcher(board_corpus(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        land = manifest["landings"]
        self.assertEqual(land["form"], "entry-less-landings")
        self.assertEqual(land["eligible"], 1)
        self.assertEqual(land["linked"], {"1910": 3})
        self.assertEqual(land["missed"], {})
        self.assertEqual(land["unnamed"], [])
        self.assertEqual(land["remaining_entryless"], [])
        self.assertTrue(land["reconciled"])
        # The reads the leg made stand in the act's own
        # request record: the landing's record by
        # number and its commits whole.
        self.assertIn((f"repos/{REPO}/issues/1910", 1),
                      fetcher.requests)
        self.assertIn(
            (f"repos/{REPO}/pulls/1910/commits?per_page=100", 1),
            fetcher.requests)
        self.assertEqual(manifest["cost"]["requests_issued"],
                         len(fetcher.requests))
        # The three cards stand linked to the batch,
        # under the merge sha the board's record
        # states — the trailing parenthetical in the
        # fourth commit named nothing, and no second
        # entry stands for its card.
        self.assertEqual(
            self._entries_for(1910),
            [(1902, "batchmergesha1910"),
             (1903, "batchmergesha1910"),
             (1904, "batchmergesha1910")])
        # The pre-era batch: no entry, and the leg
        # never read it.
        self.assertEqual(self._entries_for(1911), [])
        self.assertNotIn((f"repos/{REPO}/issues/1911", 1),
                         fetcher.requests)

    def test_a_body_named_batch_enters_through_the_merge_form(self):
        """A batch whose body does carry a reference
        line enters through ``enter_from_merge`` — the
        merge delivery's own act — and a commit naming
        the same card writes no second entry: the link
        stands once, in the one table, whichever of
        the landing's two naming forms carried it."""
        self._stand_the_layer()
        corpus = board_corpus()
        for item in corpus["issues"]:
            if item["number"] == 1910:
                item["body"] = (
                    "The batch: three legs.\n\nRefs #1902\n")
        corpus["pull_commits"] = {
            1910: [_commit("GR #1902: the first leg"),
                   _commit("GR #1903: the second leg")],
            1911: [_commit("GR #1902: a pre-era leg")],
        }
        fetcher = GapFetcher(corpus, page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        land = manifest["landings"]
        self.assertEqual(land["linked"], {"1910": 2})
        self.assertEqual(
            [n for n, _ in self._entries_for(1910)],
            [1902, 1903])

    def test_the_per_run_bound_defers_the_rest_by_number(self):
        """The leg's first live cycle priced the
        unbounded form: the era's backlog outran the
        runner's bound and nothing landed at all. The
        leg therefore attempts a bounded slice per
        run, newest first — a landing's link is
        written when it lands — and states the
        deferred by number: with the bound patched to
        one and two eligible landings standing, the
        newest links, the older stands deferred — not
        in the remainder, which is for landings the
        leg attempted and could not link."""
        import importlib
        from unittest import mock

        self._stand_the_layer()
        corpus = board_corpus()
        corpus["issues"].append(_pr_record(
            1912, title="the second batch",
            state="closed",
            created_at="2026-12-22T08:55:00Z",
            updated_at="2026-12-22T09:00:00Z",
            closed_at="2026-12-22T09:00:00Z",
            body="A second batch, prose only.\n",
            merge_commit_sha="batchmergesha1912"))
        corpus["issues"][-1]["pull_request"]["merged_at"] = \
            "2026-12-22T09:00:00Z"
        corpus["pull_commits"][1912] = [
            _commit("GR #1902: a later leg")]
        domaininit.populate(self.db, REPO, {
            "issues": [item for item in corpus["issues"]
                       if item["number"] == 1912],
            "comments": [], "requests": [], "rate_before": None,
            "rate_after": None, "seconds": 0.0})
        pull_mod = importlib.import_module(
            "gameright.signal.domaininit.pull")
        fetcher = GapFetcher(corpus, page_size=2)
        with mock.patch.object(pull_mod, "LANDINGS_PER_RUN", 1):
            manifest = domaininit.initialize(
                self.db, REPO, fetcher, catch_up=True)
        land = manifest["landings"]
        self.assertEqual(land["eligible_total"], 2)
        self.assertEqual(land["eligible"], 1)
        self.assertEqual(land["linked"], {"1912": 1})
        self.assertEqual(land["deferred"], [1910])
        self.assertEqual(land["remaining_entryless"], [])
        self.assertTrue(land["reconciled"])
        self.assertEqual(
            self._entries_for(1912), [(1902, "batchmergesha1912")])
        self.assertEqual(self._entries_for(1910), [])
        self.assertNotIn(
            (f"repos/{REPO}/pulls/1910/commits?per_page=100", 1),
            fetcher.requests)

    def test_an_unnamed_landing_is_stated_not_lost(self):
        """A merged pull request no read form names a
        card for — prose body, unnamed commits — stands
        in the manifest's ``unnamed``, the read form's
        stated limit, and not in the remainder: the
        leg's reconciliation does not inflate itself
        with what its form cannot see."""
        self._stand_the_layer()
        corpus = board_corpus()
        corpus["pull_commits"] = {
            1910: [_commit("the batch's first leg"),
                   _commit("the batch's second leg")],
            1911: [_commit("GR #1902: a pre-era leg")],
        }
        fetcher = GapFetcher(corpus, page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        land = manifest["landings"]
        self.assertEqual(land["eligible"], 1)
        self.assertEqual(land["linked"], {})
        self.assertEqual(land["unnamed"], [1910])
        self.assertEqual(land["remaining_entryless"], [])
        self.assertTrue(land["reconciled"])
        self.assertEqual(self._entries_for(1910), [])
