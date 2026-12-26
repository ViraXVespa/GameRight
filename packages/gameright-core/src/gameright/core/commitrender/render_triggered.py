from __future__ import annotations
from .. import __version__, contract, mergeregen
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .outside_paths import _invocation, _render_surface


def _render_triggered(top, triggered, declared, board_snapshot, board_dir, claims_ref):
    try:
        for key in triggered:
            surface = declared[key]
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = _render_surface(
                    top,
                    key,
                    board_snapshot=board_snapshot,
                    board_pass=board_pass,
                    claims_ref=claims_ref,
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    lines = [
                        f"`{_invocation(key, claims_ref)}` did not "
                        "succeed, so the commit does not stand. "
                        "Its output ended:"
                    ]
                    lines += [f"  {line}" for line in tail[-5:]]
                    lines.append(
                        "Nothing was staged by the hook; the "
                        "working tree holds whatever the renders "
                        "wrote before the failure."
                    )
                    return ("return", Found(
                        lines=lines,
                        status="FAIL",
                        fields={
                            "error": "render-failed",
                            "surface": key,
                            "surfaces": ",".join(triggered),
                        },
                    ))
                digests.append(mergeregen._surface_digests(top, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines = [
                    "The regeneration did not settle: a second "
                    f"render pass over the tree the first produced "
                    f"changed the {key} surface's files again, so "
                    "the commit does not stand:"
                ]
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then commit again."
                )
                return ("return", Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                    },
                ))
    finally:
        board_dir.cleanup()
    return ("ok", None)
