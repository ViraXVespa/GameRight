import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from types import SimpleNamespace
from gameright.core.contract import Reporter
from gameright.core.found import parse_routes
from gameright.core.registry import Context, load_registry
from gameright.core.routedecl import declared_routes






HUMAN = """\
boot:
  routes:
    local:
  profiles:
    hand:
      route: local
      operator: human
      boot: run the named command yourself
      allow:
        - the same-system work the task names
      ask:
        - a design decision
    grok-build:
      route: local
"""


AGENT_ONLY = """\
boot:
  routes:
    local:
  profiles:
    grok-build:
      route: local
"""


def _declared(text):
    return declared_routes(parse_routes(text))


def _skills_ctx(name=None, route=None, pack=None, operator=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(
        name=name, route=route, pack=pack, operator=operator
    )
    return Context(command, args, out, registry), out


COMMAND_IDS = {c.id for c in load_registry().commands()}


DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS
