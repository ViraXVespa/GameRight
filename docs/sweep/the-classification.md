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
