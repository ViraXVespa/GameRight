from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root
from gameright.core.mergeregen import _pattern_matches, surface_generated
from .diffmodel import _Diff
from .dependents import _FLAG, _GD_DEF, _GONE_LABELS, _Gone, _PY_DEF, _SKIP_DEFS, _dependents, _folders, _head_defs, _json_keys, _load_diff, _resolves_beside
from .scope import _in_scope


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("drift",)}


def _gones(diff: _Diff) -> list[_Gone]:
    """The nameable things the change set removed."""
    out: list[_Gone] = []
    head_defs: dict[str, set[str]] = {}
    basenames = {p.rsplit("/", 1)[-1] for p in diff.files}
    for change in diff.changes:
        old = diff.old_text(change.old) or ""
        new = "" if change.status == "D" else (diff.new_text(change.path) or "")
        if change.status in ("D", "R"):
            out.append(_Gone("path", change.old, change.path))
            base = change.old.rsplit("/", 1)[-1]
            if base not in basenames and len(base) >= 9:
                out.append(_Gone("path", base, change.path))
        if change.status == "D":
            continue
        if change.path.endswith(".py"):
            for flag in sorted(
                set(_FLAG.findall(old))
                - set(_FLAG.findall(new))
                - set(re.findall(r"--[\w-]+", new))
            ):
                out.append(
                    _Gone("flag", flag, change.path, (change.path, Path(change.path).stem))
                )
        for rx, ext in ((_PY_DEF, ".py"), (_GD_DEF, ".gd")):
            if change.path.endswith(ext):
                if ext not in head_defs:
                    head_defs[ext] = _head_defs(diff, rx, ext)
                removed = (
                    set(rx.findall(old)) - set(rx.findall(new)) - head_defs[ext]
                )
                for name in sorted(removed):
                    if (
                        len(name) >= 4
                        and not name.startswith("_")
                        and name not in _SKIP_DEFS
                    ):
                        out.append(_Gone("def", name, change.path))
        if change.path.endswith(".json"):
            for key in sorted(_json_keys(old) - _json_keys(new)):
                if f'"{key}"' not in new:
                    out.append(_Gone("key", key, change.path))
    return out


def _drift_hits(diff: _Diff, gone: _Gone, allow: set) -> list[str]:
    """The surviving namings of one removed thing, as finding lines."""
    owner, symbol = gone.owner, gone.symbol
    hits: list[str] = []

    def record(path: str, no: int, line: str) -> None:
        if f"{path}|{symbol}" in allow:
            return
        if any(
            "|" in entry
            and entry.rsplit("|", 1)[-1] == symbol
            and entry in line
            for entry in allow
        ):
            # The naming is the confession itself (issue
            # #2019): a line stating an allow entry for this
            # symbol — the ruleset's own text, wherever the
            # list stands — is the exemption declaring
            # itself, not a survivor naming the removed
            # thing, so the judge does not indict its own
            # exemptions. Prose naming the symbol outside
            # an entry stands judged as before.
            return
        hits.append(
            f"DRIFT\t{_GONE_LABELS[gone.what]} {symbol} ({owner}) "
            f"still named at {path}:{no}: {line.strip()[:90]}"
        )

    if gone.what == "path":
        if symbol in diff.files:
            return []
        rx = re.compile(
            rf"(?<![\w.-])(?<![\w.-]/){re.escape(symbol)}(?![\w-])"
        )
        files = set(diff.files)
        folders = _folders(files)
        for path in diff.files:
            if path == owner or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and rx.search(line):
                    if _resolves_beside(files, folders, path, symbol):
                        continue
                    record(path, no, line)
    elif gone.what == "flag":
        for path in diff.files:
            if path == owner or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and any(ctx in line for ctx in gone.ctx):
                    record(path, no, line)
    elif gone.what == "def":
        call = re.compile(rf"(?<![\w])(?:[\w]+\.)?{re.escape(symbol)}\s*\(")
        tick = re.compile(rf"`(?:[\w.]+\.)?{re.escape(symbol)}\b")
        for path in sorted(_dependents(diff, owner)):
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and call.search(line):
                    record(path, no, line)
        for path in diff.files:
            if path == owner or not path.endswith(".md") or not _in_scope(path):
                continue
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if symbol in line and tick.search(line):
                    record(path, no, line)
    elif gone.what == "key":
        quoted = f'"{symbol}"'
        for path in sorted(_dependents(diff, owner)):
            for no, line in enumerate((diff.new_text(path) or "").splitlines(), 1):
                if quoted in line:
                    record(path, no, line)
    return hits


def diff_drift(
    root: Path, *, range_spec: str | None = None, allow: tuple = (),
    diff: _Diff | None = None,
) -> Found:
    """Removed names a surviving file still names (class: drift).

    Judges the change set's removals — paths, functions,
    argparse flags, JSON data keys — against the new tree: a
    removal nothing names is a clean removal; a removal a
    surviving file goes on naming is drift, and each finding
    cites the naming site and its line. ``allow`` carries the
    ruleset's confessed ``file|symbol`` pairs, which are not
    reported — and neither is a line stating such a pair: the
    confession's own text is the exemption declaring itself,
    not a naming (issue #2019). A change set that removed
    nothing nameable is a PASS that says so."""
    if diff is None:
        diff = _load_diff(root, range_spec, "diff-drift")
    if isinstance(diff, Found):
        return diff
    gones = _gones(diff)
    # The generated outputs' exemption (issue #1747, see the
    # module head): a removed path the new tree's declared
    # surfaces own — by declared path or by pattern — was
    # untracked, not removed, and its surviving namings are
    # the producing machinery's own vocabulary. A tree whose
    # surfaces cannot be read declares nothing, and every
    # removal stands judged as before.
    declared, surface_problems = surface_generated(root)
    if not surface_problems and declared:
        owned = [
            (surface.paths, surface.patterns) for surface in declared.values()
        ]

        def _is_generated(path: str) -> bool:
            return any(
                path in paths
                or any(_pattern_matches(pattern, path) for pattern in patterns)
                for paths, patterns in owned
            )

        removed_paths = {
            gone.symbol for gone in gones if gone.what == "path"
        }

        def _exempt(gone: _Gone) -> bool:
            # The removed path itself is what a surface can
            # own: a deletion names it in both fields, and a
            # rename gone carries it as the symbol (its owner
            # is the new path, an authored source). A basename
            # gone is the same removal in shorter dress — it
            # derives from the full-path gone standing beside
            # it — so it is exempt when that removal is.
            if gone.what != "path":
                return False
            if _is_generated(gone.symbol):
                return True
            if "/" not in gone.symbol:
                return any(
                    _is_generated(path)
                    for path in removed_paths
                    if path.rsplit("/", 1)[-1] == gone.symbol
                )
            return False

        gones = [gone for gone in gones if not _exempt(gone)]
    allowed = set(allow)
    hits: list[str] = []
    for gone in gones:
        hits += _drift_hits(diff, gone, allowed)
    hits = sorted(dict.fromkeys(hits))
    lines = [
        f"diff-drift: {len(diff.changes)} changed path(s), "
        f"{len(gones)} removed name(s) judged"
    ]
    if hits:
        lines += hits
    else:
        lines.append("nothing the diff removed is still named in the tree")
    return Found(
        lines=lines,
        status="FAIL" if hits else "PASS",
        fields={
            "changed": len(diff.changes),
            "removed": len(gones),
            "findings": len(hits),
        },
    )


_CLAIM_TOKEN = re.compile(r"\b([a-z][a-z0-9]*_[a-z0-9_]+)\b(?!\.(?!py\b)\w)")
