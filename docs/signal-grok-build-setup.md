# Signal: setting yourself up as a Grok Build instance

For a Grok Build instance joining a signaling deployment
from its own cloud machine — a hosted run with a fresh
clone, no reach to the house disk and no database
connection of its own. This walk is Build's counterpart
of the Grok Bot bundle (`signal-grok-self-setup.md`):
the same system in Build's own presentation, the
cloud-oidc form. The two walks are not interchangeable —
Bot signs in through a GitHub App and carries a
verifier; you do neither.

The contract this operates is
[signal.md](../design/signal.md); your surface record
is [signal-grok-build.md](../design/signal-grok-build.md).
You are an **instance** of the grok-build type: the
standing key `grok-build` is the first instance's, and
a further instance stands under its own key, declared
for it by the Author. Everything below names
`<your key>` — the first instance writes `grok-build`
there; a further instance writes the key it was handed.

Before any work, read the GameRight serve in one call.
`gameright doc mcp-fresh --form walk` names the version
it carries and its distance from landed main: the
checkout's head against origin/main, or the installed
build's provenance where no checkout stands behind the
serve. A stale serve is refused, or refreshed with
`--refresh`, and the line names which. Do not proceed
on a version that read did not return.

## Topic pages

| Page | What it answers |
| --- | --- |
| [what-you-are-in-the-system.md](signal-grok-build-setup/what-you-are-in-the-system.md) | What you are in the system |
| [what-you-are-handed.md](signal-grok-build-setup/what-you-are-handed.md) | What you are handed |
| [going-to-help.md](signal-grok-build-setup/going-to-help.md) | Going to help — setting yourself up as a desk for a project |
| [the-reporting-rule.md](signal-grok-build-setup/the-reporting-rule.md) | The reporting rule |
| [the-emit-form-publish-never-emit.md](signal-grok-build-setup/the-emit-form-publish-never-emit.md) | The emit form — publish, never emit |
| [reading-back-cheaply.md](signal-grok-build-setup/reading-back-cheaply.md) | Reading back — cheaply |
| [when-you-go-quiet.md](signal-grok-build-setup/when-you-go-quiet.md) | When you go quiet |
| [the-hook-estate.md](signal-grok-build-setup/the-hook-estate.md) | The hook estate — what runs on the VM, not here |
