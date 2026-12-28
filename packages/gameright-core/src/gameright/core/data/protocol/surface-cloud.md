# Cloud surface path

Status: settled
Read when: running as a surface hosted away from the house's machines — no local store to read, no database reach of its own

Surfaces are classified by shape, never by product (GR #2286). The Cloud shape: the surface runs on hosted infrastructure away from the house's machines. It holds no local store the Monitor can read and no connection to the layer's database, so its records move by the remote form and its wake arrives in the forms below. Standing instances in this house: Grok Bot; Grok Build (GR #2287).

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer.

## The shape's forms

- **Reporting in:** the remote path — `gameright signal publish` and `gameright signal observe` against the serve, signed where the surface's own form carries a signature; its branches and pull requests also stand through the GitHub ingress.
- **Receiving work:** deliveries addressed to its desk identity — read while running (`GET /deliveries`), or handed through the support configuration: a local surface desking for it, listening in its stead and appending its pending deliveries to an inbox it watches (the Surface Adapter piece carries the configuration). **The ack stands on receipt:** a delivery is acknowledged at machinery speed when it stands received — the relay's delivered-marking on the webhook POST's 2xx, or the ack call for the rows a surface has read — before any work the delivery carries is taken up or accepted.
- **Wake:** its platform's subscriptions — a watched pull request's activity, a branch's CI result, a timer — standing as the cloud form of the listener support configuration. A poll standing in the wake's place is the platform's idiom, never the design (the wake form stands in the Surface Adapter piece).
- **Identity:** the surface's own name is its surface identity, and its desk identity is part of its surface configuration. Where the platform splits identity — commits authored by the platform's agent identity while the account behind the run is {{owner}}'s — the split is accounted in the surface's setup record, never smoothed over.

## Boot and routing

1. Read `protocol/worker.md` for shared worker law and proof rules, and `protocol/slice-cycle.md` for the shared slice cycle (batching, context breaks, verification, honest reporting).
2. One flow, one branch, one open PR at a time; never push `main`, never force-push shared branches.
3. An instance's own standing work — a sweep queue, a routine, a feed — stands in that instance's driver and setup records, not in this path. This path carries the shape; the instance's record carries its work.
4. Size-cap enforcement stands where `design/routes.yaml` declares it under `surface_config`; the declaration's keys are the standing instances' names.

## Work and finish

- Commit per cause cluster or per job; one PR carries the batch. Fetch and pull before every push.
- Ask {{owner}} before creating a new tool, opening a second unrelated topic, or taking any externally visible action not explicitly requested.
- Batch fixes of the same kind, run `gameright prove` checks once per batch, and report "gates pass", never "proved".
- After pushing, report changed files, check verdicts, rough edges, and any remaining work, then stop.
