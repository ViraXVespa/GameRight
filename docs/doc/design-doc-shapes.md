## The shapes: indexes and documents

### The shapes: indexes and documents

**The design index** (`design/README.md`): a plain-words
intro stating what the folder is for, a status key (below),
a short rules block that applies to every doc in the
folder, then tables — a foundation-documents table (Doc |
What it is) and per-area tables (Doc | Covers | Status). It
also carries an explicit **"What does not live here"**
section naming, by name, the neighbouring doc systems that
stay put — a legacy `docs/` tree, a decisions log, whatever
the project already has — and the promotion path a legacy
note takes into `design/` when it earns one. The index says
what does not belong as plainly as what does; a reader
should never have to guess which system a document belongs
to.

**The protocol index** (`protocol/README.md`): a short
intro naming the root `AGENTS.md` as the entry point and
this folder as where protocol detail grows, then one table
— Doc | Covers | Status — including a row for the root
`AGENTS.md` itself.

**Status runs on two axes, and they stay separate.** Every
doc has a *kind* — what the doc is: a spec, a guide, a
record, a procedure — and a *lifecycle status* — where it
stands. DepthDriver's lifecycle words are **settled**
(decided and in force), **in build** (decided, being
built), and **open** (questions still the owner's to
answer). Which folder a doc lives in is decided by what it
governs — the project, or the work — never by either axis,
and the two axes are never crammed into one word. The
lifecycle vocabulary is the adopter's to choose, matched to
its docs' lives (the game repo's design docs run on
different words than DepthDriver's), but it is a **closed
vocabulary, declared in one place**: the folder index's
status key. That discipline is learned the hard way from
the demo this system descends from, whose per-file
`Status:` headers were unvalidated free text: the
vocabulary drifted to eleven strings, synonyms and all, and
nothing checked them. Pick few words, write them in the
index, use only those. A doc's lifecycle status lives in
its folder index; a protocol doc also repeats it in its
Status line (below). `prove load-graph` enforces the words
wherever the indexes declare them: a routed design doc
whose Status header names an undeclared kind — or carries
no header — a routed protocol doc whose Status line names
an undeclared lifecycle, and an index row whose Status
cell falls outside the declared lifecycle are each a
check failure naming the file and the declared words. An
axis the indexes do not declare is not judged, and the
check says so in its output rather than passing silently.

**A protocol doc** has a fixed shape: a title, a **Status
line** under it ("settled — decided by <the owner>,
<date>"), plain-words sections, and a **Decided** record at
the end listing the dated decisions the doc rests on. Docs
state facts and rules; where a doc amends another, it says
so inside the doc and names which one governs.

**A design doc** follows its index's rules block; its
standing rule is that a design choice which is the owner's
and unmade stays an **open question in the doc** — never
filled in by assumption. The folder is the canonical home:
copies in agent workspaces are working detail, not the
record.
