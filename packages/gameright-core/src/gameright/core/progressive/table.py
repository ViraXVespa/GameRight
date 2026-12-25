"""Which existing command each progressive action runs.

An action maps to one command id. ``fixed`` holds arguments the action
always sets (a read form of a command that can also write).
"""

from __future__ import annotations

# lookup: read repo code and docs.
LOOKUP: dict[str, tuple[str, dict]] = {
    "func": ("look func", {}),
    "xref": ("look xref", {}),
    "scripts": ("look scripts", {}),
    "facade": ("look facade", {}),
    "scenes": ("look scenes", {}),
    "stat": ("look stat", {}),
    "changed": ("look changed", {}),
    "route": ("look route", {}),
    "context": ("look context", {}),
    "summary": ("look summary", {}),
    "output": ("look output", {}),
    "about": ("look about", {}),
    "code-map": ("doc code-map", {"action": "row"}),
    "task": ("doc task", {"action": "show"}),
}

# check: run one check. Only prove commands whose plain form reads.
CHECK: tuple[str, ...] = (
    "affected-tests", "build", "catalogs", "contracts", "coverage", "deps",
    "docs-size", "dupes", "facade-graph", "file-cap", "floor-check", "format",
    "gd-load", "import", "load-graph", "mcp-parity", "message-scan", "prove",
    "script-cap", "selftests", "smoke", "style", "triage", "unused",
    "warnscan", "word-ban",
)

# protocol: what to do now, from the routes and the context packet.
PROTOCOL: dict[str, tuple[str, dict]] = {
    "now": ("look route", {}),
    "door": ("look route", {}),
    "job": ("look route", {"digest": True}),
    "packet": ("look context", {}),
}
