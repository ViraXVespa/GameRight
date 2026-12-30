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
        # body names nothing — the one body term that
        # moves the sender is the persona form below,
        # and it moves it only through the registry's
        # verified host relation. The row stands through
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
        # The persona sender (GR #2759, defect 2): a
        # presentation verified as a host surface may
        # name a persona that surface hosts as the
        # delivery's sender. The name is verified
        # against the registry's own record — the
        # named row must stand in the persona shape
        # with its host standing as the presenting
        # surface's key — never taken as the body's
        # say-so: a name that fails that relation
        # refuses here, in plain words, and no row
        # stands. No persona named, the sender stands
        # as the presentation's own key, as it has.
        sender = agent
        persona = data.get("persona")
        if persona is not None:
            if not isinstance(persona, str) or not persona.strip():
                self._send(400, {"error": "the body's persona must name a persona key the presenting surface hosts"})
                return
            persona = persona.strip()
            try:
                named = self.__class__._serve.surfaces.rows.get(persona)
            except Exception:
                named = None
            if (named is None or named.get("shape") != "persona"
                    or named.get("host") != agent):
                self._send(400, {"error": f"the persona {persona!r} does not stand hosted by the presenting surface {agent!r}: a delivery's persona sender is a persona row whose host is the surface the presentation verified, and this name stands in no such relation — the write refuses whole and no row stands"})
                return
            sender = persona
        if persona is None:
            # A pseudo-desk instance's traffic
            # leaves from its primary (GR #2845):
            # the instance addresses nothing
            # directly, and a delivery it sends
            # stands as the primary's where the
            # primary stands as a surfaces key —
            # the sender resolution the write then
            # proves as it proves any sender.
            # Where the primary names a desk there
            # is no primary surface to leave from,
            # and the sender stands as the
            # instance's own key; its traffic
            # still lands on, and is answered
            # through, the desk's contact, by the
            # write's address resolution. A persona
            # sender stands as the persona form
            # stands, above.
            surfaces = self.__class__._serve.surfaces
            relation = surfaces.relation(agent)
            if relation is not None and relation.get(
                    "mode") == "pseudo-desk":
                primary = relation.get("primary") or ""
                try:
                    named = surfaces.rows.get(primary)
                except Exception:
                    named = None
                if named is not None:
                    sender = primary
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
                sender=sender,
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
