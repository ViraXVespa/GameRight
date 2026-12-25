## `gameright doc skills`: the bundled agent skills

Core also carries the **agent skills** GameRight bundles
with itself — short procedures an agent loads whole and
follows start to finish, one Markdown file per skill in the
package's data. `gameright doc skills` lists them with the
line that says when each applies; `gameright doc skills
<name>` prints one entire. The first is `oversized-files`,
the handling that belongs with `prove file-cap`'s
measurement. Skills also load in conjunction, as **packs**
(issue #713): a pack file in the package's data names its
members and may carry a configuration — a route selection,
steps disabled, steps replaced — that the load applies to
each member, serving the member's assembled text with the
load stated; `gameright doc skills --pack <name>`
lists a pack's members with their stated forms, and
`gameright doc skills <name> --pack <name>` prints the
assembled text. The mechanism — where skills live, the format,
how to add one — is [skills.md](../skills.md).
