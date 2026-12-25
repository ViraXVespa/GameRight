## The dispatch-time consultation: `gameright status gate-check`

`gates-check` verifies the registry; `dispatch-check`
compares a dispatch entry's named gates against it.
Neither answers the question a dispatcher stands on
before an entry exists: does a registered gate cover
the act about to be dispatched? `gate-check` is that
consultation (issue #1043) — the same registry, read
fresh through the same parser, judged against one act.

The act is stated in stated scope terms
(`--term`, repeatable; `--act` names it for the
record), and a gate states its scope the same
way, with an optional `**Scope:**` field on its entry:
a comma-separated list of terms. Terms normalize
identically on both sides — case-folded, whitespace
squeezed — and matching is exact equality over the
normalized terms: no substring, no stemming. A gate
that means wider coverage states more terms. An act
stating no terms is refused: coverage stated
from nothing would be a vacuous clearance.

The verdict's states are four. **blocked** — a
standing gate (WAITING or PARKED) whose Scope terms
meet the act's covers it: the run fails, naming each
covering gate with its release condition (its
`**Releases on:**` field where carried, else its
`**Gate:**` text). **clear** — no standing gate
covers the act on the stated terms and no
residue stands: the dispatch proceeds. **residue** —
no gate covers the act deterministically, but a
candidate stands whose coverage the terms cannot
settle, named for a person's call; the run reports
INFO with `state=residue`, neither a block nor a
clearance. **unverified** — the registry could not
be read, or parsed to no entries at all: never a
pass.

The residue is stated, not hidden: matching a
novel act to a gate's prose is judgment, and the
check names where it sits instead of automating it
away. A standing gate is a residue candidate when it
carries no Scope field (its coverage is its prose),
when it covers the act but carries a cited Override
(whether this act is the override's one signal is a
person's call against the override's text), when its
state cannot be consulted (a word outside the
vocabulary, or an entry out of shape), or when it
reads RELEASED over the act's ground but cites no
releasing event. A gate whose stated scope
shares no term with the act is settled out, whatever
its state; a RELEASED gate with its citation
standing whose scope covers the act is named as a
fact and blocks nothing; an uncited override does
not stand, so a covering gate carrying one still
blocks, with the fact named.

```
gameright status gate-check --registry gates.md --act "print the festival poster" --term print
```

The check's boundaries are the point: it never
releases a gate, never edits the registry, and never
dispatches anything itself. The registry path
resolves exactly as `gates-check`'s does, and with
`--registry` the config is not loaded at all.
