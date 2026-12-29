from __future__ import annotations

"""The opening act's judgment and text (issue #2534,
leg 1): the body composition every opening carries,
and the bot-form board's claim ledger read. Pure —
the performance and its board seams stand in
:mod:`.openact` and :mod:`.openboard`.

The body form: ``Closes #N`` beside the standalone
``Refs #N`` line, the pair stood at the head of the
opener's own prose (DepthDriver's prescribed pair,
read at its contributor protocol's face; on a
GameRight board the closing phrase is the deliberate
close the pr-verify body scan already flags for a
reader's judgment — here it is the intent, stated by
construction). The pair's own lines for the issue
are lifted out of the opener's prose wherever they
stood: the pair stands exactly once, at the head,
and the act does not open a PR whose body it cannot
put in the form.

The bot-form ledger read mirrors the board's own
bot (DepthDriver's ``tools/claims.py``, read at its
face): the standing hold is the latest binding act
over the issue's comments — a comment whose first
non-empty line opens ``/claim`` or ``/release`` —
judged with the sweep's marks: a marked lapse ends
the hold it names, a legacy release marker ends the
hold that stood before it, and the board's own bot
comments are never acts. A claim act counts as the
hold only while the board's claim label stands (the
bot applies the label in the same act it answers the
comment, so the label is the act's cache and the
comment its substance); with no claim act standing
under the label, a hand assignment holds, with no
expiry. The label's name is the board's own settings'
(the ``label:`` line of its claims settings), read by
the caller and handed in.
"""
import re

_COMMAND = re.compile(r"^/(claim|release|checkin)\b", re.I)
_SWEEP_MARKER = re.compile(
    r"<!--\s*dd-claims-sweep:(\w+)((?:\s+\w+=\S+)*)\s*-->")
_LEGACY_RELEASE = re.compile(r"<!--\s*dd-claims:release\b")
_PAIR_LINE = re.compile(r"^(?:Closes|Refs)\s+#(\d+)\s*$")


def compose_body(issue: int, body: str) -> str:
    """The PR body the act opens with: the closing
    pair stood at the head of the opener's prose. The
    pair's own lines for this issue are lifted out of
    the supplied prose wherever the opener put them —
    the pair stands exactly once, at the head — and
    lines naming other cards stand as written."""
    number = int(issue)
    kept = []
    for line in (body or "").splitlines():
        match = _PAIR_LINE.match(line.strip())
        if match and int(match.group(1)) == number:
            continue
        kept.append(line)
    prose = "\n".join(kept).strip()
    pair = f"Closes #{number}\nRefs #{number}"
    if prose:
        return f"{pair}\n\n{prose}\n"
    return pair + "\n"


def claim_comment(agent: str, title: str, date: str) -> str:
    """The bot-form board's canonical claim comment
    (its contributor protocol's form): the command
    line, then the Agent / Address / Date lines — the
    Address line is the key the claim derivation
    reads, so a claim without one does not register."""
    return "\n".join([
        "/claim",
        f"Agent: {agent}",
        f"Address: {title}",
        f"Date: {date}",
        "",
        "Claimed through `gameright watch open` "
        "(GR #2534), the opening act for the pull "
        "request this claim carries.",
    ]) + "\n"


def _command_of(body: str) -> str | None:
    """``/claim``, ``/release`` or ``/checkin`` as the
    first non-empty line of a comment."""
    for line in (body or "").splitlines():
        line = line.strip()
        if line:
            match = _COMMAND.match(line)
            return match.group(1).lower() if match else None
    return None


def _is_bot(user) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or \
        str(user.get("login", "")).endswith("[bot]")


def latest_act(comments, maintainer_associations=()):
    """The latest binding act in a comment stream, in
    the board bot's own form: (kind, holder, comment)
    with kind "claim" or "release", or (None, None,
    None) when no act stands. A claim becomes the
    standing candidate only when no other candidate
    stands undisplaced; a release ends the hold only
    when its author is the holder or carries a
    maintainer association; a marked lapse ends the
    hold it names."""
    act = (None, None, None)
    candidate = None
    for comment in comments or []:
        body = comment.get("body") or ""
        mark = _SWEEP_MARKER.search(body)
        if mark:
            if mark.group(1) == "lapsed":
                fields = dict(
                    pair.split("=", 1)
                    for pair in mark.group(2).split())
                act = ("release",
                       fields.get("holder")
                       or (candidate[0] if candidate else None),
                       comment)
                candidate = None
            continue
        if candidate is not None and _LEGACY_RELEASE.search(body):
            act = ("release", candidate[0], comment)
            candidate = None
            continue
        if _is_bot(comment.get("user")):
            continue
        command = _command_of(body)
        login = (comment.get("user") or {}).get("login")
        if command == "claim":
            if candidate is None:
                candidate = (login, comment)
                act = ("claim", login, comment)
        elif command == "release":
            if candidate and (
                    login == candidate[0]
                    or comment.get("author_association")
                    in maintainer_associations):
                act = ("release", candidate[0], comment)
                candidate = None
    return act


def bot_hold(issue: dict, comments, label: str = "claimed",
             maintainer_associations=()):
    """(holder login, via) for a bot-form board's
    issue, in the board bot's own read: a claim act
    standing under the claim label holds (via
    "claim"); else the first assignee holds (via
    "assignment"); else nobody holds (None, "")."""
    kind, holder, _comment = latest_act(
        comments, maintainer_associations)
    labels = issue.get("labels") or []
    names = [str(item.get("name") or "") if isinstance(item, dict)
             else str(item) for item in labels]
    if kind == "claim" and label in names:
        return holder, "claim"
    assignees = issue.get("assignees") or []
    if assignees:
        first = assignees[0]
        login = first.get("login") if isinstance(first, dict) \
            else str(first)
        return login, "assignment"
    return None, ""
