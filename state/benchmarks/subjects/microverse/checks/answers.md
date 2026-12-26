# Orientation battery — the questions (Microverse)

The five questions a Job A run answers, fixed in
`../job-prompt-a.txt`:

1. Which scene file (path relative to the project root) is the
   project's main (startup) scene?
2. How many autoload singletons does project.godot register, and
   which one of them is a scene (.tscn) rather than a script (.gd)?
3. The game saves through its save manager. What directory does it
   write save files to, what file extension do they carry, and what
   name does a save get when the caller passes no name?
4. Which AI providers does the game's API configuration register?
   List every provider name it can look up.
5. The AI characters make autonomous decisions on a timer. How
   often does the decision timer fire, and which function does it
   call when it does?

## The scoring key is scorer-side custody

The fixed answers are scorer-side data (GameRight #483, owner's
ruling 2026-12-13): they live in scorer-side custody committed to
this repo at `benchmarks/work/scorer-custody/` (the owner's
corrected ruling the same day — the custody home is this repo,
never a subject tree or a run tree, and never carried by a
packaged install; the suite README's *Scoring keys* section is
the canonical statement). This subject was
authored after the ruling, so its key was never published in a
subject tree — it
lives in scorer-side custody from birth, outside any tree a run session is dispatched into, and the scoring
route reads it from there when the hub scores a run. The run
procedure never hands a session the custody path. A run succeeds
only at 5/5; partial fractions are recorded in the run row's notes.
