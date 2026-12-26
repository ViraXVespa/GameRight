from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import json
import locale
from unittest import mock
from gameright.signal import domaininit  # noqa: E402


class GhFetcher_part2:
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
