from __future__ import annotations

"""The chain record's stated form (GR #2575): the
composition as the composer states it — its frame,
its legs, its joints — read from the JSON statement
and judged whole before any write stands.

The dataclasses here are the statement's shape, not
the store's: the act (record.py) stands them in the
tables, and the read layer derives the chain's state
from the legs' own records. Nothing in this module
touches a database.
"""

from dataclasses import dataclass


#: The joint kinds the design states (GR #2575): the
#: closed set the chain_joints check carries, stated
#: here once so a stated composition is judged before
#: it is written.
JOINT_KINDS: tuple[str, ...] = (
    "sequence", "succession", "run-out", "absorption",
    "waits-on", "feeds", "proof",
)

_REF_KINDS: tuple[str, ...] = ("issue", "pull_request")


class ChainRecordError(Exception):
    """The composition cannot stand as stated: a ref
    names a repository that does not stand in the
    domain layer, or the statement is not the form.
    The corpus is the record's ground — populate the
    repository first; the act mints no repository
    row of its own."""


@dataclass(frozen=True)
class ChainLeg:
    """One leg of a stated composition: its place in
    the stated order, its stated name, what it is in
    one line, and its refs — each a dict of
    {kind, repo, number}, the leg's own records."""

    position: int
    name: str
    subject: str = ""
    refs: tuple = ()


@dataclass(frozen=True)
class ChainJoint:
    """One joint of a stated composition: the two
    legs it stands between, by position, its kind
    from the closed set, and what it carries."""

    from_position: int
    to_position: int
    kind: str
    carries: str = ""


@dataclass(frozen=True)
class ChainComposition:
    """A chain stated whole: its frame (name, the
    authoring desk, the done condition in the
    composer's words, the record it stands from),
    its legs, and its joints."""

    name: str
    desk: str
    done_condition: str
    source_ref: str = ""
    legs: tuple = ()
    joints: tuple = ()


def composition_from(data) -> ChainComposition:
    """A stated composition (the JSON form the
    composer writes) read as the form's dataclasses,
    judged whole before any write: the frame's
    fields stand, positions are unique, every joint
    names two standing positions and a kind in the
    closed set, and every ref is the form — a kind
    the derivation reads, a repository as
    owner/name, a number. A statement that is not
    the form refuses here, naming the leg or joint
    that breaks it."""
    if not isinstance(data, dict):
        raise ChainRecordError(
            "the composition is a JSON object carrying "
            "name, desk, done_condition, legs, joints")
    name = str(data.get("name") or "").strip()
    desk = str(data.get("desk") or "").strip()
    done = str(data.get("done_condition") or "").strip()
    if not name or not desk or not done:
        raise ChainRecordError(
            "the composition names its chain, its "
            "authoring desk, and its done condition — "
            f"one stands empty (name={name!r}, "
            f"desk={desk!r})")
    legs = []
    seen = set()
    for raw in data.get("legs") or ():
        position = raw.get("position")
        leg_name = str(raw.get("name") or "").strip()
        if not isinstance(position, int) or not leg_name:
            raise ChainRecordError(
                f"a leg states its position and its "
                f"name; this one states {raw!r}")
        if position in seen:
            raise ChainRecordError(
                f"position {position} stands twice in "
                f"the composition for {name!r}")
        seen.add(position)
        refs = []
        for ref in raw.get("refs") or ():
            kind = str(ref.get("kind") or "")
            repo = str(ref.get("repo") or "")
            number = ref.get("number")
            owner, _, repo_name = repo.partition("/")
            if kind not in _REF_KINDS or not owner \
                    or not repo_name \
                    or not isinstance(number, int):
                raise ChainRecordError(
                    f"leg {leg_name!r} carries a ref "
                    f"that is not the form — a kind in "
                    f"{_REF_KINDS}, a repo as owner/name, "
                    f"a number: {ref!r}")
            refs.append({"kind": kind, "repo": repo,
                         "number": number})
        legs.append(ChainLeg(
            position=position, name=leg_name,
            subject=str(raw.get("subject") or ""),
            refs=tuple(refs)))
    joints = []
    for raw in data.get("joints") or ():
        kind = str(raw.get("kind") or "")
        start = raw.get("from_position")
        end = raw.get("to_position")
        if kind not in JOINT_KINDS:
            raise ChainRecordError(
                f"a joint's kind is one of "
                f"{JOINT_KINDS}; this one states "
                f"{kind!r}")
        if start not in seen or end not in seen \
                or start == end:
            raise ChainRecordError(
                f"a joint stands between two legs of "
                f"the chain; this one states "
                f"{start!r} -> {end!r} over positions "
                f"{sorted(seen)}")
        joints.append(ChainJoint(
            from_position=start, to_position=end,
            kind=kind,
            carries=str(raw.get("carries") or "")))
    return ChainComposition(
        name=name, desk=desk, done_condition=done,
        source_ref=str(data.get("source_ref") or ""),
        legs=tuple(sorted(legs, key=lambda leg: leg.position)),
        joints=tuple(joints))
