from __future__ import annotations
import dataclasses
import hashlib
import json
import re
from .. import __version__, contract
from ..registry import Arg, Command, Registry, load_registry


MCP_FILE = "mcp_tools.json"


CATALOG_FILE = "catalog.md"


JOBS_FILE = "jobs.md"


# Order is the registry surface's path order (catalog, job index,
# then the MCP list).
REGISTRY_FILES = (CATALOG_FILE, JOBS_FILE, MCP_FILE)


# ---------------------------------------------------------------------------
# producer stamp (R4)
# ---------------------------------------------------------------------------


def registry_fingerprint(registry: Registry) -> str:
    """A sha256 over the registry's canonical serialization.

    The canonical form is the group table plus every command
    definition's rendered fields (name, group, help, handler,
    arguments) as JSON with sorted keys — everything the generated
    surfaces are rendered from. A definition's posture
    declarations (issue #2237) are not rendered fields: an access
    predicate is a function, whose repr carries its address, so
    serializing the whole definition would make the stamp
    non-deterministic and would key the surfaces' currency to a
    classification they do not carry. The declarations are judged
    by the classification pins, not by this stamp. Deterministic
    for identical inputs: no timestamps, no paths, no machine
    state.
    """
    payload = {
        "groups": [list(group) for group in registry.groups()],
        "commands": [
            {
                "name": c.name,
                "group": c.group,
                "help": c.help,
                "handler": c.handler,
                "args": [dataclasses.asdict(a) for a in c.args],
            }
            for c in registry.commands()
        ],
    }
    canonical = json.dumps(payload, sort_keys=True, default=repr)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def producer_stamp(registry: Registry) -> dict:
    """The identity of the producer of a generated surface."""
    return {
        "gameright": __version__,
        "commands": len(registry.commands()),
        "registry_sha256": registry_fingerprint(registry),
    }


def stamp_text(stamp: dict) -> str:
    """The stamp as one line of text — the form catalog.md and the
    showcase pages carry, and the form the check messages quote."""
    return (
        f"gameright {stamp['gameright']} · registry: "
        f"{stamp['commands']} commands · sha256: {stamp['registry_sha256']}"
    )


_STAMP_TEXT_RE = re.compile(
    r"gameright (\S+) · registry: (\d+) commands · sha256: ([0-9a-f]{64})"
)


def _stamp_from_text(text: str) -> dict | None:
    match = _STAMP_TEXT_RE.search(text)
    if match is None:
        return None
    return {
        "gameright": match.group(1),
        "commands": int(match.group(2)),
        "registry_sha256": match.group(3),
    }


def file_stamp(name: str, text: str) -> dict | None:
    """The producer stamp embedded in a generated file, or None.

    ``mcp_tools.json`` carries the stamp as the ``producer`` object
    of its JSON document; ``catalog.md`` and ``jobs.md`` carry it
    as a text line.
    A pre-stamp ``mcp_tools.json`` (a bare tools array) has no stamp.
    """
    if name == MCP_FILE:
        try:
            document = json.loads(text)
        except json.JSONDecodeError:
            return None
        if not isinstance(document, dict):
            return None
        producer = document.get("producer")
        if not isinstance(producer, dict):
            return None
        try:
            return {
                "gameright": str(producer["gameright"]),
                "commands": int(producer["commands"]),
                "registry_sha256": str(producer["registry_sha256"]),
            }
        except (KeyError, TypeError, ValueError):
            return None
    return _stamp_from_text(text)
