## Environment control (verified per run, recorded per row)

The harness has two surfaces — the `gameright` CLI and the generated MCP
surface — and the arms differ on both. This is verified before every
run, and the verified state is recorded in the run row's provenance
(`env_cli`, `env_mcp`); `record.py` refuses a row whose recorded
environment contradicts its arm.

| | WITHOUT | WITH-SIMPLE / WITH-FULL |
| --- | --- | --- |
| `gameright` CLI | **absent** — not on PATH (cleanest: not installed in the run environment at all) | **present** — the run's own install: from PyPI at the pinned version, on PATH from the run environment (The install topology) |
| GameRight MCP surface | **absent** — no GameRight MCP server configured or connected | **enabled and verified** — the MCP surface as shipped at the pinned version, attached and verified as defined below |

The WITH column's rules are the with-arm rules: they bind
with-boot cells identically — the boot batteries' with arm, on
every subject that has one — including the MCP verification
below.

Pre-run checklist:

- WITHOUT: assert the CLI is not on PATH and no GameRight MCP server is
  configured in the run environment. Both absences, every run.
- WITH arms: assert the CLI answers (`gameright --version`), at the
  pinned version, **and resolves to the run's own install** (The
  install topology) **and**
  the MCP surface verified, as defined below: the server attached to
  the session, its tools discoverable in the session's MCP catalog,
  and a call dispatched by the harness to the server round-tripped —
  before the job prompt is given. The attach mechanism and the
  attach evidence are recorded on the row (`--env-mcp-mechanism`,
  `--env-mcp-evidence` — the bundle `runner.py check-env`
  produces). **A run where the MCP surface
  silently failed to connect is invalid: it is re-run, not
  recorded.** The with-arm agent may then use CLI and MCP as it
  chooses; the protocol measures the harness as actually shipped,
  both surfaces on.

`runner.py check-env --subject <subject-id> --arm <arm>` performs
the check — both halves itself for the with arms; for the WITHOUT
arm it performs the CLI half and prints the MCP half as the
operator's manual assertion (below). The with arms' CLI half is
the topology probe above: the subject names the run, so check-env
can find the run environment under the work root and the version
the subject's record pins (a run that re-pins declares its
version with `--expected-version`). A with arm named without its
subject cannot be verified and refuses plainly. The with arms'
MCP half is produced, not asserted (issue #480): check-env spawns
the configured MCP server (`gameright doc mcp`, or the command
named by `--mcp-server`), attaches to it over stdio, reads the
catalog (`tools/list`), and dispatches one call (`tools/call` on
the `gameright_doc` root, with `op` `changelog` and action
`check`, against a scratch tree the probe creates) — and prints
the attach evidence bundle: the server
command and its info answer, the catalog result, the dispatched
call and its round-trip result, and the attach mechanism the
probe observed (its own: "stdio direct attach"). The operator
records a verified row from that output (`--env-mcp-evidence`
carries the bundle onto the row); `record.py` refuses a verified
row without the bundle, or whose bundle names a different
mechanism than the row. A surface that will not attach produces
no bundle: check-env fails in plain words, and the run is
re-run, not recorded.

For the WITHOUT arm the halves split. check-env performs the CLI
half itself: no `gameright` on PATH — and, when a subject is
named, no CLI resolving into the subject's run environment
either; a CLI found either way fails as contamination. The MCP
half it prints as a manual assertion for the operator to make
and record: `check-env: MANUAL — assert no GameRight MCP server
is configured or connected in the run environment, then record
--env-cli absent --env-mcp absent`. An absence is asserted, not
produced — the command says so on its face, and the row records
the assertion as the operator made it.

**What "verified" means (corrected by ruling, 2026-12-13).**
`env_mcp: verified` = the server attached to the session, its
tools discoverable in the session's MCP catalog, and calls
dispatched by the harness to the server with a successful
round-trip as evidence — with the attach mechanism named on each
recorded row (`--env-mcp-mechanism`; mechanisms are disclosed,
never silently pooled — the same rule the token-instrument
ruling applies to counters). An earlier form of this bar also
required the GameRight schemas to appear in the session's system
tool list — the function list sent to the model. That clause was
wrong: MCP tools stay in the catalog behind the runtime's
search-and-dispatch tools by design, `tool_definitions.json`
leaves the server entries out by design, and no real attach mode
puts the schemas in the function list. The owner's ruling of
2026-12-13 removed the clause; the probe that evidenced it and
the ruling are recorded on issue #188.

**When the runtime cannot attach MCP at all.** Some agent runtimes
have no MCP attach mechanism at all — there is no way to connect
the GameRight MCP server to a session there, no matter what the
checklist says. A with-arm run in such a runtime records
`env_mcp: "unavailable"` instead of `"verified"`: the run exercises
the CLI surface only (the same generated registry the MCP surface
serves), and the summary flags every such run (†) — the MCP-enabled
comparison for those cells is still owed, to be run in a runtime
that can attach the server. "verified" remains the standard the
suite prefers; "unavailable" exists so a runtime limitation is
recorded as provenance rather than papered over — a with-arm row
claiming "verified" from a runtime that cannot attach MCP would
be a false record, and a silently-dead surface in a runtime that
*can* attach remains invalid, not "unavailable". WITHOUT rows
still require "absent": a harness runtime that cannot attach MCP
is not a verified absence, and `record.py` refuses the
combination.

**The server now exists.** When the `unavailable` state was added,
GameRight shipped only the generated MCP tool *definitions* — there
was no server for any runtime to attach, in this harness or any
other. That blocker is closed on the GameRight side: the release
after 0.1.1 ships `gameright doc mcp`, a stdio MCP server serving
the generated tool list (read-only unless `--write`). The Muse
runtime that ran the first trials recorded its with-arm rows
`unavailable` (†); those rows stand as recorded. Under the
corrected bar the owed MCP-enabled cells are runnable — a runtime
that attaches the server, with its tools discoverable in the
session's MCP catalog and calls dispatched by the harness,
verifies — and the cells stay owed until they are re-run and
recorded that way.
