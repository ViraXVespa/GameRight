"""The Grok Build ingestion driver (GR #1742): the
Surface Monitor's second driver, standing beside the Muse
driver in the Monitor's driver shape (GR #1723's shape —
``read(cursor)`` returns the surface's new raw records
past the cursor and the cursor advanced over exactly that
ground), so the Monitor observes Grok Build unchanged.

Grok Build keeps its session store on its own machine at
``%UserProfile%/.grok/sessions`` — the layout the Author's
Question 4 answer names: organized first by working
directory and second by session id in subdirs of the
working directory. A session directory carries the whole
record the driver reads, and only that record:

- ``summary.json`` states the session itself: its id
  (``info.id``), its birth (``created_at``), its working
  directory. The driver's session header translates it.
- ``subagents/<child>/meta.json`` is the surface's own
  spawn record, one per child a session spawned: the
  child's ids, its brief (``prompt``), its start
  (``started_at``), and — when the child has finished —
  its ``status`` and ``completed_at``. The driver
  translates it into the spawn call and its output that
  join the child to its parent (the brief riding the
  call, as the Muse shape carries it, so the Monitor's
  stated label derivation reads it unchanged), and into
  the completion handoff in the parent's stream, its
  header's fields alone — the child's report body is
  never read into a record, here as everywhere in this
  system.
- ``updates.jsonl`` is the session's own update stream;
  its ``tool_call`` entries state the session's tool
  calls with their moment and their raw input, and the
  driver translates those into the function-call items
  the Monitor's activity derivation reads. A session
  whose store carries no ``updates.jsonl`` states no
  activity; its lifecycle still derives. The chat
  history carries no per-record moment and is not read.

The stated forms, in the standing sources' discipline:

* **Headers precede items.** The Monitor drops a
  session's items read before its birth stands, so a
  read emits every new session's header before any item
  in its stream — and a spawn's pair only once its
  parent's header stands.
* **A meta-named child stands even off-store.** A child
  whose own session directory stands outside the store
  the driver is pointed at (a pruned store, a partial
  copy) still has its birth stated — by its spawn
  record's ``started_at`` — so its movement derives;
  where its own directory stands in the store, its
  summary states the birth and the meta states only the
  join and the finish.
* **Per-file cursors state the frontier.** The update
  stream is read incrementally by byte offset, complete
  lines only; a rewritten (shrunk) file resyncs from its
  start, as the session-file source resyncs. The cursor
  is the read's efficiency, never its meaning: a fresh
  read from no cursor rebuilds the same record stream.
* **The store is read, never written.** The driver opens
  three file kinds and nothing else — no terminal logs,
  no chat text beyond the brief the spawn record itself
  carries. Pointed at a live store by the deployment's
  route or at a copied store in a test, it reads the
  same shape the same way.

GR #1724 landed the Monitor with this surface staged
behind its driver, on the framing that no Grok store
stands on the Monitor's machine; the Author's correction
struck the framing — *not on this VM* is not *not
available* — and this driver is the remainder carried
into build: written from the surface's own specimens
(the extracted session trees she sent), and confirmed
against the live store on the GPU host, with the
confirmation's outcome on GR #1742's face.

The driver also stands as the Surface Adapter app's
grok-build ingestion driver (GR #1749): it subclasses
the landed ``IngestionDriver`` and carries both halves —
the read above, and ``make_ingestible`` turning one raw
record into a ``surface.record`` envelope event in the
Muse driver's form, keyed on the record's own identity —
and its factory stands registered, so ``adapter_for``
builds the surface's Adapter from the same app as every
surface. The app's half consumes the driver's own raw
records; it introduces no second read of the store, and
the Monitor's observation over the read half stands
unchanged. The factory carries the ingestion half
only. The desk's egress is not a realization driver
on this factory: the main session is woken by
PostgreSQL NOTIFY on the domain channel
(``grokdriver.egress``, GR #2256), re-reads the
undelivered deliveries for the desk, and dispatches
a subagent for each.
"""
from __future__ import annotations
from .driver import (
    GrokBuildDriver,  # noqa: F401
    factory,  # noqa: F401
)
from .helpers import SURFACE  # noqa: F401
