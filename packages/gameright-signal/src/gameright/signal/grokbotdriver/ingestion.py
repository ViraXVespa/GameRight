"""Grok Bot ingress driver (Surface Monitor IngestionDriver)."""
from __future__ import annotations

import json
from pathlib import Path

from ..surfaceadapter import IngestionDriver
from .helpers import SURFACE, normalize_observation


class GrokBotIngestion(IngestionDriver):
    """Inbound Surface Adapter driver for Grok Bot observations.

    Reads cursor-tracked JSONL observation records from a single file or a
    directory of *.jsonl files and normalizes each record through
    normalize_observation. Each complete line advances the byte cursor; a
    shrunk file resyncs from offset 0 so records re-key idempotently on
    source_key.
    """

    surface = SURFACE

    def __init__(self, root=None, *, default_desk: str = ""):
        self.root = Path(root) if root else None
        self.default_desk = str(default_desk or "").strip()

    def _feed_files(self) -> list[tuple[str, Path]]:
        if self.root is None or not self.root.exists():
            return []
        if self.root.is_file():
            return [(self.root.name, self.root)]
        if self.root.is_dir():
            return [
                (str(p.relative_to(self.root)), p)
                for p in sorted(self.root.glob("*.jsonl"))
                if p.is_file()
            ]
        return []

    def read(self, cursor):
        """Read complete JSONL observation records past cursor."""
        next_cursor = dict(cursor or {})
        raw_records: list[dict] = []
        for rel, path in self._feed_files():
            offset = int(next_cursor.get(rel, 0))
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if offset > len(data):
                offset = 0
            chunk = data[offset:]
            last_nl = chunk.rfind(b"\n")
            if last_nl < 0:
                continue
            complete = chunk[: last_nl + 1]
            for line in complete.splitlines():
                if not line.strip():
                    continue
                try:
                    record = json.loads(line.decode("utf-8"))
                except (UnicodeDecodeError, ValueError):
                    continue
                if isinstance(record, dict):
                    raw_records.append(record)
            next_cursor[rel] = offset + len(complete)
        return raw_records, next_cursor

    def make_ingestible(self, raw, now: float):
        """Normalize one raw Grok Bot record into a worker.<kind> Event."""
        try:
            return normalize_observation(
                raw, now=now, default_desk=self.default_desk
            )
        except ValueError:
            return None
