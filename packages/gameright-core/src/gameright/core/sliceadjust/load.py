from __future__ import annotations
import json
import os
import time
from pathlib import Path
from .. import sliceindex as si
from .plan import APPROACH_CAP, PLAN, USAGE, WEIGHING_CAP, apply, delta_path, gather_dir, pack_op


def load(root: Path) -> tuple[str, si.Index] | None:
    """(kept, index) of the standing card, or None when there is
    no usable card — the caller names the refusal."""
    path = root / PLAN
    if not path.is_file():
        return None
    kept, gathered = si.split_plan(path.read_text(encoding="utf-8-sig", errors="replace"))
    if not gathered:
        return None
    return kept, si.parse(gathered)


def log(root: Path, words: list[str], iid: str, ref: str, reason: str) -> None:
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": os.environ.get("GAMERIGHT_ROLE") or "build", "op": words[0],
           "id": iid, "ref": ref, "reason": reason or "(none)", "argv": words}
    with open(gather_dir(root) / "delta.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _reason(words: list[str]) -> str:
    return words[words.index("--reason") + 1] if "--reason" in words and words.index("--reason") + 1 < len(words) else ""


def _flag_value(words: list[str], flag: str) -> str:
    return words[words.index(flag) + 1].strip() if flag in words and words.index(flag) + 1 < len(words) else ""


def approach_parts(words: list[str], decides: bool) -> tuple[str, str]:
    """The (text, weighing) of an approach op, validated. Raises
    ValueError when either is empty, too long, or would break
    the plan — and when a decision-bearing slice's Approach
    carries no weighing (GR #1347's directed addition)."""
    words = pack_op(words)
    if not words or words[0] != "approach" or "--text" not in words:
        raise ValueError(f"approach needs --text TEXT (max {APPROACH_CAP} characters): {USAGE['approach']}")
    text = _flag_value(words, "--text")
    if not text:
        raise ValueError("approach needs --text (the edit, in the order to type it)")
    if len(text) > APPROACH_CAP:
        raise ValueError(f"approach --text is {len(text)} characters; the cap is {APPROACH_CAP}")
    if any(ln.startswith("## ") for ln in text.splitlines()) or si.MARKER in text:
        raise ValueError("approach text cannot contain a ## heading or the gathered marker")
    weighing = _flag_value(words, "--weighing")
    if decides and not weighing:
        raise ValueError("this slice's card carries decides: yes, so its Approach must carry a weighing "
                         "(--weighing TEXT: the far-side costs priced, the presumptions named, what would "
                         "change the choice). A slice that decides nothing is seeded with --no-decides.")
    if weighing:
        if len(weighing) > WEIGHING_CAP:
            raise ValueError(f"approach --weighing is {len(weighing)} characters; the cap is {WEIGHING_CAP}")
        if any(ln.startswith("## ") for ln in weighing.splitlines()) or si.MARKER in weighing:
            raise ValueError("approach weighing cannot contain a ## heading or the gathered marker")
    return text, weighing


def set_approach(kept: str, text: str, weighing: str = "") -> str:
    """Replace the body under `## Approach`. Append the section when an older plan does not have it yet."""
    body = text.strip()
    if weighing:
        body += f"\n\n**Weighing.** {weighing.strip()}"
    lines = kept.splitlines()
    block = ["## Approach", "", body, ""]
    start = next((i for i, ln in enumerate(lines) if ln.strip() == "## Approach"), None)
    if start is None:
        return kept.rstrip() + "\n\n" + "\n".join(block).rstrip() + "\n\n"
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[:start] + block + lines[end:]).rstrip() + "\n\n"


def run_ops(root: Path, ops: list[list[str]], dry: bool) -> tuple[list[str], list[str]]:
    loaded = load(root)
    if loaded is None:
        return [], ["no session-plan.md index here; `gameright slice plan` writes the seed first"]
    kept, idx = loaded
    decides = idx.get("decides") != "no"
    done, errs = [], []
    approach: tuple[str, str] | None = None
    approach_rows: list[list[str]] = []
    for words in ops:
        if words and words[0] == "approach":
            try:
                packed = pack_op(words)
                approach = approach_parts(packed, decides)
            except ValueError as exc:
                errs.append(str(exc))
                continue
            approach_rows.append(packed)
            done.append("approach Approach")
            continue  # not an index op: apply does not know it, so replay skips the row
        try:
            made = apply(root, idx, words)
        except ValueError as exc:
            errs.append(str(exc))
            continue
        for iid, ref, argv in made:
            done.append(f"{argv[0]} {iid} {ref}")
            if not dry:
                log(root, argv, iid, ref, _reason(argv))
    if not dry and done:
        if approach is not None:
            kept = set_approach(kept, approach[0], approach[1])
            for argv in approach_rows:
                log(root, argv, "approach", "Approach", _reason(argv))
        if os.environ.get("GAMERIGHT_ROLE") == "gather":
            idx.set("gather", "agent")  # the packet says the gather agent refined the seed
        (root / PLAN).write_text(si.join_plan(kept, idx), encoding="utf-8")
    return done, errs


def replay(root: Path) -> int:
    """Re-apply logged ops to a freshly seeded index (slice plan --refresh). Ops whose target is gone are skipped.

    `approach` is not an index op. The text already sits in the kept half, so the row is not counted and not sent
    through apply. A row the gather agent wrote still marks the identity `gather: agent`.
    """
    path = delta_path(root)
    if not path.is_file():
        return 0
    loaded = load(root)
    if loaded is None:
        return 0
    kept, idx = loaded
    n = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        argv = row.get("argv") or []
        if row.get("op") == "approach" or (argv and argv[0] == "approach"):
            if row.get("by") == "gather":
                idx.set("gather", "agent")
            continue
        try:
            apply(root, idx, argv)
            n += 1
            if row.get("by") == "gather":
                idx.set("gather", "agent")
        except (ValueError, KeyError):
            continue
    (root / PLAN).write_text(si.join_plan(kept, idx), encoding="utf-8")
    return n
