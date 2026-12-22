"""The claim command's assignment-form acts — retired
(issue #1460's form, GR #1729's retirement).

The acts stood here from issue #1460: on a board whose
claims stood in the assignment field and the journal, a
hand-run claim or release set the assignment and
appended its ``claim.taken`` / ``claim.released`` event
to the journal in the act. GR #1729 retired the form's
machinery on the Author's direction: claiming happens
programmatically when a journal event triggers work on
an issue, managed entirely through the journal's own
store — the worker's start effects the claim in the
journal's derivation, the worker's finish, departure or
death releases it, and no separate claims ledger stands.
A hand act has nothing left to do: the claim it would
take is effected by the dispatch's start emission
before a seat's first command runs, and the act could
never honestly verify a claim it did not take — its
specimens are the claim gate's refusals in the seats'
hands (GR #1636, GR #1710), where the token and door
legs refused work the house had dispatched.

So the dispatcher still routes an assignment-form board
here, and the act declines in plain words and writes
nothing: no assignment is set or cleared, no
event is appended, and no journal token is needed — the
token leg retired with the append it authenticated.
The ledger's assignment-form read stands
(``statusclaims.issue_ledger_assignment``): it judges
the board's assignment fields against the journal's
derived standing claims, which is where a fossil or an
unrecorded assignment is named. The comment form's acts
stand untouched in ``statusclaimact`` /
``statusclaimrelease`` for the boards that carry them.
"""
from __future__ import annotations

from .found import Found
from .statusclaimact import Act


def run_act(
    act: Act,
    watch,
    batch: str,
    note: str,
    release: bool,
) -> Found:
    """The retired assignment-form act: a plain-words
    refusal, the same for claim and release. The claim
    on an assignment-form board is effected by the
    journal event that triggers the work — the
    dispatch's worker start — and read from the
    journal's claim derivation (GR #1729); no hand act
    takes one, releases one, or verifies one."""
    verb = "release" if release else "claim"
    return act.fail(
        "claim-gate-retired",
        f"the {verb} act does not run on "
        f"{act.repo}: claiming on an assignment-form "
        "board is programmatic (GR #1729) — the journal "
        "event that triggers work on an issue effects "
        "its claim in the journal's own derivation, and "
        "the worker's finish, departure or death "
        "releases it. No hand act takes or releases a "
        "claim, and none is needed: the dispatch's start "
        "emission takes the claim before the seat's "
        "first command, and the ledger reads standing "
        "claims from the derivation. Nothing was "
        "written — no assignment set or cleared, no "
        "event appended.",
    )
