## Step 4 (simple): routing — design/routes.yaml

**Routing — `design/routes.yaml`.** The doors `gameright look
route` reads and `gameright prove load-graph` checks. Every
door carries its jobs: a job names a part of the door's
system and the doc that carries that part — the door's own
doc, or the part's own file — and `door.job` is the address
the tools resolve: the lookups, the context packets and the
prove selection key on it. The format is plain nested maps,
two-space indents:

```yaml
doors:
  gameplay:
    file: design/gameplay.md
    read_when: "quest structure, combat, progression"
    jobs:
      quests: design/gameplay-quests.md
      combat: design/gameplay.md
```

The rule load-graph enforces, both ways: every `design/*.md`
path named anywhere in `routes.yaml` must exist, and every
Markdown file under `design/` must be named in `routes.yaml`
(`design/changelog/`, `design/refs/`, and `design/tasks/` are
exempt). The folder index is no exception: `design/README.md`
counts as a design doc for this rule, so give it a door like
any other (a door named `index` is the shape the worked
examples use) — an unrouted index is the first load-graph
failure most adopters meet. Verified consequence: the moment you add a second
design doc — the code map below, say — load-graph fails with
`design doc not routed in routes.yaml` until you route it.
Give each doc a door, as the example project did for its map:

```yaml
doors:
  gameplay:
    file: design/gameplay.md
    read_when: "quest structure, combat, progression"
    jobs:
      quests: design/gameplay-quests.md
      combat: design/gameplay.md
  map:
    file: design/code-map.md
    read_when: "finding which files a system owns"
    # jobs: none — one index, read whole — its rows are the
    # systems themselves, not parts of a design.
    jobs: {}
```

A door whose doc is one indivisible body states `jobs: {}`
with its reason at its entry, as the map door does above,
rather than inventing parts. The standing maintenance jobs
are no door's: they stand in the file's `worker_jobs`
section, each naming its charter doc.

Adding a doc by hand is that transaction every time — the
file with its prescribed header, the door, and the row in the
design index — so the scaffold does it in one command:

```
gameright doc new quests --read-when "quest structure, rewards" --root .
```

`doc new` writes the doc from the header template (its kind
judged against the kinds your design index's status key
declares), adds the door with your trigger phrases, appends
the index row whose phrases match, and finishes by running
`prove load-graph` over its own work. A name already taken —
as a file, a route, or an index row — and a kind outside your
declared vocabulary are refused in plain words before
anything is written. Protocol docs scaffold the same way
(`--folder protocol`): the file with its lifecycle Status
line, a gate in the same routes file, and the row in
`protocol/README.md`. A tree with no indexes yet is refused
with `gameright setup starter` named as the way in — the
scaffold adds to a laid-down system, it does not half-create
one.

The same file also carries the tree's **code roots**: a
top-level `code_roots` list naming the directories the
project's own code lives in — the live-code universe
`doc code-map check`, `prove script-cap`, and the lint
group all read:

```yaml
code_roots: [src]
```

Undeclared, the roots are `scripts/` and `tools/data/`.
The declaration is how a project whose code lives elsewhere
tells the checkers where it lives, without moving anything;
a declaration that cannot be read is refused plainly by
the checkers rather than silently defaulted past.
