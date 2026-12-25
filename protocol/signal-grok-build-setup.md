# Signal: Grok Build on your own chain

The signal system a new setup stands up is the domain system,
the current generation; the journal form is the prior
generation, standing for deployments that have not cut over.
Corner 2, the one corner that stands a chain up, says which
is which.

For a Grok Build desk joining a signal chain. This page is
the local-agent sibling of
[signal-setup-guide.md](signal-setup-guide.md). It is not
[signal-grok-self-setup.md](signal-grok-self-setup.md).
That page is Grok Bot: an outside actor, reported-path-only,
no session files the house can read. Build and Bot are two
actors. Do not copy the Bot's declaration onto this desk.

The contract is [signal.md](../docs/signal.md). This page is the
path in. Pick the one corner that is true, do that corner's
verify, and stop. The other three do not apply.

## What this desk is

Grok Build is a desk with no Orchestrator above it.
Nothing routes its work, consumes its signals, or refills
its seats from outside. The board is a window onto the
work. It is not a channel that steers the desk.

Named as absent, so a later step does not invent them:

- No agent named `orchestrator` is enrolled for this desk.
- Flag signals, staffing wakes, and a wake hook are how a
  house with an orchestrator moves work to a seat. This
  desk does not consume them. A finished event is this
  desk's own next act, or it is only a line on the board.
  Nothing in this walk delivers it onward.
- The reported-path-only mode is not this desk's. That
  mode's words are "no readable substrate." Grok Build's
  session files are on disk.

## The session files, and what they are not

The files stand at `~/.grok/sessions`
(`%USERPROFILE%\.grok\sessions` on Windows): one directory
per workspace, and under it a folder per session, with the
session's own jsonl transcripts. That is a readable
substrate. It is not a Muse agents tree. The shipped
session reader looks for `agent-*/sessions/*.jsonl` under
an agents root. It does not read this folder.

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

## Corner 1 — this PC, you own the repo, a chain already stands

The deployment directory already exists (the guided
default is `~/signal-deployment`). Do not run `signal
setup` again. A second setup over a standing chain
refuses. If the chain stands in another directory, use
that directory in the commands below.

Use the publish token that deployment already accepts.
Do not issue a new agent name for this desk. The serve
reads its token table when it starts, so a name issued
after that start is refused until the process loads the
table again. Read the existing token from the file the
host already keeps beside the deployment, and pass that
value. It stays out of the repo, out of
`.grok/config.toml`, and out of chat.

GitHub reads outward stay this machine's one `gh` login,
shared by every surface on the host. Verify with
`gameright signal gh-access`, as
[signal-setup-guide.md](signal-setup-guide.md) step 3
already states. That credential is not a per-surface
token, and the publish door does not consult it. A
fine-grained token is the form that login takes on a
host that should not hold the full login. It is still
one credential for the host.

Confirm the serve is up (`gameright signal serve` if it
is not), then publish the proof pair. Read the token from
the file at the moment of publish. The angle brackets are
the file's value, not text you commit:

```console
$ gameright signal publish worker.started \
    --summary "Grok Build enrolls on the standing chain" \
    --line "Grok Build enrolls on the standing chain" \
    --desk "Grok Build" --worker grok-build-enroll \
    --source-key grok-build:enroll:started \
    --url http://127.0.0.1:8790 --token <the deployment's publish token>
$ gameright signal publish worker.finished \
    --summary "Grok Build stands on the chain" \
    --line "Grok Build stands on the chain" \
    --desk "Grok Build" --worker grok-build-enroll \
    --source-key grok-build:enroll:finished \
    --url http://127.0.0.1:8790 --token <the deployment's publish token>
```

Verify, all of these:

- The token list is unchanged. This desk added no agent
  name.
- `deployment.json` has no new entry under
  `ingress_modes`.
- `~/.grok/sessions` is a directory.
- Each publish answers. A journal serve names a `seq`,
  the started's lower than the finished's. A domain
  serve names the writes it performed and any unmapped
  type. That answer is the proof the publish landed.
- `gameright signal tail --deployment ~/signal-deployment`
  shows the pair. The ingress is the token's agent name.
  The summary is this desk's line.
- `http://127.0.0.1:8790/` names the desk Grok Build and
  the worker `grok-build-enroll`, in the lines just sent.
  A chain you cannot read back is not enrolled.

## Corner 2 — this PC, you are standing the chain up

Which generation: a new setup stands up the domain system,
the current generation; the stand-up below is the journal
form, the prior generation, and stands for deployments that
have not cut over. The setup guide's "Two generations"
section states both and names the domain stand-up.

Same stand-up as
[signal-setup-guide.md](signal-setup-guide.md). The chain
gets one publish token, the one that walk places. This
desk does not enroll a second agent.

```console
$ python3 -m venv .venv
$ source .venv/bin/activate      # Scripts\activate on Windows
$ pip install --upgrade gameright
$ gameright signal setup --guided --repos owner/repo
```

Read the serve before that setup.
`gameright doc mcp-fresh --form setup` names the version
and its distance from landed main, and refuses or refreshes
a stale serve, saying which. Do not continue on a version
that read did not return.

What is different from a Muse user's own session, and
nothing else:

- The journal is still SQLite, in that directory. The
  endpoint is still `127.0.0.1` port `8790`. Postgres is
  still not a starting choice.
- The session files you will be publishing about are
  `~/.grok/sessions`, not a Muse agents folder. You do
  not pass that path to setup. Setup has no such flag.
- GitHub outward, on this machine only, is the setup
  guide's step 3 unchanged: one `gh auth login` on this
  host, then `gameright signal gh-access`. Every surface
  on the host uses that one login.

Then the setup guide's serve, and the proof pair from
corner 1, using the one token file setup just placed,
with `--desk "Grok Build"`. The serve stays in the
foreground until you background it yourself.

Verify: `~/signal-deployment/` holds `journal.db`,
`deployment.json`, `tokens.json`, and the one token file
setup placed. The setup line reads `chain verifies:
True`. `GET http://127.0.0.1:8790/health` answers
`chain_ok: true`. The page names Grok Build.
`~/.grok/sessions` is a directory.

## Corner 3 — a remote server you own

You do not stand a second chain up on this PC. You are
handed, out of band, two things, and neither is written
into a repo:

- The endpoint base URL that reaches the serve. If the
  serve binds to loopback on that host, the URL is the
  transport in front of it. This page does not choose
  the transport.
- The deployment's publish token, the same one every
  surface on that host uses. Store it in a file on this
  machine, outside the repo, and pass it as `--token` the
  way corner 1 does. The URL in the command is the handed
  URL, not `127.0.0.1`, unless that is in fact the URL
  that reaches the serve.

Publish the same pair as corner 1, with that URL.

GitHub, only if the chain on that host reads GitHub
outward (the setup, catch-up, and direct-through-host
reads). Then that host gets its own fine-grained token,
scoped to the watched repos, installed into that host's
own `gh` credential store. Verify there with
`gameright signal gh-access`. If the chain does not read
GitHub outward, it gets no GitHub token at all.

Never copy this machine's full `gh` login onto that host,
and never copy that host's login back. A fine-grained
token for the watched repos is the whole credential when
one is needed. The publish token and the GitHub token are
different things. The publish does not use the GitHub
token.

Verify: each publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` (no token; the route is
public) shows desk Grok Build and worker
`grok-build-enroll`. On the host, if you installed the
fine-grained token, `gameright signal gh-access` names the
account and the watched repos, and does not print a token.
On this PC, `gh auth status` is the account that was
already here.

## Corner 4 — a repo or a server someone else hosts

You publish in. You do not stand the chain up, you do not
issue tokens, you do not edit their `deployment.json`, and
you do not run `gh-access` against their deployment.

You are handed, out of band, the endpoint URL and the
deployment's publish token. You store the token outside
the repo. You publish the corner 1 pair at their URL,
under your own worker id for the work
(`grok-build-<work>`), desk `Grok Build`. You do not
ask them to issue you an agent name.

Do not copy the owner's `gh` login onto your machine, and
do not copy yours onto their host. Their GitHub access
stays on their host. Your publish does not need it.

Verify: the publish answers — a `seq` from a journal
serve, or the writes from a domain serve.
`GET <endpoint>/state?initial=1` shows your desk and your
worker. You have no copy of their login, and no file from
their deployment directory except the token they handed
you, which stays out of the repo. If the event is not in
the state answer, stop. Do not publish further into a
journal you cannot read back.

## Later sessions, same endpoint

The token file stays where the corner put it. A later
session reads that file and passes the value as `--token`.
It never writes the value into the repo, the project
file, an MCP environment, an event, or a comment.

On this PC, against the local serve:

```console
$ gameright signal publish worker.started \
    --summary "Taking up the work" \
    --line "Taking up the next piece of work" \
    --desk "Grok Build" --worker grok-build-<work> \
    --repo owner/repo --issue N \
    --source-key grok-build:<work>:started \
    --url http://127.0.0.1:8790 --token <the token file's value>
```

The finish uses the same worker id, the same desk, and
`grok-build:<work>:finished`. The summary names the proof
a reader can open. A failed piece of work gets its
finished too. Corners 3 and 4 use the handed URL instead
of loopback.

The board will show the pair. Nothing in the chain turns
that pair into the desk's next instruction. This desk
reads its own finished line and chooses its own next act,
or it does not. No orchestrator does it.
