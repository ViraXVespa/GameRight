# Command catalog

Generated from the command registry by `python -m gameright.core.generate`.
Do not edit by hand; change the definition and regenerate.

Producer: gameright 0.3.9 · registry: 240 commands · sha256: e8f46bc37e997bb0c19e0b1dd0b7271052c558d6f5e59f3cc1e5d627723afdca

## look — Find things: lookups, summaries, route cards (read-only).

### `gameright look about`

Describe the look phase group and list its commands.

Arguments:

- `--verbose` (flag) — Also show each command's handler path.

### `gameright look changed`

Git-changed paths with sizes; --since a commit, or --history to compare paths.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--scope` (option, str) — Comma- or space-separated path prefixes to keep (default: everything).
- `--since` (option, str) — List committed paths that differ from this commit to HEAD instead of the worktree.
- `--history` (option, str) — Comma- or space-separated paths: latest commits for each, and which changed last.
- `--per-path` (option, int, default 5) — With --history: commits listed per path (default 5).
- `--head` (flag) — Also print the HEAD sha and the recent log.
- `--log-count` (option, int, default 10) — With --head: log lines shown (default 10).

### `gameright look context`

Assemble a bounded context packet for an area, system, or keyword.

Arguments:

- `target` (positional, str) — Area, system, or keyword to assemble context for.
- `--root` (option, str) — Tree to read routes, codemap, and docs from (default: the project tree the working directory is in).

### `gameright look facade`

List a facade script and its cluster-folder helpers, by size.

Arguments:

- `target` (positional, str) — Facade .gd path, or a cluster folder.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).

### `gameright look func`

Show one GDScript or Python declaration, and nothing around it.

Arguments:

- `name` (positional, str) — Declaration name to find.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--path` (option, str) — File to read the declaration from (default: search the tree for it).
- `--full` (flag) — Print the whole declaration (default: first 20 lines).

### `gameright look output`

Page or search a stored command body by its output handle (q17): the whole body an over-budget command stored under _logs/output-store. No handle lists the store's entries.

Arguments:

- `handle` (positional, str) — The output handle to read (e.g. q17), as the omitting command's note named it. Omit to list the store's entries.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--start` (option, int, default 1) — First line of the page (default 1).
- `--count` (option, int, default 50) — Lines in the page (default 50).
- `--match` (option, str) — Serve only the lines containing this text, with their line numbers, instead of a page.

### `gameright look route`

Print one routes.yaml door or job card; with neither, list the doors.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--door` (option, str) — Door name (print its card).
- `--job` (option, str) — Job id, door.job (print its card).
- `--digest` (flag) — With --door: one line per doc; with --job: that doc's headings with line numbers.
- `--gates` (flag) — Print the full gate triggers (default: gate names only).

### `gameright look scenes`

List .tscn nodes and attached scripts without dumping scene files.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--path` (option, str) — Scene file or folder (default: scenes).
- `--max-nodes` (option, int, default 200) — Max nodes listed across all scenes (default 200).

### `gameright look scripts`

Function inventory per .gd file: counts and the largest functions.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--path` (option, str) — One .gd file or folder (default: the live scripts/ and tools/data/ trees).
- `--top-funcs` (option, int, default 6) — Largest functions to list per file (default 6).
- `--names` (flag) — Print function names only, no line ranges or sizes.
- `--all-names` (flag) — Every function name in source order (implies --names).

### `gameright look stat`

Bytes, lines, BOM, EOL and indent for a path — no file-body dump.

Arguments:

- `target` (positional, str) — File to stat, or a folder with --glob.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--glob` (option, str) — With a folder target: glob of files inside it to stat, e.g. *.gd.
- `--max` (option, int, default 40) — Max files listed for a folder or glob (default 40).

### `gameright look summary`

A job's last run in brief: verdict, failures, and tail from its run log.

Arguments:

- `job` (positional, str) — Job name: the folder under _logs/ to summarize.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--run` (option, int, default 1) — Which run to summarize: 1 = newest (default), 2 = the one before.
- `--index` (flag) — Print only the job's run index, not a run summary.

### `gameright look xref`

Text search in a tree: a per-file index, or every hit when there are few.

Arguments:

- `pattern` (positional, str) — Text to find (case-insensitive).
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--path` (option, str) — One file or folder to search instead of the default source folders.
- `--include` (option, str) — Filename glob to limit the search, e.g. *.gd (default: all files).
- `--regex` (flag) — Treat the pattern as a regular expression.
- `--expand` (option, str) — List every hit in this one file instead of the index.

## prove — Verify changes: gates, checks, smokes.

### `gameright prove about`

Describe the prove phase group and list its commands.

Arguments: none.

### `gameright prove affected-tests`

Affected-test selection for adopter CI (issue #844), the coupled form of a tree's tools/affected_tests.py placeholder: select the tests a change set touches, derived from the tree's own import graph and its design/affected.yaml declaration, each selected test named with its derivation. Where the graph is silent the door keying answers (issue #1563): a file no test imports selects the suites of the doors it keys to in design/routes.yaml. A full trigger or an unmapped change selects the whole suite; --pr unions the always-run set and states the run plan at suite grain with its precision figure; --suites-out writes the plan's suites; --misses reads a main full run's failing suites against a range's selection and names the selection misses; --run runs the selection; --guard/--guards and --e2e-needed answer the gates; --emit-ci writes the generated CI workflow.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--base` (option, str) — Diff base for the change set (default: the merge-base of HEAD with origin/main).
- `--files` (option, str) — Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths.
- `--pr` (flag) — Select what the PR path runs: the affected tests plus the declaration's always-run set.
- `--all` (flag) — Select the whole suite.
- `--run` (flag) — Run the selected tests with unittest instead of only listing them.
- `--guard` (option, str) — Print true/false: does the change touch this declared guard's inputs?
- `--guards` (flag) — Print the guards the change can stale, one per line.
- `--e2e-needed` (flag) — Print true/false: does the change touch the declaration's e2e patterns?
- `--emit-ci` (option, str) — Write the generated CI workflow to this repo-relative path and stop.
- `--suites-out` (option, str) — With --pr: also write the run plan's suite directories, one per line, to this path (repo-relative or absolute) — the list a board run then executes, so the PR runs its selection and nothing else (issue #1563).
- `--misses` (flag) — The main-side miss read (issue #1563): with --base naming the last full run's head, read the merged range's PR selection and name the suites in --failed-suites that stand outside it — selection defects against the keying.
- `--failed-suites` (option, str) — Comma-separated suite directories a main full run failed; read by --misses.
- `--misses-out` (option, str) — With --misses: also write the miss suite directories, one per line, to this path (repo-relative or absolute).

### `gameright prove baselines`

Judge a tree's standing prove size baselines in one read (issue #725): for each baseline that stands — file-cap's, docs-size's (judged under the tree's prove-ruleset tiers) and script-cap's — run the owning check's own judgement and classify every entry: CURRENT (stands as recorded), BANKABLE (shrunk or vanished, none grew; a plain re-save banks them), RAISE (grew or unrecorded; a re-save refuses them without the raise pair), DEFECT (the check could not judge), UNJUDGED (the check examined nothing, or its toolset is not installed — named, never acquitted). With --save, perform the protocol: bankable baselines are re-saved through each owning check's own save, raise baselines only under --allow-raise/--raise-issue (without the pair the owning save runs so its own refusal is the report), and every saved baseline is re-judged before it is called banked. With --save --landing-with REF the saves are landing derivations (issue #735): every judged baseline — even one whose working copy the merge left unreadable — is re-derived from the merged tree against the union of the two landings' recorded claims, on the ordinary landing path; beyond-claim growth refuses without the raise pair, or is recorded on its entries under it. A tree with no standing baselines is an INFO, never a vacuous PASS. A growth ledger (design/baseline-growth.json, issue #760) declared by the tree adds two modes, each its own act: --ledger-base REF judges it against the ref; --assemble-ledger REF assembles its records at landing. No ledger, nothing owed.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--save` (flag) — Also perform the re-saves: bank what is bankable through each owning check's own save, and re-judge every saved baseline before calling it banked.
- `--landing-with` (option, str) — With --save: derive every judged baseline at landing instead of re-saving it (issue #735) — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); each baseline is recomputed from the merged tree's measurements judged against the union of the two landings' recorded claims through its owning check's own save, verified idempotent before it writes, and re-judged before it is called banked. The ordinary landing path for the size baselines: a committed baseline differing from the derivation is the machinery's input, not the landing's defect.
- `--render` (flag) — With --save --landing-with: the derivation as a render invokes it (issue #1943) — the generated-surfaces render's form. A member whose owning check's gate the tree's prove ruleset stands down (gate: off) and whose derivation refuses on the raise alone is reported as a measurement in the read's gate_off form: nothing is written, the composed surface stands as the committed one stands, and the member reads measured, never refused. A defect or an unjudged member still fails, and a member whose gate stands on refuses as the save act refuses.
- `--allow-raise` (option, str) — With --save: authorise a raise baseline's upward moves as deliberate; the reason is recorded on each raised entry beside its --raise-issue.
- `--raise-issue` (option, str) — With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry.
- `--ledger-base` (option, str) — Judge the standing growth ledger (design/baseline-growth.json) against this git ref (issue #760): every upward baseline move since the ref must be covered by the ledger records added since the ref, chaining byte-exact from the value at the ref to the standing value; a record added with no move under it fails, and the records standing at the ref are append-only. A tree carrying no ledger owes nothing.
- `--assemble-ledger` (option, str) — Assemble the growth ledger's records at landing against this git ref (issue #760) — the merge base the landing is read off: for every upward baseline move no standing record names, assemble the record from the verified move (baseline, path, from, to read off the ref and the standing tree) and the authored half (reason, issue) standing on the landed entry's raise records, and append it to design/baseline-growth.json. A move whose entry carries no covering record refuses the assembly, as does a standing record the adjudication refuses; nothing is written on a refusal. A tree carrying no ledger assembles nothing.

### `gameright prove build`

The one batch gate: import + script-cap + load-graph + gd-load over a Godot project, one verdict.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--baseline` (option, str) — Also run warnscan against this baseline JSON.
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `gameright prove caption-correspondence`

Exhaustive rendered-vs-stated text equality over a built artefact (issue #640): every card the stated forms file names must be presented exactly once in the artefact (an HTML file, or a directory whose .html files are all read) with equal text — a card is an element carrying the card attribute (--card-attr, default data-card), its rendered text its subtree's text — and every mismatch is reported with its card identity (blank, mismatch, unpresented, duplicate). With --population the artefact's presented cards join the population, so a presented card with no stated form is a mismatch too: the shipping-gate mode a build pipeline runs before a review pass. Equality is judged on the whitespace-collapsed form of both sides; a run examining no cards is INFO, never a vacuous pass.

Arguments:

- `--artefact` (option, str, required) — The built artefact: one HTML file, or a directory whose .html files are all read.
- `--card-texts` (option, str, required) — JSON file: a list of {"card": <id>, "text": <text>} entries — the artefact's own record of what each card is stated to say.
- `--card-attr` (option, str, default data-card) — The attribute carrying a card's identity in the artefact (default data-card).
- `--population` (flag) — Judge the whole population: presented cards with no stated form are mismatches too.

### `gameright prove cases`

Show a tree's own prove cases as the routing table: the cases declared in design/prove_cases.yaml and the cases derived from the shot flows on disk (shot-<flow>, marked DERIVED) — every case with the areas it covers, its route (when patterns and status triggers), its judge kind and what runs, declared cases in declaration order, derived after them. A declared case of a derived case's name replaces it (the override) or skips it. A malformed declaration is refused in plain words; a tree with neither declaration nor flows is told so.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).

### `gameright prove catalogs`

Check a tree's generated surfaces against the registry and its docs' gameright references against the command list.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).

### `gameright prove chunk-finish`

Finish an unused-sweep chunk (restored from the demo's check chunk-finish): run the unused sweep, plus script-cap, gd-load, file-cap and code-map check when the changed set needs them, and prove unless --no-prove; a failing phase reruns once. GDScript and Python. Never commits.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--paths` (option, str, repeatable) — Chunk globs passed to the unused sweep's chunk view.
- `--baseline` (option, str) — With --paths: chunk view saved earlier, passed to the sweep.
- `--plan-out` (option, str) — With --paths and --chunk N: when every phase is green, write the chunk's plan block there.
- `--chunk` (option, str) — Chunk number or label for the plan block.
- `--base` (option, str) — Diff base for the changed set (default: origin/main, else main, else HEAD).
- `--no-prove` (flag) — Skip prove (quick loop; the final finish includes it).

### `gameright prove classify`

The CI classify derivation (issues #1399, #1734, #1966): classify a pull request's changed paths once, in the tool — the tests class from the tree's affected declaration (design/affected.yaml over the derivation's defaults), the wheels class from the package paths, and the per-package independence set from the packages' declared dependencies — and emit the verdict as GitHub outputs (tests, wheels, wheelhouse, indep) when GITHUB_OUTPUT stands in the environment, with the classification as the step summary when GITHUB_STEP_SUMMARY stands. Every doubt stands the full run: a non-pull-request event, an underivable or empty change set, or a change to the gating's own inputs. Both of a tree's workflows invoke this one derivation; no copied class lists stand in YAML.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--base` (option, str) — The base branch the change set diffs against (origin/<base>...HEAD); default: the BASE_REF environment variable.
- `--event` (option, str) — The event name to classify under; default: the EVENT_NAME environment variable.
- `--files` (option, str) — Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths.

### `gameright prove contracts`

Check the command contract: every registered handler resolves, the CLI parser carries every command, and command ids and MCP tool names are unique.

Arguments: none.

### `gameright prove coverage`

Count a tree's prove cases (declared in design/prove_cases.yaml, plus the cases derived from the shot flows on disk) against its code map and its verdict ledger: per area the live, skipped and disabled cases standing for it; the uncovered areas; the unrouted cases (no route that can fire in this tree); the unproved cases (never run, stale since their last verdict, or standing failed — a standing failure naming the failure classes its verdict carried); the judge kinds in use; and the shot states the tree declares — reached when a proved shot case's flow stands for them, skipped when a reason is recorded, unreached and named otherwise. Nothing runs: this is a read over the case universe, the ledger and the shot declarations.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).

### `gameright prove deps`

Check this machine against the toolsets' and the tree's deps.toml manifests: every dep they need, found or missing.

Arguments:

- `--root` (option, str) — Tree whose carried deps.toml is judged with the toolsets' manifests (default: the tree the working directory stands in, found by walking up for the nearest deps.toml).

### `gameright prove docs-size`

Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first. Under the prove umbrella the sweep judges by the ruleset's tiers, and that judgement ratchets against a size baseline (design/docs-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved. With --dupes, run the repeated-sentence sweep instead (the demo's doc signal-to-noise half): sentences standing in two or more docs, each a candidate for one canonical home — a repeat confessed in the allow file with a written why stands resolved.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--limit` (option, int, default 8000) — Size limit in bytes (default 8000).
- `--all` (flag) — List every doc, not only those at or over the limit.
- `--baseline` (option, str) — Size baseline the tier judgement ratchets against (default design/docs-baseline.json when it stands; an empty value disables the ratchet).
- `--save-baseline` (option, str) — Write the current over-budget docs, judged under the tree's prove-ruleset tiers, as a size baseline JSON here.
- `--landing-with` (option, str) — With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict.
- `--allow-raise` (option, str) — With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry) as deliberate; the reason is recorded on each raised entry beside its --raise-issue.
- `--raise-issue` (option, str) — With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry.
- `--baseline-base` (option, str) — Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run.
- `--change-base` (option, str) — Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice.
- `--dupes` (flag) — Run the repeated-sentence sweep over the same doc set instead of the size sweep (--limit and --all do not apply).
- `--min-chars` (option, int, default 60) — --dupes: minimum normalized sentence length to compare (default 60).
- `--allow` (option, str) — --dupes: allow file naming the confessed repeats (default design/doc-dupes-allow.json).

### `gameright prove dupes`

Duplicate-code sweep (godot-qa kit): duplicate functions, repeated blocks and literal-blind repeats; --gate checks them against the tree's allow file.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--lang` (option, str, default all) — Which sources to scan: gd, py or all (default all).
- `--min-lines` (option, int, default 4) — Min function body lines for exact/shape/near groups (default 4).
- `--min-block` (option, int, default 8) — Min consecutive repeated code lines for block clones (default 8).
- `--min-run` (option, int, default 4) — Min adjacent literal-only call repeats for a run (default 4).
- `--min-clone` (option, int, default 6) — Min consecutive loose lines for a clone (default 6).
- `--gate` (flag) — FAIL on a gated row not in the tree's dupes allow file (or a stale entry).
- `--gate-score` (option, int, default 12) — Non-run rows at or above this score are gated (default 12).
- `--top` (option, int, default 40) — Ranked rows printed after the summary (default 40).

### `gameright prove extract`

Judge one named extraction (the Refactorer's gated flow): a dupes cluster key plus a receiving owner, ruled on by the measured-duplication, do-not-merge and owner-floor gates. Read-only — it rules on the proposal and moves nothing.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--key` (option, str) — The dupes cluster to judge, by the key `prove dupes --gate` prints.
- `--owner` (option, str) — The existing file that receives the cluster's shared body.
- `--new-module` (option, str) — A new module to create as the receiving owner instead of --owner (name exactly one of the two).
- `--limit` (option, int, default 10000) — The floor in bytes the receiving owner must stay under with the moved code inside it (default 10000, the script cap).
- `--lang` (option, str, default all) — Which sources the dupes sweep reads the cluster from: gd, py or all (default all).
- `--min-lines` (option, int, default 4) — Min function body lines for exact/shape/near groups (default 4).
- `--min-block` (option, int, default 8) — Min consecutive repeated code lines for block clones (default 8).
- `--min-run` (option, int, default 4) — Min adjacent literal-only call repeats for a run (default 4).
- `--min-clone` (option, int, default 6) — Min consecutive loose lines for a clone (default 6).
- `--gate-score` (option, int, default 12) — Non-run rows at or above this score clear the near-identical bar (default 12).

### `gameright prove facade-graph`

Analyze a tree's Python as the units its facade discipline ships (issue #1406): a facade and the pieces it fronts form one functional unit, reachability and liveness verdicts are stated per unit (live / string-reached / test-only / dead — dead fails), and the whole's shape is reported per unit: facade layering, hollow re-export pieces, code blocks repeated inside the unit, and function families implemented in parallel under one role suffix. The universe is the tree's declared code roots, the same declaration file-cap judges. Reads only.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--all` (flag) — List every unit, not only facade units and units whose verdict is not plain live.

### `gameright prove file-cap`

Cap files per configured file type: size cap and duplicate basenames for the types design/routes.yaml declares (defaults: python and gdscript at 10000 bytes; the dupe rule counts per type in its declared scope — package for python, roots for gdscript — or off, with a dupe_allow list). The verdict ratchets against a size baseline (design/file-cap-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved; the baseline records duplicate basenames with their paths too, and a recorded dupe stands at exactly its recorded paths.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--type` (option, str) — Check only this configured file type (e.g. python).
- `--limit` (option, int) — Override the cap in bytes for the --type type (requires --type).
- `--baseline` (option, str) — Size baseline the verdict ratchets against (default design/file-cap-baseline.json when it stands; an empty value disables the ratchet).
- `--save-baseline` (option, str) — Write the current over-cap files as a size baseline JSON here (the whole standing debt; takes no --type/--limit slice).
- `--landing-with` (option, str) — With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict.
- `--allow-raise` (option, str) — With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue.
- `--raise-issue` (option, str) — With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry.
- `--baseline-base` (option, str) — Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run.
- `--change-base` (option, str) — Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --type/--limit slice.

### `gameright prove floor-check`

Judge a tree's declared language-version floors (issue #843): each pyproject's requires-python floor judges its subtree's Python (parsed on the floor's grammar, scanned for the catalogued stdlib names and kwargs added after the floor), project.godot feature floors are reported, and the workflow files' Python and Godot version pins are judged against the lowest declared floor of their language. Violations are named per surface (python / ci / godot); a tree declaring no floor stands INFO, never a vacuous pass. Reads only.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).

### `gameright prove format`

Format check (gdtoolkit): every .gd in the tree against gdformat's --check reading, findings reported under the output contract — read-only, nothing is reformatted, and there is no fixing form. gdformat is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--limit` (option, int, default 24) — Max finding rows printed; the counts always cover all (default 24).
- `--timeout` (option, int, default 120) — Seconds allowed for the gdformat run (default 120).

### `gameright prove gd-load`

Load scripts inside the real Godot project (autoloads present): a parse or compile error fails.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--files` (option, str) — Comma/space list of .gd paths to load (default: changed + untracked vs --base).
- `--all` (flag) — Load every live .gd in the project (addons/ excluded).
- `--base` (option, str) — Git ref for the default changed set (default: HEAD).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `gameright prove import`

Headless editor import of a Godot project, then a static load of every live script.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--no-static` (flag) — Skip the static load of every live script after the import.
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `gameright prove load-audit`

Audit one Build session's reads before its first ask, from its chat_history.jsonl (restored from the demo's check load-audit): the reads by kind, which of them the session never named again, and where the slice start and route listing ran. An advisory report that ends INFO; a missing log says so and audits nothing. Reads only.

Arguments:

- `--session` (option, str) — Session folder holding chat_history.jsonl.
- `--file` (option, str) — A chat_history.jsonl, named directly.

### `gameright prove load-graph`

Check design/routes.yaml against the design docs: routed docs exist, design docs are routed, and the declared routes buckets (conflicts_with, boot_max, fetch_ban, boot_budgets) hold; the design/protocol indexes against the filesystem: index rows resolve, docs carry rows; and no doc declared with the index vocabulary's not-started word carries a filled-in Decided record.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).

### `gameright prove mcp-parity`

Check MCP parity over the status, signal and watch roots (issue #1191): the server's tools/list against the registry, every scope op classified in the server's ACCESS table, the dispatch refusal set exact, and every scope op exercised through an in-process read-only server. Checks this install's own registry, so it takes no --root.

Arguments: none.

### `gameright prove message-scan`

Scan commit messages in a git range for armed strings (issue #839): the built-in classes refuse the CI-skip directive in its bracketed and trailer forms, and a tree's own classes stand in design/message-scan.toml — a needle may be a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. The verdict is named per commit, a hit names its class only (never the string), and a carrying subject is quoted redacted. Default range: HEAD, the head commit alone — the pre-PR gate shape; a PR range (origin/main...HEAD) judges the whole change, and the same command judges a landing range.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--range` (option, str) — Git log revwalk spec whose commit messages are judged, used verbatim (e.g. origin/main...HEAD for a PR range); default: the head commit alone, the pre-PR gate shape.
- `--config` (option, str) — Armed-class config (default: design/message-scan.toml when it stands; a named config that cannot be read judges nothing).

### `gameright prove prove`

Diff-driven verification: pick the checks a change set needs, run them, one verdict. Selection, the docs-size limit and the failure classes (drift / claim / stale) come from the tree's design/prove_rules.yaml when it carries one; without one, the built-in default ruleset selects as it always has. The tree's prove cases — declared in design/prove_cases.yaml and derived from the shot flows on disk — whose routes fire over the change set run after the checks, judged by their judge kinds and recorded in the verdict ledger (design/prove-ledger.jsonl), a failed case's failure classes joining the run's failed_classes; --case runs one named case alone; --job runs the work standing at one address instead of the change set's selection.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--range` (option, str) — Git range to prove (e.g. origin/main...HEAD); default: the working tree.
- `--timeout` (option, int, default 120) — Seconds allowed per selftest when selftests are selected (default 120).
- `--gates` (flag) — Also run the Godot-runtime gate gd-load over the changed scripts.
- `--baseline-base` (option, str) — Judge each selected baseline check's (docs-size / file-cap / script-cap) standing baseline against its version at this git ref, overriding any per-check baseline-base the tree's prove ruleset declares (issue #828).
- `--change-base` (option, str) — Judge each selected baseline check (docs-size / file-cap / script-cap) as a change against the baseline at this git ref (issue #873), overriding any per-check change-base the tree's prove ruleset declares: the working baseline files are read only as claims, new and grown debt against the ref's baselines fails, and stale is reported, never taxed, because it banks at landing.
- `--case` (option, str) — Run only this one prove case by name — declared in design/prove_cases.yaml, or derived from the shot flows on disk (shot-<flow>) — whatever the change set selects: one case, one verdict, recorded in the ledger.
- `--job` (option, str) — Run the prove work standing at this address (issue #1227): a door.job from the tree's design/routes.yaml — the checks and cases whose verdicts carry the address — or a bare door for every address under it. No change set is read; an address the routes do not carry is refused, and gd-load still needs --gates. Names a different run than --case; the two together are refused.

### `gameright prove re-gate`

The delta-scoped re-gate (issue #1480): prove the delta since the ref the seat last gated at — --since, or the tree's re-gate marker (a git-directory state file a green re-gate writes, carrying the last-gated head and the main point it was gated against). The delta separates into the branch's own advance, main's advance and their intersection (issue #1544): a main-side-only delta that touches nothing the branch changed and no shared surface (the changelog fragments, the growth ledgers) carries the marker's verdict with no run at all, the marker advancing to the new head and main point; any other delta is judged by the umbrella over the branch-side span <main>...HEAD — the span the PR-range check reads — with its selection scoped to the branch's own advance plus the intersection, so base-side material is never judged as the branch's change. A span that cannot be separated falls back to the union range <since>...HEAD, named as the fallback. The verdict is the umbrella's own selection, unweakened; the run reports the separation's counts, and the marker advances to HEAD only on green. No --since and no marker refuses in plain words.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--since` (option, str) — The ref the seat last gated at (a commit, a branch, a tag). Without it, the tree's re-gate marker supplies the point.
- `--main` (option, str) — The main-side ref the span's other count is read against (default: origin/main). The verdict does not rest on it.
- `--timeout` (option, int, default 120) — Seconds allowed per selftest when selftests are selected (default 120).
- `--gates` (flag) — Also run the Godot-runtime gate gd-load over the changed scripts.

### `gameright prove release`

Release-mode proof (restored from the demo's gate release): on a scratch copy of the tree, optionally export the configured release preset, launch Godot with the configured drive script and extra arguments, and pass only when the run exits 0, prints the expected marker and shows no script error. The caller's tree is never edited. Without Godot or config it fails plainly.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--config` (option, str) — JSON config: preset, drive, args, marker, timeout.
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, PATH, or the pinned install).

### `gameright prove script-cap`

Check a Godot tree's scripts: duplicate .gd basenames, strays outside the code roots (design/routes.yaml code_roots; default scripts/ + tools/data/), and the size cap. The oversize and duplicate verdicts ratchet against a cap baseline (design/script-cap-baseline.json when it stands): recorded debt stands at exactly its recorded shape, new or grown debt fails, and a shrunk or resolved entry fails until the baseline is re-saved; strays are never baselined.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--limit` (option, int, default 10000) — Size cap in bytes; a script at or over it fails (default 10000).
- `--baseline` (option, str) — Cap baseline the verdict ratchets against (default design/script-cap-baseline.json when it stands; an empty value disables the ratchet).
- `--save-baseline` (option, str) — Write the current oversize scripts and duplicate basenames as a cap baseline JSON here (the whole standing debt; takes no --limit override).
- `--landing-with` (option, str) — With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict.
- `--allow-raise` (option, str) — With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue.
- `--raise-issue` (option, str) — With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry.
- `--baseline-base` (option, str) — Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run.
- `--change-base` (option, str) — Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice.

### `gameright prove selftests`

Run a target repo's own selftests: its unittest suite and its --selftest scripts.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--timeout` (option, int, default 120) — Seconds allowed per selftest (default 120).

### `gameright prove smoke`

Run a Godot project's smoke phases: one surface, --mode headless (bot/CI) or display (PC).

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--phases` (option, str) — Phase numbers, comma list e.g. 1,2,6 (default: the routes.yaml smokes default).
- `--door` (option, str) — Select phases from this routes.yaml door's smokes mapping.
- `--job` (option, str) — Select phases from this routes.yaml door.job's smokes mapping.
- `--mode` (option, str, default headless) — headless: no display (bot/CI). display: real renderer (PC; xvfb-run when no display is live).
- `--timeout` (option, int, default 120) — Seconds allowed per phase (default 120).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `gameright prove style`

Style lint (gdtoolkit): gdlint's findings over every .gd in the tree, each row carrying the file, line, rule and the program's words — read-only. gdlint is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--limit` (option, int, default 24) — Max finding rows printed; the counts always cover all (default 24).
- `--timeout` (option, int, default 120) — Seconds allowed for the gdlint run (default 120).

### `gameright prove triage`

Speciate a red prove umbrella (issue #728): run the umbrella the way the failure arrived, read each failing check's own lines, and name every failure's species over the closed four — real defect (the check names something the change set itself broke; a failed case likewise), baseline banking (a size check's ratchet moved: stale entries bank on a plain re-save through the owning check's --save-baseline, new and grown debt is unbaselined and banks only as a deliberate raise with --allow-raise/--raise-issue recorded), a stale generated surface (regenerate with the owning command, never hand-edit), or registry divergence (the tree's generated catalog states commands this build's registry does not carry, so this build lags the tree's registry and its verdict cannot judge the change set — the tree build's verdict judges). A failure no tell names is reported indeterminate with its lines carried and no remedy invented. Triage performs no remedy: it names the species and the remedy each prescribes, and the close-out is a whole-umbrella re-run.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--range` (option, str) — Git range to prove (e.g. origin/main...HEAD); default: the working tree.
- `--timeout` (option, int, default 120) — Seconds allowed per selftest when selftests are selected (default 120).
- `--gates` (flag) — Also run the Godot-runtime gate gd-load over the changed scripts.

### `gameright prove unused`

Dead-code sweep (godot-qa kit): unreachable files, funcs and vars by reference graph from the project's real roots (report only; nothing is deleted).

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--limit` (option, int, default 24) — Max finding rows printed; the counts always cover all (default 24).
- `--paths` (option, str, repeatable) — Chunk globs (repeat, or comma separated): print only the rows inside the chunk, GDScript and Python, and save the chunk view to _logs/unused-funcs/unused-chunk.json.
- `--baseline` (option, str) — With --paths: diff the chunk's counts and rows against a chunk view saved earlier (an unused-chunk.json).
- `--plan-out` (option, str) — With --paths and --chunk N: write or replace the chunk's marked plan block in this file.
- `--chunk` (option, str) — Chunk number or label for the plan block markers.

### `gameright prove warnscan`

Warning sweep: run a Godot project headless, parse warnings/errors into findings, diff against a baseline. The sweep's areas (import, boot) are selectable with --areas, listable with --list, repeatable with --repeat, and the findings write out as a document with --out-md.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--baseline` (option, str) — Baseline JSON to diff against, per area: any NEW finding fails; FIXED findings are reported, never fail.
- `--save-baseline` (option, str) — Write the current findings as a baseline JSON here. A scan that did not run every area keeps an existing baseline's rows for the areas it did not cover; it never erases them.
- `--areas` (option, str) — Run only these areas, comma/space list (the scan's areas are import and boot; default: every area). Areas not run are not judged against a baseline.
- `--list` (flag) — List the scan's areas and what each one runs, then stop — nothing is run and no Godot binary is needed.
- `--repeat` (option, int, default 1) — Run the sweep this many times and merge the findings (the flakiness pass; default 1). A finding seen in some sweeps only is reported intermittent; the merged set is what a baseline diff judges.
- `--out-md` (option, str) — Also write the findings as a Markdown document at this path.
- `--timeout` (option, int, default 120) — Seconds allowed per Godot run (default 120).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `gameright prove word-ban`

Census a tree's hand text against the banned word classes it declares (issue #1900): the classes stand in design/word-ban.toml — a name plus needles, each a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. An occurrence in judged text fails; ground a class reports (a standing card's terrain) is censused and printed without failing; the config's excluded terrains (banked records, shipped history, benchmark records, generated surfaces) are never read. A hit names its class and file only, never the string. A tree declaring no classes stands INFO, never a vacuous pass. Reads only.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--config` (option, str) — Banned-class config (default: design/word-ban.toml when it stands; a named config that cannot be read judges nothing).

## lint — Code hygiene writers: split, move, requal, blanks — they rewrite GDScript.

### `gameright lint about`

Describe the lint phase group and list its commands.

Arguments: none.

### `gameright lint blanks`

Collapse consecutive blank lines to one (BOM and line endings kept; strings and fences are content).

Arguments:

- `--root` (option, str) — Tree to work in (default: the target file's project, found by walking up to project.godot).
- `--path` (option, str, repeatable) — File or folder to normalize (repeatable; default: the whole tree).
- `--ext` (option, str, default md,py,gd) — Comma-separated suffixes to include (default md,py,gd).
- `--dry-run` (flag) — Report what would change; write nothing.

### `gameright lint hostify`

Advisory hostify / := scan over live .gd under the tree's code roots (restored from the demo's lint hostify): lists SHADOW_HOST, INFER_LOAD, INFER_FAC, INFER_GET, MOTION_UNQUALIFIED, CORRUPT_NAME and HOST_TRAILING_COMMA hits. Ends INFO whatever it finds; a tree with no live .gd says so. Reads only.

Arguments:

- `--root` (option, str) — Tree to work in (default: the target file's project, found by walking up to project.godot).

### `gameright lint move`

Move or rename a facade cluster (git mv) and rewrite every reference to it.

Arguments:

- `--root` (option, str) — Tree to work in (default: the target file's project, found by walking up to project.godot).
- `--stem` (option, str) — Facade stem to move (with --from-dir / --to-dir).
- `--from-dir` (option, str) — Folder the cluster lives in now.
- `--to-dir` (option, str) — Folder to move the cluster (or --files) to.
- `--files` (option, str, repeatable) — One file to move (repeat per file); with --to-dir.
- `--plan` (option, str) — JSON plan file: {to_dir: [facade/helper .gd paths]} for a batch (one rewrite pass).
- `--map` (option, str) — JSON map file: {old_file: new_file} exact moves/renames; .uid sidecars follow.
- `--list-cluster` (option, str) — Print the facade + cluster-folder helpers for this facade path and exit.
- `--wrapper` (flag) — Leave a one-line wrapper script at each old .gd path.
- `--no-git` (flag) — Use plain renames instead of git mv.
- `--dry-run` (flag) — Run the full checks (including the residual scan) and report; move nothing.

### `gameright lint pysplit`

Outline a Python file's top-level units, split it mechanically from a plan, or list stale references to a split path.

Arguments:

- `--outline` (option, str) — Python file to outline: kind, key, lines, bytes and same-file uses per top-level unit.
- `--plan` (option, str) — JSON split plan to apply (source: x.py -> x/ package; test: flat numbered files + kit).
- `--refs` (option, str) — Old path of a split file: list tracked files still naming it.
- `--root` (option, str) — Repo root (default: the git toplevel of the target).
- `--cap` (option, int) — Size cap in bytes a piece must stay under (default 10000).
- `--dry-run` (flag) — With --plan: render and check every piece, write nothing.
- `--force` (flag) — With --plan: overwrite existing target files.

### `gameright lint requal`

Qualify names that moved to helper modules: bare uses become Mod.name.

Arguments:

- `file` (positional, str) — The .gd file to rewrite, relative to the root.
- `--root` (option, str) — Tree to work in (default: the target file's project, found by walking up to project.godot).
- `--sym` (option, str, repeatable) — NAME=Mod or NAME()=Mod (calls only): qualify NAME as Mod.NAME (repeatable; skips the auto lookup).
- `--check` (flag) — Report unqualified moved names and callers of removed names; edit nothing.
- `--all` (flag) — Also rewrite matches inside comments and strings (default: list them, left as is).
- `--dry-run` (flag) — Report what would change; write nothing.

### `gameright lint split`

Split a GDScript into a facade plus cluster-folder helpers (a plan names what moves).

Arguments:

- `file` (positional, str) — The .gd file to split, relative to the root.
- `--root` (option, str) — Tree to work in (default: the target file's project, found by walking up to project.godot).
- `--plan` (option, str) — JSON plan file: {"<facade stem>_<rest>": [func/const/var names to move]}. Without it, the file's items are listed.
- `--list` (flag) — List the file's items with sizes, calls and outside callers; write nothing.
- `--in-folder` (flag) — The file is a helper in a facade-less cluster folder: new helpers go beside it.
- `--dry-run` (flag) — Run the full checks and report what would be written; write nothing.

## shot — Produce evidence: screenshots, flow captures, bake checks.

### `gameright shot about`

Describe the shot phase group and list its commands.

Arguments: none.

### `gameright shot bake`

Run declared bake steps (generalized from the demo's bake camp/ground/frames/soles): a JSON config declares each step's name, command or script, arguments, inputs and outputs. Lists steps, or runs one step, a group or all; fails when a declared output was not produced or a file outside the declared outputs changed.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `step` (positional, str) — The step to run.
- `--config` (option, str) — JSON config declaring the bake steps.
- `--step-group` (option, str) — Run every step in this group, in declared order.
- `--all` (flag) — Run every declared step, in declared order.
- `--list` (flag) — List the declared steps and run nothing.

### `gameright shot bake-check`

Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch); the pairs are the tree's declaration in tools/data/bakes.json.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).

### `gameright shot campaign`

Run a capture campaign over many builds: per build a shot movie capture, a probe verification, and a checkpoint in a progress record; resumable, with verified builds skipped on the record.

Arguments:

- `file` (positional, str) — Campaign JSON file: the build list, each build's capture recipe (in shot movie's vocabulary) and verify expectations.
- `--state` (option, str) — Progress record path (default: <campaign>.progress.json beside the campaign file).
- `--only` (option, str) — Comma-separated build ids to run (default: every build in the campaign).
- `--force` (flag) — Re-capture builds the record already marks verified.
- `--godot` (option, str) — Godot binary for every build (overrides each recipe's own godot).
- `--dry-run` (flag) — Print the queue with each build's recorded status; capture and write nothing.

### `gameright shot capture`

Capture a posed-camera postcard of one scene through the game's shot protocol.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--scene` (option, str) — Scene to shoot: a name the tree declares in tools/data/scenes.json (default: the first declared scene; on a tree that declares none, any name, default dungeon). The name reaches the game's driver verbatim, unless the declaration gives the scene a flag.
- `--seed` (option, int, default 42) — Dungeon seed (default 42).
- `--floor` (option, int, default 1) — Dungeon floor (default 1).
- `--zoom` (option, str) — Camera zoom (default 1.0).
- `--px` (option, str) — Player world X (default: spawn).
- `--pz` (option, str) — Player world Z (default: spawn).
- `--scale` (option, int, default 100) — PNG scale percent (default 100).
- `--width` (option, int, default 0) — Window width px (0 keeps the project size).
- `--height` (option, int, default 0) — Window height px (0 keeps the project size).
- `--settle-ms` (option, int, default 1000) — Milliseconds to settle before the capture (default 1000).
- `--hud` (option, int, default -1) — 1 = HUD on, 0 = off, -1 = the game's default.
- `--show` (option, int, default 0) — 1 = present the game in its window while shooting, 0 = hidden (default). A host that mounts the game in an uncontained viewport needs 1 for movie recording: Godot's movie maker records the root viewport, so a hidden game records black.
- `--fixed-fps` (option, int, default 0) — Fixed engine frame delta, e.g. 60 (0 = real time).
- `--aim-line` (flag) — Draw the player's aim line (default off in shots).
- `--no-pixels` (flag) — Headless run: steps and asserts only, no PNGs.
- `--steps` (option, str) — Shot flow JSON to run instead of a single postcard.
- `--frames-dir` (option, str) — With --steps: where numbered frames go (default: the PNG's folder).
- `--out` (option, str) — PNG path (default: <log-dir>/<scene>-s<seed>-f<floor>.png).
- `--timeout` (option, int, default 180) — Godot timeout in seconds (default 180).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `gameright shot crop`

Crop one region of a PNG and enlarge it (nearest-neighbour).

Arguments:

- `png` (positional, str) — PNG to crop.
- `--box` (option, str, required) — Region to crop: X,Y,W,H in pixels.
- `--zoom` (option, int, default 2) — Whole-number enlargement (default 2, max 16).
- `--out` (option, str) — Output PNG (default: <name>.crop.png beside the source).

### `gameright shot curve`

Playtest curve (restored from the demo's perf curve): reads run records from a SQLite playtest db and prints the floor/cycle, weapon/skill, weapon/floor and combat-affix slices plus the level-gap histogram. Table, column, stat and weapon names come from a JSON config; the db path from the config or --db. Reads only.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--config` (option, str) — JSON config naming the db, table, body column, field names, death values, weapon skills and combat stats.
- `--db` (option, str) — SQLite playtest db; overrides the config's db.

### `gameright shot diff`

Before/after pixel diff of two PNGs, or two folders paired by file name.

Arguments:

- `before` (positional, str) — Before PNG, or a folder of PNGs.
- `after` (positional, str) — After PNG, or a folder of PNGs.
- `--tol` (option, int, default 0) — Per-channel delta that still counts as unchanged (default 0).
- `--max-ratio` (option, str) — Fail when a frame changes more than this fraction of pixels (e.g. 0.02).
- `--mask` (option, str) — Ignore rectangles in 1920x1080 reference pixels: X,Y,W,H separated by ';'.
- `--out` (option, str) — Folder for diff PNGs (dimmed before, changed pixels red); none are written without it.

### `gameright shot flow`

Run one scripted shot flow: scripted input, shots, and asserts in one Godot boot.

Arguments:

- `flow` (positional, str) — Flow name under tools/data/shot-flows/, or a flow JSON path.
- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--no-pixels` (flag) — Headless run: asserts only, no PNGs.
- `--timeout` (option, int, default 300) — Godot timeout in seconds (default 300).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `gameright shot flows`

Survey the shot flows in a tree: one line per flow, no pictures taken.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).

### `gameright shot fullmap`

The whole dungeon floor in one PNG: the game's sweep op tiles the floor, this stitches the tiles and scores the seams.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--seed` (option, int, default 42) — Dungeon seed (default 42).
- `--floor` (option, int, default 1) — Dungeon floor (default 1).
- `--zoom` (option, str) — Camera zoom (default 1.0).
- `--max-px` (option, int, default 8192) — Longest side of the stitched map (0 = full size; default 8192).
- `--keep-tiles` (flag) — Keep the sweep tiles folder after stitching.
- `--out` (option, str) — PNG path (default: <log-dir>/fullmap-s<seed>-f<floor>.png).
- `--timeout` (option, int, default 900) — Godot timeout in seconds (default 900).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `gameright shot gaps`

UI states with no shot flow, and flow problems, from a tree's states.json.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--strict` (flag) — Fail on uncovered states too (default: gaps are INFO).
- `--changed` (option, str) — Also list states that are new since this git ref (e.g. origin/main); an uncovered new state fails.
- `--advisory` (flag) — Report failures as INFO instead of failing.

### `gameright shot inspect`

Named image facts about one PNG: describe, blank, contrast.

Arguments:

- `png` (positional, str) — PNG to inspect.
- `--check` (option, str, default all) — Which facts to report (default all); a blank image fails.

### `gameright shot movie`

Record a catalog movie (tools/data/movies.json): scenario setup plus an input timeline, cut between its marks into an MP4.

Arguments:

- `--name` (option, str) — Movie name (omit, or pass --list, to list the catalog).
- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--list` (flag) — List the catalog's movies, scenarios, views and sets.
- `--dry-run` (flag) — Print the composed flow JSON; record nothing.
- `--game` (option, str) — Game tree to record in (default: --root).
- `--out` (option, str) — MP4 path (default: <log-dir>/<name>/<name>.mp4).
- `--keep-raw` (flag) — Keep the raw movie-maker frames.
- `--show` (option, int, default -1) — 1 = present the game in its window while recording, 0 = hidden, -1 = the movie's own show value from the catalog, else hidden (default). Present it when the game's shot host mounts the game in an uncontained viewport: Godot's movie maker records the root viewport, so a hidden game records black frames.
- `--lenient` (flag) — Cut the clip even when the run's verdict fails, if the recording reached its end mark; the result stays FAIL and reports the failures it was cut over.
- `--timeout` (option, int, default 1800) — Godot timeout in seconds (default 1800).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/movie).

### `gameright shot ocr`

Read a PNG (or one box in it) with the local Tesseract and rate the read ok/weak/fail (confidence, x-height, contrast, optional expected text).

Arguments:

- `pngs` (positional, str, one or more) — PNG file(s) to read.
- `--box` (option, str) — Read only this region: X,Y,W,H in pixels.
- `--expect` (option, str) — Expected text; the read is scored against it (word-list compare for phrases).
- `--psm` (option, int, default 6) — Tesseract page segmentation mode (default 6).
- `--min-conf` (option, str, default 70) — Fail when the mean word confidence is under this (default 70).

### `gameright shot protocol-emit`

Write the generated shot-protocol artifact (the --gameright-shot-* flags and value shapes, flow keys, SHOT: mark formats, and error needles) at a path the consumer declares.

Arguments:

- `dest` (positional, str) — Path in the consumer tree where the artifact is written.

### `gameright shot review`

A second opinion on PNGs: stage them with a job file in a scratch folder and run an external reviewer program over them; its report.md verdict is the result.

Arguments:

- `pngs` (positional, str, one or more) — PNG file(s) to review.
- `--question` (option, str, required) — The question the reviewer must answer from the pictures.
- `--rubric` (option, str) — Extra judging notes for the reviewer.
- `--reviewer` (option, str) — Reviewer command; it runs in the staged folder and must write report.md there ({dir} = the folder). Without one the review fails in plain words — no verdict is invented.
- `--zoom` (option, str, repeatable) — Also stage an enlarged crop: N:X,Y,W,H (N = 1-based image number, box in the downsized shot).
- `--out` (option, str) — Scratch folder (default: <root>/_logs/shot-review/<timestamp>).
- `--timeout` (option, int, default 900) — Reviewer timeout in seconds (default 900).
- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).

### `gameright shot show`

Stage picture sheets in one prove-view folder (one sheet per group) and open the first sheet.

Arguments:

- `items` (positional, str, one or more) — PNG paths, each optionally =description; frames under a shot-flow/<flow>/ folder group by flow.
- `--groups` (option, str, repeatable) — A named group as NAME:PATH=desc;PATH=desc (repeatable).
- `--ask` (option, str, default ask) — Folder name under _logs/prove-view/ (default ask).
- `--no-open` (flag) — Stage only; do not open the first sheet.
- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).

### `gameright shot textsize`

On-screen text sizes per screen and viewport in CSS px, from tools/data/text-size.json; --gate fails on under-floor text in gated viewports.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--flow` (option, str) — Flow names, comma-separated (default: the data file's list).
- `--viewport` (option, str) — Viewport names, comma-separated (default: gated ones with --gate, else all).
- `--gate` (flag) — Fail when a gated viewport has under-floor text or over-limit cover.
- `--min` (option, str) — Override the data file's min_css floor.
- `--out` (option, str) — Run folder (default: <root>/_logs/textsize/run).
- `--from-dir` (option, str) — Read an existing run folder instead of capturing (--from).
- `--compare` (option, str) — Older run folder: print (was X) next to each screen's min.
- `--timeout` (option, int, default 300) — Per-flow Godot timeout in seconds (default 300).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).

### `gameright shot timeline`

Capture a deterministic timeline stage (tools/data/timelines.json): a frame-driven director with no shot-protocol handler, recorded with Godot's movie maker at a fixed fps and checked against its declared frame count and size, with a per-frame sha256 manifest.

Arguments:

- `--name` (option, str) — Timeline name (omit, or pass --list, to list the catalog).
- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--list` (flag) — List the catalog's timelines.
- `--dry-run` (flag) — Print the resolved entry and the Godot command line; record nothing.
- `--frames-only` (flag) — Keep the numbered frames as the product and skip the MP4 encode (the encode's deps are not needed).
- `--verify` (flag) — Run the stage a second time and fail unless every frame is byte-identical to the first run (sha256 per frame) — the determinism proof.
- `--out` (option, str) — MP4 path (default: <log-dir>/<name>/<name>.mp4).
- `--timeout` (option, int, default 900) — Godot timeout in seconds (default 900).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/timeline).

### `gameright shot tutorial`

How-to-Play screenshots from tools/data/tutorial_shots.json: check the manifest, or --run to capture and stage every topic's frame.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: the project tree the working directory is in).
- `--run` (flag) — Capture each topic's flow and stage the frames (default: check the manifest only).
- `--out` (option, str) — Staging folder (default: <root>/_out/tutorial; never under assets/).
- `--timeout` (option, int, default 600) — Per-flow Godot timeout in seconds (default 600).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `gameright shot zoom`

Enlarge regions of a shot, from its full-size original in full/ when one is kept; several regions become one labeled montage.

Arguments:

- `src` (positional, str) — PNG to zoom (the downsized shot).
- `--box` (option, str, repeatable) — Region X,Y,W,H (repeatable).
- `--center` (option, str, repeatable) — Region centre X,Y (repeatable); --size gives its size.
- `--size` (option, str, default 64,64) — Centre region size W,H (default 64,64).
- `--rect-norm` (option, str, repeatable) — Region as normalized corners X0,Y0,X1,Y1 (repeatable).
- `--space` (option, str, default down) — Which pixel space regions are in (default down = the viewed PNG).
- `--scale` (option, int, default 4) — Whole-number enlargement (default 4).
- `--grid` (flag) — Draw a 1px grid line on every original pixel (needs --scale >= 4).
- `--out` (option, str) — Output PNG (default: <name>-zoom.png beside the source).

## media — Media utilities: ffmpeg clip edits, placeholder SFX.

### `gameright media about`

Describe the media phase group and list its commands.

Arguments: none.

### `gameright media animatic`

Assemble an animatic from still panels: per-panel holds under slow push-ins, hard cuts, a white gutter-flash at page turns, and a sound-design cue layout (no score) — panels manifest + dwell map in, MP4 + timeline manifest out.

Arguments:

- `manifest` (positional, str) — Panels manifest JSON: {panel_id: image} (the FINAL-MANIFEST shape) or a list of image paths / {id, file} objects.
- `dwells` (positional, str) — Dwell map JSON: {panel_id: seconds} each panel is held.
- `--pages` (option, str, default ) — Pages JSON: {panel_id: page} — a white gutter-flash lands where the page changes (default: no page turns).
- `--cues` (option, str, default ) — Sound-design cue sheet JSON: [{file, panel|at, offset, gain, fade_in, fade_out}] (default: a silent track).
- `--out` (option, str) — Output MP4 (default: <root>/_logs/animatic/animatic.mp4).
- `--timeline` (option, str, default ) — Timeline manifest JSON (default: beside --out, named <out stem>.timeline.json).
- `--size` (option, str, default 1280x720) — Output size: x, x-square, x-portrait or WxH.
- `--fps` (option, int, default 30) — Frames per second.
- `--zoom` (option, float, default 1.07) — Push-in end zoom (1.0 holds each panel still).
- `--flash` (option, float, default 0.13) — Page-turn flash seconds (0 turns flashes off).
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media audiocheck`

Verify a delivered file's audio against its source: template offset in ms, the attack peak's frame, RMS continuity, the closing fade — verdicts in plain words.

Arguments:

- `file` (positional, str) — The delivered file.
- `source` (positional, str) — The source audio.
- `--window` (option, str, default ) — Template window in the source, START,END seconds.
- `--expect` (option, float) — Expected template start in the delivered file (default: window's start).
- `--search` (option, float, default 0.3) — Search half-width in seconds.
- `--tolerance` (option, float, default 10.0) — Offset tolerance, milliseconds.
- `--min-ncc` (option, float, default 0.8) — Correlation floor for a match to count.
- `--peak` (option, str, default ) — Window START,END whose loudest sample is the attack.
- `--frame` (option, int) — Frame the --peak attack must land in, at --fps.
- `--fps` (option, float, default 30.0) — Frames per second for --frame.
- `--fade` (option, float) — Second the closing fade starts; its RMS must fall.
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media book`

Compose a panel book: panels paginated into comic pages (borders, gutters, page numbers) plus a PDF, text cards materialised, and the shared data model (manifest / pages / dwells) written back out in the shapes media animatic consumes.

Arguments:

- `manifest` (positional, str) — Panels manifest JSON: {panel_id: image} or a list of paths / {id, file} / {id, card} objects.
- `pages` (positional, str) — Pages map JSON: {panel_id: page}.
- `--dwells` (option, str, default ) — Dwell map JSON: {panel_id: seconds} — validated for full coverage and written into the data model (default: not carried).
- `--out-dir` (option, str) — Folder for the pages, PDF and data model (default: <root>/_logs/book).
- `--pdf` (option, str) — PDF path (default: <out-dir>/book.pdf).
- `--no-pdf` (flag) — Write the pages and data model only, no PDF.
- `--page-width` (option, int, default 1280) — Page width in px.
- `--margin` (option, int, default 32) — Page margin in px.
- `--gutter` (option, int, default 18) — Gap between stacked panels in px.
- `--font` (option, str, default ) — Bold Font file (default: the first Liberation/DejaVu/Noto font found).
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).

### `gameright media capture-review-media`

Capture a build's pages for visual review: every HTML page under the build tree, photographed full-page at both widths (wide 1440x900, narrow 390x844) in a headless browser over a local serving, filed as one stamped set per build head — the standing capture a review step invokes instead of staffing screenshots by hand.

Arguments:

- `--build` (option, str, required) — The build head (or state name) the captures are of: it names the set's folder under --out and is stamped on every capture and the set's manifest. When the build tree is a git checkout, a head given as a sha must match the tree's HEAD — captures never carry a stamp the tree does not bear.
- `--widths` (option, str, default both) — The widths to capture at: both (1440x900 and 390x844, the house's witness widths), wide only, or narrow only (default: both).
- `--out` (option, str) — The review folder the per-head sets land in (default: <root>/_logs/capture-review-media).
- `--wait` (option, int, default 1000) — Milliseconds to let each page settle after its load before its capture (default: 1000).
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media clip`

ffmpeg clip edits: info, trim, crossfade join, caption, side-by-side, X/GIF export, crop, zoom, fit, wipe, pip, mark, plus the compose layer (ba, punch, callout, montage, spec).

Arguments:

- `op` (positional, str) — What to do.
- `inputs` (positional, str, one or more) — Input clip(s): one for most ops, two for sbs/wipe/pip/ba, two or more for join/montage; spec takes the JSON edit list.
- `--root` (option, str) — Tree the default output folder and tools/data/movies.json live in (default: the project tree the working directory is in).
- `--out` (option, str) — Output path (default: <root>/_logs/clip/<op>.mp4).
- `--start` (option, float) — trim/caption/zoom start seconds (default: 0; punch: 0.5).
- `--end` (option, float, default 0.0) — trim / caption / zoom end seconds (0 = to the end).
- `--fade` (option, float, default 0.5) — join: crossfade seconds.
- `--text` (option, str, default ) — caption text.
- `--pos` (option, str, default bottom) — caption position.
- `--cue` (option, str, repeatable) — caption: timed cue START,END,TEXT (repeatable; END 0 = to the end).
- `--labels` (option, str) — sbs/wipe/ba: the two labels, comma separated (default: Before,After); montage: chip titles.
- `--font` (option, str, default ) — caption font file (default: fontconfig sans).
- `--kind` (option, str, default x) — export target (portrait: 720x1280 box fit, blurred fill unless --fill is set).
- `--width` (option, int, default 0) — export width (x: max 1280; gif: default 640).
- `--box` (option, str, repeatable) — crop/zoom/mark: X,Y,W,H in px or fractions, or a region name from tools/data/movies.json (repeatable for mark).
- `--to` (option, str, default ) — zoom: end box (eases from --box to --to).
- `--movie` (option, str, default ) — Movie in tools/data/movies.json whose regions --box names.
- `--size` (option, str, default ) — crop/zoom/fit/export: x, x-square, x-portrait or WxH.
- `--fill` (option, str, default pad) — fit/export/montage: pad, crop, or blurred fill, or a portrait subject-tracking fill (track/focus crop to the callout regions, box needs --box).
- `--transition` (option, str, default fade) — join: xfade transition.
- `--stack` (option, str, default h) — sbs: h side by side, v before over after.
- `--hold` (option, float) — wipe: seconds on before before the sweep (default: 0.6; punch: 1.2).
- `--sweep` (option, float) — wipe: seconds per sweep (default: 1.6; punch: 0.4).
- `--once` (flag) — wipe: sweep once (no sweep back).
- `--corner` (option, str, default tr) — pip corner.
- `--scale` (option, float, default 0.33) — pip inset width share.
- `--color` (option, str, default #ffd23f) — mark/callout colour.
- `--no-arrows` (flag) — mark: boxes only, no arrows.
- `--shape` (option, str, default box) — callout outline shape.
- `--leader` (flag) — callout: chip offset with a leader line.
- `--layout` (option, str, default auto) — ba layout (auto: zoom + wipe for a small change, side by side for a big one).
- `--style` (option, str, default plain) — wipe/ba: promo = chip labels, eased grip divider, one sweep.
- `--subs` (option, str, default ) — wipe/ba --style promo: chip sublines, comma separated (e.g. Week 8,Week 9).
- `--end-card` (option, str, default ) — wipe/ba --style promo and montage: end card TITLE|SUBLINE.

### `gameright media composite`

Compose a panel: locked master plate + keyed layers at their record sizes, silhouette shadows, a shade-transfer polish — then verify the frame against its build record (subjects at record sizes, plate unchanged outside them). --verify re-checks a finished frame; writes nothing.

Arguments:

- `spec` (positional, str) — The composition spec JSON to build — or, with --verify, the build record (<stem>.composite.json) to measure against.
- `--verify` (option, str, default ) — A finished frame to re-check against the record.
- `--out` (option, str) — Output stem for the build (default: <root>/_logs/composite/<spec stem>).
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media frames`

Sample stills from a clip (head/mid/tail by default; or 25%, 12.5s, f40) — one PNG and one manifest line per position.

Arguments:

- `clip` (positional, str) — The clip.
- `--at` (option, str, repeatable) — Position: head, mid, tail, 25%, 12.5s or f40; repeatable.
- `--out` (option, str) — Folder for the PNGs (default: <root>/_logs/frames).
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media freezescan`

Per-clip freeze statistics (runs, frozen total, worst run) from ffmpeg's freezedetect — the first-pass motion check, with optional verdict limits.

Arguments:

- `clips` (positional, str, one or more) — The clip(s) to scan.
- `--noise` (option, float, default -55.0) — freezedetect noise threshold, dB (frames quieter than this count as frozen).
- `--min-dur` (option, float, default 0.4) — Shortest still stretch that counts as a freeze run, seconds.
- `--max-worst` (option, float) — Fail any clip whose worst freeze run exceeds this many seconds.
- `--max-total` (option, float) — Fail any clip whose frozen total exceeds this many seconds.
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media joincheck`

Verify a joined file against its source segments: sequential frame counts, boundary frames classified against both sides, and the exit frame held to its max-diff contract.

Arguments:

- `joined` (positional, str) — The joined file.
- `segments` (positional, str, one or more) — The source segments, in assembly order (two or more).
- `--tol` (option, float, default 3.0) — Boundary tolerance: the mean per-channel difference a frame may sit from its own side and still be that side's frame.
- `--exit-tol` (option, int, default 0) — Exit contract: the largest channel difference allowed between the joined file's last frame and the last segment's.
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media letter`

Letter a panel book's panels from a lettering map: speech balloons with tails, double-border radio boxes, caption boxes and sfx, word-wrapped and auto-fit — lettered panels plus the manifest naming them out.

Arguments:

- `manifest` (positional, str) — Panels manifest JSON: {panel_id: image} or a list of paths / {id, file} / {id, card} objects.
- `lettering` (positional, str) — Lettering map JSON: {panel_id: [{text, kind, pos, size, maxw, tail, fit}]}.
- `--out-dir` (option, str) — Folder for the lettered panels (default: <root>/_logs/letter).
- `--manifest-out` (option, str) — Where the lettered panels manifest lands (default: <out-dir>/manifest.json).
- `--font` (option, str, default ) — Bold Font file (default: the first Liberation/DejaVu/Noto font found).
- `--font-italic` (option, str, default ) — Italic font file for radio boxes (default: the bold font's italic sibling, else the bold font).
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).

### `gameright media seqextract`

Extract named frames by sequential decode — the extractor that stays honest on joined files whose stream parameters change mid-stream, where ffmpeg's frame-counting filters restart their count.

Arguments:

- `clip` (positional, str) — The clip.
- `--at` (option, str, repeatable) — Frame index: f40 or 40 (0-based, by the sequential count); repeatable. At least one is required.
- `--out` (option, str) — Folder for the PNGs (default: <root>/_logs/seqextract).
- `--root` (option, str) — Tree to look in (default: the working directory's project tree).

### `gameright media sfx`

Placeholder SFX wavs from a cue spec (sine/noise/mix/cat synth graphs).

Arguments:

- `--root` (option, str) — Tree to look in (default: the working directory's project tree).
- `--spec` (option, str, default tools/data/sfx-cues.json) — Cue spec, relative to --root.
- `--only` (option, str) — Cue names to include, comma or space separated (default: all cues).
- `--prefix` (option, str, default ) — Only cues whose name starts with this, e.g. p2_.
- `--out-dir` (option, str, default assets/audio) — Where wavs are written, relative to --root.
- `--list` (flag) — List the selected cue names and exit.
- `--check` (flag) — Render to memory and compare with the written wavs; write nothing.
- `--dry-run` (flag) — Report what would be written; write nothing.

## img — Image operations on the imglib package: chroma keying, matte checks, image diffs.

### `gameright img about`

Describe the img phase group and list its commands.

Arguments: none.

### `gameright img compare`

Pixel diff of two images with the imglib metrics (score, changed share, regions).

Arguments:

- `before` (positional, str) — Before image.
- `after` (positional, str) — After image.
- `--tol` (option, int, default 0) — Per-channel delta that still counts as unchanged (default 0).
- `--max-ratio` (option, float) — Fail when the changed share of pixels exceeds this fraction (e.g. 0.02).
- `--heatmap` (option, str) — Also write a heatmap PNG of the differences here.

### `gameright img info`

Describe one image: size, alpha, content box, palette (imglib look.describe).

Arguments:

- `png` (positional, str) — Image to describe.
- `--colors` (option, int, default 6) — Palette colours to list (default 6).

### `gameright img key`

Key one chroma plate to alpha with the imglib staged keyer (matte.key).

Arguments:

- `src` (positional, str) — Plate picture to key (PNG/JPG).
- `--out` (option, str) — Output PNG (default: <src-stem>.keyed.png beside the source).
- `--band` (option, int) — Edge-band width in px (default: the keyer's size-based pick).

### `gameright img keytest`

Golden-set keying regression against truth mattes (restored from the demo's media keytest): each truth is composited over a hard synthetic plate and keyed again, and the demo's metrics are judged against the expected-values file. --golden names the golden folder and --expect the expected-values file; --only picks names; --make-truth rewrites the truths. A missing golden folder or expectations file says so and checks nothing.

Arguments:

- `--golden` (option, str) — Golden folder holding truth/, sources/ and keytest_expect.json (default: the set shipped beside the img tests).
- `--expect` (option, str) — Expected-values file (default: keytest_expect.json in the golden folder).
- `--only` (option, str) — Comma-separated golden names.
- `--make-truth` (flag) — Rewrite the truth mattes from the current key of the source plates.

### `gameright img matte`

Inspect a keyed picture: alpha facts plus the plate-bleed halo check; bleed fails.

Arguments:

- `png` (positional, str) — Keyed PNG to inspect.

### `gameright img remap`

Repaint a generated chroma plate to exact #FF00FF (the demo's plate-remap).

Arguments:

- `src` (positional, str) — Plate picture to remap (PNG/JPG).
- `--out` (option, str) — Output PNG (default: <src-stem>.remap.png beside the source).
- `--wand` (option, float, default 48.0) — Extra RGB distance to the nearest plate colour that still counts as plate (default 48).
- `--tol` (option, float) — Lab distance to the nearest plate colour that counts as plate (default: the library's).
- `--edge` (option, int, default 4) — Inward radius in px to hunt bleed (default 4).
- `--mask` (option, str) — Also write a debug mask PNG (magenta=plate, orange=bleed) here.

## ship — Release: exports and publishing.

### `gameright ship about`

Describe the ship phase group and list its commands.

Arguments: none.

### `gameright ship check`

Prove a tree's declared ship target is ready to export: config, preset, Godot binary, export templates for its version, version source — or, for a declared content site, its source folder and index page.

Arguments:

- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--godot` (option, str) — Godot executable (default: $GODOT_BIN, then `godot` on PATH).

### `gameright ship export`

Export the tree's declared ship target (design/routes.yaml): pages (Web build + postexport stamp, or a declared content site assembled as-is), or itch (preset export, verified, version-stamped, optional upload zip).

Arguments:

- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--out` (option, str) — Pages target: export folder (default: <root>/_out/web; a relative path is taken from --root).
- `--godot` (option, str) — Godot executable (default: $GODOT_BIN, then `godot` on PATH).
- `--preset` (option, str) — Export preset name (default: the tree's ship config preset, else Web).
- `--debug` (flag) — Pages target: export the 'Web Debug' preset instead; needs --out (a scratch folder).
- `--zip` (flag) — Itch target: also pack the export folder's contents as the upload zip, named with project, version and channel.
- `--timeout` (option, int, default 900) — Per-step timeout in seconds (default 900).

### `gameright ship mips`

Enable texture mipmaps on the 3D world imports (folders: the ship section's mip_dirs in design/routes.yaml, defaulting to assets/sprites, assets/tiles, assets/props, assets/fx).

Arguments:

- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--check` (flag) — Report only: FAIL if any import is waiting on the flip.

### `gameright ship notes`

Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload.

Arguments:

- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--site` (option, str) — Site folder to write data/ into (default: <root>/site).

### `gameright ship pages-hash`

Print a stable hash of the game-affecting export inputs, so a Pages build can skip a full Godot export when it has not moved (restored from the demo's release pages-hash, generalised: the inputs are declared in design/pages-hash.toml, else project.godot, export_presets.cfg and the code roots). --out writes the hash to a stamp file. A tree with no project.godot or no inputs says so and hashes nothing.

Arguments:

- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--out` (option, str) — Optional stamp file to write the hash to.

### `gameright ship postexport`

Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, and the streamed music the tree declares (ship section's music in design/routes.yaml, or --music) copied in; a tree that declares no music stamps without it.

Arguments:

- `target` (positional, str) — The export folder to stamp (the one holding index.html).
- `--root` (option, str) — Game tree to work on (default: the project tree the working directory is in).
- `--notes-only` (flag) — Only ensure the notes script tag in index.html.
- `--music` (option, str) — Comma-separated streamed-music paths under --root, overriding the tree's declaration (default: the music declared in the ship section of design/routes.yaml; a tree that declares none stamps with no streamed music).

## doc — Docs and numbers: documentation, tunables, catalogs.

### `gameright doc about`

Describe the doc phase group and list its commands.

Arguments: none.

### `gameright doc changelog`

Changelog mechanics: check entries, suggest the next version, land a change (assign its entry's number at landing), assemble a release under the version the releaser names.

Arguments:

- `action` (positional, str) — What to do: check a change set, print the suggested next version (advice — the releaser names the version), land a change set, or assemble a release.
- `--root` (option, str) — Repo tree to work on (default: the project tree the working directory is in).
- `--diff` (option, str) — File holding `git diff --name-status` output for the change set (check only).
- `--range` (option, str) — Git range to diff for the change set, e.g. origin/main...HEAD (check only).
- `--base-ref` (option, str) — Git ref whose pool a derivation reads: the change set is measured against it, its base entries and changelog read from it (check), `next` suggests against its pending pool and changelog instead of this tree's alone (next), or `land` assigns and corrects entry names against its live chain (land; required there unless --merged stands). Without one, `next` anchors to the base discovered for the tree — the remote's default branch (origin/HEAD, else origin/main) — and refuses when a remote stands but no base can be discovered.
- `--merged` (flag) — Land only: run the landing step as the merge act, on the merged tree — every versionless entry standing in the merged pool takes its number from the merged chain itself, in landing order, as one mechanical commit. The weekly derivation's only landing form (a branch-side weekly assignment reads a base that can move before the merge); --base-ref does not stand with it, because the merged tree is the base.
- `--date` (option, str) — Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).
- `--version` (option, str) — The version the releaser names for the release (assemble only; required there): the release is assembled under exactly this name — the entry files feed the changelog, and no derivation names or gates the version; `next`'s suggestion stands as advice beside the name.
- `--dry-run` (flag) — Preview without writing anything: the assembled release (assemble) or the landing step's assignments and corrections (land).

### `gameright doc code-map`

The design/code-map.md table: check coverage, print a row, patch a row, sync the map with the tree, sweep a system.

Arguments:

- `action` (positional, str) — What to do: diff live scripts against the map (check; a stale map is named as the landing sync's input, not a failure — a duplicate still fails, and so does a file in a folder two rows claim, with the rows named), print one row (row), patch one row (patch), reconcile the map's ticks with the live tree mechanically (sync; the landing regeneration — a missing tick is removed, an unmapped file joins its folder's owner row, duplicates and ownerless files stand named for a decision), or print a coverage checklist (sweep).
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--path` (option, str) — Row only: a script path or a system name to print the row for.
- `--system` (option, str) — Patch/sweep: the system row name (exact, else unique prefix or substring).
- `--add` (option, str) — Patch: comma-separated live paths to add to the row (the demo's repeatable --add, respelled).
- `--remove` (option, str) — Patch: comma-separated listed paths to remove from the row.
- `--rename` (option, str) — Patch: comma-separated old=new path renames within the row.
- `--dry-run` (flag) — Patch/sync: print what would change; write nothing.

### `gameright doc drift`

Restated-fact drift guard: judge the facts the tree declares in design/drift.toml — a value, a set, a byte-identical copy, or relative links, each restated in more than one home — and fail naming both statements and their homes when the restatements disagree.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--file` (option, str) — Declarations file, relative to the root (default: design/drift.toml).

### `gameright doc mcp`

Serve the command registry as an MCP server over stdio: every command as a tool, read-only unless --write.

Arguments:

- `--write` (flag) — Allow write commands; without it the server is read-only and write commands refuse plainly.
- `--progressive` (flag) — Serve the Build-facing progressive door instead: three read-only tools, lookup, check and protocol, each running an existing command. Always read-only.

### `gameright doc mcp-fresh`

Read the version an attached MCP serve carries and its distance from landed main — the served checkout's head against origin/main, or the installed build's provenance where no checkout stands behind the serve — then refuse or refresh a stale serve for a setup or a walk, and say which.

Arguments:

- `--form` (option, str, required) — Which form is reading: setup or walk. A stale serve is refused, or fast-forwarded when --refresh is set, and the line names which. The surface does not proceed on a version this read did not return.
- `--refresh` (flag) — Fast-forward the served checkout to origin/main when the serve is behind. The process already attached still carries the code it started with until it is started again and read again.
- `--server` (option, str) — The server command line to launch and read (default: this install's own `gameright doc mcp`). Name another build's server here, as `gameright doc mcp-verify` does.
- `--root` (option, str) — Working directory for the launched server (default: the project tree the working directory is in).

### `gameright doc mcp-providers`

Declared MCP providers (issue #998): the MCP servers toolsets declare as command providers in their bundled data/mcp-providers.toml. list (the default) prints every declaration with its stated tools and recorded refusals; enumerate speaks the MCP handshake to each declared server and writes what it declares into the declaration file's machine-kept tail — the re-declaration act; check re-reads each server's live tool list against the record and names every difference (drift, an unreachable provider, a provider never enumerated). A server no toolset declares is refused by name on every act: undeclared servers are not enumerated, checked, or served.

Arguments:

- `action` (positional, str) — What to do: list the declarations (the default), enumerate them, or check them against their servers' live tool lists.
- `--provider` (option, str) — Act on one declared provider, named as its declaration names it (default: every declared provider).

### `gameright doc mcp-verify`

Verify an MCP attachment mechanically: launch the server (this install's own `gameright doc mcp` unless --server names another command), read its server_info, compare its served catalogue against the tree's generated one, prove dispatch with one read-class call, and print the lag verdict.

Arguments:

- `--root` (option, str) — Tree to verify against: its generated/mcp_tools.json is the tree's side of the comparison (default: the project tree the working directory is in).
- `--server` (option, str) — The server command line to launch and verify (default: this install's own `gameright doc mcp`). Name another build's server here to prove it serves this tree's surface.
- `--write` (flag) — Launch the server in its write posture (--write is appended to the server command) and report that posture; without it the server is launched read-only.

### `gameright doc new`

Scaffold one design or protocol doc in one command: the doc file with its prescribed header, its door (design) or gate (protocol) entry in design/routes.yaml, and its row in the folder index — refusing in plain words before writing anything when the name is taken or the kind/lifecycle is outside the vocabulary the tree's own index declares, and finishing by running prove load-graph over the result.

Arguments:

- `name` (positional, str) — The doc's name: a lowercase kebab slug naming <folder>/<name>.md, its routes entry and its index row.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--folder` (option, str, default design) — Which folder the doc belongs to: design (what the project is) or protocol (how work is done).
- `--kind` (option, str) — Design: the doc's kind, written in its Status header — one of the kinds the design index's status key declares (default: 'current plan' when the tree declares it). Protocol: the doc's kind, stated at the head of its index Covers line.
- `--lifecycle` (option, str) — The doc's lifecycle: protocol docs carry it in the Status line and the index row; a design doc records it when its index row is a Doc | Covers | Status row. One of the lifecycles the folder index's status key declares (default: 'open' when the tree declares it).
- `--read-when` (option, str) — The trigger phrases for reading the doc: the door's read_when and the design index row (design), slugified into the gate's when (protocol). Default: a stated placeholder the owner replaces.
- `--covers` (option, str) — Protocol: the index row's Covers text. Design: the Covers cell when the row lands in a Doc | Covers | Status table. Default: the read-when phrases, or a stated placeholder.
- `--title` (option, str) — The doc's title (default: the name, titleized).
- `--dry-run` (flag) — Compose and report the three legs; write nothing.

### `gameright doc patch`

Bounded, idempotent doc edits: replace, ensure-line, set-read-when, write, replace-file, apply, check.

Arguments:

- `action` (positional, str) — The edit to make.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--file` (option, str) — File to edit, relative to the root (replace/ensure-line/set-read-when/write/replace-file).
- `--old` (option, str) — Text to find, first occurrence (replace). A literal \n stands for a newline.
- `--old-file` (option, str) — File holding the text to find (replace, multi-line).
- `--new` (option, str) — Replacement text (replace). A literal \n stands for a newline.
- `--new-file` (option, str) — File holding the replacement text (replace, multi-line).
- `--line` (option, str) — The line to add if it is missing (ensure-line).
- `--after` (option, str) — Anchor text: insert after the first line containing it (ensure-line; default: end of file).
- `--value` (option, str) — New text after `Read when:` (set-read-when).
- `--text` (option, str) — File body (write/replace-file). A literal \n stands for a newline.
- `--text-file` (option, str) — File holding the body (write/replace-file).
- `--b64` (option, str) — Body as base64 instead of --text/--text-file (write/replace-file).
- `--plan` (option, str) — JSON plan file for apply: a list of ops, or an object with an "ops" list.
- `--bom` (flag) — Write a UTF-8 BOM (write; default: keep the file's own).
- `--append` (flag) — Append the body instead of replacing the file (write).
- `--dry-run` (flag) — Validate and report what would change; write nothing.

### `gameright doc prune`

Prune old run logs under _logs/ to a total-size budget. Dry-run unless --apply.

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--max-mb` (option, int, default 100) — Total-size budget for _logs/ in MB (default 100).
- `--apply` (flag) — Actually delete. Without it, prune only reports what it would delete.

### `gameright doc roadmap`

The design/roadmap.yaml single source of truth: init, pillar, milestone, add, set, list, show, render, check, diagnose, issues, sync, batch, milestones, capture.

Arguments:

- `action` (positional, str) — What to do: scaffold the source (init; --mode picks the roadmap's shape), add a group (pillar/milestone) or item (add; no group flag lands in the holding pen), record progress (set), read it back (list/show), regenerate the README block, ROADMAP.md and badge (render; a render that publishes derived states diverging from the stored statuses names each one, and --sync-stored brings the stored statuses along in the same render), validate the source (check; a rendered surface behind the source is named as a regeneration note stated on the sitting judge's own basis, never a failure — the landing regeneration refreshes it), diagnose the surfaces' state (diagnose; the check run under both judges — the board-reading one and the board-blind one — with each surface's freshness and cause named on each judge's basis, and the stored-vs-derived divergence listed as the one failure a render cannot settle; --fix applies the remedies the command performs and re-runs both judges), reconcile the roadmap with the repo's GitHub issues, read-only (issues; its drift lines include the native milestone field's agreement), pull GitHub state into the source (sync; --dry-run shows what would change and writes nothing), assemble one code-map row's door-batch packet (batch; --row names the row), adopt the roadmap's groups as the repo's native GitHub milestones (milestones; creates the milestones the roadmap names, renames stale claimants to the derived titles, and assigns each open issue to the milestone its roadmap tie names — the one action that writes to GitHub; --dry-run shows the acts and writes nothing), or capture the board read itself as a snapshot and render nothing (capture; --board-records-out names the file): the whole gather the derivation stands on — group spans, cited records and evidence, the closing-PR map — taken in one scoped request when the board fits its scope (issue #1717), the standing many-request read serving when it does not, and the answer stating which form served and its span.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--mode` (option, str) — Init only: the roadmap's shape — milestones (sequential groups) or pillars (parallel groups).
- `--id` (option, str) — Group id (pillar/milestone), new item id (add), or the item/group id to show or set (show/set).
- `--title` (option, str) — Group title (pillar/milestone), or the item's title (add/set).
- `--milestone` (option, str) — The item's milestone id (add/set, milestone mode; empty on set moves the item to the holding pen).
- `--pillar` (option, str) — The item's pillar id (add/set, pillar mode; empty on set moves the item to the holding pen).
- `--status` (option, str) — New item status (set).
- `--issue` (option, str) — The GitHub issue(s) the item tracks — one number or a comma-separated list (add/set; empty clears it on set). A cited item's state derives from its issues at generation time.
- `--manual` (option, str) — Mark the item as kept by hand, with the reason (add/set; empty clears it on set). An item citing no issue must carry this mark — check fails an item with neither, since its state would have no source of truth.
- `--ahead` (option, str) — State a cited item's stored status as standing ahead of the state its issues derive, with the evidence it rests on (add/set; empty clears it on set). While the stored status stands ahead (and is not done — done is the board's word alone), derivation honors it as the item's state and names the stated form on its output; check fails an ahead mark with no text, and one on an item citing no issue.
- `--repo` (option, str) — The GitHub repo as owner/name for board reads — derivation in list/show/render/check, plus issues, sync and milestones (default: inferred from the tree's git origin).
- `--triage` (option, str) — List only: group every item by one triage axis instead of by milestone/pillar — a label family read off its cited issues (the label layer's declared families, roadmap_labels.FAMILIES), row, the derived system row from the tree's code-map, or door, the derived door from the tree's routes file (a doc-shaped item's own door, or the door the declared row→door join gives its row). Gated items name their gate (the item's `needs:` field); lines name each item's row and door kinds (measured or predicted), its join doors, and its resource markers (the cited issues' `needs:` labels — a different object from the item's `needs:` field); disputed families list separately.
- `--row` (option, str) — Batch only: the code-map system row (its name or slug) whose door-batch packet to assemble — the row, the door card of the door(s) the declared join in design/routes.yaml gives it, and the row's queue from the derivation. A row with no join decision refuses in plain words: a batch is never silently doorless.
- `--dry-run` (flag) — Sync/milestones only: print what would change; write nothing.
- `--sync-stored` (flag) — Render only: write the board's derived statuses into the source (design/roadmap.yaml) in the same render, each change named on the output — the source both judges read (a live derivation, and the offline/CI judge that compares against stored statuses) then stores the states the surfaces carry. Without it a divergent render names the items it leaves behind and writes no stored status.
- `--board-records` (option, str) — Derivation only: read the board's issue records from this JSON snapshot file — one earlier live read, captured with --board-records-out — instead of reading GitHub live, so every derivation in the run stands on the one board the snapshot holds. A cited issue the snapshot carries no record for degrades the derivation like a partial live read: named, never silently filled.
- `--board-records-out` (option, str) — Derivation only: after a live board read, write the records it read (the repo, and each issue's state, labels, title and milestone) as JSON to this file, so a later read can stand on the same board through --board-records. The auto-render captures one snapshot per run this way: its second pass renders against the board its first pass read, so a board that moves mid-run is the next run's news, not a render that cannot settle.
- `--fix` (flag) — Diagnose only: apply the remedies the diagnosis names that this command performs — the render for a staled or missing surface, render --sync-stored for a stored-vs-derived divergence — then re-run both judges over the fixed tree and report their verdicts. The board-movement remedy is never applied: it starts with merging the base branch in, a git act the command does not perform, and the report names it as outstanding instead.
- `--needs` (option, str) — The item's needs note (add/set; empty clears it on set).
- `--subgroup` (option, str) — The item's subgroup label, stored as its `group:` field (add/set; empty clears it on set). `--group` itself is the CLI's phase-group selector, so the flag is spelled --subgroup.
- `--stretch` (option, str) — Mark the group (pillar/milestone, no --title) or item (add/set) as stretch work beyond the plan: true sets it, false or empty clears it.
- `--by` (option, str) — A group's display-only target date, YYYY-MM-DD (pillar/milestone, no --title; empty clears it).
- `--want` (option, str) — The item's want text (add/set; empty clears it on set).

### `gameright doc routes`

Agent routes: the capability model that classifies an agent as Local, Cloud or Web — render the routes and agent profiles a tree declares under the boot section of design/routes.yaml, or classify an agent by answering the four capabilities (--reach, --code, --execution, --persistence, all four together).

Arguments:

- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--reach` (option, str) — Classify an agent: where it runs — local (the user's own environment), hosted (a provider workspace) or none (a chat surface with no environment).
- `--code` (option, str) — Classify an agent: its code access — write, propose, emit or none.
- `--execution` (option, str) — Classify an agent: whether it runs the project's tools itself — full, host-mediated or none.
- `--persistence` (option, str) — Classify an agent: what survives between its sessions — workspace or session.

### `gameright doc skills`

The agent skills bundled with GameRight — procedures an agent loads whole and follows start to finish: list them, or print one with doc skills <name>. The first is oversized-files: what to do when a file-cap check names a file over its floor.

Arguments:

- `name` (positional, str) — The skill to print whole; omit to list the bundled skills.
- `--route` (option, str) — Serve the skills for one agent route — local, cloud or web: the list shows only the skills serving it (each line names the routes its skill serves), and a named skill prints in that route's form where a variant file stands, the result saying which form it served.
- `--pack` (option, str) — Load through a bundled skill pack: with no skill name, list the pack's members in load order with the configuration each loads under; with a name, print that member's assembled text — its form as the pack's configuration modifies it (route selection, steps disabled or replaced), the result carrying the load record (pack, base version, form, modifications). A pack's configuration is the route authority for its members, so --pack and --route do not stand together.
- `--operator` (option, str) — Who the print addresses — agent (the default: the skill as stored, for an agent to load whole) or human (the same skill rendered for a person working by hand: the framing speaks to the operator, a generated preface says you run the steps yourself, and phrases that address an agent as such are rendered in operator voice; the stored skill text itself never changes).

### `gameright doc task`

Shared task files in design/tasks/: list, show, new, update, done, compact, index, check.

Arguments:

- `action` (positional, str) — What to do with the tree's task files.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--id` (option, str) — Task id (file name without .md): show/new/update/done/compact.
- `--owner` (option, str) — Task owner (new), or the owner to list (list). Any lowercase kebab name; a tree can declare its owners as task_owners in design/routes.yaml.
- `--title` (option, str) — One-line title (new).
- `--status` (option, str) — New status (update).
- `--needs` (option, str) — Comma-separated task ids this waits on (new/update; 'none' clears).
- `--done-when` (option, str) — The check that proves the task is finished (new).
- `--resume` (option, str) — How a fresh session picks the task up (new).
- `--section` (option, str) — Section title to replace, e.g. 'Open questions' (update; added when missing).
- `--body` (option, str) — Body markdown (new), or the section's new body (update with --section).
- `--body-file` (option, str) — File holding the body markdown (new/update).
- `--changelog` (option, str) — With done: a markdown file to append the '- Finished task ...' bullet to.
- `--dry-run` (flag) — Report what would change; write nothing (new/update/done/index).

### `gameright doc tunable`

The numbers layer in design/tunables*.md: get, set, add, list, diff, range single rows.

Arguments:

- `action` (positional, str) — What to do with the tunables rows.
- `--root` (option, str) — Tree to look in (default: the project tree the working directory is in).
- `--key` (option, str) — Tunable key or alias (get/set/add), or a key fragment to filter by (list).
- `--set` (option, str) — The new Live cell text (set), or the new row's Live cell (add).
- `--after` (option, str) — Existing key: the new row goes below its row (add).
- `--system` (option, str) — Read only this system's file (default: every design/tunables*.md file). The vocabulary is the tree's own files: design/tunables.md is 'main', design/tunables-<name>.md is '<name>'.
- `--verbose` (flag) — With get: every matching row with all its fields.
- `--min` (option, str) — Range minimum (range).
- `--max` (option, str) — Range maximum (range).
- `--step` (option, str) — Range step, optional (range).
- `--dry-run` (flag) — Report what would change; write nothing (set/add/range).

## setup — Set up a tree: generated wiring that puts the tools' checks to work.

### `gameright setup about`

Describe the setup phase group and list its commands.

Arguments: none.

### `gameright setup ci`

Generate the GitHub Actions workflow for this tree's GameRight checks (.github/workflows/gameright.yml); a tree carrying a surface with a render also gets the generated-surfaces job, which runs the verify-only read (`setup verify`) — CI checks that committed generated files match their sources and authors nothing (issue #1307). A tree serving the shared scenario profile (recorded in SETUP_NOTES.md) that declares its coordination config in design/status.yaml also gets the coordination checks (status claims-check, status decisions-check, status gates-check) as jobs.

Arguments:

- `--root` (option, str) — Repo tree to set up (default: the project tree the working directory is in).
- `--check` (flag) — Drift read only: PASS while the installed workflow is what this tree and version would generate; write nothing.
- `--force` (flag) — Overwrite an existing workflow that differs from a fresh generation (without it, a differing file is a refusal).

### `gameright setup consolidate`

Generated-file consolidation as one script call (issue #1403): the post-merge sibling of setup generate. The act aligns every declared version stamp to the newest version the changelog records — a stamp no changelog entry records is the named inconsistency and stops the act in plain words — then renders every surface the merge driver declares, ungated, through the same dispatch the commit-time hook, the merge resolver, the verify read and setup generate run, each surface judged settled by rendering twice and comparing every output byte for byte. The baselines render is the standing derivation: it banks the raises the renders measure, and the derivation itself composes resolve records over a standing fork (issue #1874), so a forked chain is the act's course, not its refusal; a raise beyond every recorded claim refuses the act in the derivation's own words and nothing commits. With --commit the act stages exactly its own outputs — the renders' outputs and the stamp leg's moved files, nothing else the tree carries — commits them under the tool identity (the setup ci identity: a consolidation commit is machinery's, never a person's), and runs the verify read over the committed tree, reporting its verdict as the act's own; without it the outputs stand in the working tree and the report names the read that judges them once committed. The act never pushes and never moves a branch (issue #1676): its landing route is the caller's. No seat judgment stands inside the act — the stamps, the renders, the banking and the commit are the tree's own machinery, sequenced; it is the call the generated-stale loop's course drives after a landing moves a generated source, and the call a seat runs by hand in the same place, instead of re-deriving surfaces by hand.

Arguments:

- `--root` (option, str) — Repo tree to consolidate (default: the project tree the working directory is in).
- `--commit` (flag) — Commit the act's outputs under the tool identity and verify the committed tree. The tree must stand clean before the act and on a branch: the commit carries exactly the act's outputs, so standing changes are refused in plain words rather than swept in, and a detached head is refused rather than committed onto. Without the flag the outputs stand in the working tree, uncommitted.

### `gameright setup generate`

Generated files, pulled and remade before a pull request opens (issue #1505): the one call that performs the pull and the remake as a single programmatic step in the seat's own tree. The pull fetches the remote's default branch and judges the current branch's currency with it; a merge (or a fast-forward of the default branch itself) is performed only when --merge asks for it — unasked, a branch standing behind refuses in plain words naming the merge it did not run, because a regeneration does not move a branch unasked in whatever tree it is invoked in (issue #1676) — and asked, the merge stands as the report's headline, its line first; the remake then regenerates every surface the merge driver declares (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade) through the same render dispatch the commit-time hook, the merge resolver and the verify read run — each surface twice, and it must settle, the double-render idempotence law — and what the renders changed is staged, in the commit-time hook's form, so the seat's next commit carries the composed surfaces and the PR opens composed. The roadmap's two passes stand on one board snapshot (the one-board discipline); the baselines render is the landing derivation naming the pulled ref — the commit MERGE_HEAD named during the pull's merge — or HEAD when the branch already stood current, and growth beyond every recorded claim refuses the act in the derivation's own words: a raise still takes its recorded, deliberate act, never a silent banking. The refusals are plain: a merge already in progress (that state belongs to the commit and the resolver), a detached head (the pull merges into a branch), and a pull whose merge stops on conflicts — the generated ones name `setup merge-driver`, the rest are a person's, the merge stands exactly as it stopped, and nothing is rendered over a half-merged tree. A render that fails or does not settle refuses likewise and names its surface; the surfaces already remade stand remade and the act is re-runnable — over a composed tree it renders everything and changes nothing. The act never pushes and never opens the PR: it is the step the seat form runs immediately before, so a PR's first board round reads the work, not the drift. --no-pull runs the remake alone over the standing tree, the form a caller that has just pulled by hand or has no remote to pull receives; a tree whose remote names no default branch pulls nothing and says so in the report while the remake proceeds.

Arguments:

- `--root` (option, str) — Repo tree to pull and remake (default: the project tree the working directory is in).
- `--no-pull` (flag) — Skip the pull: remake every declared surface over the standing tree and stage what changes. The form a caller that has just pulled by hand, or a tree with no remote to pull, receives; a merge standing in progress still refuses the act, as it does with the pull.
- `--merge` (flag) — Ask the pull to perform the merge it judges necessary: merge the remote's default branch into the current branch (fast-forwarding when the tree stands on the default branch itself) before the remake, announced as the report's headline. Without it, a branch standing behind the default branch refuses, naming the unrun merge — the act does not move a branch unasked (issue #1676).
- `--full` (flag) — Run the remake ungated: render every declared surface in the standing form, whether or not its inputs moved. Without it, the remake is gated (issue #1717): a surface whose declared sources and own outputs stand exactly as its last settled render left them — priced from the tree's own state, never a clock — is left untouched and named gated in the report, and the roadmap's board read is taken once, in one scoped request, to price its board input; a gated run and a full run over the same tree state produce identical surfaces, byte for byte.

### `gameright setup hooks`

Generated files, regenerated at commit time (issue #1213): a pre-commit hook regenerates the generated surfaces a commit touches and stages what they change into the commit being made, so the surfaces ride the commit that causes them and no bot authors them after the fact. The surfaces are the merge driver's own declarations (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade), a surface's inputs are its declared sources and its own outputs, and each triggered surface renders twice through the same dispatch the merge resolver and the verify read run and must settle. The hook's act refuses a commit — in plain words, naming the paths — whose triggered surfaces' inputs or outputs carry changes standing outside the commit (the renders read the working tree; the baselines derivation measures all of it), and a baselines derivation that measures growth beyond the change's recorded claims refuses the commit in the derivation's own words: a raise still takes its recorded, deliberate act before the commit, never a silent banking by the hook. With no flag, the install: the hook (a generated shim naming the installing interpreter, stamped with its version) is written into this clone's hooks directory — hooks are the clone's own, never committed — and refreshed on every run; an existing hook this tool did not write is never overwritten, and refuses the install in plain words. --check reads the installed hook against a fresh generation (current, missing, drifted or foreign) and writes nothing; --uninstall removes the hook this tool wrote and leaves any other exactly as it stands.

Arguments:

- `--root` (option, str) — Repo tree to act on (default: the project tree the working directory is in).
- `--check` (flag) — Drift read only: PASS while the installed hook is what this tree and version would write; write nothing.
- `--uninstall` (flag) — Remove the pre-commit hook this tool wrote from this clone's hooks directory; a hook it did not write is left exactly as it stands.

### `gameright setup install-check`

Read the installed GameRight distributions back and judge them against the expected version (issue #782): the install route's read-back, so a stale install is refused in plain words at install time instead of surfacing later as a gate that cannot pass. The expected version is --expect when named, else the version a GameRight checkout at --root carries, else the latest published release; when no source answers, the verdict is INFO naming the installed versions with the distance stated as unknown, never a fabricated pass. A distribution that is not installed is a stated fact (partial installs are the supported shape), and one ahead of the expected version is stated as ahead; what fails is an installed distribution behind the expected version — each refusal naming the installed version, the expected version, and the upgrade command (pip install --upgrade) that remedies it, because a plain pip install reports the installed version already satisfied and changes nothing. Writes nothing.

Arguments:

- `--root` (option, str) — Tree the expected version may be read from when it is a GameRight checkout (default: the project tree the working directory is in).
- `--expect` (option, str) — The version the route states as expected; wins over the checkout's version and the published line.

### `gameright setup merge-driver`

Generated files, merged by regeneration instead of as text (issue #840). With no flag, the resolver: in a tree where a merge has stopped on conflicts, every conflicted file a generated surface owns (the same declarations the commit-time hook and the verify read read — the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site) is regenerated from the merged tree through its surface's render, verified convergent (the render runs twice and must settle), and staged; a file one side deleted while the other changed it, a file whose sources are themselves still conflicted, a render that fails, and a regeneration that does not converge are each refused in plain words and left conflicted, and files no surface owns are listed as hand-resolution and never touched. --install wires the merge driver once per clone: a .gitattributes block routing the tree's declared generated paths to the gameright-regen driver, plus this clone's git config naming its command — the driver itself never merges and never regenerates mid-merge (the tree then holds pre-merge sources, so a regeneration would bake one side in); it leaves the file conflicted and names the resolver on stderr, where git passes it through. --uninstall removes the block and the config. --list prints the declared generated paths and their surfaces.

Arguments:

- `--root` (option, str) — Repo tree to act on (default: the project tree the working directory is in).
- `--install` (flag) — Wire the clone's merge driver: write the .gitattributes block for the tree's declared generated paths and the git config naming the driver command.
- `--uninstall` (flag) — Remove the .gitattributes block and this clone's merge-driver config.
- `--list` (flag) — Print the tree's declared generated paths and the surfaces owning them; write nothing.
- `--resolve` (flag) — Regenerate every conflicted generated file from the merged tree and stage it (the default act, named for scripts).

### `gameright setup pretool`

The pre-tool denial hook (#1370): registers python -m gameright.core.pretool as a PreToolUse hook under .grok/hooks/ and records the project's setting in design/pretool.json. The hook denies the default tools the pc-offload workflow replaces (directory grep, tree and root listings, git inventory, python -c, raw _logs/ reads, direct image reads) and points each denial at the repository command. --off turns it off for this project and --on turns it back on; --check reports the registration and setting and writes nothing; --uninstall removes only the registration this tool wrote.

Arguments:

- `--root` (option, str) — Project tree to act on (default: the project tree the working directory is in).
- `--on` (flag) — Turn the hook on for this project.
- `--off` (flag) — Turn the hook off for this project.
- `--check` (flag) — Report the registration and the project setting; write nothing.
- `--uninstall` (flag) — Remove the hook registration this tool wrote.

### `gameright setup proof`

The setup proof record in SETUP_NOTES.md (issue #539): the closing checks' verdicts stand while their inputs stand, so a returning session does not re-run what is already proved. --check recomputes each closing check's input fingerprint without running any check and renders per step PROVED (skip), STALE (naming the changed input group), FAILED (a recorded failure is never skipped), UNRECORDED, EXCLUDED (prove deps and the step-2 lookups, named in docs/adopting.md) or ABSENT (not in this install); --record runs only the STALE, FAILED and UNRECORDED steps and rewrites the machine-kept block between the gameright-proof markers. --run runs the closing set whole (issue #730): the owed recorded steps run and are recorded as --record runs them, PROVED steps stand on their recorded verdicts, and the EXCLUDED steps run with the set — prove deps, the two lookups on the session's --name/--keyword choices, and a shared tree's coordination steps — every verdict printed as rendered, closing PASS when every step that took part rendered healthy and FAIL naming the steps that did not. The installed gameright version is an input to every step: a version change invalidates the whole record. The closing set follows the scenario recorded in SETUP_NOTES.md (issue #556): a tree serving the shared profile adds the coordination verification steps (status claims-check, status decisions-check, status gates-check) as EXCLUDED steps — always re-run, never skipped — and a solo tree's set never carries them. The three modes do not combine. With no flag, the read (--check) runs.

Arguments:

- `--root` (option, str) — Repo tree whose SETUP_NOTES.md carries the record (default: the project tree the working directory is in).
- `--check` (flag) — Read only: recompute the fingerprints, render each step's state, run nothing (the default).
- `--record` (flag) — Run the steps that are STALE, FAILED or UNRECORDED — never a PROVED one — and rewrite the proof block with their fresh verdicts and fingerprints.
- `--run` (flag) — Run the closing set whole: the owed recorded steps (recorded as they run; PROVED steps stand) plus every never-skipped step this install carries, each verdict printed as rendered, closing with the set's verdict.
- `--name` (option, str) — The fresh name the closing run's look xref step looks up — a name from the tree's own code, the session's choice (--run only).
- `--keyword` (option, str) — The keyword the closing run's look context step assembles context for — the session's choice (--run only).

### `gameright setup starter`

Lay down the design/protocol starter: the minimal core (slim AGENTS.md router section, design index, routes.yaml skeleton, first-topic door, code map, tunables, the core protocol docs, the Refactorer constitution when the cloud route is declared — protocol/refactorer.md, the Cloud route's maintenance charter: the chartered cutter role and its job table of goal statements — and design/prove_rules.yaml, the prove umbrella's default selection declared as data) plus any opt-in modules named with --module and the agent routes and profiles named with --route/--agent (one protocol/route-<route>.md per route, per-profile incorporation files and setup docs, all recorded under the boot section of design/routes.yaml); generated surfaces come from their owning commands (doc roadmap, doc task, setup ci), and the run finishes by passing the laid-down tree's own checks. Two files are create-once — changelog/README.md (the changelog scheme's local record) and SETUP_NOTES.md (the setup's record): written only when absent, and never compared or replaced on any re-run. SETUP_NOTES.md carries machine-kept sections: the proof block between the gameright-proof markers, which `setup proof` maintains; — when a scenario is recorded — the scenario block between the gameright-scenario markers, which the starter maintains when a run names --scenario; and — when an engine is recorded — the engine block between the gameright-engine markers, which the starter maintains when a run names --engine (the tree's declared engine fact: godot, other, or none, read back by the surfaces whose behaviour differs by engine). The scenario block also carries the tree's posture (issue #944) — --source-control (github, local-git or none) and --read-only (true or false) — which the starter maintains when a run names either, and which the governed surfaces read back: under local-git the GitHub surfaces stand down by name while local surfaces keep working, under none the git-purpose surfaces stand down by name too, and under read-only the acting surfaces take their read form or stand down by name. The block also carries the tree's settings (issue #1439) — --understand-web-search (true or false) — which the starter maintains when a run names it, and which the governed texts' renders read back: the Understand step's language is re-rendered from the recorded value at every serve, so the text an agent reads is the one unconditional form its tree's value shapes. With --scenario <profile>, the run lays the starter down for one of the usage scenario profiles docs/setup.md states (shared: several people and agents work in the repo at once — the coordination machinery; solo: one operator — the lean core): the profile's module set is laid down by default, and the profile is recorded in SETUP_NOTES.md as data that `setup proof`'s closing set and `setup ci`'s check set read back; a recorded profile supplies later runs' defaults until a run names another, and changing it re-opens exactly the setup steps the new profile's set adds or drops. With --classify, print the classification worksheet for an existing corpus instead (writes nothing). With --check, write nothing and read the route drift instead: the generated route surfaces compared against the declaration in design/routes.yaml, each named current, drifted, missing or leftover.

Arguments:

- `--root` (option, str) — Repo tree to lay the starter into (default: the project tree the working directory is in — or, in an empty directory with no project tree above it, the working directory itself: the starter creates its own root).
- `--topic` (option, str) — Slug of the first design topic; names its door file design/<topic>.md (default: first-topic).
- `--surface` (option, str, repeatable) — An actor surface to record in the AGENTS.md path table and the routes boot paths (repeatable; default: a single surface named 'default').
- `--code-root` (option, str, repeatable) — A folder holding the project's own code, declared as code_roots in design/routes.yaml (repeatable; omitted: the checkers' default roots apply and no line is written).
- `--module` (option, str, repeatable) — An opt-in starter module to lay down beside the core (repeatable): graph, sessions, phases, worker, language, refactor, tools-code-map, tool-catalogues, machine, media, coverage, freeze, archives, automation, skills. None is forced; an unselected module leaves no file, route or index row.
- `--language` (option, str, repeatable) — A language the language module writes a law doc for, protocol/language-<name>.md (repeatable; required by --module language).
- `--machine` (option, str, repeatable) — A machine the machine module writes a protocol for, protocol/machine-<name>.md — a descriptive name, never a path (repeatable; required by --module machine).
- `--tool-area` (option, str, repeatable) — A tool area the tool-catalogues module writes a catalogue for, protocol/tools-<area>.md (repeatable; required by --module tool-catalogues).
- `--route` (option, str, repeatable) — An agent route to declare and render for (repeatable): a preset — local, cloud, web — or a custom route already declared under boot.routes in design/routes.yaml. Routes select the agent-facing files: one protocol/route-<route>.md per route, the router table's Recognize column, and — for cloud — the Refactorer constitution as the route's maintenance charter. Recorded under boot.routes in design/routes.yaml.
- `--agent` (option, str, repeatable) — An agent profile to incorporate (repeatable): a profile declared under boot.profiles in design/routes.yaml, or a shipped example profile (grok-build, grok-bot, opencode). Renders the profile's incorporation files (a frame at each declared path) and its human-side setup doc, protocol/agent-<name>-setup.md, and declares the profile's route with it.
- `--scenario` (option, str) — The usage scenario profile this setup serves: shared (several people and agents work in the repo at the same time; the starter lays the coordination modules — sessions, worker, automation — by default, and the closing set and the generated CI carry the coordination checks) or solo (one operator; the lean core, with the coordination layer recorded as deliberate skips in SETUP_NOTES.md). The profile is recorded in SETUP_NOTES.md's gameright-scenario block as data the tools read back, and supplies later runs' defaults until a run names another. Omit to take no profile — the starter's plain shape; a scenario composes with --route/--agent and neither implies the other.
- `--engine` (option, str) — The engine this tree serves, recorded as a declared fact: godot (the tree is a Godot project), other (an engine that is not Godot), or none (the tree serves no engine). Recorded in SETUP_NOTES.md's gameright-engine block as data — the surfaces whose behaviour differs by engine read it back to say which engine they took, falling back to the tree's own content (a project.godot at the root) when no fact stands. The fact carries no module set and changes no defaults. Omit to record no engine fact.
- `--source-control` (option, str) — The tree's source-control posture, recorded in the same gameright-scenario block as data the governed surfaces read back (issue #944): github (the board lives on GitHub; board surfaces read and write it — the default when no state is recorded), local-git (git works; the board lives outside GitHub, so GitHub surfaces stand down by name and local surfaces keep working) or none (source control is off: git-purpose surfaces stand down by name, and git plumbing degrades as it does on an unversioned tree). A recorded state supplies later runs' defaults until a run names another; naming one is the change act, and the block is rewritten in the run that lands it.
- `--read-only` (option, str) — The tree's read-only posture, recorded in the same gameright-scenario block (issue #944): true — acting surfaces take their read form or stand down by name — or false, the default when no state is recorded. A recorded state supplies later runs' defaults until a run names another.
- `--understand-web-search` (option, str) — The tree's Understand web-search setting, recorded in the same gameright-scenario block (issue #1439): true — an Understand facing ground it is uncertain of (a mechanism or failure class not yet solved, a cause not established, an approach with no named precedent) runs a web prior-art search as part of the step, before any design hardens, the search's returns forming a packet that joins the step's inputs as collection — or false, the default when no state is recorded. The setting governs the Understand step's language texts, which every serve re-renders from the recorded value; the text itself carries no branch. A recorded state supplies later runs' defaults until a run names another; naming one is the change act, and the run that lands it re-renders the tree's placed Understand texts in the new value's form.
- `--roadmap-mode` (option, str) — The roadmap mode the starter's `doc roadmap init` scaffolds: milestones (default) or pillars.
- `--classify` (flag) — Worksheet only: classify the tree's existing design/ and protocol/ docs (routes role, header status, functional class, proposed destination) and write nothing. The migration path for a tree that already has a corpus.
- `--check` (flag) — Read only: the route drift check (issue #557) — compare the generated route surfaces against the declaration under the boot section of design/routes.yaml and write nothing. Each surface the declaration renders (one protocol/route-<route>.md per route, one protocol/agent-<profile>-setup.md per profile, a frame at each incorporation path a profile declares, protocol/refactorer.md when a cloud route is declared, and the router rows inside the AGENTS.md starter section) is named current or drifted, a rendered surface absent from the tree is named missing, and a starter-owned route file the declaration no longer renders is named as a leftover. A tree declaring no routes or profiles gets the plain statement of that fact, never a vacuous pass.
- `--force` (flag) — Replace starter-managed files that already exist with different content (without it, a differing file is a refusal and nothing is written). Create-once files (changelog/README.md, SETUP_NOTES.md) are never replaced, with or without --force.

### `gameright setup verify`

Generated files, verified against their sources — the verify-only read (issue #1307): every surface the merge driver declares (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade) is rendered twice in a scratch worktree of the committed tree (HEAD) — one worktree per surface, so each surface is judged against the judged tree alone — through the same dispatch the commit-time hook and the merge resolver run, the two passes standing on one board snapshot, and the committed files are compared against the settled render. The judged tree is never written and each scratch worktree is removed in the act. Each surface is judged in its own adjudicated form: a tree-input surface standing behind its render FAILs the read, naming the surface and its stale paths; a render that does not settle FAILs as a render defect; a render that refuses (the baselines derivation's beyond-claim refusal among them) FAILs with the refusal's own words; the roadmap, whose render takes the live board — an input outside the tree — is named as a regeneration note when it stands behind the board read, never a failure, and a roadmap render that cannot complete leaves it named unverified (the roadmap check's standing discipline). In a coupled tree a surface whose render an unconsumed toolset registers is named not verified, never failed (issue #826). This is the read the generated CI's generated-surfaces job runs: CI checks that committed generated files match their sources and authors nothing — no bot-authored commits, no bot-authored PRs. Handed a change set (--diff, issue #1399), the read renders only the surfaces the change triggers — the commit-time hook's triggering discipline over the same declarations — and names the rest as not triggered, so a pull request pays only for the surfaces it could have staled; the unscoped read stands as the form a push and a manual run receive.

Arguments:

- `--root` (option, str) — Repo tree to verify (default: the project tree the working directory is in).
- `--diff` (option, str) — Scope the read to a change set (issue #1399): a file holding `git diff --name-status` output — the dialect the changelog check consumes. Only the surfaces the change triggers are rendered, by the commit-time hook's own triggering discipline over the same declarations (a surface stands triggered when a changed path stands in its declared inputs or outputs; the baselines surface by its own rule); every surface not rendered is named not triggered, with the rule stated, so a scoped pass never reads as a full one. A diff file that cannot be read, or one naming no changed path, refuses the read in plain words rather than verifying nothing and passing. Without --diff the read stands over every declared surface, as it always has — the form a push, a manual run, and any caller without a diff receives.

## status — Report progress from watched-repo packets, and the Refactorer's worklist.

### `gameright status about`

Describe the status phase group and list its commands.

Arguments: none.

### `gameright status active-check`

Cross-check the driver checkpoint's Active Work block against the watched repos' live boards: every stream the block names must have live work, and every stream with live work must be named. Reads only; the run fails on a mismatch.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and its checkpoint path. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status bot-status`

The Refactorer's standing worklist for a tree: read the job table its constitution (protocol/refactorer.md) lays down, measure every job's punch list with the checks the table names (over-floor files and the sweep band, unconfessed duplicates, unmapped files, over-budget docs, the warnscan baseline), surface the tree's open task queue (design/tasks/) beside the jobs, report whether main moved since the last measurement, and name the next job — one job, one change, then stop.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--dry-run` (flag) — Measure and report, but record nothing: the wake state in design/bot-status.json does not move.

### `gameright status bullets-gather`

Assemble the draft brief for the report's Notable Work bullets from the last packet's lists, the config's receipts batches, and the checkpoint's Completed Work block — each item sourced, an unreadable source a named gap. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml, the watermark state, and the packet output the gather reads (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path and its receipts: batch sources — and its own last packet. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Gather for this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status claim`

The §3 claims protocol's acting half, on one issue (--repo owner/name, --issue N, --agent NAME): post the /claim grammar block and apply the board's claimed label in the same act. Another agent's live claim refuses, naming the holder; an off board (claims_mode) refuses, naming the mode. --release posts the /release block instead. Writes to the board.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml, whose claims_mode for the target repo the act reads (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims_mode layering decides the target repo's mode.
- `--repo` (option, str) — The board the act lands on (owner/name). Required: an act's target is never guessed from the configured pool.
- `--issue` (option, int) — The issue number the act lands on.
- `--agent` (option, str) — The claiming (or releasing) agent's name, written into the grammar's Agent: line. Required: the tool does not invent an identity.
- `--batch` (option, str) — The work's batch name, for a row-keyed claim ('<slug> — batch: <batch>'). The row itself is derived from the issue's derivation record, never typed; the door form carries no batch.
- `--note` (option, str) — Prose appended after the grammar block, as the board's real claims carry.
- `--release` (flag) — Perform the release act instead: post the /release block ending the named agent's hold, and reconcile the claimed label on the verification re-read.

### `gameright status claims-check`

Read the claims ledger across the watched repos: every §3 claim parsed in the §3 grammar, its liveness computed over 2 hours. A lapsed claim is flagged, never a failure; a malformed claim is named with its defect. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status claims-event`

Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): a well-formed /claim or /release block posted, or an issue closed, gets the claims sweep's acts on that issue; anything else is ignored, its reason named. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree).

### `gameright status claims-sweep`

Sweep a repo's claim-carrying issues once, judging each through the claims ledger: the claimed label reconciled to the live claims, a lapsed claim's pool return named on its issue, a collision named with both claimants and lifted when it clears. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree). A tree without the settings file sweeps under the default settings.
- `--dry-run` (flag) — Print what the sweep would do and change nothing: no comments, no labels.

### `gameright status closure-sweep`

The close-time sweep for one issue (--repo owner/name, --issue N): open linked issues and PRs, un-ingested sets, un-presented cases, carved-out limits. Non-empty names the close a waiver. Reads only.

Arguments:

- `--repo` (option, str) — The board the issue stands on (owner/name). Required: a sweep's target is never guessed from the configured pool.
- `--issue` (option, int) — The issue number the sweep answers for.

### `gameright status cluster-report`

The Refactorer constitution's per-cluster report format, as data: print the report skeleton (the change and its job id, every file cut with its bytes before and after, the changelog entry's path, what still stands over the floor, the next job the punch list names, the rough edges), or with --check validate a filled report against the format and the tree's own job table.

Arguments:

- `--root` (option, str) — Tree to check (default: the project tree the working directory is in).
- `--job` (option, str) — Stamp this job id (from the tree's constitution table) into the emitted skeleton.
- `--check` (option, str) — Validate the filled report at this path instead of emitting the skeleton.

### `gameright status decisions-check`

Verify the open-decisions register (--register PATH, or the decisions: path in design/status.yaml, or open-decisions.md): a Decided entry must carry its citation; an Open entry whose subject stands decided is stale. An unread register is unverified, never a pass. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --register names the register directly.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its decisions: path wins over the top-level one. Unused when --register names the register directly.
- `--register` (option, str) — The open-decisions register to verify, named directly: overrides the configured decisions: path and the open-decisions.md default, and the config is not loaded at all.
- `--issue` (option, str, repeatable) — Answer for one proposed decision card instead of verifying the whole register: the issue it names, as owner/repo#N; repeatable, one verdict per card.

### `gameright status dispatch`

Render the brief for one dispatch record (--entry PATH): its authority quote resolves verbatim against its cited source before the brief prints. An own-direction entry renders labelled; an unresolved quote refuses — no brief exists. Reads only.

Arguments:

- `--entry` (option, str) — The dispatch entry file to render (its path, as given). File citations in the entry resolve against the tree that holds its store.
- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Used for file citations when the entry does not stand in a dispatch.d store.

### `gameright status dispatch-check`

Verify the dispatch store (--store, the dispatch: path, or dispatch.d at the root): every entry's authority quote resolves verbatim; the gates half compares each entry's named gates with the registry. An unread store or source is unverified, never a pass. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly; the config still resolves the registry path unless --registry is given.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its dispatch: and gates: paths win over the top-level ones.
- `--store` (option, str) — The dispatch store directory to verify, named directly: overrides the configured dispatch: path and the dispatch.d default.
- `--registry` (option, str) — The approval-gates registry the gates half compares against, named directly: overrides the configured gates: path and the gates.md default.

### `gameright status figures-check`

Verify a filing's claimed counts against the record files they claim about: the counts the sources (--source PATH, repeatable) actually contain — a registry's entries and totals, a table's rows and column sums, a verdict line's labelled count — each with its file and line, the claimed figures (--claims PATH) beside them, disagreements flagged. An unread or figureless source is unverified. Reads only.

Arguments:

- `--source` (option, str, repeatable) — A source record file whose figures the run extracts: a JSON registry or a markdown record (tables, verdict lines); repeatable.
- `--claims` (option, str) — The filing's claimed figures, one per line as '<name> = <figure>' (or '<file> :: <name> = <figure>' naming the figure in one source): each is printed beside the extracted figure it names, and disagreements are flagged. Without it, the run prints the extracted figures alone.

### `gameright status friction-scrape`

The friction scrape's ledger: name the pool entries no scrape has dispositioned (--pool against --state's consumed set), or record dispositions (--record, --run); consumption hides an entry from the other path. The append hook fires on the --fired set. Writes only on the acts.

Arguments:

- `--pool` (option, str, required) — The friction pool: the house file the desks append entries to, read fresh.
- `--state` (option, str, required) — The consumed-set state file: the headings of entries a scrape has dispositioned, in its run sections. Absent means nothing consumed yet; the consume act creates it.
- `--fired` (option, str) — The append hook's fired-set file (a JSON list of headings): the read names the fire set — pending entries not yet in it — beside the pending set.
- `--record-fired` (flag) — Record this run's fire set into the fired-set file. The hook's real runs pass it; a dry run never does, so a dry run consumes no detection.
- `--record` (option, str, repeatable) — A disposition to record in the consumed set: HEADING — NOTE, the heading verbatim from the pool. Repeatable. With --run, the run is the consume act and no pending read prints.
- `--run` (option, str) — The consume act's run label: the state file's new section heading (e.g. "2026-12-15 scrape (append trigger)"). Required with --record.

### `gameright status gate-check`

The dispatch-time consultation of the approval-gates registry (issue #1043): read the registry (--registry, the gates: path, or gates.md) fresh and judge one act, stated in stated scope terms (--term, repeatable; --act names it for the record), against it. A standing gate whose Scope field's terms meet the act's blocks, named with its release condition; a gate whose coverage the terms cannot settle stands in the residue, named for a person's call (INFO, state=residue — neither blocked nor cleared); a released gate over the act's ground is named as a fact. An act stating no terms is refused, and an unread registry is unverified, never a clearance. The check releases nothing, edits nothing, and dispatches nothing. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.
- `--registry` (option, str) — The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.
- `--act` (option, str) — The act about to be dispatched, named in one line for the record (its scope is stated by --term; this line states nothing).
- `--term` (option, str, repeatable) — One stated scope term of the act (repeatable): matched exactly — case-folded, whitespace squeezed — against each gate's Scope field terms. At least one term is required; an act stating no terms cannot be checked.

### `gameright status gates-check`

Verify the Author's approval-gates registry: the registry (--registry, the gates: path, or gates.md) read fresh. Every entry must carry its held work, its gate and a state; a RELEASED gate must cite its releasing event. An unread registry is unverified. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.
- `--registry` (option, str) — The approval-gates registry to verify, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.

### `gameright status gauges-check`

Cross-check the watched repos' roadmap gauges: each repo's committed roadmap-badge.json against the packet's recomputed figures — a divergence is named with both figures, failing the run; an unreadable badge leaves the gauge UNMEASURED. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and read source. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status generate`

The Status Update flow's second request (issue #961): compose the report from populate's staging file and the caller's notables file (JSON, per-repo separated) and write it as an editable file under status-flow/. Moves no watermark.

Arguments:

- `--root` (option, str) — The watching tree: holds the status-flow/ staging file populate wrote (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): names the staging file to compose from — staging-<requester>.json, populated for that same requester.
- `--notables` (option, str) — The caller's notables file: JSON, {"repos": {"owner/name": ["<bullet>", ...]}} — the notable work per repo, written from the PR report files populate produced. Without it the report composes with no Notable Work sections.
- `--out` (option, str) — Where the composed report is written (default: status-flow/report-<requester>.md in the watching tree).

### `gameright status issue-event`

Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): an issue opened or edited, or a comment created, gets the sorter's per-issue pass; anything else is ignored, its reason named. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).

### `gameright status issue-route`

Route a batch selected on the derived axes (--row, --door, --state, --desk, --needs) to a desk (--to-desk): the membership prints first, and only --execute posts the /route statement and moves the desk: label. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo to route on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).
- `--row` (option, str) — Select on the derived row (a code-map row slug, e.g. smoke): the derivation record first, the row: cache label second.
- `--door` (option, str) — Select on a door (design/routes.yaml), by its exception or its systems join.
- `--state` (option, str) — Select on the derived state (the consolidated vocabulary: blocked, needs-design-decision, awaiting-verdict, waiting-external, claimed, audit, blind, buildable).
- `--desk` (option, str) — Select on the current desk: label.
- `--needs` (option, str) — Select on a needs: label (e.g. gpu).
- `--to-desk` (option, str) — The destination desk the batch is routed to. Required: a route's target is never guessed.
- `--execute` (flag) — Perform the route (default: dry run — membership printed, nothing posted).

### `gameright status issue-sort`

Sort a repo's open issues once, judging each through the rows check's own read: the row: label cache reconciled to the derivation record, the settings' default desk applied where no desk stands, each act and the suggested row named in a sort comment. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo to sort, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree). A tree without the settings file sorts under the empty settings.
- `--dry-run` (flag) — Print what the sorter would do and change nothing: no comments, no labels.

### `gameright status lag-check`

Read the lag stamps on the surfaces named with --surface PATH (repeatable): each carries a stamp line naming its last reconciliation, its basis, and its bound; the run names each surface fresh, stale, unstamped or malformed. Reads only.

Arguments:

- `--surface` (option, str, repeatable) — A hand-kept surface whose lag stamp the run reads; repeatable. A relative path stands on the working directory.

### `gameright status landing-check`

Run the tree's checks before a PR opens: PASS, or MISS with the fix verbatim. The set is the tree's declaration (--config, the landing: path, or design/landing.yaml); what cannot run is named unrunnable, never skipped. --issue adds the roadmap-coverage warning.

Arguments:

- `--root` (option, str) — The tree the declared checks run in: holds design/status.yaml (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.
- `--config` (option, str) — The landing declaration to run, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.
- `--issue` (option, int) — The issue this build lands: the gate also reads the tree's roadmap (design/roadmap.yaml) for the issue's coverage and prints a warning — never a miss — when no roadmap item cites it, or when the citing item's stored status is planned over a build that exists. Without it, no issue read runs and the verdict is unchanged.

### `gameright status landing-receipt`

Assemble the standard landing receipt for one PR or a set (issue #1041) from live reads through gh: the PR read, its head's whole check-runs read, one read per issue the PR's record links, and the head branch's standing — composed with pr-verify's own verdict over the same reads, every fact traced to its read and a fact no read settles named unsettled. Judges nothing, writes nothing. Reads only.

Arguments:

- `--pr` (option, str, repeatable) — A PR to receipt: NNN (its repo is --repo's) or OWNER/REPO#NNN; repeatable — a set assembles one receipt per PR in one run.
- `--repo` (option, str) — The repo (OWNER/REPO) a bare --pr number belongs to. A --pr in OWNER/REPO#NNN form names its own repo and wins.

### `gameright status mechanism-check`

Gate the driver checkpoint's next steps on live mechanisms (R6): every mechanism a step names is resolved against its substrate. A mechanism-less step is a defect; a spent or absent reference is named; an unverifiable mechanism is unverified, never standing. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path, and its mechanism substrates. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status orient`

Serve the tree's orientation bundle — version, landing checks, prove rules, rulings — each from its declared source. An undeclared source is a named absence, an unreadable one fails the run, a tree declaring none refused. --json prints it. Reads only.

Arguments:

- `--root` (option, str) — The tree to orient by (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.
- `--config` (option, str) — The landing declaration to read, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.
- `--path` (option, str, repeatable) — A file the work touches, tree-relative: the rulings section serves the standing rulings governing the named paths and surfaces, ranked most specific first. Repeatable. With neither --path nor --surface, it serves the whole tree's governing set.
- `--surface` (option, str, repeatable) — A surface the work touches, as the rulings record states it: issue:<n>, command:<words> or skill:<name>. Repeatable; joins --path in scoping the rulings section.
- `--json` (flag) — Print the bundle as JSON instead of the prose rendering — the machine form a packet assembly embeds.

### `gameright status packet`

Poll the watched repos and write one status packet, windowed per requester since its last run.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and output mode — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.
- `--mode` (option, str) — Output mode for this run, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.
- `--read` (option, str) — Roadmap read source for this run, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub, so a stale or missing local checkout cannot freeze the numbers; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.
- `--dry-run` (flag) — Build the packet and print the summary, but write nothing: no packet file, no watermark movement.

### `gameright status populate`

The Status Update flow's first request (issue #961): perform the packet read, advance the watermarks to each repo's read finish, and write the staging file plus one PR report file per tracked repo under status-flow/.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml, the watermark state, and the status-flow/ output (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint path — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.
- `--mode` (option, str) — Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.
- `--read` (option, str) — Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.
- `--dry-run` (flag) — Build the staging and print the summary, but write nothing: no flow files, no watermark movement.

### `gameright status pr-sweep`

Sweep a repo's open PRs for the ones that cannot verify themselves: a non-draft head at zero judged runs past grace, or a head message carrying a CI-suppression directive, earns a block comment and the block label; a stalled conflicted or unverifiable head is named cure-ready; blocks lift on a settled-green head. Settings: .github/pr-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).

Arguments:

- `--repo` (option, str) — The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).
- `--root` (option, str) — The tree the sweep's settings stand in: .github/pr-sweep.yml under it (default: the working directory's tree). A tree without the file sweeps under the default settings.
- `--dry-run` (flag) — Print what the sweep would do and change nothing: no comments, no labels.

### `gameright status pr-verify`

A PR's merge verdict: the canonical check-runs read (--check-runs) judged by the fixed rules — settled runs only, failures dominating, an empty read is no state — with the PR read (--pr-read), a merged one making the landing verdict. With --serve URL, the serve's composition instead (no GitHub API spent, issue #1698). With no door named, the door derives from the surface's chain enrollment (issue #1812): the chain's composition where a standing serve answers, else the file form's over the handed reads; the outcome in the fields as enrollment. On a red verdict, each failing judged check prints its conclusion and the source's fail reason, or a reason-unavailable line where it has none (issue #1842); other verdicts print none. Reads only.

Arguments:

- `--check-runs` (option, str) — A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list; the connector's envelope is unwrapped one level).
- `--pr-read` (option, str) — A file holding the pull-request read (JSON, the pull_request_read shape) whose state, merge instant and mergeable_state the verdict judges from; without it mergeability stands unread and nothing certifies.
- `--issue-read` (option, str) — A file holding the closing issue's read (JSON), judged only when the PR read stands merged: the landing's issue half. Without it that half stands unread, named on the verdict.
- `--serve` (option, str) — The signal serve's URL: ask it for the verdict composed from the journal (issue #1698), instead of handing reads. Names its PR with --repo and --pr. Omit it and the door is derived from the surface's enrollment in the chain (issue #1812) whenever the ask names --repo/--pr or names nothing.
- `--repo` (option, str) — The repo the serve form names, OWNER/REPO.
- `--pr` (option, str) — The PR number the serve form names.
- `--issue` (option, str) — The closing issue number the serve form names, judged only for a landing.

### `gameright status receipts-check`

Check a receipts batch's coverage against its board: every merge on the named repo(s) in the window (--since to --until, read through gh) must appear in the batch (--batch PATH, or - for stdin) in the checkable form. An unread board leaves the run unverified, never complete. Reads only.

Arguments:

- `--repo` (option, str, repeatable) — The board whose merges the batch must cover (owner/name); repeatable.
- `--batch` (option, str) — The receipts batch to check: a file path, or - to read the batch from stdin.
- `--since` (option, str) — The window's opening instant (ISO; a merge at exactly this instant is in the window). A desk's receipts cron passes its last successful send.
- `--until` (option, str) — The window's closing instant (ISO, inclusive; default: the run's instant).

### `gameright status receipts-draft`

Draft the receipts batch's skeleton for the window (--window to --until) from the named board(s): one block per landing (PR, merge sha, issue, branch standing, the final head's check counts), outcome lines left as slots. Reads only.

Arguments:

- `--repo` (option, str, repeatable) — The board whose window the draft answers for (owner/name); repeatable.
- `--window` (option, str) — The window's opening instant (ISO; a landing at exactly this instant is in the window). A desk's receipts cron passes its last successful send.
- `--until` (option, str) — The window's closing instant (ISO, inclusive; default: the run's instant).

### `gameright status record-append`

Append a dated entry to an agent record file and maintain its index (issue #1049): the entry (--title under the calendar date of --at, an ISO 8601 instant) is filed as a block in the file's standing format and its line written or refreshed in the index — a separate file (INDEX.md beside the record by default) or a section of the record itself, the format stated by --config (a TOML file: heading and index_line templates, one index placement), never by code. Append-only and safe to re-run: an entry is its date and title, a standing block is never rewritten, a standing index line is refreshed in place, and a target whose standing form the format cannot match is refused in plain words, its bytes untouched.

Arguments:

- `--file` (option, str) — The record file the entry is appended to; created when it does not stand, in a directory that does.
- `--title` (option, str) — The entry's title: with the --at date, the entry's whole identity — a re-run under the same pair appends nothing.
- `--entry` (option, str) — The entry's text, filed exactly as handed (taken line-wise, edge blank lines trimmed). Name it once: this or --entry-file.
- `--entry-file` (option, str) — A file holding the entry's text; the other form of --entry.
- `--at` (option, str) — The entry's timestamp, an ISO 8601 instant; its calendar date, read in its own offset, dates the entry (default: the current UTC instant).
- `--config` (option, str) — The record file's format config (TOML): heading and index_line templates naming {date} and {title} (either also {timestamp}), and at most one of index_file / index_heading. No config stands on the stated defaults.

### `gameright status report`

Generate the packet and render the status report: the packet's clocks, Active Work from the driver checkpoint, and the Progress lines; the only hand-written input is the bullets file the config names.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml, the watermark state, and the packet output (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its deadlines, and its checkpoint/bullets paths — and its own watermarks, so one agent's pull never consumes another's delta. An unconfigured name watches the default pool under its own watermarks.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.
- `--mode` (option, str) — Output mode for the generated packet, overriding the profile's: rolling keeps one status-packet.json holding the latest run; archive keeps one stamped file per run under status-packets/.
- `--read` (option, str) — Roadmap read source for the generated packet, overriding the profile's and the config's: checkout reads each repo's design/roadmap.yaml from the local checkout named in design/status.yaml (checkouts:); github reads it from the repo's default branch on GitHub; db reads the signal domain's prepared views on PostgreSQL (issue #1845) — a db read that cannot answer fails named and never falls back to a stamp.

### `gameright status rows-check`

Compare every open issue's row: label with its derivation record's row, on every watched board, naming each mismatch — disagreement, record without label, label without record, second label, undeclared row. An unread board is unverified, never clean. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in).
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool. An unconfigured name watches the default pool.
- `--repo` (option, str, repeatable) — Watch this repo (owner/name) instead of the configured pool; repeatable.

### `gameright status scripture-check`

Verify the ruling records' quoted spans against their cited sources: a span the source does not carry, a span standing in a longer sentence, or a record with no cited span. An unread surface is unverified, never a pass. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --surface names the surfaces directly.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: and decisions: paths win over the top-level ones. Unused when --surface names the surfaces directly.
- `--surface` (option, str, repeatable) — A ruling-record surface to verify, named directly: repeatable, and the config is not loaded at all. Without it, the surfaces are the gates registry, the decisions register, and MEMORY.md at the home directory.
- `--sources` (option, str, repeatable) — A directory cited sources resolve against, after the citing surface's own directory and before the home directory; repeatable.

### `gameright status seat-span`

Record one seat's cycle as phase spans (issue #1480): setup, survey, build, the Prove leg's two halves as separate figures (--prove-cheap the local gates, --prove-heavy-local a heavy suite run locally), CI wait, re-gates and landing, appended to the seat-span store (--store, the seat_spans: path, or seat-spans.d at the root). One record per seat: a seat that already stands refuses, first writing stands.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.
- `--store` (option, str) — The seat-span store directory, named directly: overrides the configured seat_spans: path and the seat-spans.d default.
- `--seat` (option, str, required) — The seat's own id, as it claimed and emitted under; it names the record's file, so a plain id (letters, digits, '.', '_' or '-').
- `--repo` (option, str, required) — The repo the cycle carried (owner/name).
- `--issue` (option, str, required) — The issue number the cycle carried.
- `--size` (option, str, required) — The build's size class: small (a form change, a toggle, a label cure — the class the acceptance's median is stated over) or large (an honestly big build).
- `--date` (option, str) — The landing's date, YYYY-MM-DD (default: today, UTC).
- `--contention` (option, str) — The pool state the cycle ran under, in the seat's own short words (the seats it shared the machine with, or that it ran alone).
- `--setup` (option, int, required) — Setup span, whole seconds: the tree, the worktree and the environment, ready to build.
- `--survey` (option, int, required) — Survey span, whole seconds: Gather and Understand — the reads the build stood on.
- `--build` (option, int, required) — Build span, whole seconds: Implement — the writing.
- `--prove-cheap` (option, int, required) — The Prove leg's cheap half, whole seconds: the local gates in the seat's own tree.
- `--prove-heavy-local` (option, int, required) — The Prove leg's heavy half run locally, whole seconds: a suite-scale run on this machine instead of the board — stated apart from the cheap half, never folded into it.
- `--ci-wait` (option, int, required) — CI wait, whole seconds: the heavy half on the board, PR open to settled.
- `--regates` (option, int, required) — How many times the seat re-gated against a moved main.
- `--landing` (option, int, required) — Landing span, whole seconds: the landing act itself — merge, release, receipt, pickup.

### `gameright status seat-table`

Render the seat-span store as the phase table (issue #1480): one row per recorded seat with its spans, and the medians under it — the whole store's, and the small builds' own against the acceptance's 30 minutes. A record the table cannot parse fails the read and names its file. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.
- `--store` (option, str) — The seat-span store directory to render, named directly: overrides the configured seat_spans: path and the seat-spans.d default.

### `gameright status signal`

The go-signal for gated work, or its refusal: every gate naming the work (--work) must stand RELEASED with its releasing event cited, or carry a cited Override — a WAITING or PARKED gate refuses, as does a defective registry. Reads only.

Arguments:

- `--kind` (option, str) — The signal's kind: settled-build, release, shoot, send, or publish — the go-signals the registry's header names.
- `--work` (option, str) — The work the signal releases, named as the registry's entries name it: matched against every gate's title and held work.
- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path and signal: mode win over the top-level ones. Unused when --registry names the registry directly.
- `--registry` (option, str) — The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.
- `--mode` (option, str) — The gate's mode for this run: shadow (advise, pass either way) or binding (the printed text is the signal; a refusal fails). Wins over the configured signal: mode; undeclared everywhere, the run is shadow.

### `gameright status source-check`

Verify a decision document's checkable factual claims against their live sources: the claims (--claims PATH), one per line in their stated forms — a PyPI package's existence and version (and the family under its stem), a domain's registration state read by RDAP, a GitHub handle's existence, a count re-run under the method the claim itself states, a quotation read at its source — each reported verified, refuted (with the deciding read), or unverifiable (with its reason). Reads only.

Arguments:

- `--claims` (option, str) — The document's checkable claims, one per line in their stated forms ('pypi: package = <name>, version = <v>', 'domain: name = <domain>, state = registered', 'count: value = <n>, roots = <path> ...', 'quote: source = <path>, text = <span>', and the rest of the classes docs/status.md states). A line in no stated form is a malformed claim, named with its line.
- `--document` (option, str) — The decision document the claims were drawn from: named in the run's provenance, not itself read for claims.

### `gameright status verify-check`

Verify the evidence records behind map-moving claims in the named sources: each claim must carry its evidence block; a re-readable substrate is re-read and compared, an unreadable one leaves it unresolved. No claims: unverified, never a vacuous pass. Reads only.

Arguments:

- `--root` (option, str) — The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the sources when --claims names them directly; file substrates still resolve against it.
- `--requester` (option, str) — Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims: list wins over the top-level one. Unused when --claims names the sources directly.
- `--claims` (option, str, repeatable) — A claims source to verify, named directly (a receipts batch, the checkpoint, any file carrying claims); repeatable. Overrides the configured claims: list, and the config is not loaded at all.

## flow — The declared job cycle: GUIP steps as data — declare, toggle, and check the pipeline before it runs.

### `gameright flow about`

Describe the flow phase group and list its commands.

Arguments: none.

### `gameright flow check`

Read the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) and judge its coherence before anything runs: PASS with the assembled plan — each step's owner, kind, language, and every need beside its source, skipped steps named as recorded absences — or a plain-words refusal naming every defect. No declaration is unverified, never a pass. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it. The check runs no step and writes nothing.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.

### `gameright flow gather`

Run the declared pipeline's gather step once, under its selected arm, and write the run record (flow-runs/<run-id>/): the assembly arm derives its targets from the task and assembles the packet deterministically; the agent arm assigns the step's language and completes when the session's packet is deposited (--packet FILE) at the contracted path. A disabled gather is recorded as skipped; an arm that cannot complete records a failed step — never a fabricated packet. Local only: it executes a step and writes the record, and MCP refuses it.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: variants: {step: variant} and arms: {gather: assembly|agent}, selecting the step's language variant and the gather arm over the declaration's own — the benchmark arm's data form. The run names every selection it applied.
- `--task` (option, str) — The task the run exists for — the run's seed, in words: the gather derives its targets from it. A continuing run (--run) may omit it: the record carries its task.
- `--task-file` (option, str) — A file holding the task text, read instead of --task.
- `--run` (option, str) — The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting agent gather is completed by naming its run with --packet), or start a new run under the id. Default: a fresh id from the instant.
- `--packet` (option, str) — Agent arm only: the packet file the agent session produced, deposited as the run's packet artefact and validated against the step's contract (present at the contracted path, non-empty).

### `gameright flow implement`

Run the declared pipeline's implement step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the understand's approach standing in the record, or — with understand off — the recorded absence, with the task and the packet as the whole brief) with the step awaiting; the completing invocation deposits the session's diff (--diff FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled implement is recorded as skipped. One exception to the terminal-state rule: when the run's prove step stands done with a FAIL verdict over a diff that stood, this command opens the run's one corrective edit — the implement step's re-entry as attempt 2 under the same run, the failed verdicts among its inputs, the correction its own act in the record; a second failure is terminal. Local only: it executes a step and writes the record, and MCP refuses it.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.
- `--task` (option, str) — The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.
- `--task-file` (option, str) — A file holding the task text, read instead of --task.
- `--run` (option, str) — The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting implement is completed by naming its run with --diff), or start a new run under the id. Default: a fresh id from the instant.
- `--diff` (option, str) — The diff file the agent session produced, deposited as the run's diff artefact and validated against the step's contract (present at the contracted path, non-empty).

### `gameright flow prove`

Run the declared pipeline's prove step once and write the run record (flow-runs/<run-id>/): the step is a harness step binding directly to the prove-cases machinery — selection by the change read out of the run's diff artefact (a baseline capture over every live case when the diff stands as a recorded absence), the selected cases run through the shipped runner, and the verdicts artefact (verdicts.md) is read back from the tree's verdict ledger with the coverage read's four zeros, sealed into the record with the outcome (PASS, FAIL with its failure classes, or UNPROVED). The interim prove-umbrella binding runs the prove umbrella over the working tree. Verdicts the runner cannot record record a failed step instead; a disabled prove is recorded as skipped and the run ends unproved. After a corrective re-entry (the implement step's attempt 2, opened by a FAIL verdict), this command runs the rerun as prove attempt 2 over the corrected diff, its verdicts at verdicts.2.md; a second FAIL is terminal for the run. Local only: it executes a step and writes the record, and MCP refuses it.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.
- `--task` (option, str) — The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.
- `--task-file` (option, str) — A file holding the task text, read instead of --task.
- `--run` (option, str) — The run's id: the run stands under flow-runs/<id>/ — continue that run (its gather, understand and implement steps stand in its record), or start a new run under the id. Default: a fresh id from the instant.
- `--timeout` (option, int, default 120) — Seconds allowed per prove case (default 120).

### `gameright flow review`

Seat the review of a run's built diff under the opposite-route rule (issue #746): the reviewer is chosen from the profiles the tree declares under boot.profiles in design/routes.yaml by route distance from the builder (--builder, a declared profile) — the farthest seat wins, the seat and its reason are stated on the run's record, and a roster naming no profile but the builder seats the builder under the named same-engine disposition, never a silent fallback. The review runs under the assignment-and-deposit contract the steps run under: the first invocation seats the reviewer and records the assignment (the verdict at flow-runs/<id>/review.md); the completing invocation (--verdict FILE) deposits the review, read under the verdict grammar — APPROVE on the first line, or a patch. Writes the run record.

Arguments:

- `--root` (option, str) — The tree whose run is reviewed (default: the project tree the working directory is in).
- `--task` (option, str) — The task the run exists for. Optional: a named task must match the run's recorded task, or the review is refused — a run is one task's run.
- `--task-file` (option, str) — A file holding the task text, read instead of --task.
- `--run` (option, str) — The run's id (required): the run stands under flow-runs/<id>/, its implement step's sealed diff the review's input. A review never starts a run.
- `--builder` (option, str) — The declared profile that built the run's diff: the seat is chosen against its declared route. Seating names it; a completing invocation may omit it when the seat already stands.
- `--verdict` (option, str) — The review file the reviewer session produced: deposited at the contracted path (flow-runs/<id>/review.md) and read under the verdict grammar — APPROVE on the first line, or a patch.

### `gameright flow steps`

Render the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) as the pipeline view: every step in declaration order with its owner, kind, language, needs with their sources, and produces — skipped steps shown as skipped. The same coherence read as flow check; a defective declaration renders its defects instead. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.

### `gameright flow understand`

Run the declared pipeline's understand step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the gather's packet standing in the record, or the recorded absence with gather off) with the step awaiting; the completing invocation deposits the session's approach (--approach FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled understand is recorded as skipped. Local only: it executes a step and writes the record, and MCP refuses it.

Arguments:

- `--root` (option, str) — The tree whose pipeline is declared (default: the project tree the working directory is in).
- `--config` (option, str) — The flow declaration to read, named directly: overrides the design/flow.yaml default.
- `--experiment` (option, str) — An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.
- `--task` (option, str) — The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.
- `--task-file` (option, str) — A file holding the task text, read instead of --task.
- `--run` (option, str) — The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting understand is completed by naming its run with --approach), or start a new run under the id. Default: a fresh id from the instant.
- `--approach` (option, str) — The approach file the agent session produced, deposited as the run's approach artefact and validated against the step's contract (present at the contracted path, non-empty).

## watch — The PR watcher: register a PR and receive one event when its CI settles green or red, instead of polling.

### `gameright watch about`

Describe the watch phase group and list its commands.

Arguments: none.

### `gameright watch label-check`

Read one registered PR's claimed changelog labels against the live chain, from a checkout of its branch (--checkout DIR standing on that branch), and fire the named transition — 'entry label stale: the chain moved' — into the sink (--sink) when a landing ahead of the PR has taken a label its entry claims. The staleness read derives through the landing step's own plan (doc changelog land's machinery, anchored at --base-ref, default origin/main): the name reported stale is the name the landing step assigns. Claimed names only: an entry under the versionless working name (next-<slug>.md) claims no number, so the chain can take nothing from it and the condition has nothing to fire on — it retires with the claimed form. Surface and trigger only: the correction is the landing step's and the reconcile act's, never the watcher's; this command renames, merges and pushes nothing. The transition dedups per (repo, PR, head, condition): a re-read at the same head fires nothing, a new head fires again. Writes the watch state (--state) and the sink.

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The registered PR whose claimed labels to read.
- `--checkout` (option, str) — A checkout of the PR's branch, standing on that branch.
- `--base-ref` (option, str) — The ref the live chain is read from (default: origin/main) — the base the landing step judges against.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file to append the fired transition to (JSON lines).

### `gameright watch list`

List the PR watcher's standing registrations and how many settled transitions stand fired on record, read from the watch state (--state). Reads only.

Arguments:

- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).

### `gameright watch queue`

The landing queue (issue #745): state the order the repo's registered PRs land in, from saved reads — one check-runs read per PR in --reads DIR (named pr-<N>-check-runs.json, an optional saved PR read beside it as pr-<N>-read.json, the Actions form's names) and the base branch's own check-runs read at --main-read FILE. Ready landings (settled green, mergeable clean) are taken one at a time in registration order: exactly one is named next, and every standing behind it is provisional, re-read after that landing lands, because a landing moves the base the later standings were earned against. A PR that is not ready is named with its standing and its remedy and blocks nothing. A red is attributed before it is taxed: a failing run that also fails on the base branch's settled head is red on main too, and is carried to the repo's one standing residuals item in the watch state instead of being taxed to the PR that met it; a carried run clears from the item when a later settled read of the base branch no longer fails it — the fix landed forward. The reads are judged through the same verdict core as the reconciler, so the settled events they fire are the watcher's own. The queue merges and pushes nothing: it states the order and the attribution. Writes the watch state (--state) and the sink (--sink).

Arguments:

- `--repo` (option, str) — The repo whose landing queue to state, as OWNER/REPO.
- `--reads` (option, str) — A directory holding one saved check-runs read per registered PR (pr-<N>-check-runs.json) and, where the desk saved one, its PR read (pr-<N>-read.json). A PR with no read in the directory stands unknown, named as such.
- `--main-read` (option, str) — A file holding the base branch's check-runs read (the get_check_runs shape) at its current head: its settled standing attributes the PRs' reds and folds into the residuals item. Without it, the last settled main standing on record is used and named as such.
- `--destination` (option, str) — Where the residuals transitions go (default: the earliest registered destination for the repo).
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file to append settled events to (JSON lines).

### `gameright watch reconcile`

The watcher's fallback: judge one saved check-runs read (--check-runs FILE, the canonical get_check_runs output) for one registered PR (--repo, --pr) through the same verdict core the webhook path uses, and append any settled event to the sink (--sink). For a missed delivery or a down endpoint, on the desk's own slow cadence — no part of the watcher polls. With --pr-read FILE (a saved pull-request read for the same PR), the read's mergeable state rides the event record beside the verdict, and a settled-green PR standing conflicting fires its own named transition — 'green, unmergeable: main moved' — the reconciler's trigger (watch reconcile-act), with the remedy on the event. With --base-fact FILE (a saved base fact for the same PR: {head_sha, base_head, merge_base}, the host's compare read in the watcher's own shape), a settled red whose only failing check is the generated-surfaces job fires its own named transition — 'red, generated stale: main moved' — when the fact shows the base moved under the head, the same trigger in its generated form. The PR read's mergeable state also completes the waiting-conflicted condition for its head: a conflicting PR whose checks have not settled fires its own named transition — 'waiting, conflicted: main moved' — the same trigger in its waiting form, judged whether the read settles or not. A read that settles nothing new (unsettled, or its verdict already fired) fires nothing and says so. Writes the watch state (--state) and the sink.

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The registered PR the read belongs to.
- `--check-runs` (option, str) — A file holding the check-runs read (JSON, the get_check_runs shape: a check_runs list).
- `--pr-read` (option, str) — A file holding the pull-request read (JSON, the pull_request_read shape) whose mergeable_state judges the event's mergeable field; without it the field stands unknown.
- `--base-fact` (option, str) — A file holding the base fact (JSON: {head_sha, base_head, merge_base} — the head's standing sha, the base branch's standing head, and the head's merge-base with the base, from the host's compare read); without it the generated-stale condition cannot complete.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file to append settled events to (JSON lines).

### `gameright watch reconcile-act`

The watcher's hands: perform the reconciliation a named transition triggers, for one registered PR (--repo, --pr) from a saved pull-request read (--pr-read FILE) over a checkout of its branch (--checkout DIR). On a settled-green PR standing conflicting because the base moved: merge the base branch in, re-derive the baselines at landing through the checks' own saves with --landing-with naming the incoming side, correct a claimed changelog label the chain has taken (the corrections read from the landing step's own plan), push, and record the act on the PR with its evidence — the routine case never reaches a human. On a settled-red PR failing only the generated-surfaces check with the base moved under it (the generated-stale transition), the same hands serve a clean or conflicting PR: the registry surfaces are regenerated over the merged tree on every such act, and the composed tree is read by the verify read (setup verify) before anything pushes — a tree that still stands stale pushes nothing and flags what the read names. On a PR still waiting on its checks standing conflicting (the waiting-conflicted transition), the same hands serve the conflicting PR in the same course — merge in, regenerate, re-derive, verify, push — and a content conflict the merge cannot take cleanly flags to the holder, so the holder is woken with the conflict named either way. A flag fires only for a valid issue: a content conflict the merge cannot take cleanly, a baseline recomputation beyond measured growth, a composed tree still stale after regeneration, or repeated reconciliation failure on the same PR; checks red on the reconciled tree flag where they settle. Writes the watch state (--state) and the sink (--sink); pushes the PR's branch.

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The registered PR to reconcile.
- `--checkout` (option, str) — A checkout of the PR's branch, carrying the git identity its commits stand under.
- `--pr-read` (option, str) — A file holding the pull-request read (JSON, the pull_request_read shape) whose mergeable_state and head/base refs the act judges from.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file to append the act's events to (JSON lines).

### `gameright watch reconcile-course`

The stale-PR merge-up and regeneration course (issue #1929): read one PR's board — its head's check runs and every failing check's own lines (annotations and job log) — and speciate its red from those lines, never from a check's name alone, through the standing tools' own staleness vocabulary (the baselines derivation's refusals and banked-record states, the generated surfaces' stale statements, the catalogs check's derived-content payload). When every failing check speciates as the staleness class alone, the course completes the named transition — 'red, staleness alone: main moved' — for the head and the reconcile act serves it unattended in its course form: merge the base branch in, regenerate the generated surfaces, re-derive the baselines at landing record by record, read the composed tree with the verify read, re-prove the failing checks' local forms over the composed tree (the prove triage over the landing range and every board-named failing test re-run), and push — the course's acts recorded on the PR's face. A red that speciates as a build defect, or one no species names, stops the course before any git act, with the stop and the lines read stated on the PR's face; a true merge conflict stops it at the act's own flag, likewise recorded. The course never lands the PR it serves and never cures a defect it meets. An unregistered PR is registered in the act under the course's own destination (watch unregister reverses it). Writes the watch state (--state) and the sink (--sink); pushes the PR's branch.

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The PR to run the course for.
- `--checkout` (option, str) — A checkout of the PR's branch, carrying the git identity its commits stand under.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file to append the course's events to (JSON lines).

### `gameright watch register`

Register a PR with the PR watcher: repo (--repo OWNER/REPO), PR number (--pr) and the event's destination (--destination — the desk, chat or queue that will act on the settled event); --branch records the PR's head branch, the fallback the watcher resolves a delivery by when its payload names no PR. Registration is part of the flow: an agent that opens or takes up a PR registers its watch, and the settled event — green, or red naming the failing runs — goes to the destination exactly once per settled transition. Writes the watch state (--state, or $GAMERIGHT_WATCH_STATE, or the default under the user's state directory).

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The PR number to watch.
- `--destination` (option, str) — Where the settled event goes: the owning desk, chat or queue, named as the destination's consumer names it.
- `--branch` (option, str) — The PR's head branch: the fallback resolution when a delivery's payload names no PR.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).

### `gameright watch serve`

Run the PR watcher's webhook endpoint until stopped: a stdlib HTTP service (--host, --port) that verifies each delivery's signature against the watch secret ($GAMERIGHT_WATCH_SECRET, or --secret-file outside the repo — never the state file, never printed, and the service refuses to start without one), folds check_run/check_suite payloads into the watch state (--state) — pull_request payloads fold their mergeable fact beside the verdict, and a settled-green PR standing conflicting fires its own named transition, as does a conflicting PR no verdict stands fired for (the waiting-conflicted transition) — and appends each settled transition's event record to the sink (--sink, default watch-events.jsonl beside the state). Expose it through a public HTTPS front door (Tailscale Funnel in the documented setup, docs/watch.md) and point the repo's GitHub webhook at it. Local only: it executes a server and writes state and sink, and MCP refuses it.

Arguments:

- `--host` (option, str) — Interface to bind (default: 127.0.0.1 — the front door is the public face).
- `--port` (option, int, default 8765) — Port to listen on (default: 8765).
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).
- `--sink` (option, str) — The event sink file (default: watch-events.jsonl beside the state file).
- `--secret-file` (option, str) — A file holding the webhook secret, read when $GAMERIGHT_WATCH_SECRET is unset. Keep it outside the repo.

### `gameright watch unregister`

Remove a PR's registration from the PR watcher (--repo, --pr): no further events fire for it. A PR that was never registered refuses in plain words. Writes the watch state (--state).

Arguments:

- `--repo` (option, str) — The repo, as OWNER/REPO.
- `--pr` (option, int) — The PR number to stop watching.
- `--state` (option, str) — The watch state file (default: $GAMERIGHT_WATCH_STATE, else watch.json under the user's state directory).

### `gameright watch verdict`

Replay one recorded webhook payload (--payload FILE, --event check_run|check_suite) at the watcher's verdict core over a throwaway state seeded from --repo/--pr, and print what it settles: held, or the event record it fires. The debugging door the fixture tests use; a single delivery rarely carries a whole settled state, so replay a sequence to see the fire. With --signature (the delivery's X-Hub-Signature-256 value), the payload's raw bytes are verified against $GAMERIGHT_WATCH_SECRET first. Writes nothing.

Arguments:

- `--payload` (option, str) — A file holding one recorded webhook payload (JSON).
- `--event` (option, str) — The delivery's event type: check_run or check_suite.
- `--repo` (option, str) — The repo to seed the throwaway registration with, as OWNER/REPO.
- `--pr` (option, int) — The PR number to seed the throwaway registration with.
- `--destination` (option, str) — The seeded registration's destination (default: 'verdict').
- `--signature` (option, str) — The delivery's X-Hub-Signature-256 header value; when given, the payload is verified against $GAMERIGHT_WATCH_SECRET before it is judged.

## sweep — Sweep a repo's public surfaces for a banned text class: enumerate the hits, excise the blocks that stand alone, queue the rest for judgement.

### `gameright sweep about`

Describe the sweep phase group and list its commands.

Arguments: none.

### `gameright sweep read-back`

Verify one published surface against the intended text (issue #1044): fetch the surface (--surface FILE or URL — a repo file, a wiki page, a store page) and diff it line by line against the intended text (--intended FILE, the staging copy the edit was made from). The comparison is literal — universal newlines, whitespace significant, a trailing final newline not itself a line. An exact read-back is a PASS; every differing line is reported with its number and both readings, every line standing in one text with no counterpart in the other is named, and the run is a FAIL: a landing is not verified until its surface reads back as intended. A surface that cannot be fetched is named in the report and the run fails unverified. Read-only — nothing is edited or written; an intended text that cannot be read or stands empty is refused in plain words before any fetch.

Arguments:

- `--surface` (option, str) — The published surface to verify: a file path, or an http(s) URL.
- `--intended` (option, str) — The intended text: the staging copy the edit was made from.

### `gameright sweep retire-act`

Act on the retirement verifier's verdicts (issue #1048): for each named directory, gather the same evidence set and render the same disposition as retire-verify, then hand the verdict — never a bare path — to the actuator. A directory the conjunction passes (safe-to-remove) is removed RECOVERABLY into the trash store (--trash-root, else $GAMERIGHT_TRASH_ROOT, else the house store the standard trash tooling reads): one entry per act with a recorded trash id and an expiry (--expiry-days, default 30), restorable whole by retire-restore until the expiry. Anything else stands, held with its reason. Every act and every hold appends an audit record (what, which evidence, which id) to the store's retire-audit.jsonl. Nothing is ever permanently deleted; expiry ends restorability, not the entry. A run that completes is a PASS however the verdicts fall.

Arguments:

- `paths` (positional, str) — The directories to verify and act on, comma-separated.
- `--main` (option, str) — The main branch name the merged read judges against (default: main).
- `--no-fetch` (flag) — Judge against the refs as they stand; fetch nothing.
- `--consumer-root` (option, str) — Directories whose files are consumer surfaces, comma-separated: config files naming a candidate's path, or records naming it, count as consumer references against it.
- `--process-table` (option, str) — A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, for platforms with no readable process table.
- `--trash-root` (option, str) — The recoverable trash store's root (default: $GAMERIGHT_TRASH_ROOT, else the house trash store).
- `--expiry-days` (option, int, default 30) — Days an entry stays restorable (default: 30, the house convention). Expiry ends restorability only; it deletes nothing.

### `gameright sweep retire-restore`

Restore one directory trashed by retire-act, whole, by its recorded trash id (issue #1048): the entry returns to its original path and the record is marked restored. Refuses in plain words — and audit-records the refusal — when the id names no standing record, the record is already spent, the entry's expiry has passed (an expired entry stands in the store, unrestorable; expiry deletes nothing), its payload is gone, or the original path stands occupied. The store is --trash-root, else $GAMERIGHT_TRASH_ROOT, else the house trash store.

Arguments:

- `id` (positional, str) — The trash id retire-act recorded for the entry.
- `--trash-root` (option, str) — The recoverable trash store's root (default: $GAMERIGHT_TRASH_ROOT, else the house trash store).

### `gameright sweep retire-verify`

Verify worktrees and working directories for retirement (issue #1047): for each named directory, gather the full evidence set — git state (clean/dirty, branch, HEAD), whether its commits stand in the repo's main (--main, default main), unpushed commits, open PRs on its branch (through gh), live-process references, and consumer references across the config surfaces --consumer-root names — and render a disposition from the fixed table: safe-to-remove, holds-unmerged-work, or disqualified, with the reason. A directory whose state cannot be read is a hold, never a guess. The verifier only verifies: it removes nothing (the actuator is issue #1048). Origin refs are fetched (metadata only) unless --no-fetch; the process table is read from /proc where it stands, or from --process-table (pid<TAB>cwd<TAB>command line rows) — where no table can be read, every directory holds.

Arguments:

- `paths` (positional, str) — The directories to verify, comma-separated.
- `--main` (option, str) — The main branch name the merged read judges against (default: main).
- `--no-fetch` (flag) — Judge against the refs as they stand; fetch nothing.
- `--consumer-root` (option, str) — Directories whose files are consumer surfaces, comma-separated: config files naming a candidate's path, or records naming it, count as consumer references against it.
- `--process-table` (option, str) — A process table file (pid<TAB>cwd<TAB>command line, one row per process) to judge live-process references from, for platforms with no readable process table.

### `gameright sweep stale`

Sweep named surfaces for retired terms (issue #1044): the retired-terms list (--terms FILE — one term per line, verbatim; blank lines declare nothing and a term listed twice is one term; matching is literal and case-sensitive, the list carrying its variants explicitly, in the pattern corpus's discipline) against every named surface (--surface FILE or URL, repeatable — repo files, wiki pages, fetched public pages). Every standing occurrence is reported with its surface and line; a clean set is a PASS, any standing occurrence a FAIL. A surface that cannot be fetched is named in the report, the rest complete, and the run fails — an unchecked surface stands unverified. An empty terms list, or no surface named, refuses the run in plain words before any fetch. Read-only: the sweep reports, and fixing a surface is the caller's act on the report.

Arguments:

- `--terms` (option, str) — The retired-terms list: one term per line, verbatim.
- `--surface` (option, str, repeatable) — A surface to sweep: a file path, or an http(s) URL. Repeatable.

### `gameright sweep surface`

Sweep one repo's public surfaces for a banned text class named by a pattern corpus (--patterns FILE: one literal pattern per line, each tagged by class — `grant` for an invocation of the class, `record` for a ruling record or provenance recital). Enumerates every hit across issue and PR bodies and issue comments through the GitHub API, classifies each hit by shape, and excises the one mechanical shape — a grant hit standing alone, its whole paragraph or heading section the banned material and nothing else — verifying the plan byte-for-byte outside the excised spans before it writes and the written body byte-for-byte by read-back after; any verification failure is a hard stop and nothing further is applied. Woven clauses and every record hit are edited not at all: they stand in the printed judgement queue for a hand to judge. A corpus may also carry a class line (`class<TAB>credential-shaped`) enabling the shipped credential-shaped class (issue #999): named and off by default, enabled only by that authored line in the corpus, carrying its own pattern matcher fenced from the corpus's literals — its matches on the same surfaces file as credential-shaped leads for review under the class's own stated form, never excised and never merged into the corpus's findings, each lead naming the item, the shape and the line with the match masked to its head and length. Edits are silent — the tool posts nothing about a removal. With --history, committed files are enumerated too, at the tip and through history, by grepping a local clone (--clone DIR) — never code search, which is blind to committed files; history hits are reported, never excised (rewriting history is its own act). --dry-run plans and verifies every excision and writes nothing; --log FILE appends the per-item log (item, class, action, verified) as JSON lines.

Arguments:

- `--repo` (option, str) — The repo to sweep, as OWNER/REPO.
- `--patterns` (option, str) — The pattern corpus file: one `TAG<TAB>pattern` line per pattern, TAG grant or record.
- `--history` (flag) — Also enumerate committed files at the tip and through history, from the local clone --clone names.
- `--clone` (option, str) — A local clone of the repo, read for the --history enumeration (clone+grep, never code search).
- `--dry-run` (flag) — Plan and verify every excision, write nothing.
- `--log` (option, str) — A file the per-item log is appended to, one JSON record per hit (item, class, action, verified).

## signal — Movement signaling: the append-only journal over the systems of record, its adapters, router, reconciler and measures. An excludable module — adopted per repo, never required by core.

### `gameright signal about`

Describe the signal phase group and list its commands.

Arguments: none.

### `gameright signal adapter`

One cycle of a surface's Surface Adapter process (issue #1723): poll the surface's input into the journal through its drivers, and print the notices its realization derives from the cycle's own events.

Arguments:

- `--surface` (option, str, default muse) — The surface whose Adapter runs (default muse). A surface is added by registering its drivers, never by forking the app.
- `--root` (option, str) — The surface's input root (the driver's default if unnamed; for Muse, the agents root).
- `--journal` (option, str) — Journal path to append the cycle's events to (without one, events are derived, not appended).
- `--state` (option, str) — Cursor state file, kept across cycles and restarts.

### `gameright signal assignment-record`

The assignment record's read (issue #1187, slice S1 under issue #1925): the refill loop's outcomes and the shadow record together, read off the domain layer's tables — the seatings the loop took (the outbox's seat.refilled rows) and the seats it left standing with their reasons (seat.unfilled), beside the shadow's computations: at every finish the loop answers, the standing experiment's would-be seating stands computed through the draw's own acts under a savepoint that always rolls back — never a claim, a worktree, a Job, or a delivery — and recorded, graded against the next seating that stands for the desk under the design's divergence classes (agreement; chose-differently; shadow-unfilled; actual-over-leg; stale-face). Read-class, and its MCP op with it (issue #1191's gap 3, no exception entry): the read the record's evidence stands on, the flip's record included.

Arguments:

- `--desk` (option, str) — Narrow the record to one desk (its name as the assignments table states it).
- `--limit` (option, int, default 50) — Max rows of each half to print, newest first (default 50).
- `--dsn` (option, str) — The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed.
- `--deployment` (option, str) — Deployment directory: where it declares the domain layer, its declared database is the domain layer's home.

### `gameright signal board-reconcile`

The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted. Under --apply with a journal named, the flags are also emitted into the journal as events and routed (issue #1183), and the grouping axis's flags are journal-carried, not posted (issue #1368).

Arguments:

- `--repos` (option, str) — Comma-separated repos, e.g. owner/repo,owner/repo.
- `--grace-hours` (option, float) — The untriaged-filing grace window in hours (default 24).
- `--apply` (flag) — Act the plan: remove the discharged blocked labels, record the acts, post the flags — and, with a journal named, emit the flags as journal events (the grouping flags journal-carried, not posted). Without it the run only reports.
- `--face-exception` (option, str) — Comma-separated grouping flags that must reach a human, each in the form owner/repo#number:form — the named exception to the grouping flags' journal carry (issue #1368): each posts once on its face and stands.
- `--deployment` (option, str) — Deployment directory (for the emission's journal, inbox, and board_desks record).
- `--journal` (option, str) — Journal path for the emission (without --deployment).
- `--desks` (option, str) — Board-desks record file (JSON: repo -> the owning desk's name); default: the deployment's board_desks.
- `--state` (option, str) — Flag latch state file (default: board-flag-state.json beside the deployment or journal).
- `--inbox` (option, str) — Signal inbox JSONL for the routed flags (default: the deployment's).

### `gameright signal capture-review`

Capture the signaling page's review set: its named views — the scene at its three depths, a worker's flyout, the panel standing, every trigger's card, the panel expanded — photographed in one run at the Author's screen target (720x1600 device px), stamped with the build they are of, filed as one set with its manifest (issue #1238).

Arguments:

- `--set` (option, str, required) — The set's name: its folder under --out, swapped in whole when the run completes.
- `--build` (option, str, required) — The build head (or state name) the captures are of: stamped on every capture and the set's manifest. With --root, a head given as a sha must match the tree's HEAD.
- `--url` (option, str) — The page to capture (default: the published signaling page).
- `--root` (option, str) — A local build tree instead of a URL: its site/ is served on a loopback port and its signaling page captured, against the same live feed the page itself reads.
- `--out` (option, str) — The review folder the sets land in (default: ~/workspace/gameright-chat, the desk's standing capture folder).
- `--target` (option, str, default 720x1600) — The capture target in device pixels, WxH (default: 720x1600, the Author's screen target).
- `--dpr` (option, int, default 2) — The device pixel ratio the target is photographed at (default: 2); the target must divide by it exactly.
- `--wait` (option, int, default 700) — Milliseconds to let the page settle after each state change before its capture (default: 700).

### `gameright signal census`

The lost-waits census over the named repos' live boards.

Arguments:

- `--repos` (option, str) — Comma-separated repos, e.g. owner/repo,owner/repo.

### `gameright signal emit`

The dispatch/finish wrapper: append one worker emission record to a deployment's emissions file, for the runtime adapter's intake.

Arguments:

- `kind` (positional, str) — started | finished | flag-stopped | flag-cleared — the wrapper act being reported.
- `--worker` (option, str) — The worker's id.
- `--issue` (option, str) — The work's anchor, e.g. GameRight#951 (carried as the record's issue_ref).
- `--desk` (option, str) — The emitting desk's board name (the envelope's sub_contact).
- `--line` (option, str) — The worker's own viewer line: plain language, at most 15 words, required — refused without one, never trimmed.
- `--label` (option, str) — The worker's work label, its own words for the work in its hands (started only).
- `--phase` (option, str) — The worker's GUIP phase, stated by the worker itself: gather | understand | implement | prove (issue #1079).
- `--door` (option, str) — The worker's door: a door of the carried map (design/routes.yaml) — the door the work's address resolves to — stated as the door's name or as the door.job address the work was dispatched under; the wrapper resolves it against the standing tree's map and carries the door alone (issues #1157, #1229).
- `--parent` (option, str) — The worker that spawned this one, where the record knows it.
- `--readonly` (flag) — The worker's read-only standing (started only): a read/measure/report-only worker, excluded from the pool-staffing comparison's counted set (issue #1453).
- `--proof` (option, str) — The finish's proof reference (finished only).
- `--species` (option, str) — The flag's species (flag-stopped only, issue #1693): review-checkpoint | approval — the kind of stop the flag made, never the notice's text or the flagged content.
- `--act-blocked` (option, str) — The act the flag blocked, in plain words (flag-stopped only): the read, the push, the install it stopped.
- `--tree` (option, str) — The tree the stopped seat stood in (flag-stopped only).
- `--clearance` (option, str) — The clearance's form (flag-cleared only, issue #1693): author-word | re-seat | review-pass.
- `--started-at` (option, float) — The start's epoch moment (finished: the start it closes; default: now).
- `--finished-at` (option, float) — The finish's epoch moment (finished only; default: now).
- `--file` (option, str) — The emissions file to append to.
- `--deployment` (option, str) — Deployment directory (the emissions file is its emissions.jsonl).
- `--root` (option, str) — The tree whose carried map (design/routes.yaml) the stated door resolves against (default: the nearest tree carrying the map over the working directory).

### `gameright signal figcheck`

The standing figure reconciliation pass (issues #1539-#1542): one run comparing the served record's figures against their primaries — the runtime's live seats, the queue's own snapshot, the journal's own count — reported; under --apply, the cycle's emission lands in the journal (the queue figures' corrections, one reconcile.diverged per standing divergence, and the queue read's standing; the pass writes no receipt for its own cycle).

Arguments:

- `--deployment` (option, str) — Deployment directory.
- `--journal` (option, str) — Journal path (without --deployment).
- `--runtime-root` (option, str) — The runtime's agents root (the live seat record's home); default: the deployment's agents_root, else ~/agents. An unreadable root leaves the workers figure uncompared, named in the report.
- `--queue-state` (option, str) — Queue-state document (the live read's snapshot shape): the queue figures' primary, read from the document instead of the live queue.
- `--queue-host` (option, str) — The queue host for the live queue read (default: the deployment's declared queue host).
- `--queue-dir` (option, str) — The queue directory on its host (default: the deployment's declared queue directory).
- `--queue-ssh-config` (option, str) — The ssh client config for the live queue read.
- `--apply` (flag) — Append the cycle's emission to the journal. Without it the run only reports.

### `gameright signal gh-access`

The GitHub access token's standing read (issue #1586): the token component's verification act — the host's access classified from gh auth status plus one bounded read per watched repo: standing (account named, watched repos read back), absent (no gh, or no authentication standing), rejected (GitHub refuses the read), or cannot-read naming the repo. Read-only; the token's value is never read — the account login is the most it names.

Arguments:

- `--repos` (option, str) — Comma-separated watched repos, e.g. owner/repo,owner/repo (without --deployment).
- `--deployment` (option, str) — Deployment directory: the watched repos are its config's own.

### `gameright signal gpu-account`

The GPU lane's productive account over a stated window (issue #1330): the fold over the journal's gpu.* events — who held the card and for how long, what completed, the productive/background split, and waiting with its causes. The queue's records (a --queue-state document, the live read's shape) are the lane's second source.

Arguments:

- `--deployment` (option, str) — Deployment directory.
- `--journal` (option, str) — Journal path (without --deployment).
- `--from` (option, str) — Window start: epoch seconds or an ISO stamp (naive read as UTC). Default: 24 hours before --to.
- `--to` (option, str) — Window end: epoch seconds or an ISO stamp (naive read as UTC). Default: now.
- `--queue-state` (option, str) — Queue-state document (the live read's snapshot shape): the lane's second source — without it the account names the lane gap.

### `gameright signal handover`

Generate a seat's handover brief from the records alone.

Arguments:

- `--repos` (option, str) — Comma-separated repos to read.
- `--deployment` (option, str) — Deployment directory (for the journal).
- `--journal` (option, str) — Journal path (without --deployment).
- `--sub-contact` (option, str) — The desk/sub-contact the brief is for.
- `--worker` (option, str) — The worker the brief is for.
- `--gates` (option, str) — Gates registry file to read gates from.

### `gameright signal merge-regen`

The merge-event regeneration trigger (issue #1591): one run over the journal's new pr.merged events — each merge into a configured target branch fires the standing render act (gameright setup generate's remake) on the target's managed checkout, so generated surfaces regenerate because the merge happened, not because a seat paid a merge-up. Reported; under --apply, each fire's outcome lands in the journal: regen.rendered (committed to the branch), regen.current (the read fired, the tree already stood current), or regen.failed (the failure in plain words — a failed fire lags surfaces, never breaks sources).

Arguments:

- `--deployment` (option, str) — Deployment directory (reads its journal and regen_targets).
- `--journal` (option, str) — Journal path (without --deployment).
- `--targets` (option, str) — Regen targets record file (JSON: repo -> {branches, checkout, remote, identity_name, identity_email}); default: the deployment's regen_targets.
- `--state` (option, str) — Cursor state file (default: merge-regen-state.json beside the deployment or journal). The cursor is a reading bound only — outcomes stand in the journal and re-derive their own stand-downs.
- `--apply` (flag) — Fire the acts and append the outcomes. Without it the run only reports the fires standing due.

### `gameright signal metrics`

The four measures over a deployment's journal and signal record (latency, lost waits, coverage, cost per landing).

Arguments:

- `--deployment` (option, str) — Deployment directory.
- `--journal` (option, str) — Journal path (without --deployment).
- `--inbox` (option, str) — Signal inbox JSONL (default: the deployment's).
- `--repos` (option, str) — Comma-separated repos — when given, the lost-waits census joins the measures.

### `gameright signal populate`

Corpus population at signal server initialization (issue #1772): the GitHub ingress's initialization act — one pass over the repository's two paginated endpoints (issues in all states, pull requests among them; issue comments whole), landing the corpus on the domain tables through the write side's own forms, with a manifest stating the measured cost. The boundary law's two cases are its whole charter: populate a new server (the default act, where the repo stands unpopulated), or catch up after an outage (--catch-up, the watermark form: only the records updated since the standing corpus's newest updated_at, GR #1802). The full re-pull (--full) stands inside the outage case as its reconciliation of last resort — the only form that sees a hard deletion. No per-question queries stand anywhere on the path, and no schedule repeats the pull.

Arguments:

- `--repo` (option, str) — The repo to populate, owner/name (without --deployment: the one repo; with --deployment and none named: every watched repo that stands unpopulated).
- `--dsn` (option, str) — The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed.
- `--deployment` (option, str) — Deployment directory: where it declares the domain layer, its declared database is the domain layer's home, and its claim boards judge the population's claim movements.
- `--catch-up` (flag) — Catch up after an outage — the watermark form (issue #1802): pull only the records updated at or after the standing corpus's newest updated_at (the gap), landing them through the write side's own forms; the manifest states the bound it pulled under. The operator's explicit act. Where no watermark stands (a corpus landed before the tables carried updated_at), the act refuses in plain words and names the full re-pull as the cure.
- `--full` (flag) — Pull the corpus whole even where the repo stands populated — the full re-pull, the reconciliation of last resort: the only form that sees a hard deletion, and the cure where no watermark stands. The operator's explicit act; not the catch-up's shape.
- `--out` (option, str) — Write the manifest as JSON to this path (the lines print either way).

### `gameright signal privacy`

Derive the per-repo privacy marks from GitHub (issue #1471): read each repo's own visibility and write the marks file the serve layer censors private repos by — the census rhythm's refresh act, never a hand-kept list.

Arguments:

- `--repos` (option, str) — Comma-separated repos, e.g. owner/repo,owner/repo (without --deployment).
- `--deployment` (option, str) — Deployment directory: the repos are its config's own, and the marks file lands beside it under its standing name.
- `--out` (option, str) — The marks file to write (default with --deployment: privacy-marks.json beside it).

### `gameright signal publish`

Publish one movement event — to a deployment endpoint (--url + --token) or straight into a journal.

Arguments:

- `type` (positional, str) — Event type, e.g. worker.started.
- `--summary` (option, str) — One-line summary of the movement.
- `--line` (option, str) — The worker's own viewer line: plain language for an outside viewer, at most 15 words, written by the worker doing the work at the moment of movement (issue #951). Over the limit the line is refused, never trimmed.
- `--repo` (option, str) — Repo the movement belongs to, owner/name.
- `--issue` (option, int) — Issue number the movement references.
- `--pr` (option, int) — PR number the movement references.
- `--issue-ref` (option, str) — The work's reference in the desks' form, e.g. GameRight#951 (carried as the record's issue_ref).
- `--desk` (option, str) — The desk the movement names (the envelope's sub_contact) — for a direction event (type principal.directed, issue #1082), the desk the Author directed.
- `--worker` (option, str) — The worker the movement names — for a direction event, the worker the Author directed, where the direction was aimed at one.
- `--source-key` (option, str) — The source record's identity (default: a CLI-stamped key).
- `--ingress` (option, str) — Ingress name for a direct journal publish (default: cli).
- `--url` (option, str) — Deployment endpoint base URL (with --token).
- `--token` (option, str) — The deployment's one publish token (with --url). Surfaces share it and name themselves with --desk and --worker.
- `--deployment` (option, str) — Deployment directory (for a direct journal publish).
- `--journal` (option, str) — Journal path (for a direct journal publish).

### `gameright signal queue-monitor`

The Resource Monitor's read (issue #1726): the fold over the journal's resource.* events — each resource's tenant, waiting, and last outcome, as a prepared view.

Arguments:

- `--deployment` (option, str) — Deployment directory (for the journal).
- `--journal` (option, str) — Journal path (without --deployment).
- `--resource` (option, str) — One resource to read (default: every resource the fold holds).

### `gameright signal queue-resources`

List the resource queue system's config entries (issue #1726): each resource, its cap, its setting, and the classes it accepts.

Arguments:

- `--config` (option, str) — Queue config JSON (default: the packaged entries — the GPU and heavy-CPU resources).

### `gameright signal queue-run`

One runner pass over a resource's queue (issue #1726): admit queued jobs while the entry's cap leaves room. --serve keeps the runner standing, passing on its interval.

Arguments:

- `--config` (option, str) — Queue config JSON (default: the packaged entries).
- `--resource` (option, str, required) — The resource entry's name.
- `--serve` (flag) — Keep passing until interrupted.
- `--interval` (option, float, default 2.0) — Seconds between passes under --serve (default 2).

### `gameright signal queue-status`

A resource queue's face (issue #1726): its setting stated, its tenant and waiting named — or, with --job, one job's record.

Arguments:

- `--config` (option, str) — Queue config JSON (default: the packaged entries).
- `--resource` (option, str, required) — The resource entry's name.
- `--job` (option, str) — One job id: read its record instead of the queue's face.

### `gameright signal queue-submit`

Submit one job to a resource's queue (issue #1726). The payload stands complete at entry or the submit refuses, naming the bad value; --wait waits on the job and reports its outcome.

Arguments:

- `--config` (option, str) — Queue config JSON (default: the packaged entries).
- `--resource` (option, str, required) — The resource entry's name, e.g. gpu or heavy-cpu.
- `--title` (option, str, required) — The job's title — the work the queue is holding.
- `--by` (option, str, required) — The submitter the record names.
- `--job-class` (option, str, required) — The job's declared class; the entry's config names the classes it accepts.
- `--job-command` (option, str) — The job's command, run through the platform shell. (Named job-command: the CLI's own grammar holds the bare word.)
- `--cwd` (option, str) — The job's working directory; it must stand at submit.
- `--issue` (option, str) — The issue the job serves, e.g. DepthDriver#2340.
- `--door` (option, str) — The door the job serves — the job's address is its door.job.
- `--priority` (option, int, default 0) — A higher number admits ahead of lower ones (default 0: strict submission order).
- `--wait` (flag) — Admit and wait on the job, reporting its outcome and exit code.
- `--timeout` (option, float) — The wait's bound in seconds (default: no bound).

### `gameright signal queue-wait`

Wait on one job in a resource's queue (issue #1726) and report its outcome; the fields carry the wait's exit code in the laptop queue's discipline (0 succeeded, the job's own code on failure, 3 refused, 2 timeout or unknown).

Arguments:

- `--config` (option, str) — Queue config JSON (default: the packaged entries).
- `--resource` (option, str, required) — The resource entry's name.
- `--job` (option, str, required) — The job id to wait on.
- `--timeout` (option, float) — The wait's bound in seconds (default: no bound).
- `--tail` (option, int, default 0) — Lines of the job's log to print at the end (default 0).

### `gameright signal relay-answer`

The relay's desk side (issue #1821): write the answer to a standing entry's own row — the answer, the answerer, and the moment in one act, its notice the write the waiter hangs on. The authority is enforced by the answering worker's row: the entry's target, its target's desk root, and main; anyone else's answer is refused in plain words. --close is the desk closing an entry by hand: the same write, the closing words standing as the answer the waiter reads.

Arguments:

- `--worker` (option, str, required) — The answering worker's name — the row the authority reads.
- `--entry` (option, int, required) — The relay entry's id.
- `--answer` (option, str) — The answer, stated (with --close: the closing words the waiter reads as its answer).
- `--close` (flag) — Close the entry by hand instead of answering it: an answer-shaped write, never a silent end.
- `--dsn` (option, str) — The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed.
- `--deployment` (option, str) — Deployment directory: where it declares the domain layer, its declared database is the domain layer's home.

### `gameright signal relay-ask`

The relay (issue #1821): a worker that hits something it cannot understand to continue asks instead of despawning. One call, one transaction — the entry written to the relay table, the worker's own row flagged with the entry's id (direction_requested in the read layer), the notice fired at commit — and then the call's second half: it LISTENs and hangs until the answer's write wakes it, prints the answer as its own return, and clears its flag in the act of resuming. No polling stands in the path. The wait is re-enterable: the state lives in the row, not the call — a cut call re-fires the ask against the same entry (--relay-id, or the standing flag itself), and an answer that landed meanwhile returns immediately. --no-wait writes the ask and returns with the entry standing; --timeout bounds the wait at the caller's bound, the platform's, never the machinery's.

Arguments:

- `--worker` (option, str, required) — The asking worker's name — the row the flag stands on.
- `--target` (option, str, required) — The worker the entry targets: a desk root, or the worker the question is for.
- `--message` (option, str) — The question, stated (a fresh ask refuses without one; a re-attach reads the standing entry's).
- `--relay-id` (option, int) — Re-attach to a standing entry by its id: the entry returns as it stands, answered or waiting.
- `--no-wait` (flag) — Write the ask and return with the entry standing — the wait re-enters by re-firing the ask.
- `--timeout` (option, float) — The wait's bound in seconds (default: no bound). Reaching it cuts the call, never the wait: the entry and the flag stand.
- `--dsn` (option, str) — The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed.
- `--deployment` (option, str) — Deployment directory: where it declares the domain layer, its declared database is the domain layer's home.

### `gameright signal serve`

Run a deployment's publish endpoint and GitHub webhook receiver.

Arguments:

- `--deployment` (option, str) — Deployment directory (reads its deployment.json).
- `--journal` (option, str) — Journal path (without --deployment).
- `--tokens` (option, str) — Token file path (without --deployment).
- `--webhook-secret` (option, str) — GitHub webhook secret (without --deployment).
- `--port` (option, int, default 8790) — Endpoint port (default 8790).
- `--host` (option, str) — Endpoint host (default 127.0.0.1).

### `gameright signal setup`

Stand up a signaling deployment from the package's own routes (with no --root and no --guided: print the steps).

Arguments:

- `--root` (option, str) — Deployment directory to lay down.
- `--guided` (flag) — The guided form (issue #1556), the one the guide (docs/signal-setup-guide.md) walks: a single-machine deployment whole — the standing default directory (~/signal-deployment) when --root names none, the local surface enrolled as 'muse' when --agents names none, the one publish token placed beside the deployment where its readers read it, and the walk's next steps printed in order.
- `--repos` (option, str) — Comma-separated repos to watch, e.g. owner/repo,owner/repo.
- `--agents` (option, str) — The deployment's one publish-token name (default: orchestrator; guided, with none named: muse). More than one name is refused: one token per deployment, and a surface names itself with --desk and --worker.
- `--port` (option, int, default 8790) — Endpoint port (default 8790).
- `--host` (option, str) — Endpoint host (default 127.0.0.1).
- `--tz` (option, str) — The deployment's display timezone, an IANA name (default: UTC; signal times render in it).
- `--flag-receiver` (option, str) — The receiver flag signals route to — the deployment's flag-owning desk (default: flag-desk).
- `--journal-dsn` (option, str) — The deployment's Postgres DSN — the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Written to deployment.json under "domain"; never printed. (The argument keeps the name it carried while the database stood declared as a journal; the journal stores stand archived, GR #2037.)
- `--domain-init` (flag) — Declare the domain layer (issue #1772) — the one deployment form that stands (GR #2037): the deployment serves on the domain layer, its data stood by the setup act's initialization — the operator's populate command at stand-up, which setup's output names; the serve's startup takes no part in it — it polls the state and the page is ready (issue #1834). Recorded as deployment.json's domain_init; a deployment whose database is not Postgres cannot honour it and setup refuses in plain words. The guided form declares the layer itself.

### `gameright signal staffing`

The pool-staffing signal (issue #1056): one evaluation — fire when a pool's open worker set stands below its standing order with buildable work unstaffed.

Arguments:

- `--deployment` (option, str) — Deployment directory (reads its journal, inbox, and staffing_pools).
- `--journal` (option, str) — Journal path (without --deployment).
- `--pools` (option, str) — Pools record file (JSON); default: the deployment's staffing_pools.
- `--state` (option, str) — Episode state file (default: staffing-state.json beside the deployment or journal).
- `--inbox` (option, str) — Signal inbox JSONL (default: the deployment's).
- `--board` (option, str) — Board source: journal (the typed store — the evaluation derives from the chain's own record at zero GitHub calls; the default, or the deployment's staffing_board) or live (the boards read fresh through the CLI source).

### `gameright signal tail`

Read the journal: events in order, dead letters named, the chain verified.

Arguments:

- `--deployment` (option, str) — Deployment directory.
- `--journal` (option, str) — Journal path (without --deployment).
- `--from-seq` (option, int, default 1) — First sequence to read (default 1).
- `--limit` (option, int, default 50) — Max events to print (default 50).

### `gameright signal token`

List or revoke the deployment's one publish token. issue refuses: one token per deployment; surfaces share that bearer and name themselves with --desk and --worker.

Arguments:

- `action` (positional, str) — issue | revoke | list.
- `--agent` (option, str) — Agent name (for issue/revoke).
- `--tokens` (option, str) — Token file path.
- `--deployment` (option, str) — Deployment directory (reads its token file).

### `gameright signal wake-script`

Print the generic event-to-chat wake hook for one desk (issue #1565): the platform hook's script and worker instruction, generated from the desk's registry entry — the script asks the serve for the desk's undelivered delivery rows and wakes with them; delivery state stands in the store, never in a cursor file.

Arguments:

- `--deployment` (option, str) — Deployment directory (reads its journal for the desk registry, and its endpoint).
- `--journal` (option, str) — Journal path (without --deployment).
- `--desk` (option, str) — The desk to generate the wake hook for.
- `--endpoint` (option, str) — The serve's base URL (default: the deployment's, else http://127.0.0.1:18790).
- `--token-file` (option, str) — The token file the script reads its publish token from (default: the deployment's orchestrator token).

### `gameright signal worktrees`

The worktree assignment pool's fill (issues #1731, #1958): prepared worktrees standing in the domain layer's worktree_queue for the assignment draw to take — prepare a repo's pool to its configured size, release a taken tree by the reset act, run one cycle (reap the takes whose Job stands finished, stand the pool back up), or list the queue's standing rows, never git's registry. The assignment itself is the draw's act (the assignment act, issue #1766), not this command's.

Arguments:

- `action` (positional, str, default list) — The act: prepare | release | cycle | list (default list).
- `--repo` (option, str) — The repo whose pool the act serves, in the domain's full name (owner/name; every act but list names one).
- `--worker` (option, str) — The worker whose taken tree a release returns (release; the path names it instead when the worker is unnamed).
- `--path` (option, str) — The tree a release returns (release).
- `--config` (option, str) — Pool config file (JSON: repos -> clone, pool_root, size). Without one, the standing shape: every repo cloned at the workspace root pools under worktrees/<repo>.
- `--workspace` (option, str) — Workspace root the default config shape reads (default ~/workspace).
- `--size` (option, int) — The named repo's standing pool size, overriding the config for this act.
- `--dsn` (option, str) — The Postgres DSN of the domain layer's database; may instead come from the GAMERIGHT_DOMAIN_DSN environment variable. Never printed.
- `--deployment` (option, str) — Deployment directory: where it declares the domain layer, its declared database is the domain layer's home.

## slice — The worker protocol: a slice's session-plan card seeded from the carried map, its tool-maintained context index, and the packet built from the index.

### `gameright slice about`

Describe the slice phase group and list its commands.

Arguments: none.

### `gameright slice adjust`

Change the session-plan context index (below the gathered marker), logging every change in the same step (_logs/gather/delta.jsonl): add-func/add-file/add-doc/add-names, rem, promote, demote, set-condition, batch, report, and approach — the Approach head's only sanctioned writer. An Approach is refused when it is empty, over 4000 characters, or carries a ## heading; and while the card's identity carries decides: yes (the seed's default) an Approach without a --weighing (the far-side costs priced, the presumptions named, what would change the choice) is refused the same way. A candidate needs a condition (--when). Errors print in full, also under --dry-run, and a dry run writes no delta rows.

Arguments:

- `op` (positional, str, one or more) — The op, then its arguments: add-func|add-file|add-doc|add-names|rem|rem-func|rem-file|rem-doc|promote|demote|set-condition|batch|report|approach, followed by the op's own arguments (a path, an id, a condition's words). approach and report take no arguments — their text rides --text.
- `--root` (option, str) — Tree whose card to adjust (default: the project tree the working directory is in).
- `--cand` (flag) — Add as a candidate (needs --when).
- `--when` (option, str) — Candidate condition: read if / read when.
- `--why` (option, str) — Core note: why it is in context.
- `--lines` (option, str) — add-file / add-doc line range A-B.
- `--reason` (option, str) — Optional reason, logged with the op.
- `--text` (option, str) — report: the door/job judgment. approach: the edit, in the order to type it (max 4000 characters).
- `--weighing` (option, str) — approach: the weighing the Approach carries (far-side costs, presumptions, what would change the choice); required while the card carries decides: yes.
- `--halt` (option, str) — report: halt reason; slice open then refuses to launch.
- `--batch-op` (option, str, repeatable) — batch: one op as a quoted string (repeatable); no stdin or file needed.
- `--dry-run` (flag) — Apply the ops in memory only: no card write, no delta rows.

### `gameright slice commit`

Commit staged slice work after verifying a passing gate newer than the edits (or recording --gate-skipped / --red-gate honestly). Refuses on main/master, refuses staged _logs/ or session cards, and never pushes.

Arguments:

- `--root` (option, str) — Worktree root to commit in (default: current tree).
- `--message` (option, str) — Commit message text.
- `--message-file` (option, str) — Path to a file containing the commit message.
- `--gate-skipped` (option, str) — Honest reason why the prove gate was not run (recorded in commit trailer).
- `--red-gate` (option, str) — Log path of a red gate run (recorded in commit trailer).

### `gameright slice expand`

Build the context packet from the session-plan index: the kept heads first (Approach leading), then the identity, then core bodies pasted whole inside the budget, then the candidates listed with their conditions and the route card. Sources are declared — they are the index, nothing else is read in; bodies past --budget characters are listed with the --only that opens them, never silently dropped; an item that no longer resolves stands in the packet as UNRESOLVED and fails the run. --check resolves every item and writes nothing, FAIL listing the bad ones; --only ID opens named items (candidates too) on demand; --out FILE writes the packet to a file. Where the card's identity names a flow run, the packet cites that run record's step states as the Latest results' standing source.

Arguments:

- `--root` (option, str) — Tree whose card to expand (default: the project tree the working directory is in).
- `--check` (flag) — Resolve every item; write nothing; FAIL lists unresolved items.
- `--out` (option, str) — Write the packet to this file (relative to the root), e.g. session-context.md.
- `--only` (option, str) — Comma list of item ids or refs to expand (candidates too).
- `--budget` (option, int, default 60000) — Characters of core bodies before the rest are listed only (default 60000).
- `--all` (flag) — Print the entire expanded packet whole to stdout without truncation.

### `gameright slice gather-pick`

Ask the configured local model which functions to inline for this slice. The endpoint and model come from design/gather.json or --endpoint/--model. Fails closed: with no model, a reply that is not JSON, or nothing accepted, the mechanical seed stays and the exit is non-zero. A pick that passes records gather: agent and the accepted edits in the card and the adjust log.

Arguments:

- `--root` (option, str) — Slice worktree whose card to refine (default: the project tree the working directory is in).
- `--task` (option, str) — Task id whose design/tasks/<id>.md text is given to the model.
- `--model` (option, str) — Model tag (default: design/gather.json model, else gpt-oss:20b).
- `--endpoint` (option, str) — Model endpoint URL (default: design/gather.json endpoint, else a local server).
- `--dry-run` (flag) — Print what would change; write nothing.

### `gameright slice open`

Open a worktree for one door.job and seed its session-plan card from the carried map (design/routes.yaml + design/code-map.md) before any work begins: git worktree add on the slice's branch (slice/<area>, or --branch), the card seeded in the new worktree, the packet written beside it (session-context.md), and both names recorded in the repo's .git/info/exclude — no tracked file edited, no week model, no agent config touched. The address is judged against the map before anything is created; a gather halt standing in the source tree (_logs/gather/halt) refuses the launch, naming its reason. Local only: it creates a worktree and writes files, and MCP refuses it.

Arguments:

- `area` (positional, str) — The slice's area label: it names the worktree folder and the branch.
- `--root` (option, str) — The source tree to open the worktree from (default: the project tree the working directory is in).
- `--door` (option, str) — Door name from the tree's routes.yaml.
- `--job` (option, str) — Job id, door.job, from the tree's routes.yaml.
- `--task` (option, str) — Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands.
- `--branch` (option, str) — Branch to create for the worktree (default: slice/<area>).
- `--path` (option, str) — Where the worktree stands (default: the sibling folder <tree>-<area>).
- `--run` (option, str) — A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source.
- `--no-decides` (flag) — Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet.

### `gameright slice plan`

The mechanical seed: write session-plan.md for a named door or door.job from the carried map — identity, the job doc and the door's key files as core, the door doc and the files the job doc names as candidates with their conditions, and the route card. The seed is an index, never a paste. The address is resolved against the map before writing and the written card is read back and judged against it: an undeclared door, a job the door does not carry, a system the code-map does not, or a missing door/job doc refuses the seed, naming each miss. --refresh re-seeds the index and replays the logged adjustments (_logs/gather/delta.jsonl); --clean drops them instead. The kept heads above the marker are never dropped.

Arguments:

- `--root` (option, str) — Tree to seed the card in (default: the project tree the working directory is in).
- `--door` (option, str) — Door name from the tree's routes.yaml.
- `--job` (option, str) — Job id, door.job, from the tree's routes.yaml.
- `--task` (option, str) — Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands.
- `--area` (option, str) — Area label stored in the card (default: the job, else the door).
- `--mode` (option, str) — Mode label stored in the card's identity.
- `--run` (option, str) — A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source.
- `--no-decides` (flag) — Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet.
- `--refresh` (flag) — Re-seed the index and replay the logged adjustments. Keeps the sections above the marker.
- `--clean` (flag) — With --refresh: drop the logged adjustments instead of replaying them.
- `--dry-run` (flag) — Render the seed and report its size; write nothing.

### `gameright slice py`

Run a staged one-off script (part of the pc-offload interface): a script under _logs/agent-py/ runs with this interpreter from the tree root and is deleted afterward unless --keep-script; a script elsewhere is never deleted, and --cleanup outside _logs/agent-py/ is refused. Output is kept short on stdout and written whole to _logs/agent-py/. Reusable work belongs under an owning command with a catalogue row.

Arguments:

- `--root` (option, str) — Tree to run in (default: the project tree the working directory is in).
- `--script` (option, str) — Python source file to run, usually staged under _logs/agent-py/.
- `--keep-script` (flag) — Keep a staged script after the run.
- `--cleanup` (flag) — Delete the script after the run (only scripts under _logs/agent-py/).
- `--script-arg` (option, str, repeatable) — Arguments passed to the script.

### `gameright slice references`

Task-scoped visual reference grant: export, grant, status, revoke. A grant names exact image files under the project's reference roots (design/references.json roots; default assets/, design/refs/, _logs/references/) for one task, lasts two hours, pins file contents, and is recorded in _logs/reference-access.json. It changes no host permission and allows no shell image reader.

Arguments:

- `action` (positional, str) — export, grant, status or revoke (default: status).
- `--root` (option, str) — Tree holding the grant (default: the project tree the working directory is in).
- `--task` (option, str) — Exact task id.
- `--reason` (option, str) — Why this task needs direct reference access.
- `--path` (option, str, repeatable) — Exact image path to grant; repeat, no globs or directories.
- `--manifest` (option, str) — Grant the exact images from this task's exported manifest.
- `--source` (option, str, repeatable) — export: image file or folder to copy (repeatable).
- `--out` (option, str) — export: fresh output folder under _logs/references/TASK.
- `--dry-run` (flag) — Report what would change; write nothing.

### `gameright slice start`

The door card that opens a slice inside a worktree: seed session-plan.md from the carried map when it is missing (the same seed as slice plan); when a card already stands, print the card's standing law (its header block) and its identity and write nothing — the standing card is the session's state, and resuming reads it, it is not re-seeded over.

Arguments:

- `--root` (option, str) — Tree to seed the card in (default: the project tree the working directory is in).
- `--door` (option, str) — Door name from the tree's routes.yaml.
- `--job` (option, str) — Job id, door.job, from the tree's routes.yaml.
- `--task` (option, str) — Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands.
- `--area` (option, str) — Area label stored in the card (default: the job, else the door).
- `--mode` (option, str) — Mode label stored in the card's identity.
- `--run` (option, str) — A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source.
- `--no-decides` (flag) — Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet.
- `--failed` (flag) — Print actual failed runs from _logs/ as Did not work lines.
- `--handoff` (flag) — Create or validate a survey handoff skeleton and print the owner launch command.
- `--from-task` (option, str) — Resume from a saved handoff task ID without repeating the survey.
- `--from-handoff` (option, str) — Resume from a saved handoff file path without repeating the survey.
- `--unit-done` (flag) — Advance units:/done: progress in the named task file.
- `--unit` (option, str) — Specific unit name to mark done with --unit-done (defaults to next remaining unit).
