# The showcase site — how it is built

`site/` at the repo root is GameRight's feature showcase (issue
#145): a showroom floor whose job is one question for a visitor —
*is what this offers something I would want?* It is an alternative
landing page to the README, organized by the visitor's problem (the
four canonical agent-project situations), with one page per toolset
department and one feature card per command.

## The floor is generated, never hand-written

```bash
python3 tools/showcase.py            # rewrite site/
python3 tools/showcase.py --check    # RESULT FAIL if site/ is stale
```

The site is derived content, and derived content pays
no gate tax (issue #736): no PR hand-carries a regeneration.
Since issue #1747 the site is not committed at all — an
unversioned instance, materialized wherever it is read.
The pre-commit hook (`gameright setup hooks`) re-renders
it locally in the commits that touch its inputs under its
double-render idempotence law (the render stands in the
working tree, git-ignored), the verify read
(`gameright setup verify`, the checks workflow's
generated-surfaces job) renders it in a scratch tree and
judges the render's settle, and the Pages deploy below
regenerates from the landed tree and verifies the
regeneration before uploading. What the tests pin is the
property that regeneration stands on: a fresh generation
is clean, deterministic, and settled. `--check` remains
the honest read of a materialized copy — a stale read is
information, not a verdict on a change.

The generator (`tools/showcase.py`, stdlib-only) builds the site
from three inputs:

- **`generated/catalog.md`** — the define-once registry's index.
  Departments and cards come from here and nowhere else, so the
  showroom can never claim a command the tool does not have.
- **The framing, composed at build time** — the curated layer: the
  authored shell in `tools/showcase/framing-shell.json` (the four
  situations and their proof status, each department's who-it-is-for
  and situation, the try-it routes, the support lines) plus one
  fragment per command in `tools/showcase/framing/<command id>.json`
  (a plain-words *produces* line for every command that has no
  captured example, and its `package`/`docs` overrides where it
  carries them). Each command's entry rides with the landing that
  carries the command; no landing edits a shared registry file
  (GR #2232). It also declares which distribution each card's try-it
  names: a department's `package` is the default for its commands,
  and a command served by a different distribution than its
  department's default (the Godot halves of `look` and `prove`,
  core's commands inside the `doc` and `prove` groups) carries its
  own `package` — and, where its department's docs page defers to
  another page, its own `docs`. The mapping is declared here
  because the generator also runs where no toolset is installed
  (the Pages workflow regenerates the site with a bare python3,
  so it cannot discover entry points); like core's
  GROUP_PROVIDERS, it is pinned against entry-point discovery in
  the showcase tests, so a command that changes distribution
  fails a test rather than quietly misdirecting the card.
- **`tools/showcase/examples/*.txt`** — the "what it looks like when
  it works" blocks: real captured command output (see below).

Generation validates as it goes: a catalog command with no framing
entry, a framing entry naming a command or department the catalog
does not have, or an example with no RESULT line all fail the build
in plain words. A registry change therefore cannot land without its
showroom card, and the showcase tests pin the completeness
(read over a fresh generation), the generation's settledness, and
the claims discipline: no unqualified token-efficiency claim
anywhere on the floor, the support matrix exactly as published
(Python 3.11+ declared / CI-tested on 3.12, Godot 4), and
portability framed as by-structure — issue #97's reference-project
adoption is named as the one-project evidence it is, never as a
broader verdict. The tests also pin every card's install line
against entry-point discovery (issue #198).

## Captures are real runs

Every example block is the verbatim stdout of an actual run —
against this repo where the command works here, or against a small
fixture built for the purpose (a generated PNG pair for `img`, a
testsrc clip and a one-cue spec for `media`, a messy `.gd` file for
`lint`). Captures are refreshed by hand when a command's output
changes on purpose; each must keep its RESULT line, and the tests
fail a capture that loses it. Captures may show the capturing
machine's paths and dependency versions — they are records of real
runs, not illustrations.

Commands whose honest output needs a Godot game project (most of
`shot`, the Godot halves of `prove` and `lint`) carry the framing's
produces line instead of a block. Nothing on the floor is a
mock-up of output.

## How the showroom meets `gameright ship`

The issue asked for the showroom to be produced by GameRight's own
ship Pages export — the dogfood being the point. When the floor was
built, it could not be: the ship pages target exported only a
*Godot Web build*, and no ship route published a *content* site.
That gap was filed as issue #154 and has since landed: a tree may
declare a content source for its pages target, and this repo does —
`design/routes.yaml` declares the showcase itself (`ship: target:
pages, source: site`), so `gameright ship check` proves the floor
ready and `gameright ship export` assembles it into the publish
folder. Generation still belongs to this generator (ship assembles
what generation wrote; it does not generate), and deployment stays
the manual Pages workflow below — ship assembles, it does not
publish. The `ship check` capture on the ship department page is a
PASS run against a small declared fixture tree, not against this
repo: run here, the check would quote the site folder's own byte
total, which the capture itself then changes.

What the showroom takes from the ship machinery is its assumption
about where a tree's Pages site lives: `ship notes` publishes into
`<root>/site` by default, so the generated site lives in `site/`.

## The signaling demo (`site/signaling/`)

Beside the floor, the generated site carries the signaling demo
(issues #953, #962): one page rendering the signaling journal as
the house at work — the desks, each by its own colour, and under
each desk its workers visualized on the work in their hands —
across DepthDriver, WhatDwellsBelow and GameRight, so the Author
can see what desks are doing and what their workers are doing as
the signaling build (#951) lands. #953 first shipped the page as
a movement feed fed by a committed export; the Author's verdict
was that a feed shows the plumbing, not the work, and her
correction of 2026-12-17 re-based the data path — **the board
reads the live journal, not an export** — so #962 rebuilt the
rendering around the fold and retired the export apparatus,
under the design record of the plan's §6 and her phone writeup:
squares for desks in distinct colours, triangles for workers in
shades of their desk's colour, depth levels
(Main Chat / +Desks / +Workers), and the animations-off state as
the working state.

The demo is one more file in the generator's render map:

- **`site/signaling/index.html`** — the page shell. It reads
  the serve's state route at view time (the page's `STATE_URL`
  constant names it; the wake stream at `WAKE_URL` wakes its
  gather). The answer it binds is the serve's one /state
  answer — the bindings document (Step 6e, GR #2993), the
  same for the public reader and the credentialed alike:
  under `state`, each member the rows of the view its
  picture binds, read at the asking; under `presentation`,
  the generation alone — the layer's latest movement
  moment in its ISO text, the answer's version and the
  page's change test (equality of the text; the wake
  publishes the generation when the layer moves, and a
  wake or a poll re-reads /state and binds the live
  answer). The composed document the answer replaced
  stands retired with its refresh cycle — no read_state,
  no standing_state stands behind the route — and a layer
  carrying no movement answers no document at all: the
  serve refuses the read with its named 503. In the state
  life the page binds the state form's bounded document
  instead. A page that can reach neither states its boot's
  end rather than falling back to a lagging feed (the
  feed route stands retired, GR #1769; the page's feed
  routes stand in design/signal-board-views.md, GR #2894).
  The fold is per item, per worker, per desk (an item's position
  is its latest movement; an item stands with the worker of its
  latest claim); each shown ref's current state resolves live
  from the public GitHub API at render time, a failed live read
  leaves the line standing on the journal's record, and a served
  feed older than a minute wears the stale banner — the
  freshness bar is seconds.

## Deployment (a later, separate step — not done by any PR)

The workflow `.github/workflows/pages.yml` is **manual-trigger
only**; merging anything in this repo deploys nothing. When the
site is to go live, a human:

1. Repo **Settings → Pages → Build and deployment → Source**:
   choose **GitHub Actions**.
2. **Actions → “Pages (showcase)” → Run workflow.** The workflow
   regenerates the site from the checked-out tree
   (`tools/showcase.py`), verifies the regeneration is clean and
   settled (`tools/showcase.py --check` over the regenerated
   files), then uploads `site/` as the Pages artifact and
   deploys it. What deploys is always a fresh generation of the
   landed tree — no committed copy stands, and none is wanted.

To make pushes to main redeploy automatically afterwards, add a
`push` trigger for the `site/**` and `tools/showcase/**` paths to
that workflow — deliberately left off until the site is live and
wanted.
