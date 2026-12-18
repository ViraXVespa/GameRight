"""The direction event's deriver (issue #1082).

One construction for the Author's direction, shared by every
door that records one — the publish command's journal and
endpoint paths, and a deployment's poller carrying its desks'
emit records — so a direction keys and reads identically
however it arrived. The envelope (``envelope.py``) denominates
and enforces the form; this module states the record's own
shapes:

- ``source_key`` — ``principal:directed:{party}:{moment}``:
  the directed party (the desk, or the worker where one is
  named) and the direction's own moment, the receiving desk's
  stated stamp. The same direction recorded twice in the
  same act keys identically and the journal fires it once;
  two directions a moment apart are two events.
- ``summary`` — the journal's record line, where the caller
  states none: "The Author directed {who} at {what}", built
  from the event's own fields — the record's mechanical
  statement of the act, never the summary's substitute. The
  summary a viewer reads is the ``line``: the receiving
  desk's authored words, in the viewer line's discipline.
"""

from __future__ import annotations

from .envelope import DIRECTED_TYPE, make_event


def direction_reference(refs: dict, repo: str = "") -> str:
    """The work's reference in the record's own form: the
    ``issue_ref`` the desks denominate (``GameRight#1082``),
    else the repo's short name with the issue or PR number."""
    issue_ref = str(refs.get("issue_ref") or "")
    if issue_ref:
        return issue_ref
    number = refs.get("pr") or refs.get("issue")
    if number:
        short = str(repo or "").rsplit("/", 1)[-1]
        return f"{short}#{number}" if short else f"#{number}"
    return ""


def direction_event(*, desk: str = "", worker: str = "", refs: dict | None = None,
                    repo: str = "", line: str = "", summary: str = "",
                    now: float, ingress: str = "", source_key: str = ""):
    """Build one direction event. The envelope refuses a
    malformed one in plain words — no directed party, no
    work reference, no authored summary — so every door
    that builds through here inherits the form whole."""
    refs = dict(refs or {})
    party = desk or worker
    if not summary:
        who = worker or desk
        what = direction_reference(refs, repo)
        summary = (f"The Author directed {who} at {what}" if what
                   else f"The Author directed {who}")
    return make_event(
        DIRECTED_TYPE, occurred_at=now, observed_at=now, provenance="reported",
        source_key=source_key or f"principal:directed:{party}:{now:.3f}",
        ingress=ingress, sub_contact=desk, worker=worker, repo=repo,
        refs=refs, summary=summary, line=line,
    )
