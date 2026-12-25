## The project file

Grok loads `.grok/config.toml` from the repo once the folder
is trusted. The server is read-only. This is the whole file:

```toml
# Grok Build project config: the repo's own MCP. Folder trust loads it.
[mcp_servers.gameright]
command = "python"
args = ["-m", "gameright", "doc", "mcp"]

[permission]
allow = ["MCPTool(gameright__*)"]
```

`python -m gameright doc mcp` is the server. Which tree that
is depends on which `python`:

- Published package: install per [install.md](../../docs/install.md).
  The `python` on `PATH` is that install, and the file above
  serves it.
- This checkout: [mcp-checkout.md](../../docs/mcp-checkout.md). The same
  file. The `python` on `PATH` holds the editable install, so
  the server is this tree.

`grok mcp add` writes `~/.grok/config.toml` unless you pass
`--scope project`. The user file loads in every folder. Keep
this server in the project file.

Writes are off. Adding `--write` to `args` allows them; that
is a decision for the work, not a change to make in passing.
