from __future__ import annotations
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from .targets import INGRESS, MergeFire, fire_key


@dataclass
class RegenOutcome:
    """One fire's outcome, before it is journaled: its
    kind (one of OUTCOME_TYPES), the reading in words, and
    the facts its event carries."""

    kind: str
    detail: str
    branch: str = ""
    merge_sha: str = ""
    render_sha: str = ""
    positioned: str = ""
    surfaces: tuple = ()
    files: tuple = ()


def outcome_event(fire: MergeFire, outcome: RegenOutcome,
                  now: float) -> Event:
    """A fire's outcome, in the envelope: derived from the
    journal's merge event and the live record, keyed by
    the fire, carrying the facts the outcome judged —
    branch, merge commit, where the tree was positioned,
    the render commit where one stands, and the reading
    in plain words."""
    record = {
        "repo": fire.repo, "pr": fire.pr,
        "branch": outcome.branch, "merge": outcome.merge_sha,
        "positioned": outcome.positioned,
        "render": outcome.render_sha,
        "surfaces": list(outcome.surfaces),
        "files": list(outcome.files),
        "detail": outcome.detail,
    }
    return make_event(
        outcome.kind,
        occurred_at=now, observed_at=now, provenance="derived",
        source_key=fire_key(fire.repo, fire.pr),
        source_record=record,
        ingress=INGRESS, repo=fire.repo,
        refs={"pr": fire.pr, "branch": outcome.branch,
              "merge": outcome.merge_sha,
              "render": outcome.render_sha},
        summary=(f"{fire.repo}#{fire.pr} merge regeneration: "
                 f"{outcome.detail}"),
    )
