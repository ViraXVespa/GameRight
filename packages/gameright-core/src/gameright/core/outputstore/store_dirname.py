from __future__ import annotations
import json
import re
from datetime import datetime
from pathlib import Path


STORE_DIRNAME = "output-store"


INDEX_NAME = "index.json"


MAX_ENTRIES = 50


MAX_TOTAL_BYTES = 5_000_000


VERDICT_LIMIT = 10


_HANDLE_RE = re.compile(r"q[0-9]+$")


_VERDICT_RE = re.compile(r"(?<![A-Za-z])(PASS|FAIL|INFO)(?![A-Za-z])")


def verdict_lines(lines: list[str], limit: int = VERDICT_LIMIT) -> list[str]:
    """The body's stated verdict lines, in order, at most ``limit``.

    A line is a verdict line when it carries one of the contract's
    statuses as a whole word, or opens with ``RESULT `` — the two
    shapes in which GameRight commands state verdicts in their
    bodies (``check file-cap: FAIL``, a nested run's own result
    line). Prose that merely mentions a status inside a longer word
    does not count.
    """
    picked: list[str] = []
    for text in lines:
        if text.startswith("RESULT ") or _VERDICT_RE.search(text):
            picked.append(text)
            if len(picked) >= limit:
                break
    return picked


def count_verdict_lines(lines: list[str]) -> int:
    """How many verdict lines the body carries (no limit)."""
    return sum(
        1 for text in lines if text.startswith("RESULT ") or _VERDICT_RE.search(text)
    )


class OutputStore:
    """Whole command bodies under one directory, named by handle."""

    def __init__(
        self,
        root: Path,
        *,
        max_entries: int = MAX_ENTRIES,
        max_bytes: int = MAX_TOTAL_BYTES,
    ) -> None:
        self.root = Path(root)
        self._max_entries = max_entries
        self._max_bytes = max_bytes

    # -- the index: a cache's bookkeeping, rebuilt or lost without harm

    def _index_path(self) -> Path:
        return self.root / INDEX_NAME

    def _load(self) -> dict:
        try:
            data = json.loads(self._index_path().read_text(encoding="utf-8"))
            entries = data["entries"]
            if not isinstance(entries, list):
                raise ValueError("entries is not a list")
            return {"next": int(data["next"]), "entries": entries}
        except (OSError, ValueError, KeyError, TypeError):
            # A missing or unreadable index is a cache doing what a
            # cache may: the counter resumes past any entry file
            # still standing, so a live handle is never re-issued.
            nxt = 1
            if self.root.is_dir():
                for path in self.root.glob("q*.txt"):
                    digits = path.stem[1:]
                    if digits.isdigit():
                        nxt = max(nxt, int(digits) + 1)
            return {"next": nxt, "entries": []}

    def _save(self, index: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self._index_path().write_text(
            json.dumps(index, indent=1) + "\n", encoding="utf-8"
        )

    def entry_path(self, handle: str) -> Path:
        return self.root / f"{handle}.txt"

    # -- writing

    def put(self, lines: list[str], label: str = "") -> str:
        """Store one body whole; return its handle (``q<n>``)."""
        index = self._load()
        handle = f"q{index['next']}"
        index["next"] += 1
        body = "\n".join(lines) + "\n"
        self.root.mkdir(parents=True, exist_ok=True)
        self.entry_path(handle).write_text(body, encoding="utf-8")
        index["entries"].append(
            {
                "handle": handle,
                "label": label,
                "stamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "lines": len(lines),
                "bytes": len(body.encode("utf-8")),
            }
        )
        self._prune(index)
        self._save(index)
        return handle

    def _prune(self, index: dict) -> None:
        """Drop oldest entries past the count/size retention budgets.

        The newest entry always stands: a single body larger than
        the size budget is the store's reason to exist, not a
        reason to refuse it.
        """
        entries = index["entries"]
        total = sum(int(row.get("bytes", 0)) for row in entries)
        while len(entries) > 1 and (
            len(entries) > self._max_entries or total > self._max_bytes
        ):
            oldest = entries.pop(0)
            total -= int(oldest.get("bytes", 0))
            try:
                self.entry_path(str(oldest.get("handle", ""))).unlink()
            except OSError:
                pass

    # -- reading

    def entries(self) -> list[dict]:
        """The index rows, newest first."""
        return list(reversed(self._load()["entries"]))

    def describe(self, handle: str) -> dict | None:
        """One entry's index row, or None when the handle is unknown."""
        if not _HANDLE_RE.match(handle):
            return None
        for row in self._load()["entries"]:
            if row.get("handle") == handle:
                return row
        if self.entry_path(handle).is_file():
            # The file stands but its row is lost (the index was
            # deleted): the cache still serves the body, unlabelled.
            return {"handle": handle, "label": "", "stamp": "", "lines": 0, "bytes": 0}
        return None

    def get(self, handle: str) -> list[str] | None:
        """One stored body's lines, or None when it is not there."""
        if not _HANDLE_RE.match(handle):
            return None
        try:
            return self.entry_path(handle).read_text(encoding="utf-8").splitlines()
        except OSError:
            return None


def store_dir(root: Path) -> Path:
    """The store directory for a tree root: ``<root>/_logs/output-store``."""
    return Path(root) / "_logs" / STORE_DIRNAME
