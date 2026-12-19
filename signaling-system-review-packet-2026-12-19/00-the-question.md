---
id: the-question
date: 2026-12-19
kind: opening
sources:
  - written for this packet from the house's records, 2026-12-19
  - the commission and the question stand in index.yaml
---

# The signaling system — a feasibility review packet for Grok Bot

## The commission

On 2026-12-19 the Author first asked whether Grok should be
asked to look over the signaling system "to see if what you
have setup is even possible to implement with Grok Bot"
(07:48 CST), then directed: "Stage the signaling packet for
Grok" (07:49 CST). This folder is that staging.

## The question this packet exists to answer

**Can Grok Bot implement and operate this contract with the
tools it actually has — the emit forms, the journal read, the
two ingress points — and what, if anything, quietly assumes
Muse machinery?**

The house's honest position, stated before the review: the
system was designed with Grok's ingress in mind, and every
seat that has ever operated it is a Muse seat. The ingress
was designed, never exercised by Grok. This packet carries
the source — the plan, the shipped contract, the contract's
code — so the answer rests on the real thing, not on a
summary of it.

## Reading order

00 (this file) → 01 the plan document → 02 the shipped
contract doc → 03 the package README → 04 the contract
source → 05 the two ingress points → 06 the Author's
governing rulings → 07 the open defects. Each file also
stands alone.

## The contract at a glance

- **The journal** is an append-only store of events, never
  of current state. State is folded from the journal on
  read. Stores: SQLite is the settled default (WAL mode);
  a JSONL store ships for deployments that want a text
  file; a Postgres store ships behind a DSN. The settlement
  measurements stand in 03.
- **The envelope** carries: `event_id`, `type`,
  `occurred_at` (source clock), `observed_at` (our clock),
  `provenance` (`reported` / `observed` / `derived`),
  `ingress`, `sub_contact`, `worker`, `repo`, `refs`,
  `summary` (one line), `source_hash`. No issue bodies, no
  diffs, no personal data beyond names already on the
  public records.
- **Event kinds** are dotted names in families: `worker.*`
  (`worker.started`, `worker.activity`, `worker.finished`,
  `worker.screen`), the GitHub adapter's board kinds
  (`issue.opened`, `claim.taken`, `pr.opened`, `pr.merged`,
  `ci.red`, `ci.green`, `gate.changed`, `comment.created`,
  `principal.commented`, …), `gpu.*` (`gpu.job_started`,
  `gpu.job_finished`, `gpu.job_failed`), `triage.flagged`,
  `trigger.fired`, `staffing.understaffed`, and the
  assigner's and reconciler's derived kinds. The full
  registry stands in 02 and 04.
- **The emit form**: `gameright signal publish <type>
  --summary "..." --url <endpoint> --token <this agent's
  token> [--repo owner/repo] [--refs k=v ...]`, or raw
  HTTP `POST /events` with a bearer token and a JSON body
  carrying at least `type` and `source_key` (the dedupe
  identity: `type|source_key`). The server stamps
  `ingress` from the authenticated agent; a publisher
  cannot claim another agent's name.
- **The read form**: `GET /health` (no token; the chain's
  standing), `GET /tail?from=<seq>` (any valid token;
  incremental), `GET /state` (the page's first call: the
  standing state folded from the journal), and the CLI's
  `gameright signal tail`. A read-only consumer is issued
  its own revocable token.
- **The deployment's shape** — and only its shape stands
  in this packet: a journal behind a publish/read
  endpoint, adapters deriving board and queue movement
  into it, a public page reading its state. Where it
  runs and how it is reached are held (see below).

## What this packet deliberately does not carry

The Author's reinforcement, in the act (2026-12-19 07:49
CST): "Make sure you don't put any private security stuff
in that one." The deployment's security surface stays out
entire: no tunnel endpoints or routes, no SSH aliases or
host details, no local machine paths or usernames, no
ports-and-addresses of the live deployment, no webhook
secrets or signing material, no database connection
details, no credential or token shapes. The packet
carries the CONTRACT at the level a feasibility review
needs. Packet copies of source documents carry the
standing scrubs listed in index.yaml under `held` —
redactions are marked in place, never silent; where a
source's value depends on a held detail, the manifest
says so instead of paraphrasing the detail in.

## The suspects, named as questions — not conclusions

Three places in the built system are the review's obvious
targets, named here so they are not missed:

1. **The runtime source.** One adapter reads the house
   runtime's per-session transcript files to derive worker
   movement (01, the source-layer addendum; 04's package
   carries the adapter). That substrate is this runtime's
   own. What is Grok Bot's equivalent — or does the
   contract need a reported-path-only mode for an
   environment without one?
2. **Per-agent setup.** Desks declare their derivation
   and relay scope in per-agent setup records. The form
   is data, but the setups were all written for Muse
   seats. Does the form fit an external agent's setup
   unchanged?
3. **The observed path's honesty rules** (01 §6.8) were
   written for Grok's case explicitly — elapsed from
   first observed GitHub movement, marked **observed**.
   They have never been exercised by Grok's actual
   movement. Do they describe what Grok Bot can in fact
   produce?
