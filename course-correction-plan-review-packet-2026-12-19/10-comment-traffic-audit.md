---
id: comment-traffic-audit
date: 2026-12-19
kind: audit
sources:
  - house coordination record: coordination/comment-traffic-audit-2026-12-19.md
---

# Comment traffic audit — 2026-12-19

The Author's words (2026-12-19 06:23 CST): "You guys write a ton of
comments and stuff that really doesn't need to happen.
Overdocumentation clogs up pipes, you know."

Measured by reads only (`gh api`, GETs — no content budget spent).
Window: 2026-12-18 12:23 UTC → 2026-12-19 12:23 UTC (24 hours).
Surfaces: issue comments and PR review comments on DepthDriver,
GameRight, WhatDwellsBelow, WhatDwellsBelow-demo. PR review
comments in the window: **0**. Comments on PRs at all: **0** — every
comment in the window stands on an issue.

## The total, against the budget's shape

- **1,903 comments in 24 hours** — 1,757 posted as ViraXVespa (the
  house acting as her), 146 by github-actions[bot]. ~1.9 million
  characters. 529 distinct issues touched.
- Average pace ≈ 79/hour looks safe against the 500/hour
  content-creation cap. The average is not the shape. The traffic
  arrives in machinery bursts:
  - **Peak rolling 60 minutes: 510 comments** (starting
    2026-12-19 11:13 UTC) — comments alone, before any issue
    creation or other content-generating request in that hour,
    over the 500/hour cap. This is the hour the routine filing
    tripped the secondary limit.
  - **Peak rolling 10 minutes: 465 comments** — a single
    reconciler burst.
  - Peak full clock hour: 353 (2026-12-18 18:00 UTC), of which
    308 were reconciler flags.
- Both bursts are the same act: a reconciler cycle posting one
  templated flag comment per open issue.

## Counts by repo and class

| Class | DepthDriver | GameRight | WhatDwellsBelow | Demo | Total |
|---|---|---|---|---|---|
| Reconciler flags | 217 | 42 | 579 | 0 | **838** |
| Ordinary discussion | 151 | 256 | 18 | 0 | 425 |
| Claim/release | 201 | 168 | 10 | 0 | **379** |
| Landing records | 70 | 87 | 22 | 0 | 179 |
| Sorter notices | 37 | 0 | 0 | 0 | 37 |
| Census/audit notes | 9 | 11 | 2 | 0 | 22 |
| Batch receipts | 15 | 1 | 0 | 0 | 16 |
| Relay/report | 4 | 3 | 0 | 0 | 7 |
| **Repo total** | **704** | **568** | **631** | **0** | **1,903** |

Classification is by the act the comment performs, read from its
body (markers, flag names, claim grammar, landing form). Borderline
comments exist; the class sizes are accurate to the shape, not to
the last comment.

## Duplication, counted as its own class

- **857 of 1,903 comments (45%) belong to a group of byte-identical
  bodies** (≥80 chars). 749 of them are copies beyond the first —
  the same text posted again on another face.
- The largest identical groups are reconciler templates:
  `grouping-no-milestone` posted identically on 80, 60, 56, 46,
  40, 30, 28… issues at a time. 694 of the 838 flags are that one
  flag kind; 573 of them are on WhatDwellsBelow alone — more
  comments than the entire GameRight repo produced in the window.
- In the 12:00 UTC burst, WhatDwellsBelow received 382 flag
  comments covering 191 distinct issues — exactly two per issue:
  the cycle re-posts its flags rather than standing on the one
  already there.
- The claim machinery's bot posted 79 templated notices, 37 of
  them one byte-identical release text.

## The three type cases, verified or refuted

1. **GR #1293's first roadmap-currency cycle fired 221 flags** —
   verified in shape, refuted in form. The roadmap axis's flags
   live in the signal journal as `triage.flagged` events; only 5
   roadmap-form flag comments stand in the whole window. But the
   same machinery's grouping axis posts per-issue comments at
   larger scale than 221: 838 flag comments in 24 hours. The
   journal route already exists and works for one axis; the
   grouping axis never took it.
2. **The claim grammar's one-act-per-comment form** — verified.
   379 claim-class comments across 121 touched issues ≈ 3.1
   comments per issue for what is conceptually one hold: claim,
   courtesies, release, plus the bot's separate release notice
   restating the release act.
3. **Landing records posted on both the issue and the PR** —
   refuted as a volume driver. All 179 landing records stand on
   issues, none on PRs, and exactly one identical-text pair
   stands on two faces (GameRight #1241/#1242, sibling issues of
   one batch). The duplication problem is not landing records;
   it is templated machinery text.

## Dispositions, each with its weighing

### Reconciler flags — 838 (44% of all traffic) → MOVE
What it buys: the flag is visible on the issue's own face. What it
costs: the entire rate-limit incident, twice a day — each cycle's
flags are a pure function of current board state, re-derivable at
any moment, and the cycle re-posts them (two per issue in the
WhatDwellsBelow burst) instead of updating or standing on one.
The roadmap axis already proves the alternative: flags as journal
events, read by the machinery that acts on them. The house is the
flags' only reader, and it reads the journal. Keep: one summary
comment per cycle on the reconciler's own tracking issue, naming
counts by kind. What would change the call: a reader outside the
house who watches individual issues and cannot read the journal.
None exists.

### Claim/release — 379 (20%) → KEEP the binding acts, CUT the echoes
What it buys: the claim is the coordination state itself — who
holds what — and the board is its surface; nothing else carries
it. That earns the claim and release comments their place. What
does not earn its place: the bot's separate templated release
notice (79 comments, 37 byte-identical) restating a release the
release act already records, and the start/finish courtesies
duplicating `worker.started`/`worker.finished` events the signal
journal already holds. Cut the notices and courtesies; the two
binding acts per hold remain. What would change the call: outside
human collaborators reading these boards. None exist yet.

### Ordinary discussion — 425 (22%) → KEEP, with a batch note
This is the deliberation itself: Gather records, design decisions,
verdicts, the Author's own witness findings. GameRight's 256 are
its design surface working as intended. It is the one class whose
cost is the work. One caution: DepthDriver #2340 alone took 93
comments in the window — a single thread becoming a running log.
Its verdict acts earn their place; its running commentary should
batch into per-run summaries. What would change the call: nothing
at this scale; this class is not the clog.

### Landing records — 179 (9% by count, 26% by characters) → KEEP, trimmed
Median 2,326 characters, 496K characters total — the proof record
(PR, local verification, CI/watcher state) that nothing else
carries, and the duplication charge against it is refuted above.
The cost is bulk, not count: records restating what the PR's own
face already says. Keep the record on the issue; shorten it to
what the PR does not carry, with the PR linked. What would change
the call: a journal landing event carrying proof references —
then the comment shrinks to a one-line pointer.

### Sorter notices — 37 → CUT
A templated comment announcing a sort state that GitHub's own
timeline already records (labels and state changes are timeline
events). Buys nothing a reader can use; pure ceremony. If the
sort decision needs an audit trail, it belongs in the journal.

### Census/audit notes — 22 → KEEP
Evidence records, cited by later acts (the census is the carry's
premise). Small count, real weight. Post once on the owning
issue — the few that stand on several faces should stand on one
with the others linking.

### Batch receipts (16) and relay/report (7) → MOVE
Receipts and relays restate, on a board face, what the owning
desk already reported in its chat and what the journal holds as
events. The journal is the report; the board face adds a second
copy that spends the shared budget. Small today; the habit is
the same one that makes the big classes big.

## The class larger than the house believes

Reconciler flags are not a background hum; at 838 they are 44% of
everything the house wrote in 24 hours, and one flag kind —
`grouping-no-milestone`, 694 comments — is 36% of all traffic by
itself. Claim/release at 379 is the second surprise: the house
thinks of a claim as a lightweight act, and it is three comments
and a bot notice per hold. Together with the sorter notices,
machinery-generated comments are 1,254 of 1,903 — two-thirds of
the house's comment traffic is the machinery talking to itself on
public faces, in the Author's name, against her account's shared
500/hour budget.

## Method note

Counts come from the GitHub API's issue-comment and review-comment
listings for the window, classified by body patterns (flag names,
`<!-- dd-claims -->` / `<!-- dd-issue-sort -->` markers, landing
form, claim grammar). Working data and scripts stand at
~/workspace/scratch/comment-audit-work/ for re-runs. Issue
creations and other content-generating requests in the window
were not counted; the 510 rolling-hour figure is therefore a
floor for that hour's content generation, not the whole of it.
