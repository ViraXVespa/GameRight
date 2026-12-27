"""Generate the GameRight feature showcase site into ``site/``.

The showroom floor for issue #145: a static site, organized by the
visitor's problem (the canonical problem sets) with one page per
toolset department, where every command in the registry gets exactly
one feature card.

The floor is GENERATED, never hand-written:

- the departments and cards come from the command catalog — the
  define-once registry's index, standing unversioned at
  ``generated/catalog.md`` and rendered from the registry on
  demand where no materialization stands (GR #2027) — so the
  showroom can never claim a command the tool does not have;
- the framing (the four situations, who each department is for, the
  try-it routes, the support lines) is composed at build time from
  the authored shell in ``tools/showcase/framing-shell.json`` and
  one fragment per command in ``tools/showcase/framing/`` — each
  command's entry rides with the landing that carries the command,
  so no landing edits a shared registry file (GR #2232);
- the "what it looks like when it works" blocks are real captured
  command output in ``tools/showcase/examples/`` — verbatim, each
  carrying the RESULT line the command actually printed. A command
  with no honest capture carries a plain-words "produces" line in
  the framing instead; a command with neither fails the build.

The site also carries the signaling demo (issues #953, #962) under
``signaling/``: a page rendering the signaling journal as the
house at work — the desks by colour, their workers on their
work, and what is waiting. The page is a static shell that
fetches the live journal's serving endpoint at view time (the
Author's correction, 2026-12-17: the board's data path is the
live journal, not an export).

Validation is part of generation: every catalog command must be
framed (an example or a produces line) and every framing key must
name a real command, so a registry change cannot land without its
showroom card — the same discipline ``gameright.core.generate``
applies to the catalog itself.

Every page carries the producer stamp of the catalog it was
generated from (waste-audit R4) as an HTML comment — the producing
gameright version, the command count, and the registry fingerprint
the catalog itself is stamped with — so a floor regenerated from a
stale or truncated catalog is detectable from the pages themselves.
``--check`` verifies each page's stamp against the catalog's current
stamp and names both fingerprints when they disagree; a page with
no stamp fails as unstamped. This script is stdlib-only and runs
where no toolset is installed, so it reads the stamp from the
catalog text rather than importing the generator.

Usage:

    python3 tools/showcase.py            rewrite site/
    python3 tools/showcase.py --check    RESULT FAIL if site/ is stale
    python3 tools/showcase.py --root DIR   use DIR as the repo root instead of this tree

Output is deterministic (catalog order, no timestamps), stdlib-only,
and ends in the house RESULT grammar. The site is plain static
files: ``index.html``, one ``<group>.html`` per department,
``style.css`` and a ``.nojekyll`` marker. Deployment is a separate,
later step — see tools/showcase/README.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

_TOOLS = str(Path(__file__).resolve().parent)
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

from showcase_gen.build import _build_site, _catalog_text, _version, build, load_inputs, validate  # noqa: E402,F401
from showcase_gen.cards import command_docs, command_package  # noqa: E402,F401
from showcase_gen.catalog import (  # noqa: E402,F401
    GENERATED_NOTE, GITHUB, PYPI, _COMMAND_RE, _GROUP_RE, _STAMP_TEXT_RE, catalog_stamp, parse_catalog, stamp_text,
)
from showcase_gen.cli import main  # noqa: E402,F401
from showcase_gen.department_pages import _department_pages  # noqa: E402,F401
from showcase_gen.floor import _floor_page  # noqa: E402,F401
from showcase_gen.page import STYLE_CSS, _esc, _footer, _page  # noqa: E402,F401
from showcase_gen.render import render_site  # noqa: E402,F401
from showcase_gen.signaling import ENVELOPE_FIELDS, SIGNALING_BODY, SIGNALING_CSS, _signaling_page  # noqa: E402,F401
from showcase_gen.stories import (  # noqa: E402,F401
    FACEPALM_NOTES_JS, FACEPALM_STORY_JS, WORDS_VOICE_CSS, _facepalm_story_page, _signaling_story_page, _words_story_page,
)
from showcase_gen.story_assets import (  # noqa: E402,F401
    SIGNALING_STORY_CSS, SIGNALING_STORY_JS, STORY_NOTES_JS, WORDS_NOTES_JS, WORDS_STORY_JS, _SIGNALING_STORY_JS_TEMPLATE, _story_assets,
)
from showcase_gen.cli import main  # noqa: E402,F401

if __name__ == "__main__":
    sys.exit(main())
