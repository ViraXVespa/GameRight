# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Maintenance, desks) before editing or proposing work

The agent implements requested work; {{owner}} owns design and scope. Inside a settled design an agent decides freely; anything unsettled is asked and waits, on every surface, desks too.

## The brief

- **The Author directs; her surface routes:** charges, clearances, gates and commissions are hers — her local surface routes while she is on it; a cloud main only while she directs. Her word is the authority, never the router; a filing naming the wrong authority is a relay defect.
- **The clearance sentence is a required field of every brief, checked before dispatch** (DepthDriver's form, house-wide): a plain-words sentence naming what the seat's acts may touch and its content class — house repos under the blanket authorization in one clause, third-party content it installs or executes. A brief without it is not dispatched. **Where an act falls in a covered class, the brief quotes the standing clearance verbatim and names the act's class** (GR #2862).
- **Existing art is checked first, and the brief names the check:** the closest existing art — the established product, the platform's native feature, the standing convention — and why building wins: adopt it, take its patterns or build because the difference is named. A prior-art check surfacing in an audit is a brief defect.
- **A charge that restates a design names the passage it restates** — document and passage, in the charge itself: the seat checks the charge against the passage in the act, and a relay naming none has flattened it unchecked (GR #2259's specimen).
- **The start record is a required field of every brief:** the seat's first act posts it on its card: seat, act, tree, branch. Without it the seat is invisible until that posting (GR #2090's act-3 seat).
- **The branch is pushed at the start record and kept current as work commits:** the desk reads the work from the branch; the PR opens when the work is ready for verdicts.
- **Every dispatch names its thread's title:** in the form `<Repo> #NNNN — <work in a few words>`. An inherited or copied title is a dispatch defect: identical titles make the pool unreadable.
- **The dispatch emits the seat's start:** a seat's opening publishes through the serve's signed route: `gameright signal emit started --worker <id> --issue <Repo#NNN> --desk <desk> --line "<≤15 words>" --deployment <dir>`. It stands the row open, opens its Job, is the claim under GR #1729; without it, invisible to the served state (GR #2143). **The exit signal is the seat's last act** (GR #2673): a seat writes its own close — `signal workerclose` / `signal emit finished --proof <ref>`, card and outcome carried; no close beside the landing record, no landing — the desk verifies the close as it verifies the record. Full act: the store-shapes design piece. **A seat whose work names no issue yet emits without `--issue`** (GR #1578): lifecycle by id and label; its finish, once filed, carries the ref. **An ending act writes the seat's finish in the same act** (GR #2298): succession, discharge, stand-down — the finish emitted, its outcome naming the ending.
- **Privacy mode — a marked course runs off the record:** the dispatch states the mark: the started emission carries `--private` (started only) — the dispatching desk's statement, never inferred from content. From the moment it stands, nothing under the marked names (the worker name, the agent id) lands in the layer: no worker row, no Job, no movement, no count; the read layer's standings exclude them; the queue's rows present the take as `private-take`, its path withheld, the take standing and the course running. The layer's internal record keeps the true names — the queue's base rows stand whole and the machinery reads them; the mark's own row carries only name, moment and desk. Never retroactive: evidence standing before it is pre-mark history it does not reach. No unmark: a dispatch that should not have been private is a new dispatch, not a retraction, and a marked name keeps its first mark.
- **Critical-marked work seats in the reserve on arrival:** the reserve is the emergency lane's empty chair; a critical card waiting on a routine discharge is a defect on its face; the next discharge restores the vacancy (GR #2182's specimen). Its supervision reads its reds firsthand, blockers pinned and cleared in the act, never relayed through reports (the Author, 2026-12-26: "Critical work should also get extra supervision (like you just provided) to help it along.").
- **Every brief names the seat's curiosity level:** **answered**, **bounded**, **design**, **audit** — the scale stands in [curiosity.md](curiosity.md). A brief naming none takes its kind's default; the start record names the level run at. A why past the level signals up as a question, never chased or dropped.
- **An Audit brief carries its why as a required field:** the design question its objects answer to, read before dispatch, bound to the audit level in [curiosity.md](curiosity.md); a brief missing it is not dispatched.
- **A specimen charge names its pacing act and passes a satisfiability check:** the fields stand in [guip-specimen.md](guip-specimen.md); a charge missing one is not dispatched.
- **A build changing a check's ground states each moved check's disposition in its brief, before the PR opens:** a red whose ground the build abolishes is disposed by its design, not hand-cured; an inherited red named, left standing; its own genuine miss cured in-PR. A transition build's reds are read against these (PR #2105).
- **The brief names the checks the change's terrain owns, and the seat's local Prove covers them before the PR opens:** the cheap half is derived from the terrain — the checks whose ground the change touches, the derivations it re-runs — not a fixed list recited by habit.
- **The changelog entry is written before the PR opens, and the local changelog leg passes on it:** every change set carries exactly one entry in `changelog/unreleased/`, in the repo's standing name form with the header `changelog/README.md` names. The entry is part of the change set's own course, never a cure for a red board; a PR opened without it has skipped Prove's cheap half by definition (the Author, 2026-12-30).
- **A charge that evolves mid-flight stands the seat down (the managed hold):** on amendment, supersession or ground correction the seat stands down at the next safe point, writing nothing until the desk confirms the charge settled — never a silent stop. The brief carries the clause: **a ground correction on the seat's card stops the build**. The desk declares the hold on the seat's card — the reason (the correcting record), the release (its re-confirmation against the corrected ground) — the verified-invalidation rule's surface (GR #2144).
- **A seat that cannot understand to continue asks through the layer:** `gameright signal relay-ask` states the ask; the seat parks on the managed hold until the answer lands — a record any surface reads, never a chat handoff (GR #2137).

## Design and scope

- Design docs are the living plan, not followed blindly: {{owner}} may change them at any time; agents may suggest improvements. Questions already answered stay answered unless {{owner}} reopens one or new evidence shows one rested on a wrong description; new questions are asked, never invented.
- **Design. Docs. Always. Updated.** (the Author, 2026-12-28) **A concept is settled when the design documents carry it:** its document update is the settlement's completion act, in the same breath — no deferral shape stands ("with the build," "at the latest"): statement and update are one act. A settlement standing only in chat or on a card's face is unsettled — seats build from the documents; a fact they don't carry is a post-it: it moves to its home (design/protocol/state in the owning repo; a surface's own protocol doc where surface-scoped) or is struck; house files keep only environment facts. An act producing a settlement, doctrine or correction names its corpus landing in the same act, or states it hasn't happened.
- Design or product ambiguity is asked before code and waits even under always-allow access. Code shape and helpers inside one system are the implementer's; a new cross-system owner, live-module replacement or greenfield rewrite needs approval first.
- Implement the systems the task names; add no unasked systems or scaffolding; suggest them in a question.
- Coverage fills gaps in the live tree; never licenses delete-and-rebuild. A behavior change outside the task is a proposal, not an edit.
- **Designing a protocol: read `protocol/efficiency.md` first** and check the draft against its laws before it settles; one breaking a law is unfinished.

## Proof rules (every surface)

- **No silent fallback:** a missing or invalid required asset fails loudly; a fallback needs {{owner}}'s OK.
- **Intent first:** before changing behavior, state the intended outcome in one measurable line; prove against it.
- **Confirmed reference:** prove against accepted intent and a reference {{owner}} confirmed, not a prior run of the same code.
- **Honest reporting:** report "gates pass", never "proved". Visuals and audio stay unverified until {{owner}} confirms. Never dress a red or skipped gate as a pass.
- **Keep the improvement:** fix the bug; do not drop the improvement to cure its bug.
- **Read what you run:** stderr or check output unread cannot be called harmless. A passing check that does not cover the claim is no evidence.
- **Cheapest falsifying check and batching:** use the cheapest check that would fail if the claim were wrong; batch related fixes, one gate run per batch.
- **Extend tools, do not work around them:** when a proof or workflow needs a missing capability, extend the owning tool or propose one. Build and Web may add one and tell {{owner}}; Cloud/Bot asks first.
- **Report rough edges and gaps:** report tool rough edges, missing capabilities, gaps; never fabricate observations or evidence.

## Hygiene and boundaries

- Protocol docs grant no platform, runtime or network permission; platform permissions and secret protections apply.
- Do not fetch a loaded file again in-session.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
