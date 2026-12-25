## The done-before-open gate: `gameright status landing-check`

The landing-discipline checks a repo's CI runs —
changelog, prove, file-cap, roadmap derivation, demo
freshness — are deterministic and knowable before a
PR opens, yet the build loop kept running open → red
→ fix → green on exactly that family (measured on
DepthDriver, 2026-12-13: 4 of the 8 PRs the triage
waves opened that night were red on it, and PR
#1980's four reds before them were the same).
`gameright status landing-check` is the protocol
generalized into the base harness (issue #538):
done-before-open as a rendered verdict at the point
of action, not a paragraph a worker remembers.

The gate runs the checks **the tree itself declares**
and renders the verdict: **PASS**, or **MISS with each
miss's exact remediation printed**. The declaration
is a file of the tree's own, in the routes subset:

```yaml
checks:
  changelog:
    run: gameright doc changelog check
    fix: Add the entry this change owes under changelog/unreleased/, in the pool's shape.
    timeout: 120
```

Its path resolves in order: `--config PATH` (named
directly — and then the status config is not loaded
at all, the gates-check discipline), the `landing:`
path in `design/status.yaml` (layered top-level /
profile exactly like `gates:`), or
`design/landing.yaml` at the tree root. A tree with
no declaration anywhere is refused in plain words:
the gate renders no verdict over a set it did not
read, and an empty or undeclared set is never a pass.

Each entry declares `run:` (the command) and `fix:`
(the remediation its miss prints — required: a check
whose miss prints no remediation is the paragraph
this replaces, in data form), and may declare
`timeout:` in seconds (the default is 600). Unknown
keys at either level, a missing `run:`/`fix:`, or a
`timeout:` that is not a positive whole number are
config problems in plain words, and a malformed
declaration runs nothing.

A declaration may also carry a `direct:` section —
the steps the repo runs **outside** the gate, named
in the declaration itself:

```yaml
direct:
  code-map: runs as its own CI job; the gate does not repeat it
```

Each entry is a step name with a single-line note
saying why it runs direct (or no note at all). The
section is optional — absent means empty, never an
error, so declarations written before it existed
keep working — and a name may stand in only one of
the two sections: a step both declared and named
direct is a contradiction the parse refuses.

The section exists because every run also performs
a **coverage read** (issue #659). The harness
generates a tree's CI workflows (`setup ci`), so it
knows the check set CI carries for the tree — yet a
declaration could name a partial preventable set
with no surface naming what it did not cover, and
the gap stayed silent until a PR passed the gate
and failed CI on a check nobody had named anywhere
(the DepthDriver testbed hit exactly this: its CI
ran the code-map check as its own job while its
declaration named neither the check nor the direct
steps, which lived in a programme record elsewhere).
So the gate reads the tree's workflow files under
`.github/workflows/`, collects the harness check
jobs they carry, and prints the **uncovered set**:
the CI checks named neither under `checks:` nor
under `direct:`. The line rides every verdict as a
warning class, never a failure — a check may run
outside the gate deliberately, but it is named
somewhere: declared, listed direct, or printed
uncovered. A workflow file whose shape has drifted
past the read (no `jobs:` section, a line under it
that is not a job entry, bytes that are not UTF-8)
is named as unread with its problem, never guessed
at; a tree with no workflow files names that
absence the same way. The verdict over the declared
set is unchanged either way.

The same refusal of silence extends to the build
itself (issue #722). The coverage read asks whether
CI's checks are covered by the declaration; it
cannot ask whether **the build's own issue** is
covered by the roadmap — and the roadmap check
cannot ask it either, since it compares the
roadmap's stored state against its derived state,
and an issue absent from both sides of that
comparison is invisible to it (the absence #713's
and #663's missing roadmap lines stood in, while
every check on their landings passed). So when a
run names the build's issue (`--issue N`), the gate
also reads the tree's roadmap
(`design/roadmap.yaml`) for that issue's coverage:
the item whose `issue:` field cites it, or whose
prose cites it in the "also cites #N" form the
derivation reads. An issue cited by no item prints
an **uncovered** warning naming the remedy — add
the item through the roadmap's own machinery
(`gameright doc roadmap add`) in the same landing,
or record the exemption — and a citing item whose
stored status is `planned` (not started) prints a
**disagreement** warning over a build that is
landing: the record denies work the build's
existence proves. Both ride the verdict as warning
class, like the coverage line; the verdict over the
declared set stands unchanged, covered or not. The
read is local and narrow — the stored record
against the build's existence, no board reads, no
derivation; the full derivation stays
`doc roadmap check`'s. A tree with no roadmap, or a
roadmap whose items the scan cannot take, names
that state instead of guessing, and a run that
names no issue runs no such read and renders
exactly the verdict it rendered before.

Entries run in declaration order — **all of them**,
even past a miss, because stopping at the first would
rebuild the open → red → fix loop inside the gate.
Each `run:` is split with `shlex` and run **without a
shell**, in the tree root as the working directory,
the environment inherited, stdin closed; no shell
means no pipes or redirection in a declaration — a
declaration is an argv, which is a safety property,
not a limitation. Exit 0 is a pass (one line per
entry: its name, exit and duration). A non-zero exit
is a **miss**: the verdict prints the entry's `fix:`
text **verbatim** first, then the tail of its
captured output (the last 10 lines, labelled with the
full count) as the evidence — the remediation leads
because it is the payload the stdout budget must
never truncate away. An entry that cannot run — its
command cannot be started, does not split into an
argv, or times out (a timed-out entry is killed; a
timeout is not a miss, because the check did not
answer) — is **unrunnable**, its own named class:
never silently skipped, never a pass, and it makes
the run's state **defective**. The states are
`clear` (PASS), `missed` (MISS), `defective` and
`unverified` (the declaration could not be read), and
the run fails on any state but clear. Provenance
rides on the verdict's face: the declaration's path,
the tree, the read instant, and every entry's
declared command beside its outcome. The gate itself
writes nothing; a declared check's own writes are
that check's business.

Genuine test failures are signal, not discipline —
excluded by design, and the verdict says so on its
face, on every run: *this gate runs the preventable
checks the declaration names; test suites are not
landing checks, and this verdict says nothing about
tests.* Enforcement is declaration-shape only, stated
plainly: nothing in a declaration says whether the
command it names is a landing check or a test suite,
and the gate does not pretend to detect intent — no
name-matching, no command sniffing, which would be
intent theatre and would false-fire on legitimate
wrappers. What a repo declares is its own call.

The command is a local CLI surface. It is classified
**write** in the MCP access table — the honest class,
since the call executes the tree's declared commands
and a declared check may itself write — and MCP
dispatch refuses it outright, in the `doc mcp`
shape: a caller who could name a tree and its config
through the server would hold arbitrary code
execution by declaration.

```
gameright status landing-check --root ~/workspace/GameRight
```
