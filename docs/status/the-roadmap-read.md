## The roadmap read

The roadmap half reads the repo's own `design/roadmap.yaml`.
Where the text comes from is the watch's **read source**:

- **`read: checkout`** (the default): from the local checkout
  named in `checkouts:`. No checkout configured: the section is
  omitted and a note says so. This is the mode for offline use
  and for roadmap work that is not pushed yet.
- **`read: github`**: from the repo's default branch on GitHub,
  through the same `gh` CLI as the issue/PR reads. No local
  checkout is consulted at all, so a stale or missing one cannot
  freeze the numbers — the failure this mode answers is a hub
  checkout silently reporting an old roadmap as current. A
  `checkouts:` entry for a repo read this way is unused, and
  the packet's section notes say so.
- **`read: db`**: from the signal domain's prepared views on
  PostgreSQL — `standing_status_issues`,
  `standing_status_pull_requests`, and
  `standing_status_documents` (issue #1845). The window
  counts, the roadmap derivation, and the door counts are
  read from those views. Provenance names the database and
  the time it was read (`db <database>@<read time>`), the way
  a GitHub read names `github main@<sha>`. The connection
  string never stands in this file. `db.deployment` is the
  path of the signal deployment; the packet reads that
  deployment's journal when the journal is PostgreSQL. A db
  read that cannot answer — a view that did not answer, a
  row with no `opened_at`, a closed issue with no `closed_at`,
  a merged pull request with no `merged_at`, or a document
  listing that carries no design documents — fails named in
  the run's output. It does not fall back to a stamp or a
  carried figure, and it does not call `gh`. A listing that
  answered and omits `design/roadmap.yaml` omits the roadmap
  section; one that omits `design/routes.yaml` omits the door
  axis. An empty roadmap body, or a roadmap outside the
  summary subset, is a named note and holds the watermark.
  The checkout and github reads are unchanged.

The source is layered like the output mode: `--read` wins for
one run, then the requester profile's `read:`, then the config's
top-level `read:`, then the `checkout` default. The top-level
`read:` may instead be a map — a `default:` entry plus one
entry per repo — for a pool that mixes the two:

```yaml
read:
  default: github
  acme/widgets: checkout
```

Either way, the summary mirrors the roadmap model's counting
(the plan counts; stretch joins only in the stretch phase; the
pen never counts), computed by one small summary reader in
core — one parser. Checkout and github are the two file
transports; `db` is the third, and it feeds the same reader
from the document view. A source outside the subset
degrades to a note, never a guessed count. The reader mirrors
the model's derivation too (below), and the mirror is pinned
rather than trusted: the doc toolset's test suite runs shared
roadmap fixtures through both readers and asserts the same
derived verdicts. A repo with no
roadmap file — in its checkout, or on GitHub, or, on a db
read, when the document listing that answered does not carry
`design/roadmap.yaml` — omits the section silently: the repo
has no roadmap, and the packet carries no placeholder for one.

Because a read always stands on some copy, the packet says
which copy. A checkout read carries `roadmap.checkout`
provenance — the checkout's git HEAD short sha and branch, and
whether the roadmap file itself has uncommitted changes (the
dirty scope is the roadmap file, not the whole tree: the packet
reads exactly that file, so unrelated work in progress
elsewhere does not make its numbers stale). A stale or wrong
checkout wired into `checkouts:` is therefore visible in the
packet itself, in the JSON and in the summary line, instead of
reporting old progress under a clean PASS. A checkout that is a
plain folder without git reports `versioned: false` — the
section still works, the signal just says what it is — and a
git probe that fails degrades the provenance fields to `null`
(unknown), never the section with them. A GitHub read carries
`roadmap.github` provenance instead — the default branch's
name and the blob sha the API returned — under a different key,
so the two sources cannot be mistaken for each other.

A failed GitHub roadmap read (no network, `gh` not signed in)
degrades that repo's roadmap section to a note and holds the
repo's watermark, exactly like a failed issue/PR read: the
packet still carries the repo's issues and PRs, and the next
run re-covers the window.

### Derivation

The counts are derived, not trusted from the source — the same
model `gameright doc roadmap` computes with. An item citing
issues (`issue: 123`, or a list, plus any "also cites #N"
clauses in its `title`/`want` prose — the multi-issue
convention some roadmaps record there, collected with the
doc reader's strict list rule: numbers joined by commas,
"and" or "&", where a #N after other prose words is a
mention, not a citation) takes its state from the board:
done when every cited issue is closed, in progress when
some are, planned when none is. A `manual:` item keeps its declared
state; the stored `status:` of a cited item is only the
fallback for when no derivation stands behind the figures.

Derivation runs in **github read mode**, where the roadmap
text and the issue states come from the same GitHub universe
in the same run: the states are the packet's own issue read of
the repo, no second read is made. In **checkout read mode**
the text is a local copy whose relationship to the live board
is exactly what is unmeasured, so nothing is derived there.
And a cited issue missing from the run's issue read — it may
not exist, or the read was partial — degrades the whole
derivation: a partial read is no read, never half a derivation
presented as whole.

Either way the section says which happened. A derived section
carries `roadmap.derivation` as `{"state": "live", "changed":
[...]}` and the summary line appends doc's own line — "state
derived live from GitHub issues: …" — after the provenance.
An underived one carries `{"state": "source-state", "reason":
...}` and the line reads "state NOT derived: …; the state
shown is the source's stored status — source-state,
UNMEASURED against the board", so the `main@<sha>` provenance
beside it never silently covers a figure that was not derived.
A roadmap citing no issues carries no `derivation` entry at
all: there is nothing to derive and nothing to confess.
