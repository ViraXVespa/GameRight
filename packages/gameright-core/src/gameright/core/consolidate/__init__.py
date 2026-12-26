"""``gameright setup consolidate`` — generated-file
consolidation as one script call (issue #1403).

The act, in order:

1. **The stamps.** Every version file the tree declares
   (the changelog module's discovery: the manifest, the
   package inits, the MCP manifest, the starter copies)
   is aligned to the newest version the changelog
   records. A file whose standing version no changelog
   entry records is the named inconsistency — the act
   stops there, in plain words, before anything renders:
   a stamp with no record behind it is a person's to
   settle, never the act's to overwrite silently.
2. **The renders.** Every surface the tree declares —
   the same declarations the commit-time hook, the merge
   resolver, the verify read and ``setup generate``
   read, minus the standing exclusions — renders ungated
   through the commit-time dispatch itself
   (:func:`commitrender._render_surface`), each surface
   judged settled by the hook's own measure: two passes,
   the surface's output digests equal. The baselines
   render is the standing derivation: it banks the
   raises the renders measure, and the derivation itself
   composes resolve records over a standing fork (issue
   #1874), so a forked chain is the act's course, not
   its refusal; a raise beyond every recorded claim
   still refuses the act, in the derivation's own words
   carried in the render's output, and nothing commits.
3. **The commit, when asked.** ``--commit`` stages
   exactly the act's outputs — the surfaces' declared
   outputs and the stamp leg's moved files, nothing
   else the tree carries — and commits them under the
   tool identity (the ``setup ci`` identity: a
   consolidation commit is machinery's, never a
   person's), then runs the verify read over the
   committed tree and reports its verdict as the act's
   own: the act passes only when the tree it leaves
   verifies. Without ``--commit`` the outputs stand in
   the working tree and the report names the read that
   judges them once committed.

The act never pushes and never moves a branch (issue
#1676's law, as ``setup generate`` keeps it): its
landing route is the caller's, as the generate act's
is. It is ``setup generate``'s post-merge sibling:
generate pulls and remakes in a seat's tree before a
pull request opens; consolidate runs where a landing
has just moved a generated source and the surfaces owe
re-derivation — the generated-stale loop's own course
(issue #1846) drives it through the watch act's seams,
and a seat runs it by hand in the same place. No seat
judgment stands inside the act: the stamps, the
renders, the banking and the commit are the tree's own
machinery, sequenced.
"""
from __future__ import annotations
from .commit_message import COMMIT_MESSAGE  # noqa: F401
from .consolidate import consolidate  # noqa: F401
from .consolidate_run import consolidate_run  # noqa: F401
