from __future__ import annotations
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass, task_owners
from .dispatch import build_task


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def task(ctx) -> tuple[str, dict]:
    return _action_result(
        ctx,
        build_task,
        (
            "id", "owner", "title", "status", "needs", "done_when", "resume",
            "section", "body", "body_file", "changelog", "dry_run",
        ),
    )
