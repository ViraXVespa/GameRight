from __future__ import annotations
import time
import urllib.parse
import urllib.request
from .. import privacy, prverdict, statefold
from .receipts import FEED_ENVELOPE, FEED_WINDOW_SECONDS, PAGE_ORIGIN, _claims_answer, _served_event


class JournalHandlerReads:

    def do_GET(self) -> None:  # noqa: N802
        if self.path == '/' or self.path == '/page':
            self._get_page()
            return
        if self.path == '/state' or self.path.startswith('/state?'):
            self._get_state()
            return
        if self.path == '/feed' or self.path.startswith('/feed?'):
            self._get_feed()
            return
        if self.path.startswith('/deliveries'):
            # The deliveries read (GR #1565): the rows
            # standing undelivered for one desk — the wake
            # form's one question to the store, served.
            # Token-gated like the tail; the desk is the
            # query's own parameter, and a read names only
            # the rows it returns.
            self._get_deliveries()
            return
        if self.path.startswith('/claims'):
            # The claims read, composed (GR #1729): one
            # request, the answer composed here from the
            # journal's claim derivation — see the module
            # docstring. Token-gated like the tail; a
            # journal that cannot answer the derivation
            # refuses named, in the health answer's form.
            # A repo standing under the deployment's
            # privacy marks contributes no claim rows:
            # the claim names its holder, and a marked
            # repo's movements are not served in any form.
            self._get_claims()
            return
        if self.path.startswith('/tail'):
            self._get_tail()
            return
        if self.path == '/pr-verdict' or self.path.startswith('/pr-verdict?'):
            # The pr-verdict read (GR #1698): one PR's
            # verdict composed from the journal at the
            # serve (prverdict/), in pr-verify's
            # standing output form — the route a seat
            # asks instead of polling GitHub. Open like
            # the state and feed reads; a repo standing
            # under the deployment's privacy marks is
            # refused whole, since the verdict's lines
            # are the repo's content in derived form and
            # cannot be censored piecemeal.
            self._get_pr_verdict()
            return
        if self.path == '/health':
            self._get_health()
            return
        self._send(404, {"error": "no such route"})




    def _get_claims(self) -> None:
        # The claims read, composed (GR #1729): one
        # request, the answer composed here from the
        # journal's claim derivation — see the module
        # docstring. Token-gated like the tail; a
        # journal that cannot answer the derivation
        # refuses named, in the health answer's form.
        # A repo standing under the deployment's
        # privacy marks contributes no claim rows:
        # the claim names its holder, and a marked
        # repo's movements are not served in any form.
        if self._agent() is None:
            self._send(401, {"error": "a valid per-agent publish token is required"})
            return
        try:
            claims, span = _claims_answer(self.__class__._serve.journal)
        except Exception as exc:
            self._send(503, {
                "error": f"the claims read cannot be composed: {exc}",
            })
            return
        marks = self.__class__._serve.current_marks()
        claims = [
            claim for claim in claims
            if not marks.marks_repo(claim["repo"])
        ]
        span = {**span, "standing_claims": len(claims)}
        self._send(200, {
            "claims": claims,
            "span": span,
            "latest": span["derived_through"],
        })
        return

    def _get_deliveries(self) -> None:
        # The deliveries read (GR #1565): the rows
        # standing undelivered for one desk — the wake
        # form's one question to the store, served.
        # Token-gated like the tail; the desk is the
        # query's own parameter, and a read names only
        # the rows it returns.
        if self._agent() is None:
            self._send(401, {"error": "a valid per-agent publish token is required"})
            return
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        desk = (query.get("desk") or [""])[0]
        if self.__class__._serve.store is None:
            self._send(404, {"error": "no typed store stands bound to this serve"})
            return
        self._send(200, {"deliveries": self.__class__._serve.store.undelivered(desk or None)})
        return

    def _get_feed(self) -> None:
        served_at = time.time()
        watching = self.__class__._serve.note_read(self._viewer_identity(), served_at)
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        pairs, latest = self._feed_events(query, served_at)
        marks = self.__class__._serve.current_marks()
        pairs = sorted(pairs, key=lambda pair: pair[1].occurred_at)
        self._send(200, {
            "envelope": FEED_ENVELOPE,
            "served_at": served_at,
            "viewers": watching,
            "latest": latest,
            "journalTotal": self.__class__._serve.journal.count(),
            "events": [privacy.censor_event(
                           _served_event(ev, seq), marks)
                       for seq, ev in pairs],
        }, cors_origin=PAGE_ORIGIN)
        return

    def _get_state(self) -> None:
        served_at = time.time()
        watching = self.__class__._serve.note_read(self._viewer_identity(), served_at)
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        payload = self._state(query, served_at)
        payload = privacy.censor_state_payload(
            payload, self.__class__._serve.current_marks())
        payload["viewers"] = watching
        payload["view_scope"] = (
            list(self.__class__._serve.view_scope) if self.__class__._serve.view_scope else None)
        self._send(200, payload, cors_origin=PAGE_ORIGIN)
        return

    def _get_page(self) -> None:
        self._send_page()
        return
