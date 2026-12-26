"""Skill packs: the load half — assembly under a pack's
configuration, and the ``--pack`` half of ``gameright doc
skills`` (issue #713; the declaration half is
``gameright.core.skillpacks``).

Assembly states itself. An unmodified member's
assembled text is its resolved form's text, byte-identical.
A modified member's differs in exactly two ways: one
inserted header line (``Configuration: pack <name>
v<version> — <the modifications, in words>``) and the
named steps' changes — so a diff of assembled against base
reads as the configuration's own record, and the sweep can
read the assembled text whole as a surface. The assembled
text must still fit the skill budgets (a skill is loaded
whole; the configuration does not break that contract) or
the load refuses. A member governed by a valued setting
configures only under the tree's recorded values — its
passages are whole steps, so the configuration's step
numbers address the rendered text — and an assembly
whose step edits leave a governed member's setting
passages unpaired refuses rather than serves a corrupted
text. The assembled text passes the store's refused-route
guard before it is served — a replacement text may name
the refused method only on a line that refuses it.

The handler's fields carry the load record per member —
pack and pack version, the skill's name and base version,
the form served, the modifications applied or
"unmodified" — so the configuration state a benchmark row
states is a product fact produced by the load, not a
fixture's claim. The surface writes nothing, so every
refusal lands before any write by construction.

Under ``--operator human`` (issue #950) a named print
renders the assembled text through the same operator
rendering the plain print applies (skills.py's preface and
substitutions) — the assembly and its load record are
untouched; only the voice of the serving changes.

Under a tree's recorded settings (issue #1439), a
governed member's form is rendered by
``gameright.core.skillsettings`` before the pack's
configuration applies — the configuration's step numbers
address the rendered text, the text the load serves —
and the load record names the render beside the
configuration, in the list line and the named print's
fields.

Typed members (issue #1003) ride the same surface: the
pack's list states every typed member — its type, its
artefact's version, its configuration state — and a named
print serves the member's declared artefact whole, the
library form (a typed member's usable form is its
placement, rendered by ``gameright.core.memberplace``,
not a print). A member disabled whole by the pack's
configuration does not load: it stands in the list
stated as disabled, and a named print of it refuses,
naming the configuration.
"""
from __future__ import annotations
from .assembled import (
    Assembled,  # noqa: F401
    assemble,  # noqa: F401
)
from .pack_skills import pack_skills  # noqa: F401
from gameright.core.skillpacks import load_packs  # noqa: F401
