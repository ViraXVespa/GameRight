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
        if self.path == "/surfaces/declare":
            self._post_surface_declare()
            return
        if self.path == "/surfaces/credential-bundle":
            self._post_surface_credential_bundle()
            return
        if self.path == "/deliveries":
            self._post_delivery_write()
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
            surfaces = self.__class__._serve.surfaces
            relation = surfaces.relation(agent)
            if relation is not None:
                # A helper's ack scope (GR #2795),
                # read by its mode (GR #2845, GR
                # #2846). A pseudo-desk surface's
                # acks travel through its primary:
                # the desk it works for, alone — its
                # own key is not a contact, and no
                # row is taken up at it. A
                # co-orchestrator's scope stands as
                # it stood: its desk's rows and its
                # own key's — the primary's keyed
                # rows are the primary's to take up,
                # never the subject's. An ack naming
                # another desk is refused, and rows
                # of another desk mark nothing,
                # however the ack names them.
                effective = surfaces.relation_desk(agent)
                if desk and desk != effective and desk != agent:
                    self._send(403, {
                        "error": f"the ack names desk {desk}, which is"
                                 f" not the desk {agent} works for"
                                 f" ({effective}) or its own key — a"
                                 " helper's ack reaches only its own"
                                 " desk's traffic"})
                    return
                if relation.get("mode") == "pseudo-desk":
                    marked = self.__class__._serve.domain.ack_deliveries(
                        ids, desk=effective)
                else:
                    primary = relation.get("primary") or ""
                    try:
                        primary_row = surfaces.rows.get(primary)
                    except Exception:
                        primary_row = None
                    pair = (agent, primary) if (
                        primary_row is not None) else (agent,)
                    marked = (
                        self.__class__._serve.domain
                        .ack_deliveries_scoped(
                            ids, desk=effective, addressee=agent,
                            routed_pair=pair))
                self._send(200, {"marked": marked})
                return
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
        if self.path == "/host-samples":
            # A remote host's load sample (GR #3040,
            # leg 5): the sampler on the host carries
            # only its own machine's facts under the
            # standing surface credential, and the
            # serve lands the row in its own
            # transaction, computing the standing
            # workers count beside the database at the
            # landing. A landed sample answers 202; a
            # duplicate or stale one answers 200 with
            # the landing form's own statement, having
            # landed nothing.
            agent = self._agent()
            if agent is None:
                self._send(401, {"error": "a credential verifying the declared surface is required"})
                return
            try:
                data = json.loads(self._body() or b"{}")
            except ValueError:
                self._send(400, {"error": "the body must be valid JSON"})
                return
            if not isinstance(data, dict):
                self._send(400, {"error": "the body must be a JSON object"})
                return
            try:
                result = self.__class__._serve.domain.write_host_sample(data)
            except ValueError as exc:
                self._send(400, {"error": str(exc)})
                return
            except Exception as exc:
                self._send(503, {"error": f"the host sample write failed: {exc}"})
                return
            self._send(202 if result["landed"] else 200, result)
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
            surfaces = self.__class__._serve.surfaces
            if surfaces.relation(agent) is not None:
                # A helper's movements stand on its
                # primary's record alone (GR #2795):
                # the repo the event itself carries —
                # its own repo field, or the head of its
                # refs' issue_ref, in the write side's
                # standing resolution — names the
                # project the movement claims, and an
                # event naming another desk's repository
                # is refused at the gate and lands
                # nothing. An event naming no repo
                # claims nothing and passes as it stands.
                repo = str(data.get("repo") or "")
                if not repo:
                    refs = data.get("refs")
                    ref = (str(refs.get("issue_ref") or "")
                           if isinstance(refs, dict) else "")
                    if "#" in ref:
                        repo = ref.rpartition("#")[0]
                effective = surfaces.relation_desk(agent)
                if repo and repo.split("/")[-1] != effective:
                    self._send(400, {
                        "error": f"the event names {repo}, which is not"
                                 f" the record of the desk {agent} works"
                                 f" for ({effective}) — a helper's"
                                 " movements publish on its primary's"
                                 " record alone, and this publication"
                                 " lands nothing"})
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
            # The publication's stamp (GR #2760): the
            # verified ingress and the event type, on
            # the publication's own record in the
            # serve's access record.
            self.__class__._serve.domain.note_access(
                agent, "publish", str(data.get("type") or ""))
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
