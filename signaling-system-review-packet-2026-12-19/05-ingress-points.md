---
id: ingress-points
date: 2026-12-19
kind: ingress-design-and-build
sources:
  - written for this packet from the house's records, 2026-12-19
  - the plan document (01), the package README (03), the contract source (04)
  - the house's operations record of the Author's 2026-12-17 commission
---

# The two ingress points — as designed, as built

## The Author's design input

When she commissioned the build (2026-12-17 05:50 CST, as
recorded at the desk), Grok was to know how to set the
system up so its efficiency impact could be benchmarked,
**including two separate ingress points at once**. The
system's tiers follow it: ingress points → sub-contacts →
workers (01 §1). An ingress is a named, authenticated
source of movement; everything the journal knows arrives
through one.

## Ingress point 1 — the reported path (an agent publishes)

An agent with a token publishes its own movement:

- CLI: `gameright signal publish <type> --summary "..."
  --url <endpoint> --token <this agent's token>
  [--repo owner/repo] [--refs k=v ...]` — the CLI builds
  the full envelope.
- Raw HTTP: `POST /events`, bearer token, JSON body with
  at least `type` and `source_key` (dedupe identity
  `type|source_key`); `occurred_at`, `provenance`
  (default `reported`), `summary`, `repo`, `refs`,
  `source_hash` optional.
- Authentication is per ingress: one bearer token per
  agent, issued at setup, stored only as a hash,
  revocable per agent without disturbing any other
  ingress. **The server stamps `ingress` from the
  authenticated agent; a publisher cannot claim another
  agent's name.** (03, journal-store settlement.)
- A voluntary beacon is available to any ingress that
  wants first-class presence: an issue comment or label
  at start (01, the coverage table). The system does not
  pretend to see what never signals or surfaces.

This is the path every Muse seat in the house uses. It
has never been used by Grok.

## Ingress point 2 — the observed path (the board publishes)

Movement an environment does not report is derived from
its GitHub-visible touchpoints:

- GitHub webhooks are the primary intake (events:
  `issues`, `issue_comment`, `pull_request`,
  `pull_request_review_comment`, `check_run`); adapters
  poll only as the reconciliation fallback — for missed
  deliveries and for sources with no push channel (01
  §3.2). Target: GitHub-visible movement signaled within
  60 seconds of the event, by delivery.
- The adapter derives the board kinds listed in 00 from
  those touchpoints: claims, PR movement, CI state,
  merges, comments — including the principal's comments
  as a first-class kind.
- The honesty rules for external ingress workers stand in
  01 §6.8, written for Grok's case: "External ingress
  workers (Grok): if the environment emits no start
  event, elapsed is computed from its first observed
  GitHub movement and the line is marked **observed** —
  the page never presents an inferred start as a
  reported one."
- The bound is stated in the plan's coverage table (01):
  movement inside an external environment that never
  touches GitHub or the queue is **not covered** until
  its first touchpoint.

This path exists so an independent Grok session is
first-class to the extent it touches the records — its
work read as weather from GitHub, in the plan's own
framing. It has been exercised against Muse seats'
GitHub movement and the Author's own; never against
Grok's.

## What "two at once" means in the build

Both points feed one journal concurrently: a deployment's
agents may report through point 1 while point 2 derives
the same deployment's board movement, and provenance
(`reported` / `observed` / `derived`) keeps the two
distinguishable on every event. Tokens are per ingress,
so a second environment's agents authenticate under
their own names; nothing in the emit grammar, the
envelope, or the journal's stores is specific to the
house's runtime — except the one adapter named in 00's
suspects (the runtime source), which is a *source*, not
an ingress: it derives movement for agents that cannot
report, on this runtime only.

## The gap, stated plainly

Both ingress points were designed for Grok and built by
the house; as of this packet, no Grok environment has
emitted through point 1, and no Grok movement has been
derived through point 2. One platform fact bears on the
review: the Author's recorded position (2026-12-17) is
that Windows is the primary use platform and the one
Grok will test on — the contract's forms (a Python CLI,
raw HTTP, a JSON envelope) are the whole surface a
Windows Grok Bot would have to stand up. Whether its
tools can do that, unchanged, is the question this
packet asks.
