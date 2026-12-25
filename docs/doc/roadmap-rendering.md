## Roadmap rendering

**Rendering** (`render`) regenerates every output from the
source plus the derived state: `list`, `show`, `render` and
`check` read the cited issues' live states through the `gh` CLI
(the repo is `--repo owner/name`, or inferred from the tree's
git origin) and compute each cited item's state on the spot.
Every such output names the derivation — which items' derived
states differ from the stored fallback, or that the board
agrees. When the board cannot be read whole (no `gh`, no
inferable repo, no network, or a cited issue that does not
answer), derivation degrades honestly: the surfaces fall back
to the stored statuses, the output labels itself source-state /
UNMEASURED against the board, and `check` returns INFO for the
derivation pass instead of failing an offline run or silently
passing it. The outputs themselves are: the progress block between
`<!-- roadmap:begin -->` / `<!-- roadmap:end -->` markers in the
tree's README.md — overall progress with a bar, the groups with
their derived states, the holding-pen count — a full
`ROADMAP.md` at the tree root (progress, the group table, the
pace read when the roadmap carries dates, the sequential
what-remains list with any subgroups, stretch and holding-pen
sections, and completed work grouped by group), and
`roadmap-badge.json`, a
[shields.io endpoint](https://shields.io/badges/endpoint-badge)
badge carrying the same derived counts (holding pen and
not-yet-counted stretch excluded). Embed the badge in any
README with one line:

```markdown
![roadmap](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/<owner>/<repo>/main/roadmap-badge.json)
```

The project places the markers where the progress belongs; when
they are absent, render refuses in plain words and writes
nothing. `check` validates the source (mode rules, unique kebab
ids, declared groups, known statuses, well-formed dates), fails
an item citing no issue and not marked `manual:` with a reason,
and fails when any rendered output — block, `ROADMAP.md`, or
badge — disagrees with the derived state, so a hand-edited
render — or a roadmap frozen while its issues closed — is
caught the way a stale catalog is. Every surface renders
through the one model and derivation in
`gameright.doc.roadmap` — the README block, `ROADMAP.md`, the
badge, `list`/`show`, and the MCP tool (which dispatches to the
same handler) — so they cannot disagree. A tree with no roadmap
degrades to a plain-words INFO, like the rest of the group.
This repo dogfoods it: GameRight's own `design/roadmap.yaml`,
README block, `ROADMAP.md`, and badge are maintained with these
commands.
