from __future__ import annotations
import json
import queue
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from .. import privacy, statevocabulary
from .page_shape import withhold_marked_titles
from .receipts import PAGE_ORIGIN


def _state_etag(generation) -> str | None:
    """The state read's validator (GR #2420, slice 1):
    the standing generation in the weak form — the tag
    is the layer's own version token, never a content
    hash, and weak because the same generation travels
    in more than one encoding (slice 2). Since Step 6e
    the token is the layer's latest movement moment,
    carried as its ISO text."""
    if generation is not None:
        return f'W/"{generation}"'
    return None


def _validator_matches(header: str, generation) -> bool:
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

    #: The wake channel's heartbeat cadence (GR #2687):
    #: a comment frame on an otherwise silent channel,
    #: so the proxies between the page and the serve do
    #: not idle the channel out. It carries nothing and
    #: wakes nothing — the page's re-read is woken by a
    #: wake frame alone.
    _WAKE_HEARTBEAT_SECONDS = 25.0

    def _send_wake(self) -> None:
        """The page's push channel (GR #2687): a
        server-sent-events feed carrying wakes and
        nothing else. The serve holds the channel; the
        wake hub's subscribers stand here; a wake frame
        names the generation a completed refresh landed,
        and the page answers it with its standing
        conditional re-read of /state. The channel
        carries no record — a generation number is the
        whole payload — so it stands public like the
        page's own /state leg, on the page's origin.
        A serve standing no hub refuses by name, in
        GR #2142's form: the channel declared not
        standing rather than a connection dropped."""
        hub = getattr(
            self.__class__._serve.domain, "wake_hub", None)
        if hub is None:
            self._send(503, {
                "error": "the wake channel does not stand on "
                         "this serve — no wake hub stands in "
                         "its composition",
            }, cors_origin=PAGE_ORIGIN)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header(
            "Access-Control-Allow-Origin", PAGE_ORIGIN)
        self.end_headers()
        wakes = hub.subscribe()
        try:
            self.wfile.write(b"retry: 3000\n\n")
            self.wfile.flush()
            while True:
                try:
                    generation = wakes.get(
                        timeout=self._WAKE_HEARTBEAT_SECONDS)
                except queue.Empty:
                    frame = b": heartbeat\n\n"
                else:
                    frame = (
                        "event: wake\ndata: "
                        + json.dumps({"generation": generation})
                        + "\n\n").encode("utf-8")
                self.wfile.write(frame)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            hub.unsubscribe(wakes)

    def do_GET(self) -> None:  # noqa: N802 - the server's own naming
        if self.path == "/" or self.path == "/page":
            self._send_page()
            return
        if self.path == "/wake" or self.path.startswith("/wake?"):
            self._send_wake()
            return
        if self.path == "/wake-entries" \
                or self.path.startswith("/wake-entries?"):
            # One desk's wake set, read as its own
            # query (GR #2928, statement 73): the
            # wake hooks' per-reader route — the
            # entries routed to the named consumer,
            # open, past the reader's cursor, in the
            # wake form's fields. Gated on the
            # surface's credential, as the composed
            # document's credentialed leg is: the
            # wake member was the credentialed
            # document's one standing external read,
            # and its set route carries the same gate
            # in its own form. A read naming no
            # consumer is refused in plain words —
            # the set is a desk's, or it is not
            # this route's to answer.
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            consumer = (query.get("consumer") or [""])[0]
            if not consumer:
                self._send(400, {
                    "error": "the wake set read names its "
                             "consumer — ?consumer=<desk>"
                             "&after=<cursor>"})
                return
            try:
                after = int((query.get("after") or ["0"])[0])
            except ValueError:
                self._send(400, {
                    "error": "the wake set read's cursor "
                             "is a wake entry id — "
                             "?after=<id>"})
                return
            try:
                rows = (
                    self.__class__._serve.domain
                    .read_wake_entries(consumer, after))
            except Exception as exc:
                self._refuse_layer(exc)
                return
            self._send(200, {
                "wake_entries": rows,
                "consumer": consumer,
                "after": after,
            })
            return
        if self.path == "/assets" \
                or self.path.startswith("/assets?"):
            # The identity assets' serving route (GR
            # #3074, the page phase's leg): the record's
            # standing asset for a subject and kind, its
            # bytes served under their recorded media
            # type, the digest verified in the read
            # before anything is served. The /state
            # document carries no bytes — a document of
            # rows is not a media answer — so the page's
            # marks and the owner's picture travel this
            # route. A subject or kind the record does
            # not carry is refused in plain words; the
            # page draws its plain form where no asset
            # stands, and invents no mark.
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            subject = (query.get("subject") or [""])[0]
            kind = (query.get("kind") or [""])[0]
            if not subject or not kind:
                self._send(400, {
                    "error": "the asset read names its "
                             "subject and kind — "
                             "?subject=<key>&kind=<kind>"},
                    cors_origin=PAGE_ORIGIN)
                return
            try:
                row = (
                    self.__class__._serve.domain
                    .identity_asset(subject, kind))
            except Exception as exc:
                self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                return
            if row is None:
                self._send(404, {
                    "error": f"no identity asset stands "
                             f"for {subject} ({kind}) — "
                             f"the record carries none"},
                    cors_origin=PAGE_ORIGIN)
                return
            body = row["body"]
            self.send_response(200)
            self.send_header("Content-Type", row["media_type"])
            self.send_header("Content-Length", str(len(body)))
            self.send_header(
                "Cache-Control", "public, max-age=300")
            self.send_header(
                "Access-Control-Allow-Origin", PAGE_ORIGIN)
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/replay" or self.path.startswith("/replay?"):
            # The replay read (GR #3216, under GR
            # #3030's verdict and statement 118's
            # amendment): the retro read beside the
            # live one — the window's moment index
            # (`from` and `to`), or the state as it
            # stood at one past moment (`at`). Two
            # bounded reads at the asking over the
            # history twins and the flow record; no
            # replay store stands behind either, and
            # no conditional answer stands on this
            # route: a frame is a derivation at the
            # asking, never a prepared document a
            # validator could version. No sample lands
            # from a replay read — a past frame is not
            # the standing set, and the samples record
            # the standing set alone. The legs mirror
            # /state's: the public leg takes the
            # layer's marks pass at the read and
            # refuses by name where no marks record
            # stands; the credentialed leg takes the
            # serve's own marks and joins the
            # period-gated texts at the send where the
            # frame's moment stands inside a recorded
            # period, under the same desk-for
            # exception as the live leg's texts — a
            # text outside every period is excluded at
            # every moment, and the frame states the
            # supply's standing either way.
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)

            def _stated_moment(name):
                values = query.get(name)
                if not values:
                    return None
                try:
                    parsed = datetime.fromisoformat(
                        values[0].replace("Z", "+00:00"))
                except ValueError:
                    return None
                if parsed.tzinfo is None:
                    return None
                return parsed

            at = _stated_moment("at") if "at" in query else None
            start = _stated_moment("from") if "from" in query else None
            end = _stated_moment("to") if "to" in query else None
            named = [name for name in ("at", "from", "to")
                     if name in query]
            if named == ["at"] and at is not None:
                if at > datetime.now(timezone.utc):
                    self._send(400, {
                        "error": "the stated moment stands ahead "
                                 "of the record — a replay reads "
                                 "the past the record carries, "
                                 "never a moment it has not "
                                 "reached",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                presented = self._agent()
                try:
                    document = (
                        self.__class__._serve.domain
                        .read_replay_state(at))
                    if presented is None:
                        standing = (
                            self.__class__._serve.domain
                            .layer_marks())
                    else:
                        standing = None
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                if presented is None:
                    if standing is None:
                        self._send(503, {
                            "error": "the layer's marks record "
                                     "does not stand — the "
                                     "public read waits on the "
                                     "derivation that writes it "
                                     "(GR #2580)",
                        }, cors_origin=PAGE_ORIGIN)
                        return
                    marks, _marks_read_at = standing
                    withhold_marked_titles(document["state"], marks)
                else:
                    withhold_marked_titles(
                        document["state"],
                        self.__class__._serve.current_marks())
                payload = {
                    "envelope": statevocabulary.STATE_ENVELOPE,
                    "served_at": time.time(),
                    "state": document["state"],
                    "presentation": document["presentation"],
                    "replay": document["replay"],
                    "series": document["series"],
                }
                if presented is not None:
                    if document["replay"].get("period") is not None \
                            and not (
                                self._surface is not None
                                and self.__class__._serve.surfaces
                                .relation(self._surface["key"])
                                is not None):
                        try:
                            payload["texts"] = (
                                self.__class__._serve.domain
                                .read_replay_texts(at))
                        except Exception as exc:
                            self._refuse_layer(
                                exc, cors_origin=PAGE_ORIGIN)
                            return
                    self.__class__._serve.domain.note_access(
                        presented, "state-read")
                self._send(200, payload, cors_origin=PAGE_ORIGIN)
                return
            if sorted(named) == ["from", "to"] and start is not None \
                    and end is not None:
                if start >= end:
                    self._send(400, {
                        "error": "the stated window stands empty "
                                 "— its start does not precede "
                                 "its end",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                try:
                    answer = (
                        self.__class__._serve.domain
                        .read_replay_index(start, end))
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                self._send(200, answer, cors_origin=PAGE_ORIGIN)
                return
            self._send(400, {
                "error": "a replay read names either one past "
                         "moment (`at`) or one window (`from` "
                         "and `to`), each as an ISO moment with "
                         "its zone — the read names nothing "
                         "else, and sets nothing",
            }, cors_origin=PAGE_ORIGIN)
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
            # titles are withheld on both legs — at the
            # serve on the credentialed leg, at the read
            # on the public leg, under the layer's own
            # marks record (GR #2580; GR #2776: the public
            # leg reads the views the page binds and takes
            # the marks pass at the read — no composed
            # document stands on its path). Both reads carry
            # the generation as their validator and answer
            # it conditionally (GR #2420, slice 1), and
            # travel compressed when the reader offers
            # gzip (slice 2).
            served_at = time.time()
            watching = self.__class__._serve.viewers.note(
                self._viewer_identity(), served_at)
            # The livestream mode (GR #2422, slice C;
            # re-derived from the record, GR #3212,
            # design statement 118): the credentialed
            # leg below carries the author's-ingress
            # texts while a livestream period stands
            # open in the record — the mode derived
            # from ``livestream_periods`` at the asking,
            # the Author's activation route its only
            # writer. Nothing in the read states the
            # mode: the stated-viewing-state form this
            # read once took — a `livestream=on` in the
            # read's own query — stands retired whole;
            # the query names nothing here, and a read
            # naming it behaves exactly as one that does
            # not. This read sets nothing and stores
            # nothing (design/signal-livestream-mode.md).
            # The public leg takes no part in this: its
            # answer is the bindings' rows, whose member
            # list the views close, so no texts member
            # stands on the public read in any form.
            # The conditional read (GR #2420, slice 1):
            # a reader holding the standing generation's
            # validator is answered 304 from the
            # generation row alone — the composed
            # document is never fetched, the marks never
            # walked, no sample written; the comparison
            # the page made after the whole download now
            # stands before it. A reader naming no
            # validator takes the standing path whole,
            # at its standing cost. A read the record
            # carries the mode for takes the standing
            # path whole too: the validator versions the
            # prepared document, not the record's
            # standing, and a mode-off validator must
            # not answer a mode-on read with the
            # mode-off form's not-modified.
            validator = self.headers.get("If-None-Match")
            # The presenting surface, verified ahead of
            # the conditional branch (GR #2760): a
            # credentialed read answered not-modified is
            # still a signed state read, and the access
            # record names it — the verification the leg
            # decision below already performs, standing
            # where the conditional answer can read it.
            # A reader presenting no credential verifies
            # as no surface and records nothing.
            presented = self._agent()
            if validator is not None:
                try:
                    generation = (
                        self.__class__._serve.domain.state_generation())
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                if generation is None:
                    self._send(503, {
                        "error": "the layer carries no movement yet"
                                 " — nothing stands to read on this layer",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                if _validator_matches(validator, generation):
                    # The mode's guard (GR #3212): the
                    # validator versions the prepared
                    # document, not the periods record —
                    # while a period stands open the read
                    # is answered whole below, so the
                    # texts the record carries reach it;
                    # the not-modified answer stands only
                    # where no period stands open.
                    try:
                        period_open = (
                            self.__class__._serve.domain
                            .livestream_open_since() is not None)
                    except Exception as exc:
                        self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                        return
                    if not period_open:
                        if presented is not None:
                            self.__class__._serve.domain.note_access(
                                presented, "state-read")
                        self._send_not_modified(
                            _state_etag(generation),
                            cors_origin=PAGE_ORIGIN)
                        return
            # The reader's form decides the leg: the
            # credential check stands here, ahead of
            # either read — since Step 6e both legs
            # take the one bindings answer (GR #2993);
            # the leg decides the marks pass and the
            # members that join at the send, never the
            # state's shape.
            if presented is None:
                # The public leg (GR #2776): the page's
                # state read from the read layer's
                # bindings — each member the rows of
                # the view its picture binds, in the
                # view's own shape, read at this read's
                # moment over the prepared panels. No
                # composed document stands on the path:
                # the maintained projection the refresh
                # stored (GR #2420, slice 3) stands
                # retired whole. The marks pass stands
                # here, at the read, under the layer's
                # own record (GR #2580): where no record
                # stands the read refuses by name rather
                # than answer uncensored — the retired
                # composer's refusal at the seam,
                # carried to the read. The per-request
                # members join at the send, as they
                # always stood outside any composition:
                # the served moment, the viewers, the
                # sibling series read (GR #1818 — beside
                # the state, never inside it). The
                # sample lands from the answer: its
                # workers member carries the figures'
                # fields, so the sample states the same
                # standing set the prepared state's does.
                try:
                    page = (
                        self.__class__._serve.domain
                        .read_page_state())
                    standing = (
                        self.__class__._serve.domain
                        .layer_marks())
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                if page["presentation"].get("generation") is None:
                    self._send(503, {
                        "error": "the layer carries no movement yet"
                                 " — nothing stands to read on this layer",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                if standing is None:
                    self._send(503, {
                        "error": "the layer's marks record does not stand"
                                 " — the public read waits on the"
                                 " derivation that writes it (GR #2580)",
                    }, cors_origin=PAGE_ORIGIN)
                    return
                marks, _marks_read_at = standing
                withhold_marked_titles(page["state"], marks)
                etag = _state_etag(
                    page["presentation"].get("generation"))
                answer = {
                    "envelope": statevocabulary.STATE_ENVELOPE,
                    "state": page["state"],
                    "presentation": page["presentation"],
                    "served_at": served_at,
                    "viewers": watching,
                    "view_scope": (
                        list(self.__class__._serve.view_scope)
                        if self.__class__._serve.view_scope else None),
                    "series": (
                        self.__class__._serve.domain.read_series(
                            served_at)),
                }
                self.__class__._serve.domain.note_sample(
                    served_at, watching, answer)
                self._send(200, answer, cors_origin=PAGE_ORIGIN,
                           headers={"ETag": etag} if etag else None)
                return
            # Not-ready is declared by name (GR #2142):
            # the layer's movement is the readiness —
            # a layer that has never moved has nothing
            # standing to read. The credentialed leg
            # takes the same bindings answer as the
            # public leg (Step 6e, GR #2993: one /state
            # answer — the credential changes what a
            # reader's standing admits, never the
            # answer's shape); its marks pass is this
            # serve's own, as it has always stood for
            # this leg, and the livestream member below
            # joins as it always has.
            try:
                document = (
                    self.__class__._serve.domain
                    .read_page_state())
            except Exception as exc:
                self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                return
            if document["presentation"].get("generation") is None:
                self._send(503, {
                    "error": "the layer carries no movement yet"
                             " — nothing stands to read on this layer",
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
            withhold_marked_titles(
                document["state"],
                self.__class__._serve.current_marks())
            payload = {
                "envelope": statevocabulary.STATE_ENVELOPE,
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
            if not (
                    self._surface is not None
                    and self.__class__._serve.surfaces.relation(
                        self._surface["key"]) is not None):
                # The texts join at the send (GR #2422,
                # slice C; the mode re-derived from the
                # record, GR #3212), beside the document
                # as the series stands: the
                # author's-ingress route's stored gists
                # at or after the open period's start —
                # their bodies and flags as the route
                # wrote them, the display the livestream's
                # surfaces draw from. With no period
                # standing open the serve's read carries
                # no texts and no member stands in the
                # answer: absent, not empty, as the
                # route's own read carries it. The one
                # exception (GR #2795): the texts never
                # join for a surface standing in a
                # desk-for relation — they are the
                # Author's own ingress, house-side
                # material, and a helper receives the
                # standing document without the member,
                # exactly as a mode-off read carries it.
                try:
                    texts = (
                        self.__class__._serve.domain
                        .read_texts())
                except Exception as exc:
                    self._refuse_layer(exc, cors_origin=PAGE_ORIGIN)
                    return
                if texts is not None:
                    payload["texts"] = texts
            self.__class__._serve.domain.note_sample(served_at, watching, document)
            self.__class__._serve.domain.note_access(
                presented, "state-read")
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
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            query = urllib.parse.parse_qs(
                urllib.parse.urlparse(self.path).query)
            desk = (query.get("desk") or [""])[0]
            surfaces = self.__class__._serve.surfaces
            relation = surfaces.relation(agent)
            if relation is not None:
                # A helper's read scope (GR #2795),
                # read by its mode (GR #2845, GR
                # #2846): the mode is a communication
                # topology, and the read carries it.
                # A pseudo-desk surface reads through
                # its primary — the pending set of
                # the desk it works for, alone; its
                # own key is not a contact, and a read
                # naming it takes the desk set
                # through the primary. A
                # co-orchestrator reads as one
                # surface with its primary: its own
                # key's rows, its desk's set, and the
                # primary's own key's rows across the
                # pairing. A read naming any other
                # desk is refused in plain words.
                effective = surfaces.relation_desk(agent)
                mode = relation.get("mode")
                primary = relation.get("primary") or ""
                try:
                    primary_row = surfaces.rows.get(primary)
                except Exception:
                    primary_row = None
                primary_key = (
                    primary if primary_row is not None else None)
                if mode == "pseudo-desk":
                    allowed = {agent, effective}
                else:
                    allowed = {agent, effective, primary_key}
                if desk and desk not in allowed:
                    self._send(403, {
                        "error": f"the read names desk {desk}, which is"
                                 f" not the desk {agent} works for"
                                 f" ({effective}) or its own key — a"
                                 " helper reads its own desk's traffic"
                                 " and no other desk's"})
                    return
                try:
                    if mode == "pseudo-desk":
                        rows = self.__class__._serve.domain.deliveries(
                            effective)
                    elif desk:
                        rows = self.__class__._serve.domain.deliveries(desk)
                    else:
                        sets = [
                            self.__class__._serve.domain.deliveries(agent),
                            self.__class__._serve.domain.deliveries(
                                effective)]
                        if primary_key:
                            sets.append(
                                self.__class__._serve.domain.deliveries(
                                    primary_key))
                        by_id = {}
                        for one_set in sets:
                            for row in one_set:
                                by_id[row["id"]] = row
                        rows = [by_id[row_id]
                                for row_id in sorted(by_id)]
                except Exception as exc:
                    self._refuse_layer(exc)
                    return
                self.__class__._serve.domain.note_access(
                    agent, "deliveries-read")
                self._send(200, {"deliveries": rows})
                return
            try:
                rows = self.__class__._serve.domain.deliveries(desk or None)
            except Exception as exc:
                self._refuse_layer(exc)
                return
            if desk and desk == agent:
                # The primary's side of the merged
                # read (GR #2846): a surface standing
                # as a co-orchestrator's primary,
                # reading its own key's set, reads
                # its subjects' keyed rows in the
                # same answer — the pair's traffic
                # as one surface's, across the
                # pairing.
                subjects = surfaces.co_orchestrator_subjects(agent)
                if subjects:
                    try:
                        by_id = {row["id"]: row for row in rows}
                        for subject in subjects:
                            for row in (
                                    self.__class__._serve.domain
                                    .deliveries(subject)):
                                by_id[row["id"]] = row
                        rows = [by_id[row_id]
                                for row_id in sorted(by_id)]
                    except Exception as exc:
                        self._refuse_layer(exc)
                        return
            self.__class__._serve.domain.note_access(
                agent, "deliveries-read")
            self._send(200, {"deliveries": rows})
            return
        if self.path.startswith("/claims"):
            # The claims read on the settled tables
            # (GR #1769): the read layer's issue
            # standing, composed at the serve — the
            # GR #1729 derivation on its new home. A
            # repo standing under the deployment's
            # privacy marks contributes no claim rows.
            agent = self._agent()
            if agent is None:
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
            surfaces = self.__class__._serve.surfaces
            if surfaces.relation(agent) is not None:
                # A helper's claims scope (GR #2795):
                # the primary's public record alone —
                # the claims standing on the repository
                # the layer carries under the desk's own
                # name, desks being named by their
                # repos. Another project's claims do
                # not stand in its answer.
                effective = surfaces.relation_desk(agent)
                claims = [
                    claim for claim in claims
                    if claim["repo"].split("/")[-1] == effective
                ]
            self.__class__._serve.domain.note_access(
                agent, "claims-read")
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
