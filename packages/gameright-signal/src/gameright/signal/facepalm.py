"""The facepalm event's deriver (issue #1377).

One construction for the Author's 🤦, shared by every door
that records one — the publish command's journal and endpoint
paths, and the deployment's reader carrying the runtime's
record of her reactions and messages — so a facepalm keys and
reads identically however it arrived. The envelope
(``envelope.py``) denominates and enforces the form; this
module states the record's own shapes:

- ``source_key`` — ``principal:facepalm:{chat}:{message}``:
  the chat the marker landed in and the message it stands on.
  The identity is the source record's own, not the reading's
  moment: the same marker read twice — by two cycles, or
  after a restart — derives the same key, and the journal
  fires it once. A reaction and a text marker on the same
  message are the same source record read in its two forms
  only where the message is the same record; a reaction's
  message is the message reacted to, a text marker's message
  is her message itself, so the two forms key apart exactly
  when their source records differ.
- ``summary`` — the journal's record line, mechanical, built
  from the event's own fields: "The Author 🤦 in {desk}".
  It is never chat text: the chain carries that she landed
  the marker, and where — never what she said.
- provenance ``observed``: the reader derives the event from
  the runtime's own record of her act; no desk reports it,
  and no judgement stands in the path — a source record in,
  a journal event out.
"""

from __future__ import annotations

from .envelope import FACEPALM_TYPE, make_event


def facepalm_event(*, desk: str = "", chat: str = "", message: str = "",
                   form: str = "", occurred_at: float,
                   observed_at: float | None = None, ingress: str = "",
                   source_record: dict | None = None,
                   source_key: str = ""):
    """Build one facepalm event. The envelope refuses a
    malformed one in plain words — no desk, no chat, no
    message, no standing form — so every door that builds
    through here inherits the form whole."""
    refs = {"chat": chat, "message": message, "form": form}
    return make_event(
        FACEPALM_TYPE, occurred_at=occurred_at,
        observed_at=occurred_at if observed_at is None else observed_at,
        provenance="observed",
        source_key=source_key or f"principal:facepalm:{chat}:{message}",
        source_record=source_record,
        ingress=ingress, sub_contact=desk, refs=refs,
        summary=f"The Author 🤦 in {desk}",
    )
