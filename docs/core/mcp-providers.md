## `gameright doc mcp-providers`: declared MCP providers

The registry's federation stops at GameRight's own plugin form —
unless an MCP server is *declared* (issue #998). A toolset may
declare an MCP server as one of its command providers, in a
manifest it bundles as `data/mcp-providers.toml` inside its
package (the deps-manifest form), discovered through the same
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
