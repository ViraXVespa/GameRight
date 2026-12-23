# gameright-core — the foundation

Part of [GameRight](../README.md). `gameright-core` is the
foundation every toolset stands on — and the one package every
install includes, because it ships the `gameright` CLI itself
(short alias `gr`). It is generic tooling: nothing in it is
Godot-specific.

What core carries:

- The **define-once, federated registry**: every command is
  defined exactly once, and the CLI parser, the MCP tool list,
  the [catalog](../generated/catalog.md), and the
  [job index](../generated/jobs.md) are all generated from
  those definitions. Core discovers its command providers
  through the `gameright.commands` entry-point group — each
  installed toolset registers itself the same way a third-party
  toolset would, and core never imports a toolset. The surface
  you get is exactly the toolsets you installed.
- The **tool contract kit**: bounded stdout, the
  machine-readable `RESULT` line every command ends with, and
  the exit-code convention. Behind the bounded surface stands
  the **output store**: a body that exceeds the budget is kept
  whole under `_logs/output-store`, the caller is served the
  head, the stated verdict lines and the tail, and
  `gameright look output` (see [look.md](look.md)) pages the
  whole by its handle.
- The **external-deps machinery** behind `gameright prove deps`
  (below): external programs are declared per toolset, in each
  toolset's own `deps.toml`, and checked in plain words.
- The **changelog mechanics** behind `gameright doc changelog`
  (below) — the commands everything else requires live in core,
  by the standing ruling.

Installing only gameright-core gives a working CLI carrying
core's own commands (documented below) plus the `about`
command of every group whose toolset is installed. A group
no installed toolset serves is still on the bare menu,
marked not installed with the distribution that provides
it — the registry's declared provider table, pinned by the
federation tests — and invoking it degrades to a plain-words INFO naming that
distribution, so a partial install never meets an empty
argparse choice list. The
package's module map lives in its
[package README](../packages/gameright-core/README.md).

## `gameright doc changelog <check|next|assemble>`

The repo's changelog mechanics — the same scheme as the game repos,
on this repo's own semver. Every change carries one entry file in
`changelog/unreleased/` declaring its bump (major / minor / patch)
and whether it ships; the version is named by the releaser when a
release is assembled, never derived from the pending bumps and
never stamped between releases.

```
gameright doc changelog next
gameright doc changelog check --diff change.diff --base-ref origin/main
gameright doc changelog assemble --version M.m.p
```

`check` validates a change set's entry (CI runs it on PRs and as an
audit on pushes to main), `next` prints the suggested next version
and whether it ships — advice beside the name, never the name —
and `assemble` builds a release under the version the releaser
names: entries into
`CHANGELOG.md`, the version into the package version files, entry
files deleted. When a release PR merges, CI places the tag. The full
format and rules live in
[changelog/README.md](../changelog/README.md).

A version may stand **reserved** (issue #1327): `changelog/reservations`
declares it as data — the version, the reason, the board conditions
that lift it, and the issue a lift by the Author's word stands on.
`assemble` naming a reserved version reads the conditions' state
from the board itself in the act and refuses while they stand
unmet, naming each one; a board it cannot read refuses the reserved
version with the unreadability named. A version the record does not
name is never the guard's business — no board read, nothing changes —
and `next` names a reserved suggestion as reserved when it prints one.

## `gameright prove deps`: is this machine set up for the tools?

The setup gate (see [setup.md](setup.md)), in the prove group beside
the static checks. Deps are declared **per toolset** (issue #96):
every distribution that invokes an external program or a non-stdlib
module bundles its own `deps.toml` as package data (`data/deps.toml`
inside its package), declaring only the deps its own commands need —
core's manifest is the repo-root `deps.toml`, with a byte-identical
copy bundled in the package. The command aggregates the manifests of
the toolsets actually installed — discovered through the same
`gameright.commands` entry points the registry federates through —
and judges that install: a dep is in the check's universe only while
a declaring toolset is installed, so a generic-only install
never hears about Godot. The tree the command is run in may carry a
manifest of its own — a `deps.toml` at its root, the surface
`setup ci` detects — and that carried manifest joins the universe
too, merged under the same agreement rules: a tree declares the
machine facts no toolset knows (a program its own workflow shells
out to, a shared dep it needs required rather than optional). The
tree is the one `--root` names, or the one found by walking up from
the working directory for the nearest `deps.toml`; a tree carrying
none is judged on the install alone, exactly as before. A dep several toolsets declare merges into one entry —
the declarations must agree on how the dep is found, it is required
when any declaring toolset requires it, and the report names every
installed command that needs it. The aggregate resolves each dep
against this machine — env var, then PATH, then a pinned home install
for programs; the running interpreter for Python; an import for
Python modules — and prints one plain-words line per dep: found, with
version and where, or MISSING with what needs it and how to get it.
Missing *optional* deps are reported but pass; a missing *required*
dep is a FAIL (exit 1). No silent skips: if a dep-backed tool would
degrade on this machine, this command says which dep and why first.
And an install whose toolsets declare nothing at all gets an INFO,
never a vacuous PASS over an empty universe.

```
gameright prove deps                    # the tree the working directory is in
gameright prove deps --root <tree>      # a named tree's carried deps.toml
```

## `gameright doc mcp`: the MCP server

The MCP tool list has always been generated from the registry
(it materializes as `generated/mcp_tools.json` — an
unversioned instance since issue #1747, generated wherever
it is read rather than committed);
this command is the server that serves it. It speaks JSON-RPC 2.0
over stdio, one message per line, standard library only:

```
gameright doc mcp            # read-only
gameright doc mcp --write    # write commands allowed
```

`tools/list` answers with the generated definitions in the
roots×actions shape (issue #524): one root tool per phase group
(`gameright_doc`, `gameright_prove`, …), each called with `op`
set to a command name and that command's arguments beside it,
plus the `gameright_server` root — its `orient` op serves the
discovery map and any op's full input schema, composed from the
live registry, and its `server_info` op names the server, its
version, its surface shape, and its distance from origin/main.
`tools/call` validates the
arguments against the resolved command's own generated schema,
then dispatches into the same handlers the CLI dispatches to,
through the CLI's own parser, returning the command's contract
output (body + RESULT line) as the tool result. The posture
mirrors DepthDriver's `dd mcp`: **read-only by default** — a call
whose command writes refuses plainly in the result, and
`--write` allows the full set.

**Registering and verifying it.** A host that speaks MCP over
stdio registers the server as a command — in the JSON shape
most hosts share:

```json
{
  "mcpServers": {
    "gameright": { "command": "gameright", "args": ["doc", "mcp"] }
  }
}
```

The bare `gameright` in that example resolves the way any
command name does: the host finds it on its PATH. GameRight
installs into the project's own environment (per
[install.md](install.md)), so the name resolves while that
environment is active, or while its `bin` directory
(`Scripts` on Windows) is on the host's PATH. A host that
launches outside the activated environment will not find
it — point the registration's `command` at the
environment's `gameright` binary instead. Whichever install
the PATH resolves to is the one that serves.

The host-neutral entry and the check that it answered are
[mcp.md](mcp.md). Grok Build's project file is
[grok-build.md](grok-build.md). A server that must be this
checkout, not the published package, is
[mcp-checkout.md](mcp-checkout.md).

To verify the surface by hand, the exchange is one JSON-RPC
message per line over the server's stdio — these three
lines, verbatim, are the whole handshake:

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "by-hand", "version": "0"}}}
{"jsonrpc": "2.0", "method": "notifications/initialized"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
```

The first line opens a session (the `clientInfo` names your
client — any name serves); the second is the notification
that the client is ready (it carries no `id`, and
notifications get no answer); the third asks for the tool
list. The server answers the two requests, one line each:
the `initialize` answer names the server and its version,
and the `tools/list` answer is the root tools named above.
One more line follows when the server exits (its stdin
closing): its `RESULT` line — `RESULT INFO tools=…
write=…` — the contract summary every command ends with.
It is the server's sign-off, not a fourth message of the
exchange. A host that attaches the server performs the same handshake
itself; "verify it answers a tools/list" means that
exchange, by whichever route the host gives you.

Which commands write is classified per command in the server module
(`gameright.core.mcp`), keyed on the deciding argument for the
action-polymorphic commands (a `doc changelog check` reads; an
`assemble` writes; a writer's `--dry-run` writes nothing). A
command with no classification counts as writing, and a test pins
the table against the registry so a new command cannot ship
unclassified. The server is the surface whatever toolsets are
installed provide: install only the generic toolsets and the
roots are the generic groups.

## `gameright doc mcp-verify`: the attachment, verified mechanically

An attachment can silently bind to the wrong build — a pin
that failed — so the surface a server serves is verified
against the tree before work rides on it. That check used to
be a bundled skill's prose; it is this command now:

```
gameright doc mcp-verify                       # this install's own server, read-only
gameright doc mcp-verify --server "<command>"  # another build's server, named whole
gameright doc mcp-verify --write               # launch the server in its write posture
```

The command launches the server command (its own install's
`gameright doc mcp` by default), speaks one stdio session —
`initialize`, `tools/list`, the `gameright_server` root's
`server_info` and `orient` ops, and one read-class dispatch
probe (the `gameright_doc` root's `skills` op, verified
read-class before it is dispatched; a write-class call is
never the probe) — and judges the answers against the tree's
side: the running version and the tree's generated
`generated/mcp_tools.json` (the `--root` tree's —
materialized from the tree's own registry on the read when
it does not stand, issue #1747). Eight items
print, each on its own line: the surface word, the server's
identity, version agreement, the root diff, the op-count
diff, the server root's own op count (from its catalogue
`op` enum — `orient` prints none for it), the probe's
answer, and the posture the server was launched in. The
diagnosis closes it: a version difference names the server
as the lagging side (another build — a tree is never
verified against another build's answers); a catalogue
difference at the same version names the tree's generated
file as the stale side; no difference is a verified
attachment. A surface that cannot be read at all — the
server does not start or never answers, the tree's
catalogue is missing or unparseable — refuses in plain
words before any verdict: no verdict is ever fabricated
over an unread surface.


## `gameright doc mcp-fresh`: the version and its distance

A surface that attaches the server reads, in one call, the
version the serve carries and its distance from landed main.
That call is `gameright_server` op `server_info`. The
`freshness` object is the read: on a checkout, the served
head against `origin/main`; where no checkout stands behind
the running file, the installed build's provenance.

```
gameright doc mcp-fresh --form setup
gameright doc mcp-fresh --form walk
gameright doc mcp-fresh --form setup --refresh
```

A stale serve — the checkout is behind `origin/main` — is
refused, or fast-forwarded when `--refresh` is set, and the
line names which. A refresh does not change the process
already attached; that process still carries the code it
started with until it is started from the refreshed tree
and read again. A version that was not read, or a distance
that was not read, is a refusal. An install with no checkout
behind it may proceed once its provenance has been read.
`--server` names another build's server, as
`gameright doc mcp-verify` does. The command launches its
own serve.


## `gameright doc mcp-providers`: declared MCP providers

The registry's federation stops at GameRight's own plugin form —
unless an MCP server is *declared* (issue #998). A toolset may
declare an MCP server as one of its command providers, in a
manifest it bundles as `data/mcp-providers.toml` inside its
package (the `deps.toml` form), discovered through the same
`gameright.commands` entry-point walk as the toolsets themselves:

```toml
[providers.weather]
transport = "stdio"          # or "http"
command = "weather-mcp --serve"   # stdio: the command line, named whole
# url = "https://…"                  # http: the endpoint instead
group = "look"               # the phase group its tools serve in
```

The declaration names the provider; the **enumeration** states
its tools. `gameright doc mcp-providers enumerate` speaks the MCP
handshake (initialize, `tools/list`) to each declared server and
writes what it declares into the declaration file's machine-kept
tail: per tool, the stated command name (the remote name
normalized — `weather/get` becomes `weather-get`), its description,
its access class (the server's own `readOnlyHint` annotation earns
read; anything else is write, the safe side), a fingerprint of its
input schema, and its arguments derived from that schema — strings,
integers, numbers, booleans (flags) and arrays of scalars map onto
the registry's argument kinds, with the schema's required set and
string enums carried. A tool whose schema does not map (an object
argument, a nested array) is recorded as **refused**, with its
reason, beside the tools that stated — accounted, never
half-served. Enumeration is a re-declaration act: the record is
what the surface serves until the next one, never a live sync.

`load_registry` folds the stated tools in after every
provider has registered, as ordinary commands behind one proxy
handler in core. A call routes to the declared server (one session
per call) and returns its text under the output contract — the
RESULT line, bounded stdout, the output store — exactly as a
native command's answer stands; through `doc mcp`, the tool's
recorded access class governs the read-only posture, as the ACCESS
table governs native commands. Before dispatching, the call reads
the server's live tool list: a provider that cannot be reached, a
tool the server no longer serves, a schema changed since
declaration — each refuses in its named state (the last two are
**drift**), and a drifted call is never dispatched.
`gameright doc mcp-providers check` names the whole drift at once;
`list` (the default act) prints the declarations and their
stated forms. A provider name no installed toolset declares
refuses in plain words on every act: undeclared servers are not
enumerated, checked, or served — federation by registration,
extended to MCP servers that register; aggregation of servers
that don't, declined.

## `gameright doc skills`: the bundled agent skills

Core also carries the **agent skills** GameRight bundles
with itself — short procedures an agent loads whole and
follows start to finish, one Markdown file per skill in the
package's data. `gameright doc skills` lists them with the
line that says when each applies; `gameright doc skills
<name>` prints one entire. The first is `oversized-files`,
the handling that belongs with `prove file-cap`'s
measurement. Skills also load in conjunction, as **packs**
(issue #713): a pack file in the package's data names its
members and may carry a configuration — a route selection,
steps disabled, steps replaced — that the load applies to
each member, serving the member's assembled text with the
load stated; `gameright doc skills --pack <name>`
lists a pack's members with their stated forms, and
`gameright doc skills <name> --pack <name>` prints the
assembled text. The mechanism — where skills live, the format,
how to add one — is [skills.md](skills.md).

## `gameright setup ci`: the tree's checks, wired into GitHub Actions

The checks are CI-ready — headless commands with exit codes — and
this command writes the wiring. It reads the tree, finds the check
surfaces the tree actually carries, and generates
`.github/workflows/gameright.yml` — one job per wired surface.
Every job installs the latest published gameright at run time
(issue #392: no generated file pins a consumer to the version
that generated it) and reports the version it resolved, in its
log and step summary, before its check runs:

- the **changelog scheme** (`CHANGELOG.md`, or entries under
  `changelog/unreleased/`) → a pull-request job running
  `doc changelog check` over the change set diffed against the PR
  base — the pattern GameRight's own `changelog-pr` workflow uses;
- `design/roadmap.yaml` → `doc roadmap check`;
- `design/code-map.md` → `doc code-map check`;
- `design/routes.yaml` → `prove contracts`, and the routing check
  itself, `prove load-graph` — the pair the starter's lay-down
  relies on, so the routing graph is CI-checked from day one
  (issue #141);
- `design/tasks/` → `doc task check`;
- code files under the tree's code roots → `prove file-cap`;
- any `.gd` file in the tree → `prove script-cap`;
- `design/prove_rules.yaml` → the diff-driven umbrella itself,
  `prove prove` over the PR range, in the changelog job's
  shape (pull-request only, shallow checkout, ref
  deepened to merge base): the tree declared its ruleset,
  so CI runs its selection. docs-size gets no job of its
  own — it is the flat INFO sweep, which cannot fail, so a
  job for it would be a
  vacuous green; its tier judgement rides the prove job, where
  the ruleset drives it. A carried `deps.toml` gets none either:
  `prove deps` proves a machine is set up for the tools (the
  declared external programs actually installed), and a stock
  CI runner is never that machine, so its job would be red from
  its first run without saying anything about the tree (issue
  #361) — the workflow says so in a comment where the job would
  have stood, and the check's home is a set-up machine.

The workflow fires on pull requests, on pushes to the default
branch, and on manual dispatch — one trigger discipline
(issue #1010). The push trigger names the tree's default
branch, discovered when the file is generated and stated
in its header, so a direct push to the default branch runs the
checks — the untested-landing hole (issue #334) stays closed —
while a push to any other branch draws no run at all: a pull
request head draws exactly one run set, never a second,
all-skipped twin beside its pull-request runs. The
pull-request trigger names no branch filter, so a stacked
pull request — one based on another pull request's branch —
draws the full run set by design, a state the generated header
names in the open. No job carries an event guard; the two
diff-driven jobs (changelog, prove) stay pull-request-only,
because the range they judge only exists on a pull request.

Each surface mirrors how its check decides applicability, so a
check that would only skip itself on the tree never gets a job; a
tree with no surfaces gets a plain-words refusal, not an empty
workflow. The file is generated once and owned thereafter: an
existing workflow that differs from a fresh generation is refused
rather than overwritten (unless `--force`), and `--check` is the
drift read — PASS while the installed file is what the current
tree and version would generate, FAIL when it is stale or
missing, never a write.

The drift read judges against the render *as deviated*
(issue #846). A tree whose copy of a generated workflow
deliberately differs — a generated job removed because the
check runs in the tree's own workflow, a job of the tree's own
added beside the generated ones — records the deviation in
`design/ci-deviations.toml`, one `[[deviation]]` entry per
job: its `job` key, its `action` (`removed` or `added`), its
`reason` in the tree's own words, and optionally the `file`
it stands in (the checks workflow by default). `--check` then
judges the file against the declared state — drift is what
differs from the render as deviated, not from the undeviated
render — and names the declarations in effect, with their
reasons, on a passing read. A declaration that stops matching
its record is itself a named finding and fails the read: the
render no longer emits the removed job, the generator now
emits the added one, or the deviation is not in effect in the
file. An entry without its reason is not a declaration, and a
declaration file that cannot be read refuses the read in
plain words — an unnamed deviation is the silent loss the
mechanism exists to end, so there is no blanket form of it.

The same file carries the tree's **remainder records**
(issue #1734): one `[[remainder]]` entry per hand-owned
workflow that stands outside the generated set and
interacts with it — its `file`, its `kind` (the
remainder's class in the tree's own words: a hand-owned
exception, a nightly form, a push- or closed-event
trigger class), and its `reason`. The drift read judges
them beside the deviations: each named file must stand in
the tree, the records in effect are named on a passing
read, and a record whose file has gone is a named stale
finding — the register and the tree's workflow files
agree, or the read says where they do not. A remainder
never enters the render; it is the register's account of
the hand-owned remainder, so a workflow carrying an
exception in its own header — an install pinned to a
partner's main line until a release carries its surface —
stands named in the register too, not only in the header.
Whether every hand-owned workflow in a tree carries its
record is a judgement the read cannot make; the record
stands for the workflows the tree has declared, and
declaring them is the tree's act.

Where the tree's affected-tests surface earns its job, the
generated workflow carries the **classify form**
(issue #1734), adopted from the harness repo's own
hand-written CI (issue #1399): a `changes` job stands
ahead of the jobs, diffs each pull request against its
base, and classifies the changed paths; the suite-running
job's steps stand down inside it when the change stands
entirely in the no-tests class (docs, markdown, the
changelog pool, repo meta files). The classification is
fail-safe — a non-pull-request event, an underivable or
empty change set, or a change to the gating's own inputs
(the workflow files, the manifests, the derivation's
declaration) stands the full run, and a push to the
default branch runs everything, as the standing backstop.
No trigger `paths:` filter stands anywhere: the scoping
lives inside the run, and the gated job always runs — its
closing step reports the stood-down sentence as its pass —
so a required context is never starved by a workflow that
never starts or a job that never runs (issue #1416). The
jobs the classification does not gate are named in the
generated header with their reasons: the prove umbrella
selects from the diff itself, the generated-surfaces read
is diff-scoped by its own form, and the remaining jobs are
the cheap gates, which run always.

A tree's declared form varies the generation (issue #806). A
**coupled consumer** — its `coupling.toml` names a gameright
partner it consumes — gets the coupling's CI form instead of
the published install: every job checks the partner out beside
the tree and installs its toolsets editable from that checkout
through the tree's own `tools/coupling.py`, so CI judges with
the partner's live main, exactly as a coupled workstation
does, and the version report names the partner's core dist.
The declaration's optional `[ci]` table names the interpreter
version the jobs run. A tree that **declares its guards** —
a guard registry in its `tools/affected_tests.py` — gets the
guard-gated shape for the plain jobs the registry names: a
gate step asks the guard tool whether the change touches the
surface's inputs, and a not-touched job reports a skip
verdict (a summary section, a warning, and a companion check
run) instead of running its check, so its green reads as a
skip, not a pass. Either declaration standing unreadable is a
plain-words refusal, like any broken declaration the command
stands on. [setup.md](setup.md) gives the full account.

A tree carrying a surface with a render also gets the
generated-surfaces job: `gameright setup verify` (below) —
the one verify-only read over every declared surface —
stands in the checks workflow after the per-surface jobs,
so CI checks that committed generated files match their
sources and authors nothing. (The freshness half this
replaced — the auto-render workflow, which re-rendered the
surfaces on every push to the default branch and committed
the result back, by push or as a landing-cure pull request —
is retired, issue #1308: generation rides commits now,
through the pre-commit hook below. A standing
`.github/workflows/gameright-autorender.yml` is the
retirement's leftover, and `--check` names it as such.)
[setup.md](setup.md) walks through the division.

```
gameright setup ci                  # generate .github/workflows/gameright.yml
gameright setup ci --check          # drift read only
```

Other CI systems get no generator: [setup.md](setup.md) lists the
raw commands the workflow runs, so GitLab/Jenkins users wire the
same checks by hand.

## `gameright setup merge-driver`: generated files, merged by regeneration

A generated file is never merged as text (issue #840). The
declarations are the commit-time machinery's own — the
surfaces `setup ci` detects and the commit-time renders
keep fresh — mapped
to the files they own: the registry surfaces, the roadmap
render, the code-map sync, the size baselines, the CI
workflows, a carried showcase site.
`--install` wires the machinery once per clone: a
`.gitattributes` block routing those paths to the
`gameright-regen` merge driver (committed — it travels with
the tree), and the clone's git config naming the driver's
command (never committed). The driver itself, invoked
mid-merge, neither merges nor regenerates: a merge is still
being computed then, so the tree holds pre-merge sources and
a regeneration would bake one side in and call it the merge.
It leaves the file conflicted and names, on stderr where git
passes it through, the surface that owns the file and the
command that finishes the job. That command is the resolver
(the default act): run once the merge has stopped and any
source conflicts are resolved by hand, it regenerates every
conflicted generated file from the merged tree through its
surface's render — the baselines under their own flow, the
derivation naming the merge's incoming ref — verifies the
regeneration convergent (the render runs twice; the file
must settle), and stages the result — staging what stands:
a declared path absent from the tree and the index (a
baseline this tree never carried, as a baseline exists only
where its check runs) has nothing to stage and is skipped,
never a pathspec the whole staging fails on (issue #1567).
Its refusals are named
and leave the file conflicted: a file one side deleted while
the other changed it (existence is a person's decision), a
file whose sources are themselves still conflicted, a render
that fails, a regeneration that does not converge. Files no
surface owns are listed as hand-resolution and never touched.
`--list` prints the declared paths; `--uninstall` removes
the block and the config.

```
gameright setup merge-driver --install    # wire this clone's driver
gameright setup merge-driver              # resolve a stopped merge by regeneration
gameright setup merge-driver --list       # the declared generated paths
```

## `gameright setup hooks`: generated files, regenerated at commit time

A generated file regenerates in the commit that touches its
sources, and the regenerated file rides that same commit
(issue #1213) — nobody thinks about the surfaces, and
nobody thinks about committing them either; CI checks them
and never authors. The install (the default act) writes a
pre-commit hook into this clone's hooks directory: a
generated shim, stamped with the writing version, naming
the interpreter that installed it. Hooks are the clone's
own and never committed; an existing hook this tool did not
write is never overwritten, and refuses the install in
plain words. Inside a commit, the hook reads the merge
driver's declarations and regenerates the surfaces whose
inputs the commit touches — a surface's inputs are its
declared sources and its own outputs — each rendering
twice through the same dispatch the merge resolver and
the verify read run, and required to settle. What the
renders change is staged, so it rides the commit being
made; a commit touching no generated input passes on one
read. The benchmark summaries stand outside the set: that
component's retirement is graded on its own issue, and a
record under that grade is not re-rendered here.

Two refusals guard the act, both in plain words. The
renders read the working tree, so a commit whose triggered
surfaces' inputs or outputs carry changes standing outside
the commit (unstaged or untracked) is refused — commit or
stash them first — rather than bake uncommitted state into
the commit's surfaces; the baselines derivation measures
the whole tree, so its trigger widens that refusal to
every standing change. And the baselines render is the
landing derivation itself: MERGE_HEAD while a merge stands,
the commit being formed (written as an unreachable claims
commit so the derivation can read its recorded claims) on
an ordinary commit — so growth beyond the change's
recorded claims refuses the commit in the derivation's own
words, and a raise still takes its recorded, deliberate
act before the commit. The roadmap's two passes stand on
one board, as the verify read's do: the first captures the
board it read, the second renders against the snapshot.
`--check` reads the installed hook's drift from a fresh
generation and writes nothing; `--uninstall` removes the
hook this tool wrote.

```
gameright setup hooks              # install (or refresh) this clone's hook
gameright setup hooks --check      # read the installed hook's drift
gameright setup hooks --uninstall  # remove the hook this tool wrote
```

## `gameright setup verify`: generated files, verified against their sources

The verify-only read (issue #1307): every surface the merge
driver declares is rendered twice in a scratch worktree of
the committed tree (HEAD) — one worktree per surface, so
each surface is judged against the judged tree alone, the
two passes standing on one board snapshot — and the
committed files are compared against the settled render.
The judged tree is never written; each scratch worktree is
removed in the act.

Each surface is judged in its own adjudicated form. A
tree-input surface standing behind its render FAILs the
read, naming the surface and its stale paths; a declared
output that does not stand in the judged tree at all is
judged as a materialization, not a staleness (issue
#1747): the unversioned instances — a baseline's folded
JSON, the MCP catalogue, the rendered site — carry no
committed copy to keep fresh, so the render's settle is
their whole judgement and the read names them
materialized. A render that does not settle FAILs as a
render defect; a render that refuses — the baselines
derivation's beyond-claim refusal among them — FAILs with
the refusal's own words. The
roadmap's render takes the live board, an input outside the
tree: standing behind the board read is a regeneration note,
never a failure — `doc roadmap check`'s standing discipline —
and a roadmap render that cannot complete leaves the surface
named unverified. In a coupled tree, a surface whose render
an unconsumed toolset registers is named not verified, never
failed (issue #826).

This is the read the checks workflow's generated-surfaces
job runs (see `setup ci` above): CI checks that committed
generated files match their sources and authors nothing —
no bot-authored commits, no bot-authored PRs. By hand it is
the catch for a commit made without the hook.

```
gameright setup verify             # the read, on this tree
```

## `gameright setup generate`: generated files, pulled and remade before a PR opens

The pre-PR act (issue #1505): one call performs the pull
and the remake as a single programmatic step in the seat's
own tree, before the PR opens. The pull fetches the
remote's default branch and judges the current branch's
currency with it; a merge (or a fast-forward of the
default branch itself) runs only when `--merge` asks for
it — unasked, a branch standing behind refuses in plain
words naming the merge it did not run, because a
regeneration does not move a branch unasked in whatever
tree it is invoked in (issue #1676: the default-on merge
ran silently in two review trees standing on another
author's branches, and each composition was cured by
hand). Asked, the merge stands as the report's headline,
its line first. The remake then regenerates every surface
the merge driver declares, through the same render
dispatch the commit-time hook, the merge resolver and
the verify read run — each surface twice, and it must
settle — and what the renders changed is staged, in the
commit-time hook's form, so the seat's next commit
carries the composed surfaces. The roadmap's two passes
stand on one board snapshot; the baselines render is the
landing derivation naming the pulled ref, or HEAD when
the branch already stood current, and growth beyond
every recorded claim refuses the act in the derivation's
own words.

The refusals are plain: a merge already in progress, a
detached head, a branch standing behind the default with
no merge asked, and a pull whose merge stops on
conflicts — the generated ones name `setup merge-driver`,
the rest are a person's, the merge stands exactly as it
stopped, and nothing is rendered over a half-merged
tree. The act never pushes and never opens the PR: it is
the step the seat form runs immediately before, so a PR's
first board round reads the work, not the drift.
`--no-pull` runs the remake alone over the standing tree.

```
gameright setup generate             # fetch, judge, remake, stage — before the PR opens
gameright setup generate --merge     # the pull merges first, announced as the headline
gameright setup generate --no-pull   # the remake alone, over the standing tree
```

## `gameright setup consolidate`: generated-file consolidation as one script call

The post-merge sibling of `setup generate` (issue #1403):
one call performs the whole consolidation a landing
owes when it moves a generated source — the stamps, the
renders, the banking, and optionally the commit — with
no seat judgment inside it. The stamps come first:
every version file the tree declares is aligned to the
newest version the changelog records, so the renders
derive from the aligned tree; a stamp no changelog entry
records is the named inconsistency and stops the act in
plain words, before anything renders — a stamp with no
record behind it is a person's to settle, never the
act's to overwrite silently. The renders then run every
declared surface ungated through the commit-time
dispatch itself, each judged settled by the hook's own
measure (two passes, the output digests equal); the
baselines render is the standing derivation, which
banks the raises the renders measure and itself
composes resolve records over a standing fork (issue
#1874), so a forked chain is the act's course, not its
refusal — a raise beyond every recorded claim still
refuses, in the derivation's own words, and nothing
commits. `--commit` stages exactly the act's outputs
and commits them under the tool identity, then runs the
verify read over the committed tree and reports its
verdict as the act's own; without it the outputs stand
in the working tree and the report names the read that
judges them once committed. The act never pushes and
never moves a branch (issue #1676); its landing route
is the caller's. It is the call the generated-stale
loop's course drives after a landing moves a generated
source (issue #1846), and the call a seat runs by hand
in the same place, instead of re-deriving surfaces by
hand.

```
gameright setup consolidate            # stamps aligned, every surface rendered and settled
gameright setup consolidate --commit   # and the outputs committed under the tool identity, verified
```

## `gameright setup install-check`: the install, read back

The install route's read-back (issue #782): after an install,
the installed GameRight distributions are read back and
judged against the expected version, so a stale install is
refused in plain words at install time instead of surfacing
later as a gate that cannot pass. The expected version is
`--expect` when named, else the version a GameRight checkout
at `--root` carries, else the latest published release; when
no source answers, the verdict is INFO naming the installed
versions with the distance stated as unknown, never a
fabricated pass. A distribution that is not installed is a
stated fact (partial installs are the supported shape), and
one ahead of the expected version is stated as ahead; what
fails is an installed distribution behind the expected
version — each refusal naming the installed version, the
expected version, and the remedy, `pip install --upgrade`,
because a plain install reports the installed version
already satisfied and changes nothing. The route's own
commands (install.md, the adoption guide, the bundled
install-and-adopt skill) carry the `--upgrade` form, so the
surfaces state the same commands this check enforces.
Writes nothing.

```
gameright setup install-check                  # judge this environment's install
gameright setup install-check --expect 0.3.2   # …against a named version
```

## `gameright setup starter`: the design/protocol system, laid down

[doc.md](doc.md)'s design-documentation system — the two folders,
the indexes, the routes, the status discipline — as a lay-down
instead of a hand-authoring exercise (issue #139). One run writes
the minimal core into a target tree: the slim `AGENTS.md` router
section (merged into an existing root file between markers, never
blindly replaced), the design index and the first design docs
(overview, constraints, one topic door), the `design/routes.yaml`
skeleton in the demo's role taxonomy, the code map and tunables
starter surfaces, the refs and benchmarks conventions, and the
core protocol docs (working law, work cycle, handoff, prove,
tools, doc library, release) — plus whichever of the opt-in
modules (`--module`: graph, sessions, phases, worker, language,
refactor, tools-code-map, tool-catalogues, machine, media,
coverage, freeze, archives, automation, skills) the project
names. None is forced; an unselected module leaves no file, route
or index row behind. The `language` entry is the exception in
shape: it is selected per language by `--language <name>` —
one law doc (`protocol/language-<name>.md`) per name, the
flag repeatable — not by naming it to `--module`. Two further files stand apart from the
managed set as **create-once**: `changelog/README.md` — the
changelog scheme's local record (the entry scheme and the
version anchor, 0.1.0 for a new line) — and `SETUP_NOTES.md`,
the setup's record of itself, its configured section pre-filled
from the run's own facts — with one named exception: the
finishing checks' verdicts stand in it as a fill-in line for
the session that ran the starter to copy from the run's
output, and their durable form is the machine-kept proof
record `setup proof --record` writes into the same file.
Both exist to be edited by the
adopter, so the starter writes each only when absent and never
replaces it afterwards.

The core also carries the operating layer the demo's BOT.md
chartered and the harness audit found missing (issue #274):
`protocol/refactorer.md`, the Refactorer constitution — the
chartered cutter role (builders never measure; the
Refactorer never builds), its job table stated as goal
statements with the serving tools named under each job, in
prose and as a machine-readable data block in the
routes/prove-rules subset shape for the job loop that
routes by it, the caps doctrine, the hard stops, and the
per-job report format — and `design/prove_rules.yaml`, the
prove umbrella's default selection declared in full as the
tree's own data (issue #277). Both are ordinary authored
files under the starter's discipline: an adopter's edit is
a plain-words refusal on re-run, never a silent rewrite.

Generated surfaces are never static starter text: the roadmap is
created by `doc roadmap init` and rendered by its `render`, the
task surface (and the starter's one honest task, *start-here*) by
`doc task new`, and the CI wiring by `setup ci` itself — so
the laid-down tree's checks run in CI
from day one. The run finishes by running the prescribed checks
over its own output; a starter whose tree fails them has failed.
The discipline is the house's: differing existing files are a
plain-words refusal, never a silent overwrite (`--force`
replaces deliberately — and never reaches the create-once
files), and a tree that already carries a design/protocol corpus
is refused toward `--classify` — the classification worksheet,
which writes nothing and precedes any move.
[adopting.md](adopting.md)'s step 4 walks the lay-down.

```
gameright setup starter                       # the minimal core
gameright setup starter --module graph --module worker --language python
gameright setup starter --classify            # worksheet only, writes nothing
```

## `gameright setup proof`: not re-running what is already proved

The closing checks ([closing-checks.md](closing-checks.md))
are deterministic functions of what they read, so a
verdict can stand while its inputs stand — and a returning
session should not pay to re-run what is already proved.
`setup proof` keeps that standing in the setup record
itself: a machine-kept block inside `SETUP_NOTES.md`,
between the `gameright-proof` markers (the starter lays
the empty frame; the rest of the file stays the
project's). Each recorded step carries its verdict, the
instant it ran, and an input fingerprint — a hash of
exactly what that check reads, in named groups, with the
installed gameright version as an input to every step.

```
gameright setup proof            # --check: read the record, run nothing
gameright setup proof --record   # run only the owed steps, rewrite the record
gameright setup proof --run --name <name> --keyword <word>
                                 # run the closing set whole
```

`--check` recomputes the fingerprints without running any
check and renders each step PROVED (skip it), STALE
(naming the input group that changed), FAILED (a recorded
failure is never skipped), UNRECORDED, EXCLUDED
(`prove deps` and the step-2 lookups — named in
closing-checks.md, with their reasons), or ABSENT (the
command is not in this install). `--record` runs exactly
the STALE, FAILED and UNRECORDED steps and rewrites the
block; a PROVED step is never re-run, and a gameright
version change invalidates the whole record at once.
`--run` runs the closing set whole: the owed recorded
steps, recorded as they run (PROVED steps stand), and
every never-skipped step with it — `prove deps`, the
two lookups on the session's `--name`/`--keyword`
choices, and a shared tree's coordination steps — each
verdict printed as rendered, closing PASS when every
step that took part rendered healthy and FAIL naming
the steps that did not. The per-step input table and
the returning-session flow are closing-checks.md's
proof-record section.

## `gameright status packet`: the report-ready progress packet

One run polls the watched repos through the `gh` CLI and writes
one JSON packet: per repo, issues created and closed since the
requester's last run, issues still open, PRs merged since then,
PRs currently open, and — from a configured local checkout —
the roadmap's progress (counted done/total, the holding pen,
stretch state, deadline and pace). Windows are per-requester
watermarks, so one agent's pull never consumes another's delta;
a failed read never advances a watermark; a first run is a
baseline. Output is one rolling `status-packet.json` or an
archive of stamped packets, per the watching tree's
`design/status.yaml`. The full guide — configuration, the
packet's fields, the roadmap read — is [status.md](status.md).

```
gameright status packet                        # the default requester, configured pool
gameright status packet --requester hub        # a saved profile: its pool, its window
gameright status packet --repo owner/name      # an ad-hoc pool for this run
gameright status packet --dry-run              # build and summarise; write nothing
```

## The `about` commands

Every group carries a per-group `about` command
(`gameright look about`, `gameright prove about`, …), which describes
its group and lists the group's commands from the registry. The
job-first index — one row per command, the first sentence of its
help — is [generated/jobs.md](../generated/jobs.md). The full,
flag-by-flag list lives in the [catalog](../generated/catalog.md).
