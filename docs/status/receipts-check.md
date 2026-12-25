## Receipts completeness: `gameright status receipts-check`

The checks above face the watched repos; this one faces
the house's own reporting channel. Desks report their
merges to the coordinating chat in hourly batched
receipts — hand prose on a channel that runs on trust
alone. The gloss stays hand-written by design; what this
gate checks is the coverage: whether every merge that
landed on a desk's board in the batch's window actually
appears in the batch, and whether every merge the batch
claims actually happened. It judges coverage only, never
wording — a gate, not a replacement (incorporation
proposal, adoption item 10).

The board side is derived, not remembered: the named
repo's merged PRs in the window, read through `gh` with
their merge instants. The window is explicit and named
on the verdict — `--since` to `--until`, both inclusive
(a merge at exactly `--since` is in the window);
`--until` defaults to the run's instant. A completeness
claim without its window is the hand-wave the gate
replaces. The batch side (`--batch PATH`, or `--batch -`
for stdin) is parsed for the merges it names, and a
merge **appears** only in the channel's checkable form:
its PR number named as a PR — `PR #512`, or a list under
one heading, `PRs #499/#507/#509`. That is the form the
house's receipts already use, and the only form a reader
can tie to a board record without guessing.

Per repo the verdict is `complete`, `incomplete` or
`unverified`, from four findings:

- **missing** — a merge in the window the batch never
  names at all: a completeness defect.
- **ambiguous** — a merge in the window the batch
  gestures at without the checkable form: its number
  appears only bare, or only as its issue's number.
  Named, and counted neither as covered nor as missing.
  A line that claims a merge in merge vocabulary and
  names no PR at all is the same class at batch level:
  an uncheckable claim, named with its line.
- **unconfirmed** — a merge the batch names in PR form
  that the board does not confirm as merged: no such
  number on the board, an issue wearing a PR's clothes,
  or a PR standing open or closed-unmerged. Named with
  its reason, distinctly from missing — a receipt
  claiming a merge that did not happen is the worse
  defect.
- **unverified** — the board could not be read: the
  check names the problem and never reports complete
  over a board it did not read.

A merge the batch names that the board confirms merged
outside the window is counted as confirmed-outside and
stated on the verdict: a late receipt is a true
statement, not a defect, and the gate does not hide it
either. The run fails on any state but `complete`, and
writes nothing.

The composition the check is built for is a desk's
hourly receipts cron, immediately before the send:

```
gameright status receipts-check \
  --repo owner/name \
  --batch ~/workspace/<desk>-chat/receipts-pending.md \
  --since <the cron's last successful send, ISO>
```

`--since` is the previous batch's send instant: the
window is exactly the span the new batch answers for.
The cron holds the send on a non-zero exit and surfaces
the check's lines — the batch goes out only when the
board agrees it is complete. Unlike the checks beside
it, this one is standalone only, deliberately: receipts
are per-desk channels, each desk's cron holds its own
batch file and its own last-send instant, and the hub
packet has neither a receipts input nor a window source
to wire it into.
