from __future__ import annotations

"""The lane report's read (GR #2861): one parent
card's emergency lane composed whole from the
store, in the read the desk takes.

The composition is the read layer's derivation
(``standing_lane_cards``): one row per lane card
carrying the card's standing, its standing
worker's name and last movement, and its carrying
pull request's identity as the layer links it.
This module reads those rows for the named
parent and composes each distinct carrying PR's
check standing with the layer's own verdict
composition (``pr_verdict`` — the cluster rule
pr-verify judges by), once per distinct PR, so a
batch's three cards sharing one PR carry the one
composition. It derives nothing itself beyond
that composition: the read a desk takes and the
report main's job delivers cannot disagree about
a lane, because both are this read.

A card whose row carries no worker or no PR
keeps the absence in its members (``worker_name``
and ``pr_number`` stand None): the absence is
the layer's statement, and the rendering names
it rather than filling it.
"""

_COLUMNS = (
    "repo_owner, repo_name, number, title, state,"
    " worker_name, last_movement,"
    " pr_repo_owner, pr_repo_name, pr_number, pr_state"
)


def _row(row) -> dict:
    return {
        "repo_owner": row[0],
        "repo_name": row[1],
        "number": row[2],
        "title": row[3],
        "state": row[4],
        "worker_name": row[5],
        "last_movement": row[6],
        "pr_repo_owner": row[7],
        "pr_repo_name": row[8],
        "pr_number": row[9],
        "pr_state": row[10],
        "verdict": None,
    }


def read_lane(db, owner: str, name: str, number: int) -> dict:
    """The named parent card's emergency lane,
    whole from the store: the parent's identity as
    the layer carries it (its own row's repo and
    number — a parent the layer holds no row for
    answers with no parent and no cards, and the
    rendering states that), the lane's rows in
    card order, each carrying PR's composed check
    standing under ``verdict`` (None where no PR
    stands linked), and the layer's own clock, so
    a reader's clock never enters the figure."""
    from .reads import _dict_rows

    parents = _dict_rows(
        db,
        """
        SELECT r.owner AS repo_owner, r.name AS repo_name,
               i.number
        FROM issues i
        JOIN repositories r ON r.id = i.repository_id
        WHERE r.owner = %s AND r.name = %s AND i.number = %s
        """,
        (owner, name, number),
    )
    now = db.execute("SELECT now()").fetchone()[0]
    if not parents:
        return {"parent": None, "cards": [], "now": now}
    cards = [
        _row(row)
        for row in db.execute(
            f"SELECT {_COLUMNS}"
            " FROM standing_lane_cards"
            " WHERE parent_repo_owner = %s"
            " AND parent_repo_name = %s"
            " AND parent_number = %s"
            " ORDER BY number",
            (owner, name, number)).fetchall()
    ]
    from .verdict import pr_verdict

    verdicts: dict[tuple, dict] = {}
    for card in cards:
        if card["pr_number"] is None:
            continue
        key = (card["pr_repo_owner"], card["pr_repo_name"],
               card["pr_number"])
        if key not in verdicts:
            verdicts[key] = pr_verdict(db, *key)
        card["verdict"] = verdicts[key]
    parent = {
        "repo_owner": parents[0]["repo_owner"],
        "repo_name": parents[0]["repo_name"],
        "number": parents[0]["number"],
    }
    return {"parent": parent, "cards": cards, "now": now}
