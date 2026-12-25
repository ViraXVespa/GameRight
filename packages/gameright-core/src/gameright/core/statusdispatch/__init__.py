"""Dispatch records: the brief rendered from a record
whose quote must resolve (incorporation slice 2,
issue #531; the programme is #526, design §2.2).

Main's dispatches that carry the Author's direction get
a machine-readable record *before* the brief exists:
one entry per dispatch in the coordination project's
changelog-shaped store (``dispatch.d/``, declared in
that project's routes and code map in slice 0), carrying

- ``authority:`` — her words, **verbatim**, as the
  entry's blockquote, plus a citation that resolves:
  a GitHub issue or comment URL, or a ``file:`` citation
  into the watching tree (the open-decisions register
  is cited this way, as the file it is);
- ``target:`` — the desk or worker dispatched to;
- ``date:`` — the dispatch's date;
- ``gates:`` — the gates consulted, each with the
  state recorded at dispatch time;
- the scope — main's gloss, under its own ``## Scope``
  heading, labelled as main's and never fused with
  the quote.

Two ops guard the surface:

- ``status dispatch`` renders the brief from one
  entry — quote first, gloss labelled, in the
  sourced-or-refuse pattern the status report set.
  The render **refuses** on a quote that does not
  resolve verbatim against its cited source: no
  dispatch goes out carrying words attributed to her
  that are not hers. An entry that carries no ruling
  of hers — ``authority: none — main's own direction``
  — renders with that fact labelled on the brief's
  face, so a desk can see when it works from her words
  and when from main's.
- ``status dispatch-check`` verifies the whole store:
  every entry's shape, every quote's resolution, and
  the gates half — every gate an entry names exists
  in the approval-gates registry, and a gate an entry
  claims stood RELEASED while the registry reads it
  otherwise is a **gate-state-conflict** defect (the
  design's named case). A gate released *since* the
  dispatch is a note on the record, not a defect:
  the entry told the truth at its date.

What the check cannot see, named in the design and
named here: the coverage half of design §2.2(c) —
dispatches main actually sent, compared against
entries recorded — reads the runtime's submission
records, which are not a substrate this package reads
anywhere (the family reads boards through ``gh`` and
files on disk; coupling the harness to the runtime's
internal store is refused as a joint). The store-side
half stands: the render path is the only brief the
op produces, and it produces none without an entry
whose quote resolves. The sent-side comparison is
recorded on #531 as the deferred joint, for the
cadence layer that can read both sides.

The verdict classes follow the family: an entry
missing a carried field, or carrying a quote under
an authority of none, is **malformed**; a citation
with no quote under it is **missing-quote**; a quote
with no citation is **uncited-quote**; a citation in
no resolvable form is **unresolvable-citation**; a
quote the cited source does not carry character for
character is **unresolved-quote**. A store or a cited
source that cannot be read leaves the run
**unverified** — never a pass over a store the check
did not read, and never a brief from a source the
render did not read. A store directory that carries
no entries and no declaration is format drift (the
family's no-vacuous-pass rule); a store that carries
its declaration (its README, naming the store) and no
entries yet is the store's honest birth state — new
programmes only, nothing retrofitted — and the
verdict says exactly that instead of claiming
entries were verified.

The store path resolves in order: ``--store PATH``
→ the ``dispatch:`` path setting in design/status.yaml
(layered top-level / profile exactly like ``gates:``)
→ ``dispatch.d`` at the watching tree's root. With
``--store`` given, the store is the run's only
subject: the registry defaults to the ``gates.md``
beside the store's tree unless ``--registry`` names
it, and the config is not loaded at all — the
gates-check rule, that an unrelated config problem
must not block the read.

MCP classification (see ``gameright.core.mcp.ACCESS``):
both ops are **read** — the render prints to the
caller's output and writes nothing; the check reads
the store, the registry and the cited sources, and
writes nothing either.
"""
from __future__ import annotations
from .check import (
    dispatch_check,  # noqa: F401
    run_dispatch_check,  # noqa: F401
)
from .parse import (
    parse_citation,  # noqa: F401
    parse_entry,  # noqa: F401
)
from .patterns import (
    REGISTRY_STATES,  # noqa: F401
    STORE_MARKER,  # noqa: F401
    STORE_README,  # noqa: F401
    STORE_REL,  # noqa: F401
)
from .render import (
    RENDER_PROVENANCE,  # noqa: F401
    RENDER_REFUSAL_PROVENANCE,  # noqa: F401
    dispatch_render,  # noqa: F401
    render_entry,  # noqa: F401
    run_dispatch_render,  # noqa: F401
)
from .resolve import resolve_entry  # noqa: F401
from .section import (
    CHECK_PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
    unverified_section,  # noqa: F401
)
