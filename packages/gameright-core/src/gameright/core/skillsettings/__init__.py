"""Settings-governed skill texts: the render (issues #1439,
#1441).

A setting is a tree's recorded behaviour declaration.
Two families stand:

- **Boolean settings** (issue #1439): a true/false value
  recorded in the tree's scenario block in
  ``SETUP_NOTES.md``; ``gameright.core.scenarioprofile``
  declares them.
- **Valued settings** (issue #1441): one word out of a
  declared set, recorded in the declaration home the
  setting's own machinery keeps — never a second record
  of the fact. ``changelog_mode`` is the first: its
  values are the changelog derivation modes, read from
  the tree's ``changelog/mode`` through the changelog
  machinery's own reader. The flow step toggles
  (issue #1442) stand in the same family: ``flow_gather``
  and ``flow_understand``, one per flow step whose
  standing shapes a later step's language, read from
  the tree's flow declaration through the flow
  machinery's own parser. The prove step's binding
  (issue #1443) stands in the same family again:
  ``flow_prove_binding``, the declaration's prove
  step's impl, read through the same parser — the
  prove language is served in the form the binding
  shapes, each form stating its own procedure with
  no branch on the other standing in it. The
  scenario setting (issue #1444) stands in the
  family again:
  ``scenario``, whose values are the scenario
  profiles, read from the tree's scenario block
  through ``scenarioprofile``'s own reader — the
  adoption text past the scenario decision is
  served in the recorded scenario's form. And the
  status settings (issue #1445): ``status_mode``
  and ``status_route``, read from the tree's status
  config at ``design/status.yaml`` through the
  packet machinery's own parser — the report text
  a tree is served carries its declared mode's
  packet-file form and its declared checkpoint's
  route, never a fork between them.

The Author's rule for what a setting may do to a text:
changing a setting re-renders the texts it governs **in
place** — an agent reading a governed text reads exactly
one unconditional form, already shaped by its tree's
recorded values. The text carries no conditional branch
for the reader to evaluate (her words: "a context
nightmare"), no pointer to an alternate file, and no
trace of the form it did not take.

A governed passage stands in the stored text delimited
by markers in the scenario block's own marker form. A
boolean setting's passage stands in its on form:

    <!-- gameright-setting:understand_web_search:start -->
    <the passage, as it reads when the setting is on>
    <!-- gameright-setting:understand_web_search:end -->

A valued setting's passages name their value, and stand
in **groups** — one passage per value at each point
where the text differs by value, the group's blocks
adjacent, marker to marker:

    <!-- gameright-setting:changelog_mode:pooled:start -->
    <the passage, as it reads in a pooled tree>
    <!-- gameright-setting:changelog_mode:pooled:end -->
    <!-- gameright-setting:changelog_mode:sequential:start -->
    <the passage, as it reads in a sequential tree>
    <!-- gameright-setting:changelog_mode:sequential:end -->

A group may carry a passage for only some values: at
that point the other values' texts simply stand
without one. A valued setting may govern several
groups in one text, one per point of difference.

This module is the render and its laws. The render
resolves a text against a tree's recorded values:

- **boolean, on** — the markers are stripped; the
  passage stands verbatim;
- **boolean, off** — the passage and its markers are
  removed whole (with one adjacent blank line, so the
  paragraphs close up);
- **valued** — at each group, the recorded value's
  passage stands with its markers stripped, and every
  other value's passage is removed whole;

and in a numbered procedure the following steps
renumber after any removal, so the text reads as one
clean procedure that never carried the other forms.

The laws, judged at the store's load: markers pair by
name (and by value, for a valued setting), name a
declared setting, and do not nest; a boolean setting
governs one passage in one text; a valued group
carries at most one passage per value; an empty
passage refuses. A text carrying no markers renders
as itself, byte for byte — the render is the identity
for every ungoverned text in the store.

The store's size budgets judge a governed text on its
renders, not on its stored form: the budgets' own
stated purpose is the served text's cost (a skill is
loaded whole; the print is the contract's stdout), and
a governed stored text is never served whole — every
serve is a render. ``check_store_texts`` enumerates
the renders the governing settings' values can produce
and holds each to the budgets an ungoverned text is
held to.

Every surface that serves a governed text serves this
render — the ``doc skills`` print, the pack assembly,
the flow runners' assignment text, and the starter's
placements — under the serving tree's recorded values,
so no two surfaces can serve two forms of one text for
one tree. The serve's result fields carry the render
record (the setting, the value served, and its source:
the tree's record, or the stated default) the way a
pack load's fields carry its configuration: the
configuration a serve ran under is data on the result,
never prose in the text.
"""
from __future__ import annotations
from .check_store_texts import (
    check_store_texts,  # noqa: F401
    render_text,  # noqa: F401
)
from .flow_binding_values import (
    SettingBlock,  # noqa: F401
    flow_binding_values,  # noqa: F401
    setting_blocks,  # noqa: F401
)
from .flow_toggle_read import (
    render_record,  # noqa: F401
    setting_values,  # noqa: F401
)
from .marker_re import (
    FLOW_BINDINGS,  # noqa: F401
    FLOW_TOGGLES,  # noqa: F401
    RENDER_ENUMERATION_CAP,  # noqa: F401
    SettingError,  # noqa: F401
    VALUED_SETTINGS,  # noqa: F401
    ValuedSetting,  # noqa: F401
    flow_toggle_values,  # noqa: F401
)
