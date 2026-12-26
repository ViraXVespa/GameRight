from __future__ import annotations
import shlex
from pathlib import Path
from .. import sliceindex as si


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
