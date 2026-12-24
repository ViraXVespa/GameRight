"""The prove group's generic command definitions.

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core. The prove group is split across two providers:
this package carries the generic half (contracts, catalogs,
mcp-parity, load-graph, docs-size, file-cap, selftests, the prove umbrella, and the
group's ``about``), while the Godot toolset's
``gameright.godot.definitions.prove`` carries the Godot half
(script-cap, the runtime gates, dupes, unused) since step 5. The
``deps`` command is core's own definition, not this group's.

This package also registers the status group's ``bot-status``: the
Refactorer job loop's measurements are this package's own checks
(file-cap, docs-size, the prove ruleset) plus its lazy reads of the
Godot and doc toolsets, so the loop lives where its measurements
do — the status group's other command (``packet``) and its
``about`` stay core's own. It likewise registers the status
group's ``cluster-report``: the per-cluster report format the
constitution prescribes, emitted and checked from the same field
list the job table's home package carries."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="contracts",
            group="prove",
            help="Check the command contract: every registered handler resolves, the CLI parser carries every command, and command ids and MCP tool names are unique.",
            handler="gameright.prove.prove:contracts",
            args=(),
        )
    )
    registry.register(
        Command(
            name="catalogs",
            group="prove",
            help="Check a tree's generated surfaces against the registry and its docs' gameright references against the command list.",
            handler="gameright.prove.prove:catalogs",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="mcp-parity",
            group="prove",
            help="Check MCP parity over the status, signal and watch roots (issue #1191): the server's tools/list against the registry, every scope op classified in the server's ACCESS table, the dispatch refusal set exact, and every scope op exercised through an in-process read-only server. Checks this install's own registry, so it takes no --root.",
            handler="gameright.prove.prove:mcp_parity",
            args=(),
        )
    )
    registry.register(
        Command(
            name="load-graph",
            group="prove",
            help="Check design/routes.yaml against the design docs: routed docs exist, design docs are routed, and the declared routes buckets (conflicts_with, boot_max, fetch_ban, boot_budgets) hold; the design/protocol indexes against the filesystem: index rows resolve, docs carry rows; and no doc declared with the index vocabulary's not-started word carries a filled-in Decided record.",
            handler="gameright.prove.prove:load_graph_cmd",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="docs-size",
            group="prove",
            help="Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first. Under the prove umbrella the sweep judges by the ruleset's tiers, and that judgement ratchets against a size baseline (design/docs-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved. With --dupes, run the repeated-sentence sweep instead (the demo's doc signal-to-noise half): sentences standing in two or more docs, each a candidate for one canonical home — a repeat confessed in the allow file with a written why stands resolved.",
            handler="gameright.prove.prove:docs_size_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=8000, help="Size limit in bytes (default 8000)."),
                Arg("all", kind="flag", help="List every doc, not only those at or over the limit."),
                Arg("baseline", help="Size baseline the tier judgement ratchets against (default design/docs-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current over-budget docs, judged under the tree's prove-ruleset tiers, as a size baseline JSON here."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice."),
                Arg("dupes", kind="flag", help="Run the repeated-sentence sweep over the same doc set instead of the size sweep (--limit and --all do not apply)."),
                Arg("min-chars", type="int", default=60, help="--dupes: minimum normalized sentence length to compare (default 60)."),
                Arg("allow", help="--dupes: allow file naming the confessed repeats (default design/doc-dupes-allow.json)."),
            ),
        )
    )
    registry.register(
        Command(
            name="file-cap",
            group="prove",
            help="Cap files per configured file type: size cap and duplicate basenames for the types design/routes.yaml declares (defaults: python and gdscript at 10000 bytes; the dupe rule counts per type in its declared scope — package for python, roots for gdscript — or off, with a dupe_allow list). The verdict ratchets against a size baseline (design/file-cap-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved; the baseline records duplicate basenames with their paths too, and a recorded dupe stands at exactly its recorded paths.",
            handler="gameright.prove.prove:file_cap_cmd",
            args=(
                prove_root,
                Arg("type", help="Check only this configured file type (e.g. python)."),
                Arg("limit", type="int", help="Override the cap in bytes for the --type type (requires --type)."),
                Arg("baseline", help="Size baseline the verdict ratchets against (default design/file-cap-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current over-cap files as a size baseline JSON here (the whole standing debt; takes no --type/--limit slice)."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --type/--limit slice."),
            ),
        )
    )
    registry.register(
        Command(
            name="baselines",
            group="prove",
            help="Judge a tree's standing prove size baselines in one read (issue #725): for each baseline that stands — file-cap's, docs-size's (judged under the tree's prove-ruleset tiers) and script-cap's — run the owning check's own judgement and classify every entry: CURRENT (stands as recorded), BANKABLE (shrunk or vanished, none grew; a plain re-save banks them), RAISE (grew or unrecorded; a re-save refuses them without the raise pair), DEFECT (the check could not judge), UNJUDGED (the check examined nothing, or its toolset is not installed — named, never acquitted). With --save, perform the protocol: bankable baselines are re-saved through each owning check's own save, raise baselines only under --allow-raise/--raise-issue (without the pair the owning save runs so its own refusal is the report), and every saved baseline is re-judged before it is called banked. With --save --landing-with REF the saves are landing derivations (issue #735): every judged baseline — even one whose working copy the merge left unreadable — is re-derived from the merged tree against the union of the two landings' recorded claims, on the ordinary landing path; beyond-claim growth refuses without the raise pair, or is recorded on its entries under it. A tree with no standing baselines is an INFO, never a vacuous PASS. A growth ledger (design/baseline-growth.json, issue #760) declared by the tree adds two modes, each its own act: --ledger-base REF judges it against the ref; --assemble-ledger REF assembles its records at landing. No ledger, nothing owed.",
            handler="gameright.prove.baselinecmd:baselines_cmd",
            args=(
                prove_root,
                Arg("save", kind="flag", help="Also perform the re-saves: bank what is bankable through each owning check's own save, and re-judge every saved baseline before calling it banked."),
                Arg("landing-with", help="With --save: derive every judged baseline at landing instead of re-saving it (issue #735) — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); each baseline is recomputed from the merged tree's measurements judged against the union of the two landings' recorded claims through its owning check's own save, verified idempotent before it writes, and re-judged before it is called banked. The ordinary landing path for the size baselines: a committed baseline differing from the derivation is the machinery's input, not the landing's defect."),
                Arg("render", kind="flag", help="With --save --landing-with: the derivation as a render invokes it (issue #1943) — the generated-surfaces render's form. A member whose owning check's gate the tree's prove ruleset stands down (gate: off) and whose derivation refuses on the raise alone is reported as a measurement in the read's gate_off form: nothing is written, the composed surface stands as the committed one stands, and the member reads measured, never refused. A defect or an unjudged member still fails, and a member whose gate stands on refuses as the save act refuses."),
                Arg("allow-raise", help="With --save: authorise a raise baseline's upward moves as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("ledger-base", help="Judge the standing growth ledger (design/baseline-growth.json) against this git ref (issue #760): every upward baseline move since the ref must be covered by the ledger records added since the ref, chaining byte-exact from the value at the ref to the standing value; a record added with no move under it fails, and the records standing at the ref are append-only. A tree carrying no ledger owes nothing."),
                Arg("assemble-ledger", help="Assemble the growth ledger's records at landing against this git ref (issue #760) — the merge base the landing is read off: for every upward baseline move no standing record names, assemble the record from the verified move (baseline, path, from, to read off the ref and the standing tree) and the authored half (reason, issue) standing on the landed entry's raise records, and append it to design/baseline-growth.json. A move whose entry carries no covering record refuses the assembly, as does a standing record the adjudication refuses; nothing is written on a refusal. A tree carrying no ledger assembles nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="facade-graph",
            group="prove",
            help="Analyze a tree's Python as the units its facade discipline ships (issue #1406): a facade and the pieces it fronts form one functional unit, reachability and liveness verdicts are stated per unit (live / string-reached / test-only / dead — dead fails), and the whole's shape is reported per unit: facade layering, hollow re-export pieces, code blocks repeated inside the unit, and function families implemented in parallel under one role suffix. The universe is the tree's declared code roots, the same declaration file-cap judges. Reads only.",
            handler="gameright.prove.prove:facade_graph_cmd",
            args=(
                prove_root,
                Arg("all", kind="flag", help="List every unit, not only facade units and units whose verdict is not plain live."),
            ),
        )
    )
    registry.register(
        Command(
            name="floor-check",
            group="prove",
            help="Judge a tree's declared language-version floors (issue #843): each pyproject's requires-python floor judges its subtree's Python (parsed on the floor's grammar, scanned for the catalogued stdlib names and kwargs added after the floor), project.godot feature floors are reported, and the workflow files' Python and Godot version pins are judged against the lowest declared floor of their language. Violations are named per surface (python / ci / godot); a tree declaring no floor stands INFO, never a vacuous pass. Reads only.",
            handler="gameright.prove.prove:floor_check_cmd",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="message-scan",
            group="prove",
            help="Scan commit messages in a git range for armed strings (issue #839): the built-in classes refuse the CI-skip directive in its bracketed and trailer forms, and a tree's own classes stand in design/message-scan.toml — a needle may be a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. The verdict is named per commit, a hit names its class only (never the string), and a carrying subject is quoted redacted. Default range: HEAD, the head commit alone — the pre-PR gate shape; a PR range (origin/main...HEAD) judges the whole change, and the same command judges a landing range.",
            handler="gameright.prove.prove:message_scan_cmd",
            args=(
                prove_root,
                Arg("range", help="Git log revwalk spec whose commit messages are judged, used verbatim (e.g. origin/main...HEAD for a PR range); default: the head commit alone, the pre-PR gate shape."),
                Arg("config", help="Armed-class config (default: design/message-scan.toml when it stands; a named config that cannot be read judges nothing)."),
            ),
        )
    )
    registry.register(
        Command(
            name="word-ban",
            group="prove",
            help="Census a tree's hand text against the banned word classes it declares (issue #1900): the classes stand in design/word-ban.toml — a name plus needles, each a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. An occurrence in judged text fails; ground a class reports (a standing card's terrain) is censused and printed without failing; the config's excluded terrains (banked records, shipped history, benchmark records, generated surfaces) are never read. A hit names its class and file only, never the string. A tree declaring no classes stands INFO, never a vacuous pass. Reads only.",
            handler="gameright.prove.prove:word_ban_cmd",
            args=(
                prove_root,
                Arg("config", help="Banned-class config (default: design/word-ban.toml when it stands; a named config that cannot be read judges nothing)."),
            ),
        )
    )
    registry.register(
        Command(
            name="affected-tests",
            group="prove",
            help="Affected-test selection for adopter CI (issue #844), the coupled form of a tree's tools/affected_tests.py placeholder: select the tests a change set touches, derived from the tree's own import graph and its design/affected.yaml declaration, each selected test named with its derivation. Where the graph is silent the door keying answers (issue #1563): a file no test imports selects the suites of the doors it keys to in design/routes.yaml. A full trigger or an unmapped change selects the whole suite; --pr unions the always-run set and states the run plan at suite grain with its precision figure; --suites-out writes the plan's suites; --misses reads a main full run's failing suites against a range's selection and names the selection misses; --run runs the selection; --guard/--guards and --e2e-needed answer the gates; --emit-ci writes the generated CI workflow.",
            handler="gameright.prove.prove:affected_cmd",
            args=(
                prove_root,
                Arg("base", help="Diff base for the change set (default: the merge-base of HEAD with origin/main)."),
                Arg("files", help="Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths."),
                Arg("pr", kind="flag", help="Select what the PR path runs: the affected tests plus the declaration's always-run set."),
                Arg("all", kind="flag", help="Select the whole suite."),
                Arg("run", kind="flag", help="Run the selected tests with unittest instead of only listing them."),
                Arg("guard", help="Print true/false: does the change touch this declared guard's inputs?"),
                Arg("guards", kind="flag", help="Print the guards the change can stale, one per line."),
                Arg("e2e-needed", kind="flag", help="Print true/false: does the change touch the declaration's e2e patterns?"),
                Arg("emit-ci", help="Write the generated CI workflow to this repo-relative path and stop."),
                Arg("suites-out", help="With --pr: also write the run plan's suite directories, one per line, to this path (repo-relative or absolute) — the list a board run then executes, so the PR runs its selection and nothing else (issue #1563)."),
                Arg("misses", kind="flag", help="The main-side miss read (issue #1563): with --base naming the last full run's head, read the merged range's PR selection and name the suites in --failed-suites that stand outside it — selection defects against the keying."),
                Arg("failed-suites", help="Comma-separated suite directories a main full run failed; read by --misses."),
                Arg("misses-out", help="With --misses: also write the miss suite directories, one per line, to this path (repo-relative or absolute)."),
            ),
        )
    )
    registry.register(
        Command(
            name="classify",
            group="prove",
            help="The CI classify derivation (issues #1399, #1734, #1966): classify a pull request's changed paths once, in the tool — the tests class from the tree's affected declaration (design/affected.yaml over the derivation's defaults), the wheels class from the package paths, and the per-package independence set from the packages' declared dependencies — and emit the verdict as GitHub outputs (tests, wheels, wheelhouse, indep) when GITHUB_OUTPUT stands in the environment, with the classification as the step summary when GITHUB_STEP_SUMMARY stands. Every doubt stands the full run: a non-pull-request event, an underivable or empty change set, or a change to the gating's own inputs. Both of a tree's workflows invoke this one derivation; no copied class lists stand in YAML.",
            handler="gameright.prove.prove:classify_cmd",
            args=(
                prove_root,
                Arg("base", help="The base branch the change set diffs against (origin/<base>...HEAD); default: the BASE_REF environment variable."),
                Arg("event", help="The event name to classify under; default: the EVENT_NAME environment variable."),
                Arg("files", help="Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths."),
            ),
        )
    )
    registry.register(
        Command(
            name="selftests",
            group="prove",
            help="Run a target repo's own selftests: its unittest suite and its --selftest scripts.",
            handler="gameright.prove.prove:selftests",
            args=(
                prove_root,
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest (default 120)."),
            ),
        )
    )
    registry.register(
        Command(
            name="cases",
            group="prove",
            help="Show a tree's own prove cases as the routing table: the cases declared in design/prove_cases.yaml and the cases derived from the shot flows on disk (shot-<flow>, marked DERIVED) — every case with the areas it covers, its route (when patterns and status triggers), its judge kind and what runs, declared cases in declaration order, derived after them. A declared case of a derived case's name replaces it (the override) or skips it. A malformed declaration is refused in plain words; a tree with neither declaration nor flows is told so.",
            handler="gameright.prove.prove:cases_cmd",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="coverage",
            group="prove",
            help="Count a tree's prove cases (declared in design/prove_cases.yaml, plus the cases derived from the shot flows on disk) against its code map and its verdict ledger: per area the live, skipped and disabled cases standing for it; the uncovered areas; the unrouted cases (no route that can fire in this tree); the unproved cases (never run, stale since their last verdict, or standing failed — a standing failure naming the failure classes its verdict carried); the judge kinds in use; and the shot states the tree declares — reached when a proved shot case's flow stands for them, skipped when a reason is recorded, unreached and named otherwise. Nothing runs: this is a read over the case universe, the ledger and the shot declarations.",
            handler="gameright.prove.prove:coverage_cmd",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="caption-correspondence",
            group="prove",
            help="Exhaustive rendered-vs-stated text equality over a built artefact (issue #640): every card the stated forms file names must be presented exactly once in the artefact (an HTML file, or a directory whose .html files are all read) with equal text — a card is an element carrying the card attribute (--card-attr, default data-card), its rendered text its subtree's text — and every mismatch is reported with its card identity (blank, mismatch, unpresented, duplicate). With --population the artefact's presented cards join the population, so a presented card with no stated form is a mismatch too: the shipping-gate mode a build pipeline runs before a review pass. Equality is judged on the whitespace-collapsed form of both sides; a run examining no cards is INFO, never a vacuous pass.",
            handler="gameright.prove.prove:caption_correspondence_cmd",
            args=(
                Arg("artefact", required=True, help="The built artefact: one HTML file, or a directory whose .html files are all read."),
                Arg("card-texts", required=True, help="JSON file: a list of {\"card\": <id>, \"text\": <text>} entries — the artefact's own record of what each card is stated to say."),
                Arg("card-attr", default="data-card", help="The attribute carrying a card's identity in the artefact (default data-card)."),
                Arg("population", kind="flag", help="Judge the whole population: presented cards with no stated form are mismatches too."),
            ),
        )
    )
    registry.register(
        Command(
            name="prove",
            group="prove",
            help="Diff-driven verification: pick the checks a change set needs, run them, one verdict. Selection, the docs-size limit and the failure classes (drift / claim / stale) come from the tree's design/prove_rules.yaml when it carries one; without one, the built-in default ruleset selects as it always has. The tree's prove cases — declared in design/prove_cases.yaml and derived from the shot flows on disk — whose routes fire over the change set run after the checks, judged by their judge kinds and recorded in the verdict ledger (design/prove-ledger.jsonl), a failed case's failure classes joining the run's failed_classes; --case runs one named case alone; --job runs the work standing at one address instead of the change set's selection.",
            handler="gameright.prove.prove:prove",
            args=(
                prove_root,
                Arg("range", help="Git range to prove (e.g. origin/main...HEAD); default: the working tree."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
                Arg("baseline-base", help="Judge each selected baseline check's (docs-size / file-cap / script-cap) standing baseline against its version at this git ref, overriding any per-check baseline-base the tree's prove ruleset declares (issue #828)."),
                Arg("change-base", help="Judge each selected baseline check (docs-size / file-cap / script-cap) as a change against the baseline at this git ref (issue #873), overriding any per-check change-base the tree's prove ruleset declares: the working baseline files are read only as claims, new and grown debt against the ref's baselines fails, and stale is reported, never taxed, because it banks at landing."),
                Arg("case", help="Run only this one prove case by name — declared in design/prove_cases.yaml, or derived from the shot flows on disk (shot-<flow>) — whatever the change set selects: one case, one verdict, recorded in the ledger."),
                Arg("job", help="Run the prove work standing at this address (issue #1227): a door.job from the tree's design/routes.yaml — the checks and cases whose verdicts carry the address — or a bare door for every address under it. No change set is read; an address the routes do not carry is refused, and gd-load still needs --gates. Names a different run than --case; the two together are refused."),
            ),
        )
    )

    registry.register(
        Command(
            name="re-gate",
            group="prove",
            help="The delta-scoped re-gate (issue #1480): prove the delta since the ref the seat last gated at — --since, or the tree's re-gate marker (a git-directory state file a green re-gate writes, carrying the last-gated head and the main point it was gated against). The delta separates into the branch's own advance, main's advance and their intersection (issue #1544): a main-side-only delta that touches nothing the branch changed and no shared surface (the changelog fragments, the growth ledgers) carries the marker's verdict with no run at all, the marker advancing to the new head and main point; any other delta is judged by the umbrella over the branch-side span <main>...HEAD — the span the PR-range check reads — with its selection scoped to the branch's own advance plus the intersection, so base-side material is never judged as the branch's change. A span that cannot be separated falls back to the union range <since>...HEAD, named as the fallback. The verdict is the umbrella's own selection, unweakened; the run reports the separation's counts, and the marker advances to HEAD only on green. No --since and no marker refuses in plain words.",
            handler="gameright.prove.regate:re_gate",
            args=(
                prove_root,
                Arg("since", help="The ref the seat last gated at (a commit, a branch, a tag). Without it, the tree's re-gate marker supplies the point."),
                Arg("main", help="The main-side ref the span's other count is read against (default: origin/main). The verdict does not rest on it."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
            ),
        )
    )

    registry.register(
        Command(
            name="triage",
            group="prove",
            help="Speciate a red prove umbrella (issue #728): run the umbrella the way the failure arrived, read each failing check's own lines, and name every failure's species over the closed four — real defect (the check names something the change set itself broke; a failed case likewise), baseline banking (a size check's ratchet moved: stale entries bank on a plain re-save through the owning check's --save-baseline, new and grown debt is unbaselined and banks only as a deliberate raise with --allow-raise/--raise-issue recorded), a stale generated surface (regenerate with the owning command, never hand-edit), or registry divergence (the tree's generated catalog states commands this build's registry does not carry, so this build lags the tree's registry and its verdict cannot judge the change set — the tree build's verdict judges). A failure no tell names is reported indeterminate with its lines carried and no remedy invented. Triage performs no remedy: it names the species and the remedy each prescribes, and the close-out is a whole-umbrella re-run.",
            handler="gameright.prove.prove:triage_cmd",
            args=(
                prove_root,
                Arg("range", help="Git range to prove (e.g. origin/main...HEAD); default: the working tree."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
            ),
        )
    )

    registry.register(
        Command(
            name="cluster-report",
            group="status",
            help="The Refactorer constitution's per-cluster report format, as data: print the report skeleton (the change and its job id, every file cut with its bytes before and after, the changelog entry's path, what still stands over the floor, the next job the punch list names, the rough edges), or with --check validate a filled report against the format and the tree's own job table.",
            handler="gameright.prove.clusterreport:cluster_report_cmd",
            args=(
                prove_root,
                Arg("job", help="Stamp this job id (from the tree's constitution table) into the emitted skeleton."),
                Arg("check", help="Validate the filled report at this path instead of emitting the skeleton."),
            ),
        )
    )

    registry.register(
        Command(
            name="bot-status",
            group="status",
            help="The Refactorer's standing worklist for a tree: read the job table its constitution (protocol/refactorer.md) lays down, measure every job's punch list with the checks the table names (over-floor files and the sweep band, unconfessed duplicates, unmapped files, over-budget docs, the warnscan baseline), surface the tree's open task queue (design/tasks/) beside the jobs, report whether main moved since the last measurement, and name the next job — one job, one change, then stop.",
            handler="gameright.prove.botstatus:bot_status_cmd",
            args=(
                prove_root,
                Arg("dry-run", kind="flag", help="Measure and report, but record nothing: the wake state in design/bot-status.json does not move."),
            ),
        )
    )

    register_about(registry, "prove")
