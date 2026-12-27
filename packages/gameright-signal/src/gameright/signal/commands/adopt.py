from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def adopt_schema_cmd(ctx) -> tuple[str, dict]:
    """The schema adoption act (issue #2048): the
    adoption course as one command — the landed
    schema applied to the domain layer's database,
    the read layer stood over it (or refused, in its
    own plain words), and the schema's standing
    record read back as the act's evidence. This is
    the step the deployment update fires on a
    code-changed cycle, between the install and the
    restart, in the course's order; run by hand it is
    the course's rehearsal form and the named
    failure's cure. The DSN comes from --dsn, from a
    deployment that declares the domain layer, or
    from the DSN environment variable; it is never
    printed."""
    from .. import domainschema
    from ..domaininit import DomainInitError, apply_read_layer_or_refuse

    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        domainschema.apply_schema(db)
        try:
            apply_read_layer_or_refuse(db)
        except DomainInitError as refused:
            return _emit(ctx, Found(
                lines=[str(refused)],
                status="FAIL", fields={"ok": False}))
        row = db.execute(
            "SELECT statements_hash, statements, applied_at"
            " FROM schema_standings WHERE id = 1"
        ).fetchone()
        expected = domainschema.schema_fingerprint()
        if row is None or row[0] != expected or row[1] != len(
            domainschema.SCHEMA_STATEMENTS
        ):
            return _emit(ctx, Found(
                lines=["the adoption's read-back disagrees: the "
                       "schema's standing record does not carry "
                       "this build's fingerprint — the schema "
                       "does not stand as this code states it"],
                status="FAIL", fields={"ok": False}))
        return _emit(ctx, Found(
            lines=[f"the schema stands adopted: form "
                   f"{expected[:12]}, {row[1]} statements, "
                   f"adopted {row[2]} — the standing record "
                   f"agrees with the deployed code"],
            status="PASS",
            fields={"ok": True, "fingerprint": expected,
                    "statements": row[1],
                    "applied_at": str(row[2])}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the adoption failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
