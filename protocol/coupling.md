# The coupling — this repo's instantiation

GameRight is coupled with DepthDriver under the house pattern,
whose home is DepthDriver's `protocol/coupling.md` (DepthDriver
#2112, this repo's #754). The pattern in brief: coupled repos are
live checkouts beside each other, never installed copies; each
carries a `coupling.toml` declaration, the identical
`tools/coupling.py` (`setup` / `advance` / `status`), and guarded
`.githooks` shims that fast-forward the partner on every pull and
branch checkout — a partner that cannot advance is a printed note,
never a failed pull.

This repo's face, denominated in the pattern's four terms:

- **Residence** — the DepthDriver checkout sits beside this one
  (a sibling clone of its own repo). GameRight consumes no
  DepthDriver code, so there is no consuming venv on this face.
- **Forward carrier** — DepthDriver's hooks advance this repo:
  DepthDriver's `tools/coupling.py advance`, run by its
  `.githooks` on its pulls, fast-forwards this checkout to
  GameRight main, and refreshes DepthDriver's consuming venv
  (editable installs of this tree) when the tree moved.
- **Reverse carrier** — this repo's hooks: `.githooks/post-merge`
  and `.githooks/post-checkout` run this repo's
  `tools/coupling.py advance`, fast-forwarding the coupled
  DepthDriver checkout to DepthDriver main on every pull here.
- **Edit flow** — DepthDriver work is done in the DepthDriver
  checkout and pushed to the DepthDriver repo through its own
  doors; GameRight work that a DepthDriver session needs is done
  in this repo's checkout the same way. Neither repo carries a
  vendored copy of the other to edit.

Per-clone setup is one command — `python3 tools/coupling.py
setup` — and `python3 tools/coupling.py status` reads the
coupling's state. The package list a consuming setup
installs is derived from the partner tree's own
declaration, never carried by the consumer (issue #1004):
on this repo's face that derivation is what a consumer's
setup reads when it installs this tree. The pattern's guards, the CI form, and the
instantiation roster live in the pattern's home and are not
restated here.

## Environment note

On hosts whose git is wrapped (the hub VM's agent shells force
`core.hooksPath=/dev/null` for plain invocations and quarantine
repo-local config keys), the hooks fire through the caller's
lever — `git -c core.hooksPath=.githooks pull` — and partner
resolution rides the declared sibling default. The pattern's
home denominates this in full; on an ordinary clone the one-time
config suffices as written.
