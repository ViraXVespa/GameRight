# Attaching and verifying the MCP server
Skill: attach-and-verify-mcp
Version: 1
Applies when: an agent client must attach to GameRight's MCP server and prove the attachment serves this tree's surface before any work rides on it
Summary: Launch `gameright doc mcp`, read server_info's own answers, check the served catalogue against the tree's generated one, and prove dispatch with one read-class call.
Routes: local, cloud

The server is read-only by default: started without `--write`, a call whose command writes refuses in plain words. Attach read-only unless the work itself needs write ops — and if you attach with `--write`, say so in the report; the posture is part of the verification.

1. Launch: point the client at `gameright doc mcp` (stdio, JSON-RPC, one message per line) and complete the initialize handshake. Keep its answer: the server names itself and its version there, and its instructions state the shape — root tools, one per phase group, each called with `op` set to a command name and that command's arguments beside it.
2. First verification — `server_info`: call the `gameright_server` root with `op` set to `server_info` (it takes no arguments beside `op`). Read what it answers — name, version, surface, roots — and never assume any of them. The surface must read `roots-actions`; another word names a different build (an old one answers `flat`, from before the restoration), not this tree's surface.
3. Compare the version: server_info's version against the tree's own — `gameright --version` in the checkout the work stands in. A difference is version lag: the attached server is another build than the tree. Name it and stop; a tree is never verified against another build's answers.
4. Catalogue truth — `tools/list` and `orient`: the list names the roots the server actually serves, and `gameright_server` op `orient` with no root gives each root's purpose and op count, composed from the live registry the server dispatches from. Check both against the tree's `generated/mcp_tools.json` — that file is generated from the tree's registry and never hand-kept, so it is the tree's side of the comparison. A root, or an op count, standing on one side and not the other is the same version lag caught in the catalogue: name which roots or counts differ.
5. Prove dispatch with one read-class call — a call the server's classification counts as reading: `gameright_doc` op `skills`, the bundled-skills list, serves. A write-class call is never the probe: under the read-only posture it refuses, and a refusal proves the posture, not the dispatch. The attachment is verified when the probe answers with the command's own output.
6. Report the attachment as read: the server's name, version and surface from server_info, the catalogue comparison's result, the probe call and what it answered, and the posture — read-only, or `--write` and why. Every mismatch found above is reported as the lag it is, never reconciled by silently trusting one side.
