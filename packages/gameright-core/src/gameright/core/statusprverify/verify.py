from __future__ import annotations
from pathlib import Path
from ..statusprjudge import check_facts, judge, pr_facts
from .reasons import _fail_reason_lines
from .reads import _judged_table, _read_arg
from .serve import _serve_verdict
from .deployment import derived_serve


def _file_verdict(ctx) -> tuple[str, dict]:
    """The file form: the verdict over the connector
    reads named as files (--check-runs, --pr-read;
    --issue-read for the landing's second half). An
    unreadable or misshapen read refuses in plain
    words before any verdict — the command never
    fabricates a verdict over a read it cannot parse."""
    checks_payload, problem = _read_arg(ctx, "check_runs")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    if checks_payload is None:
        ctx.out.line(
            "PR verify refused: no check-runs read is named — pass "
            "--check-runs FILE holding the connector's get_check_runs "
            "read for the PR. The command derives no verdict over "
            "reads it was never handed."
        )
        return "FAIL", {"state": "refused", "error": "no-check-runs-read"}
    pr_payload, problem = _read_arg(ctx, "pr_read")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    issue_payload, problem = _read_arg(ctx, "issue_read")
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "bad-read"}
    found = judge(checks_payload, pr_payload, issue_payload)
    from .. import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(Path.cwd())
    if posture_problem is None and posture.source_control != "github":
        ctx.out.line(
            "posture: this tree's source-control posture is "
            f"{posture.source_control} (recorded in SETUP_NOTES.md); "
            "the verdict judges the saved read handed to it — the "
            "sweep that produces such a read stands down under this "
            "posture (issue #944)."
        )
    for line in _judged_table(checks_payload, pr_payload):
        ctx.out.line(line)
    if found.fields.get("state") == "red":
        for line in _fail_reason_lines(checks_payload, pr_payload):
            ctx.out.line(line)
    for line in found.lines:
        ctx.out.line(line)
    return found.status, dict(found.fields)


def pr_verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-verify``.

    The door is the caller's where the caller names
    one: --serve asks the named serve (issue #1698);
    reads handed with no chain target named are judged
    as handed. Where no door is named, the door is
    derived from the operating surface's enrollment in
    the signal chain (issue #1812): enrolled — a
    deployment stands in the surface's discovery place
    and its serve answers — the verdict is the chain's
    composition at the derived endpoint; not enrolled,
    the file form's verdict over the GitHub reads the
    caller hands, its refusals unchanged. A derived
    verdict's fields carry the derivation's outcome as
    ``enrollment``; a named door's fields stand
    exactly as they stood before the derivation."""
    serve = str(getattr(ctx.args, "serve", "") or "").strip()
    if serve:
        return _serve_verdict(ctx, serve)
    derived = derived_serve()
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    pr_raw = str(getattr(ctx.args, "pr", "") or "").strip()
    checks_named = bool(str(getattr(ctx.args, "check_runs", "") or "").strip())
    if derived is not None and (not checks_named or (repo and pr_raw)):
        status, fields = _serve_verdict(ctx, derived)
        fields["enrollment"] = "enrolled"
        return status, fields
    status, fields = _file_verdict(ctx)
    fields["enrollment"] = "enrolled" if derived is not None else "not-enrolled"
    return status, fields
