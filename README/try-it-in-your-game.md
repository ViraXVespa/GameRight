## Try it in your game

This prompt is for a game repo that already exists. (A
brand-new project starts on
[docs/game-setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/game-setup.md)'s
route instead — it begins from an empty directory.) Paste it
to the agent that works in your game repo. It installs
GameRight, follows the adoption guide's simple setup (no
restructuring), and reports back — the full setup that
restructures a repo into GameRight's layout happens only if
you say so.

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
