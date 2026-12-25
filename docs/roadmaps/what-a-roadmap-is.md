## What a roadmap is here

One file, `design/roadmap.yaml`, holds the plan itself — the
items, their prose, and the issues they cite. Everything else
— the progress block in the README, the full `ROADMAP.md`,
the badge — is **generated**: the plan from that file, and
each cited item's state derived live from the board (see the
next section). Never edit a generated output to change the
plan; edit the source (through the commands below) and
re-render. The commands are the same ones a human runs; there
is no separate agent API to learn, though the MCP path at the
end of this guide reaches the same handler.

The plan is made of **items** — one per piece of work — and
**groups** that items belong to. A group's state is **derived**
from its items, never written down: a group with no items is
*planned*, with items none of which has started is *audited*,
with some pieces started or done is *in progress*, and with
every piece done is *done*. (The *audited* step — splitting a
planned group into separate, planned, independently tackleable
items — is recommended but optional; nothing forces a group to
pause there. And *pending-verification* — built, confirmation
outstanding — never counts as done.)

An item's state **derives from the board**: an item cites the
GitHub issue(s) it tracks (`issue: 123`, or a list —
`issue: 123, 124`), and at generation time its state is
computed from those issues' live states — *done* when every
cited issue is closed, *in progress* when some are closed,
*planned* when none is. The board is the source of truth; the
roadmap is a view of it, and the `status:` stored in the
source is only the offline fallback. An item that cites no
issue must say why not: `manual:` carries the reason its state
is kept by hand, and its stored status is then its state by
declaration. `check` fails an item with neither — every
item's state needs a source of truth, the board or a stated
reason. (This is issue #260: a roadmap whose state is kept by
hand in the source freezes while work lands — the renders
agree with the source, and both disagree with reality.)

One stated exception runs the other way (issue #757): a
cited item whose work runs *ahead* of its issues — a
programme mid-flight whose single issue closes only at the
end — carries `ahead:` with the evidence its stored status
rests on. While the stored status stands ahead of the
derived state, derivation honors it as the item's state and
every surface names the stated form; the diagnosis carries
it as its own class, standing and named, apart from the
board-moved divergence. `done` stays the board's word
alone — no stated form makes an item done over an open
cited issue — and once the board catches up, the item
derives as usual and the mark states nothing.

**The label layer** (issue #465) rides on the same read. The
taxonomy labels a cited item's issues carry — the agreement
families `desk:<name>` and `state:<name>` — derive the
item's owner and workflow state at generation time, exactly
the way its progress derives from open/closed. `desk:` is
the *source* of ownership: the label says who owns the work,
and derivation renders it, never replaces it. A family
speaks when the cited issues carrying it agree on one value;
two values make the family *disputed* — the item carries no
value for it, and the drift read (`issues`) names the
disagreement rather than letting a value be picked
silently. A cited issue missing a family its siblings carry
does not block the agreement; the gap is reported as
labelling debt.

Two `needs:` live here, and they are different objects that
share a word — every mention in these docs says which one it
means. The item's **`needs:` field** (in the roadmap source)
names the item's gate: what the item waits on. The issues'
**`needs:` labels** (on GitHub; today only `needs:gpu`) are
resource markers: they say the work needs a serialized
resource. Resource markers follow a union rule, not the
agreement rule — an item carries the marker if *any* cited
issue carries it (if any part of the work needs the GPU, the
item's work queues on the GPU) — so partial marking is never
a dispute and never reported as one. Triage lines show an
item's markers, and a triage group's header derives the
batch qualifier from its members' markers: a batch is
GPU-serial iff any member item carries `needs:gpu`.

The agreed `state:` steers the item's *display* state — the
word `list` and `show` print — by a fixed precedence, first
match wins: **done** (every cited issue closed; the board
outranks every label, and a `state:` label still standing on
finished work is drift), then **gated** (the gate is named
by the item's `needs:` *field*), **standing**, **in-progress**
(agreed `state:in-flight`, or the board's own in-progress),
**buildable**, and finally the board's **planned**. Only the
display word follows this precedence: the progress state the
counts, percentages and badge stand on still derives from
the board alone, so nothing that mirrors progress can
disagree with it.
