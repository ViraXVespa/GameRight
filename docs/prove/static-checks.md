## The prove static checks: `gameright prove <contracts|catalogs|mcp-parity|load-graph|docs-size|file-cap|facade-graph|selftests|affected-tests|classify|prove>`

The first batch of the prove group: the demo's `check.py` static checks
rebuilt as one verification surface. Each takes `--root <tree>` the
same way (default: the project tree the working directory is in) and speaks the same RESULT
grammar; a tree that legitimately lacks the thing being checked
degrades to a plain-words INFO result with exit 0, and a real violation
is FAIL with exit 1.

```
gameright prove prove --range origin/main...HEAD --root ~/path/to/game-repo
```

- `contracts` — the CLI contract (the demo's `tool-cli`): every
  registered command's handler resolves, the CLI parser carries every
  command, MCP tool names are unique. Checks this repo's own registry,
  so it takes no `--root`.
- `catalogs` — catalog vs definitions (the demo's `tool-docs`): a
  tree's `generated/` surfaces match the registry, and every
  `gameright <group> <name>` reference in its docs names a real command.
  The job index (`generated/jobs.md`), generated with the catalog,
  fails this check when a command has no row or a row names no
  command (issue #1811). A byte-stale surface still earns the
  regeneration note, not a failure (issue #732).
- `mcp-parity` — the MCP parity check (issue #1191): over the status,
  signal and watch roots, the server's `tools/list` is diffed against
  the registry it loads, every scope op must carry its own ACCESS
  classification, the dispatch hard-refusal set must be exactly the
  named set (`status landing-check`, `doc mcp`), and every scope op
  is exercised through an in-process read-only server — read ops
  answered or stopped at the params line, write ops stopped at the
  read-only gate. Checks the install's own registry, so it takes
  no `--root`; under a partial install it names the scope roots
  absent and judges what stands.
- `load-graph` — `design/routes.yaml` vs the design docs: every doc
  routes names exists, and every design doc is routed (changelog, refs,
  and tasks folders exempt). Where the folder indexes declare the
  status vocabularies (the status keys of docs/doc.md), it also
  validates the routed docs' `Status:` headers and the indexes'
  Status columns against the declared words — kinds against the
  kinds, lifecycle against the lifecycle, the axes kept separate;
  an axis the indexes do not declare is reported as not judged,
  never silently passed. The same check also holds the two folder
  indexes against the filesystem (issue #179): every Doc row in
  `design/README.md` and `protocol/README.md` resolves to a real file,
  and every non-exempt doc in either folder carries a row — a doc
  rowed twice in one table fails as a duplicate, while a folder with
  no index degrades to a plain line, the surfaces being à la carte.
  It also enforces the routes buckets a
  tree declares (issue #187 — the demo's checker enforced all three;
  an absent or empty bucket is not judged):
  - `conflicts_with` — `{source: [target, ...]}` naming doors, jobs,
    gates or routed docs that must never be read together. An
    unknown source or target fails, and a declared pair whose
    trigger phrases (`read_when`, a gate's `when`) share a content
    token fails: the pair is declared un-readable-together
    precisely because their triggers overlap. A job's trigger
    tokens are its owning door's; a doc named by path takes the
    tokens of the doors and gates that route it.
  - `boot_max` — `{boot path: [doc, ...]}`, the maximal read set
    for one of the tree's `boot.paths`. A key naming no boot path,
    a boot path with no entry, a listed doc missing from the tree,
    or an entry missing the boot doc itself or the agents file
    fails; and a boot doc that instructs its reader to open a doc
    outside its set fails (citations of recipes, gates, indexes,
    skills, worker jobs and exempt docs stand outside any one
    boot read, as in the demo).
  - `boot_budgets` — the byte budgets for the boot files, declared
    in routes.yaml beside `boot_max`: `files` caps one file's
    size, `sets` caps the summed size of files read together
    (`{name: {bytes, files}}`), and `unbudgeted` names boot files
    deliberately left without a per-file cap. When budgets are
    declared, every `boot_max` file needs a cap or an
    `unbudgeted` entry, and a file or set over its budget fails.
  - `fetch_ban` — `{doc: [phrase, ...]}`: a banned phrase found
    in its named doc fails, naming the phrase and the doc.
  - Status truthfulness (issue #181): a doc whose declared
    lifecycle is the vocabulary's not-started word — but whose
    body carries a settled-decision record — fails, naming the
    doc and both signals. The lifecycle is judged against the
    tree's own closed vocabulary, declared in the folder
    indexes' Status keys (issue #155): a design doc's lifecycle
    is its row in the design index's Doc | Covers | Status
    tables, a protocol doc's is its protocol-index row and its
    own Status line (a design doc's Status line carries its
    *kind*, a separate axis, and is never read as a lifecycle).
    Which declared word means not-started is read off a small
    closed lexicon of not-started spellings (`open`, `not
    started`, `not-started`, `unstarted`, `queued`) intersected
    with the declared set; a tree that declares no vocabulary,
    or whose vocabulary has no not-started word, gives the check
    nothing to judge and it stays silent — no invented default.
    The settled-decision signal is deliberately narrow, the
    shape the starter's protocol template ships: a `## Decided`
    section carrying a ruling as a list item with a real digit
    date and no `<angle-bracket>` placeholder text. That bar is
    what makes the verdict a FAIL rather than a warning: the
    template's unfilled form (`- <YYYY-MM-DD> — <the decision
    …>`) has no digit date and is bracketed, so a starter-laid
    tree passes as laid, and a doc merely *discussing* options —
    prose, open questions, an empty or undated Decided section —
    carries no ruling and is never flagged. Only a dated ruling
    written into the prescribed record contradicts the earliest
    lifecycle word; a decision recorded only in free prose is
    the owner's to promote into the record, and until then there
    is no second signal to contradict the first.

## Session reads before the first ask: `gameright prove load-audit`

Restored from the demo's `check load-audit`. It reads one Build
session's `chat_history.jsonl` (`--session DIR` or `--file PATH`) and
reports what the session read before its first question, by kind, which
of those reads it never named again, and where the slice start and the
route listing ran. A doc that shaped work silently can show up as never
named again, so confirm before trimming anything on that list. The
report is advisory and ends INFO. A missing log, or no session named,
says so plainly and audits nothing.
