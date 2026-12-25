from __future__ import annotations
import re


_STEP_RE = re.compile(r"^Next step\b[^:\n]*:\s*(.+)$")


_BOARD_RE = re.compile(r"(?:([A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+))?#(\d+)")


_QUEUE_RE = re.compile(r"laptop[- ]queue|queue jobs?\b", re.IGNORECASE)


_WORKER_RE = re.compile(r"\bworkers?\b|\bsubagents?\b", re.IGNORECASE)


_CRON_RE = re.compile(r"\bcrons?\b", re.IGNORECASE)


_LOOP_RE = re.compile(r"\bloop\b", re.IGNORECASE)


_HUMAN_RE = re.compile(r"\bVira\b")


_QUEUE_PENDING_RE = re.compile(r"(?m)^pending:\s*(\d+)")


_QUEUE_RUNNING_RE = re.compile(r"(?m)^running:\s*(\d+)")


_KIND_RES = (
    ("queue", _QUEUE_RE),
    ("worker", _WORKER_RE),
    ("cron", _CRON_RE),
    ("loop", _LOOP_RE),
    ("human", _HUMAN_RE),
)


_SUBSTRATE_TIMEOUT = 30


def extract_references(text: str) -> list[dict]:
    """One step text's mechanism references, in text order:
    board references by (repo, number) and one reference per
    named kind. A reference is ``{"kind", "name"}``, a board
    reference carrying ``number`` and its ``repo`` hint (""
    when the step names none). The kind patterns are the
    checkpoint's own vocabulary, read off the real file: the
    laptop queue is named as ``laptop-queue`` or a ``queue
    job`` — a bare phase name like "Queue E" is not a queue
    reference, and does not match."""
    found: list[tuple[int, dict]] = []
    seen_boards: set[tuple[str, int]] = set()
    for match in _BOARD_RE.finditer(text):
        repo = match.group(1) or ""
        number = int(match.group(2))
        if (repo, number) in seen_boards:
            continue
        seen_boards.add((repo, number))
        name = f"{repo}#{number}" if repo else f"#{number}"
        found.append(
            (
                match.start(),
                {
                    "kind": "board",
                    "name": name,
                    "number": number,
                    "repo": repo,
                },
            )
        )
    for kind, pattern in _KIND_RES:
        match = pattern.search(text)
        if match is not None:
            found.append(
                (match.start(), {"kind": kind, "name": kind})
            )
    found.sort(key=lambda pair: pair[0])
    return [ref for _pos, ref in found]


def parse_next_steps(text: str) -> list[dict]:
    """The checkpoint's next steps, in file order: each a
    ``{"context", "text", "references"}`` — the context the
    nearest preceding ``## `` heading, the text what follows
    the step line's colon. Only step lines are read; the
    checkpoint's prose is the driver's, and the gate never
    scrapes narrative for steps that were not written as
    steps."""
    steps: list[dict] = []
    context = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("## "):
            context = stripped[3:].strip()
            continue
        match = _STEP_RE.match(stripped)
        if match is not None:
            step_text = match.group(1).strip()
            steps.append(
                {
                    "context": context,
                    "text": step_text,
                    "references": extract_references(step_text),
                }
            )
    return steps
