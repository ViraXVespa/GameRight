"""Adjust the context index in session-plan.md (below
``<!-- gathered -->``), logging every change in the same step:
``gameright slice adjust``.

The demo's ``slice.py adjust`` (``plan_adjust.py``), carried
into GameRight (issue #1334) with its discipline intact — this
command is the index's only writer, and ``approach`` is the
Approach head's only sanctioned writer — and with one addition
the house's own test of the improvised substitute directed
(GR #1347, Function 1): where the slice's work decides
something (the card's identity carries ``decides: yes``, the
seed's default), an Approach must carry its **weighing** — the
far-side costs priced, the presumptions named, what would
change the choice — and an approach op without one is refused,
the way the demo refused an empty or over-length Approach. A
slice that decides nothing says so at seed time
(``--no-decides`` on plan/start/open); the opt-out stands in
the identity, in every packet, never as a silent default.

Ops:

    gameright slice adjust add-func PATH NAME [--cand --when TEXT] [--why TEXT] [--reason R]
    gameright slice adjust add-file PATH [--lines A-B] | add-doc PATH[#Heading] | add-doc PATH --lines A-B | add-names PATH
    gameright slice adjust rem ID|REF   (aliases rem-func PATH NAME, rem-file PATH, rem-doc REF)
    gameright slice adjust promote ID [--why TEXT] | demote ID TEXT | set-condition ID TEXT
    gameright slice adjust batch FILE|- | batch --batch-op "OP ARGS" [--batch-op ...]
    gameright slice adjust approach --text "the edit, in order" [--weighing "costs; presumptions; what would change it"] [--reason R]
    gameright slice adjust report --text "judgment" [--halt REASON]

New items are core unless --cand (a candidate needs --when).
Every op appends one line to ``_logs/gather/delta.jsonl`` (by =
$GAMERIGHT_ROLE or build; reason optional, default "(none)");
``gameright slice plan --refresh`` replays them after a re-seed.
``report`` writes ``_logs/gather/report.md`` and with --halt
also ``_logs/gather/halt``, which makes ``gameright slice open``
refuse to launch. Format: ``gameright.core.sliceindex``.
Output: applied ops fold after 12 under the handler's summary;
errors always print in full, also under --dry-run.
"""
from __future__ import annotations

import json
import os
import shlex
import time
from pathlib import Path

from . import sliceindex as si
from .found import Found, _fail, _pass, _root

PLAN = "session-plan.md"
GATHER = "_logs/gather"
OPS = ("add-func", "add-file", "add-doc", "add-names", "rem", "rem-func", "rem-file", "rem-doc", "promote", "demote",
       "set-condition", "batch", "report", "approach")
APPROACH_CAP = 4000
WEIGHING_CAP = 4000
_SKIP_APPLY = ("batch", "report", "approach")  # not index mutations; replay skips them when apply rejects the op
USAGE = {  # one line per op; errors quote them
    "add-func": "add-func PATH NAME [--cand --when TEXT] [--why TEXT] [--reason R]",
    "add-file": "add-file PATH [--lines A-B] [--cand --when TEXT] [--why TEXT]  (.gd --lines stores each covering func)",
    "add-doc": "add-doc PATH[#Heading] | add-doc PATH --lines A-B (same flags as add-file)",
    "add-names": "add-names PATH (same flags as add-file)",
    "rem": "rem ID|REF (or rem-func PATH NAME, rem-file PATH, rem-doc REF)",
    "rem-func": "rem-func PATH NAME", "rem-file": "rem-file PATH", "rem-doc": "rem-doc REF",
    "promote": "promote ID [--why TEXT]",
    "demote": "demote ID TEXT  or  demote ID --when TEXT",
    "set-condition": "set-condition ID TEXT  or  set-condition ID --when TEXT",
    "batch": "batch FILE|-  or  batch --batch-op 'OP ARGS' [--batch-op ...] (one op per line or --batch-op; # comments)",
    "report": "report --text TEXT [--halt REASON]",
    "approach": "approach --text TEXT [--weighing TEXT] [--reason R]  (replaces ## Approach; max 4000 characters; no ## lines; "
                "a weighing is required while the card's identity carries decides: yes)",
}
EPILOG = "ops:\n" + "\n".join(f"  {u}" for k, u in USAGE.items() if not k.startswith("rem-")) + (
    "\nIn a batch line or --op string each op takes the same arguments and flags as on the command line.")

# Text flags keep every following word. --op stops only at an outer flag, so an inner --why stays inside the op.
_TEXT = ("--why", "--when", "--reason", "--text", "--halt", "--weighing")
_INNER = {"--cand", "--when", "--why", "--lines", "--reason", "--weighing"}
_OUTER = {"--op", "--text", "--halt", "--dry-run", "--root", "--help", "-h"}


def gather_dir(root: Path) -> Path:
    d = root / GATHER
    d.mkdir(parents=True, exist_ok=True)
    return d


def delta_path(root: Path) -> Path:
    return root / GATHER / "delta.jsonl"


def clear_delta(root: Path) -> None:
    if delta_path(root).is_file():
        delta_path(root).unlink()


def _absorb(argv: list[str], i: int, stop: set[str]) -> tuple[list[str], int]:
    """argv[i] is a flag. Join the following words until the next real flag."""
    flag = argv[i]
    i += 1
    parts: list[str] = []
    while i < len(argv) and argv[i] not in stop:
        parts.append(argv[i])
        i += 1
    return [flag, " ".join(parts)], i


def pack_cli(argv: list[str]) -> list[str]:
    """One token for --op (until the next outer flag) and for each text flag."""
    out: list[str] = []
    i = 0
    text = set(_TEXT)
    while i < len(argv):
        tok = argv[i]
        if tok == "--op":
            chunk, i = _absorb(argv, i, _OUTER)
            out.extend(chunk)
        elif tok in text:
            chunk, i = _absorb(argv, i, _OUTER | _INNER | text)
            out.extend(chunk)
        else:
            out.append(tok)
            i += 1
    return out


def pack_op(words: list[str]) -> list[str]:
    """After shlex splits an --op string, join --why / --when / --reason / --text / --weighing again."""
    out: list[str] = []
    i = 0
    text = {"--why", "--when", "--reason", "--text", "--weighing"}
    while i < len(words):
        tok = words[i]
        if tok in text:
            # --text and --weighing are prose (an Approach may name a flag). Stop only at the next text flag or --op.
            stop = (text | {"--op"}) if tok in ("--text", "--weighing") else (text | _INNER)
            chunk, i = _absorb(words, i, stop)
            out.extend(chunk)
        else:
            out.append(tok)
            i += 1
    return out


def _funcs_instead(root: Path, idx: si.Index, ref: str, rng: tuple[int, int], parsed) -> list[tuple[str, str, list[str]]]:
    """A line range on a .gd is the funcs that cover it. Logged as add-func so a later edit does not slide the range."""
    path = root / ref
    if not path.is_file():
        raise ValueError(f"{ref} is not on disk; name the function (add-func). A line range on a script slides when the file changes")
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    a, b = rng
    names = []
    for nm in si.gd_names(lines):
        span = si.gd_span(lines, nm)
        if span and span[0] + 1 <= b and span[1] >= a:
            names.append(nm)
    if not names:
        raise ValueError(f"no func in {ref} covers L{a}-{b}; name the function (add-func)")
    made: list[tuple[str, str, list[str]]] = []
    for nm in names:
        sub = ["add-func", ref, nm]
        if parsed.cand:
            sub.append("--cand")
        if parsed.when:
            sub += ["--when", parsed.when]
        if parsed.why:
            sub += ["--why", parsed.why]
        if parsed.reason:
            sub += ["--reason", parsed.reason]
        made.extend(apply(root, idx, sub))
    return made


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


def _parse_op(words: list[str]):
    """Parse one op's words into an argparse namespace, in the
    demo's hand: argparse's SystemExit becomes a ValueError
    carrying the usage line."""
    import argparse
    import contextlib
    import io

    words = pack_op(words)
    ap = argparse.ArgumentParser(prog="one adjust op", add_help=False)
    ap.add_argument("op", choices=[o for o in OPS if o not in _SKIP_APPLY])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--cand", action="store_true")
    ap.add_argument("--when", default="")
    ap.add_argument("--why", default="")
    ap.add_argument("--lines", default="")
    ap.add_argument("--reason", default="")
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            return ap.parse_args(words)
    except SystemExit as exc:
        why = next((ln for ln in reversed(err.getvalue().splitlines()) if ln.strip()), "")
        raise ValueError(f"bad op: {shlex.join(words)} ({why.split('error: ', 1)[-1] or 'usage'})") from exc


def apply(root: Path, idx: si.Index, words: list[str]) -> list[tuple[str, str, list[str]]]:
    """Apply one op to idx. Returns [(item id, ref, logged argv)]. Raises ValueError with a usage message."""
    a = _parse_op(words)
    op, args = a.op, a.args
    need = {"add-func": 2, "rem-func": 2}.get(op, 1)
    if len(args) < need:
        raise ValueError(f"{op} needs {need} argument(s): {USAGE.get(op, op)}")
    if op.startswith("add-"):
        kind = op[4:]
        ref = f"{args[0]}:{args[1]}" if kind == "func" else args[0]
        if a.cand and not a.when:
            raise ValueError("a candidate needs --when (read if / read when)")
        try:
            rng = tuple(int(x) for x in a.lines.split("-", 1)) if a.lines else None
        except ValueError as exc:
            raise ValueError(f"--lines takes A-B, got {a.lines!r}") from exc
        if rng and (len(rng) != 2 or kind not in ("file", "doc") or (kind == "doc" and "#" in ref)):
            raise ValueError("--lines A-B goes with add-file PATH or add-doc PATH (no #Heading)")
        if op == "add-file" and rng and ref.endswith(".gd"):
            return _funcs_instead(root, idx, ref, rng, a)
        old = next((it for it in idx.items if it.ref == ref and it.lines == rng), None)
        if old:
            old.core, old.note = not a.cand, (a.when if a.cand else a.why) or old.note
            return [(old.id, ref, words)]
        it = si.Item(idx.next_id(not a.cand), kind, ref, not a.cand, a.when if a.cand else a.why, rng)
        idx.items.append(it)
        return [(it.id, ref, words)]
    token = f"{args[0]}:{args[1]}" if op == "rem-func" else args[0]
    it = idx.find(token)
    if it is None:
        raise ValueError(f"no index item {token!r} (ids: {', '.join(i.id for i in idx.items)})")
    if op.startswith("rem"):
        idx.items.remove(it)
    elif op == "promote":
        it.core, it.note = True, a.why or it.note
    elif op in ("demote", "set-condition"):  # the condition: positional TEXT or --when TEXT (not both)
        when = " ".join(args[1:]).strip()
        if when and a.when:
            raise ValueError(f"{op}: give the condition once, as TEXT or --when TEXT ({USAGE[op]})")
        when = when or a.when.strip()
        if not when:
            raise ValueError(f"{op} needs a condition: {USAGE[op]}")
        it.note = when
        if op == "demote":
            it.core = False
    return [(it.id, it.ref, words)]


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


def report(root: Path, text: str, halt: str) -> str:
    rows = [json.loads(ln) for ln in (delta_path(root).read_text(encoding="utf-8").splitlines() if delta_path(root).is_file() else []) if ln.strip()]
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["op"]] = counts.get(r["op"], 0) + 1
    loaded = load(root)
    idx = loaded[1] if loaded else si.Index()
    core = [i.id for i in idx.items if i.core]
    cand = [i.id for i in idx.items if not i.core]
    body = ["# Gather report", "", f"delta: {', '.join(f'{k}={v}' for k, v in sorted(counts.items())) or 'no changes to the seed'}",
            f"index: core={len(core)} ({' '.join(core)}) candidates={len(cand)} ({' '.join(cand)})", "", text.strip() or "(no judgment written)"]
    if halt:
        body += ["", f"HALT: {halt}"]
        (gather_dir(root) / "halt").write_text(halt.strip() + "\n", encoding="utf-8")
    (gather_dir(root) / "report.md").write_text("\n".join(body) + "\n", encoding="utf-8")
    return "\n".join(body)


def build_adjust(root: Path, op: str, op_args: list[str], opts: dict,
                 batch_ops: list[str] | None = None, stdin_text: str = "") -> Found:
    """Run one adjust invocation (op + its arguments and flags)
    over the standing card and answer its result."""
    if op == "report":
        body = report(root, str(opts.get("text") or ""), str(opts.get("halt") or ""))
        return _fail(body.splitlines(), op="report", halted=True) if opts.get("halt") else \
            _pass(body.splitlines(), op="report", halted=False)
    if op == "approach":
        ops = [["approach", "--text", str(opts.get("text") or "")]]
        if opts.get("weighing"):
            ops[0] += ["--weighing", str(opts["weighing"])]
        if opts.get("reason"):
            ops[0] += ["--reason", str(opts["reason"])]
    elif op == "batch":
        src = stdin_text if op_args[:1] == ["-"] else \
            (root / op_args[0]).read_text(encoding="utf-8-sig", errors="replace") if op_args else ""
        ops = [shlex.split(ln) for ln in [*src.splitlines(), *(batch_ops or [])]
               if ln.strip() and not ln.lstrip().startswith("#")]
    else:
        words = [op, *op_args, *(["--cand"] if opts.get("cand") else [])]
        for flag in ("when", "why", "lines", "reason"):
            if opts.get(flag):
                words += [f"--{flag}", str(opts[flag])]
        ops = [words]
    done, errs = run_ops(root, ops, bool(opts.get("dry_run")))
    shown = done if len(done) <= 20 else done[:12] + [f"... {len(done) - 12} more applied"]
    lines = shown + [f"error: {e}" for e in errs]  # errors are never folded
    fields = {"op": op, "applied": len(done), "errors": len(errs)}
    if opts.get("dry_run"):
        fields["dry_run"] = True
    return _fail(lines, **fields) if errs else _pass(lines, **fields)


def adjust(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice adjust``."""
    args = ctx.args
    words = [str(a) for a in (getattr(args, "op", None) or [])]
    op_name, op_args = (words[0], words[1:]) if words else ("", [])
    stdin_text = ""
    if op_name == "batch" and op_args[:1] == ["-"]:
        import sys

        stdin_text = sys.stdin.read()
    opts = {name: getattr(args, name, None) for name in
            ("cand", "when", "why", "lines", "reason", "text", "weighing", "halt", "dry_run")}
    batch_ops = [str(o) for o in (getattr(args, "batch_op", None) or [])]
    found = build_adjust(_root(ctx), op_name, op_args, opts, batch_ops, stdin_text)
    ctx.out.extend(found.lines)
    return found.status, found.fields
