from __future__ import annotations
import time
import urllib.parse
import urllib.request
from .. import privacy, prverdict, statefold
from .page_shape import project_public_state
from .receipts import PAGE_ORIGIN


def _state_etag(generation) -> str | None:
    """The state read's validator (GR #2420, slice 1):
    the standing generation in the weak form — the tag
    is the layer's own stored version token, never a
    content hash, and weak because the same generation
    travels in more than one encoding (slice 2)."""
    if type(generation) is int:
        return f'W/"{generation}"'
    return None


def _validator_matches(header: str, generation: int) -> bool:
    """Weak comparison (RFC 9110 §8.8.3.2): the opaque
    tags compared, the weakness prefix ignored, so the
    strong and weak spellings of the held generation
    both match; a star matches any standing
    representation."""
    for candidate in header.split(","):
        candidate = candidate.strip()
        if candidate == "*":
            return True
        if candidate.startswith("W/"):
            candidate = candidate[2:]
        if candidate.strip('"') == str(generation):
            return True
    return False


class DomainHandlerReads:
    def _refuse_layer(self, exc: Exception, cors_origin: str = "*") -> None:
        """A read the domain layer could not answer,
        refused named in GR #1346's form (GR #2142):
        the serve declares not-ready rather than drop
        the connection with no answer at all."""
        self._send(503, {
            "error": f"the domain layer does not answer: {exc}",
        }, cors_origin=cors_origin)

    def do_GET(self) -> None:  # noqa: N802 - the server's own naming
        if self.path == "/" or self.path == "/page":
            self._send_page()
            return
        if self.path == "/state" or self.path.startswith("/state?"):
            # Two reads (GR #2301). The signaling page's
            # domain-life shape goes to a reader without
            # a surface credential: the members that life and
            # its render read, and nothing else. A reader
            # presenting the credential the write routes check
            # receives the prepared document (GR #1769),
            # panels whole (GR #1732). The sample lands in
            # the samples table either way; marked repos'
            # titles are withheld below. Both reads carry
            # the generation as their validator and answer
            # it conditionally (GR #2420, slice 1), and
            # travel compressed when the reader offers
            # gzip (slice 2).
            served_at = time.time()
            watching = self.__class__._serve.viewers.note(
                self._viewer_identity(), served_at)
            # The conditional read (GR #2420, slice 1):
            # a reader holding the standing generation's
            # validator is answered 304 from the
            # generation row alone — the composed
            # document is never fetched, the marks never
            # walked, no sample written; the comparison
            # the page made after the whole download now
            # stands before it. A reader naming no
            # validator takes the standing path whole,
            # at its standing cost.
            validator = self.headers.get("If-None-Match")
            if validator is not None:
                try:
                    generation = (
                        self.__class__._serve.domain.state_generation())
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                if generation is None:
                    self._send(503, {
                        "error": "the prepared state does not stand yet"
                                 " — no composition has landed on this layer",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                if _validator_matches(validator, generation):
                    self._send_not_modified(
                        _state_etag(generation), cors_origin=PAGE_ORIGIN)
                    return
            # Not-ready is declared by name (GR #2142):
            # a standing composition is served whole,
            # across restarts — it stands in the layer.
            try:
                document = self.__class__._serve.domain.read_state()
            except Exception as exc:
                self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                return
            if document["presentation"].get("generation") is None:
                self._send(503, {
                    "error": "the prepared state does not stand yet"
                             " — no composition has landed on this layer",
                }, cors_origin=PAGE_ORIGIN)
                return
            etag = _state_etag(document["presentation"].get("generation"))
            answer_headers = {"ETag": etag} if etag else None
            presentation = dict(document["presentation"])
            refreshed_at = presentation.get("refreshed_at")
            if refreshed_at is not None and not isinstance(
                    refreshed_at, str):
                presentation["refreshed_at"] = (
                    refreshed_at.isoformat())
            marks = self.__class__._serve.current_marks()
            for panel in ("issues", "pull_requests"):
                for row in document["state"].get(panel) or []:
                    repo = (f"{row.get('repo_owner')}/"
                            f"{row.get('repo_name')}")
                    if marks.marks_repo(repo):
                        row["title"] = ""
            payload = {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "state": document["state"],
                "presentation": presentation,
                "viewers": watching,
                "view_scope": (
                    list(self.__class__._serve.view_scope) if self.__class__._serve.view_scope else None),
                # The sibling series read (GR #1818):
                # beside the document, never inside it.
                "series": self.__class__._serve.domain.read_series(served_at),
            }
            self.__class__._serve.domain.note_sample(served_at, watching, document)
            if self._agent() is None:
                self._send(200, project_public_state(payload),
                           cors_origin=PAGE_ORIGIN,
                           headers=answer_headers)
                return
            self._send(200, payload, cors_origin=PAGE_ORIGIN,
                       headers=answer_headers)
            return
        if self.path == "/feed" or self.path.startswith("/feed?"):
            # The feed is the retired journal layer's
            # read (GR #1769): the refusal names the
            # retirement rather than serving a stale
            # fold — a signpost, not a store.
            self._send(410, {
                "error": "the feed reads the retired journal "
                         "layer — this deployment stands on "
                         "the domain layer, whose reads are "
                         "/state and /pr-verdict (GR #1769)"})
            return
        if self.path.startswith("/deliveries"):
            # The outbox read on the domain deliveries
            # table (GR #1769): the rows standing
            # undelivered for one desk — the wake form's
            # one question. Gated on the surface's credential.
            if self._agent() is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            desk = (query.get("desk") or [""])[0]
            try:
                rows = self.__class__._serve.domain.deliveries(desk or None)
            except Exception as exc:
                self._refuse_layer(exc)
                return
            self._send(200, {"deliveries": rows})
            return
        if self.path.startswith("/claims"):
            # The claims read on the settled tables
            # (GR #1769): the read layer's issue
            # standing, composed at the serve — the
            # GR #1729 derivation on its new home. A
            # repo standing under the deployment's
            # privacy marks contributes no claim rows.
            if self._agent() is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            try:
                claims = self.__class__._serve.domain.claims()
            except Exception as exc:
                self._refuse_layer(exc)
                return
            marks = self.__class__._serve.current_marks()
            claims = [
                claim for claim in claims
                if not marks.marks_repo(claim["repo"])
            ]
            self._send(200, {
                "claims": claims,
                "span": {"standing_claims": len(claims)},
            })
            return
        if self.path.startswith("/tail"):
            if self._agent() is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            # The tail is the retired journal layer's
            # read (GR #1769) — see the feed's refusal.
            self._send(410, {
                "error": "the tail reads the retired journal "
                         "layer — this deployment stands on "
                         "the domain layer, whose reads are "
                         "/state and /pr-verdict (GR #1769)"})
            return
        if self.path == "/pr-verdict" or self.path.startswith("/pr-verdict?"):
            # The pr-verdict read (GR #1698, GR #1769):
            # one PR's verdict composed from the read
            # layer — the pull request row's checks, in
            # pr-verify's standing output form. Open like
            # the state read; a repo standing under the
            # deployment's privacy marks is refused
            # whole.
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
            # An ``issue=`` parameter names the journal
            # form's issue walk, which does not stand
            # in this composition; the verdict composes
            # whole from the PR's own row. The parameter
            # is refused in plain words (GR #1837).
            if issue_raw:
                self._send(400, {
                    "error": "this serve composes the verdict "
                             "from the PR's own row — issue= "
                             "names the journal form's walk, "
                             "which does not stand here; pass "
                             "repo= and pr="})
                return
            if self.__class__._serve.current_marks().marks_repo(repo):
                self._send(403, {
                    "error": f"the repo {repo} stands under the deployment's "
                             "privacy marks — its verdict is not served"
                })
                return
            try:
                answer = self.__class__._serve.domain.pr_verdict(
                    parts[0], parts[1], pr_number)
            except Exception as exc:
                self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                return
            answer["served_at"] = served_at
            self._send(200, answer, cors_origin=PAGE_ORIGIN)
            return
        if self.path == "/health":
            # The domain layer's standing alone
            # (GR #1813): this serve holds no journal,
            # so its health states the live layer — its
            # tables' presence and its presentation's
            # generation. A layer that does not answer
            # its bounded probe is refused named, in
            # GR #1346's form.
            try:
                standing = self.__class__._serve.domain.health()
            except Exception as exc:
                self._refuse_layer(exc)
                return
            self._send(200, {"domain": standing})
            return
        self._send(404, {"error": "no such route"})
