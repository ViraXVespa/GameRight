## A brand-new project: the route, in order

A project that does not exist yet takes this route — one
ordered path, each step's page named:

1. **Create the project directory.** An empty directory is
   the clean case. Git is not a prerequisite: nothing in this
   route needs a repo, and `git init` can happen whenever the
   project wants one.
2. **Install GameRight into the project's own environment**
   ([install.md](../install.md) states the environment rule). A
   project that will be a Godot game takes the full install
   even while it is still empty (install.md's classification
   rule for not-yet-existing projects).
3. **Finish the machine setup:** `gameright prove deps`
   until it says `RESULT PASS` ([setup.md](../setup.md)).
   The gate keeps failing while any required dep is missing,
   and by its measure the setup is not finished — but a
   missing dep blocks only the commands that name it (the
   gate's output says which dep each command needs, and each
   such command fails in plain words when run). A project
   that uses none of those commands records the absence in
   its setup record as a deliberate skip and proceeds;
   re-run the gate when the machine changes.
4. **Lay down the project's system:** `gameright setup
   starter`, run in the project directory (or with `--root`
   naming it — the same run either way). Its prerequisites
   are only that the directory exists; files already present
   that differ from the starter's are refused in plain words,
   never overwritten — the `.venv` step 2 created inside the
   project excepted: the starter excludes the project's own
   environment from that refusal, so a directory holding
   only `.venv` is still the clean case — and a tree already
   carrying a design/protocol corpus is refused toward `--classify`
   ([setup.md](../setup.md)'s starter section states them).
5. **Register the MCP surface with your agent host** — the
   server is `gameright doc mcp` (stdio; read-only by
   default); [core.md](../core.md) carries the registration
   example and the verification exchange. Verify it answers
   a `tools/list` before you finish. A setup that never
   connects the MCP server is a partial configuration of the
   tool as shipped (adopting.md states the discipline); a
   host that cannot attach MCP servers at all is a fact to
   record in the setup record, not a step to skip silently.
6. **Run the closing checks** — [closing-checks.md](../../protocol/closing-checks.md)
   carries the set, self-contained, every expectation
   stated in place for a new tree and an existing repo
   alike. The expectations that surprise on a new tree:
   `gameright
   doc changelog next` FAILs `no base version` until the
   first release picks the anchor up (the tree's own
   `changelog/README.md`, laid down by the starter, states
   the pick-up) — on a pre-release tree that is the
   expected state, not a broken setup; the lookup
   examples answer INFO until the project has code of its
   own for them to find — xref with no hits, context as a
   packet naming the sources still missing; `gameright prove
   gd-load` degrades to INFO on a tree with no
   `project.godot` yet (§4 states the rule for the runtime
   gates); and `gameright doc code-map check` answers INFO
   while the tree's code roots hold no live code — never a
   PASS over an empty universe. Close the step by
   recording the proof — `gameright setup proof --record`
   writes the recorded steps' verdicts and input
   fingerprints into `SETUP_NOTES.md`, so the next session
   runs `gameright setup proof --check` first and re-runs
   only what changed (the page's proof-record section
   states the flow and the table — and which three steps
   stand outside the record).
7. **Then grow.** As the first code lands: the code map's
   first row is authored by hand (adopting.md's step 4), and
   `gameright setup ci --check` goes stale as new capped
   surfaces appear. The check's message names none of its
   three causes, but the cause is readable from the two
   texts it compares: a workflow header version behind the
   version the check's RESULT line names is the version
   cause; a job set differing from the RESULT line's
   surfaces is the surfaces cause; header and jobs matching
   while the content still differs is a hand edit.
   Re-run `gameright setup ci --force` to regenerate the
   workflow; that staleness is the expected consequence of
   the tree growing, not a failure of the lay-down.

The rest of this page describes the end state that route
produces, section by section.
