from __future__ import annotations
from ..privacy import PrivacyMarks
from .panels import _MARKS_TABLE


def read_layer_marks(db):
    """The layer's privacy marks record (GR #2580), as
    the derivation last wrote it: the record's
    :class:`PrivacyMarks` and the newest read moment
    standing on it, as a ``(marks, read_at)`` pair —
    or None where no record stands: the table absent
    on an un-adopted layer, or no derivation has
    written yet. The distinction is the record's own
    form: a derivation over an all-public set writes
    its rows and leaves a standing record carrying
    empty marks, so no rows at all means no
    derivation's read has ever landed here. The probe
    is a catalog read; it raises nothing."""
    row = db.execute(
        "SELECT to_regclass('presentation_privacy_marks')"
        " IS NOT NULL").fetchone()
    if not row or not row[0]:
        return None
    rows = db.execute(
        "SELECT repo, private,"
        " extract(epoch from read_at) FROM"
        " presentation_privacy_marks").fetchall()
    if not rows:
        return None
    marks = PrivacyMarks(
        repo for repo, private, _ in rows if private)
    read_at = max(float(at) for _, _, at in rows)
    return marks, read_at


def store_layer_marks(db, marks: dict, *, read_at: float) -> None:
    """Replace the layer's marks record whole with one
    derivation's read (GR #2580): every repo the
    derivation read stands on the record with its
    privacy and the read's moment, and a repo the
    derivation no longer reads leaves the record —
    the marks file's replace-whole form, carried into
    the layer. The table stands first where it does
    not (the read layer's own DDL, in its standing
    idempotent form), so a derivation against a layer
    whose read-layer acts have not been applied yet
    still lands its record. The write stands in the
    caller's transaction form."""
    db.execute(_MARKS_TABLE)
    db.execute("DELETE FROM presentation_privacy_marks")
    for repo, private in sorted(marks.items()):
        db.execute(
            "INSERT INTO presentation_privacy_marks"
            " (repo, private, read_at)"
            " VALUES (%s, %s, to_timestamp(%s))",
            (str(repo), bool(private), float(read_at)))
