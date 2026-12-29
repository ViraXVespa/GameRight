## The claim act: `gameright status claim`

The worked walk of claiming — both board forms, the steps
in order, the defect forms — stands in
[practice/claiming.md](../practice/claiming.md); this page
is the command's manual.

The ledger reads the §3 grammar; this command performs
it. `gameright status claim --repo owner/name
--issue N --agent NAME` performs the claim act on one
issue as one atomic operation:

- **The grammar block, posted by construction** — a
  comment opening with `/claim`, carrying `Agent:` /
  `Row:` / `Date:` lines, composed by the tool and
  verified against the ledger's own parser before it
  is posted, so the ledger reads the tool's output as
  a well-formed claim because it cannot be anything
  else. `--note` appends prose after the block, as the
  board's real claims carry. `--agent` is required: the
  grammar's identity is never defaulted.
- **The board's claim label, in the same act** — the
  `claimed` label applied to the issue; a board that
  does not carry it gets it created with the protocol's
  standing description, as adopting the act on a board
  includes its label. Comment first, label second —
  the comment is the claim's substance, the label its
  cache. After both, the act re-reads the issue
  through the ledger and verifies the claim standing,
  keyed as derived, with the label beside it; either
  half missing is named a half-act with its remedy,
  and a re-run completes it (the standing claim is
  read, no second block posted, the label applied).
- **The Row keyed from the triage derivation, never
  typed** — the issue's derivation record (the body's
  record wins, else the first record-carrying comment:
  `Row (predicted): <slug>`, or the `Row: none — …`
  exception) supplies the key. A record naming a row
  yields `<slug> — batch: <batch>` — `--batch` names
  the work, the one free-typed field, and is required
  there; a door record yields `none — door:<door>` and
  refuses a batch. The door is accepted only when
  `design/routes.yaml` on the target repo names it.
  That file is the single source of truth for doors;
  the command reads it and keeps no second list. A
  `task:*` label (page, supply, router, claims, and
  the rest) is grouping, not a door. Dispatch by door
  means a door named in `design/routes.yaml`. A name
  the file does not declare, or a map that was not
  read, refuses in plain words and posts nothing. A
  record declaring no row and no door, or no record at
  all, refuses the same way: the tool accepts no
  free-typed Row, because a Row typed from memory is
  the failure the command exists to retire. A row slug
  is still the derivation record's; a wrong slug
  standing on a record is rows-check's named defect,
  fixed on the record. The code-map's row vocabulary
  is that check's. The door slot is this command's,
  and it binds to the routes.

The guards are the ledger's own read, taken before
acting: another agent's live claim refuses in plain
words, naming the holder — the first claim wins, and
the tool does not manufacture the collision the gate
then names. The same agent already holding the issue
live completes idempotently; the same agent's lapsed
claim takes a fresh block, the renewal. On an `off`
board (the claims mode above) the command refuses in
plain words, naming the mode and where it is set — the
tool declining to act, stated as such.

With `--release`, the same command performs the
release act: it posts the `/release` block (the
release grammar above) ending the named agent's own
hold — a release naming another agent refuses, naming
the holder; a lapsed claim is already back in the
pool and refuses as nothing-to-release; an
already-released hold completes idempotently. The
`claimed` label is removed only when the verification
re-read shows no live claim remaining on the issue —
another holder's live claim keeps it standing, and the
run's lines say why it stays. The command is a write:
it posts to the board, and MCP classifies it so.

**On an assignment-form board** the command declines,
and the comment form's acts never run: the form's hand
acts retired with GR #1729, because claiming there is
programmatic — the event that triggers work on the
issue effects its claim in the domain layer's
derivation, and the worker's finish, departure or death
releases it. The act answers in plain words (the
`claim-gate-retired` refusal) and writes nothing:
no assignment is set or cleared, no event is appended,
and no token is needed — the token leg retired with the
append it authenticated, and the Row derivation that
served the act's event retires as a claiming gate
with it. The remedy the refusal names is
the mechanism itself: the dispatch's start emission
takes the claim before the seat's first command, and
the ledger reads the standing claim from the
derivation.
