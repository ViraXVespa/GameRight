## The three presets

Three vectors are the presets — the routes GameRight ships
protocol language for:

| Route | Reach | Code | Execution | Persistence |
| --- | --- | --- | --- | --- |
| **Local** | local | write | full | workspace |
| **Cloud** | hosted | propose | full | workspace |
| **Web** | none | emit | host-mediated | session |

Local is an agent in your own environment — Grok Build,
Claude Code. Cloud is a hosted teammate with repo access —
Muse, Grok Bot; note it is `propose`, not `write`: it
branches and opens pull requests but never merges and never
touches the main branch, and the protocols differ exactly
there. Web is a chat interface that cannot directly access
or edit code, so its protocols are emit-and-paste-back:
guidance, plus the artefact a host or another agent runs.
