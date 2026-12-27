from __future__ import annotations
from pathlib import Path
from ..found import Found, _git, _missing_root, _root, code_roots, git_stand_down
from .resolve import _source_blockers, _stageable_paths, _surface_digests
from .surfaces import conflicted_paths, surface_for_path, surface_generated


def resolve_merges(root: Path) -> Found:
    """Regenerate every conflicted generated file from the
    merged tree and stage the results (the resolver's act).

    The refusals are the discipline, each named on the file it
    leaves conflicted: a delete against a change, a source
    still conflicted, a render that fails, a regeneration
    that does not settle. Nothing is staged for a refused
    file, and a file no surface owns is never touched. A
    publish-rendered surface's files (GR #2027) are refused
    in their own words: they stand unversioned and render at
    the Pages publish, so a copy standing in a merge is a
    stale instance and its resolution is its removal, not a
    take of either side.
    """
    # Looked up on the facade, where tests patch the render seam.
    from gameright.core import mergeregen

    if not root.is_dir():
        return _missing_root(root, "a tree to resolve generated files in")
    code, out, _err = _git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0 or out.strip() != "true":
        return Found(
            lines=[
                f"{root} is not a git working tree, so there is no "
                "merge in it for the resolver to finish. Nothing "
                "was regenerated or staged."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    conflicts = conflicted_paths(root)
    if conflicts is None:
        return Found(
            lines=[
                "git could not report this tree's conflicts, so "
                "the resolver cannot promise it regenerated the "
                "right files. Nothing was regenerated or staged."
            ],
            status="FAIL",
            fields={"error": "git-status-failed"},
        )
    if not conflicts:
        return Found(
            lines=[
                "No merge conflicts stand in this tree, so there "
                "is nothing to resolve by regeneration."
            ],
            status="PASS",
            fields={"resolved": 0, "refused": 0, "hand": 0},
        )
    declared, problems = surface_generated(root)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, so "
            "no conflict can be named generated or not:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was regenerated or staged.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable"},
        )

    by_surface: dict[str, list[str]] = {}
    hand: list[str] = []
    for rel in sorted(conflicts):
        key = surface_for_path(declared, rel)
        if key is None:
            hand.append(rel)
        else:
            by_surface.setdefault(key, []).append(rel)

    lines: list[str] = []
    resolved: list[str] = []
    refused: list[str] = []

    def refuse(rel: str, reason: str) -> None:
        refused.append(rel)
        lines.append(f"  refused: {rel} — {reason}")

    # The publish-rendered surfaces stand outside the
    # resolver (GR #2027): their outputs stand unversioned,
    # so a copy standing in a merge at all is a stale
    # instance — a leftover committed copy meeting a moved
    # base — and its resolution is its removal, not a take
    # of either side: the surface renders at the Pages
    # publish from the landed tree, and `gameright setup
    # merge-render` renders it on demand in any tree. The
    # resolver never regenerates them in a branch; it
    # refuses in those words and leaves the removal to the
    # person.
    for key in sorted(
        k for k in by_surface if declared[k].placement == "publish"
    ):
        for rel in by_surface.pop(key):
            refuse(
                rel,
                f"the {key} surface renders at the Pages "
                "publish (GR #2027) and its outputs stand "
                "unversioned, so this copy is a stale "
                "instance: remove it rather than taking a "
                "side — the publish renders the surface from "
                "the landed tree, and `gameright setup "
                "merge-render` renders it on demand.",
            )

    # The baselines derivation measures the whole merged tree,
    # so it resolves last, over whatever the other surfaces
    # and the person's own resolutions have settled.
    order = sorted(by_surface, key=lambda key: (key == "baselines", key))
    for key in order:
        surface = declared[key]
        files = by_surface[key]
        # A delete against a change refuses the whole surface:
        # its render rewrites every file it owns, so staging it
        # would silently resurrect the deleted file.
        deleted = [
            rel
            for rel in files
            if 1 in conflicts[rel]
            and (2 in conflicts[rel]) != (3 in conflicts[rel])
        ]
        if deleted:
            for rel in files:
                refuse(
                    rel,
                    "one side of the merge deleted a file of the "
                    f"{key} surface the other side changed "
                    f"({', '.join(deleted)}); whether those files "
                    "should exist is a person's decision, not the "
                    "generator's. Resolve the deletion by hand, "
                    "then run the resolver again.",
                )
            continue
        standing = conflicted_paths(root)
        if standing is None:
            for rel in files:
                refuse(rel, "git stopped reporting the tree's conflicts mid-resolution.")
            continue
        blockers = _source_blockers(surface, standing, set(files))
        if blockers:
            for rel in files:
                refuse(
                    rel,
                    "a source this surface renders from is itself "
                    f"still conflicted ({', '.join(blockers)}); "
                    "regenerating now would bake the half-merged "
                    "source in. Resolve the source by hand, then "
                    "run the resolver again.",
                )
            continue
        code, output = mergeregen.run_surface_render(root, key)
        if code != 0:
            tail = [line for line in output.splitlines() if line.strip()][-3:]
            for rel in files:
                refuse(
                    rel,
                    f"the {key} surface's render failed, so the "
                    "file cannot be regenerated: "
                    + ("; ".join(tail) if tail else "the render said nothing."),
                )
            continue
        first = _surface_digests(root, surface)
        code, output = mergeregen.run_surface_render(root, key)
        second = _surface_digests(root, surface)
        if code != 0 or first != second:
            moved = sorted(
                rel for rel in set(first) | set(second) if first.get(rel) != second.get(rel)
            )
            for rel in files:
                refuse(
                    rel,
                    "the regeneration did not converge — a second "
                    f"render moved {', '.join(moved) or 'the surface'} "
                    "again, so no output of it can be trusted as "
                    "the merged file. The conflict stands.",
                )
            continue
        stage_paths = _stageable_paths(root, surface)
        if stage_paths:
            code, _out, err = _git(root, "add", "-A", "--", *stage_paths)
        else:
            code, err = 0, ""
        if code != 0:
            for rel in files:
                refuse(rel, f"git would not stage the regenerated file: {err.strip()}")
            continue
        settled = conflicted_paths(root) or {}
        for rel in files:
            if rel in settled:
                refuse(rel, "the regenerated file was staged but the conflict stands in the index.")
            else:
                resolved.append(rel)
                lines.append(
                    f"  resolved: {rel} — regenerated from the "
                    f"merged tree (the {key} surface) and staged."
                )

    for rel in hand:
        lines.append(
            f"  by hand: {rel} — no generated surface owns it; "
            "the resolver never touches it."
        )
    fields = {
        "resolved": len(resolved),
        "refused": len(refused),
        "hand": len(hand),
        "resolved_files": ",".join(resolved),
        "refused_files": ",".join(refused),
        "hand_files": ",".join(hand),
    }
    if refused:
        lines.append(
            "The merge still stands stopped on the refused "
            "files above; each names what it waits on."
        )
        return Found(lines=lines, status="FAIL", fields=fields)
    if hand:
        lines.append(
            "Every generated conflict is resolved; the files "
            "listed by hand are the merge's remainder."
        )
        return Found(lines=lines, status="INFO", fields=fields)
    lines.append(
        "Every conflicted file was generated, and every one "
        "is resolved: the merge is ready to commit."
    )
    return Found(lines=lines, status="PASS", fields=fields)
