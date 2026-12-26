# The keyer's tuned constants — derivation record

Status: record
Read when: chroma-plate keyer matte tuned constants

Part of [GameRight](../README.md). The derivation record for the
tuned constants of the chroma-plate keyer — `imglib.matte` here,
`imglib.key`'s plate helpers in
[the companion record](img-keyer-plate-constants.md) — filed under
issue #305 (audit finding F-092: no record beyond inline comments).

**Provenance, once for the whole record.** Every value arrived with
the imglib extraction from the WhatDwellsBelow demo
(`tools/lib/imglib`), byte-identical to the extraction commit, and
none has been re-tuned since. The demo's surviving history is
archive-squashed, so the original tuning sessions are **not
recoverable** from either repo's git. Each entry rests on:
**[code]** stated in the code/comments; **[keytest]** pinned by
the golden keytest (below); **[unrecovered]** the historical case
is lost — controls and failure modes are derived from the
algorithm and the history is labelled, not reconstructed.

**The standing oracle.** `tests/test_keytest.py` (gameright-img)
re-keys four golden subjects — `nail`, `tree`, `crack`, `wisp`:
thin metal, foliage, thin dark lines, a soft-rimmed glow — from a
hard synthetic plate (magenta drifting B 153..243, luma gradient,
noise, JPEG q80) and checks eight metrics (sad / area / edge /
halo / inner_mad / inner_detail / real / repeat) against the
demo's limits in `tests/golden/keytest_expect.json`, unchanged.
The truths are the keyer's own pinned output, not ground truth
(F-091): the keytest detects *drift* from the tuned behaviour.

## Topic pages

| Page | What it answers |
| --- | --- |
| [imglib-matte-named-constants.md](img-keyer-constants/imglib-matte-named-constants.md) | imglib.matte — named constants |
| [imglib-matte-tuned-values-inside-the-stages.md](img-keyer-constants/imglib-matte-tuned-values-inside-the-stages.md) | imglib.matte — tuned values inside the stages |
| [how-to-re-tune.md](img-keyer-constants/how-to-re-tune.md) | How to re-tune |
