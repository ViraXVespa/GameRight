from __future__ import annotations
from .. import cisetup, generategate, mergeregen
from ..commitrender import EXCLUDED_SURFACES, README_REL, _invocation, _render_surface, _run_cli
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down


def _render_declared(top, declared, board_captured, board_extra, board_snapshot, render_snapshot, claims_ref, gate_state, gate_ids, remade, fresh, gated, lines, board_dir):
    try:
        for key, surface in declared.items():
            extras: dict[str, str] = {}
            extra_paths: tuple[str, ...] = ()
            out_paths = tuple(surface.paths)
            if key == "showcase":
                out_paths = tuple(mergeregen._showcase_paths(top))
            if key == "roadmap":
                extra_paths = (README_REL,)
                if board_captured:
                    extras["board"] = board_extra
            if key == "baselines":
                extras["claims-ref"] = claims_ref
            gate_ok = gate_ids is not None and not (
                key == "roadmap" and not board_captured
            )
            if gate_ok:
                assert gate_state is not None and gate_ids is not None
                inputs_now = generategate.surface_inputs(
                    surface, gate_ids, extra_paths
                )
                if generategate.stands(
                    gate_state, key, inputs_now, extras, top, out_paths
                ):
                    gated.append(key)
                    continue
            before = mergeregen._surface_digests(top, surface)
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = _render_surface(
                    top,
                    key,
                    board_snapshot=(
                        render_snapshot if key == "roadmap" else board_snapshot
                    ),
                    board_pass=board_pass,
                    claims_ref=claims_ref if key == "baselines" else None,
                    board_captured=board_captured and key == "roadmap",
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    fail_lines = list(lines)
                    fail_lines.append(
                        f"`{_invocation(key, claims_ref if key == 'baselines' else None)}` "
                        "did not succeed, so the remake does "
                        "not stand. Its output ended:"
                    )
                    fail_lines += [f"  {line}" for line in tail[-5:]]
                    fail_lines.append(
                        "The surfaces already remade stand "
                        "remade in the working tree, unstaged; "
                        "the rest stand as they were. Cure the "
                        "render, then run the act again."
                    )
                    return ("return", Found(
                        lines=fail_lines,
                        status="FAIL",
                        fields={
                            "error": "render-failed",
                            "surface": key,
                            "surfaces": ",".join(declared),
                            "remade": ",".join(remade),
                        },
                    ))
                digests.append(mergeregen._surface_digests(top, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                fail_lines = list(lines)
                fail_lines.append(
                    "The regeneration did not settle: a "
                    f"second render pass over the tree the "
                    f"first produced changed the {key} "
                    "surface's files again:"
                )
                fail_lines += [f"  unsettled: {path}" for path in unsettled]
                fail_lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then run the act again."
                )
                return ("return", Found(
                    lines=fail_lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                        "surfaces": ",".join(declared),
                    },
                ))
            moved = sorted(
                path
                for path in set(before) | set(digests[0])
                if before.get(path) != digests[0].get(path)
            )
            if moved:
                remade[key] = moved
            else:
                fresh.append(key)
            if gate_state is not None:
                ids_after = generategate.tree_file_ids(top)
                if ids_after is not None:
                    gate_ids = ids_after
                    out_after = out_paths
                    if key == "showcase":
                        out_after = tuple(mergeregen._showcase_paths(top))
                    generategate.record(
                        gate_state,
                        key,
                        generategate.surface_inputs(
                            surface, ids_after, extra_paths
                        ),
                        extras,
                        top,
                        out_after,
                    )
                    generategate.save_state(top, gate_state)
    finally:
        board_dir.cleanup()
    return ("ok", None)
