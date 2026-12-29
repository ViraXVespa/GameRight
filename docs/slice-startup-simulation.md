# Slice startup simulation: rehearsing a task pickup

Status: settled
Read when: the owner asks for a simulation of a slice task pickup, or the startup's printed form changes

A startup simulation is a disposable-fixture rehearsal of a
task pickup: a seat walks the carried startup as a fresh
session would meet it, and grades what the startup hands
that session. It is a different instrument from the test
suites — the suites judge the code; the rehearsal judges
the printed procedure's usability by its intended user,
walking it as written, not as its author remembers it.

The subject is the carried startup, whole: `gameright
slice open` and `gameright slice start`, the session-plan
card they seed, the context packet written beside it, and
the entering instruction the tool prints at the end of the
act.

## The fixture

Run the rehearsal against a disposable area, never a
standing worktree: `gameright slice open <fixture-area>
--job <door.job>` on a throwaway branch, under the slice
rules — the fixture is never pushed and never carries a
PR, and it is removed when the report stands. The task
picked up is a real standing task or a fixture task
written for the run; say which, in the report.

## The five steps

1. **Inspect in dry-run and help modes first.** Read the
   task as the session would receive it, and read the
   launch and start commands' `--help` before running
   anything. A form the help does not state is a form the
   walk may not assume.
2. **Walk the printed start procedure against the actual
   commands.** Run the pickup as the entering instruction
   directs, in its order. Where the printed procedure and
   the tool's behaviour part, the behaviour is the fact
   and the print is the finding.
3. **Check each implied tool call.** For every call the
   procedure implies: its kind, its flags, its defaults,
   its output paths, and the evidence it is expected to
   leave. An implied call that does not stand as printed —
   a renamed flag, a default that moved, a path nothing
   writes — is a finding, priced by what a fresh session
   would do with it.
4. **Flag the four defects by name.** Misleading success
   (an act that reports well and did not happen), noisy
   output (volume that buries the act's own result), dead
   paths (printed steps that lead nowhere standing), and
   surprising defaults (a default a session would not
   predict from the print). Name the step each was found
   at; a flag without its step is an impression.
5. **Report the unverified as unverified.** A step the
   run could not exercise stands in the report as
   unverified, with the reason. The report never fakes a
   step it did not walk.

## The report

The report names: the task and fixture used; each step
walked, with its result; the flags, each with its step
and its evidence; and the unverified steps with their
reasons. Findings file as issues in the standing form —
the rehearsal itself fixes nothing in the startup it
grades.
