from __future__ import annotations

from ..ownerauth import OwnerNotes


class DomainServeOwner:
    """The serve's owner acts (GR #2338): the intake
    write and its return read, over the layer's
    ``owner_notes`` rows."""

    def write_owner_note(self, author: str, body: str, home: dict) -> dict:
        """Land one note as the owner's act, under the
        serve's write lock: the row and its domain
        notice in one transaction (the write is the
        trigger; the homing consumer wakes on it)."""
        with self._write_lock:
            return OwnerNotes.add(
                self._write_db, author=author, body=body, home=home)

    def read_owner_notes(self, limit: int = 50) -> list[dict]:
        """The owner's notes with their homing
        standing, newest first."""
        db = self._connect()
        try:
            return OwnerNotes.standing(db, limit)
        finally:
            db.close()
