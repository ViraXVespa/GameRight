from __future__ import annotations
from datetime import datetime
from pathlib import Path
from .. import (
    statusactive,
    statusclaims,
    statusgauges,
    statusmechanism,
    statuspacket,
    statustool,
)
from ..found import Found, _root
from .doors import _display
from .render import _render
from .parse import parse_active_work, parse_bullets


def _resolve(root: Path, raw: str) -> Path:
    """A configured path as the packet resolves its checkouts:
    ``~`` expanded, a relative path standing on the root."""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def _refusal(
    requester: str, error: str, line: str
) -> tuple[Found, None]:
    return Found(
        lines=[line], status="FAIL",
        fields={"requester": requester, "error": error},
    ), None


def build_report(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    mode_override: str = "",
    read_override: str = "",
    now: datetime | None = None,
) -> tuple[Found, str | None]:
    """Build one report over the resolved watch. Returns
    (Found, report text) — the text is None when the run refused.

    The input files are validated before the packet is
    generated, so a broken checkpoint or bullets file never
    consumes a delta window; the state the render measures from
    (the roadmap memory) is read before generation, because
    generation advances it."""
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            requester, "bad-config",
            "\n".join(problems + ["Nothing was written."]),
        )
    _marks, memory, problem = statuspacket.load_state(root)
    if problem:
        return _refusal(requester, "bad-state", problem)
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, mode_override, read_override
    )
    if not watch.checkpoint:
        return _refusal(
            requester, "no-checkpoint",
            "no checkpoint is configured for this watch: "
            "status report lifts Active Work from the driver "
            "checkpoint's machine-lifted block, and no path is "
            "named. Declare checkpoint: in design/status.yaml "
            "(the requester's profile, or the top level). "
            "Nothing was written.",
        )
    checkpoint_path = _resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} is "
            "not a file. Nothing was written.",
        )
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _refusal(
            requester, "checkpoint-missing",
            f"the configured checkpoint {checkpoint_path} "
            "cannot be read as UTF-8 text. Nothing was written.",
        )
    entries, problem = parse_active_work(checkpoint_text)
    if problem:
        return _refusal(
            requester, "bad-checkpoint",
            problem.rstrip(".") + ". Nothing was written.",
        )
    # The mechanism gate's input (issue #505): the same
    # checkpoint's next-step lines, parsed here — the parse
    # never refuses, because a checkpoint naming no step
    # lines is the gate's own named state (no-steps), stated
    # in the packet and the report, not a broken input.
    steps = statusmechanism.parse_next_steps(checkpoint_text)
    bullets: dict[str, list[str]] = {}
    if watch.bullets:
        bullets_path = _resolve(root, watch.bullets)
        if bullets_path.is_file():
            try:
                bullets_text = bullets_path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                return _refusal(
                    requester, "bad-bullets",
                    f"the configured bullets file {bullets_path} "
                    "cannot be read as UTF-8 text. Nothing was "
                    "written.",
                )
            bullets, problem = parse_bullets(
                bullets_text, {_display(repo) for repo in watch.repos}
            )
            if problem:
                return _refusal(
                    requester, "bad-bullets",
                    problem.rstrip(".") + ". Nothing was written.",
                )
    prior = memory.get(watch.requester, {})
    found, packet = statuspacket.build_packet(
        root,
        requester=requester,
        repos_override=repos_override,
        mode_override=mode_override,
        read_override=read_override,
        now=now,
        active_work=entries,
        next_steps=steps,
        claims_ledger=True,
        gauges=True,
    )
    if packet is None or found.status == "FAIL":
        return found, None
    lines, problem = _render(packet, entries, bullets, prior)
    if problem:
        return _refusal(requester, "unsourced-field", problem)
    text = "\n".join(lines) + "\n"
    fields = {
        "requester": watch.requester,
        "repos": len(packet["repos"]),
        "active": len(entries),
        "packet": found.fields.get("packet", ""),
    }
    active = packet.get("active_work")
    if active:
        # The render stands — the mismatch is printed on it,
        # in the Active Work area — and the run's fields carry
        # the check's state so a caller can gate on it without
        # reading the text.
        fields["active_check"] = active["state"]
        fields["active_problems"] = sum(
            1
            for stream in active["streams"]
            if stream["verdict"] in (
                "named-not-live", "live-not-named", "named-not-watched",
            )
        )
    mechanisms = packet.get("mechanisms")
    if mechanisms:
        # The same carriage for the mechanism gate (issue
        # #505): the render stands, the verdicts print on it,
        # and the fields carry its state and defect count.
        fields["mechanism_check"] = mechanisms["state"]
        fields["mechanism_problems"] = sum(
            1
            for step in mechanisms["steps"]
            if step["verdict"] in ("dead", "bare")
        )
    claims = packet.get("claims")
    if claims:
        # The same carriage for the claims ledger (issue
        # #508): the render stands, the verdicts print on
        # it, and the fields carry its state and its
        # collision, lapse and release counts.
        fields["claims_check"] = claims["state"]
        fields["claims_collisions"] = claims["counts"]["collisions"]
        fields["claims_lapsed"] = claims["counts"]["lapsed"]
        fields["claims_released"] = claims["counts"]["released"]
    gauges = packet.get("gauges")
    if gauges:
        # The same carriage for the gauges (issue #511):
        # the render stands, the verdicts print on it, and
        # the fields carry its state and its divergence
        # and unmeasured counts.
        fields["gauges_check"] = gauges["state"]
        fields["gauges_diverged"] = gauges["counts"]["diverged"]
        fields["gauges_unmeasured"] = gauges["counts"]["unmeasured"]
    return Found(lines=lines, status="PASS", fields=fields), text


def report(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status report``."""
    found, _text = build_report(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
        mode_override=str(getattr(ctx.args, "mode", "") or ""),
        read_override=str(getattr(ctx.args, "read", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
