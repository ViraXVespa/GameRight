"""``gameright prove re-gate``: the delta-scoped
re-gate (issue #1480).

The seat leg's third measured cost: main moves under a
seat — some forty landings in the filing's specimen
day — and each move was answered by re-running the
seat's whole gate set from the top, because nothing
recorded what the seat had last gated at and no one
command answered "what does the delta since then
need?". The re-verification a moved main actually
owes is a function of the delta: the seat's own advance
plus everything main brought in since the last gate,
judged by the same selection the umbrella runs over
any change set.

This command is that answer, kept thin on purpose:

- ``--since`` names the ref the seat last gated at.
  Without one, the command reads its own marker — a
  per-tree state file in the tree's git directory
  (``gameright-regates.json``), written only by a
  green re-gate — and a seat with neither is refused
  in plain words, naming the remedy. A marker that
  cannot be read is a refusal, never a silent reset:
  resetting would quietly widen the next re-gate to
  the whole tree, the wholesale habit this retires.
- The marker carries two points: the last-gated head
  and the main-side point it was gated against. With
  both standing, the delta since the marker separates
  into the branch's own advance, main's advance, and
  the intersection — the paths main's advance shares
  with the branch's own change, with the
  gate-sensitive shared surfaces (the changelog
  fragments under ``changelog/unreleased/`` and the
  growth ledgers, ``design/baseline-growth.json`` and
  ``design/baseline-growth.d/``) counted as
  intersecting whenever main's advance touches them.
  Base-side material is the base's own, judged at its
  landing; the delta judgment never reads it as the
  branch's change (issue #1544).
- A delta that is main-side only and disjoint — a
  merge-up that touched nothing the branch changed
  and no shared surface — needs no run at all: the
  marker's verdict carries, the marker advances to
  the new head and the new main point, and the
  re-gate answers in seconds. The byte-identical
  delta is this carry's degenerate case, not a
  separate condition. Any other delta is judged by
  the umbrella over the branch-side span — the same
  ``<main>...HEAD`` span the PR-range check reads —
  with its selection scoped to the branch's own
  advance plus the intersection, and the run says so,
  naming the counts and any shared surface hit.
- A span that cannot be separated — a marker with no
  main point (one written before this form), a main
  point the current main does not descend from, a
  main not yet merged into HEAD — falls back to the
  union range ``<since>...HEAD`` for that run, named
  as the fallback it is; a green verdict writes the
  main point the next run separates against.
- The verdict is the umbrella's own: ``prove_diff``
  over the span, its selection, its always-run set
  and its full-trigger defaults standing exactly as
  they stand for any change set. No gate is weakened
  by the scoping — a scoped path that touches a
  full-trigger surface selects the whole suite, the
  safe default the selection already carries. What
  the re-gate scopes is the *question*, never the
  standard.
- On a green verdict the marker advances to HEAD.
  On red it does not move, and says so: the next
  re-gate re-asks from the same point.

MCP classification (see ``gameright.core.mcp.ACCESS``):
the umbrella's own — a run executes the selected
checks and records their verdicts in the tree's
ledger, as ``prove prove`` does.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from gameright.core.found import Found, _git, _root

from .diffprove import _changed_paths, prove_diff

MARKER_NAME = "gameright-regates.json"


def _marker_path(root: Path) -> Path | None:
    code, out, _err = _git(root, "rev-parse", "--git-path", MARKER_NAME)
    if code != 0:
        return None
    path = Path(out.strip())
    return path if path.is_absolute() else root / path


def _read_marker(root: Path) -> tuple[str, str, str]:
    """(ref, main, problem) for the tree's re-gate marker.
    An absent marker is empty points and no problem; a
    present one that cannot be read is a problem in
    plain words — never a silent reset. A marker written
    before the main point was recorded carries an empty
    main: readable, but its span cannot be separated."""
    path = _marker_path(root)
    if path is None or not path.is_file():
        return "", "", ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return "", "", (
            f"the re-gate marker at {path} cannot be read as its "
            "written shape (a JSON object carrying a ref). Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    if not isinstance(data, dict) or not str(data.get("ref") or ""):
        return "", "", (
            f"the re-gate marker at {path} carries no ref. Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    return str(data["ref"]), str(data.get("main") or ""), ""


def _write_marker(root: Path, head: str, main: str, range_spec: str) -> bool:
    """Advance the marker to a green verdict's head, with
    the main point the verdict was gated against. A failed
    write returns False and the caller says so — the
    verdict stands, the next run simply re-earns the
    scoping."""
    marker = _marker_path(root)
    if marker is None:
        return False
    try:
        marker.write_text(
            json.dumps(
                {
                    "ref": head,
                    "main": main,
                    "at": datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    "range": range_spec,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    except OSError:
        return False
    return True


SHARED_PREFIXES = ("changelog/unreleased/", "design/baseline-growth.d/")
SHARED_FILES = ("design/baseline-growth.json",)


def _is_shared(path: str) -> bool:
    """A gate-sensitive shared surface (issue #1544): a
    surface every change writes into the same pool — the
    changelog fragments and the growth ledgers — so a
    main advance that touches one intersects every
    standing branch, whatever its own change names."""
    return path in SHARED_FILES or path.startswith(SHARED_PREFIXES)


def separate(
    delta: list[str], main_paths: list[str], branch_paths: list[str]
) -> tuple[list[str], list[str], list[str]]:
    """The delta's separation (issue #1544), from the three
    path sets alone: (the branch's own advance, the
    intersection, the shared surfaces main's advance
    touched). The branch's advance is what the delta
    holds that main's advance does not explain; the
    intersection is what main's advance shares with the
    branch's own change — its standing span against
    current main — plus every shared surface main
    touched, which intersects by construction."""
    main_set = set(main_paths)
    shared = sorted(path for path in main_set if _is_shared(path))
    intersection = sorted((main_set & set(branch_paths)) | set(shared))
    advance = sorted(set(delta) - main_set)
    return advance, intersection, shared


def _resolve(root: Path, ref: str) -> str:
    if not ref:
        return ""
    code, out, _err = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return out.strip() if code == 0 else ""


def _is_ancestor(root: Path, ancestor: str, head: str) -> bool:
    code, _out, _err = _git(root, "merge-base", "--is-ancestor", ancestor, head)
    return code == 0


def _ref_resolves(root: Path, ref: str) -> bool:
    code, _out, _err = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return code == 0


def _separation(
    root: Path,
    since: str,
    marker_main: str,
    main_ref: str,
    head: str,
) -> tuple[list[str], list[str], list[str], list[str]] | None:
    """The delta's separation, or None when it cannot
    stand: the marker's main point must resolve and
    descend into the current main, the current main must
    stand merged into HEAD, and every path set must
    read. Returns (delta, advance, intersection, shared)
    — see `separate` for the sets' meanings."""
    main_sha = _resolve(root, main_ref)
    if not marker_main or not main_sha:
        return None
    if not _is_ancestor(root, marker_main, main_sha):
        return None
    if not _is_ancestor(root, main_sha, head):
        return None
    if not _is_ancestor(root, since, head):
        return None
    delta = _changed_paths(root, f"{since}...HEAD")
    main_paths = _changed_paths(root, f"{marker_main}..{main_sha}")
    branch_paths = _changed_paths(root, f"{main_ref}...HEAD")
    if delta is None or main_paths is None or branch_paths is None:
        return None
    advance, intersection, shared = separate(delta, main_paths, branch_paths)
    return delta, advance, intersection, shared


def re_gate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright prove re-gate``."""
    root = _root(ctx)
    args = ctx.args
    since = str(getattr(args, "since", "") or "").strip()
    marker_main = ""
    if not since:
        since, marker_main, problem = _read_marker(root)
        if problem:
            ctx.out.line(problem)
            return "FAIL", {"state": "refused", "error": "marker-unreadable"}
    else:
        # A --since naming the marker's own point separates
        # against the marker's main point; any other --since
        # is a named point with no main point recorded, and
        # its run is the union form below.
        ref, main_point, problem = _read_marker(root)
        if not problem and ref and _resolve(root, since) == _resolve(root, ref):
            marker_main = main_point
    if not since:
        ctx.out.line(
            "re-gate refused: no --since names the last-gated ref, and "
            "no re-gate marker stands in this tree. Pass --since <ref> "
            "for the first re-gate; a green run writes the marker the "
            "next one reads."
        )
        return "FAIL", {"state": "refused", "error": "no-since"}
    if not _ref_resolves(root, since):
        ctx.out.line(
            f"re-gate refused: git cannot resolve --since {since!r} to "
            "a commit in this tree. Nothing was run."
        )
        return "FAIL", {"state": "refused", "error": "bad-since"}
    main_ref = str(getattr(args, "main", "") or "origin/main").strip()
    head = _resolve(root, "HEAD")
    timeout = int(getattr(args, "timeout", 120) or 120)
    gates = bool(getattr(args, "gates", False))

    separated = None
    if marker_main and head:
        separated = _separation(root, since, marker_main, main_ref, head)
    if separated is not None:
        delta, advance, intersection, shared = separated
        main_sha = _resolve(root, main_ref)
        # main's advance over the span: the delta paths it
        # explains, counted from the separation itself.
        main_paths_count = len(set(delta) - set(advance))
        if not advance and not intersection:
            ctx.out.line(
                f"re-gate: the delta since {since} is main-side only — "
                f"{len(delta)} changed path(s), every one of them "
                f"main's own advance over the span, none touching the "
                f"branch's own change and no shared surface among "
                "them. The green verdict at "
                f"{since} carries; no run is owed (issue #1544)."
            )
            written = _write_marker(root, head, main_sha, "carried")
            if written:
                ctx.out.line(
                    f"re-gate: marker advanced to {head} — the next "
                    "re-gate asks from there."
                )
            else:
                ctx.out.line(
                    "re-gate: the verdict carries but the marker "
                    "could not be written; the next re-gate needs "
                    "--since named again."
                )
            return "PASS", {
                "state": "carried",
                "carried": True,
                "since": since,
                "range": "carried",
                "changed": len(delta),
                "main_changed": main_paths_count,
                "branch_changed": 0,
                "intersection": 0,
                "marker_written": written,
            }
        scope = sorted(set(advance) | set(intersection))
        range_spec = f"{main_ref}...HEAD"
        ctx.out.line(
            f"re-gate: the delta since {since} separates — "
            f"{len(delta)} changed path(s): the branch's own advance "
            f"{len(advance)}, main's advance {main_paths_count}, the "
            f"intersection {len(intersection)}"
            + (
                f" (shared surface(s) main touched: "
                f"{', '.join(shared)})"
                if shared
                else ")"
            )
            + f". The judgment scopes to the {len(scope)} branch-side "
            f"path(s) over the branch-side span {range_spec} — the "
            "span the PR-range check reads; base-side material is "
            "the base's own, judged at its landing (issue #1544)."
        )
        found = prove_diff(
            root,
            range_spec=range_spec,
            timeout=timeout,
            registry=ctx.registry,
            gates=gates,
            scope_paths=scope,
        )
        ctx.out.extend(found.lines)
        fields = dict(found.fields)
        fields.update(
            {
                "since": since,
                "range": range_spec,
                "changed": len(delta),
                "main_changed": main_paths_count,
                "branch_changed": len(advance),
                "intersection": len(intersection),
                "scope": len(scope),
            }
        )
        if found.status != "PASS":
            ctx.out.line(
                "re-gate: the marker does not advance on a red "
                f"verdict — the next re-gate re-asks from {since}."
            )
            fields["marker_written"] = False
            return found.status, fields
        written = _write_marker(root, head, main_sha, range_spec)
        if written:
            ctx.out.line(
                f"re-gate: marker advanced to {head} — the next "
                "re-gate asks from there."
            )
        else:
            ctx.out.line(
                "re-gate: the verdict is green but the marker could "
                "not be written; the next re-gate needs --since "
                "named again."
            )
        fields["marker_written"] = written
        return found.status, fields

    range_spec = f"{since}...HEAD"
    changed = _changed_paths(root, range_spec)
    if changed is None:
        ctx.out.line(
            f"re-gate refused: git could not read the range "
            f"{range_spec!r} in this tree. Nothing was run."
        )
        return "FAIL", {"state": "refused", "error": "range-unreadable"}
    main_changed = _changed_paths(root, f"{since}...{main_ref}")
    ctx.out.line(
        f"re-gate: the delta since {since} — {len(changed)} changed "
        f"path(s) in {range_spec}"
        + (
            f"; main's side ({main_ref}) moved {len(main_changed)} "
            "path(s) over the same span"
            if main_changed is not None
            else f"; the main-side count is unread ({main_ref} does "
            "not resolve here), the verdict does not rest on it"
        )
        + (
            "; the span cannot be separated (no main point stands "
            "for the marker, or main has not merged into HEAD), so "
            "this run judges the union range — a green verdict "
            "writes the main point the next run separates against "
            "(issue #1544)."
            if marker_main
            or (_marker_path(root) is not None
                and _marker_path(root).is_file())
            else ""
        )
    )
    found = prove_diff(
        root,
        range_spec=range_spec,
        timeout=timeout,
        registry=ctx.registry,
        gates=gates,
    )
    ctx.out.extend(found.lines)
    fields = dict(found.fields)
    fields.update(
        {
            "since": since,
            "range": range_spec,
            "changed": len(changed),
            "main_changed": (
                len(main_changed) if main_changed is not None else ""
            ),
        }
    )
    if found.status != "PASS":
        ctx.out.line(
            "re-gate: the marker does not advance on a red verdict — "
            f"the next re-gate re-asks from {since}."
        )
        fields["marker_written"] = False
        return found.status, fields
    written = _write_marker(root, head, _resolve(root, main_ref), range_spec)
    if written:
        ctx.out.line(
            f"re-gate: marker advanced to {head} — the next "
            "re-gate asks from there."
        )
    else:
        ctx.out.line(
            "re-gate: the verdict is green but the marker could not "
            "be written; the next re-gate needs --since named again."
        )
    fields["marker_written"] = written
    return found.status, fields
