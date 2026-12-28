"""Per-agent ingress modes (issue #1389): how the system
reads an ingress whose environment it cannot see into.

The standing ingress assumes a readable runtime record: the
reader derives starts, finishes, and deaths from the
substrate (the session files, the heartbeat). An outside
agent on its own machine has no substrate the house can
read — its finishes, when missing, had no agreed reading,
and a death was expected from a path that cannot produce
one. The reported-path-only mode is that ingress's declared
form, stated in its per-agent setup (the deployment's own
declarations, in ``deployment.json``):

    "ingress_modes": {
      "grok-bot": {"mode": "reported-only", "desk": "Grok Bot",
               "declaration": "no readable substrate; reported
               path plus GitHub observed", "stall_after": 1800}
    }

Under the declaration:

- the ingress's own reported events are its record, and
  GitHub's observed movement is the second witness;
- a missing finish reads as a **stall by timer**, marked
  **observed** — never as a death: no died signal is
  expected from such an ingress, and none is inferred;
- the worker-set check (``workerset/``) honours the
  declaration: a declared desk's standing workers are
  judged by the reported comparison alone, never against
  a substrate the ingress declared it does not have.

An agent with no declaration stands in the default mode,
``substrate``: its reads are exactly what they were before
the mode existed. The declaration's own text is the
Author's form, carried verbatim on every record the mode
produces: "no readable substrate; reported path plus
GitHub observed".
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

#: The two modes an ingress stands in. ``substrate`` is the
#: default every undeclared agent reads under; the mode
#: changes nothing for it.
SUBSTRATE = "substrate"
REPORTED_ONLY = "reported-only"
MODES = (SUBSTRATE, REPORTED_ONLY)

#: The declaration's text, in the Author's form: what a
#: reported-path-only ingress's setup states, carried on
#: the records the mode produces so a reader meets the
#: terms where the reading stands.
DECLARATION = ("no readable substrate; reported path plus "
               "GitHub observed")

#: The stall timer's default, in seconds: a reported
#: worker whose last movement stands older than this with
#: no finish reported reads as stalled. The reconciler's
#: own cycle is thirty minutes; a timer below the cycle's
#: grain could never be read, so the default stands at it.
#: A declaration may state its own ``stall_after``.
DEFAULT_STALL_AFTER = 1800.0


@dataclass
class IngressMode:
    """One agent's declared ingress mode, as its per-agent
    setup states it: the agent (its surface name, the name
    the endpoint stamps as its ingress), the desk its
    workers stand under, the mode, the declaration's text,
    and its stall timer."""

    agent: str
    desk: str = ""
    mode: str = SUBSTRATE
    declaration: str = ""
    stall_after: float = DEFAULT_STALL_AFTER

    @property
    def reported_only(self) -> bool:
        return self.mode == REPORTED_ONLY

    def record_dict(self) -> dict:
        return {
            "agent": self.agent, "desk": self.desk,
            "mode": self.mode, "declaration": self.declaration,
            "stall_after": self.stall_after,
        }


def _one(agent: str, raw) -> IngressMode | None:
    """One declaration in either standing form: the bare
    mode name (``"grok": "reported-only"``), or the record
    carrying the desk, the declaration's text, and the
    timer. A mode outside the vocabulary is no declaration
    — the agent stands in the default, and the malformed
    record is the setup's defect to cure, never a guess
    this reader makes."""
    if isinstance(raw, str):
        mode, desk, declaration, stall = raw.strip(), "", "", None
    elif isinstance(raw, dict):
        mode = str(raw.get("mode") or "").strip()
        desk = str(raw.get("desk") or "")
        declaration = str(raw.get("declaration") or "")
        stall = raw.get("stall_after")
    else:
        return None
    if mode not in MODES:
        return None
    if mode == REPORTED_ONLY and not declaration:
        declaration = DECLARATION
    try:
        stall_after = float(stall) if stall is not None \
            else DEFAULT_STALL_AFTER
    except (TypeError, ValueError):
        stall_after = DEFAULT_STALL_AFTER
    return IngressMode(agent=agent, desk=desk, mode=mode,
                       declaration=declaration,
                       stall_after=stall_after)


def modes_from_config(config: dict) -> dict[str, IngressMode]:
    """The declared ingress modes in a deployment's
    configuration (``deployment.json``'s ``ingress_modes``
    record, agent name → declaration). An absent record
    declares nothing: every agent stands in the default."""
    out: dict[str, IngressMode] = {}
    raw = (config or {}).get("ingress_modes") or {}
    if not isinstance(raw, dict):
        return out
    for agent, record in raw.items():
        parsed = _one(str(agent), record)
        if parsed is not None:
            out[parsed.agent] = parsed
    return out


def load_ingress_modes(deployment) -> dict[str, IngressMode]:
    """The declared modes of the deployment standing in a
    directory (its ``deployment.json``), or of a deployment
    configuration already read. A deployment with no
    configuration readable declares nothing."""
    if isinstance(deployment, dict):
        return modes_from_config(deployment)
    path = Path(deployment) / "deployment.json"
    if not path.is_file():
        return {}
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return modes_from_config(config)


def reported_desks(modes: dict[str, IngressMode]) -> set[str]:
    """The desks standing under a reported-path-only
    declaration — the set the worker-set check judges by
    the reported comparison alone. A declaration that names
    no desk covers no desk: the desk is never guessed."""
    return {m.desk for m in modes.values()
            if m.reported_only and m.desk}


def stall_after_by_desk(modes: dict[str, IngressMode]
                        ) -> dict[str, float]:
    """Each reported desk's stall timer, from its
    declaration."""
    return {m.desk: m.stall_after for m in modes.values()
            if m.reported_only and m.desk}
