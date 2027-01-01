from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class SurfaceNotice:
    """A journal event made ingestible to a surface: the
    uniform NOTIFY form the realization drivers produce and
    the Realizer (GR #1725) answers. ``target`` names the
    surface-side address the notice is for, where the
    driver's surface has one (a session, a workspace); the
    event's own refs ride whole. ``fields`` carries the
    event's accompanying fields whole (see
    ``accompanying_fields``): what accompanied the journal
    entry reaches the surface's processes beside the notice,
    never dropped at the realization door — the app fills
    what a driver leaves unset, so the carriage is a
    property of the machinery, not of each driver's care."""

    surface: str
    kind: str
    event_type: str
    summary: str
    refs: dict = field(default_factory=dict)
    target: str = ""
    fields: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "surface": self.surface, "kind": self.kind,
            "event_type": self.event_type, "summary": self.summary,
            "refs": self.refs, "target": self.target,
            "fields": self.fields,
        }


#: The envelope's accompanying fields (GR #1725): the named
#: optional fields an event may carry beside its identity
#: and its refs — the authored viewer line, the worker's
#: work label, its GUIP phase, its door.
ACCOMPANYING_FIELDS = ("line", "label", "phase", "door",
                       "assignment_steps", "assignment_routing")


def accompanying_fields(event) -> dict:
    """What accompanied a journal entry, in the form the
    notice carries it: each accompanying field the event
    carries, and the entry's flags value — the flags enum a
    processing check writes to accompany a text entry (the
    Author's direction on GR #1730: a flags value written to
    the journal accompanying the entry, wired to flourish
    effects in the signal page when a received-message
    NOTIFY triggers for viewers) — lifted out of refs to the
    fields' own name, where one rides. Refs ride whole on
    the notice beside the fields; the lift names the one
    value display-side wiring reads by name, so it stands in
    one named place on every notice, whatever driver shaped
    it, and the page-side wiring has something whole to
    consume."""
    fields = {}
    for name in ACCOMPANYING_FIELDS:
        value = getattr(event, name, "")
        if value:
            fields[name] = value
    flags = event.refs.get("flags")
    if flags:
        fields["flags"] = flags
    return fields
