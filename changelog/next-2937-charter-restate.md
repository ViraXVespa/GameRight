bump: patch
ship: gameright-signal
kind: changed

The federation law restated to its ruled form (the Author on GR #2937, 2026-12-30): gameright-core never requires any other package — signal's charter in its pyproject, design/signal.md, design/overview.md, design/constraints.md, design/core-platform.md, docs/core.md, and the roadmap's define-once want all read in the requires form, with the guarded federation seam stated in design/core-platform.md as the form that is not a requirement. The status packet's guarded import of signal's statusread stands as that seam.
