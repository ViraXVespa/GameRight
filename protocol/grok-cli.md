# Grok CLI

Hand a fresh Grok CLI session this page and the lane card.
The card is the comment "The Grok Build lane — standing
card" on
[GR #1587](https://github.com/ViraXVespa/GameRight/issues/1587),
plus the amendment comments under it. This page does not
restate the queue.

## What to read first

1. This page.
2. The standing card and its amendments on GR #1587.
3. The issue you are about to claim, the whole face.
4. The tree's boot: [README.md](../README.md),
   [CONVENTIONS.md](../CONVENTIONS.md), and
   [docs/README.md](../docs/README.md).
5. The tool catalogue, before writing a script or lookup
   from scratch: [generated/catalog.md](../generated/catalog.md),
   or `gameright <group> about` for one group.
6. The serve's version and its distance from landed main,
   before any work. `gameright doc mcp-fresh --form setup`
   reads them in one call, refuses or refreshes a stale
   serve, and says which. Do not proceed on a version that
   read did not return.

The generic registration is [mcp.md](../docs/mcp.md). The checkout
install is [mcp-checkout.md](../docs/mcp-checkout.md). What the
server does is [core.md](../docs/core.md).

## The project file

Grok loads `.grok/config.toml` from the repo once the folder
is trusted. The server is read-only. This is the whole file:

```toml
# Grok CLI project config: the repo's own MCP. Folder trust loads it.
[mcp_servers.gameright]
command = "python"
args = ["-m", "gameright", "doc", "mcp"]

[permission]
allow = ["MCPTool(gameright__*)"]
```

`python -m gameright doc mcp` is the server. Which tree that
is depends on which `python`:

- Published package: install per [install.md](../docs/install.md).
  The `python` on `PATH` is that install, and the file above
  serves it.
- This checkout: [mcp-checkout.md](../docs/mcp-checkout.md). The same
  file. The `python` on `PATH` holds the editable install, so
  the server is this tree.

`grok mcp add` writes `~/.grok/config.toml` unless you pass
`--scope project`. The user file loads in every folder. Keep
this server in the project file.

Writes are off. Adding `--write` to `args` allows them; that
is a decision for the work, not a change to make in passing.

## Trust and the doctor

A project server does not start while the folder is
untrusted. From the repo, once:

```
grok --trust mcp doctor gameright
```

Healthy output says the command was found, the server
started, the handshake succeeded, and tools were discovered.
The user config line in that report should show no
`gameright` server.

## Calling the tools

Grok does not put MCP tools in its native tool list. Find
them with `search_tool` and call them with `use_tool`. The
name is the server, two underscores, then the tool:
`gameright__gameright_doc`, and the other roots named in
[generated/mcp_tools.json](../generated/mcp_tools.json).

Start Grok in the trusted folder so it loads the project
server. A session that was already open keeps the servers it
started with.

## Prove the attachment

Follow [mcp.md](../docs/mcp.md). For a checkout, also follow the path
check on [mcp-checkout.md](../docs/mcp-checkout.md). Doctor passing
means Grok could start the process. The path check means the
process is this tree.

## Operating brief

The card is the rule. In short, so a session that has only
this page can start:

- Claim on the issue before working, with
  `gameright status claim`. The act and the row record it
  requires are [status.md](../docs/status.md) ("The claim act").
  Skip an issue that is already claimed, blocked, or gated.
  Open the pull request with `gameright watch open`: the
  opening act reads the claim in the board's own form (and
  effects it where the form allows), composes the body with
  its closing pair, arms auto-merge in the same act, and
  registers the PR with the watcher — an opening never
  stands claim-less or unarmed.
  When the card in your hand is blocked, record the wait
  instead of sitting:
  `gameright signal blocked --issue OWNER/REPO#N --by OWNER/REPO#M --desk "Grok Build"`.
  The blocker's close writes a delivery to that desk, and
  the egress inboxes it. Resume from that delivery.
- Build to the issue's face. Where the face needs a design
  decision or the Author's word, mark
  `needs-design-decision` or `awaiting-verdict`, write the
  question on the face, and move on. Bring that question to
  the Author.
- Cheap gates run locally before the PR. Read the PR's CI to
  a settled green. Open the PR. The house reviews and merges.
- One PR per issue. A named family travels as one batch.
- Nothing in the lane touches the live deployment, the GPU
  host, or another repo's board. A finding outside the
  issue's scope is a new issue.

Board commands use `gh`. Do not put a token in the MCP
environment, the repo, or a chat. Where a deployment needs
its own token, that step is
[GR #1586](https://github.com/ViraXVespa/GameRight/issues/1586).
