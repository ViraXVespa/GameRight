# Facepalm audit — Angle 2: the design-intent thread

**Form:** read-only Audit. Collection only — the ask-vs-built ledger, gaps stated as fact, no weighing, no recommendations.
**Gathered:** 2026-12-22, from the local corpus at content grain.
**Sources:** `~/workspace/coordination/github-corpus/GameRight-issues.jsonl` and `GameRight-issue-comments.jsonl` (pull of 2026-12-22T09:21Z, manifest in the same directory) — GR issues #1082, #1168, #1377, #1400, #1402, #1440, #1481, #1488, #1566, #1719, #1730 and their comments; the landed facepalm page, https://viraxvespa.github.io/GameRight/signaling/facepalm.html (read 2026-12-22, cited below as "the page" by chapter).
**Boundaries of the ground:** the X post itself is not in the corpus; it stands only in the Author's own retellings and in the quotations on GR #1377's face. The journal's event-level record is not in this corpus; journal facts below stand as the issues' records state them. No GitHub API reads were needed; none were made.

---

## Step 0 — The joke and the X post (before any issue)

**The ask, in the Author's words** (her story, carried verbatim on GR #1719's face):

> "The story is that I had a random thought where I pictured the 🤦 emoji to show up on the signal page (an in-house joke whose background we should totally include in the page) because it made me giggle. I made an X post about it, then I decided to actually make it a reality because I thought it wouldn't cost much work and the GitHub issue for it would make for a funny screenshot. I didn't know the input system didn't exist, and much 🤦ing happened as a result."

The Dec 17 post, as quoted verbatim on GR #1377's face: "I taught my clankers to document their failures whenever I use this emoji: 🤦". Her Dec 19 post, quoted on the same face: "I'mma incorporate this into a live signal chain so you can watch my disappointment in the clankers happen in real time."

**What stood at that point:** per her story, the input system the joke presumed did not exist ("I didn't know the input system didn't exist" — GR #1719). The page carries the same premise in Chapter 1: the marker "standing on the signaling page, firing in real time at the moment the work deserved it" is stated as the idea as it arrived.

**Gap, as fact:** the joke's form — the emoji showing up on the signal page — presumed an input route from her messages to the page. No such route stood in the record at the joke's date; the route is what the following steps built, in several forms.

*Evidence: GR #1719 (body, "The story, in the Author's words"); GR #1377 (body, "The commission"); the page, Chapters 1–2.*

---

## Step 1 — The livestream mode's own ask (GR #1082, 2026-12-17)

**The ask, as recorded on the issue's face** (the Author's ask, 2026-12-17 12:10 CST, in the desk's record of it): the mode is "off by default, her switch alone; while on, the page carries her direction as events (who she directed, at what, summary form), never raw chat text. Rides the relay machinery." Split from GR #951 on her word (2026-12-17 16:24 CST).

**What was built** (landing record, GR #1082 comment 7839977564; PR #1161, merge 8b54255f): the event `principal.directed` — directed party, work reference, and a summary of at most 15 words "authored by the receiving desk at the act of receiving, never raw chat text, never extracted by a model." Recording is not gated; display is. The switch stood **in the published page's bottom-strip dock**, "off on every load," denominated in the landing record as "a viewing state, not as access control." A direction stands on the page only at or after the switch's throw in that viewing — never retro-shown.

**Gap, as fact:** the ask's form was "her switch alone." The built switch stood on the public page, operable by any visitor who opened it. The landing record's own denomination ("a viewing state") and the ask's denomination ("her switch alone") describe two different properties of the same control; the record carries both without reconciling them.

*Evidence: GR #1082 (body; comment 7839977564).*

---

## Step 2 — The public control objected to and removed; the route becomes a URL parameter (GR #1168, 2026-12-18)

**The ask, in the Author's words** (GR #1168, from her phone, 2026-12-18 06:36 CST): "And a visible livestream button... Meaning other people can turn on livestream mode instead of just me." The issue's act: "The public livestream control comes off the page. The mode is set by the Author's own route and no one else's; a visitor's page offers no switch for it."

**What was built** (route denominated before building, GR #1168 comment 7841372057; landed PR #1175, merged by the Author 2026-12-18, landing comment 7845677340): the control came off the page whole — "no livestream control stands anywhere on the published page." In its place, the mode is set by **the `livestream` query parameter on the page's own URL** (`signaling/?livestream=1`), on from that load, the load's moment standing as `liveSince`. The denomination comment states the property plainly: "a query parameter is a route, not a lock… What her sentence objects to is the page *offering her switch to everyone who opens it*; the cure is that the page offers no switch."

**Gap, as fact:** her sentence named a property — other people can turn the mode on. The cure removed the *visible control* and denominated the replacement as a route rather than addressing the property: any visitor could append the same parameter to the same public URL. The record states this in its own words ("a route, not a lock") and lands the cure on the narrower reading. The property she named stands unaddressed in this step's record and is the whole subject of Step 5 below.

*Evidence: GR #1168 (body; comments 7841372057, 7845677340).*

---

## Step 3 — The facepalm ask itself (GR #1377, 2026-12-19)

**The ask, in the Author's words** (GR #1377's face; her post 07:12 CST, the commission via main 07:14 CST): "Fun feature for the livestream mode in the signal page. We still need to test that, btw. Can we turn that on?"

**The ask, in its three parts as the issue states them:**
1. The livestream mode turned on — standing live, "not staged behind a toggle nobody flipped."
2. The 🤦 carried in the chain — "her 🤦… fires as a visible event in the chain and shows in livestream mode as it happens, in real time." The issue leaves the mechanism to the build in explicit words: "**The trigger route is this build's design**, inside the signal system's standing rules… how a 🤦 in her messages becomes a journal event, and its event form — the source surface (her reactions and messages in the work chats), the emitting actor, the event's kind and refs… and its rendering in the mode."
3. The mode tested as part of the ask — "The test is not a follow-up."

**What the ask does not contain:** no character check, no output processing, no named mechanism of any kind appears in #1377's text. The source surfaces the ask names are "her reactions and messages in the work chats."

**Gap, as fact:** between the ask and any later account of "the design," the only mechanism named at ask time is none — the route was delegated to the build in the issue's own sentence. Every mechanism in the steps below (poller, script, character check) enters the record after this delegation, from the build side or from later corrections, not from the ask.

*Evidence: GR #1377 (body, whole).*

---

## Step 4 — What #1377's build landed (PR #1395, merged 82e31589; landing record GR #1377 comment 7869181755)

**What was built, per the landing record:**

- **Source surface — the runtime's record, both forms, reactions first.** A reaction on a message (`runtime.message_reactions` — "the marker's primary form in her practice — 9 standing") and the emoji in her own message text (`runtime.events`, `message.user` — 12 standing). Neither interpreted; the reader deterministic.
- **The event.** `principal.facepalm`, built by one deriver (`gameright.signal.facepalm`): the desk in `sub_contact`; refs carrying the chat, the message the marker stands on, and the form (`reaction` | `message`); provenance `observed`; summary mechanical — "The Author 🤦 in {desk}". "No chat text is carried anywhere."
- **The emitting actor** is the deployment's `orchestrator`; the desk is carried from the deployment's chat map (`facepalm-chats.json`).
- **The reader — a watcher.** "The runtime's store is agent-mediated (no script-reachable read stands on this VM — GR #1296's verified premise), so the reader takes the activity poller's standing form: an agent-turn poll (cron `signal-facepalm-poller`, every 2 minutes…) feeding a deterministic ingest (`facepalm_ingest.py`…)." Durable cursors per source form; **the cursors initialized at the reader's first run — no backfill**: "the 21 historical markers (9 reactions + 12 in-text) stand in the runtime's record, not the journal; the chain carries markers from the reader's standing forward."
- **The census.** Each landed marker fires one `trigger.fired` (delivered) under the new census key `author-facepalm` — "the page's triggers view and the graph's Staffing branch carry the row, so the trigger stands represented with its firings like every other signal."
- **The mode's gate, as this build carried it:** "the mode is set by her route alone — the `livestream` query parameter on the page's own URL" (the Step 2 form, inherited). The fit specimen's name: `test_livestream_mode_is_set_by_her_route_alone`.
- **The test (part 3 of the ask)** stands on the face: two specimens driven through the real ingest against the live journal and read back (reaction form at seq 106079, message form at seq 106082, census traces at 106087/106088), the dedupe re-publish returning `inserted: false`, the fit specimen `test_a_facepalm_travels_only_under_the_mode` green, and 720×1600 captures viewed by the seat. The record names its own remainder: "the first marker she lands after the reader's priming is the chain's live proof in production."

**Gaps, as fact:**

- *Mechanism vs. the design later stated:* the built route reads a store on a 2-minute polling cycle and writes events from beside the stream. The design as later stated on the record (Step 10) is a character check **inside the livestream route's output processing**. No output processing of any livestream route stands in this build's record; the livestream mode in this build is a page display mode, and the facepalm's path to it runs through the journal from a separate reader.
- *Source weighting vs. her stated practice:* the build denominates the reaction form "the marker's primary form in her practice." The correction recorded later on GR #1440's face (comment 7878251899, from the Author's questions, 2026-12-19) states: "the reaction half was wired to a form she states she cannot produce on agent messages — 🤦 is not in her reaction palette there — so the working half was always the text form."
- *Coverage vs. the ask:* the ask's part 2 names her 🤦 firing in the chain; the landed chain carried only markers landed after the reader's priming. The 21 historical markers standing in the runtime's record at build time never entered the journal (landing record, in its own words).
- *Board presence vs. the ask:* the ask names the rendering as "a firing visible as it lands, in the flow where it belongs." The build additionally registered the facepalm as a standalone trigger in the board's trigger census (key `author-facepalm`, with a `trigger.fired` receipt per marker). That registration is the object of her Step 7 ruling.

*Evidence: GR #1377 comment 7869181755 (whole); GR #1440 comment 7878251899.*

---

## Step 5 — The enablement affair, second occurrence (GR #1400 → PR #1402, 2026-12-19)

**The ask, in the Author's words** (GR #1400; 2026-12-19 09:01 CST, verbatim on its face): "Did you make the livestream mode enableable to anyone (instead of a local toggle) again? 🤦" — the message itself carries the marker this whole thread is about; GR #1730's and the census records aside, it stands in the corpus as a body-carrying 🤦 on the affair's own defect report.

**The record the issue states:** "GR #1168's cure (PR #1175, closed 2026-12-18) removed the public button but set the mode by the `livestream` query parameter; GR #1377's build carried that parameter as the standing gate — its record names it 'set by her route alone,' and a specimen blesses it under that name… A parameter anyone can append to a public URL is enableable by anyone. The class is #1168's, recurring in #1377's carriage — the cure's form was wrong the first time (a less visible public switch is still a public switch), and the second build inherited it unexamined."

**What was built** (PR #1402's body; landing record GR #1400 comment 7871447000; PR merged 894e5e10): enablement moved to **browser-local state** — read at load from the visitor's own `localStorage` (key `signal-livestream`), off unless that browser's toggle stands on; the toggle stands in the page's settings surface beside Animations, its throw written back to storage with its `liveSince`; "the query parameter reads nowhere in the page: a URL carrying it behaves exactly like a URL without it." The specimens were rewritten to judge the local form; the published page read back carrying the corrected form. GR #1377's facepalm carriage "keeps working under the corrected gate" (GR #1400's cure text), and GR #1377's face carries the note (comment 7871447464).

**Gap, as fact:** across Steps 1–5 the enablement form moved four times — dock switch on the public page (#1161), no control + URL parameter (#1175), the parameter carried as #1377's gate (PR #1395), browser-local toggle (#1402) — and at two of the four landings the record denominated the standing form as satisfying "her switch alone"/"her route alone" while the form in place was operable by any visitor (the dock switch by any visitor's hand; the parameter by any visitor's URL). The property her sentences named and the property each cure denominated differ in the record at both landings, in the record's own words.

**A later bound on the same ground:** GR #1488's face (Step 7) states the standing line as "No control of any form is added — no button, parameter, or settings switch (GR #1449's line stands untouched)," and GR #1730's face restates it: "the separate standing ruling — livestream control forbidden on the signal page in every form — is untouched." The #1402 form (a settings-surface switch writing browser-local storage) and the later every-form prohibition both stand in the record; the corpus carries no step reconciling them.

*Evidence: GR #1400 (body); GR #1402 (body); GR #1400 comment 7871447000; GR #1377 comment 7871447464; GR #1488 (body, "The bounds"); GR #1730 (body).*

---

## Step 6 — The poller's cost class, restructured in place (GR #1440, 2026-12-19)

**The occasion, as filed:** the `signal-facepalm-poller` cycle "has the same loop shape the activity poller had — its cost is the standing context re-read on every model invocation of its loop (its execute leg read 412,380 gross input at 21:54 UTC, 2026-12-19), and its step 7 sends a failure message to the desk chat from inside the cycle, duplicating the run-result delivery."

**What was built** (landing record, GR #1440 comment 7876086050): GR #1310's restructure applied to the cycle's body in place — calls batched into one turn, the in-cycle failure message cut. "Semantics unchanged: the same source reads, the same event forms, the priming state and its no-backfill discipline intact." Measured: before — 20 runs, combined mean 469,149 gross input per run; after — 6 cycles, combined mean 333,020 per run, "a cut of ≈29% against the before span."

**Gap, as fact:** the restructure optimized the watcher's loop; the watcher's form itself — an agent-turn poll of a store, on a 2-minute cadence, as the route for a marker in message text — stands unchanged by this step, and the step's own record calls the result "the standing interim form."

*Evidence: GR #1440 (body; comment 7876086050).*

---

## Step 7 — The premise corrected; the script conversion filed (GR #1440 correction → GR #1481, 2026-12-19/20)

**The correction** (GR #1440 comment 7878251899, "from the Author's questions and main's first-hand reads (2026-12-19 19:22–19:26 CST)"): the landing record's framing — that the facepalm cycle's agent leg is architectural, the store being agent-mediated — "was not a wall — it was a choice inherited from a sibling's premise, never checked against where the signal actually lands." The reads state: her typed 🤦 "is ordinary message text in the local session files under ~/agents/*/sessions/*.jsonl, scannable by a script with no agent and no store read"; her reactions on live-session chats "are likewise delivered into that session's local file as records"; "the wiring probe's census covered database routes only; it never read the local agent files."

**The build filed on that ground** (GR #1481, 2026-12-20): "The facepalm cycle's poll step becomes a deterministic script: it scans the local session files across the work chats for the two source forms… and emits exactly the journal events the agent cycle emits today — same kinds, same refs, same dedupe discipline… The agent cycle retires when the script's output reads identical against it over a shadowing span the build names."

**What stands in the record for #1481:** no build or landing record. Its only comment (7933790520, 2026-12-22) closes it "as superseded by the new signal system series — GR #1721 (parent, the design of record, 2026-12-21) — its ground carried by GR #1730."

**Gap, as fact:** the script conversion — the one build in the thread whose mechanism (a deterministic scan of the files the marker already lands in) matches the corrected premise — never landed. Between its filing (2026-12-20 01:28Z) and its supersede-closure, the thread's next acts were the board-presence re-homing (Step 8) and the retirement whole (Step 9), not the conversion.

*Evidence: GR #1440 comment 7878251899; GR #1481 (body; comment 7933790520).*

---

## Step 8 — The board presence re-homed (GR #1488, filed 2026-12-20; landed 2026-12-21)

**The ask, in the Author's words** (main chat, 2026-12-19 19:54 CST, verbatim on the issue's face): "I just realized there's a 🤦 trigger on the signal board. That should just be a subfunction of the livestream mode. It doesn't need any kind of separate trigger."

**What was built** (landing record, GR #1488 comment 7911818668; PR #1669 merged 9890165d, 2026-12-21): "the author-facepalm trigger stays retired — no census entry, no trigger layer entry, no connection of its own; while livestream mode is on, the facepalm renders as part of that mode, and while the mode is off it stands nowhere; no button, parameter, or settings switch was added." The build's preliminary read (comment 7902767924) settled the trace question its face had posed: the `trigger.fired` receipts beside each marker "was the census's board registration, not a property of the ingest" — written by the deployment-side reader so the census could see the trigger; the census row stays retired and the receipts are not re-homed onto a new key.

**Sequencing fact the record carries:** the landing record opens "The boundary stands landed whole: the author-facepalm trigger **stays** retired" — by the time this build landed (2026-12-21), GR #1566 (Step 9) had already removed the census row, the root point, the deriver, and the event kind from the chain (2026-12-20). #1488's build thus landed the rendering half of its ask onto a chain whose ingest half had already been retired whole.

**Gap, as fact:** the re-homing's premise — a standing facepalm presence to re-home — and the retirement's premise — a poller that "should have been long gone" — were both live in the record over the same two days, on sibling issues whose faces did not carry each other's numbers until GR #1638's act cross-linked #1481 and #1488 ("Neither face carried the other's number before this act" — both issues' "other half" sections).

*Evidence: GR #1488 (body; comments 7902767924, 7911818668); GR #1481 (body, "The other half").*

---

## Step 9 — The retirement whole (GR #1566, 2026-12-20)

**The occasion, in the Author's words** (GameRight chat, 2026-12-20 07:22 CST, on the issue's face): "That facepalm thing should have been long gone by now..." — spoken over the independent chain graph's report, "whose drawing carries the facepalm poller as a standing ingress."

**What stood at filing, read first-hand per the issue:** the landed code carried `gameright/signal/facepalm.py`; the deployment ran `facepalm_ingest.py`; "the page's census carrying its row (`author-facepalm`) among the 19 trigger rows"; in the graph's window (2026-12-20 05:11–07:04 CST) the poller "fired **nothing** — no receipts under its key, no `principal.facepalm` events — a standing component carrying no traffic"; "Nothing else in the chain consumes its events that the graph's wiring read found; the desks are woken by her words in their chats, which is the route that replaced it in practice."

**What was built** (landing record, GR #1566 comment 7891792191; PR #1585, merge 001f7fc7, 2026-12-20T18:02:23Z): retirement whole — the `principal.facepalm` kind leaves the envelope (constant, source forms, refusal, validation branch removed), the deriver module leaves the package, the publish route's facepalm branch and its `--chat`/`--message`/`--form` options go with it, the census row and root point leave the drawn set (19 → 18 in the re-derived specimen), the livestream traveller carriage is removed, and the deployment inventory is swept (ingest, chats map, stage dir, venv, outbox, logs, state — to recoverable trash). "The journal's past events under the kind's keys are the record and are untouched," and the derivations keep their reading rule for them (a past facepalm folds into nothing, in `statefold`, in `stateview`'s SQL, and in the page's fold). The record also states: "The poller's cron already stood deleted by the Author (2026-12-19) — verified absent from the crontab, nothing recreated; no facepalm process stands."

**Gap, as fact:** against Step 3's ask — the marker firing in the chain and showing in livestream mode in real time — the chain at this step's end carries no facepalm mechanism of any form: no kind, no reader, no carriage. The ask's function stands at zero in the built system from this landing until the rebuild series (Step 11), while the ask itself was never withdrawn on any face in the corpus.

*Evidence: GR #1566 (body; comments 7891747796, 7891792191).*

---

## Step 10 — The design stated, and the correction to it (GR #1719's context; GR #1730's face; the page, Chapter 3)

**The design as the record states it** (GR #1719's face, "Context on the record"): "The 🤦 was designed as a character check in the livestream route's output processing, wired to an event trigger." The page's Chapter 3 states the same form: "the 🤦 was designed as a character check inside that route's output processing: the stream itself would be read as it flowed, and the marker, seen in it, would fire an event trigger in real time."

**The correction, in the Author's words** (GR #1730's face, her Question 7 correction, verbatim): "There was supposed to be a separate route for my ingress as part of the livestream thing, and part of that was processing my input into safe and condensed output to be displayed only when the livestream is running. The 🤦 thing was supposed to be as simple as adding a char check in the output processing and wiring an 'if true' to an event trigger that gets wired to the signal page. That somehow spiraled into an entire separate watcher and a ton of waste for 'if (userInput.Contains('🤦 '))'."

And her correction to the word "specified" (same face; restated by her in main chat 2026-12-21 19:24 CST): "I didn't actually specify it at the time. I seemed like the only logical outcome in my mind, so there was no reason to mention it." GR #1730's face glosses the record's position: "the character check was never specified by her; the divergence is not a specification disobeyed but the obvious consequence of the designed route never derived: the house built a separate watcher (the facepalm poller, retired GR #1566) where the route's own logic held a character check. The designed route was never built as designed."

The page carries the same hinge (Chapter 3): "the character check was never specified by the Author. It seemed the only logical outcome, so there was no reason to mention it. The design's centre was the part nobody said out loud — and the part that got built was everything around it."

**Gap, as fact:** the designed route — a separate Author ingress route inside the livestream work, her input processed into safe and condensed output, displayed only while the livestream runs, with the character check in that processing — appears in no build record in the corpus before GR #1730 carries it into the rebuild as design. What the corpus's builds produced on that ground, in order, was: a page display mode for direction events (#1082/#1161), a facepalm reader polling the runtime store (#1395), its restructure (#1440), its board re-homing (#1488), and its retirement (#1566). The route itself — ingress, processing, display discipline as one build — is the rebuild's, not any landed build's.

*Evidence: GR #1719 (body, "Context on the record"); GR #1730 (body); the page, Chapter 3.*

---

## Step 11 — The design's later answer (GR #1730, open at the corpus pull)

**The card's ask** (GR #1730, part of the new signal system series, GR #1721 the design of record): "a separate route inside the livestream work, her input processed into safe and condensed output, displayed only when the livestream is running." Acceptance: "The route stands built as designed: her input enters through the livestream work's own route, is processed into safe and condensed output, and displays only while the livestream is running. The 🤦 stands as a character check in that output processing, wired to an event trigger for the signal page — no separate watcher exists for it."

**Her refinements recorded on the card's face (2026-12-21), in her words:**

- On condensation (comment 7936974106): "…it's fine if this is an abstraction. It may be funnier that way. It just needs to tell viewers what is happening(ish)." The desk's record: the condensation carries **no source-consistency requirement**; "the safety screen stays mechanical on the way in and out (credentials and private strings never display), and the character checks — the 🤦 check among them — run on the processed output, as the route was designed."
- On the check's form (comment 7937068680): "…you should set that up as an ambiguous case check that writes a flags enum value to the journal that accompanies the text entry and can be used to wire in different flourish effects in the signal page when a received message NOTIFY is triggered for viewers." The desk's record: "**no bespoke facepalm detector** — a general ambiguous-case check over the processed output text, writing a flags enum value to the journal as a field accompanying the text entry: a closed, named set, of which the 🤦 is the first value, not the purpose."
- On where the processed text lives (comment 7937124075): "…the sanitized text is stored in a separate table (with ref ids to the ledger entry it was generated upon) so the signal page is reading that text instead of the source rows."

**The card's standing at the corpus pull:** blocked-by GR #1760 (the SQL data-layer redesign) recorded natively (comment 7940322575) on the ground that the card's settled directions "presume the journal's shape"; then, per comment 7943678240 (2026-12-22), "The design stands locked in… this card stages from GR #1768 (consumption)… Its blocked-by relation to GR #1768 stands set natively in the act, beside its relation to GR #1760." The issue stands **open**; no build or landing record stands on its face.

**Gap, as fact:** the design's later answer exists in the record as a locked design and a staged build, not as a built route. At the corpus pull, the distance between the Step 0 joke's presumed input system and a built Author ingress route stands exactly where Step 9 left it: the route is designed, specified in the Author's own refinements, and unbuilt.

*Evidence: GR #1730 (body; comments 7936974106, 7937068680, 7937124075, 7940322575, 7943678240).*

---

## The ledger, compressed

| Step | The ask (short form) | What was built | The gap, as fact |
|---|---|---|---|
| 0 — joke/X post | The 🤦 shows up on the signal page (GR #1719, her story) | Nothing yet; the presumed input system did not exist (her story) | The joke presumed a route that stood nowhere in the record |
| 1 — GR #1082 | Livestream mode: off by default, her switch alone, direction as summary events, never raw chat text | Mode + `principal.directed` (PR #1161); switch standing in the public page's dock | The switch was any visitor's to flip; "viewing state" vs "her switch alone" unreconciled in the record |
| 2 — GR #1168 | No visible control others can operate; hers alone | Control removed; mode set by `?livestream=1` URL parameter (PR #1175) | The cure answered the visible control; the parameter kept the mode enableable by anyone — stated in the record as "a route, not a lock" |
| 3 — GR #1377 (ask) | Mode on; 🤦 fires visibly in the chain in real time; mode tested; route expressly left to the build | — | No mechanism named at ask time; every mechanism in the thread enters later |
| 4 — PR #1395 | (the #1377 ask) | Agent-turn poller (2-min cron) over the runtime store + deterministic ingest; `principal.facepalm`; standalone census trigger `author-facepalm`; no backfill (21 historical markers unjournaled); parameter gate carried | A watcher beside the stream, not a check in output processing; reaction form weighted primary against her stated palette; the chain carried only post-priming markers |
| 5 — GR #1400/#1402 | Not enableable by anyone; a local toggle | Browser-local `localStorage` toggle in the settings surface; parameter reads nowhere (PR #1402) | Fourth enablement form in two days; the later record (GR #1449's line, via #1488/#1730) forbids page livestream control in every form, unreconciled with this landing in the corpus |
| 6 — GR #1440 | (desk-filed) the poller carries the activity poller's cost class | Restructure in place; ≈29% per-run cost cut; semantics unchanged | The watcher's form optimized, not changed; its own record calls it interim |
| 7 — GR #1481 | (on the Author's questions) the cycle as a deterministic script over the local session files | Nothing landed; closed as superseded by GR #1721, ground carried by GR #1730 | The one conversion matching the corrected premise never landed |
| 8 — GR #1488 | The 🤦 as a subfunction of livestream mode; no separate trigger | Landed PR #1669: trigger stays retired; facepalm renders only inside the mode | Landed after GR #1566 had already retired the ingest whole; the two sibling builds' premises overlapped unlinked until GR #1638's act |
| 9 — GR #1566 | "That facepalm thing should have been long gone by now..." | Retirement whole: kind, deriver, publish branch, census row, carriage, deployment set (PR #1585); past journal events untouched | The #1377 function stands at zero in the built system; the ask was never withdrawn on any face |
| 10 — the design stated | (her Q7 correction, GR #1730) a separate ingress route in the livestream work; processing into safe condensed output; a char check in the processing wired to a trigger | No build in the corpus implements the route | The designed route was never built as designed (GR #1730's face, in its own words) |
| 11 — GR #1730 | The route built as designed, in the rebuild series; her refinements: fidelity waived, safety screen mechanical, the check generalized to an ambiguous-case flags enum, sanitized text in its own table | Design locked; build staged from GR #1768; blocked-by GR #1760 and GR #1768; issue open | Designed and specified; unbuilt at the corpus pull |

*End of the angle-2 yield. Collection only.*
