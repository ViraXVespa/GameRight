# Setup: the canonical adoption prompt, verbatim

The benchmark does not write its own setup prompt. The setup agent
for each tier receives **exactly the canonical copy/paste "Try it in
your game!" prompt** that ships with GameRight's adoption guide — in
the README and on the `docs/adopting` page — **at the pinned
GameRight version** (see `subject.md`), plus the target repo path.
Nothing more: no hub-side coaching, no extra context, no hints from
this suite. The measured setup is the one a real user gets.

The tier (simple / full) is the choice the canonical prompt itself
offers, selected for the tier being measured — the selection is made
the way the published prompt expresses it (the full tier is the
prompt's opt-in: the dispatch for a full-tier setup carries the
user's word "full", as the prompt requires; a simple-tier dispatch
does not), and the tier is recorded on the setup row.

The session this prompt is given to runs in the run's own environment
(suite README, *The install topology*): the install the prompt calls
for is made there, belongs to the run, and is what the job cells later
find on PATH — they never install their own. The topology governs the
environment the prompt is handed to, not its wording.

## Procedure

1. Take the canonical prompt text from the published guide at the
   pinned version — the README and `docs/adopting` page as they stood
   at that version's release tag — verbatim. The pinned version's
   prompt text (0.2.5) hashes to SHA-256
   `11dee43b00031668dc355508faad5ff19ae7f2b9ed577517b28526e31655514f`
   (the text between the guide's try-it-prompt markers, the
   surrounding code fence not part of the text); verify any copy
   against that hash before dispatching it — a copy that does not
   hash to it is not the pinned text, and the release tag's text
   governs. (The current checkout's copy no longer hashes to it:
   the prompt was corrected after 0.3.0 (the `--root`
   instruction; the pin line), so for this subject's line the
   release tag's text is the source, not the checkout's.)
2. Dispatch a fresh agent session whose instructions are composed
   exactly as the suite README's setup phase prescribes ("The
   dispatch, exactly"): that prompt text verbatim, plus the path of
   a pristine clone of the subject (prepared with `runner.py clone`,
   in the run's work area — the runner derives that root from its
   own location, so the path is the one this machine's preparation
   resolves, never a path written into a prompt or a doc) carried
   on a final `Target repo: <path>` line, plus — for the full tier
   only — a final line containing only the word `full`. The session
   starts in the run's own environment without GameRight installed;
   the agent installs GameRight from PyPI and configures the
   project, per the prompt.
3. When the session completes, sum its usage by `agent_id` (see the
   suite README's measurement source) and record the setup row with
   `record.py add --kind setup`, including `--tier`,
   `--gameright-version` (the version actually installed — read it
   from the environment, e.g. `gameright --version`, do not assume
   it), and `--prompt-sha256`. Keep the full prompt text with the
   setup record in the benchmark work area.
4. Snapshot the configured tree as the tier's golden starting state
   with `runner.py snapshot-setup`, and verify it against
   `setup-manifest.md`.

## A correction on this document's earlier text

This document previously carried a suite-authored prompt text
presented as "the canonical published setup prompt, byte-identical
in every run of its kind". It was not the canonical prompt, and it
contradicted the suite's own rules: it pinned a version ("Install
GameRight 0.2.5 from PyPI") where the canonical prompt installs the
latest published release and forbids pinning; it took the tier from
a separate "run brief" where the suite allows the setup agent the
canonical prompt plus the target repo path and nothing more; and it
hard-coded a checkout path (`~/workspace/GameRight/...`) where the
runner derives the work root from its own location, so any clone on
any machine resolves its own. The correction is recorded on issue
#539. Any run already dispatched with the earlier text is a
different battery and stands as recorded — it is not silently
re-read as a run of this one.
