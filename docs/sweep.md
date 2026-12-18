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

A corpus may also carry a *class line* — `class` and a
class name, in the same tab-separated form — enabling one
of the shipped pattern classes. The enabling is an
authored act, recorded where the corpus is recorded,
exactly as a corpus entry is; a class is off unless a
corpus names it, and a class line naming no shipped class
refuses the run in plain words. One class ships today:
[the credential-shaped class](#the-credential-shaped-class).
A corpus still names at least one pattern of its own —
the class rides a prose sweep, it does not stand in for
one.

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

## The credential-shaped class

The one shipped pattern class (issue #999), for the gap
the literal corpus cannot see: a leaked key in an issue
comment is findable by the corpus only if someone already
knows its literal string and lists it. The class is
pattern-based — the established secret shapes of the
prior art (gitleaks' anchored rules, trufflehog's
detectors): provider key and token formats with their
fixed prefixes (AWS access keys, GitHub and Slack
tokens), a private key's header line, a JSON web token's
three segments, a keyword-anchored credential assignment
whose value carries a digit or symbol mix, and a
high-entropy run — long, mixed-case and digit-bearing,
at or above 4.5 bits of entropy per character, a bar a
hex run (ceiling 4.0) can never clear, so commit SHAs
and checksums standing in prose are not leads.

The class is fenced from the prose corpus, on every side
the denomination names:

- **Named and off by default.** It runs only where the
  corpus carries its class line (`class	credential-shaped`).
  No line, no class — the run is the prose sweep alone,
  unchanged in every byte of its output.
- **Its own matcher.** The class's shapes are the
  class's, shipped with it; the prose matcher is
  untouched and stays literal. No corpus entry leaks
  into the class's shapes, and none of its shapes enters
  the corpus.
- **Its own denomination.** A match files as a
  *credential-shaped lead* — printed as its own list,
  logged with `class: credential-shaped`, the shape's
  name, and `action: reported` — never merged into the
  corpus's findings and never excised. A shape match is
  a lead for review, never a verdict that a secret
  stands there.
- **Masked.** A lead names the item, the shape and the
  line, and shows only the match's first four characters
  and its length: the matched string may be a live
  secret, so the lead points at the item and the human
  reads it there — the sweep copies it nowhere.

The class reads only the surfaces the sweep already
enumerates — issue and PR bodies and issue comments.
Committed files and history stay the literal corpus's
ground alone.

## Read-back and stale: the expectation checks

```console
$ gameright sweep read-back --surface ~/site/README.md --intended ~/staging/README.md
$ gameright sweep read-back --surface https://example.org/wiki/Home --intended ~/staging/home.md
$ gameright sweep stale --terms retired.txt --surface ~/site/README.md --surface https://example.org/wiki/Home
```

The family's expectation-based counterpart to the prose
and credential sweeps (issue #1044): one core — fetch a
surface, compare against an expectation, report
mismatches in plain words — under two read-only checks.
A surface is named by the caller, never enumerated by
convention: a local file, or a published page by its
URL. The checks edit nothing, ever; a fix is the
caller's act on the report. Both comparisons are
literal, in the corpus's discipline — text as written,
line by line over universal newlines, whitespace
significant — because a normalized comparison would
hide exactly the differences the checks exist to catch.

**Read-back** closes the loop on a landed edit: the
published surface against the intended text, the
staging copy the edit was made from. An exact read-back
is a PASS. Every differing line is reported with its
number and both readings, and every line standing in
one text with no counterpart in the other is named;
any difference is a FAIL — a landing is not verified
until its surface reads back as intended.

**Stale** makes a retirement take effect. The
retired-terms list is declared once, as an authored
file: one term per line, verbatim, matching literal and
case-sensitive, the list carrying its variants
explicitly as the corpus does. Every standing
occurrence across the named surfaces is reported with
its surface and line; a clean set is a PASS, any
standing occurrence a FAIL.

Two standing rules, both denominated on the checks'
face. An unfetchable surface — a missing file, a failed
fetch, bytes that are not UTF-8 text — is a named state
in the report, never a silent skip and never a crash:
the remaining surfaces complete, and the run is a
FAIL, because a surface that could not be checked
stands unverified. And empty inputs are a plain
refusal, before any fetch: an intended text that
cannot be read or stands empty, a terms list that
names no terms, no surface named — a check over
nothing is a caller's error to name, not a clean
report to file.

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
