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
- The range is ``<since>...HEAD``. Once the seat has
  merged current main, its last-gated commit is an
  ancestor of HEAD, so the range is exactly the union
  delta: the seat's own new work and main's whole
  advance over the span. The run reports the delta's
  size and, beside it, how much of the span main's
  side alone moved (``--main``, default
  ``origin/main``) — the two counts that tell the seat
  whether it is re-gating its own change or the
  day's landings.
- The verdict is the umbrella's own: ``prove_diff``
  over the range, its selection, its always-run set
  and its full-trigger defaults standing exactly as
  they stand for any change set. No gate is weakened
  by the scoping — a delta that touches a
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


def _read_marker(root: Path) -> tuple[str, str]:
    """(ref, problem) for the tree's re-gate marker. An
    absent marker is an empty ref and no problem; a
    present one that cannot be read is a problem in
    plain words — never a silent reset."""
    path = _marker_path(root)
    if path is None or not path.is_file():
        return "", ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return "", (
            f"the re-gate marker at {path} cannot be read as its "
            "written shape (a JSON object carrying a ref). Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    if not isinstance(data, dict) or not str(data.get("ref") or ""):
        return "", (
            f"the re-gate marker at {path} carries no ref. Nothing "
            "was run; remove the file or pass --since to re-gate "
            "from a named point."
        )
    return str(data["ref"]), ""


def _ref_resolves(root: Path, ref: str) -> bool:
    code, _out, _err = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return code == 0


def re_gate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright prove re-gate``."""
    root = _root(ctx)
    args = ctx.args
    since = str(getattr(args, "since", "") or "").strip()
    if not since:
        since, problem = _read_marker(root)
        if problem:
            ctx.out.line(problem)
            return "FAIL", {"state": "refused", "error": "marker-unreadable"}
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
    range_spec = f"{since}...HEAD"
    changed = _changed_paths(root, range_spec)
    if changed is None:
        ctx.out.line(
            f"re-gate refused: git could not read the range "
            f"{range_spec!r} in this tree. Nothing was run."
        )
        return "FAIL", {"state": "refused", "error": "range-unreadable"}
    main_ref = str(getattr(args, "main", "") or "origin/main").strip()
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
    )
    found = prove_diff(
        root,
        range_spec=range_spec,
        timeout=int(getattr(args, "timeout", 120) or 120),
        registry=ctx.registry,
        gates=bool(getattr(args, "gates", False)),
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
    marker = _marker_path(root)
    code, head, _err = _git(root, "rev-parse", "HEAD")
    written = False
    if marker is not None and code == 0:
        try:
            marker.write_text(
                json.dumps(
                    {
                        "ref": head.strip(),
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
            written = True
        except OSError:
            written = False
    if written:
        ctx.out.line(
            f"re-gate: marker advanced to {head.strip()} — the next "
            "re-gate asks from there."
        )
    else:
        ctx.out.line(
            "re-gate: the verdict is green but the marker could not "
            "be written; the next re-gate needs --since named again."
        )
    fields["marker_written"] = written
    return found.status, fields
