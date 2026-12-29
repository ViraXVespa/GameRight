# Slice: the worker protocol

For an agent starting a piece of work in a tree that carries
GameRight's map (`design/routes.yaml` + the code map's rows,
`design/code-map-rows.md` — the render publishes from it).
A slice is one door.job's work, and its session-plan card is
the session's working state: the kept heads (Outcome, Open
questions, Changed files, Latest results, Approach) over a
tool-maintained context index, with the context packet built
from the index on demand.

The form is the WhatDwellsBelow demo's Build session machinery
(`slice.py` over `session-plan.md`), carried into GameRight
generalized on the carried map (issue #1334): the demo seeded
its card from its own tree; this seed reads the map every
GameRight consumer carries, through the same join the status
packet's door axis uses. What stayed with the game repos is
the demo's programme around the core — the week-branch model,
its commit ritual, and the launcher's folder trust.

```console
$ gameright slice open AREA --job door.job   a worktree, its card seeded, its packet written
$ gameright slice start --job door.job       seed the card here, or print the standing card's law and identity
$ gameright slice plan --job door.job        the mechanical seed (or --refresh to re-seed and replay)
$ gameright slice adjust OP ...              change the index — the index's only writer
$ gameright slice expand [--check|--only ID|--out FILE]   the packet, from the index
```

## Open and start

`slice open AREA --job door.job` creates the worktree on
`slice/<area>` (or `--branch`), seeds its card, writes its
packet beside it, and prints the whole act — worktree,
branch, card, packet, the exclude lines it recorded — ending
with the entering instruction: read `session-plan.md` first;
the packet stands beside it. Steps the tool performs or
requires are printed by the tool, in the act.

`slice start` inside a worktree seeds the card when it is
missing; when a card already stands, it prints the card's
standing law (its header block — the write disciplines) and
its identity, and writes nothing. The standing card is the
session's state; resuming reads it, it is not re-seeded over.

## The survey handoff

`slice handoff` is the other continuity species, its own
instrument: a committed task file, cross-session by design.
A survey session fills it and stops; a fresh session opens
from it. The first run writes the skeleton — Intent,
Decisions, the surfaces and their order, and **the Ledger**:
the handoff's confession, in three named parts (decisions
that were the User's, assumptions carried, also changed).
The second run validates: a Ledger section standing missing
or unfilled refuses the handoff, naming each section; the
validated run stashes the survey session's edits for the
fresh session (the handoff file itself never stashes — it
is what the fresh session opens from) and states what it
did with them, then prints the launcher —
`slice open <area> --door D --prompt-file <handoff>`, the
handoff file carried whole as the new session's first
message — and the survey session's stop, stated by the
tool, not left to its discipline. The handoff and the
session plan are never merged; each names the other as
what it is not.

## The card

`session-plan.md` stands in the worktree root. Its first line
states what it is: same-worktree continuity after a compact —
**not a task file and not a survey handoff**. The two
continuity species stay apart on purpose: a handoff is a
committed, cross-session artefact; the plan is per-worktree
(`slice open` records its name, and the packet's, in the
repo's `.git/info/exclude`).

Two write disciplines share the file, and its header teaches
both at the point of use:

- The **kept heads** are written by hand, above the
  `<!-- gathered -->` marker, in the same turn a fact lands.
  A refresh never drops them.
- The **index and the Approach** move only through
  `gameright slice adjust`. Nothing else writes them.

## The Approach is a gate with a refusal in it

The Approach head — the edit, in the order to type it — has
exactly one writer, `slice adjust approach`, and the writer
refuses: empty text, over 4,000 characters, or a `##` heading
line. Writing it is the forcing that turns a conclusion into
an executable statement before code moves.

Where the slice's work decides something, the card's identity
carries `decides: yes` (the seed's default), and an Approach
must then carry its **weighing** — `--weighing` with the
far-side costs priced, the presumptions named, and what
would change the choice — or it is refused the same way. A
slice that decides nothing is seeded `--no-decides`; the
opt-out stands in the identity, in every packet, never as a
silent default.

## The seed is an index, never a paste

`slice plan` resolves the address against the carried map
**before** writing: an undeclared door, a job the door does
not carry, a system the code-map does not, or a door/job doc
missing on disk refuses the seed, naming each miss — and the
written card is read back and judged against the map a second
time. An address wrong by one letter fails at open, not later
in someone's reading.

The seed itself is shallow and honest: the job doc as a core
body, the door's key files as declared-names inventories,
candidates (the door doc, the files the job doc names) each
carrying a condition, and an `unresolved:` identity line
naming what the job doc named that does not stand on disk.
Item ids are stable across the gather space: a promoted
candidate keeps its id.

## Adjust: bodies are bought, every change is logged

The index is a budgeting instrument: it spends context only
where a name proves relevant. The escalation is deliberate
friction — a file's **names** first; `add-file` for a whole
small file; `add-func PATH NAME` to put one function's body
in the packet. A line range on a GDScript file converts to
its covering funcs, so a range never slides under an edit.

Every op appends its argv and reason to
`_logs/gather/delta.jsonl`. `slice plan --refresh` re-seeds
the index from the map and **replays the log**, so maintained
state survives re-derivation; `--clean` drops the log's ops
instead. An unstated reason stands in the log as `(none)` — a
stated absence, never a silent one.

`adjust report --text ...` writes the gather report, and
with `--halt REASON` also the halt file: while a halt stands,
`slice open` refuses to launch, naming the reason.

## Expand: the packet, from the index

`slice expand` builds the packet from the maintained index
and from nothing else: the kept heads first (Approach
leading), the identity, core bodies pasted whole, candidates
listed with their conditions, and the route card the seed
wrote from the map.

- The packet is small because the **index is stingy**, not
  because a budget trims it. The budget (60,000 characters of
  pasted bodies, `--budget` to move it) is a backstop: what
  it leaves out is listed with the `--only` that opens it,
  never silently dropped.
- `--check` resolves every item and writes nothing; an item
  that no longer resolves is named, and in a packet it stands
  as UNRESOLVED and fails the run — never smoothed over.
- `--only ID` opens one item on demand — a candidate whose
  condition now holds, bought at the moment it is needed.
- `--out session-context.md` writes the packet file. Read the
  packet file freely; read run results through their
  summaries; never open raw logs as a substitute for either.

Where the card's identity names a flow run (`--run` at seed
time), the packet cites that run record's step states as the
Latest results' standing source — cited from the flow's own
record, never copied into the card. A named run with no
record standing is named as absent, not treated as an error.
