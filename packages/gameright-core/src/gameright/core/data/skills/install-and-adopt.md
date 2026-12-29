# Installing and adopting GameRight
Skill: install-and-adopt
Version: 10
Applies when: a project without GameRight yet adopts it
Summary: Classify, install, the deps gate, the starter, CI, the closing run, the record's authored half.
Routes: local, cloud

Address: `adopting.simple-route` (`gameright look route --job adopting.simple-route`, only on FAIL or for a flag); its parts: `install.metapackage`, `setup.starter`, `setup.ci-checks`, `setup.closing-checks`.

1. Classify the project — your opening call: a Godot project, or an undecided one, takes the full install; a non-Godot project takes the generic toolsets only. Install in the project's environment, never system-wide: `python3 -m venv .venv`, activate, then `pip install --upgrade gameright` — the metapackage (nine distributions, one version) — or `pip install --upgrade gameright-look gameright-prove gameright-doc gameright-media gameright-img`. Latest, unpinned — pinning is the project's choice; `--upgrade` is not: a plain install over an older one reports success and changes nothing. Read it back — `gameright setup install-check` refuses a stale install in plain words, naming both versions — and keep the version for the record.
2. Pass the deps gate: `gameright prove deps`. The tools shell out to Python 3.11+, git, ffmpeg and ffprobe, Godot 4, Tesseract; the gate judges only installed toolsets. A missing dep blocks only the commands that name it; setup is unfinished while a required one is missing — unless the project uses none of them, when the skip is deliberate: the judgement and its reason are yours, recorded as the steps land. A recorded skip is a decision; a silent one, a hole.
3. Decide the scenario: several people and agents take shared (coordination modules by default); one operator takes solo (the coordination layer pre-filled as deliberate skips). `gameright setup starter` lays down the starting set (an example), in the target tree or with `--root`; name the decision: `--scenario <profile>` records it in the notes and supplies later defaults; omitting it takes no profile. Its only prerequisite: the target directory exists. Differing files are refused in plain words, never overwritten (`.venv` alone excepted); `--force` replaces deliberately, never the create-once files. A tree already carrying a design/protocol corpus gets the `--classify` worksheet: writes nothing, classifies what stands, converts no existing harness's records.
4. Wire CI: `gameright setup ci` writes `.github/workflows/gameright.yml` — one job per carried check surface, deps excepted (it proves a machine, not a tree); it goes stale (`--check` reports, `--force` regenerates).
<!-- gameright-setting:scenario:shared:start -->
   Where `design/status.yaml` stands, it also wires the three coordination checks.
<!-- gameright-setting:scenario:shared:end -->
5. Prove the adoption took: run the closing set whole: `gameright setup proof --run --name <a fresh name from the tree's own code> --keyword <a keyword>`. The command runs the set itself: owed steps run and are recorded, PROVED steps never re-run, and the never-skipped steps run with it — `prove deps`, the two lookups on your name and keyword. A step whose command the install lacks stands ABSENT. The command prints every verdict as rendered and closes PASS, or FAIL naming each step that did not render healthy; read it whole — the verdicts are the command's print, never a transcription. Then complete `SETUP_NOTES.md`'s authored half (create-once): what was configured (surfaces adopted, declarations made, version installed), what was skipped and why, any seams found. The machine-kept blocks are the tools'; the rest is yours.
<!-- gameright-setting:scenario:shared:start -->
   The closing set also runs the three coordination checks — `status claims-check`, `status decisions-check`, `status gates-check` — as never-skipped steps.
<!-- gameright-setting:scenario:shared:end -->
6. The boundaries: this is the simple tier: adoption adds files, restructures nothing; the full tier, opt-in only, does. GameRight stays installed tooling, never vendored; gdhealth is not part of it: an external checker, not installed here.
