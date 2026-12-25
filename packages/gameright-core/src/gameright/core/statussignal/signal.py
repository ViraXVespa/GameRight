from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusgates, statuspacket
from ..found import Found, _root
from ..statuspacket import _iso
from ..statusreport import _resolve
from .gates import KINDS, _WORDING, _gate_line, _release_text, match_gates


def run_signal(
    registry_path: Path,
    kind: str,
    work: str,
    mode: str,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, detail) for one signal run over one
    registry. The registry is read fresh here; the
    gates-check section is computed from the same text
    this run resolves against, so the board's verdict
    and the signal's can never stand on different
    parses. Nothing is written in any mode."""
    moment = now if now is not None else datetime.now(timezone.utc)
    registry = str(registry_path)
    binding = mode == "binding"
    entries: list[dict] = []
    if not registry_path.is_file():
        section = statusgates.unverified_section(
            registry, "the path is not a file", moment
        )
    else:
        try:
            text = registry_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = statusgates.unverified_section(
                registry,
                "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            entries = statusgates.parse_registry(text)
            section = statusgates.compute_section(
                entries, registry, moment
            )
    provenance = (
        f"registry read fresh from {registry} at "
        f"{_iso(moment)}; the gates-check verdict and "
        "this resolution stand on that one read"
    )
    matched = (
        match_gates(entries, work)
        if section["state"] == "sound"
        else []
    )
    blockers = [
        entry
        for entry in matched
        if entry["state_word"] in ("WAITING", "PARKED")
        and not entry["override_cited"]
    ]
    refused = section["state"] != "sound" or bool(blockers)

    signal_lines: list[str] = []
    refusal_lines: list[str] = []
    if section["state"] == "unverified":
        refusal_lines.append(
            f"Signal refused — the approval-gates registry "
            f"at {registry} could not be read "
            f"({section['problem']}), so no gate can be "
            "consulted and no signal stands on this run."
        )
    elif section["state"] != "sound":
        refusal_lines.append(
            "Signal refused — the approval-gates registry "
            "itself is defective, and a defective board "
            "cannot be consulted for a signal:"
        )
        refusal_lines.extend(statusgates.section_lines(section))
    elif blockers:
        for entry in blockers:
            refusal_lines.append(
                f"Signal refused — gate {entry['id']} · "
                f"{entry['title']} stands "
                f"{entry['state_word']}: "
                f"{_release_text(entry)} No signal text is "
                "printed; there is nothing to relay."
            )
    else:
        signal_lines.append(
            f"{kind} signal — {work}: {_WORDING[kind]}."
        )
        if matched:
            signal_lines.extend(_gate_line(e) for e in matched)
        else:
            signal_lines.append(
                "No gate in the registry names this work — "
                "the registry was read fresh and names "
                "nothing against it."
            )
        signal_lines.append(f"Provenance: {provenance}.")

    if binding:
        lines = refusal_lines if refused else signal_lines
        status = "FAIL" if refused else "PASS"
    else:
        frame = (
            f"Shadow signal check — {kind} for {work}: "
            "the gate is in shadow mode, so this verdict "
            "is advice and binds nothing."
        )
        body = refusal_lines if refused else signal_lines
        verb = "would refuse" if refused else "would print"
        lines = [frame, f"The gate {verb}:"] + body
        status = "PASS"
    fields = {
        "kind": kind,
        "work": work,
        "mode": mode,
        "verdict": "refused" if refused else "signal",
        "registry_state": section["state"],
        "matched": len(matched),
        "blocking": len(blockers),
        "registry": registry,
    }
    detail = {
        "section": section,
        "matched": matched,
        "blockers": blockers,
        "refused": refused,
    }
    return Found(lines=lines, status=status, fields=fields), detail


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def signal(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status signal``."""
    args = ctx.args
    kind = str(getattr(args, "kind", "") or "").strip()
    work = str(getattr(args, "work", "") or "").strip()
    if not kind or not work:
        return _refusal(
            ctx,
            [
                "status signal needs both --kind and --work: "
                "the kind of signal (one of "
                f"{', '.join(KINDS)}) and the work it "
                "releases, named as the registry's entries "
                "name it. Nothing was read and no signal "
                "was printed."
            ],
            "missing-signal-target",
        )
    if kind not in KINDS:
        return _refusal(
            ctx,
            [
                f"status signal: kind {kind!r} is not a "
                "signal kind — the kinds are "
                f"{', '.join(KINDS)}, the go-signals the "
                "registry's header names. Nothing was read "
                "and no signal was printed."
            ],
            "unknown-kind",
        )
    mode_arg = str(getattr(args, "mode", "") or "").strip()
    if mode_arg and mode_arg not in statuspacket.SIGNAL_MODES:
        return _refusal(
            ctx,
            [
                f"status signal: mode {mode_arg!r} is not "
                "a signal mode — the modes are "
                f"{' and '.join(statuspacket.SIGNAL_MODES)}: "
                "shadow advises and never binds, binding "
                "makes the printed text the signal. "
                "Nothing was read and no signal was printed."
            ],
            "bad-mode",
        )
    registry_arg = str(getattr(args, "registry", "") or "")
    if registry_arg:
        # The registry is the run's only input (the
        # gates-check discipline): the config is not
        # loaded, so the mode is the run's --mode or
        # the shadow default.
        found, _detail = run_signal(
            Path(registry_arg).expanduser(),
            kind,
            work,
            mode_arg or statuspacket.DEFAULT_SIGNAL_MODE,
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The signal did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.gates or statusgates.REGISTRY_REL
    mode = (
        mode_arg
        or watch.signal_mode
        or statuspacket.DEFAULT_SIGNAL_MODE
    )
    found, _detail = run_signal(
        _resolve(root, declared), kind, work, mode
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
