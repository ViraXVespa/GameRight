from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import json
import unittest
from unittest import mock
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import REPO
from test_domaininit_3 import GhFetcher_part2


class GhFetcherTests(unittest.TestCase, GhFetcher_part2):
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
