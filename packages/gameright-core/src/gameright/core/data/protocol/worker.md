# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Refactorer, desks) before editing or proposing work

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

## The brief

- **The start record is a required field of every brief:** the brief charges it, and the seat's first act is posting it on its card — the seat standing, the act, the tree and branch — before any other work begins. A seat dispatched without the charge stands invisible on its card until its first posting, however the work itself runs (specimen: GR #2090's act-3 seat, 2026-12-26).
- **Every dispatch names its thread's title:** the seat's own card and work, in the form `<Repo> #NNNN — <the work in a few words>`, carried by the desk's dispatch act as the seat's identity from the spawn. An inherited or copied title is a dispatch defect: the Author's activity list reads by title, and identical titles over different jobs make the pool unreadable (type case: the six-plus "Renumber changelog entries" threads, 2026-12-26).
- **The dispatch emits the seat's start:** opening a seat appends its record to the deployment's emissions file: `gameright signal emit started --worker <id> --issue <Repo#NNN> --desk <board name> --line "<at most 15 words>" [--label] [--parent] [--door] --deployment <dir>`. It stands the row open under its desk and opens its Job; under GR #1729 it is the claim — no gate, no token. Without it the seat stands invisible to the served state, however its card reads (GR #2143). The finish is emitted the same way at landing (`signal emit finished --proof <ref>`).
- **Every brief names the seat's curiosity level** — how deep a why the seat may chase alone before it must act or signal up: **answered** (the whys stand answered; run the expected path), **bounded** (chase a why whose answer could change this task's own work), **design** (the why is the work), **audit** (why all the way down, in reading only). The scale stands in [curiosity.md](curiosity.md). A brief that names none takes its work kind's default; the seat's start record names the level it runs at. A why past the level signals up, stated as a question — never chased silently, never dropped silently.
- **A build that changes a check's ground carries that check's disposition in its brief, decided before the PR opens:** the brief states each moved check's disposition — a red whose ground the build abolishes is disposed by the build's design, not cured by hand to satisfy the outgoing check; a red inherited from standing state is named as inherited and left standing; a red that is the build's own genuine miss is cured in-PR on its merits. A transition build's reds are read against its dispositions, never as undifferentiated failure (specimen: PR #2105, 2026-12-26; form improvised first at GR #1972).
- **A charge that evolves mid-flight stands the seat down:** on an amendment or supersession mid-build, the seat stands down at the next safe point, writes nothing until the desk confirms the charge settled, then resumes under the settled form. The stand-down is stated on the seat's card in the act, as the managed hold declared below; never a silent stop, never a prose wait (specimen: the first-retool seat, 2026-12-26). The brief carries the clause in this field: **a ground correction on the seat's card stops the build** — a ground correction, not only an amendment to the charge's text, stands the seat down the same way.
- **A ground correction declares the managed hold in the same act:** when a record correcting a charge's ground — a premise corrected, a design statement superseded, a method adjusted — lands on a card with a seat in flight, the desk whose seat it is declares the managed hold in that act — posting the correction or receiving it — never left to notice. The hold is declared in the standing form — stated on the seat's card, its reason the correcting record, its release condition the desk's re-confirmation against the corrected ground — and the seat stands down at its next safe point, writing nothing until the hold releases. A verified invalidation already stops dependents; this is that rule's surface on a seat in flight (specimen: GR #2144's seat, 2026-12-27).

## Design and scope

- Design docs are the living plan — the road we are building, not a route we must follow blindly. {{owner}} may change them at any time; agents may suggest improvements.
- Design questions {{owner}} already answered stay answered unless {{owner}} reopens them or new evidence shows the answer rested on a wrong description. A new request raises new questions: ask them; never invent answers.
- **A concept is settled when the design documents carry it:** the document update is the settlement's completion act, in the same breath — a settlement standing only in chat or on a card's face is an unsettled concept with a good memory, because seats build from the documents, not from the conversation. Every relayed settlement names the document update that completes it, or states that it hasn't happened. Any surface carrying a settled fact the documents don't is a post-it: the fact moves to its home (the owning repo's design, protocol, or state; a surface's own protocol doc for surface-scoped content) or is struck — never maintained in parallel; house files keep only bare environment facts.
- Design or product ambiguity (not only player-facing) is asked before code and waits for the answer, even under always-allow access. Code shape and helpers inside one system are implementer decisions; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Implement the systems the task names. Do not add unasked systems or scaffolding; suggest them in a question.
- Coverage fills gaps in the live tree; it is never license to delete and rebuild. A behavior change outside the task is a proposal, not an edit.

## Designing a protocol

- **Read `protocol/efficiency.md` before drafting one.** A protocol is designed against its laws and checked against them before it settles; a protocol that breaks one is not finished, however well it describes the work.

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
- Do not fetch a loaded file again in the same session. If a surface path file is already loaded, stay on that path.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
