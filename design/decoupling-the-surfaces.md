# The surfaces, form by form

Status: current plan  
Read when: how each generated surface decouples — what its PR carries, where its generation is performed, and the one named exception

Each surface below is stated in the same shape: the coupling as it stands, and the form the doctrine gives it ([decoupling.md](decoupling.md)). A surface's form is priced on GR #2027's face; this record is the design the builds conform to.

## The changelog — numbers at the merge

Today the entry rides labelled under `changelog/unreleased/`, its count one past the week's standing counts in the live chain; `changelogland` assigns at landing but on the branch, against the live base — a landing slipping between the assignment and the merge takes the count first, and the doubled count is the species GR #2067's prevention names and GR #2069's renumber cures.

The form: the entry rides **unnumbered** — `next-<slug>.md`, its bump and prose byte-identical from authoring to landing (the Author's ruled form stands: the entry in the same act, same PR). **The merge assigns the number, in landing order** — the landing date's week under the declared epoch, the count one past the week's standing counts in main's chain at that moment, which by construction includes every earlier landing and no later one. One allocator, acting serially on the chain it itself maintains: a collision is impossible by construction, not cured after the fact. The PR-side check judges the entry's form, never its number; the prevention, the renumber, and the reservations machinery retire to historical cures — the state they police cannot form.

## The baselines — claims unchained, chaining at the merge

The records already merge by construction: a record's identity is its content digest, so two branches' different decisions are different files and the same decision is the same file. What couples is the **chain** — each record's `after` names the entry's standing head as read in-branch, so two PRs banking the same entry off the same head write two records neither of which succeeds the other, and the fold reads two heads: a fork, refused until a later save's resolve record composes it (PR #2091's landing bank is the specimen).

The form: PRs carry the bank's **claims** — the decision (baseline, kind, key, entry) with no `after`. **Chaining is allocated at the merge**: the standing landing derivation, run on the merged tree, chains each claim from main's standing head in landing order and writes the records in their standing digest form — two claims on one entry chain serially, the second succeeding the first, and a fork cannot be written. Standing records keep their form; the grammar change is only in what a PR carries, and it stands for the Author's look. The materialized files (`design/file-cap-baseline.json`, `design/docs-baseline.json`, `design/script-cap-baseline.json`) are renders of the fold: they stop riding in PRs, and machinery materializes them on main in the same landing act. The PR-side check verifies claims are well-formed and priced (the `--allow-raise` authorisation judges the claim, unchanged); the chain's verdict is a landing-act signal on main.

## The registry surfaces — renders at the merge

`generated/catalog.md`, `generated/jobs.md`, `generated/mcp_tools.json` are pure renders of the command registry. Today any PR touching a command regenerates them in-branch, and the `prove catalogs` guard holds the rendered files against the definitions inside the PR — which is what makes the render a PR payload at all.

The form: the renders leave the PR payload, and they leave the tree. The registry's definitions are the single source of truth; a render is a derived view of them, and no reader is owed a committed copy — the committed files were a cache, and they give way to the sources and a pointer to the published render. The surfaces render at the **Pages publish**, from the landed tree, always fresh against what stands on main; a reader who needs one sooner pulls the published render, or renders from the sources on demand — the merge-render tool stands as that on-demand render. The guard's object changes: the PR-side check verifies the registry's definitions, which ride as ordinary code. GR #1811's job-first index keeps its measured win: the same render, published, not lost.

## The code-map — rendered from sources only

`design/code-map.md` renders from the code roots and `design/routes.yaml`. Its coupling specimen (DD #2882): on a merge-up, the regeneration over the textually auto-merged tree doubled a row — the row stood on both sides of the merge, the auto-merge kept both copies, and the render, reading the standing file's rows as part of its input, kept both. A path routed to no merge driver, folding over its own output.

The form: the map renders **from sources only** — code roots and routes, never a standing copy — at the Pages publish, and leaves the PR payload and the tree: the committed map was a cache of its own render, which is what the doubling fed on. A render that derives from sources is idempotent over any tree it is given, so the doubling cannot form. The one priced requirement: the sync's derivation must be proved source-pure. GR #2021's judge keeps its read; the render is what changes.

## The roadmap, the showcase — pure renders

`ROADMAP.md` and `roadmap-badge.json` render from `design/roadmap.yaml`; the showcase site renders from its script over the packages. Both take the registry surfaces' form whole: leave the PR payload and the tree, and render at the Pages publish — the showcase is the publish's own site, and the roadmap's stored state is its source file, so render and state cannot part the way GR #2039 priced.

## The fingerprints — earned on the merged tree

A fingerprint is not allocated or rendered but **earned**, by a run against a tree — and its coupling is that the earning is keyed to the exact merged pair, so main's move re-opens it (DD #2872's specimen: re-recorded at successive merged trees, 134 then 135). The form: the earning happens on the merged tree, once, by machinery — the board's post-merge run is that act — and no fingerprint payload rides in a PR. The price is the run's cost paid once per landing instead of once per merge-up: the baseline's ~45 re-earns against one earning per landing is the saving, not a cost. A PR's verdict cites its own selected run (the prove system's prong); the fingerprint it earns is main's, at the merge.

## The workflows — the named partial exception

`ci.yml` and the sweep workflow are generated from `design/`, `coupling.toml`, the deps declaration. This surface **cannot take the form whole, for a structural reason**: the act that renders on push to main is itself a workflow. A change to the trigger workflow's own substance cannot be rendered into being by the act it triggers — the bootstrap problem — and a generated workflow landing broken on main breaks the rendering act for every surface behind it, where any other surface's broken render is one act's signal.

The priced form: workflow *content* renders at the serializing point like every other surface; the trigger workflow stands hand-kept, minimal and stable, outside the generated set; and workflow changes keep a PR-side verdict — the board running the candidate workflow on the PR is a genuine check on a genuine risk, not a render policed in-branch. The exception stands for the Author's look, not folded silently; by terrain it sequences behind GR #1972 and GR #2017.
