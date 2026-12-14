"""The signal gate (incorporation slice 1, issue #526).

The approval-gates registry and its check exist
(``gameright.core.statusgates``, issue #518): the
registry is the machine-readable source, and the
check verifies it fresh. What they did not have was a
place on the path of the act they guard. A go-signal —
settled-build, release, shoot, send, publish — was a
prose message main composed, and consulting the
registry was a step main had to remember to take. On
2026-12-13 the trailer shoot's signal went out on a
desk's completion report while the Author's
certification gate stood WAITING; the registry was
seeded afterwards, from the correction.

This command puts the check on the artefact's path:
``gameright status signal --kind <kind> --work <the
work>`` runs the gates read fresh and **prints the
signal text itself**, carrying the gate's citation —
the text main relays is the text the checked path
produced, so there is no unchecked signal to send.
The resolution:

- the registry is read fresh in this run, and the
  gates-check verdict over it is computed from the
  same parse: an unreadable registry is unverified
  and refuses, and a defective one (a malformed entry,
  an unknown state, an uncited release or override)
  refuses outright — a board that cannot be read in
  its own shape cannot be consulted for a signal.
- the named work is matched against every gate's
  title and held work (a case-insensitive substring
  match over the entry's own words; the registry is
  small and kept by hand, and a match the reader
  cannot see coming would be a trap, not a gate).
  Every matching gate must stand RELEASED with its
  releasing event cited, or carry the Author's word
  recorded on its entry as a cited ``Override:``
  field. A matching WAITING or PARKED gate without
  one refuses, naming the gate, its state, and what
  releases it. No matching gate is a pass, stated on
  the signal's face: the registry was read and names
  nothing against the work — the design's honest
  remainder (a gate never entered is invisible to
  every check) is printed, not hidden.

**The override has no caller side.** The verdict on
#526 settled the end-state: no override except the
Author's word, recorded on the entry. This command
takes no override argument and grants none; it reads
the ``Override:`` field the registry entry carries,
and an override that cites nothing is a registry
defect (statusgates names it), not a signal.

**Modes — a declared state, not a code edit.** The
gate's mode is declared in design/status.yaml under
``signal:`` (``mode: shadow`` or ``mode: binding``,
layered top-level / profile like ``gates:``), or
named for one run with ``--mode``. Undeclared, the
mode is **shadow**: the run prints what it would
print or refuse, framed as advice, and passes either
way — main invokes it, compares its verdict against
the signal it was about to send, and the disagreement
is visible in the open. In **binding** mode the
printed text is the signal and a refusal fails the
run: there is no signal text in a refusal's output,
so there is nothing to relay. The design's stop
condition rides on the declaration: two false
refusals in shadow send the mode back to shadow by
editing the config line, never the code.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status signal`` is a **read** — it writes nothing
and moves no watermark; it prints text, and printing
is not a write to any surface the house keeps.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusgates, statuspacket
from .found import Found, _root
from .statuspacket import _iso
from .statusreport import _resolve

# The signal kinds the registry's own header names:
# the go-signals main sends for gated work. The
# vocabulary is closed, like every vocabulary in this
# family — a kind outside it is refused in plain words
# rather than improvised around.
KINDS = ("settled-build", "release", "shoot", "send", "publish")

_WORDING = {
    "settled-build": "the build stands settled; proceed",
    "release": "released to proceed",
    "shoot": "cleared to shoot",
    "send": "cleared to send",
    "publish": "cleared to publish",
}

_WS_RE = re.compile(r"\s+")


def _norm(text: str) -> str:
    return _WS_RE.sub(" ", text or "").strip().lower()


def match_gates(entries: list[dict], work: str) -> list[dict]:
    """The gates the named work resolves against: the
    work string, normalized, found in the gate's title
    or its held work, likewise normalized. Substring
    over the entry's own words — the registry is small,
    hand-kept, and read by the person it gates, so the
    match rule is the one a reader can predict from
    the entry in front of them."""
    needle = _norm(work)
    if not needle:
        return []
    return [
        entry
        for entry in entries
        if needle in _norm(entry["title"])
        or needle in _norm(entry["held_work"] or "")
    ]


def _gate_line(entry: dict) -> str:
    """One matched gate's line on a printed signal:
    its state, and the record the signal stands on —
    the State line for a release, the Override field
    for the Author's recorded word."""
    name = f"Gate {entry['id']} · {entry['title']}"
    if entry["state_word"] == "RELEASED":
        # The State line's own text opens with the word
        # and carries the citation the signal stands on.
        return f"{name} — {entry['state']}"
    return (
        f"{name} — {entry['state_word']}, released for "
        "this signal by the Author's word recorded on "
        f"the entry: {entry['override']}"
    )


def _release_text(entry: dict) -> str:
    """What releases a blocking gate, in its own words:
    its Releases on field where it carries one, else
    its Gate field."""
    return entry["releases_on"] or entry["gate"] or ""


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
