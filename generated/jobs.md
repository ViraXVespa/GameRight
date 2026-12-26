# Job index

Generated from the command registry by `python -m gameright.core.generate`.
Do not edit by hand; change the definition and regenerate.

One row per command: the command, the first sentence of its help, and its group.

Producer: gameright 0.3.9 · registry: 240 commands · sha256: b5334d4d99f66e603df76efc3fcd34001d2f31096050b667d8db9ad78399d0e9

## look — Find things: lookups, summaries, route cards (read-only).

| Command | Job | Group |
| --- | --- | --- |
| `gameright look about` | Describe the look phase group and list its commands. | look |
| `gameright look changed` | Git-changed paths with sizes; --since a commit, or --history to compare paths. | look |
| `gameright look context` | Assemble a bounded context packet for an area, system, or keyword. | look |
| `gameright look facade` | List a facade script and its cluster-folder helpers, by size. | look |
| `gameright look func` | Show one GDScript or Python declaration, and nothing around it. | look |
| `gameright look output` | Page or search a stored command body by its output handle (q17): the whole body an over-budget command stored under _logs/output-store. | look |
| `gameright look route` | Print one routes.yaml door or job card; with neither, list the doors. | look |
| `gameright look scenes` | List .tscn nodes and attached scripts without dumping scene files. | look |
| `gameright look scripts` | Function inventory per .gd file: counts and the largest functions. | look |
| `gameright look stat` | Bytes, lines, BOM, EOL and indent for a path — no file-body dump. | look |
| `gameright look summary` | A job's last run in brief: verdict, failures, and tail from its run log. | look |
| `gameright look xref` | Text search in a tree: a per-file index, or every hit when there are few. | look |

## prove — Verify changes: gates, checks, smokes.

| Command | Job | Group |
| --- | --- | --- |
| `gameright prove about` | Describe the prove phase group and list its commands. | prove |
| `gameright prove affected-tests` | Affected-test selection for adopter CI (issue #844), the coupled form of a tree's tools/affected_tests.py placeholder: select the tests a change set touches, derived from the tree's own import graph and its design/affected.yaml declaration, each selected test named with its derivation. | prove |
| `gameright prove baselines` | Judge a tree's standing prove size baselines in one read (issue #725): for each baseline that stands — file-cap's, docs-size's (judged under the tree's prove-ruleset tiers) and script-cap's — run the owning check's own judgement and classify every entry: CURRENT (stands as recorded), BANKABLE (shrunk or vanished, none grew; a plain re-save banks them), RAISE (grew or unrecorded; a re-save refuses them without the raise pair), DEFECT (the check could not judge), UNJUDGED (the check examined nothing, or its toolset is not installed — named, never acquitted). | prove |
| `gameright prove build` | The one batch gate: import + script-cap + load-graph + gd-load over a Godot project, one verdict. | prove |
| `gameright prove caption-correspondence` | Exhaustive rendered-vs-stated text equality over a built artefact (issue #640): every card the stated forms file names must be presented exactly once in the artefact (an HTML file, or a directory whose .html files are all read) with equal text — a card is an element carrying the card attribute (--card-attr, default data-card), its rendered text its subtree's text — and every mismatch is reported with its card identity (blank, mismatch, unpresented, duplicate). | prove |
| `gameright prove cases` | Show a tree's own prove cases as the routing table: the cases declared in design/prove_cases.yaml and the cases derived from the shot flows on disk (shot-<flow>, marked DERIVED) — every case with the areas it covers, its route (when patterns and status triggers), its judge kind and what runs, declared cases in declaration order, derived after them. | prove |
| `gameright prove catalogs` | Check a tree's generated surfaces against the registry and its docs' gameright references against the command list. | prove |
| `gameright prove chunk-finish` | Finish an unused-sweep chunk (restored from the demo's check chunk-finish): run the unused sweep, plus script-cap, gd-load, file-cap and code-map check when the changed set needs them, and prove unless --no-prove; a failing phase reruns once. | prove |
| `gameright prove classify` | The CI classify derivation (issues #1399, #1734, #1966): classify a pull request's changed paths once, in the tool — the tests class from the tree's affected declaration (design/affected.yaml over the derivation's defaults), the wheels class from the package paths, and the per-package independence set from the packages' declared dependencies — and emit the verdict as GitHub outputs (tests, wheels, wheelhouse, indep) when GITHUB_OUTPUT stands in the environment, with the classification as the step summary when GITHUB_STEP_SUMMARY stands. | prove |
| `gameright prove contracts` | Check the command contract: every registered handler resolves, the CLI parser carries every command, and command ids and MCP tool names are unique. | prove |
| `gameright prove coverage` | Count a tree's prove cases (declared in design/prove_cases.yaml, plus the cases derived from the shot flows on disk) against its code map and its verdict ledger: per area the live, skipped and disabled cases standing for it; the uncovered areas; the unrouted cases (no route that can fire in this tree); the unproved cases (never run, stale since their last verdict, or standing failed — a standing failure naming the failure classes its verdict carried); the judge kinds in use; and the shot states the tree declares — reached when a proved shot case's flow stands for them, skipped when a reason is recorded, unreached and named otherwise. | prove |
| `gameright prove deps` | Check this machine against the toolsets' and the tree's deps.toml manifests: every dep they need, found or missing. | prove |
| `gameright prove docs-size` | Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first. | prove |
| `gameright prove dupes` | Duplicate-code sweep (godot-qa kit): duplicate functions, repeated blocks and literal-blind repeats; --gate checks them against the tree's allow file. | prove |
| `gameright prove extract` | Judge one named extraction (the Refactorer's gated flow): a dupes cluster key plus a receiving owner, ruled on by the measured-duplication, do-not-merge and owner-floor gates. | prove |
| `gameright prove facade-graph` | Analyze a tree's Python as the units its facade discipline ships (issue #1406): a facade and the pieces it fronts form one functional unit, reachability and liveness verdicts are stated per unit (live / string-reached / test-only / dead — dead fails), and the whole's shape is reported per unit: facade layering, hollow re-export pieces, code blocks repeated inside the unit, and function families implemented in parallel under one role suffix. | prove |
| `gameright prove file-cap` | Cap files per configured file type: size cap and duplicate basenames for the types design/routes.yaml declares (defaults: python and gdscript at 10000 bytes; the dupe rule counts per type in its declared scope — package for python, roots for gdscript — or off, with a dupe_allow list). | prove |
| `gameright prove floor-check` | Judge a tree's declared language-version floors (issue #843): each pyproject's requires-python floor judges its subtree's Python (parsed on the floor's grammar, scanned for the catalogued stdlib names and kwargs added after the floor), project.godot feature floors are reported, and the workflow files' Python and Godot version pins are judged against the lowest declared floor of their language. | prove |
| `gameright prove format` | Format check (gdtoolkit): every .gd in the tree against gdformat's --check reading, findings reported under the output contract — read-only, nothing is reformatted, and there is no fixing form. | prove |
| `gameright prove gd-load` | Load scripts inside the real Godot project (autoloads present): a parse or compile error fails. | prove |
| `gameright prove import` | Headless editor import of a Godot project, then a static load of every live script. | prove |
| `gameright prove load-audit` | Audit one Build session's reads before its first ask, from its chat_history.jsonl (restored from the demo's check load-audit): the reads by kind, which of them the session never named again, and where the slice start and route listing ran. | prove |
| `gameright prove load-graph` | Check design/routes.yaml against the design docs: routed docs exist, design docs are routed, and the declared routes buckets (conflicts_with, boot_max, fetch_ban, boot_budgets) hold; the design/protocol indexes against the filesystem: index rows resolve, docs carry rows; and no doc declared with the index vocabulary's not-started word carries a filled-in Decided record. | prove |
| `gameright prove mcp-parity` | Check MCP parity over the status, signal and watch roots (issue #1191): the server's tools/list against the registry, every scope op classified in the server's ACCESS table, the dispatch refusal set exact, and every scope op exercised through an in-process read-only server. | prove |
| `gameright prove message-scan` | Scan commit messages in a git range for armed strings (issue #839): the built-in classes refuse the CI-skip directive in its bracketed and trailer forms, and a tree's own classes stand in design/message-scan.toml — a needle may be a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. | prove |
| `gameright prove prove` | Diff-driven verification: pick the checks a change set needs, run them, one verdict. | prove |
| `gameright prove re-gate` | The delta-scoped re-gate (issue #1480): prove the delta since the ref the seat last gated at — --since, or the tree's re-gate marker (a git-directory state file a green re-gate writes, carrying the last-gated head and the main point it was gated against). | prove |
| `gameright prove release` | Release-mode proof (restored from the demo's gate release): on a scratch copy of the tree, optionally export the configured release preset, launch Godot with the configured drive script and extra arguments, and pass only when the run exits 0, prints the expected marker and shows no script error. | prove |
| `gameright prove script-cap` | Check a Godot tree's scripts: duplicate .gd basenames, strays outside the code roots (design/routes.yaml code_roots; default scripts/ + tools/data/), and the size cap. | prove |
| `gameright prove selftests` | Run a target repo's own selftests: its unittest suite and its --selftest scripts. | prove |
| `gameright prove smoke` | Run a Godot project's smoke phases: one surface, --mode headless (bot/CI) or display (PC). | prove |
| `gameright prove style` | Style lint (gdtoolkit): gdlint's findings over every .gd in the tree, each row carrying the file, line, rule and the program's words — read-only. | prove |
| `gameright prove triage` | Speciate a red prove umbrella (issue #728): run the umbrella the way the failure arrived, read each failing check's own lines, and name every failure's species over the closed four — real defect (the check names something the change set itself broke; a failed case likewise), baseline banking (a size check's ratchet moved: stale entries bank on a plain re-save through the owning check's --save-baseline, new and grown debt is unbaselined and banks only as a deliberate raise with --allow-raise/--raise-issue recorded), a stale generated surface (regenerate with the owning command, never hand-edit), or registry divergence (the tree's generated catalog states commands this build's registry does not carry, so this build lags the tree's registry and its verdict cannot judge the change set — the tree build's verdict judges). | prove |
| `gameright prove unused` | Dead-code sweep (godot-qa kit): unreachable files, funcs and vars by reference graph from the project's real roots (report only; nothing is deleted). | prove |
| `gameright prove warnscan` | Warning sweep: run a Godot project headless, parse warnings/errors into findings, diff against a baseline. | prove |
| `gameright prove word-ban` | Census a tree's hand text against the banned word classes it declares (issue #1900): the classes stand in design/word-ban.toml — a name plus needles, each a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. | prove |

## lint — Code hygiene writers: split, move, requal, blanks — they rewrite GDScript.

| Command | Job | Group |
| --- | --- | --- |
| `gameright lint about` | Describe the lint phase group and list its commands. | lint |
| `gameright lint blanks` | Collapse consecutive blank lines to one (BOM and line endings kept; strings and fences are content). | lint |
| `gameright lint hostify` | Advisory hostify / := scan over live .gd under the tree's code roots (restored from the demo's lint hostify): lists SHADOW_HOST, INFER_LOAD, INFER_FAC, INFER_GET, MOTION_UNQUALIFIED, CORRUPT_NAME and HOST_TRAILING_COMMA hits. | lint |
| `gameright lint move` | Move or rename a facade cluster (git mv) and rewrite every reference to it. | lint |
| `gameright lint pysplit` | Outline a Python file's top-level units, split it mechanically from a plan, or list stale references to a split path. | lint |
| `gameright lint requal` | Qualify names that moved to helper modules: bare uses become Mod.name. | lint |
| `gameright lint split` | Split a GDScript into a facade plus cluster-folder helpers (a plan names what moves). | lint |

## shot — Produce evidence: screenshots, flow captures, bake checks.

| Command | Job | Group |
| --- | --- | --- |
| `gameright shot about` | Describe the shot phase group and list its commands. | shot |
| `gameright shot bake` | Run declared bake steps (generalized from the demo's bake camp/ground/frames/soles): a JSON config declares each step's name, command or script, arguments, inputs and outputs. | shot |
| `gameright shot bake-check` | Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch); the pairs are the tree's declaration in tools/data/bakes.json. | shot |
| `gameright shot campaign` | Run a capture campaign over many builds: per build a shot movie capture, a probe verification, and a checkpoint in a progress record; resumable, with verified builds skipped on the record. | shot |
| `gameright shot capture` | Capture a posed-camera postcard of one scene through the game's shot protocol. | shot |
| `gameright shot crop` | Crop one region of a PNG and enlarge it (nearest-neighbour). | shot |
| `gameright shot curve` | Playtest curve (restored from the demo's perf curve): reads run records from a SQLite playtest db and prints the floor/cycle, weapon/skill, weapon/floor and combat-affix slices plus the level-gap histogram. | shot |
| `gameright shot diff` | Before/after pixel diff of two PNGs, or two folders paired by file name. | shot |
| `gameright shot flow` | Run one scripted shot flow: scripted input, shots, and asserts in one Godot boot. | shot |
| `gameright shot flows` | Survey the shot flows in a tree: one line per flow, no pictures taken. | shot |
| `gameright shot fullmap` | The whole dungeon floor in one PNG: the game's sweep op tiles the floor, this stitches the tiles and scores the seams. | shot |
| `gameright shot gaps` | UI states with no shot flow, and flow problems, from a tree's states.json. | shot |
| `gameright shot inspect` | Named image facts about one PNG: describe, blank, contrast. | shot |
| `gameright shot movie` | Record a catalog movie (tools/data/movies.json): scenario setup plus an input timeline, cut between its marks into an MP4. | shot |
| `gameright shot ocr` | Read a PNG (or one box in it) with the local Tesseract and rate the read ok/weak/fail (confidence, x-height, contrast, optional expected text). | shot |
| `gameright shot protocol-emit` | Write the generated shot-protocol artifact (the --gameright-shot-* flags and value shapes, flow keys, SHOT: mark formats, and error needles) at a path the consumer declares. | shot |
| `gameright shot review` | A second opinion on PNGs: stage them with a job file in a scratch folder and run an external reviewer program over them; its report.md verdict is the result. | shot |
| `gameright shot show` | Stage picture sheets in one prove-view folder (one sheet per group) and open the first sheet. | shot |
| `gameright shot textsize` | On-screen text sizes per screen and viewport in CSS px, from tools/data/text-size.json; --gate fails on under-floor text in gated viewports. | shot |
| `gameright shot timeline` | Capture a deterministic timeline stage (tools/data/timelines.json): a frame-driven director with no shot-protocol handler, recorded with Godot's movie maker at a fixed fps and checked against its declared frame count and size, with a per-frame sha256 manifest. | shot |
| `gameright shot tutorial` | How-to-Play screenshots from tools/data/tutorial_shots.json: check the manifest, or --run to capture and stage every topic's frame. | shot |
| `gameright shot zoom` | Enlarge regions of a shot, from its full-size original in full/ when one is kept; several regions become one labeled montage. | shot |

## media — Media utilities: ffmpeg clip edits, placeholder SFX.

| Command | Job | Group |
| --- | --- | --- |
| `gameright media about` | Describe the media phase group and list its commands. | media |
| `gameright media animatic` | Assemble an animatic from still panels: per-panel holds under slow push-ins, hard cuts, a white gutter-flash at page turns, and a sound-design cue layout (no score) — panels manifest + dwell map in, MP4 + timeline manifest out. | media |
| `gameright media audiocheck` | Verify a delivered file's audio against its source: template offset in ms, the attack peak's frame, RMS continuity, the closing fade — verdicts in plain words. | media |
| `gameright media book` | Compose a panel book: panels paginated into comic pages (borders, gutters, page numbers) plus a PDF, text cards materialised, and the shared data model (manifest / pages / dwells) written back out in the shapes media animatic consumes. | media |
| `gameright media capture-review-media` | Capture a build's pages for visual review: every HTML page under the build tree, photographed full-page at both widths (wide 1440x900, narrow 390x844) in a headless browser over a local serving, filed as one stamped set per build head — the standing capture a review step invokes instead of staffing screenshots by hand. | media |
| `gameright media clip` | ffmpeg clip edits: info, trim, crossfade join, caption, side-by-side, X/GIF export, crop, zoom, fit, wipe, pip, mark, plus the compose layer (ba, punch, callout, montage, spec). | media |
| `gameright media composite` | Compose a panel: locked master plate + keyed layers at their record sizes, silhouette shadows, a shade-transfer polish — then verify the frame against its build record (subjects at record sizes, plate unchanged outside them). | media |
| `gameright media frames` | Sample stills from a clip (head/mid/tail by default; or 25%, 12.5s, f40) — one PNG and one manifest line per position. | media |
| `gameright media freezescan` | Per-clip freeze statistics (runs, frozen total, worst run) from ffmpeg's freezedetect — the first-pass motion check, with optional verdict limits. | media |
| `gameright media joincheck` | Verify a joined file against its source segments: sequential frame counts, boundary frames classified against both sides, and the exit frame held to its max-diff contract. | media |
| `gameright media letter` | Letter a panel book's panels from a lettering map: speech balloons with tails, double-border radio boxes, caption boxes and sfx, word-wrapped and auto-fit — lettered panels plus the manifest naming them out. | media |
| `gameright media seqextract` | Extract named frames by sequential decode — the extractor that stays honest on joined files whose stream parameters change mid-stream, where ffmpeg's frame-counting filters restart their count. | media |
| `gameright media sfx` | Placeholder SFX wavs from a cue spec (sine/noise/mix/cat synth graphs). | media |

## img — Image operations on the imglib package: chroma keying, matte checks, image diffs.

| Command | Job | Group |
| --- | --- | --- |
| `gameright img about` | Describe the img phase group and list its commands. | img |
| `gameright img compare` | Pixel diff of two images with the imglib metrics (score, changed share, regions). | img |
| `gameright img info` | Describe one image: size, alpha, content box, palette (imglib look.describe). | img |
| `gameright img key` | Key one chroma plate to alpha with the imglib staged keyer (matte.key). | img |
| `gameright img keytest` | Golden-set keying regression against truth mattes (restored from the demo's media keytest): each truth is composited over a hard synthetic plate and keyed again, and the demo's metrics are judged against the expected-values file. | img |
| `gameright img matte` | Inspect a keyed picture: alpha facts plus the plate-bleed halo check; bleed fails. | img |
| `gameright img remap` | Repaint a generated chroma plate to exact #FF00FF (the demo's plate-remap). | img |

## ship — Release: exports and publishing.

| Command | Job | Group |
| --- | --- | --- |
| `gameright ship about` | Describe the ship phase group and list its commands. | ship |
| `gameright ship check` | Prove a tree's declared ship target is ready to export: config, preset, Godot binary, export templates for its version, version source — or, for a declared content site, its source folder and index page. | ship |
| `gameright ship export` | Export the tree's declared ship target (design/routes.yaml): pages (Web build + postexport stamp, or a declared content site assembled as-is), or itch (preset export, verified, version-stamped, optional upload zip). | ship |
| `gameright ship mips` | Enable texture mipmaps on the 3D world imports (folders: the ship section's mip_dirs in design/routes.yaml, defaulting to assets/sprites, assets/tiles, assets/props, assets/fx). | ship |
| `gameright ship notes` | Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload. | ship |
| `gameright ship pages-hash` | Print a stable hash of the game-affecting export inputs, so a Pages build can skip a full Godot export when it has not moved (restored from the demo's release pages-hash, generalised: the inputs are declared in design/pages-hash.toml, else project.godot, export_presets.cfg and the code roots). | ship |
| `gameright ship postexport` | Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, and the streamed music the tree declares (ship section's music in design/routes.yaml, or --music) copied in; a tree that declares no music stamps without it. | ship |

## doc — Docs and numbers: documentation, tunables, catalogs.

| Command | Job | Group |
| --- | --- | --- |
| `gameright doc about` | Describe the doc phase group and list its commands. | doc |
| `gameright doc changelog` | Changelog mechanics: check entries, suggest the next version, land a change (assign its entry's number at landing), assemble a release under the version the releaser names. | doc |
| `gameright doc code-map` | The design/code-map.md table: check coverage, print a row, patch a row, sync the map with the tree, sweep a system. | doc |
| `gameright doc drift` | Restated-fact drift guard: judge the facts the tree declares in design/drift.toml — a value, a set, a byte-identical copy, or relative links, each restated in more than one home — and fail naming both statements and their homes when the restatements disagree. | doc |
| `gameright doc mcp` | Serve the command registry as an MCP server over stdio: every command as a tool, read-only unless --write. | doc |
| `gameright doc mcp-fresh` | Read the version an attached MCP serve carries and its distance from landed main — the served checkout's head against origin/main, or the installed build's provenance where no checkout stands behind the serve — then refuse or refresh a stale serve for a setup or a walk, and say which. | doc |
| `gameright doc mcp-providers` | Declared MCP providers (issue #998): the MCP servers toolsets declare as command providers in their bundled data/mcp-providers.toml. | doc |
| `gameright doc mcp-verify` | Verify an MCP attachment mechanically: launch the server (this install's own `gameright doc mcp` unless --server names another command), read its server_info, compare its served catalogue against the tree's generated one, prove dispatch with one read-class call, and print the lag verdict. | doc |
| `gameright doc new` | Scaffold one design or protocol doc in one command: the doc file with its prescribed header, its door (design) or gate (protocol) entry in design/routes.yaml, and its row in the folder index — refusing in plain words before writing anything when the name is taken or the kind/lifecycle is outside the vocabulary the tree's own index declares, and finishing by running prove load-graph over the result. | doc |
| `gameright doc patch` | Bounded, idempotent doc edits: replace, ensure-line, set-read-when, write, replace-file, apply, check. | doc |
| `gameright doc prune` | Prune old run logs under _logs/ to a total-size budget. | doc |
| `gameright doc roadmap` | The design/roadmap.yaml single source of truth: init, pillar, milestone, add, set, list, show, render, check, diagnose, issues, sync, batch, milestones, capture. | doc |
| `gameright doc routes` | Agent routes: the capability model that classifies an agent as Local, Cloud or Web — render the routes and agent profiles a tree declares under the boot section of design/routes.yaml, or classify an agent by answering the four capabilities (--reach, --code, --execution, --persistence, all four together). | doc |
| `gameright doc skills` | The agent skills bundled with GameRight — procedures an agent loads whole and follows start to finish: list them, or print one with doc skills <name>. | doc |
| `gameright doc task` | Shared task files in design/tasks/: list, show, new, update, done, compact, index, check. | doc |
| `gameright doc tunable` | The numbers layer in design/tunables*.md: get, set, add, list, diff, range single rows. | doc |

## setup — Set up a tree: generated wiring that puts the tools' checks to work.

| Command | Job | Group |
| --- | --- | --- |
| `gameright setup about` | Describe the setup phase group and list its commands. | setup |
| `gameright setup ci` | Generate the GitHub Actions workflow for this tree's GameRight checks (.github/workflows/gameright.yml); a tree carrying a surface with a render also gets the generated-surfaces job, which runs the verify-only read (`setup verify`) — CI checks that committed generated files match their sources and authors nothing (issue #1307). | setup |
| `gameright setup consolidate` | Generated-file consolidation as one script call (issue #1403): the post-merge sibling of setup generate. | setup |
| `gameright setup generate` | Generated files, pulled and remade before a pull request opens (issue #1505): the one call that performs the pull and the remake as a single programmatic step in the seat's own tree. | setup |
| `gameright setup hooks` | Generated files, regenerated at commit time (issue #1213): a pre-commit hook regenerates the generated surfaces a commit touches and stages what they change into the commit being made, so the surfaces ride the commit that causes them and no bot authors them after the fact. | setup |
| `gameright setup install-check` | Read the installed GameRight distributions back and judge them against the expected version (issue #782): the install route's read-back, so a stale install is refused in plain words at install time instead of surfacing later as a gate that cannot pass. | setup |
| `gameright setup merge-driver` | Generated files, merged by regeneration instead of as text (issue #840). | setup |
| `gameright setup pretool` | The pre-tool denial hook (#1370): registers python -m gameright.core.pretool as a PreToolUse hook under .grok/hooks/ and records the project's setting in design/pretool.json. | setup |
| `gameright setup proof` | The setup proof record in SETUP_NOTES.md (issue #539): the closing checks' verdicts stand while their inputs stand, so a returning session does not re-run what is already proved. | setup |
| `gameright setup starter` | Lay down the design/protocol starter: the minimal core (slim AGENTS.md router section, design index, routes.yaml skeleton, first-topic door, code map, tunables, the core protocol docs, the Refactorer constitution when the cloud route is declared — protocol/refactorer.md, the Cloud route's maintenance charter: the chartered cutter role and its job table of goal statements — and design/prove_rules.yaml, the prove umbrella's default selection declared as data) plus any opt-in modules named with --module and the agent routes and profiles named with --route/--agent (one protocol/route-<route>.md per route, per-profile incorporation files and setup docs, all recorded under the boot section of design/routes.yaml); generated surfaces come from their owning commands (doc roadmap, doc task, setup ci), and the run finishes by passing the laid-down tree's own checks. | setup |
| `gameright setup verify` | Generated files, verified against their sources — the verify-only read (issue #1307): every surface the merge driver declares (the registry surfaces, the roadmap render, the code-map sync, the size baselines, the CI workflows, a carried showcase site; the benchmark summaries stand outside the set, under their own retirement grade) is rendered twice in a scratch worktree of the committed tree (HEAD) — one worktree per surface, so each surface is judged against the judged tree alone — through the same dispatch the commit-time hook and the merge resolver run, the two passes standing on one board snapshot, and the committed files are compared against the settled render. | setup |

## status — Report progress from watched-repo packets, and the Refactorer's worklist.

| Command | Job | Group |
| --- | --- | --- |
| `gameright status about` | Describe the status phase group and list its commands. | status |
| `gameright status active-check` | Cross-check the driver checkpoint's Active Work block against the watched repos' live boards: every stream the block names must have live work, and every stream with live work must be named. | status |
| `gameright status bot-status` | The Refactorer's standing worklist for a tree: read the job table its constitution (protocol/refactorer.md) lays down, measure every job's punch list with the checks the table names (over-floor files and the sweep band, unconfessed duplicates, unmapped files, over-budget docs, the warnscan baseline), surface the tree's open task queue (design/tasks/) beside the jobs, report whether main moved since the last measurement, and name the next job — one job, one change, then stop. | status |
| `gameright status bullets-gather` | Assemble the draft brief for the report's Notable Work bullets from the last packet's lists, the config's receipts batches, and the checkpoint's Completed Work block — each item sourced, an unreadable source a named gap. | status |
| `gameright status claim` | The §3 claims protocol's acting half, on one issue (--repo owner/name, --issue N, --agent NAME): post the /claim grammar block and apply the board's claimed label in the same act. | status |
| `gameright status claims-check` | Read the claims ledger across the watched repos: every §3 claim parsed in the §3 grammar, its liveness computed over 2 hours. | status |
| `gameright status claims-event` | Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): a well-formed /claim or /release block posted, or an issue closed, gets the claims sweep's acts on that issue; anything else is ignored, its reason named. | status |
| `gameright status claims-sweep` | Sweep a repo's claim-carrying issues once, judging each through the claims ledger: the claimed label reconciled to the live claims, a lapsed claim's pool return named on its issue, a collision named with both claimants and lifted when it clears. | status |
| `gameright status closure-sweep` | The close-time sweep for one issue (--repo owner/name, --issue N): open linked issues and PRs, un-ingested sets, un-presented cases, carved-out limits. | status |
| `gameright status cluster-report` | The Refactorer constitution's per-cluster report format, as data: print the report skeleton (the change and its job id, every file cut with its bytes before and after, the changelog entry's path, what still stands over the floor, the next job the punch list names, the rough edges), or with --check validate a filled report against the format and the tree's own job table. | status |
| `gameright status decisions-check` | Verify the open-decisions register (--register PATH, or the decisions: path in design/status.yaml, or open-decisions.md): a Decided entry must carry its citation; an Open entry whose subject stands decided is stale. | status |
| `gameright status dispatch` | Render the brief for one dispatch record (--entry PATH): its authority quote resolves verbatim against its cited source before the brief prints. | status |
| `gameright status dispatch-check` | Verify the dispatch store (--store, the dispatch: path, or dispatch.d at the root): every entry's authority quote resolves verbatim; the gates half compares each entry's named gates with the registry. | status |
| `gameright status figures-check` | Verify a filing's claimed counts against the record files they claim about: the counts the sources (--source PATH, repeatable) actually contain — a registry's entries and totals, a table's rows and column sums, a verdict line's labelled count — each with its file and line, the claimed figures (--claims PATH) beside them, disagreements flagged. | status |
| `gameright status friction-scrape` | The friction scrape's ledger: name the pool entries no scrape has dispositioned (--pool against --state's consumed set), or record dispositions (--record, --run); consumption hides an entry from the other path. | status |
| `gameright status gate-check` | The dispatch-time consultation of the approval-gates registry (issue #1043): read the registry (--registry, the gates: path, or gates.md) fresh and judge one act, stated in stated scope terms (--term, repeatable; --act names it for the record), against it. | status |
| `gameright status gates-check` | Verify the Author's approval-gates registry: the registry (--registry, the gates: path, or gates.md) read fresh. | status |
| `gameright status gauges-check` | Cross-check the watched repos' roadmap gauges: each repo's committed roadmap-badge.json against the packet's recomputed figures — a divergence is named with both figures, failing the run; an unreadable badge leaves the gauge UNMEASURED. | status |
| `gameright status generate` | The Status Update flow's second request (issue #961): compose the report from populate's staging file and the caller's notables file (JSON, per-repo separated) and write it as an editable file under status-flow/. | status |
| `gameright status issue-event` | Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): an issue opened or edited, or a comment created, gets the sorter's per-issue pass; anything else is ignored, its reason named. | status |
| `gameright status issue-route` | Route a batch selected on the derived axes (--row, --door, --state, --desk, --needs) to a desk (--to-desk): the membership prints first, and only --execute posts the /route statement and moves the desk: label. | status |
| `gameright status issue-sort` | Sort a repo's open issues once, judging each through the rows check's own read: the row: label cache reconciled to the derivation record, the settings' default desk applied where no desk stands, each act and the suggested row named in a sort comment. | status |
| `gameright status lag-check` | Read the lag stamps on the surfaces named with --surface PATH (repeatable): each carries a stamp line naming its last reconciliation, its basis, and its bound; the run names each surface fresh, stale, unstamped or malformed. | status |
| `gameright status landing-check` | Run the tree's checks before a PR opens: PASS, or MISS with the fix verbatim. | status |
| `gameright status landing-receipt` | Assemble the standard landing receipt for one PR or a set (issue #1041) from live reads through gh: the PR read, its head's whole check-runs read, one read per issue the PR's record links, and the head branch's standing — composed with pr-verify's own verdict over the same reads, every fact traced to its read and a fact no read settles named unsettled. | status |
| `gameright status mechanism-check` | Gate the driver checkpoint's next steps on live mechanisms (R6): every mechanism a step names is resolved against its substrate. | status |
| `gameright status orient` | Serve the tree's orientation bundle — version, landing checks, prove rules, rulings — each from its declared source. | status |
| `gameright status packet` | Poll the watched repos and write one status packet, windowed per requester since its last run. | status |
| `gameright status populate` | The Status Update flow's first request (issue #961): perform the packet read, advance the watermarks to each repo's read finish, and write the staging file plus one PR report file per tracked repo under status-flow/. | status |
| `gameright status pr-sweep` | Sweep a repo's open PRs for the ones that cannot verify themselves: a non-draft head at zero judged runs past grace, or a head message carrying a CI-suppression directive, earns a block comment and the block label; a stalled conflicted or unverifiable head is named cure-ready; blocks lift on a settled-green head. | status |
| `gameright status pr-verify` | A PR's merge verdict: the canonical check-runs read (--check-runs) judged by the fixed rules — settled runs only, failures dominating, an empty read is no state — with the PR read (--pr-read), a merged one making the landing verdict. | status |
| `gameright status receipts-check` | Check a receipts batch's coverage against its board: every merge on the named repo(s) in the window (--since to --until, read through gh) must appear in the batch (--batch PATH, or - for stdin) in the checkable form. | status |
| `gameright status receipts-draft` | Draft the receipts batch's skeleton for the window (--window to --until) from the named board(s): one block per landing (PR, merge sha, issue, branch standing, the final head's check counts), outcome lines left as slots. | status |
| `gameright status record-append` | Append a dated entry to an agent record file and maintain its index (issue #1049): the entry (--title under the calendar date of --at, an ISO 8601 instant) is filed as a block in the file's standing format and its line written or refreshed in the index — a separate file (INDEX.md beside the record by default) or a section of the record itself, the format stated by --config (a TOML file: heading and index_line templates, one index placement), never by code. | status |
| `gameright status report` | Generate the packet and render the status report: the packet's clocks, Active Work from the driver checkpoint, and the Progress lines; the only hand-written input is the bullets file the config names. | status |
| `gameright status rows-check` | Compare every open issue's row: label with its derivation record's row, on every watched board, naming each mismatch — disagreement, record without label, label without record, second label, undeclared row. | status |
| `gameright status scripture-check` | Verify the ruling records' quoted spans against their cited sources: a span the source does not carry, a span standing in a longer sentence, or a record with no cited span. | status |
| `gameright status seat-span` | Record one seat's cycle as phase spans (issue #1480): setup, survey, build, the Prove leg's two halves as separate figures (--prove-cheap the local gates, --prove-heavy-local a heavy suite run locally), CI wait, re-gates and landing, appended to the seat-span store (--store, the seat_spans: path, or seat-spans.d at the root). | status |
| `gameright status seat-table` | Render the seat-span store as the phase table (issue #1480): one row per recorded seat with its spans, and the medians under it — the whole store's, and the small builds' own against the acceptance's 30 minutes. | status |
| `gameright status signal` | The go-signal for gated work, or its refusal: every gate naming the work (--work) must stand RELEASED with its releasing event cited, or carry a cited Override — a WAITING or PARKED gate refuses, as does a defective registry. | status |
| `gameright status source-check` | Verify a decision document's checkable factual claims against their live sources: the claims (--claims PATH), one per line in their stated forms — a PyPI package's existence and version (and the family under its stem), a domain's registration state read by RDAP, a GitHub handle's existence, a count re-run under the method the claim itself states, a quotation read at its source — each reported verified, refuted (with the deciding read), or unverifiable (with its reason). | status |
| `gameright status verify-check` | Verify the evidence records behind map-moving claims in the named sources: each claim must carry its evidence block; a re-readable substrate is re-read and compared, an unreadable one leaves it unresolved. | status |

## flow — The declared job cycle: GUIP steps as data — declare, toggle, and check the pipeline before it runs.

| Command | Job | Group |
| --- | --- | --- |
| `gameright flow about` | Describe the flow phase group and list its commands. | flow |
| `gameright flow check` | Read the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) and judge its coherence before anything runs: PASS with the assembled plan — each step's owner, kind, language, and every need beside its source, skipped steps named as recorded absences — or a plain-words refusal naming every defect. | flow |
| `gameright flow gather` | Run the declared pipeline's gather step once, under its selected arm, and write the run record (flow-runs/<run-id>/): the assembly arm derives its targets from the task and assembles the packet deterministically; the agent arm assigns the step's language and completes when the session's packet is deposited (--packet FILE) at the contracted path. | flow |
| `gameright flow implement` | Run the declared pipeline's implement step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the understand's approach standing in the record, or — with understand off — the recorded absence, with the task and the packet as the whole brief) with the step awaiting; the completing invocation deposits the session's diff (--diff FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. | flow |
| `gameright flow prove` | Run the declared pipeline's prove step once and write the run record (flow-runs/<run-id>/): the step is a harness step binding directly to the prove-cases machinery — selection by the change read out of the run's diff artefact (a baseline capture over every live case when the diff stands as a recorded absence), the selected cases run through the shipped runner, and the verdicts artefact (verdicts.md) is read back from the tree's verdict ledger with the coverage read's four zeros, sealed into the record with the outcome (PASS, FAIL with its failure classes, or UNPROVED). | flow |
| `gameright flow review` | Seat the review of a run's built diff under the opposite-route rule (issue #746): the reviewer is chosen from the profiles the tree declares under boot.profiles in design/routes.yaml by route distance from the builder (--builder, a declared profile) — the farthest seat wins, the seat and its reason are stated on the run's record, and a roster naming no profile but the builder seats the builder under the named same-engine disposition, never a silent fallback. | flow |
| `gameright flow steps` | Render the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) as the pipeline view: every step in declaration order with its owner, kind, language, needs with their sources, and produces — skipped steps shown as skipped. | flow |
| `gameright flow understand` | Run the declared pipeline's understand step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the gather's packet standing in the record, or the recorded absence with gather off) with the step awaiting; the completing invocation deposits the session's approach (--approach FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. | flow |

## watch — The PR watcher: register a PR and receive one event when its CI settles green or red, instead of polling.

| Command | Job | Group |
| --- | --- | --- |
| `gameright watch about` | Describe the watch phase group and list its commands. | watch |
| `gameright watch label-check` | Read one registered PR's claimed changelog labels against the live chain, from a checkout of its branch (--checkout DIR standing on that branch), and fire the named transition — 'entry label stale: the chain moved' — into the sink (--sink) when a landing ahead of the PR has taken a label its entry claims. | watch |
| `gameright watch list` | List the PR watcher's standing registrations and how many settled transitions stand fired on record, read from the watch state (--state). | watch |
| `gameright watch queue` | The landing queue (issue #745): state the order the repo's registered PRs land in, from saved reads — one check-runs read per PR in --reads DIR (named pr-<N>-check-runs.json, an optional saved PR read beside it as pr-<N>-read.json, the Actions form's names) and the base branch's own check-runs read at --main-read FILE. | watch |
| `gameright watch reconcile` | The watcher's fallback: judge one saved check-runs read (--check-runs FILE, the canonical get_check_runs output) for one registered PR (--repo, --pr) through the same verdict core the webhook path uses, and append any settled event to the sink (--sink). | watch |
| `gameright watch reconcile-act` | The watcher's hands: perform the reconciliation a named transition triggers, for one registered PR (--repo, --pr) from a saved pull-request read (--pr-read FILE) over a checkout of its branch (--checkout DIR). | watch |
| `gameright watch reconcile-course` | The stale-PR merge-up and regeneration course (issue #1929): read one PR's board — its head's check runs and every failing check's own lines (annotations and job log) — and speciate its red from those lines, never from a check's name alone, through the standing tools' own staleness vocabulary (the baselines derivation's refusals and banked-record states, the generated surfaces' stale statements, the catalogs check's derived-content payload). | watch |
| `gameright watch register` | Register a PR with the PR watcher: repo (--repo OWNER/REPO), PR number (--pr) and the event's destination (--destination — the desk, chat or queue that will act on the settled event); --branch records the PR's head branch, the fallback the watcher resolves a delivery by when its payload names no PR. | watch |
| `gameright watch serve` | Run the PR watcher's webhook endpoint until stopped: a stdlib HTTP service (--host, --port) that verifies each delivery's signature against the watch secret ($GAMERIGHT_WATCH_SECRET, or --secret-file outside the repo — never the state file, never printed, and the service refuses to start without one), folds check_run/check_suite payloads into the watch state (--state) — pull_request payloads fold their mergeable fact beside the verdict, and a settled-green PR standing conflicting fires its own named transition, as does a conflicting PR no verdict stands fired for (the waiting-conflicted transition) — and appends each settled transition's event record to the sink (--sink, default watch-events.jsonl beside the state). | watch |
| `gameright watch unregister` | Remove a PR's registration from the PR watcher (--repo, --pr): no further events fire for it. | watch |
| `gameright watch verdict` | Replay one recorded webhook payload (--payload FILE, --event check_run/check_suite) at the watcher's verdict core over a throwaway state seeded from --repo/--pr, and print what it settles: held, or the event record it fires. | watch |

## sweep — Sweep a repo's public surfaces for a banned text class: enumerate the hits, excise the blocks that stand alone, queue the rest for judgement.

| Command | Job | Group |
| --- | --- | --- |
| `gameright sweep about` | Describe the sweep phase group and list its commands. | sweep |
| `gameright sweep read-back` | Verify one published surface against the intended text (issue #1044): fetch the surface (--surface FILE or URL — a repo file, a wiki page, a store page) and diff it line by line against the intended text (--intended FILE, the staging copy the edit was made from). | sweep |
| `gameright sweep retire-act` | Act on the retirement verifier's verdicts (issue #1048): for each named directory, gather the same evidence set and render the same disposition as retire-verify, then hand the verdict — never a bare path — to the actuator. | sweep |
| `gameright sweep retire-restore` | Restore one directory trashed by retire-act, whole, by its recorded trash id (issue #1048): the entry returns to its original path and the record is marked restored. | sweep |
| `gameright sweep retire-verify` | Verify worktrees and working directories for retirement (issue #1047): for each named directory, gather the full evidence set — git state (clean/dirty, branch, HEAD), whether its commits stand in the repo's main (--main, default main), unpushed commits, open PRs on its branch (through gh), live-process references, and consumer references across the config surfaces --consumer-root names — and render a disposition from the fixed table: safe-to-remove, holds-unmerged-work, or disqualified, with the reason. | sweep |
| `gameright sweep stale` | Sweep named surfaces for retired terms (issue #1044): the retired-terms list (--terms FILE — one term per line, verbatim; blank lines declare nothing and a term listed twice is one term; matching is literal and case-sensitive, the list carrying its variants explicitly, in the pattern corpus's discipline) against every named surface (--surface FILE or URL, repeatable — repo files, wiki pages, fetched public pages). | sweep |
| `gameright sweep surface` | Sweep one repo's public surfaces for a banned text class named by a pattern corpus (--patterns FILE: one literal pattern per line, each tagged by class — `grant` for an invocation of the class, `record` for a ruling record or provenance recital). | sweep |

## signal — Movement signaling: the append-only journal over the systems of record, its adapters, router, reconciler and measures. An excludable module — adopted per repo, never required by core.

| Command | Job | Group |
| --- | --- | --- |
| `gameright signal about` | Describe the signal phase group and list its commands. | signal |
| `gameright signal adapter` | One cycle of a surface's Surface Adapter process (issue #1723): poll the surface's input into the journal through its drivers, and print the notices its realization derives from the cycle's own events. | signal |
| `gameright signal assignment-record` | The assignment record's read (issue #1187, slice S1 under issue #1925): the refill loop's outcomes and the shadow record together, read off the domain layer's tables — the seatings the loop took (the outbox's seat.refilled rows) and the seats it left standing with their reasons (seat.unfilled), beside the shadow's computations: at every finish the loop answers, the standing experiment's would-be seating stands computed through the draw's own acts under a savepoint that always rolls back — never a claim, a worktree, a Job, or a delivery — and recorded, graded against the next seating that stands for the desk under the design's divergence classes (agreement; chose-differently; shadow-unfilled; actual-over-leg; stale-face). | signal |
| `gameright signal board-reconcile` | The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted. | signal |
| `gameright signal capture-review` | Capture the signaling page's review set: its named views — the scene at its three depths, a worker's flyout, the panel standing, every trigger's card, the panel expanded — photographed in one run at the Author's screen target (720x1600 device px), stamped with the build they are of, filed as one set with its manifest (issue #1238). | signal |
| `gameright signal census` | The lost-waits census over the named repos' live boards. | signal |
| `gameright signal emit` | The dispatch/finish wrapper: append one worker emission record to a deployment's emissions file, for the runtime adapter's intake. | signal |
| `gameright signal figcheck` | The standing figure reconciliation pass (issues #1539-#1542): one run comparing the served record's figures against their primaries — the runtime's live seats, the queue's own snapshot, the journal's own count — reported; under --apply, the cycle's emission lands in the journal (the queue figures' corrections, one reconcile.diverged per standing divergence, and the queue read's standing; the pass writes no receipt for its own cycle). | signal |
| `gameright signal gh-access` | The GitHub access token's standing read (issue #1586): the token component's verification act — the host's access classified from gh auth status plus one bounded read per watched repo: standing (account named, watched repos read back), absent (no gh, or no authentication standing), rejected (GitHub refuses the read), or cannot-read naming the repo. | signal |
| `gameright signal gpu-account` | The GPU lane's productive account over a stated window (issue #1330): the fold over the journal's gpu.* events — who held the card and for how long, what completed, the productive/background split, and waiting with its causes. | signal |
| `gameright signal handover` | Generate a seat's handover brief from the records alone. | signal |
| `gameright signal merge-regen` | The merge-event regeneration trigger (issue #1591): one run over the journal's new pr.merged events — each merge into a configured target branch fires the standing render act (gameright setup generate's remake) on the target's managed checkout, so generated surfaces regenerate because the merge happened, not because a seat paid a merge-up. | signal |
| `gameright signal metrics` | The four measures over a deployment's journal and signal record (latency, lost waits, coverage, cost per landing). | signal |
| `gameright signal populate` | Corpus population at signal server initialization (issue #1772): the GitHub ingress's initialization act — one pass over the repository's two paginated endpoints (issues in all states, pull requests among them; issue comments whole), landing the corpus on the domain tables through the write side's own forms, with a manifest stating the measured cost. | signal |
| `gameright signal privacy` | Derive the per-repo privacy marks from GitHub (issue #1471): read each repo's own visibility and write the marks file the serve layer censors private repos by — the census rhythm's refresh act, never a hand-kept list. | signal |
| `gameright signal publish` | Publish one movement event — to a deployment endpoint (--url + --token) or straight into a journal. | signal |
| `gameright signal queue-monitor` | The Resource Monitor's read (issue #1726): the fold over the journal's resource.* events — each resource's tenant, waiting, and last outcome, as a prepared view. | signal |
| `gameright signal queue-resources` | List the resource queue system's config entries (issue #1726): each resource, its cap, its setting, and the classes it accepts. | signal |
| `gameright signal queue-run` | One runner pass over a resource's queue (issue #1726): admit queued jobs while the entry's cap leaves room. | signal |
| `gameright signal queue-status` | A resource queue's face (issue #1726): its setting stated, its tenant and waiting named — or, with --job, one job's record. | signal |
| `gameright signal queue-submit` | Submit one job to a resource's queue (issue #1726). | signal |
| `gameright signal queue-wait` | Wait on one job in a resource's queue (issue #1726) and report its outcome; the fields carry the wait's exit code in the laptop queue's discipline (0 succeeded, the job's own code on failure, 3 refused, 2 timeout or unknown). | signal |
| `gameright signal relay-answer` | The relay's desk side (issue #1821): write the answer to a standing entry's own row — the answer, the answerer, and the moment in one act, its notice the write the waiter hangs on. | signal |
| `gameright signal relay-ask` | The relay (issue #1821): a worker that hits something it cannot understand to continue asks instead of despawning. | signal |
| `gameright signal serve` | Run a deployment's publish endpoint and GitHub webhook receiver. | signal |
| `gameright signal setup` | Stand up a signaling deployment from the package's own routes (with no --root and no --guided: print the steps). | signal |
| `gameright signal staffing` | The pool-staffing signal (issue #1056): one evaluation — fire when a pool's open worker set stands below its standing order with buildable work unstaffed. | signal |
| `gameright signal tail` | Read the journal: events in order, dead letters named, the chain verified. | signal |
| `gameright signal token` | List or revoke the deployment's one publish token. | signal |
| `gameright signal wake-script` | Print the generic event-to-chat wake hook for one desk (issue #1565): the platform hook's script and worker instruction, generated from the desk's registry entry — the script asks the serve for the desk's undelivered delivery rows and wakes with them; delivery state stands in the store, never in a cursor file. | signal |
| `gameright signal worktrees` | The worktree assignment pool's fill (issues #1731, #1958): prepared worktrees standing in the domain layer's worktree_queue for the assignment draw to take — prepare a repo's pool to its configured size, release a taken tree by the reset act, run one cycle (reap the takes whose Job stands finished, stand the pool back up), or list the queue's standing rows, never git's registry. | signal |

## slice — The worker protocol: a slice's session-plan card seeded from the carried map, its tool-maintained context index, and the packet built from the index.

| Command | Job | Group |
| --- | --- | --- |
| `gameright slice about` | Describe the slice phase group and list its commands. | slice |
| `gameright slice adjust` | Change the session-plan context index (below the gathered marker), logging every change in the same step (_logs/gather/delta.jsonl): add-func/add-file/add-doc/add-names, rem, promote, demote, set-condition, batch, report, and approach — the Approach head's only sanctioned writer. | slice |
| `gameright slice commit` | Commit staged slice work after verifying a passing gate newer than the edits (or recording --gate-skipped / --red-gate honestly). | slice |
| `gameright slice expand` | Build the context packet from the session-plan index: the kept heads first (Approach leading), then the identity, then core bodies pasted whole inside the budget, then the candidates listed with their conditions and the route card. | slice |
| `gameright slice gather-pick` | Ask the configured local model which functions to inline for this slice. | slice |
| `gameright slice open` | Open a worktree for one door.job and seed its session-plan card from the carried map (design/routes.yaml + design/code-map.md) before any work begins: git worktree add on the slice's branch (slice/<area>, or --branch), the card seeded in the new worktree, the packet written beside it (session-context.md), and both names recorded in the repo's .git/info/exclude — no tracked file edited, no week model, no agent config touched. | slice |
| `gameright slice plan` | The mechanical seed: write session-plan.md for a named door or door.job from the carried map — identity, the job doc and the door's key files as core, the door doc and the files the job doc names as candidates with their conditions, and the route card. | slice |
| `gameright slice py` | Run a staged one-off script (part of the pc-offload interface): a script under _logs/agent-py/ runs with this interpreter from the tree root and is deleted afterward unless --keep-script; a script elsewhere is never deleted, and --cleanup outside _logs/agent-py/ is refused. | slice |
| `gameright slice references` | Task-scoped visual reference grant: export, grant, status, revoke. | slice |
| `gameright slice start` | The door card that opens a slice inside a worktree: seed session-plan.md from the carried map when it is missing (the same seed as slice plan); when a card already stands, print the card's standing law (its header block) and its identity and write nothing — the standing card is the session's state, and resuming reads it, it is not re-seeded over. | slice |
