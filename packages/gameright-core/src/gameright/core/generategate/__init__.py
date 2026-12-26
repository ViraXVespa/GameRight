"""The generate gate (issue #1717): `setup generate`'s
record of what each generated surface's last settled render
stood on, so a later run can leave a surface untouched when
nothing it stands on has moved.

The house definition of a surface's inputs stands in
`commitrender`: its declared sources (mergeregen's
declarations) and its own outputs. The gate prices exactly
that set, from the tree's own state — file identity is
the file's git blob id, taken from the index where the
file stands clean and computed from the content in git's
own form where it does not, so one content carries one
identity however it stands against the index — never
from a clock, a timestamp, or a seat's say-so. A surface whose recorded
inputs and outputs both stand exactly as its last settled
render left them is not regenerated; anything else renders
in the standing form, and the render's settled state is
what the gate records. A gated run and a full run over the
same tree state therefore produce identical surfaces, byte
for byte: the gate only ever skips a render whose inputs
provably did not move, and the render itself is the same
double-render settle the ungated act runs.

The record stands in the clone's common git dir, beside
the claims file the surfaces already keep there: per-clone
state, never committed, shared by every worktree of the
clone the way the surfaces' own renders are. A record that
cannot be read is no record — the run renders everything,
as an ungated run does — and a record that cannot be
written never fails the act: the render stands, and the
next run prices the surface again.

Two surfaces carry an input no file pattern names, and
their declarations say so in their own form. The baselines
surface's caution is tree-wide — its derivation measures
the merged tree, so a conflict anywhere refuses it — but
what the derivation reads is its checks' sweep, and its
declaration names that set as its gate sources (issue
#1956): the code roots, design/, docs/ and the skill
docs — with the sweep's root-level markdown priced by
rule beside them — priced like any other surface's
inputs, so a
change outside the sweep (a regenerated catalog, a
workflow file) leaves the baselines standing instead of
paying the derivation again. A tree whose code roots
cannot be read declares no gate sources, and the gate
prices the whole tree for it — every file git can see,
tracked or not, ignored or not — the widest honest
reading, standing as the fallback. And a
render can stand on state outside the tree's files: the
claims read the baselines render folds in, and the board
read the roadmap render stands on. Those ride the record
as caller-named extras, digested like any other input, so
a caller that cannot price them does not pass them and
the surface is simply never gated on their account."""
from __future__ import annotations
from .inputs import (
    inputs_digest,  # noqa: F401
    output_digests,  # noqa: F401
    record,  # noqa: F401
    stands,  # noqa: F401
    surface_inputs,  # noqa: F401
    tree_file_ids,  # noqa: F401
)
from .state import (
    STATE_REL,  # noqa: F401
    STATE_VERSION,  # noqa: F401
    load_state,  # noqa: F401
    save_state,  # noqa: F401
    state_path,  # noqa: F401
)
