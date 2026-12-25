"""``gameright doc patch``: bounded, idempotent doc edits — the sanctioned edit route.

The tools audit calls the demo's ``docs.py patch`` *the* doc-editing
route for web/chat sessions: small, named edits instead of raw file
dumps and whole-file rewrites from memory. This is that engine rebuilt
on the registry — the demo's operations, with its safety invariants
kept and its failure style changed to the contract (a refusal is a
plain-words FAIL line and a RESULT line, never a traceback):

    replace        first occurrence of --old becomes --new
    ensure-line    add --line if missing (end of file, or after --after)
    set-read-when  set a doc's ``Read when:`` header line
    write          create/overwrite a file from --text/--text-file/--b64
    replace-file   rewrite an existing file whole (BOM and EOL kept)
    apply          run a JSON plan of the ops above, validated up front

Safety, all of it inherited from the demo's invariants:

- Idempotency: an edit whose result is already in the file is a skip
  (PASS, changed=0), so a plan can be re-run safely.
- Presentation is preserved: a file's BOM and line endings survive
  every edit; ``.gd`` text is normalized to tab indentation the way
  the demo's writer did; a ``.py`` result that does not compile — or
  that pushes ``from __future__`` off the first code line — is refused
  before anything is written.
- No blanking: write and replace-file refuse an empty body.
- Targets resolve under ``--root``; a path escaping the tree or
  pointing into ``.git`` is refused. ``--dry-run`` validates and
  reports without writing.

Two demo operations are not carried over: ``patch changelog`` and
``patch next-label`` belonged to the demo's own ``design/changelog``
label system — this repo's changelog mechanics are `gameright doc changelog`
(PR #3), and the game repos' current scheme rides on that, not on
labels. The demo's GDScript function surgery (replace-func /
upsert-func) is code editing, not doc editing, and belongs to the
hygiene tooling, not this group.
"""
from __future__ import annotations
from .apply import (
    op_apply,  # noqa: F401
    op_check,  # noqa: F401
)
from .args import ACTIONS  # noqa: F401
from .build import (
    build_patch,  # noqa: F401
    patch,  # noqa: F401
)
from .replace import (
    op_ensure_line,  # noqa: F401
    op_replace,  # noqa: F401
    op_set_read_when,  # noqa: F401
)
from .write import (
    op_replace_file,  # noqa: F401
    op_write,  # noqa: F401
)
