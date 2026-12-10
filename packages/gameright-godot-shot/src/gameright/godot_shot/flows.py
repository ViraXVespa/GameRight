"""Shot flow files and the project survey: loading and listing a
tree's flow JSON, the gap analysis over its states.json, and the
bake check (committed bake PNGs against the stamps in their light
sources). None of this launches Godot — it reads the project."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from gameright.core.found import Found, _clip, _missing_root, _rel, _root

from . import pngimg
from .parse import _float, _int
from .protocol import FLOW_DIR, FLOW_KEYS, ShotConfig

def flow_files(root: Path) -> list[Path]:
    folder = root / FLOW_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.json") if p.name != "states.json")


def _count_ops(steps: object, op: str) -> int:
    if not isinstance(steps, list):
        return 0
    total = 0
    for step in steps:
        if isinstance(step, dict):
            total += 1 if step.get("op") == op else 0
            total += _count_ops(step.get("steps"), op)
    return total


def _op_counts(steps: object) -> dict[str, int]:
    """Every op's count over a steps tree, in ONE walk. The
    surveys ask for shots and asserts together; counting them
    with one _count_ops walk per question re-walked the whole
    tree three times per flow (the GR-04 sweep's flows cluster)."""
    counts: dict[str, int] = {}
    if not isinstance(steps, list):
        return counts
    for step in steps:
        if isinstance(step, dict):
            op = step.get("op")
            if isinstance(op, str):
                counts[op] = counts.get(op, 0) + 1
            for name, n in _op_counts(step.get("steps")).items():
                counts[name] = counts.get(name, 0) + n
    return counts


def load_flow(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _load_declared_json(root: Path, rel: str) -> tuple[dict | None, str, int]:
    """(data, problem, found) for one of the tree's declared JSON
    files — the states.json / bakes.json / scenes.json ladders this
    module reads, which used to be three copies of the same steps.

    found=0 and problem="" when the tree declares no such file.
    A present but unusable file is a problem, never a silent
    absence — it exists but is a folder, it is not readable JSON,
    or it is not a JSON object — because the check reading it
    would otherwise pass having examined nothing (the gaps
    states.json discipline, round-19 audit F3). Each caller
    renders the problem in its own shape."""
    path = root / rel
    if not path.is_file():
        if path.exists():
            return None, (
                f"{_rel(root, path)} is not a readable file: "
                "it exists but is a folder, not a JSON file."
            ), 1
        return None, "", 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, f"{_rel(root, path)} is not readable JSON.", 1
    if not isinstance(data, dict):
        return None, f"{_rel(root, path)} is not a JSON object.", 1
    return data, "", 1


def _covers_of(data: dict) -> list | None:
    """The flow's declared "covers" list, or None when "covers" is
    present but not a list — a count would crash the survey's len()
    and a string would be silently miscounted as its length."""
    covers = data.get("covers", [])
    return covers if isinstance(covers, list) else None


def build_flows(root: Path) -> Found:
    """The flow survey: one line per flow, no pictures taken."""
    if not root.is_dir():
        return _missing_root(root, "the shot flow survey")
    files = flow_files(root)
    if not files:
        return Found(
            lines=[
                f"No shot flows under {_rel(root, root / FLOW_DIR)}/.",
                "Flows are JSON files of scripted steps (scene, input, shots, asserts); "
                "a game repo carries them in tools/data/shot-flows/.",
            ],
            fields={"root": str(root), "found": 0, "flows": 0},
        )
    lines = [f"# shot flows under {_rel(root, root / FLOW_DIR)}/ ({len(files)})"]
    bad = 0
    for path in files:
        data = load_flow(path)
        if data is None:
            bad += 1
            lines.append(f"  {path.stem}: (unreadable JSON)")
            continue
        covers = _covers_of(data)
        if covers is None:
            bad += 1
            lines.append(f"  {path.stem}: (\"covers\" is not a list)")
            continue
        steps = data.get("steps", [])
        about = _clip(str(data.get("about", "")), 90)
        counts = _op_counts(steps)
        lines.append(
            f"  {path.stem}: shots={counts.get('shot', 0)} "
            f"asserts={counts.get('assert', 0) + counts.get('assert_texts', 0)} "
            f"covers={len(covers)} smoke={bool(data.get('smoke'))}"
            + (f" — {about}" if about else "")
        )
    return Found(
        lines=lines,
        status="PASS" if not bad else "INFO",
        fields={"flows": len(files), "unreadable": bad, "found": 1},
    )


def flows(ctx) -> tuple[str, dict]:
    found = build_flows(_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _derived_cover(steps: object) -> set[str]:
    cover: set[str] = set()
    if not isinstance(steps, list):
        return cover
    for step in steps:
        if not isinstance(step, dict):
            continue
        if step.get("op") == "interact" and step.get("kind"):
            cover.add("interact:" + str(step["kind"]))
        if (
            step.get("op") == "assert"
            and str(step.get("target", "")).endswith("ui.mode")
            and "equals" in step
        ):
            cover.add("ui:" + str(step["equals"]))
        cover |= _derived_cover(step.get("steps"))
    return cover


def _check_source(src: object, where: str) -> tuple[list[str], re.Pattern | None]:
    """One states.json source entry, checked the way find_states reads
    it: a "glob" pattern, a "regex" that compiles and carries a
    capture group (the state name is group 1), an optional text
    "prefix". Anything else either tracebacked the scan (an empty
    glob in pathlib, group(1) on a groupless regex) or silently
    dropped the source, leaving a green verdict that examined
    nothing — so the gaps check reports each problem and fails.

    Returns (problems, pattern): the compiled regex for a source
    that checks clean, else None. The readers validate and compile
    each source ONCE through here — the sweep found them compiling
    to check and compiling again to use, per source per call."""
    if not isinstance(src, dict):
        return [f"{where}: not an object with \"glob\" and \"regex\""], None
    problems: list[str] = []
    glob = src.get("glob")
    if not isinstance(glob, str) or not glob:
        problems.append(f"{where}: \"glob\" is {glob!r}, not a path pattern")
    regex = src.get("regex")
    rx: re.Pattern | None = None
    if not isinstance(regex, str) or not regex:
        problems.append(f"{where}: \"regex\" is {regex!r}, not a pattern")
    else:
        try:
            rx = re.compile(regex)
        except re.error as exc:
            problems.append(f"{where}: \"regex\" does not compile: {exc}")
        else:
            if rx.groups < 1:
                problems.append(
                    f"{where}: \"regex\" has no capture group — "
                    "the state name comes from group 1")
    prefix = src.get("prefix", "")
    if not isinstance(prefix, str):
        problems.append(f"{where}: \"prefix\" is {prefix!r}, not text")
    return problems, (rx if not problems else None)


def _states_source_problems(src: object, where: str) -> list[str]:
    problems, _rx = _check_source(src, where)
    return problems


def _prepared_sources(cfg: dict) -> list[tuple[re.Pattern, str, str]]:
    """(pattern, prefix, glob) per states source that checks clean,
    each validated and compiled once through _check_source."""
    prepared: list[tuple[re.Pattern, str, str]] = []
    for src in cfg.get("sources", []):
        if not isinstance(src, dict):
            continue
        problems, rx = _check_source(src, "states source")
        if problems or rx is None:
            continue
        prepared.append((rx, str(src.get("prefix", "")), str(src.get("glob", ""))))
    return prepared


def find_states(root: Path, cfg: dict,
                prepared: list[tuple[re.Pattern, str, str]] | None = None
                ) -> dict[str, str]:
    """state id -> source file, from the states.json regex sources.

    Sources that fail _states_source_problems are skipped here; the
    gaps check reports them as problems, so the skip never reads as a
    green verdict. A caller that already validated the sources (the
    gaps check) passes them as `prepared`, so the validation and
    compilation happen once for the whole check, not once per
    reader."""
    states: dict[str, str] = {}
    sources = _prepared_sources(cfg) if prepared is None else prepared
    for rx, prefix, glob in sources:
        for path in sorted(root.glob(glob)):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in rx.finditer(text):
                states.setdefault(prefix + match.group(1), _rel(root, path))
    return states


def _publish_problems(root: Path, data: dict, label: str) -> list[str]:
    """A flow's publish manifest, checked (the demo's gaps publish pass).

    Published frames live outside assets/ (they are docs of what the
    game looks like, not game art); the manifest's sha256 must match
    the file on disk, or the published picture is not what it claims.
    """
    problems: list[str] = []
    pub = data.get("publish")
    if not isinstance(pub, dict):
        return problems
    raw = str(pub.get("dir", ""))
    if not raw:
        return problems
    assets = (root / "assets").resolve()
    where = (root / raw).resolve()
    if str(where) == str(assets) or str(where).startswith(str(assets) + os.sep):
        problems.append(
            f"{label}: publish.dir {raw} is under assets/ — publish into the tree, not the asset folder")
        return problems
    man = where / (str(pub.get("prefix", "")) + "shots.json")
    if not man.is_file():
        problems.append(f"{label}: publish manifest {_rel(root, man)} is missing (run the flow's publish step)")
        return problems
    try:
        doc = json.loads(man.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        problems.append(f"{label}: publish manifest {_rel(root, man)} is not readable JSON")
        return problems
    for row in doc.get("frames", []) if isinstance(doc, dict) else []:
        name = str(row.get("file", "")) if isinstance(row, dict) else ""
        f = where / name
        if not f.is_file():
            problems.append(f"{label}: published frame {name} is missing")
        elif row.get("sha256") and hashlib.sha256(f.read_bytes()).hexdigest() != row["sha256"]:
            problems.append(f"{label}: published frame {name} changed since publish (sha mismatch)")
    return problems


def _glob_class(pat: str, i: int) -> tuple[str, int]:
    """The [...] character class starting at pat[i] == "[": returns
    (regex fragment, index just past the class). "!" right after
    the bracket negates (fnmatch's rule; a leading "^" is a literal
    member, escaped so the regex does not read it as negation),
    and a "]" in first place is a member, not the close. A "["
    that never closes is a literal "[" — the glob the author
    wrote, read the way fnmatch reads it."""
    j = i + 1
    negate = j < len(pat) and pat[j] == "!"
    if negate:
        j += 1
    body_start = j
    if j < len(pat) and pat[j] == "]":
        j += 1
    while j < len(pat) and pat[j] != "]":
        j += 1
    if j >= len(pat):
        return re.escape("["), i + 1
    body = pat[body_start:j].replace("\\", "\\\\")
    if negate:
        return "[^" + body + "]", j + 1
    if body.startswith(("^", "[")):
        body = "\\" + body
    return "[" + body + "]", j + 1


def _glob_braces(pat: str, i: int) -> tuple[list[str] | None, int]:
    """The {a,b,...} group starting at pat[i] == "{": returns
    (alternatives, index just past "}"), or (None, i) when the
    group never closes — the brace is then a literal. Alternatives
    split on commas outside nested groups and character classes,
    whose commas and braces are members, not structure."""
    alts: list[str] = []
    depth = 0
    start = i + 1
    j = i
    while j < len(pat):
        c = pat[j]
        if c == "[":
            j += 1
            if j < len(pat) and pat[j] == "!":
                j += 1
            if j < len(pat) and pat[j] == "]":
                j += 1
            while j < len(pat) and pat[j] != "]":
                j += 1
            if j >= len(pat):
                return None, i
            j += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                alts.append(pat[start:j])
                return alts, j + 1
        elif c == "," and depth == 1:
            alts.append(pat[start:j])
            start = j + 1
        j += 1
    return None, i


def _glob_body(pat: str) -> str:
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        elif pat[i] == "?":
            out += "[^/]"
            i += 1
        elif pat[i] == "[":
            frag, i = _glob_class(pat, i)
            out += frag
        elif pat[i] == "{":
            alts, nxt = _glob_braces(pat, i)
            if alts is None:
                out += re.escape("{")
                i += 1
            else:
                out += "(?:" + "|".join(_glob_body(a) for a in alts) + ")"
                i = nxt
        else:
            out += re.escape(pat[i])
            i += 1
    return out


def _glob_re(pat: str) -> re.Pattern:
    """A states.json glob as a regex over repo-relative paths.
    "*" and "?" keep their path meaning (never crossing "/") and
    "**/" spans directories; "[...]" classes and "{a,b}"
    alternation translate too. The old translator escaped both
    literally, so a states source naming scenes/[abc]*.gd or
    *.{gd,tscn} silently matched no file at all and the --changed
    gaps pass examined none of its states (the GR-04 sweep)."""
    return re.compile("^" + _glob_body(pat) + "$")


def _show_at_ref(root: Path, ref: str, names: list[str]) -> dict[str, str]:
    """name -> file text at a git ref, read with ONE cat-file
    --batch process for the whole list. find_states_at_ref used
    to spawn a git show per matched file per source; across the
    archived builds the --changed gaps pass reads, that was a
    subprocess per file for what one process serves. A name the
    batch cannot serve is simply absent from the result, the way
    a failed git show skipped the file."""
    if not names:
        return {}
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input="".join(f"{ref}:{name}\n" for name in names).encode("utf-8"),
            capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if proc.returncode != 0:
        return {}
    out = proc.stdout
    texts: dict[str, str] = {}
    pos = 0
    for name in names:
        nl = out.find(b"\n", pos)
        if nl < 0:
            break
        header = out[pos:nl].decode("ascii", "replace")
        pos = nl + 1
        parts = header.split(" ")
        if len(parts) < 3 or parts[-1] == "missing":
            continue
        try:
            size = int(parts[-1])
        except ValueError:
            break
        blob = out[pos:pos + size]
        if len(blob) < size:
            break
        pos += size + 1  # the LF after each batch payload
        texts[name] = blob.decode("utf-8", errors="replace")
    return texts


def find_states_at_ref(root: Path, cfg: dict, ref: str,
                       prepared: list[tuple[re.Pattern, str, str]] | None = None
                       ) -> tuple[dict[str, str], bool]:
    """find_states as of a git ref, read from the object store
    (ls-tree + one cat-file --batch), never a checkout.
    ({}, False) when the ref or the repo cannot be read."""
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-tree", "-r", "--name-only", ref],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}, False
    if listed.returncode != 0:
        return {}, False
    names = listed.stdout.splitlines()
    sources = _prepared_sources(cfg) if prepared is None else prepared
    matched: list[tuple[re.Pattern, str, list[str]]] = []
    wanted: list[str] = []
    seen: set[str] = set()
    for rx, prefix, glob in sources:
        grx = _glob_re(glob)
        hits = [name for name in names if grx.match(name)]
        matched.append((rx, prefix, hits))
        for name in hits:
            if name not in seen:
                seen.add(name)
                wanted.append(name)
    texts = _show_at_ref(root, ref, wanted)
    states: dict[str, str] = {}
    for rx, prefix, hits in matched:
        for name in hits:
            text = texts.get(name)
            if text is None:
                continue
            for match in rx.finditer(text):
                states.setdefault(prefix + match.group(1), name)
    return states, True


def _states_refusal(line: str) -> Found:
    """A states.json that is present but cannot be read as
    declared: a problem, not an absence — a gaps verdict of
    found=0 over a file that is there but broken would claim
    the check examined nothing was wrong. Absence is the honest
    INFO; this is the FAIL every broken shape shares."""
    return Found(
        lines=[line],
        status="FAIL",
        fields={"found": 1, "unreadable": 1, "problems": 1},
    )


def build_gaps(root: Path, strict: bool = False, changed: str = "",
               advisory: bool = False) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the shot-gap check")
    cfg_path = root / FLOW_DIR / "states.json"
    cfg, problem, found = _load_declared_json(root, f"{FLOW_DIR}/states.json")
    if not found:
        return Found(
            lines=[
                f"No {_rel(root, cfg_path)} under this root.",
                "The gap check reads its UI-state sources from that file; "
                "a tree without shot flows has no states to check.",
            ],
            fields={"root": str(root), "found": 0},
        )
    if problem:
        return _states_refusal(problem)
    assert cfg is not None
    if "sources" not in cfg:
        # A states file with no "sources" key at all — coverage
        # data under a misspelled or renamed key — must not read
        # as the sanctioned empty list: the check would PASS
        # having examined nothing (round-19 audit F3).
        return _states_refusal(
            f"{_rel(root, cfg_path)} has no \"sources\": the gap check "
            "reads its UI-state sources from that list, so a states "
            "file without one names no sources to check. Rename the "
            "key to \"sources\" (an empty list is fine).")
    sources = cfg["sources"]
    if not isinstance(sources, list) or any(not isinstance(s, dict) for s in sources):
        return _states_refusal(
            f"{_rel(root, cfg_path)} has a bad \"sources\": it must be a list of "
            "objects, each naming a \"glob\", a \"regex\" and an optional \"prefix\".")
    problems: list[str] = []
    prepared: list[tuple[re.Pattern, str, str]] = []
    for i, src in enumerate(sources):
        src_problems, rx = _check_source(src, f"states source {i + 1}")
        problems += src_problems
        if rx is not None:
            prepared.append((rx, str(src.get("prefix", "")), str(src.get("glob", ""))))
    states = find_states(root, cfg, prepared)
    ignore = cfg.get("ignore", {}) if isinstance(cfg.get("ignore"), dict) else {}
    covered: set[str] = set()
    flow_count = 0
    for path in flow_files(root):
        data = load_flow(path)
        if data is None:
            problems.append(f"{path.stem}: unreadable JSON")
            continue
        flow_count += 1
        steps = data.get("steps", [])
        counts = _op_counts(steps)
        if counts.get("shot", 0) == 0:
            problems.append(f"{path.stem}: no shot step")
        if counts.get("assert", 0) + counts.get("assert_texts", 0) == 0:
            problems.append(f"{path.stem}: no assert (a shot of the wrong state would pass)")
        covers = _covers_of(data)
        if covers is None:
            problems.append(f"{path.stem}: \"covers\" is not a list")
            covers = []
        for entry in covers:
            if entry not in states:
                problems.append(f"{path.stem}: covers {entry} but no such state in the sources")
            covered.add(str(entry))
        covered |= _derived_cover(steps)
        by = str(data.get("covered_by") or "")
        if by and not (root / FLOW_DIR / f"{by}.json").is_file():
            problems.append(f"{path.stem}: covered_by {by} but no such flow")
        problems += _publish_problems(root, data, path.stem)
    gaps = sorted(s for s in states if s not in covered and s not in ignore)
    lines = [
        f"# shot gaps: states={len(states)} covered={len(states) - len(gaps) - sum(1 for s in states if s in ignore and s not in covered)} "
        f"ignored={len([s for s in ignore if s in states])} flows={flow_count}",
    ]
    for state in gaps:
        lines.append(f"  gap {state} (from {states[state]})")
    for problem in problems:
        lines.append(f"  problem {problem}")
    new_count = 0
    new_gaps = 0
    if changed:
        before, ok = find_states_at_ref(root, cfg, changed, prepared)
        if not ok:
            lines.append(f"  changed: {changed!r} is not a readable git ref in this tree; "
                         "the new-state check did not run.")
        else:
            fresh = sorted(s for s in states if s not in before)
            new_count = len(fresh)
            for state in fresh:
                if state in covered:
                    lines.append(f"  new {state} [covered]")
                elif state in ignore:
                    lines.append(f"  new {state} [ignored]")
                else:
                    new_gaps += 1
                    lines.append(f"  new {state} [NOT COVERED]")
            lines.append(f"  changed since {changed}: {new_count} new state(s), {new_gaps} uncovered")
    if not gaps and not problems and not new_gaps:
        lines.append("  every state has a flow, and every flow shoots and asserts.")
    if problems or new_gaps or (strict and gaps):
        status = "FAIL"
    elif gaps:
        status = "INFO"
    else:
        status = "PASS"
    if advisory and status == "FAIL":
        status = "INFO"
    return Found(
        lines=lines,
        status=status,
        fields={
            "states": len(states),
            "gaps": len(gaps),
            "problems": len(problems),
            "flows": flow_count,
            "new": new_count,
            "new_gaps": new_gaps,
            "found": 1,
        },
    )


def gaps(ctx) -> tuple[str, dict]:
    found = build_gaps(
        _root(ctx),
        strict=bool(getattr(ctx.args, "strict", False)),
        changed=str(getattr(ctx.args, "changed", "") or ""),
        advisory=bool(getattr(ctx.args, "advisory", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


BAKE_DATA = "tools/data/bakes.json"


def bake_stamp(image: pngimg.Image) -> str:
    """First 16 hex of SHA-256 over the RGBA pixels — the game's stamp."""
    return hashlib.sha256(image.pixels).hexdigest()[:16]


def _bake_pair_problems(entry: object, where: str) -> list[str]:
    """One bakes.json pair entry, checked the way build_bake_check
    reads it: an object naming "png" (the committed bake), "source"
    (the light source) and "stamp" (the const in the source the
    bake's stamp must match), each a non-empty string. Anything
    else would either crash the check or be silently dropped,
    leaving a green verdict that examined fewer pairs than the
    tree declared — so each problem is reported, like a states
    source's (see _states_source_problems)."""
    if not isinstance(entry, dict):
        return [f'{where}: not an object with "png", "source" and "stamp"']
    problems: list[str] = []
    for key in ("png", "source", "stamp"):
        value = entry.get(key)
        if not isinstance(value, str) or not value:
            problems.append(f'{where}: "{key}" is {value!r}, not a non-empty string')
    return problems


def read_bake_pairs(root: Path) -> tuple[list[tuple[str, str, str]], list[str], int]:
    """(pairs, problems, found) from the tree's tools/data/bakes.json.

    found=0 when the tree declares no bake file at all. A present
    but unreadable or misshapen file is problems, never a silent
    empty list: the pairs are the check's whole universe, so a
    broken declaration read as "no pairs" would pass a tree whose
    bakes were never examined (the gaps states.json discipline)."""
    path = root / BAKE_DATA
    data, problem, found = _load_declared_json(root, BAKE_DATA)
    if not found:
        return [], [], 0
    if problem:
        return [], [problem], 1
    assert data is not None
    if "pairs" not in data:
        # A pairs list under a misspelled or renamed key must not
        # read as the sanctioned empty list (the gaps "sources"
        # ruling): the check would pass having examined nothing.
        return [], [
            f"{_rel(root, path)} has no \"pairs\": the bake check "
            "reads its pairs from that list, so a bakes file without "
            "one names no pairs to check. Rename the key to \"pairs\" "
            "(an empty list is fine).",
        ], 1
    raw = data["pairs"]
    if not isinstance(raw, list):
        return [], [
            f"{_rel(root, path)} has a bad \"pairs\": it must be a list of "
            "objects, each naming a \"png\", a \"source\" and a \"stamp\".",
        ], 1
    pairs: list[tuple[str, str, str]] = []
    problems: list[str] = []
    for i, entry in enumerate(raw):
        entry_problems = _bake_pair_problems(entry, f"bake pair {i + 1}")
        if entry_problems:
            problems += entry_problems
        else:
            pairs.append((entry["png"], entry["source"], entry["stamp"]))
    return pairs, problems, 1


def build_bake_check(root: Path) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the bake check")
    pairs, problems, found = read_bake_pairs(root)
    if not found:
        return Found(
            lines=[
                f"No {_rel(root, root / BAKE_DATA)} under this root.",
                "Bake pairs are declared in that file — one object per pair "
                "naming \"png\" (the committed bake PNG), \"source\" (its light "
                "source) and \"stamp\" (the const in the source the bake's "
                "stamp must match). This tree declares none, so there is "
                "nothing to check.",
            ],
            fields={"root": str(root), "found": 0, "checked": 0},
        )
    lines: list[str] = []
    checked = 0
    failed = 0
    for problem in problems:
        lines.append(f"FAIL {problem}")
        failed += 1
    for png_rel, src_rel, const in pairs:
        png, src = root / png_rel, root / src_rel
        checked += 1
        if not src.is_file() and not png.is_file():
            # A declared pair is an assertion: both files gone is a
            # stale declaration, not a pair to skip silently.
            lines.append(
                f"FAIL {png_rel}: declared in {_rel(root, root / BAKE_DATA)} but neither "
                f"the bake nor its source {src_rel} is on disk — restore the "
                "files or remove the pair from the declaration"
            )
            failed += 1
            continue
        want = ""
        if src.is_file():
            match = re.search(rf'const {const} := "([0-9a-f]*)"', src.read_text(encoding="utf-8", errors="replace"))
            want = match.group(1) if match else ""
        if not want:
            lines.append(f"FAIL {src_rel}: no `const {const}` stamp line (or it is empty)")
            failed += 1
            continue
        if not png.is_file():
            lines.append(f"FAIL {png_rel} is missing: the game crashes on a missing bake")
            failed += 1
            continue
        try:
            image = pngimg.read(png)
        except pngimg.PngError as exc:
            lines.append(f"FAIL {png_rel} is not readable: {exc}")
            failed += 1
            continue
        got = bake_stamp(image)
        if min(image.width, image.height) < 16:
            lines.append(f"FAIL {png_rel} is {image.width}x{image.height} (under 16px)")
            failed += 1
        elif got != want:
            lines.append(
                f"FAIL {png_rel} stamp {got} != {const} {want}: the bake is stale — "
                "rebake it and paste the new stamp into the source"
            )
            failed += 1
        else:
            lines.append(f"ok   {png_rel} {image.width}x{image.height} stamp={got} matches {const}")
    if not checked and not problems:
        # A declaration that is present and names no pairs: the
        # tree has stated it carries no bakes, which the check can
        # honestly pass on (the gaps empty-"sources" shape).
        lines.append(f"{_rel(root, root / BAKE_DATA)} declares no bake pairs.")
    lines.insert(0, f"# shot bake-check: {checked} bake(s)")
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={"checked": checked, "failed": failed, "found": 1},
    )


def bake_check(ctx) -> tuple[str, dict]:
    found = build_bake_check(_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields


SCENE_DATA = "tools/data/scenes.json"


def scene_declaration_error(data: dict) -> str:
    """'' when the scenes declaration carries the shape load_scenes
    reads — a "scenes" list of objects, each with a non-empty
    string "name" and an optional string "flag" (the protocol flag
    the scene is shot under, for a tree whose driver knows a scene
    by another name), no name twice — else the plain-words problem
    with the first gap. Checked at the load so a misshapen
    declaration refuses instead of silently reading as no
    declaration at all (the movie catalog discipline)."""
    if "scenes" not in data:
        return ("no \"scenes\": the file declares its scenes under "
                "that key (an empty list declares none)")
    scenes = data["scenes"]
    if not isinstance(scenes, list):
        return "\"scenes\" is not a list of scene objects"
    seen: set[str] = set()
    for i, entry in enumerate(scenes):
        where = f"scene {i + 1}"
        if not isinstance(entry, dict):
            return f'{where} is not an object with a "name" (and an optional "flag")'
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            return f'{where}: "name" is {name!r}, not a scene name'
        if name in seen:
            return f"scene {name!r} is declared twice"
        seen.add(name)
        flag = entry.get("flag", "")
        if not isinstance(flag, str):
            return f"scene {name!r}: \"flag\" is {flag!r}, not text"
    return ""


def load_scenes(root: Path) -> tuple[list[tuple[str, str]] | None, str]:
    """(declared scenes, error) from the tree's tools/data/scenes.json.

    The scenes are (name, flag) pairs in declaration order; flag is
    "" when the entry names none, meaning the scene's own name is
    the protocol flag it is shot under. (None, "") when the tree
    declares no scenes file: capture then accepts any scene name
    and passes it to the driver verbatim. A present
    but unreadable or misshapen file comes back as an error, never
    as a silent fall back to no declaration."""
    path = root / SCENE_DATA
    data, problem, _found = _load_declared_json(root, SCENE_DATA)
    if data is None:
        return None, problem
    err = scene_declaration_error(data)
    if err:
        return None, f"Bad scenes declaration in {_rel(root, path)}: {err}."
    return [(str(e["name"]), str(e.get("flag", ""))) for e in data["scenes"]], ""


def _flows_by_name(root: Path) -> dict[str, dict]:
    """Flow name -> flow data, for every flow file in the tree."""
    out: dict[str, dict] = {}
    for path in flow_files(root):
        data = load_flow(path)
        if data is not None:
            out[str(data.get("name") or path.stem)] = data
    return out


#: The flow-header keys the header coercion feeds to int().
INT_FLOW_KEYS = ("settle_ms", "seed", "floor", "width", "height", "fixed_fps")


def flow_header_error(data: dict) -> str:
    """'' when every numeric header key present carries a whole
    number, else the plain-words problem with the first gap.

    The header coercion (_cfg_from_flow, and with it every run a
    flow header feeds) does bare int() on these keys, so a
    wrong-typed value — "720p", "first", a list — would die as a
    traceback mid-run. Checked where a flow is loaded, so the
    owning command refuses in plain words instead. The accepted
    set is int()'s own (see parse._int): numeric strings parse,
    as they always have; a bool, a list, None, or a non-numeric
    string does not."""
    for key in INT_FLOW_KEYS:
        if key not in data:
            continue
        value = data[key]
        _num, err = _int(value, 0)
        if value is None or err:
            return f'"{key}" is {value!r}, not a whole number'
    return ""


def _steps_shape_error(steps: object) -> str:
    """'' when every entry of a steps list is a step object (a dict,
    whose own nested "steps", when present, is likewise a list of
    step objects — the shape _count_ops walks), else the problem."""
    for i, step in enumerate(steps):  # type: ignore[arg-type]
        if not isinstance(step, dict):
            return f"step {i} is {step!r}, not a step object"
        nested = step.get("steps")
        if nested is not None:
            if not isinstance(nested, list):
                return f"step {i}'s \"steps\" is {nested!r}, not a list of steps"
            err = _steps_shape_error(nested)
            if err:
                return err
    return ""


def flow_steps_error(data: dict) -> str:
    """'' when the flow's steps can run, else the plain-words problem.

    The flow runner hands the flow file to the game and waits: a flow
    whose "steps" is missing, not a list, empty, or holds entries
    that are not step objects has nothing to run — yet the run still
    launched Godot and burned the whole per-flow timeout before
    failing. The surveys already know better (shot flows counts such
    a flow shots=0; shot gaps calls "no shot step" a problem), so the
    runner refuses the same shapes at load, before any launch.
    """
    if "steps" not in data:
        return '"steps" is missing: a flow is a list of steps'
    steps = data["steps"]
    if not isinstance(steps, list):
        return f'"steps" is {steps!r}, not a list of steps'
    if not steps:
        return '"steps" is an empty list: the flow has no steps to run'
    return _steps_shape_error(steps)


def _cfg_from_flow(data: dict) -> ShotConfig:
    """A ShotConfig from a flow's header keys (the flow() subset).

    Callers validate user-authored flows with flow_header_error
    first; this coercion assumes the numeric keys pass it."""
    cfg = ShotConfig()
    for key in FLOW_KEYS:
        if key not in data:
            continue
        value = data[key]
        if key == "scene":
            cfg.scene = str(value)
        elif key == "hud":
            cfg.hud = 1 if value else 0
        elif key == "show":
            cfg.show = 1 if value else 0
        elif key == "zoom":
            cfg.zoom, _ = _float(value, cfg.zoom)
        elif key == "settle_ms":
            cfg.settle_ms = int(value)
        elif key == "seed":
            cfg.seed = int(value)
        elif key == "floor":
            cfg.floor = int(value)
        elif key == "px":
            cfg.px = str(value)
        elif key == "pz":
            cfg.pz = str(value)
        elif key == "width":
            cfg.width = int(value)
        elif key == "height":
            cfg.height = int(value)
        elif key == "fixed_fps":
            cfg.fixed_fps = int(value)
    return cfg
