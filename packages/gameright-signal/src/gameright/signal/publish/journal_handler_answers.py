from __future__ import annotations
import time
import urllib.parse
import urllib.request
from .. import privacy, prverdict, statefold
from .receipts import FEED_ENVELOPE, FEED_WINDOW_SECONDS, PAGE_ORIGIN, _claims_answer, _served_event


class JournalHandlerAnswers:
    def _get_health(self) -> None:
        try:
            health = self.__class__._serve.journal.health()
        except Exception as exc:
            # The store does not answer its bounded probe:
            # say so, as a refusal — a slow yes the
            # consumers' deadlines turn into a no anyway
            # is the worse lie (GR #1346).
            self._send(503, {
                "error": f"the journal does not answer: {exc}",
                "chain_ok": False,
            })
            return
        payload = {
            "events": health.events,
            "chain_ok": health.chain_ok,
            "chain_verified_through": health.chain_verified_through,
            "chain_verified_at": health.chain_verified_at,
            "chain_first_bad_seq": health.chain_first_bad_seq,
            "store": health.store_state,
            "store_detail": health.store_detail,
        }
        if self.__class__._serve.store is not None:
            # The evaluations' health (GR #1562's
            # carried need): the last evaluation of
            # each named component, from the store —
            # a dead or refused evaluation stands in
            # the health answer, not in a silence.
            # The key stands only once an evaluation
            # stands recorded, so the health form
            # GR #1346 pinned is unchanged until the
            # chain has an evaluation to report.
            evaluations = {}
            for component in ("staffing", "boundary-tabling"):
                last = self.__class__._serve.store.last_evaluation(component)
                if last is not None:
                    evaluations[component] = last
            if evaluations:
                payload["evaluations"] = evaluations
        self._send(200, payload)
        return

    def _get_pr_verdict(self) -> None:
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
        served_at = time.time()
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        repo = (query.get("repo") or [""])[0]
        pr_raw = (query.get("pr") or [""])[0]
        issue_raw = (query.get("issue") or [""])[0]
        parts = repo.split("/")
        if len(parts) != 2 or not all(parts):
            self._send(400, {"error": "the read names no repo — pass repo=OWNER/REPO"})
            return
        try:
            pr_number = int(pr_raw)
            if pr_number <= 0:
                raise ValueError
        except ValueError:
            self._send(400, {"error": "the read names no PR — pass pr=N, the PR's number"})
            return
        issue_number = None
        if issue_raw:
            try:
                issue_number = int(issue_raw)
                if issue_number <= 0:
                    raise ValueError
            except ValueError:
                self._send(400, {"error": "the read's issue is not a number — pass issue=N or omit it"})
                return
        if self.__class__._serve.current_marks().marks_repo(repo):
            self._send(403, {
                "error": f"the repo {repo} stands under the deployment's "
                         "privacy marks — its verdict is not served"
            })
            return
        answer = prverdict.verdict_for(
            self.__class__._serve.journal, repo, pr_number, issue_number)
        answer["served_at"] = served_at
        self._send(200, answer, cors_origin=PAGE_ORIGIN)
        return

    def _get_tail(self) -> None:
        if self._agent() is None:
            self._send(401, {"error": "a valid per-agent publish token is required"})
            return
        # A lower seq and a limit. The SQL stops at the
        # limit. The default call is the head's page,
        # not a read from seq 1 through the head.
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        limit = 50
        if query.get("limit"):
            try:
                limit = int(query["limit"][0])
            except ValueError:
                limit = 50
        limit = max(1, min(limit, 1000))
        if query.get("from"):
            try:
                from_seq = int(query["from"][0])
            except ValueError:
                from_seq = 1
            read = self.__class__._serve.journal.read(from_seq=from_seq, limit=limit)
        else:
            read = self.__class__._serve.journal.tail(limit)
        marks = self.__class__._serve.current_marks()
        self._send(200, {
            "events": [{"seq": seq, "event": privacy.censor_event(_served_event(ev), marks)} for seq, ev in read.events],
            "dead_letters": read.dead_letters,
            "latest": self.__class__._serve.journal.count(),
        })
        return
