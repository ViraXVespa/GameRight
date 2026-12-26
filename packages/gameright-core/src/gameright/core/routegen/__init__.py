"""Route generation: the text ``setup starter`` renders from a
tree's route declaration (issue #557, slice S2).

The model and the declaration's reader are agentroutes.py and
routedecl.py (slice S1): a route is a capability vector, three
presets (Local, Cloud, Web) ship protocol language, and a
project declares its routes and agent profiles under the boot
section of design/routes.yaml. This module is the rendering
half: the presets' protocol text in generic capability
language, the per-profile setup doc and incorporation frames,
the router table's rows (with the *Recognize* column the demo's
path table carries), and the boot declaration block the
starter writes into design/routes.yaml.

Two disciplines from the design:

- **Route-general text lives here, agent-specific facts never
  do.** The presets' language is written once, from the demo's
  three protocol families (design/grok-build.md, BOT.md,
  design/web-session.md) with the brand text replaced by the
  capabilities that produced it. A profile's facts — its boot
  specifics, its incorporation files, its permissions — ride
  its declaration, and the renderers below take them as data.
- **A custom route reuses its nearest preset's language,**
  with the differing capabilities substituted and the
  substitution stated on the generated file's face — the same
  account `gameright doc routes` gives of a classification.

The shipped example profiles (EXAMPLE_PROFILES) are the design's
worked example: Grok Build and Grok Bot, whose demo files are
the template this programme generalizes, OpenCode, whose
demo addendum (`.opencode/AGENTS.md`) is the addendum shape's
evidence, and Claude, the second of the two shapes the Local
route's own text names. They are data in the declaration's own shape, read
through the same reader a tree's declaration is read through —
never a default: a tree receives a profile's files only when
the profile is named (`--agent`) or declared.

A profile may declare `operator: human` (issue #950): the
profile is a person operating the tree by hand, and what it
renders is an operator doc (`protocol/operator-<name>.md`)
in operator voice — second person, commands as things the
operator runs — generated from the same declaration, beside
the agent forms and leaving them unchanged. The operator
bodies below are step-parallel to the presets' bodies: the
same steps, in the voice of the person doing them, with
the agent-only machinery (claims, session handoffs) stated
as not applying instead of carried silently.
"""
from __future__ import annotations
from .axis_notes import (
    route_covers,  # noqa: F401
    route_doc,  # noqa: F401
)
from .example_profiles import (
    EXAMPLE_PROFILES,  # noqa: F401
    example_names,  # noqa: F401
    example_profile,  # noqa: F401
    profile_row,  # noqa: F401
    recognize_text,  # noqa: F401
    route_row,  # noqa: F401
)
from .incorporation_text import (
    boot_decl_lines,  # noqa: F401
    incorporation_files,  # noqa: F401
    incorporation_text,  # noqa: F401
)
from .operator_doc import (
    operator_covers,  # noqa: F401
    operator_doc,  # noqa: F401
)
from .setup_doc import setup_doc  # noqa: F401
