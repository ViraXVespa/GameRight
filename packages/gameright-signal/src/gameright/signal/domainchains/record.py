from __future__ import annotations

"""The chain record's composing act (GR #2575): a
stated composition stood in the domain store, in the
assignment record's grain — idempotent, its own
read-back returned, a moved form updated in place
with the history twin carrying the prior version.

The composition is authored data: no upstream record
carries a chain's order, so the act that composes
the chain is its source, and the record it writes is
the chain. What the act writes is the composition
alone — the chain's frame, its legs with their refs,
its joints with their kinds and what they carry. No
state stands in the act's writes: what the chain has
come to is the read layer's derivation over the
legs' own records, and the manifest the act returns
reads that derivation back, so the act's report is
the derived state, not the writes.

The stated form is the chain's whole form: a leg or
joint standing in the store that the statement no
longer carries is removed by the act and named in
the manifest — an amendment that drops a leg drops
it, it does not leave it standing beside the chain
it was amended out of. A ref naming a repository
that does not stand in the layer refuses the act,
naming it: the corpus is the record's ground, and
the act mints no repository row of its own.
"""

import json

from .vocabulary import ChainComposition, ChainRecordError


def _repository_id(db, repo: str) -> int:
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    if row is None:
        raise ChainRecordError(
            f"the composition names {repo}, and no repository row "
            f"stands for it in the domain layer — populate the "
            f"repository first (the corpus is the record's "
            f"ground; the act mints no repository row)")
    return int(row[0])


def _stand_chain_row(db, comp: ChainComposition) -> tuple[int, str]:
    row = db.execute(
        "SELECT id, desk, done_condition, source_ref FROM chains"
        " WHERE name = %s", (comp.name,)).fetchone()
    if row is None:
        chain_id = db.execute(
            "INSERT INTO chains (name, desk, done_condition, source_ref)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (comp.name, comp.desk, comp.done_condition,
             comp.source_ref)).fetchone()[0]
        return int(chain_id), "stood"
    chain_id = int(row[0])
    if (row[1], row[2], row[3]) == (
            comp.desk, comp.done_condition, comp.source_ref):
        return chain_id, "already-standing"
    db.execute(
        "UPDATE chains SET desk = %s, done_condition = %s,"
        " source_ref = %s WHERE id = %s",
        (comp.desk, comp.done_condition, comp.source_ref, chain_id))
    return chain_id, "updated"


def _stand_legs(db, chain_id: int, comp: ChainComposition) -> list:
    acts = []
    standing = {
        int(r[0]): (r[1], r[2], r[3])
        for r in db.execute(
            "SELECT position, name, subject, refs FROM chain_legs"
            " WHERE chain_id = %s", (chain_id,)).fetchall()
    }
    stated = {leg.position: leg for leg in comp.legs}
    for position in sorted(set(standing) - set(stated)):
        db.execute(
            "DELETE FROM chain_legs WHERE chain_id = %s"
            " AND position = %s", (chain_id, position))
        acts.append({"position": position, "act": "removed",
                     "name": standing[position][0]})
    for leg in comp.legs:
        refs = [dict(ref) for ref in leg.refs]
        prior = standing.get(leg.position)
        if prior is None:
            db.execute(
                "INSERT INTO chain_legs"
                " (chain_id, position, name, subject, refs)"
                " VALUES (%s, %s, %s, %s, %s)",
                (chain_id, leg.position, leg.name, leg.subject,
                 json.dumps(refs)))
            acts.append({"position": leg.position, "act": "stood",
                         "name": leg.name})
        elif prior == (leg.name, leg.subject, refs):
            acts.append({"position": leg.position,
                         "act": "already-standing",
                         "name": leg.name})
        else:
            db.execute(
                "UPDATE chain_legs SET name = %s, subject = %s,"
                " refs = %s WHERE chain_id = %s AND position = %s",
                (leg.name, leg.subject, json.dumps(refs),
                 chain_id, leg.position))
            acts.append({"position": leg.position, "act": "updated",
                         "name": leg.name})
    return acts


def _stand_joints(db, chain_id: int, comp: ChainComposition) -> list:
    acts = []
    standing = {}
    for r in db.execute(
            "SELECT id, from_position, to_position, kind, carries"
            " FROM chain_joints WHERE chain_id = %s"
            " ORDER BY id", (chain_id,)).fetchall():
        standing.setdefault(
            (int(r[1]), int(r[2]), r[3], r[4]), []).append(int(r[0]))
    stated = {}
    for joint in comp.joints:
        key = (joint.from_position, joint.to_position,
               joint.kind, joint.carries)
        stated[key] = stated.get(key, 0) + 1
    for key, ids in standing.items():
        keep = min(len(ids), stated.get(key, 0))
        for row_id in ids[keep:]:
            db.execute(
                "DELETE FROM chain_joints WHERE id = %s", (row_id,))
            acts.append({"from_position": key[0],
                         "to_position": key[1], "kind": key[2],
                         "act": "removed"})
        for _ in range(keep):
            acts.append({"from_position": key[0],
                         "to_position": key[1], "kind": key[2],
                         "act": "already-standing"})
    for key, count in stated.items():
        have = len(standing.get(key, ()))
        for _ in range(count - have):
            db.execute(
                "INSERT INTO chain_joints"
                " (chain_id, from_position, to_position, kind, carries)"
                " VALUES (%s, %s, %s, %s, %s)",
                (chain_id, key[0], key[1], key[2], key[3]))
            acts.append({"from_position": key[0],
                         "to_position": key[1], "kind": key[2],
                         "act": "stood"})
    return acts


def stand_chain(db, comp: ChainComposition) -> dict:
    """Stand a stated composition in the domain
    layer, in the caller's transaction: the chain's
    frame, its legs, and its joints, each stood,
    left standing, updated, or removed as the
    statement stands against the store — then the
    derivation read back. Returns the manifest: the
    chain's act, one entry per leg and joint (what
    the act did), and the chain as standing_chains
    reads it after the writes, so the act's report
    is the derivation's own state."""
    from .read import read_chain

    repos = {ref["repo"] for leg in comp.legs for ref in leg.refs}
    for repo in sorted(repos):
        _repository_id(db, repo)
    chain_id, chain_act = _stand_chain_row(db, comp)
    leg_acts = _stand_legs(db, chain_id, comp)
    joint_acts = _stand_joints(db, chain_id, comp)
    return {
        "act": "chain-record",
        "chain_id": chain_id,
        "name": comp.name,
        "chain_act": chain_act,
        "legs": leg_acts,
        "joints": joint_acts,
        "standing": read_chain(db, comp.name),
    }
