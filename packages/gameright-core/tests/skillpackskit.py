import io
from pathlib import Path
from types import SimpleNamespace
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.contract import Reporter
from gameright.core.registry import Context, load_registry
from gameright.core.skills import SkillError, load_store, parse_skill




BASE = """# Doing the demo
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.
Routes: local, web

A preamble line.

1. First step.
2. Second step.
3. Third step, with a continuation
   that runs on.
"""


VARIANT = """# Doing the demo — the web form
Skill: demo
Version: 1
Applies when: a demo is needed
Summary: Demonstrate the shape, emitted.
Routes: web

1. First step, emitted.
2. Second step, emitted.
"""


PLAIN = """# Plain work
Skill: plain
Version: 1
Applies when: plain work is needed
Summary: No routes line, all three served.

1. Only step.
"""


PACK_HEAD = """# A demo pack
Pack: demo-pack
Version: 3
Summary: Demonstrate the configuration forms.
Members: demo, plain
"""


_MODE_FILLER = (
    "the entry stands in the unreleased pool beside the change "
    "it belongs to, named for the release it will join "
)


def _governed(pooled_size: int) -> str:
    pooled = "2. Name the entry. " + _MODE_FILLER * (pooled_size // len(_MODE_FILLER) + 1)
    pooled = pooled[:pooled_size]
    passage = (
        "<!-- gameright-setting:changelog_mode:{mode}:start -->\n"
        "{line}\n"
        "<!-- gameright-setting:changelog_mode:{mode}:end -->\n"
    )
    return (
        "# Doing the demo, governed\n"
        "Skill: demo\n"
        "Version: 2\n"
        "Applies when: a demo is needed\n"
        "Summary: Demonstrate the governed shape.\n"
        "\n"
        "1. The spine step every render shares.\n"
        + passage.format(mode="pooled", line=pooled)
        + passage.format(mode="sequential", line="2. Name the entry. " + _MODE_FILLER * 20)
        + passage.format(mode="labelled", line="2. Name the entry. " + _MODE_FILLER * 20)
        + "3. The closing step every render shares.\n"
    )


# Stored whole, the three passages together stand over the
# byte budget; every render stands inside it.
GOVERNED = _governed(1400)


# The pooled render alone stands over the byte budget.
GOVERNED_OVER = _governed(4500)


def _store():
    skills = [parse_skill(BASE, "demo"), parse_skill(PLAIN, "plain")]
    variant = parse_skill(VARIANT, "demo.web")
    return skills, {("demo", "web"): variant}


def _ctx(name=None, route=None, pack=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(name=name, route=route, pack=pack)
    return Context(command, args, out, registry), out
