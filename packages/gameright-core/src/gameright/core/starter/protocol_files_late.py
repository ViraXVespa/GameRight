from __future__ import annotations
from .plan import _Plan
from .indexes import _protocol_doc
from .maintenance import _maintenance_doc


def _protocol_files_late(plan: _Plan) -> dict[str, str]:
    files: dict[str, str] = {}
    files["protocol/prove.md"] = _protocol_doc(
        "Prove",
        "choosing, running or reporting the proof for any change",
        """The proof standard: state the claim, then run the
cheapest check that would fail if the claim were wrong,
then read the output.

- **Intent first.** Name what the change claims before
  choosing the check; a check that cannot fail on the claim
  proves nothing about it.
- **Live operations prove live.** Where the occasion a
  proof stands for is live, the proof runs live; a proof
  shaped around a controlled corpus states on its face
  what the live run cannot prove, and that statement is
  part of the claim. A specimen harness for a destructive
  suite is scaffolding — it lets the run stand; it is not
  a proof substitute.
- **Read the output.** A gate that was not read did not
  run. Report evidence and limits together: what passed,
  what was not covered, what could not be run here.
- **A test must earn its place.** Before writing one,
  name the breakage that would pass silently without it;
  a test whose honest answer is "none — it would fail
  loudly" is not written. A test written to prove one
  landing is a specimen: state its retirement when you
  write it, and retire it with the act unless it alone
  proves a standing behaviour.
- **Gates passing is not acceptance.** The checks prove the
  claims they check; acceptance is the owner's criteria in
  `design/overview.md` and the lines in
  `design/constraints.md`.

## Recipes

A proof stands at an address. Each recipe names the door
or gate this tree's routes declare for the work it proves,
and the command that stands at it; the standing recipes
below are wired into CI by `gameright setup ci` at
lay-down. Recipes grow with the work: if a proof needs a
check no tool does, extend the library in the same job
and add its recipe here — an unsupported impression is
never substituted for a check.

| Address | Proof |
|---|---|
| doc_library (routing or doc structure) | `gameright prove load-graph` |
| tools (code added, moved or deleted) | `gameright doc code-map check` |
| overview (the plan or its renders) | `gameright doc roadmap check` |
| doc_library (task files) | `gameright doc task check` |
| prove (any change) | a `changelog/unreleased/` entry (`gameright doc changelog check` in CI) |
| <the door.job of the project's own work> | <the commands, filled in by the project> |

The umbrella (`gameright prove prove`) selects its checks
from this tree's own data: `design/prove_rules.yaml`
declares which checks run, what triggers each, and the
failure classes (drift / claim / stale) their failures
carry. Where the file is silent the built-in defaults
stand; the file the starter laid down declares the
defaults in full, so the selection this tree runs is the
selection it can read.""",
    )
    if plan.cloud:
        files["protocol/maintenance.md"] = _maintenance_doc()
    files["protocol/tools.md"] = _protocol_doc(
        "Tools",
        "picking, running, adding or documenting a tool",
        """The tool facade: which tool a job starts with, and
where its detail lives. A tool has one owner; a job has one
starting tool.

Rules:

- **Extend or fix the tool rather than working around it.**
  A workaround is a second, unowned tool that happens to be
  a habit.
- A tool's contract is its output: the verdict line and the
  exit code are the interface; prose is commentary.
- New tools are catalogued here in the same change that adds
  them, with their owner.

| Job | Start with | Detail |
|---|---|---|
| Check the routing graph | `gameright prove load-graph` | `design/routes.yaml` |
| Work the plan | `gameright doc roadmap` | `design/roadmap.yaml` |
| Hand work between sessions | `gameright doc task` | `design/tasks/` |
| Read or patch the numbers | `gameright doc tunable` | `design/tunables.md` |
| <a job this project's own tools do> | <the tool> | <its catalogue or doc> |

When a catalogue outgrows this file, it moves to
`protocol/tools-<area>.md` siblings (the `tool-catalogues`
starter module) and this facade keeps the Job rows.""",
    )
    files["protocol/doc-library.md"] = _protocol_doc(
        "Doc library",
        "editing design docs, the code map, task files or tunables through the tools",
        """Document edits go through the scripted editors, not
by hand, wherever an editor exists:

- `gameright doc patch` for bounded edits to a doc,
- `gameright doc code-map patch` for code-map rows,
- `gameright doc task` for task files and their index,
- `gameright doc tunable set/add` for numbers,
- `gameright doc roadmap` for the plan and its renders.

The discipline the editors keep, and hand edits must keep
when no editor fits: edits are idempotent (running one twice
changes nothing the second time); a file's own BOM and line
endings survive an edit; an editor refuses in plain words
*before* writing when its input does not parse, and never
writes half an edit. When an editor cannot do a job, fix or
extend the editor in the same change — do not work around it
by hand and leave the gap for the next session.""",
    )
    files["protocol/release.md"] = _protocol_doc(
        "Release",
        "shipping or releasing a version; writing the changelog entry for a change",
        """Releases run on GameRight's changelog scheme; the
mechanics are `gameright doc changelog`'s and are not
restated here.

- Every change carries one entry in
  `changelog/unreleased/`, declaring its bump (the
  compatibility it claims: major / minor / patch), whether
  it ships, and its kind (its Keep a Changelog category).
  No exemptions.
- The version is named by the releaser when the release is
  assembled — never derived from the entries, never a date
  or a week number. The entries feed the changelog;
  `gameright doc changelog next` prints the pool's
  suggestion as advice beside the name.
- A release assembles the entries into `CHANGELOG.md`
  (`gameright doc changelog assemble --version M.m.p`) and
  stamps the named version; the release commit is tagged
  with it.
- <Who may cut a release, on what cadence, and how the tag
  is placed (CI on merge, or by hand) — the owner's call,
  recorded here when made.>

## The carry checklist

When a body of work is carried into this tree from a
declared source (a repo, a system, a spec) — or when a
release ships a carry — the carrier runs this checklist
once, as a document act kept with the port's record or
the release it ran for:

- The source is named, and its declaration stands as the
  run's input.
- Every element of the source is named, each with its
  counterpart in the carried tree or its disposition
  (carried, deliberately not carried, or missed — a
  missed element is a finding, not a silence).
- The run's document is kept with the release's or the
  port's record, where a later reader finds it.

The checklist is an act, not an account: nothing keeps
it standing, nothing flags it, and no standing surface
reads it. When a source declaration changes, the
checklist runs again as a fresh act on the new
declaration.""",
    )
    return files
