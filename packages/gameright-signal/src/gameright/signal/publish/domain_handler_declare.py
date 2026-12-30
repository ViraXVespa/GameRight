from __future__ import annotations
import json

from gameright.core.surfacecredential import SURFACE_HEADER, VERIFIER_HEADER


class DomainHandlerDeclare:
    """The self-declaration route (GR #2795), composed
    into the domain handler beside the delivery write:
    POST /surfaces/declare stands a fresh instance's
    registry row and its desk-for relation, on the
    surface's own declaration, under the presentation
    that is its first verified presentation."""

    def _post_surface_declare(self) -> None:
        # The declaration's presentation stands in the
        # headers, in the standing signed form: the
        # surface header names the key the surface
        # declares for itself, the bearer token is its
        # credential, and the verifier header stands
        # on the device leg. No row stands for the key
        # yet — the registry's verify cannot read it —
        # so the declaration act proves the presentation
        # standalone first, inside the registry, and
        # enrols over the row the declaration writes.
        surface = self.headers.get(SURFACE_HEADER, "").strip()
        header = self.headers.get("Authorization", "")
        token = (header[len("Bearer "):].strip()
                 if header.startswith("Bearer ") else "")
        verifier = self.headers.get(VERIFIER_HEADER, "").strip()
        if not surface or not token:
            self._send(401, {"error": "a declaration is made under its"
                                      " presentation — the surface header"
                                      " naming its key and the bearer"
                                      " token of its credential"})
            return
        try:
            data = json.loads(self._body() or b"{}")
        except ValueError:
            self._send(400, {"error": "the body must be a JSON object"})
            return
        if not isinstance(data, dict):
            self._send(400, {"error": "the body must be a JSON object"})
            return
        type_name = str(data.get("type") or "").strip()
        mode = str(data.get("mode") or "").strip()
        primary = str(data.get("primary") or "").strip()
        display_name = str(data.get("display_name") or "").strip()
        missing = [name for name, value in (
            ("type", type_name), ("mode", mode), ("primary", primary))
            if not value]
        if missing:
            self._send(400, {
                "error": "the declaration names its " +
                         ", ".join(missing) +
                         " — the type it stands as, the mode it works"
                         " in, and the primary it works for"})
            return
        try:
            row = self.__class__._serve.surfaces.declare(
                surface, type_name=type_name, display_name=display_name,
                mode=mode, primary=primary, token=token,
                verifier=verifier)
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
            return
        except Exception as exc:
            self._send(503, {"error": f"the declaration failed: {exc}"})
            return
        relation = self.__class__._serve.surfaces.relation(surface)
        self._send(201, {
            "key": row["key"], "type": row.get("type"),
            "desk": row["desk"], "display_name": row.get("display_name", ""),
            "enrolled": bool(row.get("enrolled")),
            "relation": relation,
        })
        return
