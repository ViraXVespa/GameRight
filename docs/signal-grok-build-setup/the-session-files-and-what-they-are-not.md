## The session files, and what they are not

The files stand at `~/.grok/sessions`
(`%USERPROFILE%\.grok\sessions` on Windows): one directory
per workspace, and under it a folder per session, with the
session's own jsonl transcripts. That is a readable
substrate. It is not a Muse agents tree. No Muse
session reader reads folders: the Muse driver reads
the runtime's session tables through the runtime's own
interface (GR #2144) — the folder form it replaced read
`agent-*/sessions/*.jsonl` under an agents root until
the runtime changed its store's form in December 2026.
Neither form reads this folder.

Do not point the deployment's `agents_root` at
`~/.grok/sessions`. Do not add this agent to
`deployment.json`'s `ingress_modes`. Leave that map empty
for this agent. Presence on the page is the publish below,
not a seat the Muse reader invents.

The worker id is `grok-build-<work>` (one id for the
started and the finished). Do not use a session UUID, and
do not use an eight-hex id. Those forms are seat ids. A
seat id with no Muse session is a standing worker the
seat check cannot find.

The door is `signal publish` with `--url` and `--token`.
The token is the deployment's publish token, the one the
serve already accepts. A new agent surface does not get
its own. Do not use `signal emit`, and do not publish
with `--deployment` alone: that write does not stamp the
agent from a token. The server stamps `ingress` from the
token it accepted. The page's desk is `--desk`. Pass
`--desk "Grok Build"` every time. Omit it and the page
uses the token's name.

The `--line` is this desk's own line, at most 15 words.
Over the limit the publish is refused, never trimmed.
The `--source-key` is stable on purpose. A retry of the
same key is the same event. Omit it and the default key
carries the clock, so a retry is a second event.
