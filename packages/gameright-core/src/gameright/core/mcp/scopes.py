"""The protocol units' tool scopes: the MCP
registration's data (GR #3059; design statements
109 and 132, §2.5).

Each unit's tool set is declared with the unit —
the design database's protocol_tools population is
the corpus statement of these sets, in the form
the unit's text states them; this module is their
machine form for the MCP surface: per unit, the
registry commands in its set, named outright or
granted by group where the unit's set is a whole
terrain (Implement's — the command catalogue's
standing tools, for the terrain). The server reads
this data at a session's registration: the
reported step's set, plus the substrate, is the
session's configuration.

Universal substrate tools are not unit-scoped
(statement 132): the discovery family — every
group's about, the status orient, the flow's step
and check reads — stands in every registered
session's set, named once here rather than
repeated per unit. (The corpus's own substrate
naming — the shell, the file reads and writes, the
GitHub route — is the agent surface's substrate;
this set is the MCP surface's analogue: what a
session needs to find and read its own surface.)

A command no unit's set names and the substrate
does not carry stands unscoped: served to a
session that has registered no step, and refused
under a registration, with the record carrying
the command's declared units (here, none) beside
the reported step — the two facts the honing
programme weighs a finding on.
"""
from __future__ import annotations

#: The ten letters, in the notation's canonical
#: order (DUCTAPE RIG).
UNITS = ("D", "U", "C", "T", "A", "P", "E", "R",
         "I", "G")

UNIT_NAMES = {
    "D": "Document", "U": "Understand",
    "C": "Census", "T": "Triage", "A": "Audit",
    "P": "Prove", "E": "Estimate", "R": "Report",
    "I": "Implement", "G": "Gather",
}

#: The substrate: served under every registration.
SUBSTRATE = (
    "look about", "prove about", "lint about",
    "shot about", "media about", "img about",
    "ship about", "doc about", "setup about",
    "status about", "flow about", "watch about",
    "sweep about", "signal about", "slice about",
    "status orient", "flow steps", "flow check",
)

#: Each unit's set: ``commands`` named outright,
#: ``groups`` granted whole. Authored from
#: protocol_tools' declared sets (the population
#: GR #3056 stood in the design database), in the
#: form each unit's text states its tools.
SCOPES: dict[str, dict[str, tuple[str, ...]]] = {
    "D": {
        "commands": (
            "doc design-note", "doc design-fold",
            "doc design-render", "doc design-fact",
            "doc design-cross",
        ),
        "groups": (),
    },
    "U": {
        "commands": (
            "slice expand", "slice adjust",
            "slice plan", "slice references",
            "flow understand", "look context",
            "look summary", "look xref", "look func",
            "look route", "look stat", "look changed",
            "look output", "look facade",
            "doc code-map", "signal read",
        ),
        "groups": (),
    },
    "C": {
        "commands": (
            "doc code-map", "doc drift", "doc roadmap",
            "signal census", "status issue-file",
            "status rows-check", "look context",
            "look summary", "look xref", "look func",
            "look route", "look stat", "look changed",
            "look output", "look facade",
            "look scenes", "look scripts",
        ),
        "groups": (),
    },
    "T": {
        "commands": (
            "status issue-sort", "status issue-route",
            "status rows-check", "status claims-check",
            "status closure-sweep",
            "status decisions-check",
            "status dispatch", "status dispatch-check",
            "watch reconcile", "watch reconcile-act",
            "watch reconcile-course",
            "watch label-check",
            "signal board-reconcile",
        ),
        "groups": (),
    },
    "A": {
        "commands": (
            "status issue-file",
            "status friction-scrape", "status probe",
            "look output", "look stat", "look changed",
            "signal read", "signal observe",
            "sweep read-back",
        ),
        "groups": (),
    },
    "P": {
        "commands": (
            "status pr-verify", "status pr-submit",
        ),
        "groups": ("prove",),
    },
    "E": {
        "commands": (
            "signal worktrees", "status figures-check",
            "status cluster-report", "look stat",
            "look changed",
        ),
        "groups": (),
    },
    "R": {
        "commands": (
            "status issue-file", "look output",
            "signal read", "signal observe",
            "status probe", "status record-append",
        ),
        "groups": (),
    },
    "I": {
        "commands": (
            "flow implement", "slice commit",
            "slice open", "slice start", "slice py",
            "slice adjust", "slice expand",
            "slice handoff", "lint blanks",
            "lint hostify", "lint move",
            "lint pysplit", "lint requal", "lint split",
            "setup merge-render", "setup generate",
            "setup consolidate", "doc patch",
            "doc code-map", "doc new",
        ),
        "groups": (
            "look", "shot", "media", "img", "ship",
            "bench",
        ),
    },
    "G": {
        "commands": (
            "slice gather-pick", "slice expand",
            "slice plan", "flow gather",
            "status bullets-gather", "look context",
            "look summary", "doc code-map",
        ),
        "groups": (),
    },
}


def unit_commands(registry, letter: str) -> set[str]:
    """One unit's declared set, expanded against the
    registry: its named commands that stand in the
    registry, plus every command of its granted
    groups."""
    scope = SCOPES[letter]
    out = set(scope["commands"])
    for group in scope["groups"]:
        out.update(c.id for c in registry.commands(group))
    return {
        cid for cid in out
        if _stands(registry, cid)
    }


def substrate_commands(registry) -> set[str]:
    """The substrate set, as it stands in the
    registry."""
    return {
        cid for cid in SUBSTRATE
        if _stands(registry, cid)
    }


def effective_commands(registry, letter: str) -> set[str]:
    """A registered session's configuration: the
    reported unit's set plus the substrate."""
    return unit_commands(registry, letter) | substrate_commands(registry)


def units_for(registry, command_id: str) -> tuple[str, ...]:
    """The units whose declared sets name a command,
    in canonical order — the fact a finding carries
    beside the reported step. The substrate is no
    unit's set: a substrate command names no unit
    here."""
    return tuple(
        letter for letter in UNITS
        if command_id in unit_commands(registry, letter)
    )


def _stands(registry, command_id: str) -> bool:
    group, _, name = command_id.partition(" ")
    try:
        registry.get(group, name)
    except KeyError:
        return False
    return True
