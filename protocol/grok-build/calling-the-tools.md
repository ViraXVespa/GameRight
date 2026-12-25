## Calling the tools

Grok does not put MCP tools in its native tool list. Find
them with `search_tool` and call them with `use_tool`. The
name is the server, two underscores, then the tool:
`gameright__gameright_doc`, and the other roots named in
[generated/mcp_tools.json](../../generated/mcp_tools.json).

Start Grok in the trusted folder so it loads the project
server. A session that was already open keeps the servers it
started with.
