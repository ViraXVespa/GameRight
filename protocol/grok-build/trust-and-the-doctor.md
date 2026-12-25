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
