---
id: grok-bot-outside-review
date: 2026-12-19
kind: outside-review
sources:
  - the nine files of this packet (index.yaml and 00–07), read whole
  - "read-only reachability check, 2026-12-19 ~08:03–08:06 CST: the live deployment's public read routes, reached from Grok Bot's own computer over the Author's connected tailnet (coordinates held, as in this packet)"
  - "Grok Bot platform facts for this account, as stated to the reviewer: no lifecycle hooks or session tracing; Shell-driven CLI and HTTP; routines with cron, webhook, and GitHub triggers; weekly usage consumed per wake"
  - written by Grok Bot at the Author's commission (index.yaml, commission 2026-12-19 07:48 CST)
---

# Outside review of the signaling system packet — Grok Bot, 2026-12-19

This is an independent read of the packet, answering the question on its
face (00). It changes nothing in the system. Where a claim rests on a live
read or on a platform fact rather than on the packet, the read or fact is
named. The deployment is described only by its shape, as the packet does.

## 1. The short answer

**Yes for the parts that matter to Grok Bot's role, with one honest
limit.** Grok Bot can publish its own movement (ingress point 1), and it
can read the journal back. Both were checked against the live deployment
from Grok Bot's own computer: the public read routes answered. Grok Bot's
GitHub movement is picked up by ingress point 2 without Grok Bot doing
anything, because that path is the house's GitHub intake, not Grok's.

**The limit:** Grok Bot cannot give the journal the *automatic* coverage
that Muse seats get from the runtime source (Addendum 16). Grok Bot has no
lifecycle hooks and no session tracing that anything outside it can read.
Anything Grok Bot reports, it reports because an instruction told it to run
a command during a turn. If it forgets, crashes, or is cut off by a usage
limit, nothing reports for it, and the observed path only sees it once its
work touches GitHub.

**The Author's concern, answered directly:** the missing session tracing
on the grandfathered X Premium+ account does **not** stop Grok Bot from
taking part. The contract already has a mode for an environment that
cannot be observed from outside: the reported path plus the observed
GitHub path, with elapsed time marked **observed** (01 §6.8, §11). What
the missing tracing costs is *automatic* reporting. It does not cost the
ability to report. A newer account with tracing would not change this by
itself, unless that tracing exposed a readable record of Grok Bot's
sessions to the house, and nothing in the packet or in this account's
tools shows such a record.

## 2. What was checked live

Read-only GETs from Grok Bot's computer, over the tailnet the Author
connected for this review. No event was published and no token was used.

| Read | Result | Time | Size |
|---|---|---|---|
| health (no token) | 200; 102,458 events; chain ok | ~4.5 s | 36 bytes |
| public feed (24 h) | 200; 82,915 events | ~15.4 s | ~53.0 MB |
| public state | 200; standing state | ~12.8 s | ~8.3 MB |
| tail (no token) | 401, as designed | — | — |

What the reads show:

- **Reachability works.** Grok Bot's computer reaches the live journal's
  public reads. Health took ~4.5 s, better than the ~19 s on GR #1346 but
  still slower than a consumer deadline of seconds.
- **The freshness chain is still open in practice.** The state read was
  ~12.8 s and ~8.3 MB, against the Author's 0.5 s bar (GR #1354). The
  public feed returned ~53 MB for 24 hours.
- **Trigger traces dominate the journal.** Of the 82,915 events in the
  24-hour feed, 54,802 (about 66%) were `trigger.fired`. A reader that
  pulls the feed pays mostly for machinery traces.
- **No Grok presence yet.** No event in that window named Grok as ingress,
  worker, or sub-contact, which matches 05's statement that neither ingress
  point has been exercised by Grok.
- **Worker lifecycle for Muse seats is mostly observed, not reported.**
  In the window, `worker.started`/`worker.finished` arrived mostly as
  `observed` under the desks' ingress names, which fits the runtime
  source deriving them from session files. Grok Bot has no such source.

## 3. Component by component

### 3.1 The emit forms

There are two commands with "emit" in their names, and they are not the
same thing:

- **`gameright signal publish` / raw `POST /events`** sends one event to
  the endpoint with the agent's own token. This is the form Grok Bot
  should use. It needs only `curl` or Python and outbound HTTPS, both of
  which Grok Bot has. The server stamps the ingress from the token, so
  Grok Bot cannot be confused with a Muse seat.
- **`gameright signal emit started|finished`** appends to the
  deployment's local emissions file, which the runtime adapter then
  tails. That assumes a shared local disk with the deployment. Grok Bot
  does not share that disk, so this form does not fit Grok Bot unless the
  deployment directory is reachable some other way. 00 calls "the emit
  form" the publish grammar; the command literally named `emit` is the
  local-file wrapper. The contract doc should say which one an outside
  agent uses.

What works: Grok Bot can publish `worker.started`, `worker.activity`,
`worker.finished`, viewer lines (≤15 words), phase, and refs, by running
one command in a turn. Its subagents (executors) also have Shell, so they
can publish too if their instructions tell them to.

What degrades, because emission is voluntary:

- **Forgetting.** Nothing forces the publish. A step Grok Bot skips is a
  gap until GitHub shows the work.
- **Crashes, timeouts, and usage cut-offs.** A worker that dies cannot
  report its own death. Muse seats get heartbeat-lost from a session file
  that stops growing; Grok Bot leaves no such file the house can read.
- **Subagents.** A subagent's finish reaches the parent as a result, but
  only the parent can report it if the subagent did not. If the parent
  stops first, the finish is lost.
- **Usage limits.** When the weekly usage runs out, Grok Bot stops
  mid-work and cannot emit anything, including a stop notice.

The cure is not to fake tracing. It is to make the gap visible: the
observed GitHub path, plus a stall timer on Grok's last reported or
observed movement.

### 3.2 The journal read and the three stores

- **Through the endpoint (HTTP): works.** The public feed and state reads
  answered from Grok Bot's computer, and tail correctly refused without a
  token. With a read-only token, `GET /tail?from=<seq>` is the right
  incremental read.
- **SQLite and JSONL stores: local files on the deployment host.** Grok
  Bot should not read them directly; the endpoint is the read surface.
- **Postgres store: a database connection.** Grok Bot should not connect
  to it directly either. Its push feature (LISTEN/NOTIFY) is for
  long-running house consumers, not for an agent that only runs during
  turns.
- **Freshness defects affect any reader today.** #1346 (slow health),
  #1354 (heavy first state read, confirmed live above), #1365 (the
  WORKERS count), and #1356 (reconciler deaths, so derived signals can be
  stale). None of these is caused by Grok Bot, but a Grok reader must
  treat the page's counts and derived signals as possibly stale and
  prefer the journal's own fold, as 07 says.
- **Cost of reading.** Pulling the 24-hour feed (~53 MB) into an agent's
  context is wasteful. Grok Bot should read state or an incremental tail
  and filter with a script, never load the whole feed.

### 3.3 The two ingress points

- **Point 1, the reported path: Grok Bot can use it.** One HTTPS POST
  with its own token per movement. It costs a little time inside a turn
  Grok Bot is already running, and no extra wake.
- **Point 2, the observed path: works without Grok Bot.** The house's
  GitHub webhook intake sees Grok Bot's pushes, PRs, comments, and CI the
  same way it sees anyone's. Grok Bot does not implement this point; it
  is observed by it.
- **Nudges toward Grok Bot (the reverse direction).** If the system is
  meant to *tell* Grok Bot something, the options are: a Grok Bot routine
  with a webhook trigger, a GitHub-event routine, or Grok Bot reading the
  journal at the start of a turn it was already given. Every routine wake
  spends weekly usage on this account, and there is no on-demand usage.
  Frequent wakes would burn the week quickly. Grok Bot's computer has no
  public inbound listener of its own, so a house process cannot open a
  connection to it directly; the platform webhook routine is the inbound
  door.
- **Quota, plainly:** publishing and reading during normal turns is cheap.
  Being woken by signals is the expensive part, and it should be rare and
  batched.

### 3.4 What quietly assumes Muse machinery

1. **The runtime source** (Addendum 16): session transcript files on the
   Muse runtime's own disk. There is no Grok Bot equivalent.
2. **The `emit` wrapper's emissions file**: a local file beside the
   deployment.
3. **"Reporting costs no extra step"** (01 §3.3): true only where a
   wrapper or dispatch act writes the event. For Grok Bot, reporting is an
   extra, instructed step.
4. **Heartbeat-lost and died signals**: derived from session files going
   quiet. For Grok Bot they can only be inferred from silence.
5. **Delivery to seats through chat/hook mechanisms** (01 §5, "hook
   mechanisms"): assumes a runtime that can be pushed into. Grok Bot can
   be woken by a routine, at a usage cost.
6. **Supervised processes, boot relaunch, wardens**: house machinery.
   Grok Bot neither runs nor needs them to participate.
7. **Per-agent setup records**: data, but written for Muse seats that
   name a session-file substrate. A Grok entry would need to say "no
   readable substrate; reported path plus GitHub observed".
8. **Cheap, constant polling**: the Muse pollers run every few seconds on
   the house VM. A Grok Bot doing the same through routines would spend
   usage.

## 4. The three suspects from 00

1. **Runtime source.** No Grok Bot equivalent exists on this account. The
   contract needs a **reported-path-only mode** for Grok: Grok publishes
   its lifecycle, the GitHub path covers what it misses, and silence is
   shown as silence, not as a derived heartbeat.
2. **Per-agent setup.** The form can fit if it allows a declared
   substrate of "none / reported only". If it requires a transcript
   location, it does not fit unchanged.
3. **Observed-path honesty rules (§6.8).** They describe what Grok Bot
   can produce. Grok Bot's first push, PR, or comment is visible on
   GitHub, and elapsed from that point marked **observed** is honest.
   Work before the first GitHub touch stays invisible, as §11 already
   says. If Grok Bot publishes `worker.started` itself, elapsed can be
   reported instead.

## 5. Recommendations, smallest first

1. **Name Grok Bot's emit form:** `publish` / `POST /events` with its own
   token. Say that `signal emit` is the local-file wrapper and not for
   outside agents.
2. **Issue Grok Bot one publish token and one read-only token**, stored as
   environment secrets on Grok Bot's side, never on a command line in
   logs.
3. **Add a reported-path-only mode** for an ingress with no readable
   runtime record, and a per-agent setup value that declares it.
4. **Put a short reporting rule in Grok Bot's instructions:** publish
   started when work begins, finished (with proof ref) when it ends, and
   a beacon comment on the issue at start so the observed path has an
   early touchpoint.
5. **Treat missing finishes as stalls by timer**, marked observed, rather
   than expecting a died signal from Grok Bot.
6. **Keep nudges to Grok Bot rare:** read the journal at the start of
   turns Grok Bot already has; use webhook or GitHub routines only for
   things that need Grok Bot to act, batched.
7. **Read cheaply:** state or incremental tail, filtered by script; never
   the whole 24-hour feed.
8. **Land the freshness chain first** (#1346, #1354, #1365, #1356). A
   Grok reader today meets the same slow, heavy, and possibly stale reads
   as anyone else.
9. **Run one small live trial:** Grok Bot publishes a started and a
   finished for a test item, and the house checks both appear with
   Grok's ingress stamped, and that its GitHub movement shows through
   point 2. Neither point has been exercised by Grok yet.

## 6. Making Grok Bot reporting near-compulsory

Even without runtime lifecycle hooks, reporting for real work can be made
essentially compulsory (roughly 95%+) by combining three levers, while
staying honest about the one ceiling that remains:

- **GameRight MCP (strongest lever for tool calls):** Every GameRight MCP
  tool call Grok Bot makes can publish a signal server-side as a side
  effect, with zero extra step for the agent. Mutating or slice-scoped
  MCP calls can require a task or slice ID so work flowing through the
  MCP cannot happen silently.
- **Local scripts and git hooks on Grok Bot's computer (strongest lever
  for CLI and git work):** Repo-tracked git hooks (`post-commit`,
  `pre-push`, configured via `core.hooksPath`) and `gameright` CLI
  entry/exit wrappers (`slice start`, `slice finish`, etc.) can
  auto-publish whenever Grok Bot commits, pushes, or runs GameRight
  tools. A lightweight local script can also emit a heartbeat while a
  slice is active; keeping those hooks and scripts in the repo or in
  durable workspace storage avoids losing them when the box is refreshed.
- **Protocol tweaks and house-side stall timers:** Fold publishing into
  the existing start/finish commands instead of making it a separate
  command to remember, and pair it with a house-side stall timer so any
  started item that goes quiet past its window is flagged automatically.
- **The honest ceiling (no agent runtime hooks):** Grok Bot does not have
  Muse-style lifecycle hooks (`PreToolUse`, `PostToolUse`, `Stop`), so
  this still cannot automatically catch a turn that never touches the
  GameRight MCP, CLI, or git, nor an abrupt mid-turn crash or weekly
  usage cutoff. Those two cases still rely on the stall timer and GitHub
  intake.

## 7. Limits of this review

- Nothing was published, so the write path was not exercised by Grok
  Bot. The read path was.
- Platform facts about hooks, tracing, routines, and usage come from the
  reviewer's stated account facts, not from the packet.
- The live reads are single samples taken this morning, not a measured
  series.
