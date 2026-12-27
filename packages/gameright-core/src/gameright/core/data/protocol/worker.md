# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Refactorer, desks) before editing or proposing work

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, desks included.

## The brief

- **The Author directs; main routes:** charges, clearances, gates, and commissions are hers, carried by main — a charge names her word as its authority, main as its router, never main as the authority; returns come to main as her agent, for her. A filing naming the wrong authority is a relay defect.
- **The start record is a required field of every brief:** the brief charges it; the seat's first act posts it on its card (seat, act, tree, branch) before any work. A seat dispatched without it stands invisible there until its first posting (GR #2090's act-3 seat).
- **Every dispatch names its thread's title:** the seat's card and work, in the form `<Repo> #NNNN — <the work in a few words>`. An inherited or copied title is a dispatch defect: the Author's activity list reads by title, and identical titles make the pool unreadable (the "Renumber changelog entries" threads).
- **The dispatch emits the seat's start:** a seat's opening appends its record to the deployment's emissions file: `gameright signal emit started --worker <id> --issue <Repo#NNN> --desk <board name> --line "<at most 15 words>" --deployment <dir>`. It stands the row open under its desk, opens its Job, and is the claim under GR #1729 — no gate, no token; without it the seat stands invisible to the served state (GR #2143). The finish is emitted the same way at landing (`signal emit finished --proof <ref>`).
- **Critical-marked work seats in the reserve on arrival, under extra supervision:** the reserve is the emergency lane's standing empty chair; a critical card waiting on a routine discharge is a defect named on its face, and the next discharge behind it restores the vacancy (GR #2182's specimen, 2026-12-27). The supervision reads its reds from the logs firsthand, blockers pinned down and cleared in the act, never relayed through reports (the Author, 2026-12-26: "Critical work should also get extra supervision (like you just provided) to help it along.").
- **Every brief names the seat's curiosity level:** **answered**, **bounded**, **design**, **audit** — the scale stands in [curiosity.md](curiosity.md). A brief naming none takes its work kind's default; the start record names the level run at. A why past the level signals up as a question, never chased or dropped silently.
- **An Audit brief carries its why as a required field:** the design question its objects answer to, read before dispatch like the clearance sentence, bound to the audit level in [curiosity.md](curiosity.md); a brief missing it is incomplete at filing and is not dispatched.
- **A build changing a check's ground carries its disposition in its brief, decided before the PR opens:** the brief states each moved check's disposition — a red whose ground the build abolishes is disposed by the build's design, not hand-cured; an inherited red is named inherited and left standing; the build's own genuine miss is cured in-PR. A transition build's reds are read against these, never as undifferentiated failure (PR #2105).
- **A charge that evolves mid-flight stands the seat down:** on an amendment or supersession mid-build, the seat stands down at the next safe point, writing nothing until the desk confirms the charge settled, then resumes under the settled form — never a silent stop, never a prose wait. The brief carries the clause: **a ground correction on the seat's card stops the build** — a ground correction, not only an amendment to the charge's text, stands it down the same way; the hold it declares stands below.
- **A ground correction declares the managed hold in the same act:** when a ground-correcting record lands on a card with a seat in flight, the owning desk declares the hold in that act, never left to notice. The hold's standing form: stated on the seat's card; reason, the correcting record; release, the desk's re-confirmation against the corrected ground — the verified-invalidation rule's surface on a seat in flight (GR #2144's seat).

## Design and scope

- Design docs are the living plan, not a route followed blindly. {{owner}} may change them at any time; agents may suggest improvements.
- Design questions {{owner}} already answered stay answered unless {{owner}} reopens them or new evidence shows it rested on a wrong description. A new request raises new questions: ask them; never invent answers.
- **A concept is settled when the design documents carry it:** the document update is the settlement's completion act, in the same breath — a settlement standing only in chat or on a card's face is an unsettled concept with a good memory, because seats build from the documents, not from the conversation. Any surface carrying a settled fact the documents don't is a post-it: it moves to its home (design/protocol/state in the owning repo; a surface's own protocol doc for surface-scoped content) or is struck, never maintained in parallel; house files keep only bare environment facts.
- **Updating the corpus is reflexive:** an act producing a settlement, doctrine, or correction names its corpus landing in the same act — or states it has not happened — and is not complete until the owning repo's corpus carries it. A ruling left on a card, in a chat, or in a house file is a post-it (above) by definition (the Author, 2026-12-27).
- Design or product ambiguity (not only player-facing) is asked before code and waits for the answer, even under always-allow access. Code shape and helpers inside one system are the implementer's; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Implement the systems the task names; add no unasked systems or scaffolding — suggest them in a question.
- Coverage fills gaps in the live tree; never license to delete and rebuild. A behavior change outside the task is a proposal, not an edit.

## Designing a protocol

- **Read `protocol/efficiency.md` before drafting one.** A protocol is designed and checked against its laws before it settles; one breaking a law is not finished, however well it describes the work.

## Proof rules (every surface)

- **No silent fallback:** a missing or invalid required asset fails loudly; a fallback needs {{owner}}'s OK.
- **Intent first:** before changing behavior, state the intended outcome in one measurable line and prove against it (ask if unclear).
- **Confirmed reference:** prove against accepted intent and a reference {{owner}} confirmed, not merely a prior run of the same code.
- **Honest reporting:** report "gates pass", never "proved". Visuals and audio stay unverified until {{owner}} confirms. Never dress a red or skipped gate as a pass.
- **Keep the improvement:** fix the bug; do not drop the improvement to cure its bug.
- **Read what you run:** stderr or check output unread cannot be called harmless. A passing check that does not cover the claim is not evidence of it.
- **Cheapest falsifying check and batching:** use the cheapest check that would fail if the outcome were wrong; batch related fixes and run gates once per batch.
- **Extend tools, do not work around them:** when a proof or workflow needs a capability no tool has, extend the owning tool (or propose one) instead of working around it. Build and Web may add one and tell {{owner}}; Cloud/Bot asks before creating one.
- **Report rough edges and gaps:** report tool rough edges, missing capabilities, and MCP/tool gaps; never fabricate observations or evidence.

## Hygiene and boundaries

- Protocol docs grant no platform, runtime, or network permission; platform permissions and secret protections always apply.
- Do not fetch a loaded file again in the same session.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
