from __future__ import annotations
from ..routestanding import (
    _frame_head,
    _leftover_line,
    _member_leftover_line,
    _placement_leftover_line,
    _route_lines,
    _standing_leftovers,
    _standing_member_leftovers,
    _standing_placement_leftovers,
)


def _rendered_files_drift(root_path, expected, frame_paths, profiles, why, lines, record):
    # The rendered files themselves.
    for rel in sorted(expected):
        path = root_path / rel
        if not path.is_file():
            lines.append(
                f"No file at {rel} under {root_path} — the "
                f"declaration renders it ({why[rel]}). Run "
                "`gameright setup starter` to lay it down. "
                "Nothing was written."
            )
            record("missing", "route-surface-missing")
            continue
        rendered = expected[rel]
        standing_bytes = path.read_bytes()
        if rel in frame_paths:
            profile_name = next(
                profile.name
                for profile in profiles
                if any(path_rel == rel for path_rel, _w in profile.files)
            )
            rendered_head = _frame_head(rendered)
            standing_head = _frame_head(
                standing_bytes.decode("utf-8", errors="replace")
            )
            if standing_head is None:
                lines.append(
                    f"{rel} is declared as the {profile_name} "
                    "profile's incorporation file, but the frame "
                    "the starter lays down is not standing there "
                    "— the file carries no owner-section marker. "
                    "Restore the frame by re-running "
                    "`gameright setup starter --force`, or take "
                    "the file out of the profile's declaration. "
                    "Nothing was written."
                )
                record("drifted", "route-surface-stale")
            elif rendered_head is not None and standing_head == rendered_head:
                lines.append(
                    f"{rel}: the frame's facts head matches the "
                    f"{profile_name} profile's declaration — "
                    "current (the owner section below the marker "
                    "is the project's and is not judged)."
                )
                record("current", "")
            else:
                lines.append(
                    f"{rel}: the frame's facts head differs from "
                    f"what the {profile_name} profile's "
                    "declaration renders (the owner section below "
                    "the marker is the project's and is not "
                    "judged). Bring the head back to the declared "
                    "facts, or change the declaration in "
                    "design/routes.yaml. Nothing was written."
                )
                record("drifted", "route-surface-stale")
            continue
        if standing_bytes == rendered.encode("utf-8"):
            lines.append(
                f"{rel} is what the declaration renders — current."
            )
            record("current", "")
        else:
            lines.append(
                f"{rel} differs from what the declaration "
                "renders: the declaration moved since it was "
                "written, the generating version moved, or the "
                "file was edited by hand. The starter never "
                "overwrites silently — merge by hand, or re-run "
                "`gameright setup starter --force` to replace "
                "it deliberately. Nothing was written."
            )
            record("drifted", "route-surface-stale")
