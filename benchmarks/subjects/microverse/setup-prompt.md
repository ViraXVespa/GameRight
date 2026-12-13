# Setup prompt: Microverse (canonical, published)

This is the setup prompt for the microverse subject, in full: the
canonical published setup prompt, byte-identical in every run of its
kind. It names the GameRight version a setup run installs, the checkout
path, and the documentation set the run is told to read; every run row
that used it records which prompt ran (`prompt: setup`) and its
SHA-256 (`prompt_sha256`). Any run dispatched with different text is a
different battery and is recorded as one.

The prompt is about the *starting state* the job arms run from (see
`setup-manifest.md` for the yardstick a setup snapshot is verified
against before it is committed). The full GameRight version pin for the
subject lives in `subject.md`.

---

Install GameRight 0.2.5 from PyPI and read its documentation set
(the package overview, the adoption guide, and the harness tour).
You are working in a checkout of Microverse, a Godot 4.4 game, at
~/workspace/GameRight/benchmarks/work/microverse/run-tree. Set this
project up to use GameRight properly at the tier named in your run
brief (simple or full): install what that tier installs, write the
context and notes files it calls for, and leave the tree in the
finished state your brief describes.
