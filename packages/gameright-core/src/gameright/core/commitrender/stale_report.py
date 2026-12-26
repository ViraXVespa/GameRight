from __future__ import annotations
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down


def _stale_report(lines, stale, verified, untriggered):
    if stale:
        for key, paths in stale.items():
            lines.append(
                f"stale: the {key} surface — its committed "
                "files stand behind their render:"
            )
            lines += [f"  stale: {path}" for path in paths]
        lines.append(
            "CI authors nothing: regenerate at commit time "
            "(the pre-commit hook, `gameright setup hooks`) or "
            "run each surface's render and commit the result, "
            "then verify again. Nothing was written to the "
            "judged tree."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "error": "surfaces-stale",
                "surfaces": ",".join(verified),
                "stale": ",".join(stale),
                "files": ",".join(
                    path for paths in stale.values() for path in paths
                ),
                "untriggered": ",".join(untriggered),
            },
        )
    return None
