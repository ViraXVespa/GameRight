from __future__ import annotations
import json
import random
import re
import string
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


QUEUED = "queued"


RUNNING = "running"


SUCCEEDED = "succeeded"


FAILED = "failed"


REFUSED = "refused"


TERMINAL = (SUCCEEDED, FAILED, REFUSED)


class QueueRefusal(Exception):
    """An admission refusal, in plain words naming the bad value
    or the missing piece. A refusal is a submit-time outcome:
    nothing queues."""


@dataclass(frozen=True)
class ClassRule:
    """One job class an entry accepts. ``counts_against_cap``
    is the gate class's lesson carried as data: a non-counting
    class is admitted the moment the runner sees it and never
    waits behind a capped tenant."""

    name: str
    counts_against_cap: bool = True

    @classmethod
    def from_value(cls, value) -> "ClassRule":
        if isinstance(value, str):
            return cls(name=value)
        return cls(
            name=str(value["name"]),
            counts_against_cap=bool(value.get("counts_against_cap", True)),
        )


@dataclass(frozen=True)
class ResourceEntry:
    """One resource the system serves: a queue of its own, of
    the one general design, declared by its config entry."""

    name: str
    state_dir: str
    cap: int = 1
    enforcement: str = "on"
    classes: tuple = ()

    @classmethod
    def from_dict(cls, data: dict, base: Path) -> "ResourceEntry":
        state = Path(str(data.get("state_dir", "")))
        if not state.is_absolute():
            state = base / state
        return cls(
            name=str(data["name"]),
            state_dir=str(state),
            cap=int(data.get("cap", 1)),
            enforcement=str(data.get("enforcement", "on")),
            classes=tuple(ClassRule.from_value(c) for c in data.get("classes", ())),
        )

    def class_rule(self, name: str) -> ClassRule | None:
        for rule in self.classes:
            if rule.name == name:
                return rule
        return None


@dataclass(frozen=True)
class QueueConfig:
    """The system's config document: the resource entries, and
    where the document stands (relative state dirs resolve
    against the document's own directory)."""

    entries: dict = field(default_factory=dict)
    source: str = ""

    @classmethod
    def from_dict(cls, data: dict, base: Path, source: str) -> "QueueConfig":
        entries = {}
        for item in data.get("resources", ()):
            entry = ResourceEntry.from_dict(item, base)
            entries[entry.name] = entry
        return cls(entries=entries, source=source)

    @classmethod
    def load(cls, path: str | Path) -> "QueueConfig":
        path = Path(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise QueueRefusal(f"queue config unreadable at {path}: {exc}")
        return cls.from_dict(data, path.resolve().parent, str(path))

    @classmethod
    def packaged(cls) -> "QueueConfig":
        """The entries the package ships — the house's two
        resources (see data/resource-queues.json). Their state
        dirs resolve against the current directory: a deployment
        writes its own config naming its own dirs, as the
        specimens' settings files stand beside their queues."""
        path = Path(__file__).resolve().parents[1] / "data" / "resource-queues.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data, Path.cwd(), f"packaged defaults ({path.name})")

    def entry(self, name: str) -> ResourceEntry:
        entry = self.entries.get(name)
        if entry is None:
            known = ", ".join(sorted(self.entries)) or "none"
            raise QueueRefusal(f"unknown resource {name!r} (the config declares: {known})")
        return entry


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40] or "job"


def _new_job_id(title: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=4))
    return f"{stamp}-{_slugify(title)}-{rand}"


@contextmanager
def _locked(entry: ResourceEntry):
    """One lock around every state mutation of an entry, so
    concurrent seats and the runner never interleave a record
    write. flock where the platform has it, msvcrt on Windows,
    an exclusive-create spin as the floor."""
    state = Path(entry.state_dir)
    state.mkdir(parents=True, exist_ok=True)
    handle = open(state / "queue.lock", "a+")
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if sys.platform == "win32":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_UN)
        finally:
            handle.close()
