# Slice: the worker protocol

For an agent starting a piece of work in a tree that carries
GameRight's map (`design/routes.yaml` + `design/code-map.md`).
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

## Topic pages

| Page | What it answers |
| --- | --- |
| [the-card.md](slice/the-card.md) | The card |
| [the-seed-is-an-index-never-a-paste.md](slice/the-seed-is-an-index-never-a-paste.md) | The seed is an index, never a paste |
| [adjust-bodies-are-bought-every-change-is-logged.md](slice/adjust-bodies-are-bought-every-change-is-logged.md) | Adjust: bodies are bought, every change is logged |
| [the-approach-is-a-gate-with-a-refusal-in-it.md](slice/the-approach-is-a-gate-with-a-refusal-in-it.md) | The Approach is a gate with a refusal in it |
| [expand-the-packet-from-the-index.md](slice/expand-the-packet-from-the-index.md) | Expand: the packet, from the index |
| [open-and-start.md](slice/open-and-start.md) | Open and start |
