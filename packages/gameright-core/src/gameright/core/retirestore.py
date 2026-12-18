"""The retirement actuator's trash store (issue #1048).

The recoverable store ``retireact`` removes into, in
the house trash convention's shape (the Cutter desk's
library cleanup, 2026-12-17): one entry per act under
the root, ``<trash_id>/files/<name>`` beside a
``.trashinfo`` record (id, original path, deletion and
expiry dates, status) — the same records the standard
trash tooling reads, so an act here is restorable
there. The expiry (30 days) ends restorability
only: nothing here deletes — no purge,
no empty, no permanent removal; an expired entry
stands in the store, unrestorable. Every act appends
its record to the store's audit log
(``retire-audit.jsonl``) through this module, inside
the act, so no caller can act without recording.
"""
from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_EXPIRY_DAYS = 30
AUDIT_NAME = "retire-audit.jsonl"
INFO_NAME = ".trashinfo"
FMT = "%Y-%m-%dT%H:%M:%SZ"


class Refusal(Exception):
    """A restore the store refuses, in plain words, with
    the machine-readable error the handlers report."""

    def __init__(self, message: str, error: str):
        super().__init__(message)
        self.error = error


class StoreError(Exception):
    """The store itself failed mid-act in a way a hold
    cannot honestly report (a payload moved, its record
    unwritten, the move-back failed too). The run stops
    on it, loudly, naming where the payload stands."""


@dataclass
class TrashRecord:
    """One entry's record, as written to and read back
    from ``.trashinfo``."""

    trash_id: str
    original_path: str
    trashed_path: str  # the files directory
    name: str
    deletion_date: str
    expiry_date: str
    status: str  # active | restored


def stamp(now: datetime) -> str:
    return now.strftime(FMT)


class TrashStore:
    """The recoverable store: entries under one root,
    with the audit log beside them."""

    def __init__(self, root: Path):
        self.root = Path(root)

    # -- records

    def _entry_dir(self, trash_id: str) -> Path:
        if (not trash_id or trash_id in (".", "..")
                or Path(trash_id).name != trash_id):
            raise Refusal(
                f"{trash_id!r} is not a trash id — nothing was "
                "restored.", "not-an-id")
        return self.root / trash_id

    def read_record(self, trash_id: str) -> TrashRecord:
        """An entry's record, read back from its
        ``.trashinfo``; an unknown id is a refusal."""
        entry = self._entry_dir(trash_id)
        info = entry / INFO_NAME
        if not info.is_file():
            raise Refusal(
                f"no trash record stands under id {trash_id} — "
                "nothing was restored.", "unknown-id")
        try:
            fields = _parse_info(info.read_text(encoding="utf-8"))
            return TrashRecord(**fields)
        except (OSError, KeyError, TypeError,
                ValueError) as exc:
            raise Refusal(
                f"trash record {trash_id} cannot be read "
                f"({exc}) — nothing was restored.",
                "record-unreadable") from exc

    def _write_info(self, record: TrashRecord) -> None:
        entry = self.root / record.trash_id
        text = (
            f'trash_id = "{record.trash_id}"\n'
            f'original_path = "{record.original_path}"\n'
            f'trashed_path = "{record.trashed_path}"\n'
            f'deletion_date = "{record.deletion_date}"\n'
            f'expiry_date = "{record.expiry_date}"\n'
            f'status = "{record.status}"\n'
            f'top_level_entries = ["{record.name}"]\n'
        )
        (entry / INFO_NAME).write_text(text, encoding="utf-8")

    # -- the acts

    def put(self, path: Path, *, now: datetime,
            expiry_days: int = DEFAULT_EXPIRY_DAYS
            ) -> TrashRecord:
        """Move one directory into the store and record
        it: either it stands in the store, recorded, or
        it stands at its original path and the failure
        propagates; a payload left in the store
        unrecorded raises ``StoreError``."""
        path = Path(path)
        trash_id = (now.strftime("%Y%m%d-%H%M%S") + "-"
                    + secrets.token_hex(16))
        entry = self.root / trash_id
        files_dir = entry / "files"
        files_dir.mkdir(parents=True)
        dest = files_dir / path.name
        try:
            os.rename(path, dest)
        except OSError:
            # The move never happened; take back only the
            # empty entry directories just created (rmdir
            # refuses a non-empty directory).
            for made in (files_dir, entry):
                try:
                    os.rmdir(made)
                except OSError:
                    pass
            raise
        record = TrashRecord(
            trash_id=trash_id,
            original_path=str(path),
            trashed_path=str(files_dir),
            name=path.name,
            deletion_date=stamp(now),
            expiry_date=stamp(now + timedelta(days=expiry_days)),
            status="active",
        )
        try:
            self._write_info(record)
        except OSError as exc:
            try:
                os.rename(dest, path)
            except OSError:
                raise StoreError(
                    f"the trash act moved {path} into the "
                    f"store at {dest}, its record could not "
                    f"be written ({exc}), and the move back "
                    "failed too — the payload stands there, "
                    "unrecorded, and needs a hand") from exc
            raise
        return record

    def restore(self, trash_id: str, *,
                now: datetime | None = None) -> TrashRecord:
        """Restore one entry whole to its original path.
        Refuses plainly — and records the refusal — on an
        unknown id, a spent record, a passed expiry, a
        missing payload, or an occupied original path."""
        now = now or datetime.now(timezone.utc)
        record = None
        refusal = None
        try:
            record = self.read_record(trash_id)
        except Refusal as exc:
            refusal = exc
        if refusal is None:
            refusal = self._restore_refusal(record, now=now)
        if refusal is not None:
            self._audit_restore_refused(trash_id, refusal,
                                        now=now)
            raise refusal
        payload = Path(record.trashed_path) / record.name
        dest = Path(record.original_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.rename(payload, dest)
        record.status = "restored"
        self._write_info(record)
        self._audit_event(
            "restored", path=record.original_path,
            reason=f"restored whole from trash record "
                   f"{record.trash_id}",
            trash_id=record.trash_id,
            expiry_date=record.expiry_date, now=now)
        return record

    def _restore_refusal(self, record: TrashRecord, *,
                         now: datetime) -> Refusal | None:
        if record.status != "active":
            return Refusal(
                f"trash record {record.trash_id} is "
                f"{record.status} — nothing to restore.",
                "not-active")
        if stamp(now) > record.expiry_date:
            return Refusal(
                f"trash record {record.trash_id} expired "
                f"on {record.expiry_date} — restore "
                "refused. The entry stands in the store, "
                "unrestorable; expiry deletes nothing.",
                "expired")
        payload = Path(record.trashed_path) / record.name
        if not payload.is_dir():
            return Refusal(
                f"trash record {record.trash_id} names a "
                f"payload at {payload} that does not stand "
                "— nothing was restored.", "payload-missing")
        dest = Path(record.original_path)
        if dest.exists() or dest.is_symlink():
            return Refusal(
                f"{dest} stands again — restore refused "
                "rather than overwrite it.", "occupied")
        return None

    # -- the audit log

    def audit(self, record: dict) -> None:
        """Append one record to the store's audit log —
        part of every act."""
        self.root.mkdir(parents=True, exist_ok=True)
        with open(self.root / AUDIT_NAME, "a",
                  encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

    def _audit_restore_refused(self, trash_id: str,
                               refusal: Refusal, *,
                               now: datetime) -> None:
        self._audit_event(
            "restore-refused", path="", reason=str(refusal),
            trash_id=trash_id, expiry_date=None, now=now)

    def _audit_event(self, action: str, *, path: str,
                     reason: str, trash_id: str,
                     expiry_date: str | None,
                     now: datetime) -> None:
        self.audit({
            "ts": stamp(now), "action": action,
            "path": path, "disposition": None,
            "reason": reason, "trash_id": trash_id,
            "expiry_date": expiry_date, "evidence": None,
        })


def _parse_info(text: str) -> dict:
    """The ``.trashinfo`` fields: ``key = "value"``
    lines, the entry's name read out of
    ``top_level_entries``."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if key == "top_level_entries":
            inner = value.strip("[]").split(",")[0].strip()
            fields["name"] = inner.strip('"')
        else:
            fields[key] = value.strip('"')
    return fields
