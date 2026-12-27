# Trigger Census (Part 2)

Status: record
Read when: signal — Trigger Census (continued)

The record's second half; the head note stands on the
census's first part.

PR, its merged-at, the predecessor, the successor);
  a predecessor staging no successor is counted
  addressed-to-no-one in the router's status, so the
  silence is an addressing, not an absence. The
  recipient derivation itself stands in the store form
  (#1598): the holder join is a query over the journal's
  claim derivation (GR #1729) and a delivery is a row,
  derived by the shipped
  `boardroute` read — the registry had named this
  derivation since the rewire, and until this landing
  no shipped module carried it; the inbox form's
  consumer held the rule alone, in deployment code.
  The derivation carries the default in the store's
  own terms: a board event on an issue no worker
  holds is addressed to the owning desk, which holds
  its pool's unclaimed work, and the row reads as
  defaulted in its own refs
  (`routed: no-holder`, the join `no-holder-fallback`),
  never indistinguishable from a held delivery, which
  names its holder and its join. A derivation that
  yields an empty desk refuses by name and writes no
  row — an empty recipient is a defect in the pass,
  not a delivery. Two clauses of the table still await
  an ingress that journals them, as the router's own
  account has always stated: a priority raise and a
  blocked-by link derive no journal event, so no
  derivation routes them yet; the day an ingress
  journals them, the derivation's rows consume them.
- **Wiring consumer** (key `wiring-consumer`): landed
  (#1409) — main's carried due conditions, watched
  against the journal; when one lands, a `wiring.fired`
  event stands and a signal goes to main's seat. Its
  firing is scoped (#1498): it fires when a watched
  due condition fires, when its standing set is named
  or changes, and on a refusal or a failure; a pass
  that matched nothing fires nothing. Its routing is
  delivered-to: main's seat, through the inbox of
  record and the wiring-fired hook.

The deployment-side producers emit through a shared
helper beside them (the deployment's own `trigfire`
module, over the standing outbox and publish route);
the webhook receipts are the shipped package's own, in
the publish endpoint.
