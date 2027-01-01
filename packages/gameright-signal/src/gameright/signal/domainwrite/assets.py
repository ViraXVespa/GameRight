from __future__ import annotations

"""The identity assets' write act (GR #3074): one
asset appended to the record, in the caller's
transaction.

The record is append-only — a refresh is a new row,
never an edit — and the provenance pair stands or
falls together on the row: the source the caller
states it fetched the asset from, and the bytes'
digest, which this act computes from the bytes
themselves and never takes on the caller's word,
so the presentation read can verify what it serves
against what was gathered. The subject is a
registry key: the surfaces registry's own foreign
key refuses a subject that stands nowhere in the
keyspace, and this act mints no registry row of its
own. No timed refresher stands over the record —
a refresh appends through an act like this one,
riding the work that occasions it (an identity
course, an enrolment act), in the verdict's form.
"""

import hashlib

#: The asset kinds the record carries (the schema's
#: own check states the same set): a vendor's mark
#: for a surface, a GitHub avatar for an identity.
ASSET_KINDS = ("vendor-mark", "github-avatar")


class AssetRecordError(Exception):
    """The asset cannot stand as stated: its kind is
    outside the record's set, or its subject names
    no row in the registry keyspace. The registry is
    the record's ground — stand the subject's row
    first; the act mints none."""


def append_asset(db, subject_key: str, kind: str,
                 media_type: str, body: bytes,
                 source: str) -> int:
    """Append one asset to the record and return its
    row id: the subject's registry row must stand
    (the schema's foreign key is the refusal), the
    kind must be one of the record's kinds, and the
    digest is computed from the bytes in this act.
    The row stands in the caller's transaction, as
    every write in this family does."""
    if kind not in ASSET_KINDS:
        raise AssetRecordError(
            f"an asset's kind is one of "
            f"{', '.join(ASSET_KINDS)}; {kind!r} is not one")
    row = db.execute(
        "SELECT key FROM surfaces WHERE key = %s",
        (subject_key,)).fetchone()
    if row is None:
        raise AssetRecordError(
            f"the asset names {subject_key} as its subject, "
            f"and no registry row stands under that key — "
            f"stand the subject's row first (the registry "
            f"is the record's ground; the act mints none)")
    digest = hashlib.sha256(body).hexdigest()
    return int(db.execute(
        "INSERT INTO identity_assets"
        " (subject_key, kind, media_type, body, source, digest)"
        " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (subject_key, kind, media_type, body, source,
         digest)).fetchone()[0])
