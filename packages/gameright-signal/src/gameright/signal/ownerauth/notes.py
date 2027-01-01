"""The ``owner_notes`` rows (GR #2338): the serve's
intake write and the reads the gate and the homing
consumer stand on.

The write is one transaction in the layer's own
discipline: the row inserted and the domain NOTIFY
fired inside it, delivered at commit — the write is
the trigger, and the homing consumer wakes on it.
The connection is the caller's; this module stands
no store of its own.
"""
from __future__ import annotations

from ..domainwrite import DOMAIN_CHANNEL, domain_payload

_COLUMNS = ("id", "created_at", "author", "body", "home_repo",
            "home_issue", "home_kind", "homed_at", "homed_ref")


def _row(values) -> dict:
    row = dict(zip(_COLUMNS, values))
    for key in ("created_at", "homed_at"):
        value = row[key]
        if value is not None and not isinstance(value, str):
            row[key] = value.isoformat()
    return row


class OwnerNotes:
    """The note acts over the caller's connection."""

    @staticmethod
    def add(db, *, author: str, body: str, home: dict) -> dict:
        """Land one note as the owner's act: the row
        and its notice in one transaction."""
        cursor = db.execute(
            "INSERT INTO owner_notes (author, body, home_repo, home_issue,"
            " home_kind) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (author, body, home["repo"], home["issue"], home["kind"]))
        note_id = int(cursor.fetchone()[0])
        db.execute("SELECT record_notice(%s, %s)", (
            DOMAIN_CHANNEL,
            domain_payload("owner_notes", note_id, author)))
        db.commit()
        return {"id": note_id, "author": author, "body": body,
                "home_repo": home["repo"], "home_issue": home["issue"],
                "home_kind": home["kind"], "homed_at": None,
                "homed_ref": None}

    @staticmethod
    def standing(db, limit: int = 50) -> list[dict]:
        """The owner's notes, newest first — the
        return read: each note with its home and its
        homing standing."""
        cursor = db.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM owner_notes"
            " ORDER BY id DESC LIMIT %s", (int(limit),))
        return [_row(values) for values in cursor.fetchall()]

    @staticmethod
    def unhomed(db) -> list[dict]:
        """The notes standing unhomed, oldest first —
        the homing consumer's candidate set, derived
        from the standing rows each cycle."""
        cursor = db.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM owner_notes"
            " WHERE homed_at IS NULL ORDER BY id")
        return [_row(values) for values in cursor.fetchall()]

    @staticmethod
    def mark_homed(db, note_id: int, ref: str) -> None:
        """Record one note's landing: its moment and
        the landing's address, the pair together."""
        db.execute(
            "UPDATE owner_notes SET homed_at = now(), homed_ref = %s"
            " WHERE id = %s AND homed_at IS NULL",
            (ref, int(note_id)))
        db.commit()
