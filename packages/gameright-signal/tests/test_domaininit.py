"""Corpus population at initialization (GR #1772): the
GitHub ingress's initialization act — one pass over the
two paginated endpoints, the corpus landed on the
domain tables through the write side's own forms, a
manifest stating the measured cost. The design
documents the status read draws ride the same pass
(GR #1883), one contents request each, counted like
every request.

The specimens: the pull's request shape is the two
endpoints' pages and the documents' reads, proved by a recorded
corpus fixture's request record; a fresh database
initializes from the pull alone and its counts
reconcile against the manifest and the corpus's own
totals; the fixture's claim sequence lands as the one
derivation judges it — the claim record's take stands,
the marker-form takes against its live hold change
nothing, and releases naming another holder release
nothing; a standing server is not
re-pulled at a start. The catch-up stands in its
watermark form (GR #1802): a gap pull asks only under
the bound the standing corpus states, lands exactly
the gap's records, and states its bound in its
manifest; an interrupted gap pull leaves the watermark
unmoved and the re-pull covers the same gap whole; a
corpus carrying no watermark refuses the catch-up in
plain words, and the full re-pull — the reconciliation
of last resort — cures it and is not the catch-up's
shape. The manifest's cost is the pull's counted
requests, with the rate counter's delta standing as the
observation it is — the specimen's unverified figure,
superseded and named. The full re-pull's lock form
(GR #1889) stands proved live-shaped: the re-pull
completes beside a standing refresher cycling and a
state poll reading, and the read layer's application,
waited on at its last act by the state poll's own
read held open, holds no lock across its statements
while the refresh act completes across the wait.
"""

from __future__ import annotations

import copy
import io
import json
import locale
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domaininit  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"
FIXTURE = json.loads(
    (Path(__file__).resolve().parent / "corpus_fixture.json")
    .read_text(encoding="utf-8"))

#: The fixture's first claimant, as the corpus's own
#: claim record states it — the holder the derivation
#: lands for issue #952's standing claim.
CLAIMANT = (
    "GameRight desk worker (Muse subagent, seat held "
    "for GR #952)")

#: The fixture corpus's watermark: the newest
#: updated_at its issues carry — issue #1760's stamp,
#: the bound a catch-up over the fixture reads.
WATERMARK = "2026-12-22T08:38:09Z"


def gap_corpus_v2() -> dict:
    """The platform's corpus as it stands after an
    outage over the fixture: issue #1765 retitled and
    re-stamped inside the gap, a new issue #1901 opened
    inside it, one plain comment made on #1765 inside
    it — and everything else exactly as the fixture
    stands, the boundary record #1760 still carrying
    the watermark itself."""
    corpus = copy.deepcopy(FIXTURE)
    for item in corpus["issues"]:
        if item["number"] == 1765:
            item["title"] = "the gap retitle"
            item["updated_at"] = "2026-12-22T09:15:00Z"
    new_issue = copy.deepcopy(corpus["issues"][2])
    new_issue.update({
        "number": 1901, "id": 999001,
        "title": "the gap's new issue",
        "created_at": "2026-12-22T09:20:00Z",
        "updated_at": "2026-12-22T09:20:00Z",
        "labels": [], "milestone": None,
        "url": ("https://api.github.com/repos/"
                "ViraXVespa/GameRight/issues/1901"),
        "html_url": ("https://github.com/ViraXVespa/"
                     "GameRight/issues/1901"),
    })
    corpus["issues"].append(new_issue)
    comment = copy.deepcopy(corpus["comments"][0])
    comment.update({
        "id": 999000001,
        "body": "a plain gap comment; no record stands in it",
        "created_at": "2026-12-22T09:16:00Z",
        "updated_at": "2026-12-22T09:16:00Z",
        "issue_url": ("https://api.github.com/repos/"
                      "ViraXVespa/GameRight/issues/1765"),
    })
    corpus["comments"].append(comment)
    return corpus


#: The design documents the fixture repository stands
#: carrying (GR #1883): the set the status read names,
#: each in a small standing form. A fetcher serves them
#: by path; a path outside the mapping is the platform's
#: positive absence.
DOCUMENTS = {
    "design/roadmap.yaml": {
        "body": "milestones: []\n", "sha": "roadmapsha"},
    "design/routes.yaml": {
        "body": "doors: {}\n", "sha": "routessha"},
    "design/code-map.md": {
        "body": "# Code map\n", "sha": "codemapsha"},
}


class FixtureFetcher:
    """A fetcher serving the recorded corpus fixture in
    pages of a standing size, recording every request it
    is handed. Its rate readings are canned and their
    delta deliberately disagrees with the request count:
    the counter is the shared pool's, and the manifest
    must not mistake its movement for the pull's cost."""

    def __init__(self, page_size=2, corpus=None, documents=None):
        self.page_size = page_size
        self.corpus = corpus or FIXTURE
        self.documents = DOCUMENTS if documents is None else documents
        self.requests: list[tuple[str, int]] = []
        self._rates = iter([4900, 4850])

    def fetch_pages(self, endpoint):
        if "/issues?" in endpoint:
            items = self.corpus["issues"]
        elif endpoint.endswith("/issues/comments?per_page=100"):
            items = self.corpus["comments"]
        else:  # a request shape the pull never makes
            raise AssertionError(f"unexpected endpoint: {endpoint}")
        pages = [items[i:i + self.page_size]
                 for i in range(0, len(items), self.page_size)]
        for number in range(1, len(pages) + 1):
            self.requests.append((endpoint, number))
        return pages

    def fetch_document(self, repo, path):
        self.requests.append((f"repos/{repo}/contents/{path}", 1))
        return self.documents.get(path)

    def rate_remaining(self):
        return next(self._rates)


class GapFetcher:
    """A fetcher standing in the platform's place for a
    gap pull: it holds a corpus as the platform stands
    after an outage, and answers an endpoint by the
    bound the endpoint states — the records whose
    updated_at stands at or after the stated ``since``,
    paged — so the requests the pull makes and the
    records it is handed are the bound's own
    consequence, not the test's selection. An unbound
    endpoint is answered whole, as the platform answers
    it. Every request is recorded, as the fixture
    fetcher records them."""

    def __init__(self, corpus, page_size=2):
        self.corpus = corpus
        self.page_size = page_size
        self.requests: list[tuple[str, int]] = []
        self._rates = iter([4900, 4850])

    def fetch_pages(self, endpoint):
        if "/issues/comments" in endpoint:
            items = self.corpus["comments"]
        elif "/issues?" in endpoint:
            items = self.corpus["issues"]
        else:  # a request shape the pull never makes
            raise AssertionError(f"unexpected endpoint: {endpoint}")
        if "&since=" in endpoint:
            since = endpoint.rsplit("&since=", 1)[1]
            items = [item for item in items
                     if str(item.get("updated_at") or "") >= since]
        pages = [items[i:i + self.page_size]
                 for i in range(0, len(items), self.page_size)]
        if not pages:
            # The platform answers the first request even
            # for an empty bound: one page, no records,
            # and the walk ends there.
            pages = [[]]
        for number in range(1, len(pages) + 1):
            self.requests.append((endpoint, number))
        return pages

    def fetch_document(self, repo, path):
        self.requests.append((f"repos/{repo}/contents/{path}", 1))
        return DOCUMENTS.get(path)

    def rate_remaining(self):
        return next(self._rates)


class PullShapeTests(unittest.TestCase):
    """The pull's shape and its measurement, no server:
    the request record is the two endpoints' pages in
    order, then the design documents' contents reads
    (GR #1883), and nothing else — and the cost the
    manifest states is the counted requests."""

    def test_requests_are_the_pages_and_the_documents(self):
        fetcher = FixtureFetcher(page_size=2)
        pull = domaininit.pull_corpus(REPO, fetcher)
        expected = (
            [(domaininit.ISSUES_ENDPOINT.format(repo=REPO), n)
             for n in (1, 2)]
            + [(domaininit.COMMENTS_ENDPOINT.format(repo=REPO), n)
               for n in (1, 2, 3, 4, 5)]
            + [(f"repos/{REPO}/contents/{path}", 1)
               for path in domaininit.DESIGN_DOCUMENTS])
        self.assertEqual(
            [(r["endpoint"], r["page"]) for r in pull["requests"]],
            expected)
        self.assertEqual(fetcher.requests, expected)
        self.assertEqual(len(pull["issues"]), 4)
        self.assertEqual(len(pull["comments"]), 9)
        self.assertEqual(sorted(pull["documents"]), sorted(DOCUMENTS))
        self.assertEqual(pull["documents_absent"], [])

    def test_cost_is_the_counted_requests_not_the_counter(self):
        pull = domaininit.pull_corpus(REPO, FixtureFetcher())
        counts = {"issues_rows": 4, "pull_requests_rows": 1,
                  "label_rows": 6, "claims_standing": 1,
                  "comments_without_issue": 0, "writes": {}}
        manifest = domaininit.manifest_for(
            REPO, pull, counts, act="initialized")
        self.assertEqual(manifest["cost"]["requests_issued"], 10)
        self.assertEqual(manifest["cost"]["pages"], 10)
        # The canned counter moved by 50 over the same
        # window — the shared pool's movement, standing
        # as its own field beside the counted 7 it does
        # not replace — and the specimen's figure stands
        # named as superseded by the count.
        self.assertEqual(manifest["cost"]["rate_counter_delta"], 50)
        self.assertEqual(manifest["cost"]["measurement_calls"], 2)
        self.assertIn("superseded",
                      manifest["cost"]["supersedes"])
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(
            manifest["reconciliation"]["issues_rows_expected"], 4)
        self.assertEqual(manifest["issues_total"], 4)
        self.assertEqual(manifest["pull_requests_among_them"], 1)
        self.assertEqual(manifest["comments_total"], 9)

    def test_a_gap_pull_asks_only_under_the_bound(self):
        """The catch-up's shape, proved by its request
        record (GR #1802): asked under the fixture's
        watermark, the pull's corpus requests are the two
        endpoints carrying the bound — and the records it
        is handed are exactly the bound's: the one issue
        standing at the watermark itself (the bound is
        inclusive) and no comments, every fixture comment
        standing older. The design documents ride whole
        beside the bound (GR #1883): they carry no
        watermark and the platform states no delta for
        them, so the gap form re-reads the set, counted
        like every request."""
        fetcher = GapFetcher(FIXTURE, page_size=2)
        pull = domaininit.pull_corpus(REPO, fetcher, since=WATERMARK)
        self.assertEqual(pull["since"], WATERMARK)
        corpus_requests = [
            endpoint for endpoint, _ in fetcher.requests
            if "/contents/" not in endpoint]
        self.assertTrue(all(
            endpoint.endswith(f"&since={WATERMARK}")
            for endpoint in corpus_requests))
        self.assertEqual(
            [item["number"] for item in pull["issues"]], [1760])
        self.assertEqual(pull["comments"], [])
        self.assertEqual(sorted(pull["documents"]), sorted(DOCUMENTS))
        # One page per endpoint — the issues page
        # carrying the boundary record, the comments
        # page the platform's empty answer — the three
        # documents' contents reads, and nothing else.
        self.assertEqual(len(pull["requests"]), 5)
        self.assertEqual(
            [(r["endpoint"], r["page"]) for r in pull["requests"]],
            fetcher.requests)


class GhFetcherTests(unittest.TestCase):
    """The shipped fetcher's own acts, over a stubbed
    ``gh``: each page is requested by the fetcher itself
    and stands as one counted request — the merged
    ``--paginate`` output the specimen pulled with
    states no page count, which is how its cost figure
    stood unverified — the walk follows the cursors the
    answers' Link headers name (the page-parameter form
    is refused by GitHub past a dataset threshold,
    GR #1801, so no request carries a page number), the
    walk ends where an answer names no next page, and a
    refused read names itself instead of working
    around."""

    def _run(self, stdout, returncode=0, stderr=""):
        return mock.Mock(returncode=returncode, stdout=stdout,
                         stderr=stderr)

    def _answer(self, items, next_url=None):
        headers = "HTTP/2 200 OK\r\n"
        if next_url is not None:
            headers += f'Link: <{next_url}>; rel="next"\r\n'
        return self._run(headers + "\r\n" + json.dumps(items))

    def test_a_document_read_decodes_and_names_its_sha(self):
        """The contents read (GR #1883): one request,
        the body decoded from the answer's base64, the
        blob sha carried beside it."""
        import base64

        payload = {"content": base64.b64encode(
            "doors: {}\n".encode("utf-8")).decode("ascii"),
            "sha": "blobsha"}
        with mock.patch.object(
                domaininit.subprocess, "run",
                return_value=self._run(json.dumps(payload))) as run:
            form = domaininit.GhCorpusFetcher().fetch_document(
                REPO, "design/routes.yaml")
        self.assertEqual(form, {"body": "doors: {}\n", "sha": "blobsha"})
        self.assertEqual(
            run.call_args[0][0],
            ["gh", "api", f"repos/{REPO}/contents/design/routes.yaml"])

    def test_a_document_the_platform_states_absent_answers_none(self):
        with mock.patch.object(
                domaininit.subprocess, "run",
                return_value=self._run("", returncode=1,
                                       stderr="gh: Not Found (HTTP 404)")):
            self.assertIsNone(domaininit.GhCorpusFetcher().fetch_document(
                REPO, "design/routes.yaml"))

    def test_a_document_read_refused_is_named_not_absent(self):
        with mock.patch.object(
                domaininit.subprocess, "run",
                return_value=self._run("", returncode=1,
                                       stderr="gh: rate limited")):
            with self.assertRaises(domaininit.DomainInitError):
                domaininit.GhCorpusFetcher().fetch_document(
                    REPO, "design/routes.yaml")

    def test_pages_walked_by_cursor_and_counted(self):
        calls = []
        endpoint = "repos/X/Y/issues?state=all&per_page=2"

        def fake_run(argv, **kw):
            calls.append(argv[-1])
            if "rate_limit" in argv:
                return self._run("4995\n")
            if "after=" not in argv[-1]:
                return self._answer(
                    [{"n": 1}, {"n": 2}],
                    next_url=("https://api.github.com/repos/X/Y/issues"
                              "?state=all&per_page=2&after=cur1"))
            return self._answer([{"n": 3}])

        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(domaininit.subprocess, "run", fake_run):
            pages = fetcher.fetch_pages(endpoint)
            self.assertEqual(fetcher.rate_remaining(), 4995)
        self.assertEqual(pages, [[{"n": 1}, {"n": 2}], [{"n": 3}]])
        self.assertEqual(
            calls[:2],
            [endpoint, endpoint + "&after=cur1"])
        self.assertEqual(len(calls), 3)  # two pages + the rate read

    def test_the_walk_crosses_the_page_parameter_refusal(self):
        """The refusal's page boundary, stood as a
        specimen (GR #1801): the stubbed platform
        refuses any request carrying a page parameter
        with GitHub's own 422 text — the refusal that
        stopped the cutover's corpus leg at GameRight's
        eleventh page — and serves a twelve-page chain
        by cursor. The fetcher walks the whole chain
        past the boundary, every request counted, and
        no request it issues carries a page number.

        What the specimen reaches, and what it cannot
        (the standing form for a rehearsal that cannot
        reproduce a platform limit — the limit named,
        not silent): it reaches the documented forms —
        the Link header as the walk's direction, the
        cursor the issues endpoint's header names, and
        the refusal's shape. It cannot reproduce the
        refusal's actual firing or the offset form's
        depth slope (the Author's "Page slower."): both
        are the live platform's behaviour from a
        particular host at a particular dataset size,
        and from the seat's VM neither fires — the
        page-parameter reads there answered at every
        depth the corpus currently stands at. The
        build's live initialization run, completing
        whole by the header-following form, is the
        evidence standing where this specimen cannot
        reach; the Gather record on GR #1801's face
        names the limits whole."""
        endpoint = "repos/X/Y/issues?state=all&per_page=100"
        calls = []

        def fake_run(argv, **kw):
            url = argv[-1]
            calls.append(url)
            if "&page=" in url or "?page=" in url:
                return self._run(
                    "", 1,
                    "gh: Pagination with the page parameter is not "
                    "supported for large datasets, please use "
                    "cursor based pagination (HTTP 422)")
            if "after=" not in url:
                number = 1
            else:
                number = int(url.rsplit("after=cur", 1)[1]) + 1
            if number < 12:
                return self._answer(
                    [{"n": number}],
                    next_url=("https://api.github.com/repos/X/Y/issues"
                              f"?state=all&per_page=100"
                              f"&after=cur{number}"))
            return self._answer([{"n": 12}])

        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(domaininit.subprocess, "run", fake_run):
            pages = fetcher.fetch_pages(endpoint)
        self.assertEqual(
            pages, [[{"n": n}] for n in range(1, 13)])
        self.assertEqual(len(calls), 12)
        self.assertTrue(
            all("&page=" not in url and "?page=" not in url
                for url in calls))

    def test_the_walk_reads_a_utf8_page_under_a_cp1252_host(self):
        """The code page wall, stood as a specimen
        (GR #1805): the deployment host's default code
        page is cp1252 and the corpus is UTF-8, and
        bytes the corpus's UTF-8 carries as continuation
        bytes — 0x90 and its kin, the undefined slots of
        cp1252 — killed the fetcher's text-mode read
        mid-page on GR #1769's gate run from the laptop,
        while the same code read the same corpus whole
        from a UTF-8-default host. The specimen forces
        the hostile default rather than assuming the
        host's: the preferred encoding stands patched to
        cp1252, and the stubbed ``gh`` answers the raw
        UTF-8 bytes ``gh`` itself emits, which the read
        decodes by text mode's own rule — the encoding
        the call names, or the host's preferred encoding
        where the call names none. Uncured, that rule
        hands the page to cp1252 and the decode dies
        with the gate's own error; cured — the call
        names UTF-8 — the page reads whole, the specimen
        characters stand character-for-character, and
        the walk continues past the page that carried
        them."""
        kin = "\u0081\u008d\u008f\u0090\u009d"
        endpoint = "repos/X/Y/issues?state=all&per_page=2"

        def raw_answer(items, next_url=None):
            headers = "HTTP/2 200 OK\r\n"
            if next_url is not None:
                headers += (f'Link: <{next_url}>; '
                            'rel="next"\r\n')
            body = json.dumps(items, ensure_ascii=False)
            return (headers + "\r\n" + body).encode("utf-8")

        def fake_run(argv, **kw):
            if "after=" not in argv[-1]:
                raw = raw_answer(
                    [{"n": 1, "title": f"the {kin} page"}],
                    next_url=("https://api.github.com/repos/X/Y"
                              "/issues?state=all&per_page=2"
                              "&after=cur1"))
            else:
                raw = raw_answer([{"n": 2}])
            encoding = (kw.get("encoding")
                        or locale.getpreferredencoding(False))
            return self._run(raw.decode(encoding))

        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(
                locale, "getpreferredencoding",
                lambda *args, **kw: "cp1252"):
            with mock.patch.object(
                    domaininit.subprocess, "run", fake_run):
                pages = fetcher.fetch_pages(endpoint)
        self.assertEqual(
            pages,
            [[{"n": 1, "title": f"the {kin} page"}],
             [{"n": 2}]])

    def test_a_next_url_without_a_cursor_is_followed_as_stated(self):
        """The comments endpoint's form: its Link header
        names the next page's URL whole, carrying no
        cursor — the fetcher requests that URL as
        stated, the form the specimen's ``--paginate``
        pull followed to the corpus's end."""
        endpoint = "repos/X/Y/issues/comments?per_page=2"
        stated = ("https://api.github.com/repositories/42"
                  "/issues/comments?per_page=2&page=2")
        calls = []

        def fake_run(argv, **kw):
            calls.append(argv[-1])
            if "&page=2" not in argv[-1]:
                return self._answer([{"n": 1}], next_url=stated)
            return self._answer([{"n": 2}])

        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(domaininit.subprocess, "run", fake_run):
            pages = fetcher.fetch_pages(endpoint)
        self.assertEqual(pages, [[{"n": 1}], [{"n": 2}]])
        self.assertEqual(calls, [endpoint, stated])

    def test_a_repeated_next_page_is_refused_not_circled(self):
        endpoint = "repos/X/Y/issues?state=all&per_page=2"

        def fake_run(argv, **kw):
            return self._answer(
                [{"n": 1}],
                next_url=("https://api.github.com/repos/X/Y/issues"
                          "?state=all&per_page=2&after=cur1"))

        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(domaininit.subprocess, "run", fake_run):
            with self.assertRaises(domaininit.DomainInitError) as ctx:
                fetcher.fetch_pages(endpoint)
        self.assertIn("circle", str(ctx.exception))

    def test_refusal_names_itself(self):
        fetcher = domaininit.GhCorpusFetcher()
        with mock.patch.object(
                domaininit.subprocess, "run",
                lambda argv, **kw: self._run("", 1, "rate limited")):
            with self.assertRaises(domaininit.DomainInitError) as ctx:
                fetcher.fetch_pages("repos/X/Y/issues?state=all")
        self.assertIn("refused or failed", str(ctx.exception))


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class DomainInitPostgresTests(unittest.TestCase):
    """Initialization over a real Postgres server, in
    the domain write tests' standing form: the class
    stands only where the DSN names a reachable server
    the run may create a scratch database on."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                     autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_init_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                 autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def test_initialize_from_the_pull_alone(self):
        fetcher = FixtureFetcher(page_size=2)
        manifest = domaininit.initialize(self.db, REPO, fetcher)
        self.assertEqual(manifest["act"], "initialized")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        landed = manifest["landed"]
        # The corpus's own totals, reconciled by the
        # stated rule: 3 plain issues as issue rows, the
        # one pull request as a pull_requests row — and
        # standing in issues too, where its comments'
        # deliveries upserted it, as the live path
        # stands it.
        self.assertEqual(landed["issues_rows"], 4)
        self.assertEqual(landed["pull_requests_rows"], 1)
        self.assertEqual(landed["label_rows"], 6)
        self.assertEqual(landed["comments_without_issue"], 0)
        # The fixture's claim sequence, judged by the one
        # derivation: the first comment carries a §4.1
        # claim record, which on a comment board IS a
        # take — it stands, holder the record's claimant.
        # The marker-form takes that follow name other
        # claimants against the live hold and change
        # nothing; the releases name the author, not the
        # holder, and release nothing. The claim stands,
        # at the record's own moment.
        self.assertEqual(landed["claims_standing"], 1)
        row = self._one(
            "SELECT w.name, i.claimed_at FROM issues i"
            " JOIN workers w ON w.id = i.claimed_by"
            " WHERE i.number = 952")
        self.assertEqual(row[0], CLAIMANT)
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-17T11:47:58Z")
        # States and labels stand as the records state
        # them.
        self.assertEqual(
            self._one("SELECT state FROM issues WHERE number = 1765")[0],
            "open")
        self.assertEqual(
            self._one("SELECT state FROM pull_requests"
                      " WHERE number = 1718")[0], "closed")
        # The design documents landed with the corpus
        # (GR #1883): the set the status read names,
        # standing in the view it draws from, bodies
        # and shas as the pull read them.
        self.assertEqual(landed["documents_landed"], 3)
        self.assertEqual(landed["documents_rows"], 3)
        self.assertEqual(landed["documents_absent"], [])
        domaininit.apply_read_layer_or_refuse(self.db)
        rows = self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " WHERE repo_owner = 'ViraXVespa'"
            " AND repo_name = 'GameRight' ORDER BY path").fetchall()
        self.assertEqual(
            [(r[0], r[1], r[2]) for r in rows],
            [(path, DOCUMENTS[path]["body"], DOCUMENTS[path]["sha"])
             for path in sorted(DOCUMENTS)])

    def test_the_documents_stand_in_the_status_view(self):
        """The population's documents, read back through
        the view the packet's db read draws from (GR
        #1883's acceptance form): the set whole, bodies
        and shas as the pull read them."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        domaininit.apply_read_layer_or_refuse(self.db)
        rows = self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " WHERE repo_owner = 'ViraXVespa'"
            " AND repo_name = 'GameRight' ORDER BY path").fetchall()
        self.assertEqual(
            [(r[0], r[1], r[2]) for r in rows],
            [(path, DOCUMENTS[path]["body"], DOCUMENTS[path]["sha"])
             for path in sorted(DOCUMENTS)])

    def test_an_absent_document_lands_no_row(self):
        """A repository the platform positively states
        carries no design/routes.yaml (GR #1883): the
        pull lands the documents it read, names the
        absent one in its counts, and the view carries
        no row for it — the read's omission form, not
        an empty document standing in its place."""
        documents = {path: form for path, form in DOCUMENTS.items()
                     if path != "design/routes.yaml"}
        manifest = domaininit.initialize(
            self.db, REPO, FixtureFetcher(documents=documents))
        landed = manifest["landed"]
        self.assertEqual(landed["documents_landed"], 2)
        self.assertEqual(landed["documents_rows"], 2)
        self.assertEqual(landed["documents_absent"],
                         ["design/routes.yaml"])
        domaininit.apply_read_layer_or_refuse(self.db)
        paths = [r[0] for r in self.db.execute(
            "SELECT path FROM standing_status_documents"
            " ORDER BY path").fetchall()]
        self.assertNotIn("design/routes.yaml", paths)

    def test_a_standing_server_is_not_repulled_at_a_start(self):
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = FixtureFetcher()
        manifest = domaininit.initialize(self.db, REPO, fetcher)
        self.assertEqual(manifest["act"], "already-populated")
        self.assertEqual(manifest["issues_rows"], 4)
        self.assertEqual(fetcher.requests, [])

    def test_catch_up_pulls_only_the_gap(self):
        """The watermark form's landing proof (GR #1802):
        against a standing corpus, the catch-up's
        requests are the since-bounded pages and nothing
        else, and the records it lands are exactly the
        gap's — the retitled issue standing as the write
        side judges it, the new issue standing, the
        boundary record re-landed harmlessly at the
        watermark itself, and every record outside the
        bound untouched where it stood."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        # The bound, stated in the manifest as the card
        # requires: the watermark read off the standing
        # corpus, the since asked under, the requests
        # issued — and every request the fetcher was
        # handed carried the bound.
        self.assertEqual(manifest["bound"], {
            "form": "watermark", "watermark": WATERMARK,
            "since": WATERMARK})
        self.assertTrue(all(
            endpoint.endswith(f"&since={WATERMARK}")
            for endpoint, _ in fetcher.requests
            if "/contents/" not in endpoint))
        # Three gap records over two issue pages; one
        # gap comment over one page; the three design
        # documents re-read whole beside the bound (GR
        # #1883 — documents carry no delta). Nothing
        # else was asked.
        self.assertEqual(manifest["cost"]["requests_issued"], 6)
        self.assertEqual(len(fetcher.requests), 6)
        self.assertEqual(manifest["issues_total"], 3)
        self.assertEqual(manifest["comments_total"], 1)
        # The gap's reconciliation: every gap record
        # standing by natural key, and the watermark
        # advanced to the gap's newest stamp — the new
        # issue's, landed last in updated_at order.
        rec = manifest["reconciliation"]
        self.assertEqual(rec["form"], "gap")
        self.assertEqual(rec["gap_records"], 3)
        self.assertEqual(rec["standing_by_natural_key"], 3)
        self.assertTrue(rec["reconciled"])
        self.assertEqual(rec["watermark_after"],
                         "2026-12-22T09:20:00Z")
        # Exactly the gap landed: the retitle stands,
        # the new issue stands, the boundary record
        # stands as it stood, and the corpus outside the
        # bound is untouched — the pull request's row
        # still carries the stamp it landed with, and
        # the standing claim the fixture's sequence
        # judged still stands.
        landed = manifest["landed"]
        self.assertEqual(landed["issues_rows"], 5)
        self.assertEqual(landed["pull_requests_rows"], 1)
        self.assertEqual(landed["claims_standing"], 1)
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")
        self.assertEqual(
            self._one("SELECT updated_at FROM issues"
                      " WHERE number = 1765")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T09:15:00Z")
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1901")[0],
            "the gap's new issue")
        self.assertEqual(
            self._one("SELECT updated_at FROM issues"
                      " WHERE number = 1760")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"), WATERMARK)
        self.assertEqual(
            self._one("SELECT updated_at FROM pull_requests"
                      " WHERE number = 1718")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T02:08:42Z")

    def test_an_interrupted_gap_pull_leaves_the_watermark_unmoved(self):
        """The interruption proof (GR #1802): the pull
        refused at its second endpoint lands nothing —
        the watermark stands where it stood, the gap's
        records stand unlanded — and the re-pull under
        the same bound covers the same gap whole, its
        landing the uninterrupted run's own."""

        class RefusingGapFetcher(GapFetcher):
            def fetch_pages(self, endpoint):
                if "/issues/comments" in endpoint:
                    raise domaininit.DomainInitError(
                        "the pull's read of the comments "
                        "endpoint was refused (the specimen's "
                        "refusal)")
                return super().fetch_pages(endpoint)

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        with self.assertRaises(domaininit.DomainInitError):
            domaininit.initialize(
                self.db, REPO,
                RefusingGapFetcher(gap_corpus_v2()),
                catch_up=True)
        self.assertEqual(
            domaininit._iso(domaininit.read_watermark(self.db, REPO)),
            WATERMARK)
        self.assertNotEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)
        manifest = domaininit.initialize(
            self.db, REPO, GapFetcher(gap_corpus_v2()),
            catch_up=True)
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(manifest["landed"]["issues_rows"], 5)
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")

    def test_no_watermark_refuses_and_the_full_repull_cures(self):
        """A corpus landed before the tables carried
        updated_at states no watermark (GR #1802): the
        catch-up refuses in plain words rather than
        guessing a bound, and the full re-pull — named
        as what it is, not the catch-up's shape — lands
        the corpus whole, its stamps with it, after
        which the watermark stands and the catch-up
        takes its form."""
        stampless = copy.deepcopy(FIXTURE)
        for item in stampless["issues"]:
            item.pop("updated_at", None)
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=stampless))
        self.assertIsNone(domaininit.read_watermark(self.db, REPO))
        with self.assertRaises(domaininit.DomainInitError) as ctx:
            domaininit.initialize(
                self.db, REPO, FixtureFetcher(), catch_up=True)
        self.assertIn("no watermark stands", str(ctx.exception))
        self.assertIn("--full", str(ctx.exception))
        manifest = domaininit.initialize(
            self.db, REPO, FixtureFetcher(), full=True)
        self.assertEqual(manifest["act"], "full-repull")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(manifest["landed"]["issues_rows"], 4)
        self.assertEqual(
            domaininit._iso(domaininit.read_watermark(self.db, REPO)),
            WATERMARK)
        manifest = domaininit.initialize(
            self.db, REPO, GapFetcher(FIXTURE), catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        self.assertEqual(
            manifest["reconciliation"]["gap_records"], 1)
        self.assertTrue(manifest["reconciliation"]["reconciled"])

    def test_populate_dispatches_through_the_cli(self):
        from gameright.core import cli

        fetcher = FixtureFetcher(page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("initialized", text)
        self.assertIn("RESULT PASS", text)
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)

    def test_populate_catch_up_dispatches_through_the_cli(self):
        from gameright.core import cli

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        # The command is its own process on its own
        # connection: close this connection's read
        # transaction, or the schema act on the other
        # connection waits on its locks forever.
        self.db.commit()
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn, "--catch-up"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("caught-up", text)
        self.assertIn(f"bound: since {WATERMARK}", text)
        self.assertIn("RESULT PASS", text)

    def test_populate_full_dispatches_through_the_cli(self):
        from gameright.core import cli

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        self.db.commit()  # the command's own connection, as above
        fetcher = FixtureFetcher(page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn, "--full"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("full-repull", text)
        self.assertIn("RESULT PASS", text)
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)

    def test_populate_names_one_act_not_both(self):
        from gameright.core import cli

        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["signal", "populate", "--repo", REPO,
                             "--dsn", self.dsn,
                             "--catch-up", "--full"])
        self.assertNotEqual(code, 0)
        self.assertIn("not both", out.getvalue())

    def test_populate_stands_the_read_layer(self):
        from gameright.core import cli

        fetcher = FixtureFetcher(page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn])
        self.assertEqual(code, 0)
        self.assertIn("read layer", out.getvalue())
        # The prepared presentation state stands: the
        # serve's state poll answers from the read
        # layer's views, and the act that populates
        # stands them — a populate without them leaves
        # the server half-initialized.
        self.assertEqual(
            self._one("SELECT count(*) FROM standing_issues")[0], 4)

    def test_a_comment_outside_the_corpus_lands_nothing(self):
        from gameright.signal import domainschema

        domainschema.apply_schema(self.db)
        pull = {
            "issues": [FIXTURE["issues"][3]],  # #1765 alone
            "comments": [{
                "id": 1, "body": "/claim by a stranger",
                "created_at": "2026-12-22T00:00:00Z",
                "user": {"login": "someone"},
                "issue_url": ("https://api.github.com/repos/"
                              "ViraXVespa/GameRight/issues/9999"),
            }],
            "requests": [], "rate_before": None, "rate_after": None,
            "seconds": 0.0,
        }
        counts = domaininit.populate(self.db, REPO, pull)
        self.assertEqual(counts["comments_without_issue"], 1)
        self.assertEqual(counts["issues_rows"], 1)
        self.assertEqual(counts["claims_standing"], 0)


class SetupActPostgresTests(unittest.TestCase):
    """The setup act's initialization (GR #1834): the
    serve's startup reduced to the Author's sentence —
    the serve polls the state, its steps are done, the
    page is ready — with the schema and the corpus
    carried by the setup act, where they belong. The
    specimens: setup names the initialization as the
    stand-up's remaining setup step where the
    deployment declares the domain layer, and stands
    none of it itself; setup refuses the declaration
    where the deployment's database is not Postgres,
    before anything is laid down; setup without the
    declaration initializes nothing; the operator's
    populate performs the act whole on the domain
    layer's own database, and meets a journal-opened
    database with the read layer's plain refusal; and
    a serve start over an uninitialized database
    stands nothing — no schema, no read layer, no
    pull — the uninitialized state being the setup
    act's unfinished business, never the serve's to
    finish."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_setup_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        import tempfile

        self._root = tempfile.mkdtemp(prefix="gr-1834-setup-")

    def tearDown(self):
        self.db.close()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _domain_tables_standing(self) -> int:
        return self._one(
            "SELECT count(*) FROM information_schema.tables"
            " WHERE table_schema = 'public'"
            " AND table_name IN ('issues', 'pull_requests',"
            " 'presentation_refreshes')")[0]

    def test_setup_names_the_initialization_and_stands_none_of_it(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="postgres", journal_dsn=self.dsn,
            domain_init=True)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["domain_init"])
        text = "\n".join(found.lines)
        # The stand-up names the act as its remaining
        # setup step, the operator's populate command
        # its performer — and setup itself stands no
        # schema, no corpus, no read layer: the whole
        # initialization stands on the setup act's side
        # of the line, none of it in setup's own writes
        # and none in any serve start.
        self.assertIn("signal populate --deployment", text)
        self.assertEqual(self._domain_tables_standing(), 0)
        config = json.loads(
            (Path(self._root) / "deployment.json")
            .read_text(encoding="utf-8"))
        self.assertTrue(config["domain_init"])
        # The declaration's key form (GR #1837, census
        # A1/A2): the deployment's database stands under
        # "domain", no journal is declared beside it, and
        # the report names the database as the domain's.
        self.assertEqual(config["domain"], self.dsn)
        self.assertNotIn("journal", config)
        self.assertIn("  domain:", text)
        self.assertNotIn("  journal:", text)

    def test_populate_refuses_the_read_layer_on_a_journal_opened_database(self):
        from gameright.core import cli
        from gameright.signal.journal import open_journal

        # A journal has opened this database: its
        # projection stands as tables under the read
        # layer's view names (GR #1769's one-schema
        # collision). The population lands; the read
        # layer's standing is refused in plain words,
        # never as the driver's raw error.
        journal = open_journal(self.dsn)
        journal.close()
        fetcher = FixtureFetcher()
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn])
        self.assertEqual(code, 1)
        text = out.getvalue()
        self.assertIn("the read layer cannot stand on this database",
                      text)
        self.assertIn("RESULT FAIL", text)
        # The refusal's precision: the corpus stands
        # landed, as the refusal states.
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)

    def test_setup_refuses_the_declaration_on_a_non_postgres_database(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="sqlite", domain_init=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["reason"],
                         "domain_init on a non-Postgres deployment")
        # The refusal stands before anything is laid
        # down: no deployment stands at the root.
        self.assertFalse(
            (Path(self._root) / "deployment.json").exists())

    def test_setup_without_the_declaration_initializes_nothing(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="postgres", journal_dsn=self.dsn)
        self.assertEqual(found.status, "PASS")
        self.assertFalse(found.fields["domain_init"])
        self.assertEqual(self._domain_tables_standing(), 0)
        # A journal deployment's key form stands as it
        # stood (GR #1837): its journal reference under
        # "journal", and no domain database declared.
        config = json.loads(
            (Path(self._root) / "deployment.json")
            .read_text(encoding="utf-8"))
        self.assertEqual(config["journal"], self.dsn)
        self.assertNotIn("domain", config)

    def test_a_serve_start_takes_no_initialization_step(self):
        from gameright.core import cli
        from gameright.signal import commands

        config = {
            "domain": self.dsn, "tokens": str(
                Path(self._root) / "tokens.json"),
            "webhook_secret": "specimen", "host": "127.0.0.1",
            "port": 8799, "repos": [REPO], "claim_boards": {},
            "domain_init": True,
        }
        (Path(self._root) / "deployment.json").write_text(
            json.dumps(config), encoding="utf-8")

        def no_fetcher():
            raise AssertionError(
                "a serve start constructed the corpus fetcher — "
                "population stood in the startup path")

        served = []
        with mock.patch.object(domaininit, "GhCorpusFetcher",
                               no_fetcher), \
            mock.patch.object(
                commands.setup, "serve_domain",
                lambda *a, **k: served.append((a, k))), \
            mock.patch.object(commands.setup, "serve",
                              lambda *a, **k: served.append("journal")):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "serve",
                                 "--deployment", self._root])
        self.assertEqual(code, 0)
        # The start dispatched to the domain serve, once,
        # on the deployment's declared database — and
        # stood nothing on the empty database it polled:
        # no schema, no read layer, no pull. The state
        # was the setup act's to stand, and it did not
        # stand here.
        self.assertEqual(len(served), 1)
        self.assertEqual(served[0][0][0], self.dsn)
        self.assertEqual(self._domain_tables_standing(), 0)
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM information_schema.views"
                " WHERE table_schema = 'public'"
                " AND table_name = 'standing_issues'")[0], 0)


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class FullRepullLockFormTests(unittest.TestCase):
    """The full re-pull's lock form (GR #1889): the
    re-pull completes against a live-shaped database —
    one standing populated, with the serve's own
    refresher cycling beside it and the state poll
    reading — and the read layer's application holds
    no lock across its statements, the shape whose
    absence deadlocked the desk's two runs against
    the live database. The class stands only where
    the DSN names a reachable server the run may
    create a scratch database on."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_fullform_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _stand_quiet(self):
        """A populated database with its read layer
        standing, before any reader stands beside it:
        the live database's shape at the moment the
        desk's re-pulls ran."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        domaininit.apply_read_layer_or_refuse(self.db)

    def test_full_repull_completes_beside_standing_readers(self):
        import threading

        import psycopg

        from gameright.signal import domainread

        self._stand_quiet()
        stop = threading.Event()
        errors: list[BaseException] = []

        def refresher() -> None:
            """The serve's own refresher, in publish.py's
            form: listen, poll, refresh what stands
            pending — cycling on the writes' notices
            while the re-pull lands."""
            conn = psycopg.connect(self.dsn)
            try:
                form = domainread.PresentationRefresher(conn)
                form.listen()
                while not stop.is_set():
                    form.poll(timeout=0.2)
                    form.refresh_pending()
            except BaseException as exc:  # the thread's
                # record is the test's to judge
                errors.append(exc)
            finally:
                conn.close()

        def poller() -> None:
            """The serve's state poll: the composed
            document, read whole, on a standing cadence
            — each read its own transaction, as a
            request's read is: the share stands for the
            read's duration and releases with it."""
            conn = psycopg.connect(self.dsn, autocommit=True)
            try:
                while not stop.is_set():
                    domainread.read_state(conn)
                    stop.wait(0.05)
            except BaseException as exc:
                errors.append(exc)
            finally:
                conn.close()

        threads = [threading.Thread(target=refresher, daemon=True),
                   threading.Thread(target=poller, daemon=True)]
        for thread in threads:
            thread.start()
        try:
            manifest = domaininit.initialize(
                self.db, REPO, FixtureFetcher(), full=True)
            domaininit.apply_read_layer_or_refuse(self.db)
        finally:
            stop.set()
            for thread in threads:
                thread.join(timeout=30)
        self.assertEqual(manifest["act"], "full-repull")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        # No reader was stopped by hand, and none died
        # in the path: the refresher and the poll stand
        # error-free at the end of the run.
        self.assertEqual(errors, [])
        for thread in threads:
            self.assertFalse(thread.is_alive())
        # The specimens' repo reads back whole: its
        # documents stand and its watermark stands.
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM repo_documents").fetchone()[0],
            len(DOCUMENTS))
        self.assertIsNotNone(domaininit.read_watermark(self.db, REPO))
        state = domainread.read_state(self.db)
        self.assertIn("issues", state["state"])

    def test_read_layer_application_holds_no_lock_across_statements(self):
        import threading
        import time

        import psycopg

        from gameright.signal import domainread

        self._stand_quiet()
        builds_before = self.db.execute(
            "SELECT count(*) FROM presentation_refreshes"
            " WHERE form = 'build'").fetchone()[0]
        self.db.commit()
        # The standing reader in its live form: the
        # serve poll's own read of the composed state,
        # its transaction held open across the
        # application — the share the desk's specimens
        # name. The read's locks stand on the prepared
        # state alone (a materialized view's read does
        # not expand to its sources), and the only act
        # that asks against them is the last panel's
        # re-statement, so the application travels its
        # whole list before it waits — the moment the
        # one-transaction form stood holding every
        # lock it had taken.
        blocker = psycopg.connect(self.dsn)
        domainread.read_state(blocker)
        apply_db = psycopg.connect(self.dsn)
        apply_pid = apply_db.execute(
            "SELECT pg_backend_pid()").fetchone()[0]
        apply_db.commit()
        errors: list[BaseException] = []

        def apply() -> None:
            try:
                domainread.apply_read_layer(apply_db)
            except BaseException as exc:
                errors.append(exc)

        thread = threading.Thread(target=apply, daemon=True)
        try:
            thread.start()
            # The application reaches the last panel's
            # re-statement and waits on the held read:
            # an ungranted exclusive request standing
            # against presentation_state.
            deadline = time.monotonic() + 30
            waiting = 0
            while time.monotonic() < deadline:
                waiting = self.db.execute(
                    "SELECT count(*) FROM pg_locks"
                    " WHERE pid = %s AND NOT granted"
                    " AND mode = 'AccessExclusiveLock'"
                    " AND relation = 'presentation_state'::regclass::oid",
                    (apply_pid,)).fetchone()[0]
                self.db.commit()
                if waiting:
                    break
                time.sleep(0.1)
            self.assertEqual(
                waiting, 1,
                "the application never waited on the held read — "
                "the specimen did not stand")
            # While it waits, it holds nothing: no granted
            # exclusive relation lock stands against its
            # backend. The one-transaction form held
            # every table and view it had already touched
            # at this moment — the crossing's other half.
            held = self.db.execute(
                "SELECT count(*) FROM pg_locks"
                " WHERE pid = %s AND granted"
                " AND locktype = 'relation'"
                " AND mode = 'AccessExclusiveLock'",
                (apply_pid,)).fetchone()[0]
            self.db.commit()
            self.assertEqual(held, 0)
            # And the refresh completes across the wait
            # for the panel the crossing names: the
            # workers panel, whose source view the
            # application replaced first — the
            # one-transaction form still held that view
            # exclusive at this moment, and the refresh
            # of its panel waited on the hold. The
            # statement is the refresh act's own for one
            # panel; the whole act queues at the held
            # panel itself by the lock queue's fairness,
            # in either form — ordering, not deadlock —
            # and stands proved whole below, after the
            # wait clears.
            refresh_db = psycopg.connect(self.dsn, autocommit=True)
            try:
                refresh_db.execute("SET lock_timeout = '20s'")
                refresh_db.execute(
                    "REFRESH MATERIALIZED VIEW CONCURRENTLY "
                    "presentation_workers")
            finally:
                refresh_db.close()
        finally:
            blocker.rollback()
            blocker.close()
            thread.join(timeout=120)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        apply_db.close()
        # The whole refresh act, after the wait clears:
        # it completes, and its record stands.
        refresh_db = psycopg.connect(self.dsn, autocommit=True)
        try:
            record = domainread.refresh_presentation(
                refresh_db, ["issues"])
        finally:
            refresh_db.close()
        self.assertIn(record["form"], ("concurrent", "plain"))
        builds_after = self.db.execute(
            "SELECT count(*) FROM presentation_refreshes"
            " WHERE form = 'build'").fetchone()[0]
        self.assertEqual(builds_after, builds_before + 1)


if __name__ == "__main__":
    unittest.main()
