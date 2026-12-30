"""The enrolment derivation (GR #2851): a surface's
enrolment standing derived into the layer as
``surface_enrolments`` rows — append-only, one row per
moment, each stating the moment its primary record
carries and the source it derives from — in the
Surface Monitor's derivation form, beside
``domainmonitor``'s sink.

Two legs, matching the two places the enrolment's
moments stand as primary records:

- **The registry leg** is stamped by the registry's
  own acts (``surfaceauth``'s rows: a first verified
  presentation's enrolment, a claims enrolment, a
  persona's enrolment at its host's presentation, a
  revocation), in the act's own statement, at the
  stamp's own moment. What stands in this module is
  the baseline: the derivation's pass over the
  registry's standing rows, carrying each surface's
  standing enrolment or revocation moment into the
  record where no derived row stands for it yet — the
  pass that makes the record whole for the surfaces
  enrolled before the stamps landed, and a no-op
  re-run thereafter, by the source keys.
- **The store leg** reads a surface store's
  standings on the host where the store stands: the
  credential record's write moment (the last
  issuance — each issuance overwrites the record
  whole) and the standing token's expiry. The reader
  takes those two standings and nothing else out of
  the record: no token value is returned, carried, or
  written anywhere by this module. From them: a write
  moment not yet derived lands as ``renewed`` at the
  write moment; a standing expiry the derivation's
  moment has passed — the record uncured, since a
  curing write would have replaced the record whole —
  lands as ``expired`` at the expiry.

A moment no primary record carries derives nothing:
the expiry and re-enrolment of 2026-12-28/29 stood in
no record a derivation can read (the store that
carried their traces overwritten, the layer's row
unmoved), and that silence stands filed as GR #2853.
The derivation states what its sources state, and its
silences are the sources' own.

The derivation's standing caller is the deployment's
Monitor cycle, on each host where a store stands —
the cycle hands this module the surface's key and its
store's configuration path, through the domain sink's
enrolment pass (``domainmonitor``'s, GR #2883: the
pass the Monitor runners' cycles close with, the
registry baseline first and the host's standing
stores behind it, as ``derive_cycle`` below states
it); surfaces whose stores stand on no host the cycle
runs on (a cloud surface's tokens are minted per
request, and no store stands) derive their registry
leg alone, and the activity read states their store
leg unobserved, in GR #2753's form."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def read_store_standing(config_path) -> tuple[datetime, datetime | None] | None:
    """A surface store's standings, read for the
    derivation: the credential record's write moment
    and the standing token's expiry moment — or None
    where no credential record stands. Only the two
    moments leave this function; the record's token
    values are never returned, carried, or written."""
    from gameright.core import surfacecredential as cred

    path = cred.credential_path(Path(config_path))
    if not path.exists():
        return None
    written = datetime.fromtimestamp(
        path.stat().st_mtime, timezone.utc)
    record = json.loads(path.read_text(encoding="utf-8"))
    expires = record.get("expires_at")
    expires_at = (
        datetime.fromtimestamp(expires, timezone.utc)
        if expires else None)
    return written, expires_at


def _land(db, surface: str, standing: str, at: datetime,
          source: str, source_key: str) -> bool:
    cursor = db.execute(
        "INSERT INTO surface_enrolments"
        " (surface, standing, at, source, source_key)"
        " VALUES (%s, %s, %s, %s, %s)"
        " ON CONFLICT (source_key) DO NOTHING",
        (surface, standing, at, source, source_key))
    return cursor.rowcount > 0


def derive_registry_baseline(db) -> list[str]:
    """The registry leg's baseline pass: each
    surface's standing enrolment or revocation moment
    carried into the record where no derived row
    stands for it yet. Returns the writes performed."""
    writes: list[str] = []
    rows = db.execute(
        "SELECT key, enrolled_at, revoked_at FROM surfaces"
        " ORDER BY key").fetchall()
    for key, enrolled_at, revoked_at in rows:
        if enrolled_at is not None and _land(
                db, key, "enrolled", enrolled_at, "registry",
                f"registry:{key}:enrolled:{enrolled_at.isoformat()}"):
            writes.append("enrolment.enrolled")
        if revoked_at is not None and _land(
                db, key, "revoked", revoked_at, "registry",
                f"registry:{key}:revoked:{revoked_at.isoformat()}"):
            writes.append("enrolment.revoked")
    db.commit()
    return writes


def derive_store(db, surface: str,
                 standing: tuple[datetime, datetime | None],
                 *, now: datetime) -> list[str]:
    """The store leg for one surface, from its
    store's standings (``read_store_standing``'s
    answer) and the derivation's moment: a write
    moment not yet derived lands as ``renewed`` at
    the write moment; a standing expiry now passed
    lands as ``expired`` at the expiry — the record
    uncured, since a curing write replaces the record
    whole and would stand as a later write with its
    own later expiry. Returns the writes performed."""
    written, expires_at = standing
    writes: list[str] = []
    if _land(db, surface, "renewed", written, "surface-store",
             f"surface-store:{surface}:renewed:{written.isoformat()}"):
        writes.append("enrolment.renewed")
    if expires_at is not None and expires_at <= now and _land(
            db, surface, "expired", expires_at, "surface-store",
            f"surface-store:{surface}:expired:{expires_at.isoformat()}"):
        writes.append("enrolment.expired")
    db.commit()
    return writes


def derive_cycle(db, stores, *, now: datetime) -> list[str]:
    """The Monitor cycle's enrolment pass (GR #2883):
    the registry baseline, then the store leg for each
    of the host's standing stores — ``stores`` the
    (surface key, configuration path) pairs the cycle
    hands in, in the order it names them. A store whose
    credential record does not stand derives nothing
    (``read_store_standing``'s None — the surface's
    store stands on another host, or nowhere). Each leg
    commits its own writes, as the legs do, so a failure
    in one store's leg reaches the caller with the legs
    before it standing landed and the failure stated,
    never swallowed. Returns the writes performed, the
    baseline's first."""
    writes = derive_registry_baseline(db)
    for surface, config_path in stores:
        standing = read_store_standing(config_path)
        if standing is None:
            continue
        writes.extend(
            derive_store(db, surface, standing, now=now))
    return writes
