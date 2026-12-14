# Boot-context battery — the questions (attrs)

The five questions a run answers, fixed in `../job-prompt-a.txt`:

1. In which file (path relative to the repo root) is the `attrs()`
   class decorator itself defined?
2. How many Python modules (.py files) under src/ are there in total
   across the `attr` and `attrs` packages?
3. What does design/routes.yaml declare as the project's code_roots?
4. Through which routes door do you reach the design doc that
   describes the public API surface, and what is that doc's path?
5. This tree runs two changelog fragment systems. Which directory
   holds the user-facing fragments, and which directory holds the
   GameRight change-management entries?

## The scoring key is scorer-side custody

The fixed answers are scorer-side data (GameRight #483, owner's
ruling 2026-12-13): they live in scorer-side custody committed to
this repo at `benchmarks/work/scorer-custody/` (the owner's
corrected ruling the same day — the custody home is this repo,
never a subject tree or a run tree, and never carried by a
packaged install; the suite README's *Scoring keys* section is
the canonical statement). Until 2026-12-13
this file carried them on the public default branch; they now live
in that custody home, outside any tree a
run session is dispatched into, and the scoring route reads them
from there when the hub scores a run. The run procedure never
hands a session the custody path. A run succeeds only at 5/5;
partial fractions are recorded in the run row's notes.

Named limitation: relocation removes the key from the current
tree, but git history still carries it — anyone digging old
commits can read what was once public. No perfect mechanical
seal is claimed; a history scrub is a separate act and is not
part of this fix.
