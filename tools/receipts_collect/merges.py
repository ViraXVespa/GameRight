from __future__ import annotations
import json
import re
import subprocess
from datetime import datetime, timezone


# The gate's own checkable forms (statusreceipts._PR_FORM_RE):
# `PR #512`, or a list under one `PRs` heading — `PRs #499/#507/#509`.
_PR_FORM = re.compile(r"\bPRs?\s+#(\d+)((?:\s*/\s*#?\d+)*)", re.IGNORECASE)


def _parse_ts(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def _run(argv: list[str]) -> tuple[int, str, str]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", f"{argv[0]}: could not run ({exc})"
    return done.returncode, done.stdout, done.stderr


def enumerate_merges(gh: str, repo: str, watermark: datetime) -> tuple[list[dict], str]:
    """The board's merges in the gate's window, oldest first.

    Returns (merges, problem): a non-empty problem means
    the board could not be read and nothing else may
    proceed on its evidence.
    """
    code, out, err = _run([
        gh, "pr", "list", "--repo", repo, "--state", "merged",
        "--limit", "1000", "--json", "number,title,mergedAt,mergeCommit",
    ])
    if code != 0:
        return [], (err.strip() or out.strip() or "gh pr list failed")
    try:
        records = json.loads(out)
    except json.JSONDecodeError as exc:
        return [], f"gh pr list returned unparseable output ({exc})"
    merges = []
    for rec in records:
        merged_at = rec.get("mergedAt")
        if not merged_at:
            continue
        instant = _parse_ts(merged_at)
        if instant < watermark:
            continue
        commit = rec.get("mergeCommit") or {}
        merges.append({
            "number": int(rec["number"]),
            "title": (rec.get("title") or "").strip(),
            "merged_at": instant,
            "sha": commit.get("oid") or "",
        })
    merges.sort(key=lambda m: (m["merged_at"], m["number"]))
    return merges, ""


def named_numbers(batch_text: str) -> set[int]:
    """PR numbers the batch names in the gate's checkable
    forms — the same read the gate itself makes, so a
    merge the gate counts as named is never re-stubbed."""
    numbers: set[int] = set()
    for match in _PR_FORM.finditer(batch_text):
        numbers.add(int(match.group(1)))
        numbers.update(int(d) for d in re.findall(r"\d+", match.group(2)))
    return numbers


def stub_block(merges: list[dict], watermark_text: str) -> str:
    """The appended text: enumeration first, then one
    mechanical entry per merge, in the standing form."""
    listing = ", ".join(f"PR #{m['number']}" for m in merges)
    lines = [
        "",
        f"Enumeration against the watermark ({watermark_text}): "
        f"{len(merges)} in the window stand without a receipt in this "
        f"file — {listing}. Appended mechanically by "
        f"tools/receipts-collect.py; each entry below is the board's "
        f"record in the standing form, and its gloss is owed by the "
        f"seat that did the work.",
        "",
    ]
    for m in merges:
        sha = m["sha"] or "the board names no merge sha"
        title = m["title"] or "the board names no title"
        lines.append(f"**PR #{m['number']} (merge {sha})** — {title}.")
        lines.append(
            "Mechanical entry, appended by the collector; "
            "the gloss is owed by the seat that did the work."
        )
        lines.append("")
    return "\n".join(lines)
