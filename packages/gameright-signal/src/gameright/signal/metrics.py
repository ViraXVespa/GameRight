"""The measures (the Author's addition 2, 2026-12-17): the
instrumentation the efficiency benchmark will read, shipped with
the core rather than bolted on at benchmark time.

Four measures, stated in the core's own forms:

- **Movement latency** — per event: intake latency
  (``observed_at − occurred_at``, how long movement took to reach
  the journal) and signal latency (``signaled_at − occurred_at``,
  how long it took to reach its receiver). Reported as count /
  mean / p50 / p95 / max, overall and per signal kind.
- **Lost waits** — the reconciler's census (``census.py``), the
  standing measurement: lost waits per repo against open issues.
- **Signal coverage** — signals emitted against the movement that
  called for them, per catalogue kind, under the router's declared
  event→signal mapping (``EXPECTED`` below): a kind the movement
  produced but no signal answered is a coverage hole with a number,
  not an impression.
- **Coordination cost per landing** — per landing (a ``pr.merged``
  event), the events journaled, signals emitted, and actuator
  packets prepared in the segment since the previous landing: what
  the house's coordination machinery carried for that landing.

The benchmark itself is not here — it runs in the programme's
benchmarking phase against the published release. What ships here
is what it will read, computed from the journal and the signal
record, never from anyone's report.
"""

from __future__ import annotations

import statistics

#: The declared mapping: journal event type → the signal kind the
#: movement calls for. Coverage is computed against this table and
#: no other expectation.
EXPECTED = {
    "claim.taken": "claim.taken",
    "worker.started": "worker.started",
    "worker.finished": "worker.finished",
    "worker.heartbeat_missed": "worker.died",
    "pr.opened": "pr.opened",
    "pr.merged": "pr.merged",
    "ci.red": "pr.red",
    "ci.green": "pr.green",
    "ci.wake": "pr.wake",
    "ci.settled": "pr.settled",
    "pr.conflicted": "pr.red",
    "principal.commented": "author.comment",
    "gpu.job_started": "gpu.started",
    "gpu.job_finished": "gpu.finished",
    "gpu.job_failed": "gpu.finished",
    "gpu.job_repeating": "gpu.finished",
    "gpu.tenant_idle": "gpu.finished",
    "gpu.tenant_verification_only": "gpu.queued",
    "gate.changed": "gate.changed",
    "flag.raised": "flag",
    "issue.closed": "proofless",
    "staffing.understaffed": "staffing.understaffed",
}


def _dist(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    ordered = sorted(values)
    return {
        "count": len(values),
        "mean": statistics.fmean(values),
        "p50": statistics.median(values),
        "p95": ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))],
        "max": ordered[-1],
    }


def compute_measures(journal, signals: list, census_result: dict | None = None) -> dict:
    """All four measures over a journal and its signal record.
    ``signals`` are router Signal objects (or their dicts)."""
    read = journal.read()
    events = [event for _seq, event in read.events]
    signal_dicts = [s.to_dict() if hasattr(s, "to_dict") else s for s in signals]

    intake = [ev.observed_at - ev.occurred_at for ev in events]
    signal_latency = [s["signaled_at"] - s["occurred_at"] for s in signal_dicts if s.get("occurred_at")]
    per_kind: dict[str, list[float]] = {}
    for s in signal_dicts:
        if s.get("occurred_at"):
            per_kind.setdefault(s["kind"], []).append(s["signaled_at"] - s["occurred_at"])

    expected_counts: dict[str, int] = {}
    for event in events:
        kind = EXPECTED.get(event.type)
        if kind:
            expected_counts[kind] = expected_counts.get(kind, 0) + 1
    emitted_counts: dict[str, int] = {}
    for s in signal_dicts:
        emitted_counts[s["kind"]] = emitted_counts.get(s["kind"], 0) + 1
    coverage = {}
    for kind, expected in sorted(expected_counts.items()):
        emitted = emitted_counts.get(kind, 0)
        coverage[kind] = {
            "expected": expected,
            "emitted": emitted,
            "coverage": (emitted / expected) if expected else 1.0,
        }

    landings = []
    segment_events = 0
    segment_signals = 0
    segment_packets = 0
    signal_iter = iter(signal_dicts)
    pending_signals = list(signal_dicts)
    consumed = 0
    for event in events:
        segment_events += 1
        while consumed < len(pending_signals) and pending_signals[consumed]["signaled_at"] <= event.observed_at:
            segment_signals += 1
            if pending_signals[consumed].get("packet"):
                segment_packets += 1
            consumed += 1
        if event.type == "pr.merged":
            landings.append({
                "pr": event.refs.get("pr"), "repo": event.repo,
                "events": segment_events, "signals": segment_signals, "packets": segment_packets,
            })
            segment_events = segment_signals = segment_packets = 0
    totals = {
        "landings": len(landings),
        "events_per_landing": (len(events) / len(landings)) if landings else 0.0,
        "signals_per_landing": (len(signal_dicts) / len(landings)) if landings else 0.0,
        "packets_per_landing": (
            sum(1 for s in signal_dicts if s.get("packet")) / len(landings)
        ) if landings else 0.0,
    }

    measures = {
        "movement_latency": {
            "intake": _dist(intake),
            "signal": _dist(signal_latency),
            "signal_by_kind": {kind: _dist(values) for kind, values in sorted(per_kind.items())},
        },
        "signal_coverage": coverage,
        "coordination_cost_per_landing": {"totals": totals, "landings": landings},
    }
    if census_result is not None:
        measures["lost_waits"] = {
            repo: {"open": data["open"], "lost": data["lost"], "carried": data["carried"]}
            for repo, data in census_result.items()
        }
    return measures


def render_measures(measures: dict) -> list[str]:
    lines = ["# Signaling measures (from the journal and the signal record)"]
    latency = measures["movement_latency"]
    for name in ("intake", "signal"):
        dist = latency[name]
        lines.append(
            f"movement latency ({name}): n={dist['count']} mean={dist['mean']:.2f}s "
            f"p50={dist['p50']:.2f}s p95={dist['p95']:.2f}s max={dist['max']:.2f}s"
        )
    if "lost_waits" in measures:
        for repo, data in measures["lost_waits"].items():
            lines.append(f"lost waits: {repo} — {data['lost']} lost of {data['open']} open ({data['carried']} carried)")
    lines.append("signal coverage:")
    for kind, data in measures["signal_coverage"].items():
        lines.append(f"  {kind}: {data['emitted']}/{data['expected']} ({data['coverage']:.0%})")
    totals = measures["coordination_cost_per_landing"]["totals"]
    lines.append(
        f"coordination cost per landing: {totals['events_per_landing']:.1f} events, "
        f"{totals['signals_per_landing']:.1f} signals, {totals['packets_per_landing']:.1f} packets "
        f"over {totals['landings']} landings"
    )
    return lines
