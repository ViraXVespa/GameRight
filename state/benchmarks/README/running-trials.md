## Running trials (the procedure)

1. **Prepare.** `runner/runner.py clone --subject <subject-id>
   --dest <path>` fetches the subject at its pinned
   commit. For job runs: `runner.py prepare --subject <subject-id>
   --arm without` makes a fresh
   pristine copy; `--arm with-simple` / `--arm with-full` copies the
   tier's golden snapshot. Prepare writes to the runner's default
   run-tree path unless `--dest` says otherwise.
2. **Setup (once per tier).** First, if the run has no environment
   yet, create the run environment (The install topology). If the
   tier's golden already stands for the line being measured, no
   setup is dispatched in this run: the hub installs the golden's
   version into the run environment as preparation (The setup
   phase, *The install when a setup stands*) and the cells run
   from the standing golden. On a fresh clone, dispatch a fresh agent
   with the canonical prompt verbatim + the repo path; it installs
   GameRight from PyPI into the run environment (The install
   topology) and configures the project. Record the row
   (`record.py add --kind setup`, with `--subject`, `--tier`,
   `--agent-id` and `--model` identifying the session, its
   `--input-tokens` / `--output-tokens` / `--tool-calls`,
   `--gameright-version` as actually installed, and
   `--prompt-sha256` — the subject's setup-prompt page spells the
   row out), then snapshot the tree as the
   tier's golden state.
3. **Job runs.** For each cell of the matrix (prompt A and prompt B ×
   the three arms): verify the arm's environment (Environment control —
   `runner.py check-env` and the attach evidence it produces; job
   cells never install — the CLI on PATH is the run's own install,
   per The install topology),
   prepare the arm's
   starting state (the runner's default destination is the fixed
   run-tree path the prompts name), dispatch a fresh agent with that
   prompt verbatim, let it finish, then run the subject's check
   (`checks/check.sh <tree> [arena-path] [custody-file]` — the
   scorer supplies the custody file holding the check's expected
   values; see Scoring keys) for the binary success verdict. Record the
   row with `record.py add --kind run`: `--subject`, `--arm` (the
   boot battery's with arm is `with-boot`) and the cell's
   vocabulary: battery rows carry `--battery boot-context` and
   `--prompt a` (the with-boot arm exists only on battery rows);
   job-matrix rows carry `--prompt a|b` and no `--battery` —
   Microverse's two jobs split the same way, Job A as the
   battery row (`--battery boot-context --prompt a`) and Job B
   as the job row (`--prompt b`),
   `--run` its replicate number, `--agent-id` and `--model`
   identifying the session, `--input-tokens` / `--output-tokens`
   (and `--tool-calls`; `--turns` and `--duration-seconds` when
   taken) with the usage summed by `agent_id`, `--success yes|no`
   from the check, `--gameright-version` as actually installed,
   which prompt ran and its SHA-256 (`--prompt-sha256`),
   `--instrument`, `--date`, and `--notes` for anything the row
   must carry that has no flag of its own (a battery's score
   fraction, for instance) — plus the verified
   environment (`--env-cli`, `--env-mcp`, and, on verified rows,
   `--env-mcp-mechanism` naming the attach and
   `--env-mcp-evidence` carrying check-env's bundle), the host's
   Godot version (`--env-godot`, read from the host at run time —
   see "The Godot version is recorded, not staged"), and
   the run's drift observation (`--drift none` or a short
   description of any out-of-scope work). A with-arm run whose MCP
   surface failed to connect is invalid — re-run it; do not record
   it.
4. **Report.** `record.py render` regenerates `results/SUMMARY.md` from
   `results/results.jsonl`. The hub commits updated results; numbers are
   never edited by hand.

Steps that need an agent runtime (dispatching the setup and job agents,
reading their usage rows) are hub steps by design — the runner automates
the mechanics (clone, reset, snapshot, check, record, render) and does
not pretend to automate the rest.
