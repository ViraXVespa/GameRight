from __future__ import annotations
import hashlib
import hmac
import json
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .. import privacy
from ..githubadapter import AdapterConfig
from ..page import PAGE_HTML
from .domain_serve import DomainServe
from .receipts import ReceiptLatch, ViewerWindow
from .domain_handler_reads import DomainHandlerReads


class DomainHandlerWrites:
    def do_POST(self) -> None:  # noqa: N802 - the server's own naming
        if self.path == "/deliveries":
            # The delivery write on the serve's face
            # (GR #2759): a surface standing in its own
            # configuration writes a delivery — or, with
            # reply_to, its reply — through the signed
            # route. The sender is the verified
            # presentation's surface key, taken from the
            # presentation itself; a sender named in the
            # body names nothing. The row stands through
            # the same write the direct form uses, its
            # derivation unchanged.
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            try:
                data = json.loads(self._body() or b"{}")
            except ValueError:
                self._send(400, {"error": "the body must be a JSON object"})
                return
            if not isinstance(data, dict):
                self._send(400, {"error": "the body must be a JSON object"})
                return
            summary = str(data.get("summary") or "").strip()
            if not summary:
                self._send(400, {"error": "the body must name the delivery's summary"})
                return
            refs = data.get("refs") or {}
            if not isinstance(refs, dict):
                self._send(400, {"error": "the body's refs must be a JSON object"})
                return
            reply_to = data.get("reply_to")
            if reply_to is not None and (
                    isinstance(reply_to, bool)
                    or not isinstance(reply_to, int)):
                self._send(400, {"error": "the body's reply_to must carry the answered delivery's id, a whole number"})
                return
            try:
                row = self.__class__._serve.domain.write_delivery(
                    str(data.get("kind") or "desk.notice"),
                    summary, refs,
                    sender=agent,
                    ask=str(data.get("ask") or ""),
                    addressee=str(data.get("to") or ""),
                    reply_to=reply_to)
            except ValueError as exc:
                self._send(400, {"error": str(exc)})
                return
            except Exception as exc:
                self._send(503, {"error": f"the domain delivery write failed: {exc}"})
                return
            self._send(201, row)
            return
        if self.path == "/deliveries/ack":
            # The acknowledgement on the domain
            # deliveries table (GR #1769): the wake's
            # carrier marks the rows it carried delivered.
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            try:
                data = json.loads(self._body() or b"{}")
                ids = [int(x) for x in data.get("ids", [])]
            except (ValueError, TypeError):
                self._send(400, {"error": "the body must be a JSON object with an ids list"})
                return
            desk = str(data.get("desk") or "").strip() or None
            if desk:
                marked = self.__class__._serve.domain.ack_deliveries(ids, desk=desk)
            else:
                marked = self.__class__._serve.domain.ack_deliveries(ids)
            self._send(200, {"marked": marked})
            return
        if self.path == "/observations":
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            try:
                data = json.loads(self._body() or b"{}")
            except ValueError:
                self._send(400, {"error": "the body must be valid JSON"})
                return
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict) and "observations" in data:
                items = data["observations"]
            elif isinstance(data, dict):
                items = [data]
            else:
                self._send(400, {"error": "the body must be a JSON object or list"})
                return
            try:
                result = self.__class__._serve.domain.write_observations(
                    items, default_desk=self._desk(agent), surface=agent)
            except ValueError as exc:
                self._send(400, {"error": str(exc)})
                return
            except Exception as exc:
                self._send(503, {"error": f"the domain observation write failed: {exc}"})
                return
            self._send(202, result)
            return
        if self.path == "/events":
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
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
            data.setdefault("occurred_at", time.time())
            data.setdefault("provenance", "reported")
            data.setdefault("source_hash", "")
            data["ingress"] = agent
            data["observed_at"] = time.time()
            # Presence is automatic (GR #1323): an
            # event naming a worker but no desk stands
            # under its publisher's own name.
            if data.get("worker") and not data.get("sub_contact"):
                data["sub_contact"] = self._desk(agent)
            # The domain layer's publications
            # (GR #1769): routed to the domain writers
            # by type (see DomainServe) — the answer
            # names the writes performed and any type
            # that stands with no domain home.
            try:
                writes, unmapped = self.__class__._serve.domain.route_event(data)
            except Exception as exc:
                self._send(503, {
                    "error": f"the domain write refused the "
                             f"publication: {exc}"})
                return
            self._send(202, {"writes": writes,
                             "unmapped": unmapped})
            return
        if self.path == "/webhooks/github":
            raw = self._body()
            signature = self.headers.get("X-Hub-Signature-256", "")
            expected = "sha256=" + hmac.new(
                self.__class__._serve.webhook_secret.encode("utf-8"), raw, hashlib.sha256
            ).hexdigest()
            if not hmac.compare_digest(signature, expected):
                # The refusal itself is recorded
                # (GR #1173), in the domain form: a
                # trigger fire, latched per reason. An
                # unverified delivery carries no trusted
                # repo, so the receipt names none.
                self._refusal_receipt(
                    "signature",
                    "a delivery's signature did not verify; "
                    "the delivery was refused and nothing "
                    "it carried was read")
                self._send(401, {"error": "webhook signature does not verify"})
                return
            try:
                payload = json.loads(raw or b"{}")
            except ValueError as exc:
                self._refusal_receipt(
                    "unparseable",
                    "a delivery's payload did not parse; "
                    "the delivery was refused")
                self._send(400, {"error": f"unparseable payload: {exc}"})
                return
            event_name = self.headers.get("X-GitHub-Event", "")
            # The domain layer's intake (GR #1769): the
            # delivery writes through the domain write
            # side and stands on its rows alone — no
            # conversion, no typed tabling, no derived
            # wake. A write the layer refuses is answered
            # as a refusal, and its receipt lands as a
            # trigger fire in the receipts rule's form.
            if event_name == "ping":
                self._send(200, {"ok": True,
                                 "zen": payload.get("zen")})
                return
            try:
                writes = self.__class__._serve.domain.write_webhook(
                    event_name, payload, self.__class__._serve.config)
            except Exception as exc:
                try:
                    self.__class__._serve.domain.write_refusal(
                        "webhook",
                        f"the domain write refused the "
                        f"{event_name} delivery: {exc}")
                except Exception:
                    pass
                self._send(503, {
                    "error": f"the domain write refused the "
                             f"delivery: {exc}"})
                return
            self._send(200, {"writes": writes})
            return
        self._send(404, {"error": "no such route"})
