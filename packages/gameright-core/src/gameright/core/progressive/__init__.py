"""The progressive MCP door: three read-only tools (lookup, check, protocol).

Restored from the demo's Build-facing MCP, which offered lookup, check and
protocol instead of one tool per command. Each tool names an existing
GameRight command and runs it through the registry server's own dispatch,
so the command keeps its arguments, output and verdict. The full registry
server (`gameright doc mcp`) stays as it is; `gameright doc mcp
--progressive` serves this door instead.
"""
