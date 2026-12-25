from __future__ import annotations
import hashlib
import hmac
import json
import time
from ..envelope import Event, make_event
from ..convert import convert, table_webhook_payload
from .receipts import alias_finish_event, webhook_receipt


class JournalHandlerPosts:
    def do_POST(self) -> None:  # noqa: N802 - the server's own naming
        if self.path == '/deliveries/ack':
            # Delivery is a row (GR #1565): the wake's
            # carrier acknowledges the rows it carried by
            # marking them delivered in the store — the
            # read-back is a select in the same store, and
            # no file changes hands.
            self._post_deliveries_ack()
            return
        if self.path == '/events':
            self._post_events()
            return
        if self.path == '/webhooks/github':
            self._post_github_webhook()
            return
        self._send(404, {"error": "no such route"})


    def _post_events(self) -> None:
        agent = self._agent()
        if agent is None:
            self._send(401, {"error": "a valid per-agent publish token is required"})
            return
        try:
            data = json.loads(self._body() or b"{}")
        except ValueError:
            self._send(400, {"error": "the body must be a JSON object"})
            return
        if not isinstance(data, dict):
            self._send(400, {"error": "the body must be a JSON object"})
            return
        missing = [key for key in ("type", "source_key") if not data.get(key)]
        if missing:
            self._send(400, {
                "error": "missing required field(s): " + ", ".join(missing)
                + " — source_key is the event's dedupe identity (see the setup steps)",
            })
            return
        # Server-side defaults for the envelope fields a raw
        # publisher may omit; source_key has no safe default
        # and is required above. ingress and observed_at are
        # always the server's own stamps.
        data.setdefault("occurred_at", time.time())
        data.setdefault("provenance", "reported")
        data.setdefault("source_hash", "")
        data["ingress"] = agent
        data["observed_at"] = time.time()
        # Presence is automatic (GR #1323): an event
        # naming a worker but no desk stands under
        # its publisher's own name — the token's
        # agent identity is the emission's desk name
        # until a deployment names it otherwise. A
        # publisher never has to declare a desk for
        # its workers to stand on the board, and an
        # event carrying a desk keeps its own.
        if data.get("worker") and not data.get("sub_contact"):
            data["sub_contact"] = agent
        alias_specs = self.__class__._serve._canonicalize_event(data, agent)
        try:
            event = Event.from_dict(data)
        except Exception as exc:  # a malformed event is refused, never half-appended
            self._send(400, {"error": f"the event body is not a valid envelope: {exc}"})
            return
        result = self.__class__._serve.append_and_signal(event)
        if result.inserted:
            named = (event.refs or {}).get("worker_named") or ""
            for item_key, started_at in alias_specs:
                correction = alias_finish_event(
                    desk=event.sub_contact or agent,
                    emitted=named, canonical=event.worker,
                    item_key=item_key, started_at=started_at,
                    now=time.time())
                corr_result = self.__class__._serve.append_and_signal(correction)
                self.__class__._serve._watch_note(correction, corr_result)
        self.__class__._serve._watch_note(event, result)
        self._send(202, {"seq": result.seq, "inserted": result.inserted, "event_id": event.event_id})
        return

    def _post_deliveries_ack(self) -> None:
        # Delivery is a row (GR #1565): the wake's
        # carrier acknowledges the rows it carried by
        # marking them delivered in the store — the
        # read-back is a select in the same store, and
        # no file changes hands.
        agent = self._agent()
        if agent is None:
            self._send(401, {"error": "a valid per-agent publish token is required"})
            return
        try:
            data = json.loads(self._body() or b"{}")
            ids = [int(x) for x in data.get("ids", [])]
        except (ValueError, TypeError):
            self._send(400, {"error": "the body must be a JSON object with an ids list"})
            return
        if self.__class__._serve.store is None:
            self._send(404, {"error": "no typed store stands bound to this serve"})
            return
        marked = self.__class__._serve.store.mark_delivered(ids, time.time())
        self._send(200, {"marked": marked})
        return
