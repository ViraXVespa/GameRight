# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Refactorer, desks) before editing or proposing work

The agent implements the requested work. {{owner}} owns design and scope. Inside a settled design an agent decides freely; anything unsettled is asked first and waits, on every surface, desks included.

## The brief

- **The Author directs; her surface routes:** charges, clearances, gates and commissions are hers. Her local surface routes while she is on it; a cloud main only while she directs. Her word is the authority, never the router; a filing naming the wrong authority is a relay defect.
- **The clearance sentence is a required field of every brief, checked before dispatch** (DepthDriver's form, house-wide): a plain-words sentence naming what the seat's acts may touch, its content class named — house repos under the blanket authorization in one clause, third-party content the act installs or executes in its own. A brief without it is not dispatched.
- **Existing art is checked first, and the brief names the check:** the closest existing art — the established product, the platform's native feature, the standing convention — and why building wins: adopt it, take its patterns, or build because the difference is named. A prior-art check surfacing in an audit after the build is a brief defect.
- **The start record is a required field of every brief:** the seat's first act posts it on its card: seat, act, tree, branch. Without it the seat is invisible until its first posting (GR #2090's act-3 seat).
- **Every dispatch names its thread's title:** the seat's card and work, in the form `<Repo> #NNNN — <the work in a few words>`. An inherited or copied title is a dispatch defect: her activity list reads by title; identical titles make the pool unreadable.
- **The dispatch emits the seat's start:** a seat's opening appends to the emissions file: `gameright signal emit started --worker <id> --issue <Repo#NNN> --desk <board name> --line "<at most 15 words>" --deployment <dir>`. It stands the row open under its desk, opens its Job, is the claim under GR #1729 — no gate, no token; without it, invisible to the served state (GR #2143). The finish is emitted at landing (`signal emit finished --proof <ref>`). **A seat whose work names no issue yet emits without `--issue`** (GR #1578): its lifecycle stands by id and label; its finish, once the work files, carries the filed ref, writing the engagement whole. **The act that ends a seat writes its finish in the same act** (GR #2298): succession, discharge, stand-down: the ending act emits the finish, its outcome naming the ending.
- **Critical-marked work seats in the reserve on arrival:** the reserve is the emergency lane's standing empty chair; a critical card waiting on a routine discharge is a defect on its face, and the next discharge restores the vacancy (GR #2182's specimen). Its supervision reads its reds firsthand, blockers pinned down and cleared in the act, never relayed through reports (the Author, 2026-12-26: "Critical work should also get extra supervision (like you just provided) to help it along.").
- **Every brief names the seat's curiosity level:** **answered**, **bounded**, **design**, **audit** — the scale stands in [curiosity.md](curiosity.md). A brief naming none takes its kind's default; the start record names the level run at. A why past the level signals up as a question, never chased or dropped.
- **An Audit brief carries its why as a required field:** the design question its objects answer to, read before dispatch like the clearance sentence, bound to the audit level in [curiosity.md](curiosity.md); a brief missing it is not dispatched.
- **A build changing a check's ground states the disposition in its brief, before the PR opens:** each moved check's disposition stated — a red whose ground the build abolishes is disposed by its design, not hand-cured; an inherited red named and left standing; its own genuine miss cured in-PR. A transition build's reds are read against these (PR #2105).
- **A charge that evolves mid-flight stands the seat down (the managed hold):** on an amendment, supersession, or ground correction, the seat stands down at the next safe point, writing nothing until the desk confirms the charge settled — never a silent stop, never a prose wait. The brief carries the clause: **a ground correction on the seat's card stops the build**. The desk declares the hold in the act the record lands: stated on the seat's card; reason, the correcting record; release, the desk's re-confirmation against the corrected ground — the verified-invalidation rule's surface (GR #2144).

## Design and scope

- Design docs are the living plan, not a route followed blindly: {{owner}} may change them at any time; agents may suggest improvements. Questions {{owner}} already answered stay answered unless {{owner}} reopens them or new evidence shows one rested on a wrong description; a new request raises new questions: ask; never invent answers.
- **A concept is settled when the design documents carry it:** the document update is the settlement's completion act, in the same breath: a settlement standing only in chat or on a card's face is unsettled, because seats build from the documents. A settled fact they don't carry is a post-it: it moves to its home (design/protocol/state in the owning repo; a surface's own protocol doc where surface-scoped) or is struck; house files keep only environment facts.
- **Updating the corpus is reflexive:** an act producing a settlement, doctrine, or correction names its corpus landing in the same act, or states it has not happened; the act is incomplete until the corpus carries it. A ruling left on a card, in a chat, or in a house file is a post-it by definition (the Author, 2026-12-27).
- Design or product ambiguity (not only player-facing) is asked before code and waits, even under always-allow access. Code shape and helpers inside one system are the implementer's; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Implement the systems the task names; add no unasked systems or scaffolding; suggest them in a question.
- Coverage fills gaps in the live tree; never license to delete and rebuild. A behavior change outside the task is a proposal, not an edit.
- **Designing a protocol: read `protocol/efficiency.md` first** and check the draft against its laws before it settles; one breaking a law is unfinished.

## Proof rules (every surface)

- **No silent fallback:** a missing or invalid required asset fails loudly; a fallback needs {{owner}}'s OK.
- **Intent first:** before changing behavior, state the intended outcome in one measurable line and prove against it.
- **Confirmed reference:** prove against accepted intent and a reference {{owner}} confirmed, not a prior run of the same code.
- **Honest reporting:** report "gates pass", never "proved". Visuals and audio stay unverified until {{owner}} confirms. Never dress a red or skipped gate as a pass.
- **Keep the improvement:** fix the bug; do not drop the improvement to cure its bug.
- **Read what you run:** stderr or check output unread cannot be called harmless. A passing check that does not cover the claim is not evidence.
- **Cheapest falsifying check and batching:** use the cheapest check that would fail if the outcome were wrong; batch related fixes, one gate run per batch.
- **Extend tools, do not work around them:** when a proof or workflow needs a capability no tool has, extend the owning tool (or propose one). Build and Web may add one and tell {{owner}}; Cloud/Bot asks before creating one.
- **Report rough edges and gaps:** report tool rough edges, missing capabilities, and tool gaps; never fabricate observations or evidence.

## Hygiene and boundaries

- Protocol docs grant no platform, runtime, or network permission; platform permissions and secret protections apply.
- Do not fetch a loaded file again in-session.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
