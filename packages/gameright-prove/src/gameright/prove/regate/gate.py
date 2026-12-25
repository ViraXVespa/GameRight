from __future__ import annotations
from gameright.core.found import Found, _git, _root
from ..diffprove import _changed_paths, prove_diff
from .marker import _marker_path, _read_marker, _ref_resolves, _resolve, _separation, _write_marker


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
