## Try it in your game — paste this to your agent

Adoption is normally agent work. Paste this prompt to the
agent that works in your game repo; it points the agent at
this guide and holds it to the simple tier unless you say
otherwise. (A human can follow the same steps by hand — the
rest of this page is the guide the prompt points at.)

<!-- try-it-prompt:start -->
```text
Set up GameRight in this game repo.

1. Install it: `pip install --upgrade gameright` (all toolsets). If this
   project is not a Godot project, install only the generic
   toolsets instead: `pip install --upgrade gameright-look
   gameright-prove gameright-doc gameright-media gameright-img`
   (gameright-core comes with any of them).
   Install the latest published release: GameRight is
   latest-always, and a setup runs the current release — pin
   the version only if I ask for a pin; a pin is a project's
   own choice, never a requirement. Then run `gameright --version`
   and keep the version for your report: a setup that cannot
   name its tool version cannot be reproduced or compared.
2. Read GameRight's adoption guide and follow it:
   https://github.com/ViraXVespa/GameRight/blob/main/docs/adopting.md
   Do the SIMPLE setup: the minimum viable steps first, then its
   numbered steps in order. Pass `--root` pointing at this repo
   to the commands that work on this repo's tree (the guide's
   rule 1 says when); the MCP server in step 4 takes no
   `--root`. Do not restructure this repo,
   rename its layout, or reformat its existing changelog or docs.
3. FULL setup is opt-in only: if — and only if — I say "full",
   also do the guide's full-tier section, which restructures this
   repo into GameRight's layout. (If this project is not a Godot
   project, do the guide's non-Godot full-tier section instead:
   it defines full for a package layout, and moves no code.)
   Without my explicit say-so, stop at simple.
4. Register the MCP surface with your agent host: the server
   is `gameright doc mcp` (stdio; read-only by default — add
   `--write` only if I ask). Verify it answers a tools/list
   before you finish. If your host cannot attach MCP servers
   at all, say so in your report; do not skip this step
   silently.
5. Run the guide's closing checks and report back: what you set
   up, the GameRight version from step 1, the check results,
   anything a step needs from me, and anything that did not
   work.
```
<!-- try-it-prompt:end -->

Two steps in that prompt carry more weight than they look.
**Install latest, and report the version** (step 1): GameRight
is latest-always (issue #392) — an install takes the current
release, generated CI installs the latest at run time, and
nothing pins a project to the version that happened to set it
up, because a pinned install strands the project on a stale
harness. What keeps a setup answerable is the report, not the
pin: the version a setup names is the version its results are
read against, and a comparison — a check behaving differently,
a benchmark number — is only answerable when somebody can say
which tool produced it. **Register the MCP surface** (step 4): the
harness ships two surfaces over one registry, and a setup that
never connects the MCP server is a partial configuration of the
tool as shipped — the same discipline the full tier applies to
layout. [core.md](../core.md) carries the mechanics: the
registration example and the tools/list verification exchange.
A host that genuinely cannot attach MCP servers is a
fact to report, not a step to skip quietly. Together with the
guide's closing checks, those are what "configured correctly"
means when the benchmark suite (state/benchmarks/README.md) measures
a setup: the documented path, followed exactly, is the measured
one.
