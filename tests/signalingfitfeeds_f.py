from signalingfitfeeds_a import *  # noqa: F401,F403


def derivations_feed():
    """The #1222 derivations, one worker per defect: the
    scaffolding label, the turn-state act, the movement
    lines' subjects, the duplicate started, the split
    lifecycle forms, and the 16:02 witness pair."""
    now = int(time.time())

    def ev(type_, at, **fields):
        base = {
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"deriv:{type_}:{at}:{fields.get('worker', '')}",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
        }
        base.update(fields)
        return base

    events = [
        ev("issue opened", now - 4000,
           repo="ViraXVespa/GameRight", refs={"issue": 1233},
           summary="ViraXVespa/GameRight#1233 Issue opened: "
                   "The triggers are not represented in the main area"),
        # The scaffolding label (#1222): the brief's slot line
        # stands as the worker's recorded label; the work's
        # title stands in the item above.
        ev("worker started", now - 3900, worker="w-scaffold",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233"},
           summary="worker started",
           label="TASK (under 120 chars)",
           line="Building the triggers' place in the main area"),
        # The turn-state (#1222): the newest activity is the
        # runtime's name for a turn that did nothing; the
        # worker's last real act stands under it.
        ev("worker started", now - 3000, worker="w-quietend",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1241"},
           summary="worker started"),
        ev("worker activity", now - 2000, worker="w-quietend",
           sub_contact="GameRight",
           summary="Completed: the real act"),
        ev("worker activity", now - 1000, worker="w-quietend",
           sub_contact="GameRight", summary="nothing_to_do"),
        # The movement lines (#1222): the worker's own newest
        # event is a minute old; its item's newest event —
        # another worker's finish — is two minutes old.
        ev("worker started", now - 3000, worker="w-mover",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242"},
           summary="worker started"),
        ev("worker activity", now - 60, worker="w-mover",
           sub_contact="GameRight", summary="Edited the cure in"),
        ev("worker started", now - 2500, worker="w-other",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242"},
           summary="worker started"),
        ev("worker finished", now - 120, worker="w-other",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242",
                 "terminal_status": "completed"},
           summary="worker finished"),
        # The duplicate started (#1222): the reader's form and
        # the desk's form of one start, an hour and a minute
        # apart in the telling — the clock runs from the
        # first, the second stands as the segment.
        ev("worker started", now - 3600, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1243", "parent": "p-dupe"},
           summary="worker started"),
        ev("worker started", now - 3540, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1243", "parent": ""},
           summary="worker started"),
        # The split forms (#1222): a started carrying no item
        # ref, a finished carrying one — one lifecycle.
        ev("worker started", now - 3000, worker="w-split",
           sub_contact="GameRight", refs={"issue_ref": ""},
           summary="worker started"),
        ev("worker finished", now - 2000, worker="w-split",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1244",
                 "terminal_status": "completed"},
           summary="worker finished"),
        # The 16:02 witness pair: both started forms, then
        # the finish — the worker stands nowhere.
        ev("worker started", now - 2900, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": "p-pair"},
           summary="worker started"),
        ev("worker started", now - 2800, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": ""},
           summary="worker started"),
        ev("worker finished", now - 600, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": "p-pair",
                 "terminal_status": "completed"},
           summary="worker finished"),
    ]
    return {"envelope": "signaling-journal/1",
            "served_at": now, "viewers": 1, "events": events}


_SIGNAL_SRC = ROOT / "packages" / "gameright-signal" / "src"


def _statefold():
    import sys
    if str(_SIGNAL_SRC) not in sys.path:
        sys.path.insert(0, str(_SIGNAL_SRC))
    from gameright.signal import statefold
    return statefold


def _served_corpus(events: list) -> list:
    """The corpus in the form the endpoint serves it: the
    served-event derivation (the viewer's line and its
    source) applied to every event, so the legacy side
    folds what the feed would actually carry — the state
    side derives the same fields inside its own fold."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    return [statefold.served_event(Event.from_dict(e), e["seq"])
            for e in events]
