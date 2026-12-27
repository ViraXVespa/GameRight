# Shared worker protocol

Status: settled
Read when: every agent surface (Local, Cloud, Web, Refactorer, desks) before editing or proposing work

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

## The brief

- **The start record is a required field of every brief:** the brief charges it, and the seat's first act is posting it on its card — the seat standing, the act, the tree and branch — before any other work begins. A seat dispatched without the charge stands invisible on its card until its first posting, however the work itself runs (specimen: GR #2090's act-3 seat, 2026-12-26 — dispatched with the Understanding-before-build charge and no start record, invisible on its card until the desk cured the brief mid-flight).
- **Every dispatch names its thread's title:** the seat's own card and work, in the form `<Repo> #NNNN — <the work in a few words>`, and the desk's dispatch act carries that title as the seat's identity from the spawn. A thread carrying an inherited or copied title — a predecessor's work, a neighbouring course's — is a defect of the dispatch: the Author's activity list reads by title, and identical titles over different jobs make the pool unreadable (type case, 2026-12-26: at least six threads titled "Renumber changelog entries", several of them other cards' work entirely, standing beside the renumbering course that had already landed and closed). The form is the worker_dispatch skill's, carried into this protocol so it stands in the system's records, not only in a skill.
- **Every brief names the seat's curiosity level** — how deep a why the seat may chase on its own before it must act or signal up: **answered** (the whys stand answered; run the expected path), **bounded** (chase a why whose answer could change this task's own work), **design** (the why is the work), **audit** (why all the way down, in reading only). The scale stands in [curiosity.md](curiosity.md). A brief that names none takes its work kind's default; the seat's start record names the level it runs at. A why past the level signals up, stated as a question — never chased silently, never dropped silently.
- **A build that changes a check's ground carries that check's disposition in its brief, decided before the PR opens:** for each check whose ground the landing moves, the brief states the disposition — a red whose ground the build abolishes is disposed by the build's design, not cured by hand to satisfy the outgoing check; a red inherited from standing state is named as inherited and left standing; a red that is the build's own genuine miss is cured in-PR on its merits. A transition build's reds are read against its dispositions, never as undifferentiated failure (specimen: PR #2105, 2026-12-26 — the renders build met standing checks enforcing the in-branch era its landing abolished, and the conflict surfaced as red CI instead of as dispositions decided in its brief; the packaging trio's landing act, GR #1972, is the form improvised before it stood as a field).
- **A charge that evolves mid-flight stands the seat down:** when an amendment or supersession to the seat's charge lands while it is building, the seat stands down at the next safe point and writes nothing further until the desk confirms the charge has settled; it then resumes in place under the settled form. The stand-down is stated on the seat's card in the act — the managed hold in the form the seat performs today: a declared hold carrying its reason and its release condition, never a silent stop and never a prose wait (specimen: the first-retool seat, 2026-12-26 — it built under the retool form's first amendment and unwound the whole build under the second; a clean ending bought with a build and a restore that the stand-down would have priced at a hold). The brief carries the clause in this field: **a ground correction on the seat's card stops the build** — a record that corrects the ground the charge rests on, not only the charge's own text, stands the seat down at the next safe point; it writes nothing and waits for the desk's re-confirmation of the charge against the corrected ground.
- **A ground correction declares the managed hold in the same act:** when a record correcting the ground a charge rests on — a premise corrected, a design statement superseded, a method adjusted — lands on a card with a seat in flight, the desk whose seat it is declares the managed hold in that act, whether the desk posts the correction or receives it; declaring it is not a judgement call left to notice. The hold is declared in the standing form — stated on the seat's card, carrying its reason (the correcting record) and its release condition (the desk's re-confirmation of the charge against the corrected ground) — and the seat stands down at its next safe point and writes nothing until the hold releases. A verified invalidation already stops dependents; this is that rule's surface on a seat in flight (specimen: GR #2144's seat, 2026-12-27 — three corrections landed on its card at 01:06, 01:07, and 01:16 CST and no hold was declared; the seat produced the whole build before the Author's deletion at 01:28).

## Design and scope

- Design docs are the living plan — the road we are building, not a route we must follow blindly. {{owner}} may change them at any time; agents may suggest improvements.
- Design questions {{owner}} already answered stay answered unless {{owner}} reopens them or new evidence shows the answer rested on a wrong description. A new request raises new questions: ask them; never invent answers.
- **A concept is settled when the design documents carry it:** the document update is the settlement's completion act, in the same breath — a settlement standing only in chat or on a card's face is an unsettled concept with a good memory, because seats build from the documents, not from the conversation. Every relayed settlement names the document update that completes it, or states that it hasn't happened. Any other surface carrying a settled fact the design documents don't is a post-it: the fact moves to its home — the owning repo's design, protocol, or state for the general form, the surface's own protocol doc for operating content scoped to that surface — or is struck; it is never maintained in parallel, and the house files keep only bare environment facts, with no operating content.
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
- **Extend tools, do not work around them:** when a proof or workflow needs a capability no tool has, extend the owning tool (or propose a new one) instead of working around it. Build and Web may add a helpful tool and tell {{owner}}; Cloud/Bot asks before creating a new tool.
- **Report rough edges and gaps:** report tool rough edges, missing capabilities, and MCP/tool gaps honestly; never fabricate observations or evidence.

## Hygiene and boundaries

- Protocol docs grant no platform, runtime, or network permission; platform permissions and secret protections always apply.
- Do not fetch a loaded file again in the same session. If a surface path file is already loaded, stay on that path.
- Open a topic door only when its `read_when` matches, a job names it, or {{owner}} names that work. **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
