import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core.contract import Reporter
from gameright.core.memberstore import (
    check_member_accounting,
    load_member_store,
    parse_artefact,
)
from gameright.core.registry import Context, load_registry
from gameright.core.routedecl import TypedPlacement, declared_routes




HOOK = """# Guarding the gate
Hook: gate-guard
Version: 1
Event: before-push
Summary: Run the gate before a push.

gameright prove file-cap
"""


AGENT = """# Reviewing the work
Agent: work-reviewer
Version: 2
Summary: Review the work as an agent that did not do it.

Read the work whole, then report what it does and what
it claims, and where the two differ.
"""


MCP_STDIO = """# The demo server
Mcp: demo-server
Version: 1
Transport: stdio
Command: demo-mcp
Args: serve, --stdio
Summary: The demo registry, served over stdio.
"""


MCP_HTTP = """# The hosted demo server
Mcp: hosted-demo
Version: 3
Transport: http
Url: https://example.invalid/mcp
Summary: The demo registry, hosted.
"""


PACK_HEAD = """# A demo pack
Pack: demo-pack
Version: 3
Summary: Demonstrate typed membership.
Members: demo
Hooks: gate-guard
Agents: work-reviewer
Mcp: demo-server
"""


SKILL = """# Doing the demo
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.

1. First step.
2. Second step.
"""


def _artefacts():
    return [
        parse_artefact(HOOK, "gate-guard", "hook"),
        parse_artefact(AGENT, "work-reviewer", "agent"),
        parse_artefact(MCP_STDIO, "demo-server", "mcp"),
    ]


def _ctx(name=None, route=None, pack=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(name=name, route=route, pack=pack)
    return Context(command, args, out, registry), out


def _profile(entry: dict):
    _routes, profiles = declared_routes({"boot": {"profiles": {"p": entry}}})
    return profiles[0]
