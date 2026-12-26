import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core.contract import Reporter
from gameright.core.registry import Arg, Context, Registry, load_registry




CORE_ROOT = Path(__file__).resolve().parents[1]


SKILLS_DIR = CORE_ROOT / "src" / "gameright" / "core" / "data" / "skills"


GOOD = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.

Body line.
"""


def _ctx(name=None, route=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(name=name, route=route), out, registry)
    return ctx, out


ROUTED = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.
Routes: local, web

Body line.
"""


VARIANT = """# A title — the web form
Skill: demo
Version: 1
Applies when: a demo is needed
Summary: Demonstrate the shape, emitted.
Routes: web

Body line, emitted whole.
"""


FLOW_DECLARATION = """\
steps:
  gather:
    kind: harness
    impl: assembly
    enabled: {gather}
  understand:
    kind: agent
    language: flow-understand
    needs: [task]
    produces: [approach]
    enabled: {understand}
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    needs: [diff]
    produces: [verdicts]
"""
