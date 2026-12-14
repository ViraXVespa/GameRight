# Setup: the canonical adoption prompt, verbatim

The benchmark does not write its own setup prompt. The setup agent for
each tier receives **exactly the canonical copy/paste "Try it in your
game!" prompt** that ships with GameRight's adoption guide — in the
README and on the `docs/adopting` page — **at the pinned GameRight
version** (see `subject.md`), plus the target repo path. Nothing more:
no hub-side coaching, no extra context, no hints from this suite. The
measured setup is the one a real user gets.

The tier (simple / full) is the choice the canonical prompt itself
offers, selected for the tier being measured — the selection is made the
way the published prompt expresses it, and the tier is recorded on the
setup row.

## Procedure

1. Take the canonical prompt text from the published guide at the pinned
   version — the README and `docs/adopting` page as they stood at that
   version's release tag — verbatim. Compute its SHA-256, and verify
   the copy against the hash the subject's recorded setup rows carry
   for that version before dispatching it (the 0.1.1 rows record
   `9059cb061c5aaaffce5b255cdc56f344250a2e0c3c03af6541858cbd528577ce`;
   the 0.2.5 rows record
   `11dee43b00031668dc355508faad5ff19ae7f2b9ed577517b28526e31655514f`;
   the current checkout's copy no longer hashes to it — the
   prompt was corrected after 0.3.0 (the `--root` instruction;
   the pin line) — so
   the release tag's text is the source for that line). A copy that does not hash to the recorded value for
   its version is not that version's text, and the release tag's
   text governs.
2. Dispatch a fresh agent session whose instructions are composed
   exactly as the suite README's setup phase prescribes ("The
   dispatch, exactly"): that prompt text verbatim, plus the path of
   a pristine clone of the subject (prepared with `runner.py clone`)
   carried on a final `Target repo: <path>` line, plus — for the
   full tier only — a final line containing only the word `full`.
   The session starts in the run's own environment
   (suite README, *The install topology*) without GameRight installed;
   the agent installs GameRight from PyPI into that environment and
   configures the project, per the prompt. The install it makes is the
   run's install — the job cells inherit it on PATH and never install
   their own.
3. When the session completes, sum its usage by `agent_id` (see the
   suite README's measurement source) and record the setup row with
   `record.py add --kind setup`, including `--tier`, `--gameright-version`
   (the version actually installed — read it from the environment, e.g.
   `gameright --version`, do not assume it), and `--prompt-sha256`.
   Keep the full prompt text with the setup record in the benchmark work
   area.
4. Snapshot the configured tree as the tier's golden starting state with
   `runner.py snapshot-setup`, and verify it against `setup-manifest.md`.

## Dependency

Setup trials wait for the GameRight release that carries the canonical
prompt and adoption guide (0.1.1). Before that publish, there is no
canonical prompt to measure, and inventing one here would measure this
suite's prompt instead of the product's — so the setup phase is
specified, not rehearsed, until then. If a later release revises the
prompt, trials run the revised text and the per-row hash is what keeps
the change visible.
