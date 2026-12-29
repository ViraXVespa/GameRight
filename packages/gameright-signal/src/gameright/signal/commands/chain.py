from __future__ import annotations
import json
from gameright.core.found import Found
from .common import _emit, _layer_connect, _stamp
from .relay import _relay_connect


def _chain_line(chain) -> str:
    current = chain["current_leg"]
    where = ("clear" if current is None else
             f"current leg {current['position']} "
             f"({current['name']})")
    return (f"{chain['name']} [{chain['state']}] "
            f"{chain['legs_landed']}/{chain['legs_total']} "
            f"legs landed — {where}")


def _leg_line(leg) -> str:
    refs = ", ".join(
        f"{r['kind']} {r['repo']}#{r['number']} "
        f"[{r['standing']}]" for r in leg["refs"])
    return (f"  {leg['position']}. {leg['name']} "
            f"[{leg['state']}] — {leg['subject']}"
            + (f" ({refs})" if refs else ""))


def _joint_line(joint) -> str:
    return (f"  {joint['from_position']} -> "
            f"{joint['to_position']} "
            f"[{joint['kind']}] {joint['carries']}")


def chain_cmd(ctx) -> tuple[str, dict]:
    """The chain record (issue #2575): a chain stood
    in the domain layer as an authored record — its
    legs, their order, their joints — with its state
    derived from the records the legs themselves
    produce. `stand` is the composing act: a stated
    composition (--file, the JSON form the composer
    writes: the chain's name, desk, done condition,
    source ref, its legs with their refs, its joints
    with their kinds) stood idempotently — a chain
    standing in the stated form is left untouched, a
    moved form is updated in place with the history
    twin carrying the prior version, a leg or joint
    the statement no longer carries is removed and
    named. The act returns the derivation's read-back.
    `read` composes one chain whole from the store
    (--name), or every standing chain's summary where
    none is named. No state is written by either act:
    a leg's state derives from its refs' standings in
    the layer, and the chain's from its legs. Until
    the record stood, a chain's composition lived in
    a card's comments and a chat, and every successor
    re-composed it by hand. The DSN comes from --dsn,
    from a deployment that declares the domain layer,
    or from the DSN environment variable; it is never
    printed."""
    action = str(
        getattr(ctx.args, "action", "") or "read").strip()
    if action not in ("stand", "read"):
        return _emit(ctx, Found(
            lines=[f"the chain record's acts are stand | "
                   f"read, and {action!r} is neither"],
            status="FAIL", fields={"ok": False}))
    if action == "stand":
        return _stand(ctx)
    return _read(ctx)


def _stand(ctx) -> tuple[str, dict]:
    path = str(getattr(ctx.args, "file", "") or "").strip()
    if not path:
        return _emit(ctx, Found(
            lines=["a stood chain names its composition: "
                   "--file carries the stated composition "
                   "(the JSON form: name, desk, "
                   "done_condition, source_ref, legs, "
                   "joints)"],
            status="FAIL", fields={"ok": False}))
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        return _emit(ctx, Found(
            lines=[f"the composition at {path} does not "
                   f"read as JSON: {error}"],
            status="FAIL", fields={"ok": False}))
    from .. import domainchains

    try:
        comp = domainchains.composition_from(data)
    except domainchains.ChainRecordError as error:
        return _emit(ctx, Found(
            lines=[str(error)], status="FAIL",
            fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        try:
            manifest = domainchains.stand_chain(db, comp)
        except domainchains.ChainRecordError as error:
            db.rollback()
            return _emit(ctx, Found(
                lines=[str(error)], status="FAIL",
                fields={"ok": False}))
        db.commit()
        standing = manifest["standing"]
        lines = [
            f"the chain stands: {_chain_line(standing)}",
            f"chain act: {manifest['chain_act']}; legs: "
            + ", ".join(
                f"{a['position']} {a['act']}"
                for a in manifest["legs"]),
            "joints: " + ", ".join(
                f"{a['from_position']}->{a['to_position']} "
                f"{a['kind']} {a['act']}"
                for a in manifest["joints"]),
        ]
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True, "manifest": manifest,
                    "standing": standing}))
    finally:
        db.close()


def _read(ctx) -> tuple[str, dict]:
    from .. import domainchains

    name = str(getattr(ctx.args, "name", "") or "").strip()
    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        if not name:
            summaries = domainchains.read_summaries(db)
            lines = [_chain_line(s) for s in summaries] \
                or ["no chain stands in the layer"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "chains": summaries}))
        chain = domainchains.read_chain(db, name)
        if chain is None:
            return _emit(ctx, Found(
                lines=[f"no chain named {name!r} stands "
                       f"in the layer"],
                status="FAIL", fields={"ok": False}))
        lines = [
            _chain_line(chain),
            f"desk: {chain['desk']}; done condition: "
            f"{chain['done_condition']}; stands from: "
            f"{chain['source_ref'] or '—'}; authored "
            f"{_stamp(chain['authored_at'])}",
        ]
        lines.extend(_leg_line(leg) for leg in chain["legs"])
        lines.extend(
            _joint_line(j) for j in chain["joints"])
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True, "chain": chain}))
    finally:
        db.close()
