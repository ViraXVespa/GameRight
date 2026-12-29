## Recipes: the standing proofs, addressed by door and job

A proof stands at an address. Each recipe names the
door.job of the work it proves — the address this tree's
routes declare for that work, in `design/routes.d/` — and
the proof command that stands at it. A seat proving work
at an address runs its recipe; it does not improvise a
check. The cheapest-check rule governs which recipe
answers: the cheapest check *that would fail if the change
were wrong*.

Recipes grow with the work: if a proof needs a check no
tool does, extend the library in the same job and add its
recipe here. An unsupported impression is never
substituted for a check.

Prove has two halves, and the recipes stand in their
half: the cheap gates run locally, in the seat's own
tree, in seconds — a PR red on a cheap gate is a Prove
step skipped — and the heavy half runs on the board, in
CI, read to green through the watcher
([pr-verify](../status/pr-verify.md)).

| Address | Recipe |
| --- | --- |
| prove.sizes | `gameright prove file-cap` and `gameright prove docs-size`, run locally before the PR |
| prove.static-checks | `gameright prove contracts`, `gameright prove catalogs`, `gameright prove floor-check`, `gameright prove word-ban`, run locally before the PR |
| prove.selection | `gameright prove affected-tests --pr` — the run plan at suite grain, derived from the tree's own declaration |
| prove.cases | `gameright prove cases` — the tree's cases as the routing table; the umbrella runs the selected cases beside the built-in checks |
| prove.triage | `gameright prove triage` — a red umbrella read the way the failure arrived, each failure named to its species |
| prove.baselines | `gameright prove baselines` — every standing baseline judged in one read; a re-save banks only under the raise discipline |
| doc.code-map | `gameright doc code-map check` locally; `gameright doc code-map sync` is the landing regeneration |
| status.pr-verify | the board's verdict on an open PR, read through the serve form — the heavy half's read |
| any door, any job | the umbrella, `gameright prove prove`, over the change's own range; and a `changelog/unreleased/` entry, judged by `gameright doc changelog check` |

The starter carries this same form into installs: the
laid-down `protocol/prove.md` states its recipes at the
addresses its own skeleton declares, so an adopting tree
inherits the tying, not an untied list.
