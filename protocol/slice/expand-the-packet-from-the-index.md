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
