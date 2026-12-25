from __future__ import annotations
from .. import statusactive, statuspacket
from .substrates import _queue_counts


def _judge_board(
    ref: dict, resolution: dict, boards: list[dict]
) -> dict:
    name = ref["name"]
    state = resolution["state"]
    if state == "open":
        return {
            **ref,
            "verdict": "live",
            "note": f"{name} stands open on {resolution['repo']}",
        }
    if state == "spent":
        shape = (
            "merged"
            if resolution["via"] == "pr" and resolution["merged"]
            else "closed"
        )
        return {
            **ref,
            "verdict": "spent",
            "note": (
                f"{name} stands {shape} on {resolution['repo']} "
                "— the named thing finished"
            ),
        }
    if state == "absent":
        return {
            **ref,
            "verdict": "unresolved",
            "note": f"{name} stands on no watched board",
        }
    problem = next(
        (board["problem"] for board in boards if board["problem"]),
        "a board read failed",
    )
    return {
        **ref,
        "verdict": "unverified",
        "note": (
            f"{name} could not be resolved: {problem} — an "
            "unread board leaves the reference unverified, "
            "never absent"
        ),
    }


def _judge_substrate(kind: str, substrate: dict) -> dict:
    """A queue/cron/worker reference's verdict from its
    substrate's read: live when the substrate shows the kind
    standing, not-live when it shows none, unverified when
    there is no substrate to stand on — undeclared, failed,
    or answering in a shape the gate cannot read."""
    base = {"kind": kind, "name": kind}
    command = substrate["command"]
    if not command:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                f"no {kind} substrate is declared in "
                "design/status.yaml (mechanisms:), so the "
                "check cannot stand behind the name"
            ),
        }
    if substrate["output"] is None:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                f"the {kind} substrate ({command}) could not "
                f"be read: {substrate['problem']}"
            ),
        }
    if kind == "queue":
        counts = _queue_counts(substrate["output"])
        if counts is None:
            return {
                **base,
                "verdict": "unverified",
                "note": (
                    f"the queue substrate ({command}) "
                    "answered, but its output names no "
                    "pending/running counts the check can read"
                ),
            }
        pending, running = counts
        if pending + running > 0:
            return {
                **base,
                "verdict": "live",
                "note": (
                    f"the queue substrate ({command}) reports "
                    f"{pending} pending and {running} running"
                ),
            }
        return {
            **base,
            "verdict": "not-live",
            "note": (
                f"the queue substrate ({command}) reports "
                "nothing pending or running"
            ),
        }
    standing = [
        line
        for line in substrate["output"].splitlines()
        if line.strip()
    ]
    if standing:
        return {
            **base,
            "verdict": "live",
            "note": (
                f"the {kind} substrate ({command}) lists "
                f"{len(standing)} standing"
            ),
        }
    return {
        **base,
        "verdict": "not-live",
        "note": (
            f"the {kind} substrate ({command}) lists none "
            "standing"
        ),
    }


def _judge_loop(boards: list[dict]) -> dict:
    """The desk loop's verdict, from the boards themselves:
    live while any watched board carries live work (step 1's
    definition), not-live when every board was read and none
    carries any, unverified when a board's read leaves the
    question open."""
    base = {"kind": "loop", "name": "loop"}
    for board in boards:
        if len(board["open_prs"] or ()) > 0 or (
            board["live_claims"] or 0
        ) > 0:
            return {
                **base,
                "verdict": "live",
                "note": (
                    "live work stands on the watched boards "
                    "(the loop's substrate)"
                ),
            }
    if any(
        board["open_prs"] is None or board["live_claims"] is None
        for board in boards
    ) or not boards:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                "the boards could not all be read, so the "
                "loop's substrate cannot be judged"
            ),
        }
    return {
        **base,
        "verdict": "not-live",
        "note": "no live work stands on any watched board",
    }


def _judge(
    ref: dict,
    boards: list[dict],
    resolutions: dict[tuple[str, int], dict],
    substrates: dict[str, dict],
) -> dict:
    kind = ref["kind"]
    if kind == "board":
        resolution = resolutions[(ref["repo"], ref["number"])]
        return _judge_board(ref, resolution, boards)
    if kind in statuspacket.MECHANISM_KINDS:
        return _judge_substrate(kind, substrates[kind])
    if kind == "loop":
        return _judge_loop(boards)
    return {
        **ref,
        "verdict": "human",
        "note": (
            "the owner is the named mechanism — a person, "
            "not a substrate the check can read"
        ),
    }


def _step_verdict(judged: list[dict]) -> str:
    verdicts = [ref["verdict"] for ref in judged]
    if not verdicts:
        return "bare"
    if "live" in verdicts:
        return "ok"
    if "unverified" in verdicts:
        return "unverified"
    if "human" in verdicts:
        return "human-gated"
    return "dead"


def compute_section(
    steps: list[dict],
    boards: list[dict],
    resolutions: dict[tuple[str, int], dict],
    substrates: dict[str, dict],
    provenance: str,
) -> dict:
    """The packet's ``mechanisms`` section, from the
    checkpoint's parsed steps and the reads gathered for
    them: per step, its context, its text, every reference
    with its verdict and the note behind it, and the step's
    own verdict; per substrate kind, what was declared and
    whether it was read. The section's state is ``sound``
    when every step is ``ok`` or ``human-gated``,
    ``defective`` when any step is ``dead`` or ``bare``,
    ``partial`` when nothing is defective but some step is
    ``unverified``, and ``no-steps`` when the checkpoint
    named no step lines at all."""
    judged_steps: list[dict] = []
    for step in steps:
        judged = [
            _judge(ref, boards, resolutions, substrates)
            for ref in step["references"]
        ]
        judged_steps.append(
            {
                "context": step["context"],
                "text": step["text"],
                "verdict": _step_verdict(judged),
                "references": judged,
            }
        )
    verdicts = [step["verdict"] for step in judged_steps]
    if not judged_steps:
        state = "no-steps"
    elif any(v in ("dead", "bare") for v in verdicts):
        state = "defective"
    elif "unverified" in verdicts:
        state = "partial"
    else:
        state = "sound"
    substrate_states = {}
    for kind, substrate in substrates.items():
        if not substrate["command"]:
            kind_state = "undeclared"
        elif substrate["output"] is None:
            kind_state = "failed"
        else:
            kind_state = "read"
        entry = {"command": substrate["command"], "state": kind_state}
        if substrate["problem"]:
            entry["problem"] = substrate["problem"]
        substrate_states[kind] = entry
    return {
        "state": state,
        "steps": judged_steps,
        "substrates": substrate_states,
        "provenance": provenance,
    }
