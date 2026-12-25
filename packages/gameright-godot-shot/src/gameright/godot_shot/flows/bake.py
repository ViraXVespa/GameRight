from __future__ import annotations
import hashlib
import re
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from .. import pngimg
from .listing import _load_declared_json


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
