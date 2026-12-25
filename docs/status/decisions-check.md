## The decisions register: `gameright status decisions-check`

The coordinating chat keeps the house's open-decisions
register — what awaits the Author's ruling, and what
she has decided — in `open-decisions.md`. The register
exists because of a failure: on 2026-12-11, five of
thirteen cards in a decision deck presented to the
Author were already decided, because the deck was
built from issue titles. This check is the register's
gate, in the incorporation programme's slice 5 (issue
#534). It is advisory-output by design: it names; the
coordinator and the Author judge.

The register's grammar: `## Open` and `## Decided…`
sections; an entry is a bullet, a numbered line, or a
line opening `DECIDED`, with its continuation lines.
An entry inherits its section heading's date when it
carries none. A subject is a GitHub issue or pull URL,
an `owner/repo#N` reference, or a bare `#N` — a bare
`#N`, or a desk-word reference like `DD #N`, names a
subject but is no citation this check can resolve:
three boards share the number space, and the check
names the ambiguity rather than guessing a repo.

Every Decided entry must carry its citation — a date,
and the ruling's verbatim or a pointer that resolves:
a GitHub issue, pull or comment URL, a `file:`
citation into the watching tree, or a comment id whose
repo the entry names. An entry missing the date or
any source is an **uncited-decision** defect; a
pointer in no resolvable form is an
**unresolvable-citation** defect. Where an entry
carries a verbatim quote and a pointer both, the
quote is tested against the fetched source (whitespace
folded — the register wraps its lines, its sources do
not): a quote the source does not hold is an
**unresolved-quote** defect. A Decided entry carrying
a date and an attributed verbatim quote, with no
pointer to fetch, is **cited-in-register** — the
register is the record of chat rulings — and the
verdict line says so rather than dressing it as a
fetched source. A pointer that cannot be read in the
run leaves its entry **unverified** when nothing else
carries the citation: a claimed ruling that does not
resolve is never passed over, and never upgraded.

Every Open entry is checked against the record. An
entry whose subject already stands in a Decided entry
is an **already-decided** defect — the re-ask, caught
on the register before any deck is built from it. An
entry whose cited issue stands closed is a
**stale-decided** defect. Thread activity after an
entry that no resolvable ruling explains is a note
(`thread-moved`), not a defect: a ruling standing only
on a thread, nowhere on the register, is not
mechanically distinguishable from discussion, and the
check names that limit instead of inventing a ruling
detector. A register this grammar reads no entries
from is defective — format drift, not a pass.

The deck-preparation use is the same command with
`--issue owner/repo#N` (repeatable): for one proposed
card it answers **already-decided** (the register's
entry — its citation named — or the issue's closure),
**registered-open** (the card already stands open on
the register; presenting it as new would duplicate),
**undecided** (no ruling this run could resolve
stands), or **unverified** (the register claims a
ruling whose citation does not resolve — the card is
neither passed as open nor taken as decided). The run
fails on any card but undecided / registered-open.

The register path resolves in order: `--register
PATH` (the config is not loaded at all, the gates-check
rule), then the `decisions:` path in
`design/status.yaml` (layered top-level / profile
exactly like `gates:`), then `open-decisions.md` at
the watching tree's root. `file:` citations resolve
against the tree that holds the register. The run
reads only and fails on any state but sound.
