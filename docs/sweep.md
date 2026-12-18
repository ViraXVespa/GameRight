# Sweep: the public-surface sweep

For desks clearing a banned text class off a repo's public
surfaces — the work the house did by hand three times in one
day on 2026-12-14: enumerate every hit, classify each one,
excise the standard shapes, verify every edit byte-for-byte,
and write the per-item log. The mechanical half of that work
is this tool. The judgement half stays where it belongs:
with the desk.

```console
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt --history --clone ~/clone
$ gameright sweep surface --repo OWNER/REPO --patterns corpus.txt --dry-run --log sweep.jsonl
```

## The corpus

The banned class is named by a pattern corpus file — one
literal pattern per line, each line carrying a class tag:

```
grant	You have my blanket approval for the Lantern archive.
record	blanket approval for the Lantern archive and the Beacon archive, as well
```

- `grant` — an invocation of the class: text that *uses*
  the banned thing.
- `record` — a ruling record or provenance recital: text
  that *records* the banned thing.

Matching is literal and case-sensitive. The corpus carries
its variants explicitly — a normalized matcher would widen
what the corpus's author wrote, silently.

## The classification

Each hit is classified by shape, never by meaning:

- **block** — a `grant` hit standing alone: its whole
  paragraph, or its whole heading section, is the banned
  material and nothing else, bar markdown dressing. This
  is the one shape the tool excises.
- **woven** — a `grant` hit woven into other text. A
  clause inside a sentence is a sentence-level judgement,
  so it goes to the queue.
- **record** — a `record` hit, whatever its shape. A
  ruling record is not an invocation, so it goes to the
  queue too, default keep.

The queue is printed as its own list at the end of the run
and written to the log with `action: queued`. The tool
edits nothing in it — the calls on the queue are the
sweep's value, not its toil.

## The excision, and its verification

An excision is planned as whole line ranges, with one
blank line dropped at a seam where a removal stood between
two blanks. The plan is verified against the original
before anything is written — the edited text must stand
byte-identical to the original everywhere outside the
excised spans — and after the edit is applied through the
API, the body is read back and required to stand
byte-identical to the plan. Any verification failure is a
hard stop: the run fails, names the item, and applies
nothing further.

Edits are silent. The tool posts no comment, no notice,
nothing about a removal, anywhere.

## History

`--history` extends the enumeration to committed files:
the tip and every commit, read by grepping a local clone
(`--clone DIR`). GitHub code search is blind to committed
files — it answered 0 for a class a clone+grep then found
in four files — so the sweep never reads them that way.
History hits are reported, never excised: rewriting
history is its own governed act, not this tool's.

## The log

`--log FILE` appends the per-item log as JSON lines — one
record per hit with its item, class, action (`excised`,
`planned`, `queued`, `reported`) and whether it verified —
the record the hand sweeps wrote by hand, emitted
mechanically.

## Retire-verify: the retirement verifier

```console
$ gameright sweep retire-verify ~/worktrees/repo/old-branch,~/worktrees/repo/done-branch
$ gameright sweep retire-verify ~/worktrees/repo/old-branch --consumer-root ~/workspace/coordination,~/workspace/tools
$ gameright sweep retire-verify ~/worktrees/repo/old-branch --no-fetch --process-table processes.tsv
```

Every multi-worktree workflow accumulates dead worktrees,
and removing the wrong one destroys unmerged work.
`retire-verify` is the gate that stands in front of any
removal: for each named directory it gathers the full
evidence set — git state (clean/dirty, branch, HEAD),
whether its commits stand in the repo's main (`--main`,
default `main`), unpushed commits, open PRs on its branch,
live-process references, and consumer references across
the config surfaces `--consumer-root` names — and renders
a disposition from a fixed table:

- **safe-to-remove** — the conjunction stands: clean
  tree, HEAD in the main ref, no unpushed commits, no
  open PR, no live-process or consumer reference.
- **holds-unmerged-work** — work a removal would
  destroy: a dirty tree, commits outside the main ref,
  or commits the remote branch has never seen.
- **disqualified** — a live reference (a process whose
  working directory or command line names the directory,
  a config surface naming its path, an open PR, linked
  worktrees standing on a main worktree) or an unreadable
  state, with the reason named.

A directory whose state cannot be read is a hold, never
a guess: an orphaned worktree, a failed status read, an
open-PR check that cannot complete, a platform with no
readable process table — each lands in `disqualified`
with its reason. The verifier only verifies: it removes
nothing and writes nothing to a candidate's working tree.
Its one write to a repo is the origin ref fetch (metadata
only), which `--no-fetch` stands down; the removal act
itself is the actuator's (issue #1048), gated on this
table.

Two evidence denominations, stated plainly. The process
table is read from `/proc` where it stands (this process
and its ancestors never count as references); on a
platform with no readable table, `--process-table FILE`
supplies one — one `pid<TAB>cwd<TAB>command line` row per
process — and where no table can be read at all, every
directory holds. Consumer references are judged over the
surfaces the caller names: a config file must name the
directory path-shaped (a bare word in prose is not a
consumer), a record (.md) matches by word boundary and is
reported but does not disqualify, a generated catalogue
(INDEX.md / INDEX.json) names every entry by construction
and is never a consumer, and a candidate's own files are
never its own consumer. With no surfaces named, the
report says so on its face — a safe verdict is always
read against the surfaces that were actually checked.

## Retire-act and retire-restore: the verified-dead actuator

```console
$ gameright sweep retire-act ~/worktrees/repo/done-branch
$ gameright sweep retire-act ~/worktrees/repo/done-branch --trash-root ~/trash-store
$ gameright sweep retire-restore 20261217-205521-9acfc3ca8cf94c7a8f32de2efca41549
```

`retire-act` is the actuation half of the pair, gated on
the verifier's conjunction. It gathers the same evidence
set and renders the same disposition as `retire-verify`,
then hands the verdict — never a bare path — to the
actuator, which re-renders the disposition from the
evidence the verdict carries before it moves anything:
an act on anything the conjunction has not passed is
impossible by construction, and a stale or hand-altered
verdict cannot act either. A directory that passes is
removed RECOVERABLY into a trash store (`--trash-root`,
else `$GAMERIGHT_TRASH_ROOT`, else the house trash store
the standard trash tooling reads): one entry per act,
`<trash_id>/files/<name>` beside a `.trashinfo` record
naming the id, the original path, the deletion date and
the expiry (`--expiry-days`, default 30 — the house
convention). Anything else stands, held with its reason
as the only output a human or agent needs to judge.

`retire-restore` returns one entry whole to its original
path by its recorded trash id, and refuses in plain words
— recording the refusal — when the id names no standing
record, the record is already spent, the expiry has
passed, the payload is gone, or the original path stands
occupied. Nothing in the mechanism ever permanently
deletes: expiry ends restorability, not the entry, and an
expired entry stands in the store until some other act
outside this tool decides its fate.

Every act and every hold appends one record to the
store's audit log (`retire-audit.jsonl`): what (the
path), which evidence (the disposition, the reason, and
the evidence set whole), and which id. The append is part
of the act itself, so no caller — a scheduled sweep or a
one-off cleanup alike, both of which call the same core —
can act without recording.
