# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Refactorer, desks) before editing or proposing work

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

## The brief

- **The start record is a required field of every brief:** the brief charges it; the seat's first act posts it on its card (seat, act, tree, branch) before any other work begins. A seat dispatched without the charge stands invisible on its card until its first posting (GR #2090's act-3 seat).
- **Every dispatch names its thread's title:** the seat's own card and work, in the form `<Repo> #NNNN — <the work in a few words>`, carried by the dispatch as the seat's identity. An inherited or copied title is a dispatch defect: the Author's activity list reads by title; identical titles make the pool unreadable (the repeated "Renumber changelog entries" threads).
- **The dispatch emits the seat's start:** opening a seat appends its record to the deployment's emissions file: `gameright signal emit started --worker <id> --issue <Repo#NNN> --desk <board name> --line "<at most 15 words>" [--label] [--parent] [--door] --deployment <dir>`. It stands the row open under its desk, opens its Job, and is the claim under GR #1729 — no gate, no token. Without it the seat stands invisible to the served state, however its card reads (GR #2143). The finish is emitted the same way at landing (`signal emit finished --proof <ref>`).
- **Critical-marked work seats in the reserve on arrival:** the reserve is the standing empty chair for the emergency lane; a critical card waiting on a routine discharge is a defect named on its face, and the vacancy is restored by the next discharge behind it (GR #2182's specimen, 2026-12-27).
- **Every brief names the seat's curiosity level:** **answered**, **bounded**, **design**, **audit** — the scale stands in [curiosity.md](curiosity.md). A brief naming none takes its work kind's default; the start record names the level run at. A why past the level signals up as a question — never chased silently, never dropped silently.
- **An Audit brief carries its why as a required field:** the design question its objects answer to, read before dispatch as the clearance sentence is read, bound to the audit level in [curiosity.md](curiosity.md); missing, the brief is incomplete at filing and is not dispatched.
- **A build that changes a check's ground carries its disposition in its brief, decided before the PR opens:** the brief states each moved check's disposition — a red whose ground the build abolishes is disposed by the build's design, not hand-cured to satisfy the outgoing check; a red inherited from standing state is named inherited and left standing; a red that is the build's own genuine miss is cured in-PR. A transition build's reds are read against its dispositions, never as undifferentiated failure (PR #2105; improvised first at GR #1972).
- **A charge that evolves mid-flight stands the seat down:** on an amendment or supersession mid-build, the seat stands down at the next safe point, writes nothing until the desk confirms the charge settled, then resumes under the settled form — never a silent stop, never a prose wait (the first-retool seat). The brief carries the clause in this field: **a ground correction on the seat's card stops the build** — a ground correction, not only an amendment to the charge's text, stands the seat down the same way; the hold it declares stands below.
- **A ground correction declares the managed hold in the same act:** when a ground-correcting record lands on a card with a seat in flight, the owning desk declares the managed hold in that act, never left to notice. The hold's standing form: stated on the seat's card, its reason the correcting record, its release the desk's re-confirmation against the corrected ground; the seat stands down at its next safe point, writing nothing until the hold releases. This is the verified-invalidation rule's surface on a seat in flight (GR #2144's seat, 2026-12-27).

## Design and scope

- Design docs are the living plan — the road we are building, not a route we must follow blindly. {{owner}} may change them at any time; agents may suggest improvements.
- Design questions {{owner}} already answered stay answered unless {{owner}} reopens them or new evidence shows the answer rested on a wrong description. A new request raises new questions: ask them; never invent answers.
- **A concept is settled when the design documents carry it:** the document update is the settlement's completion act, in the same breath — a settlement standing only in chat or on a card's face is an unsettled concept with a good memory, because seats build from the documents, not from the conversation. Any surface carrying a settled fact the documents don't is a post-it: the fact moves to its home (design/protocol/state in the owning repo; a surface's own protocol doc for surface-scoped content) or is struck, never maintained in parallel; house files keep only bare environment facts.
- **Updating the corpus is reflexive:** an act producing a settlement, a doctrine, or a correction names its corpus landing in the same act — or states that it has not happened — and is not complete until the owning repo's corpus carries it. A ruling left on a card, in a chat, or in a house file is a post-it (above) by definition (the Author, 2026-12-27).
- Design or product ambiguity (not only player-facing) is asked before code and waits for the answer, even under always-allow access. Code shape and helpers inside one system are implementer decisions; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Implement the systems the task names. Do not add unasked systems or scaffolding; suggest them in a question.
- Coverage fills gaps in the live tree; it is never license to delete and rebuild. A behavior change outside the task is a proposal, not an edit.

## Designing a protocol

- **Read `protocol/efficiency.md` before drafting one.** A protocol is designed and checked against its laws before it settles; one that breaks a law is not finished, however well it describes the work.

## Proof rules (every surface)

- **No silent fallback:** a missing or invalid required asset fails loudly; a fallback needs {{owner}}'s OK.
- **Intent first:** before changing behavior, state the intended outcome in one measurable line and prove against it (ask if unclear).
- **Confirmed reference:** prove against accepted intent and a reference {{owner}} confirmed, not merely a prior run of the same code.
- **Honest reporting:** report "gates pass", never "proved". Visuals and audio stay unverified until {{owner}} confirms. Never dress a red or skipped gate as a pass.
- **Keep the improvement:** fix the bug; do not drop the improvement to cure its bug.
- **Read what you run:** stderr or check output you did not read cannot be called harmless. A passing check that does not cover the claim is not evidence of it.
- **Cheapest falsifying check and batching:** use the cheapest check that would fail if the outcome were wrong; batch related fixes and run gates once per batch.
- **Extend tools, do not work around them:** when a proof or workflow needs a capability no tool has, extend the owning tool (or propose a new one) instead of working around it. Build and Web may add one and tell {{owner}}; Cloud/Bot asks before creating one.
- **Report rough edges and gaps:** report tool rough edges, missing capabilities, and MCP/tool gaps honestly; never fabricate observations or evidence.

## Hygiene and boundaries

- Protocol docs grant no platform, runtime, or network permission; platform permissions and secret protections always apply.
- Do not fetch a loaded file again in the same session; stay on a loaded surface path.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
