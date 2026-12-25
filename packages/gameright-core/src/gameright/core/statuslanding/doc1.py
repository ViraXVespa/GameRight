"""The done-before-open gate (issue #538).

The landing-discipline checks a repo's CI runs —
changelog, prove, file-cap, roadmap derivation, demo
freshness — are deterministic and knowable before a
PR opens, yet the build loop kept running open → red
→ fix → green on exactly that family: 4 of the 8 PRs
DepthDriver's triage waves opened on 2026-12-13 were
red on it, and PR #1980's four reds before them were
the same. DepthDriver HQ's local fix is a pre-PR
landing gate; this command is the protocol generalized
into the base harness, in the status family: done-
before-open as a rendered verdict at the point of
action, not a paragraph a worker remembers.

``gameright status landing-check`` runs the checks
the *tree itself declares* and renders the verdict:
**PASS**, or **MISS with each miss's exact remediation
printed**. The boundaries the Author approved:

- **the preventable set is per-repo config.** The
  declaration is a file of the tree's own —
  ``design/landing.yaml`` by default, its path
  declarable in design/status.yaml under ``landing:``
  (layered top-level / profile like ``gates:``), or
  named directly with ``--config`` (and then the
  status config is not loaded at all — the gates-check
  ``--registry`` discipline). The harness carries the
  protocol, never a repo's list: no check name is
  baked into this module.
- **genuine test failures are signal, not
  discipline** — excluded by design, and the verdict
  says so on its face (the doctrine line below).
  Enforcement is declaration-shape only: nothing in a
  declaration says whether the command it names is a
  landing check or a test suite, and the gate does
  not pretend to detect intent — no name-matching, no
  command sniffing. What a repo declares is its own
  call; the doctrine line is printed on every run so
  the exclusion is never a silent one.
- **the consumer shape is a thin runner** over the
  repo's own declared entry points — the seam HQ's
  DD gate already has.

The declaration is written in the routes subset (no
YAML library enters core): one top-level key,
``checks:``, a mapping of entry name to entry, in
declaration order — that order is the run order:

    checks:
      changelog:
        run: gameright doc changelog check
        fix: Add the entry this change owes under changelog/unreleased/, in the pool's shape.
        timeout: 120

Each entry declares ``run:`` (the command) and
``fix:`` (the remediation its miss prints — required:
a check whose miss prints no remediation is the
paragraph this replaces, in data form), and may
declare ``timeout:`` in seconds. Values are
single-line: the subset has no wrapped form, so a
long ``fix:`` stands whole on its own line, as the
example shows. Unknown keys at
either level, a missing ``run:``/``fix:``, or a
``timeout:`` that is not a positive whole number are
config problems in plain words, and a malformed
declaration runs nothing: refusals come before any
run, as everywhere in this family.

A declaration may also carry a second top-level
section, ``direct:`` — the steps the repo runs
*outside* the gate, named in the declaration itself:

    direct:
      code-map: runs as its own CI job; the gate does not repeat it

Each entry is a step name with a single-line note
saying why it runs direct (or no note at all). The
section is optional: absent means empty, never an
error, so declarations written before it existed
keep working unchanged. A name may stand in only
one of the two sections — a step both declared and
named direct is a contradiction the parse refuses
in plain words.

The section exists because of the coverage read
(issue #659). The harness generates a tree's CI
workflows (``setup ci``), so it knows the check set
CI carries for the tree — yet a declaration could
name a partial preventable set and nothing, anywhere,
said what it did *not* cover: DepthDriver's CI ran
the code-map check as its own job while its landing
declaration named neither the check nor the direct
steps (those lived in a programme record elsewhere),
and the gap stayed silent until a PR passed the gate
and failed CI on an unmapped module. So every run
that renders a verdict over a declaration it read
also reads the tree's workflow files under
``.github/workflows/``, collects the harness check
jobs they carry (the ``setup ci`` surface names),
and prints the **uncovered set**: the CI checks
named neither under ``checks:`` nor under
``direct:``. The line is a warning class, not a
failure — a repo may run a check outside its gate
deliberately — but the check is named *somewhere*:
declared, listed direct, or printed uncovered.
Silence is the only state the machinery refuses.
A workflow file whose shape has drifted past the
read (no ``jobs:`` section, a line under it that is
not a job entry, bytes that are not UTF-8) is named
as unread with its problem, never guessed at; a
tree with no workflow files names that absence the
same way, and the verdict over the declared set is
unchanged either way — the coverage read examines
a universe the verdict does not stand on, and says
so when it could not examine it.

The same refusal of silence extends to the build
itself (issue #722). The coverage read asks whether
CI's checks are covered by the declaration; it
cannot ask whether *the build's own issue* is
covered by the roadmap — and the roadmap check
cannot ask it either: it compares the roadmap's
stored state against its derived state, and an
issue absent from both sides of that comparison is
invisible to it (the absence #713's and #663's
missing lines stood in, while every check on their
landings passed). So when a run names the build's
issue (``--issue``), the gate also reads the tree's
roadmap (``design/roadmap.yaml``) for that issue's
coverage: the item whose ``issue:`` field cites it,
or whose prose cites it in the "also cites #N" form
the derivation reads. An issue cited by no item
prints an **uncovered** warning naming the remedy
— add the item through the roadmap's own machinery
in the same landing, or record the exemption — and
a citing item whose stored status is ``planned``
(not started) prints a **disagreement** warning
over a build that is landing: the record denies
work the build's existence proves (the shape #583's
line stood in, ``planned`` over a corpus at 14 of
15 measured). Both are warning class, like the
coverage line: the verdict over the declared set
stands unchanged, covered or not. The read is
local and narrow — the stored record against the
build's existence, no board reads, no derivation;
the full derivation stays ``doc roadmap check``'s.
A tree with no roadmap, or a roadmap whose items
the scan cannot take, names that state instead of
guessing, and a run that names no issue runs no
such read and renders exactly the verdict it
rendered before. The citation grammar is read here
in the narrow slice this read needs, because
gameright-core carries no gameright-doc dependency
(the statusrows precedent); the grammar's home
stays gameright-doc's roadmap.

Execution follows the statusmechanism substrate
discipline: each ``run:`` is split with the platform's
grammar (``platformfact.split_command`` — POSIX quoting
off Windows, the Windows argv grammar on it) and
run **without a shell**, in the tree root as the
working directory, the environment inherited, stdin
closed (a declared check that waits on input gets
EOF, not a hang). No shell means no pipes or
redirection in a declaration — a declaration is an
argv, which is a safety property, not a limitation.
**All entries run**, even past a miss: the verdict
names every miss in one pass, because stopping at
the first would rebuild the open → red → fix loop
inside the gate. Output is captured as bytes and
decoded UTF-8 with replacement — the gate reads other
tools' output, which is not guaranteed UTF-8, and a
decode crash must never be the gate's answer.

Exit/output mapping: exit 0 is a pass (one line per
entry: its name, exit and duration). A non-zero exit
is a **miss**: the verdict prints the entry's ``fix:``
text **verbatim** first, then the tail of its
captured output (the last 10 lines, labelled with the
full count) as the evidence. The remediation leads
because it is the payload the contract's stdout
budget must never truncate away; the tail is bounded
for the same reason. (The design comment on #538
ordered tail-then-fix at 20 lines; the budget is the
revision's reason, recorded on the PR.)

Timeout: per entry, from its ``timeout:`` or
``DEFAULT_TIMEOUT``. A timed-out entry is killed.
A timeout is not a miss — the check did not answer —
so it lands in the **unrunnable** class: a declared
entry that cannot be run (its command cannot be
started, does not split into an argv, or times out)
is a named defect of the run, never silently skipped
and never a pass.

"""
