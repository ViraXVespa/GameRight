# The coupling — this repo's instantiation

Status: record
Read when: GameRight <-> DepthDriver coupling instantiation

The record of how this repo is coupled with DepthDriver. The steps to set a clone up and read its state are in [protocol/coupling.md](../protocol/coupling.md).

GameRight is coupled with DepthDriver under the house pattern,
whose home is DepthDriver's `protocol/coupling.md` (DepthDriver
#2112, this repo's #754). The pattern in brief: coupled repos are
live checkouts beside each other, never installed copies; each
carries a `coupling.toml` declaration, the coupling tool —
the `tools/coupling.py` entry (`setup` / `advance` / `status`)
and the `tools/coupling/` pieces behind it, whose one home is
this repo's tree: a coupled repo's copy of it is generated
from this source by the pull's own machinery — setup writes
it, and advance refreshes it when the source moved — marked
generated in its header and never edited in the coupled
tree, because the verb must exist in each tree (each tree's
hooks run it); a fix lands here, through this repo's doors,
and reaches the coupled tree by the pull, as content, and a
drift read in `status` names a copy standing behind its
source (the re-homing settled under the Author's decision A,
2026-12-30 — the idea kept whole, accretions retired; the
joint decision stands on DepthDriver #2112's record in its
refined form, the build under DD #3183; the byte-for-byte
carriage the tool stood under since GR #2022 is retired
by it) — and guarded
`.githooks` shims that fast-forward the partner on every pull and
branch checkout — a partner that cannot advance is a printed note,
never a failed pull.

This repo's face, stated in the pattern's four terms:

- **Residence** — the DepthDriver checkout sits beside this one
  (a sibling clone of its own repo). GameRight consumes no
  DepthDriver code, so there is no consuming venv on this face.
- **Forward carrier** — DepthDriver's hooks advance this repo:
  DepthDriver's `tools/coupling.py advance`, run by its
  `.githooks` on its pulls, fast-forwards this checkout to
  GameRight main. No refresh follows the move: consumption is
  the path form (GR #2924) — DepthDriver consumes this tree by
  the path set its own declarations derive, read at invocation,
  so a tree that moved is consumed moved, with no consuming
  venv and no editable install standing between.
- **Reverse carrier** — this repo's hooks: `.githooks/post-merge`
  and `.githooks/post-checkout` run this repo's
  `tools/coupling.py advance`, fast-forwarding the coupled
  DepthDriver checkout to DepthDriver main on every pull here.
- **Edit flow** — DepthDriver work is done in the DepthDriver
  checkout and pushed to the DepthDriver repo through its own
  doors; GameRight work that a DepthDriver session needs is done
  in this repo's checkout the same way. Neither repo carries a
  vendored copy of the other to edit.
