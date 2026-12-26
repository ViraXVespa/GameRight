from __future__ import annotations
import argparse
from datetime import datetime, timezone
from pathlib import Path
from .merges import _parse_ts, _run, enumerate_merges, named_numbers, stub_block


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
