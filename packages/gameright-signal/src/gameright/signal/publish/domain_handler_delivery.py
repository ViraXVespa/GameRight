from __future__ import annotations
import json


class DomainHandlerDelivery:
    """The delivery write's route (GR #2759), composed
    into the domain handler beside the write routes:
    POST /deliveries stands one delivery row through
    the serve's signed write route."""

    def _post_delivery_write(self) -> None:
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
