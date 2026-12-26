# The locked design's open questions (GR #1760, GR #2035)

Status: current plan
Read when: signal — The locked design's open questions (GR #1760, GR #2035)

The domain layer's design stands locked (GR #1760, the
Author's word, 2026-12-22). The lock settled the
design; it did not resolve the four questions the
design's own draft named as open inside it. They stand
here as a standing open set, on the design's repo home,
so that no build resolves one by building past it: a
build that reaches one of these questions stops and
surfaces it, and the question is answered as a design
act, not by a build's momentum.

1. **The raw intake.** Does an ingress need a raw
   landing row before domain writes — a slim intake
   table holding the webhook and emit payloads as
   received, processed into domain rows and pruned —
   as a debugging surface? It is the one place an
   append-shaped table survives the design's scrutiny,
   as staging, not record. The design takes no
   position; whether the debugging value pays for the
   table stands undecided.
2. **History retention.** The history twins and the
   samples grow without bound as designed. The design
   needs a stated retention — or partitioning — per
   table, set by how far back tracing actually
   reaches. No retention stands stated.
3. **Logical decoding.** No current consumer needs a
   durable external feed. If one appears — an outside
   subscriber who must not miss changes while offline
   — logical decoding, a replication slot over the
   write-ahead log, is the mechanism, adopted then,
   with its WAL-retention monitoring. It is not
   carried speculatively now.
4. **The afterthought backends — answered.** The
   draft asked what the SQLite and JSONL forms inherit
   from the design. The Author answered it by ruling
   (2026-12-26, GR #2037): every non-PostgreSQL
   implementation is archived out of the live tree,
   and PostgreSQL stands as the sole implementation;
   the alternatives return only by reassessment and
   reimplementation after the flagship proves itself.
   This question stands closed by that ruling; the
   other three stand open.
