from __future__ import annotations
import re
from collections import Counter
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root
from .drift import _CLAIM_TOKEN
from .scope import _Change
from .diffmodel import _Diff
from .dependents import _dependents, _doc_spans, _is_prose, _load_diff, _module_stems


# These checks' default ruleset entries (GR #2474): the
# failure classes their failures carry by default, stated
# here — in the checks' own module — and composed into
# DEFAULT_PROVE_RULES by the ruleset's vocabulary at load.
# A tree's ruleset (design/prove_rules.yaml, and its
# per-check fragments under design/prove_rules.d/)
# overrides them per check.
CLAIM_DEFAULT_RULE = {"classes": ("claim",)}
STALE_DEFAULT_RULE = {"classes": ("stale",)}


def diff_claim(
    root: Path, *, range_spec: str | None = None, diff: _Diff | None = None
) -> Found:
    """New prose naming an untouched module (class: claim).

    A comment or docstring line this change set adds, in a code
    file, that names a module (a snake_case stem of a .py file
    in the tree) the diff did not touch claims a relationship
    the change does not have — the demo's CLAIM, with the module
    population generalized from its tools/ folder to the tree's
    .py files. Code lines are not prose and never claim; a
    module the same diff touched is the diff's own business and
    never claims either. A prose line the same diff removed
    elsewhere is a moved line, not a new one (issue #2018): a
    split carries its comments with it, and the judge judges
    new prose — each removed line excuses one identical added
    line, so a copy beyond the removed count is still new."""
    if diff is None:
        diff = _load_diff(root, range_spec, "diff-claim")
    if isinstance(diff, Found):
        return diff
    stems = _module_stems(diff)
    changed = diff.changed_paths
    moved: Counter = Counter()
    for change in diff.changes:
        if not change.path.endswith((".py", ".gd")) or not change.removed:
            continue
        old_src = diff.old_text(change.old) or ""
        for no, text in change.removed:
            if _is_prose(change.old, no, text, old_src):
                moved[text.strip()] += 1
    hits: list[str] = []
    for change in diff.changes:
        if change.status == "D" or not change.path.endswith((".py", ".gd")):
            continue
        src = diff.new_text(change.path) or ""
        for no, line in change.added:
            if not _is_prose(change.path, no, line, src):
                continue
            if moved[line.strip()]:
                moved[line.strip()] -= 1
                continue
            for token in sorted(set(_CLAIM_TOKEN.findall(line))):
                target = stems.get(token)
                if target and target != change.path and target not in changed:
                    hits.append(
                        f"CLAIM\t{change.path}:{no} new comment names "
                        f"{token} ({target}), untouched here: check the "
                        f"claim: {line.strip()[:80]}"
                    )
    hits = sorted(dict.fromkeys(hits))
    lines = [f"diff-claim: {len(diff.changes)} changed path(s) judged"]
    if hits:
        lines += hits
    else:
        lines.append("no new comment names a module this diff did not touch")
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={"changed": len(diff.changes), "findings": len(hits)},
    )


_STALE_TOKEN = re.compile(r"[A-Za-z][\w{}-]*_[\w{}-]+")


def _doc_changed(change: _Change, old_src: str, new_src: str) -> int:
    """New line number of the first changed docstring/help line
    when the change both removed and added prose; else 0 (the
    demo's test)."""
    if change.status != "M" or not change.path.endswith(".py"):
        return 0
    spans = _doc_spans(old_src)
    gone_prose = any(
        any(a <= no <= b for a, b in spans) or "help=" in text
        for no, text in change.removed
    )
    new_prose = [
        no
        for no, text in change.added
        if _is_prose(change.path, no, text, new_src) or "help=" in text
    ]
    return new_prose[0] if gone_prose and new_prose else 0


def _stale_lines(
    owner: str, prose: list, dep: str, text: str, skip: set
) -> list:
    """Lines of an untouched dependent that sit in a paragraph
    naming `owner` and repeat a distinctive token of the owner's
    changed prose (the demo's stale_lines, its token rule and
    paragraph rule intact)."""
    stem, dep_stem = Path(owner).stem, Path(dep).stem
    prose = [
        " ".join(re.findall(r"help=[\"']([^\"']*)[\"']", line))
        if "help=" in line
        else line
        for line in prose
    ]
    toks = {
        token
        for line in prose
        for token in _STALE_TOKEN.findall(line)
        if len(token) >= 6 and token not in skip | {stem, dep_stem}
    }
    if not toks:
        return []
    names = [owner, f"{stem}.py"] + ([stem] if "_" in stem else [])
    out, para = [], []
    for no, line in enumerate(text.splitlines() + [""], 1):
        if line.strip():
            para.append((no, line))
            continue
        if para and any(name in ln for _, ln in para for name in names):
            out += [
                (n, ln.strip())
                for n, ln in para
                if set(_STALE_TOKEN.findall(ln)) & toks
            ]
        para = []
    return out


def diff_stale(
    root: Path, *, range_spec: str | None = None, diff: _Diff | None = None
) -> Found:
    """Untouched dependents repeating changed prose (class: stale).

    When a changed module's docstring or help text changes, the
    dependents that describe it but were not touched may go on
    repeating the old description's words against the new prose:
    a dependent line in a paragraph naming the module that
    repeats a distinctive token of the module's *new* prose is
    reported, so the diff's author can judge whether the
    dependent's sentence still stands. Dependents the same diff
    touched are its own business and are never reported."""
    if diff is None:
        diff = _load_diff(root, range_spec, "diff-stale")
    if isinstance(diff, Found):
        return diff
    stems = set(_module_stems(diff))
    changed = diff.changed_paths
    hits: list[str] = []
    for change in diff.changes:
        if change.status != "M" or not change.path.endswith(".py"):
            continue
        old = diff.old_text(change.old) or ""
        new = diff.new_text(change.path) or ""
        at = _doc_changed(change, old, new)
        if not at:
            continue
        prose = [
            text
            for no, text in change.added
            if _is_prose(change.path, no, text, new) or "help=" in text
        ]
        for dep in sorted(_dependents(diff, change.path) - changed):
            for no, line in _stale_lines(
                change.path, prose, dep, diff.new_text(dep) or "", stems
            ):
                hits.append(
                    f"STALE\t{change.path} docstring/help changed "
                    f"(line {at}); {dep}:{no} (untouched) repeats it: "
                    f"{line[:90]}"
                )
    hits = sorted(dict.fromkeys(hits))
    lines = [f"diff-stale: {len(diff.changes)} changed path(s) judged"]
    if hits:
        lines += hits
    else:
        lines.append(
            "no untouched dependent repeats a changed docstring's words"
        )
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={"changed": len(diff.changes), "findings": len(hits)},
    )
