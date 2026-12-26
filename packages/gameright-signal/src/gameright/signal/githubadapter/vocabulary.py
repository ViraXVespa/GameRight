from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Protocol
from ..envelope import Event, make_event


#: Labels whose change is a gate movement (§3.1: gate-label
#: changes). The §4.0 face-state vocabulary: a wait appearing or
#: discharging on an issue's face is what the gates adapter and the
#: router read as gate movement from this source.
GATE_LABELS = frozenset(
    {"blocked", "needs-design-decision", "awaiting-verdict", "waiting-external"}
)


CLAIM_LABEL = "claimed"


#: How each board carries its claims (§4.0's recorded adoption
#: gap): "label" boards derive claims from the ``claimed`` label's
#: transitions; "comment" boards derive them from claim comments.
CLAIM_VIA_LABEL = "label"


CLAIM_VIA_COMMENT = "comment"


#: "assignment" boards (issue #1460) carry their claims in
#: the issue's assignment field, with the holder's identity
#: in the journal's claim events — events the claim act
#: itself appends. This adapter derives nothing for such a
#: board: neither the comment derivation nor the label
#: derivation fires, so an observed claim is never
#: double-fired beside the act's own reported event.
CLAIM_VIA_ASSIGNMENT = "assignment"


EVENT_TYPES = (
    "issue.opened",
    "issue.closed",
    "issue.reopened",
    "claim.taken",
    "claim.released",
    "pr.opened",
    "pr.updated",
    "pr.closed",
    "pr.merged",
    "pr.conflicted",
    "ci.red",
    "ci.green",
    "ci.wake",
    "gate.changed",
    "comment.created",
    "principal.commented",
)


def parse_ts(value: str | None) -> float:
    """A GitHub ISO-8601 timestamp as epoch seconds (0.0 if absent)."""
    if not value:
        return 0.0
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def iso_ts(epoch: float) -> str:
    """An epoch timestamp in GitHub's ISO-8601 form — the stamp the
    source_keys carry. The poll path renders record timestamps
    through this so its keys are byte-identical to the webhook
    path's, which carries GitHub's own strings."""
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class AdapterConfig:
    """What the adapter watches. Repos are "owner/name" strings."""

    repos: tuple[str, ...] = ()
    #: The deployment's principal, by login: a comment from this
    #: author is a movement event of its own type (§5 #19). The
    #: deployment declares who its principal is; the shipped
    #: default declares nobody, and an undeclared principal emits
    #: no ``principal.commented`` events.
    principal_login: str = ""
    gate_labels: frozenset = GATE_LABELS
    #: repo -> CLAIM_VIA_LABEL | CLAIM_VIA_COMMENT |
    #: CLAIM_VIA_ASSIGNMENT; a repo absent from the map is read
    #: by comment, the §4.0 default for boards that never
    #: received the label. An assignment board derives no
    #: claim events here (see CLAIM_VIA_ASSIGNMENT).
    claim_boards: dict = field(default_factory=dict)

    def claim_via(self, repo: str) -> str:
        return self.claim_boards.get(repo, CLAIM_VIA_COMMENT)


class Sink(Protocol):
    """The single emit seam: the journal binds by passing its
    append; tests pass a list's append. An adapter never knows
    what holds the events it emits."""

    def __call__(self, event: Event) -> None: ...
