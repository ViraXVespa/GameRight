"""``gameright prove`` — the Godot half, in the Godot toolset.

The generic static checks (contracts, catalogs, load-graph,
docs-size, selftests, and the diff-driven prove umbrella) moved to
the gameright-prove package in step 4 (``gameright.prove.prove``).
This module is the prove group's Godot-shaped half, moved from the
root distribution's ``wdbtools`` into the Godot toolset in step 5:

    script-cap  duplicate .gd basenames, stray .gd outside the
                tree's code roots, and the per-file size cap
                (demo: script-cap)
    format / style
                thin read-only surfaces over gdtoolkit (gdformat /
                gdlint), the hygiene kit's other half, entering
                through the deps machinery as declared external
                programs of this toolset (issue #1005) — findings
                are the result, nothing is ever rewritten.
    dupes / unused / extract
                thin surfaces over the godot-qa kit, as the audit
                slated. extract is the odd one out in shape only:
                where dupes and unused sweep a whole tree, it
                judges one named extraction proposal against the
                demo's gated extract flow (measured duplication,
                the do-not-merge list, the receiving owner's
                floor) and moves nothing. The kit is folded into this same
                distribution (the ``godot_qa`` import package rides
                beside this toolset, per Vira's fold ruling), and
                this module imports it lazily, inside the builders:
                the module stays stdlib-only at import time, and an
                install without the kit importable gets a
                plain-words INFO result naming the install, never a
                crash.

The Godot-runtime gates (gd-load, import, smoke, warnscan, build)
live in gates.py, beside this module; the umbrella in
gameright-prove selects script-cap and gd-load from this package
through its lazy optional import — with the Godot toolset absent
its selections degrade to a plain-words INFO there (the generic
package stands on core alone).
"""
from __future__ import annotations
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from .checks import (
    dupes_check,  # noqa: F401
    extract_check,  # noqa: F401
    unused_check,  # noqa: F401
)
from .commands import (
    dupes_cmd,  # noqa: F401
    extract_cmd,  # noqa: F401
    script_cap_cmd,  # noqa: F401
    unused_cmd,  # noqa: F401
)
from .files import (
    SCRIPT_CAP_BYTES,  # noqa: F401
    _emit,  # noqa: F401
)
from .gdtool import (
    format_check,  # noqa: F401
    format_cmd,  # noqa: F401
)
from .script_cap import script_cap  # noqa: F401
from .style import (
    style_check,  # noqa: F401
    style_cmd,  # noqa: F401
)
