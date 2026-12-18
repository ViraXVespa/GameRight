#!/usr/bin/env python3
"""The receipts collector-composer (issue #1038).

The desk's receipts reach main by a channel that runs on
trust alone, and the shipped gate — ``gameright status
receipts-check`` — judges a finished batch's coverage
against the board. What the gate never did is the
collecting: an agent enumerated the window's merges by
hand, appended the ones no seat had receipted, ran the
gate, and composed the batch text. Every step of that is
determined by the record, so it stands here as a script
(the Author's standing rule: everything deterministic
should be deterministic). The agent keeps only the send
itself, and the handling when the gate fails.

The act, in order:

  collect   read the stored watermark (the last
            successful send's instant) and enumerate the
            repo's merges in the gate's own window —
            merged PRs with ``mergedAt`` at or after the
            watermark, read through the same `gh` seam
            the status family uses. A board that cannot
            be read stops the run here: nothing is
            appended, nothing is composed, and the
            failure is printed as the finding it is.
  append    for each enumerated merge the pending file
            does not name in the checkable form
            (``PR #NNN``), append a mechanical receipt in
            the standing form — enumeration first, then
            one entry per merge, ``PR #NNN (merge <sha>)``
            with the board's title, marked as the
            collector's entry with the gloss owed by the
            landing's seat. Existing text is never edited;
            the gloss stays hand-written by design, and a
            stub is a true statement, never a gloss.
  gate      run the shipped gate over the pending file
            with ``--since`` at the watermark and hold
            the composition on its verdict, exactly as
            the desk's cron holds the send.
  compose   on a PASS, the batch text — the pending
            file's whole content, the receipts the window
            accumulated — is written to ``--batch-out``
            (or stdout), ready to send. On any other
            verdict the gate's lines are printed whole,
            no batch is written, and the run exits with
            the gate's code: a coverage failure is a
            finding to denominate, not a text to compose.

``--verify-only`` skips the append step: the pending
file is gated exactly as it stands, which is the form in
which a missing merge fails in this script's hands
exactly as it fails by hand.

The watermark is never moved here. It records the last
successful send, the send is the agent's act, and the
file moves when the send lands — outside this script.
One race is named rather than hidden: a merge landing
between the enumeration and the gate's own read stands
in the gate's window unreceipted, the gate reports it
missing, and the run signals — the desk re-runs, which
is the correct shape for a channel whose whole point is
that the board, not the batch, is the record.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="receipts-collect",
        description="Collect a desk's receipts since the watermark, "
                    "gate them against the board, and compose the batch.",
    )
    parser.add_argument("--repo", required=True,
                        help="The board the receipts answer for (owner/name).")
    parser.add_argument("--pending", required=True,
                        help="The desk's pending receipts file.")
    parser.add_argument("--watermark", required=True,
                        help="The file holding the last successful send's instant.")
    parser.add_argument("--batch-out",
                        help="Where the composed batch goes (default: stdout).")
    parser.add_argument("--gameright", default="gameright",
                        help="The gameright executable that carries the gate.")
    parser.add_argument("--gh", default="gh",
                        help="The gh executable the board is read through.")
    parser.add_argument("--verify-only", action="store_true",
                        help="Gate the pending file as it stands; append nothing.")
    args = parser.parse_args(argv)

    pending_path = Path(args.pending)
    watermark_text = Path(args.watermark).read_text(encoding="utf-8").strip()
    try:
        watermark = _parse_ts(watermark_text)
    except ValueError:
        print(f"SIGNAL: the watermark file does not hold an instant: {watermark_text!r}")
        return 2
    if watermark.tzinfo is None:
        watermark = watermark.replace(tzinfo=timezone.utc)

    merges, problem = enumerate_merges(args.gh, args.repo, watermark)
    if problem:
        print(f"SIGNAL: the board could not be read; nothing appended, "
              f"nothing composed.\n{problem}")
        return 2
    print(f"window: merges at or after {watermark_text} on {args.repo}: "
          f"{len(merges)} enumerated from the board")

    batch_text = pending_path.read_text(encoding="utf-8") if pending_path.exists() else ""
    appended: list[dict] = []
    if not args.verify_only:
        named = named_numbers(batch_text)
        appended = [m for m in merges if m["number"] not in named]
        if appended:
            with pending_path.open("a", encoding="utf-8") as fh:
                fh.write(stub_block(appended, watermark_text))
            batch_text = pending_path.read_text(encoding="utf-8")
            print("appended mechanical entries for: "
                  + ", ".join(f"PR #{m['number']}" for m in appended)
                  + " (gloss owed by their seats)")
        else:
            print("appended: nothing — every merge in the window "
                  "already stands named in the pending file")

    code, out, err = _run([
        args.gameright, "status", "receipts-check",
        "--repo", args.repo, "--batch", str(pending_path),
        "--since", watermark_text,
    ])
    gate_output = (out + err).strip()
    if code != 0:
        print("SIGNAL: the gate does not pass; no batch is composed. "
              "The gate's verdict stands as the finding:")
        print(gate_output)
        return code if code > 0 else 1
    print("gate: PASS — the batch is complete against the board")

    if args.batch_out:
        Path(args.batch_out).write_text(batch_text, encoding="utf-8")
        print(f"batch composed to {args.batch_out} "
              f"({len(batch_text)} chars, ready to send; "
              f"the watermark moves when the send lands)")
    else:
        print("--- batch ---")
        print(batch_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
