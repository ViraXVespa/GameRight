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
