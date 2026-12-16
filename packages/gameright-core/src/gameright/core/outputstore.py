"""The output store: whole bodies behind the short-output surface.

The contract (``contract.py``) keeps every command's stdout inside
a hard budget; what did not fit was the caller's loss — written to
one overflow file when the CLI ran the command, truncated away
entirely on the MCP door. The store is the long tail's home behind
that surface (issue #744; the shape is Atlas ADE's q store, studied
as prior art — the thanks stands in docs/credits.md):

- A command whose body exceeds the budget stores the body whole
  here and serves in its place the body's head, its denominated
  verdict lines and its tail, plus a handle (``q17``) naming the
  stored body. ``gameright look output`` pages or searches it.
- The verdict lines are selected on the producing command's own
  verdict vocabulary — the contract's three statuses (PASS, FAIL,
  INFO) carried as whole words, and the RESULT lines a nested run
  left in the body — never on an English error-word regex fitted
  to one engine's habits.
- The store is a cache: it lives under ``_logs/``, may be deleted
  whole at any time, and is never the source of a fact. A handle
  whose entry is gone (pruned, deleted) reads as a plain-words
  INFO; the remedy is re-running the command.
- Retention is by count and by total size, oldest first — never
  by wall-clock age alone: at most MAX_ENTRIES bodies and
  MAX_TOTAL_BYTES across the store, and the newest body always
  stands, even when it alone exceeds the size budget.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .found import Found, RootRefusal, _root

STORE_DIRNAME = "output-store"
INDEX_NAME = "index.json"

MAX_ENTRIES = 50
MAX_TOTAL_BYTES = 5_000_000
VERDICT_LIMIT = 10

_HANDLE_RE = re.compile(r"q[0-9]+$")
_VERDICT_RE = re.compile(r"(?<![A-Za-z])(PASS|FAIL|INFO)(?![A-Za-z])")


def verdict_lines(lines: list[str], limit: int = VERDICT_LIMIT) -> list[str]:
    """The body's denominated verdict lines, in order, at most ``limit``.

    A line is a verdict line when it carries one of the contract's
    statuses as a whole word, or opens with ``RESULT `` — the two
    shapes in which GameRight commands denominate verdicts in their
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


def build_output(
    store: OutputStore,
    handle: str = "",
    *,
    start: int = 1,
    count: int = 50,
    match: str = "",
) -> Found:
    """The ``look output`` read: list, page, or search stored bodies."""
    if not handle:
        rows = store.entries()
        if not rows:
            return Found(
                lines=[
                    f"No stored output under {store.root}.",
                    "The store is a cache: it fills when a command's body "
                    "exceeds the stdout budget, and it may be deleted at "
                    "any time — it is never the source of a fact.",
                ],
                status="INFO",
                fields={"store": str(store.root), "entries": 0},
            )
        lines = [f"Stored output under {store.root} (newest first):"]
        for row in rows:
            lines.append(
                f"  {row.get('handle', ''):<6} {row.get('stamp', '')}  "
                f"{row.get('label', '')}  {row.get('lines', 0)} lines, "
                f"{row.get('bytes', 0)} bytes"
            )
        lines.append("Page one with: gameright look output <handle>")
        return Found(
            lines=lines,
            status="INFO",
            fields={"store": str(store.root), "entries": len(rows)},
        )
    body = store.get(handle)
    if body is None:
        return Found(
            lines=[
                f"No stored output {handle}.",
                "The store is a cache and is never the source of a fact: "
                "the entry was pruned by the retention budgets or the "
                "store was deleted. Re-run the command to produce it again.",
            ],
            status="INFO",
            fields={"handle": handle, "found": 0},
        )
    row = store.describe(handle) or {}
    label = str(row.get("label", ""))
    head = f"{handle} — {label + ', ' if label else ''}{len(body)} lines stored"
    if match:
        hits = [
            (number, text)
            for number, text in enumerate(body, 1)
            if match in text
        ]
        lines = [head + f"; {len(hits)} line(s) match {match!r}:"]
        lines += [f"{number}: {text}" for number, text in hits]
        return Found(
            lines=lines,
            status="INFO",
            fields={"handle": handle, "lines": len(body), "matched": len(hits)},
        )
    start = max(1, start)
    count = max(1, count)
    page = body[start - 1 : start - 1 + count]
    if not page:
        return Found(
            lines=[
                head + f"; line {start} is past the body's {len(body)} lines.",
                "Nothing was served — page from an earlier line.",
            ],
            status="INFO",
            fields={"handle": handle, "lines": len(body), "found": 0},
        )
    last = start - 1 + len(page)
    lines = [head + f"; lines {start}-{last}:"]
    lines += page
    if last < len(body):
        lines.append(
            f"... {len(body) - last} more line(s); "
            f"continue with --start {last + 1}"
        )
    return Found(
        lines=lines,
        status="INFO",
        fields={"handle": handle, "lines": len(body), "from": start, "to": last},
    )


def output(ctx) -> tuple[str, dict]:
    """``gameright look output``: page or search a stored body."""
    try:
        root = _root(ctx)
    except RootRefusal:
        root = Path.cwd()
    found = build_output(
        OutputStore(store_dir(root)),
        str(getattr(ctx.args, "handle", "") or ""),
        start=int(getattr(ctx.args, "start", 1) or 1),
        count=int(getattr(ctx.args, "count", 50) or 50),
        match=str(getattr(ctx.args, "match", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
