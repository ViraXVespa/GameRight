# Angle 4 — The metric's biography (Audit, read-only, 2026-12-22)

For every number the facepalm page carries or has carried: how it was produced, what it actually counts, what it missed that a later count found. Collection only; no weighing.

Sources: GR #1719, #1735, #1737 (bodies, read from the local corpus); ~/workspace/marketing/CONTINUITY.md line 46–49 (the facepalm sections); ~/workspace/marketing/facepalm-github-census/CENSUS.md; ~/workspace/coordination/github-corpus/GameRight-manifest.json.

---

## 1. The journal's 11 — principal.facepalm events

- **Value:** 11.
- **Instrument:** an aggregate read of the signaling journal by the GameRight desk, 2026-12-21 ~19:45 CST. The journal stood at 449,913 events at the read.
- **Population as actually counted:** events of kind `principal.facepalm` in the journal. Every one carries provenance "observed" — the retired facepalm poller's form; none self-reported. Span of the 11: 2026-12-17T16:38:59Z → 2026-12-19T19:54:07Z — the poller's working life, not the mark's.
- **What it missed:** everything outside the poller's span and forms — the chat history before the journal (the reactions' first hit is 2026-12-10, a week before the journal's first facepalm), the Author's typed messages as a historical total (the poller's cursors were primed forward with no backfill), and the whole GitHub-side population. The count also cannot speak to its own interior: the read was aggregate — per-event timestamps were never saved, so when the page's rework (GR #1775) needed the 11 split at GR #1377's entry (2026-12-19T13:15:55Z), the split could not stand: the recorded span crosses the cut, so at least one event stands after it, and no record says how many. A relayed consequence of "11/0" was corrected to main the same hour (CONTINUITY.md line 48).
- **What superseded or corrected it:** nothing replaced the 11; it was sharpened by the 8/3 split (entry 3) and re-framed by the later counts as the poller's observed subset, never the total (the desk's staging call at first landing, confirmed by the GR desk). Its refresh is barred while GR #1760 (the SQL data-layer redesign) stands — #1719 stands blocked-by #1760.
- **Evidence:** GR #1719 (the commission: the metric "counted from the journal, not estimated"); CONTINUITY.md line 46 (the count and its composition); GR #1735 (the subset framing).

## 2. The 284 — every journal event whose envelope names "facepalm"

- **Value:** 284 (≈26 events on the record per facepalm; the page's headline form is "11 facepalms, 284 events").
- **Instrument:** the same aggregate journal read, 2026-12-21 ~19:45 CST, journal at 449,913 events.
- **Population as actually counted:** journal events whose envelope names the word "facepalm," by kind: worker.activity 247 (the work and talk the 🤦 generated — not facepalms, and the page says so), principal.facepalm 11, worker.screen 6, issue.opened 5, trigger.fired 4, worker.started 3, issue.closed 3, worker.finished 2, pr.merged 1, issue.reopened 1, pr.opened 1. Plus two adjacent figures from the same read: trigger.fired receipts naming the facepalm family, 4 (inside the 284), and one standing trigger row (key "author-facepalm," outcome "delivered" — a state, not an event); typed_evaluations rows naming facepalm: 0, a named zero.
- **What it missed:** the count keys on the word, not the mark — an event or issue carrying 🤦 without the word "facepalm" is invisible to it; no issue-comment kind stands in its composition at all; and the entire pre-journal chat history and GitHub-side record stand outside the journal by construction. The Author's 2026-12-22 question (did it include issue comments, emoji-titled issues, references to #1377?) established each of those as outside it, and the GitHub-side census (entry 6) is the count that found them.
- **What superseded or corrected it:** not corrected as a figure — it stands exact for what it names. Its scope was successively bounded by the counts that followed it (entries 4, 5, 6), each standing in its own class beside it; the classes are never folded into one another (CENSUS.md, "Standing against the other classes").
- **Evidence:** CONTINUITY.md line 46 (full composition); GR #1719; GR #1735 ("The 284 composition and the figbar stand untouched" by the split).

## 3. The 8/3 split of the 11

- **Value:** 8 reaction-form, 3 message-form.
- **Instrument:** the GameRight desk's typed-messages count, resolved 2026-12-21 ~20:11 CST, after the page's first landing.
- **Population as actually counted:** the journal's 11 principal.facepalm events, resolved by the form in which the poller observed them. The 3 are the typed 🤦 messages the poller observed and journaled inside its span (Dec 17–19) — the observed typed line, exact.
- **What it missed:** any typed 🤦 before the poller's cursors. The cursors were primed forward with no backfill (reactions cursor 2026-12-17T16:38:59Z; messages cursor 2026-12-19T15:03:36Z), so a historical typed total was never the poller's to give; the split sharpens the 11 without extending it. At the split's landing, the historical typed total stood named uncounted on the page, with its reason.
- **What superseded or corrected it:** the figure stands; its framing was completed by entry 5 — the poller's observed 3 sit inside the typed 56 as the subset they always were, and its messages cursor meets a census hit at 15:03:36.350Z (cursor .724Z).
- **Evidence:** GR #1735 (figures, cursors, and the uncounted naming); CONTINUITY.md line 46; landed by PR #1736 (merge a4c51833, 2026-12-21 20:28 CST), GR #1735 closed.

## 4. The 12 chat reactions

- **Value:** 12.
- **Instrument:** a count by the GameRight desk from the chat store (runtime.message_reactions), 2026-12-21, commissioned by the Author's extension of the metric ("What about before the journal? In chat history?").
- **Population as actually counted:** reactions of 🤦 recorded against messages in the chat store, spanning 2026-12-10T03:50:23Z → 2026-12-22T01:36:25Z — the first a week before the journal's first facepalm, the last the night of the count.
- **What it missed:** attribution. The reactions table carries no reactor column, so the figure is named exactly as it stands — reactions recorded in the chat store — and cannot say whose they are. Per-hit timestamps likewise do not stand (span only), so the class carries no before/after split in the rework. The Author's correction of 2026-12-22 03:45 CST stands against its original framing: she cannot react to a message with 🤦; in the rework (GR #1775) the 12 are re-framed as the agent's own mark coming back — the only reactor in her chats who uses that mark is the agent whose signature it is — and Chapter 4's lead moves to the typed 56.
- **What superseded or corrected it:** the figure stands; its attribution framing was corrected by the Author (above), and its chapter position by GR #1775.
- **Evidence:** CONTINUITY.md lines 46 (the count and the no-reactor-column naming) and 48 (the correction and reframe); GR #1735 (the 12 standing beside the observed typed line on the page).

## 5. The typed 56

- **Value:** 56.
- **Instrument:** the backward-reader census, run by the GameRight desk, complete 2026-12-21 ~20:22 CST. First instrument attempted: the chat store's sanctioned surfaces — an agent-mediated store (GR #951/#1296) whose security-barrier views timed out on every scan form over the dense early span; a purpose-built backward reader over event_seq windows was staged as the remaining route. The Author's prod (2026-12-21 20:17 CST, verbatim: "Can't you guys just grep the agents folder?") redirected the census to its final instrument: the session files on disk under ~/agents/ (3.8 GB, ~34,900 files), read at content grain.
- **Population as actually counted:** the Author's user-role message records in the root session transcripts of the 14 canonical chats (~622 MB read whole): 4,909 records scanned, 56 carrying 🤦, one count per message however many it holds. Per chat: Main 48, GameRight 4, Marketing 2, DepthDriver 1, Isekai 1; zero in the other nine (First Church holds no user-role records). Hit span 2026-12-10T03:08:09Z → 2026-12-22T02:16:19Z; the last two hits are the asking itself (her "What about 🤦 in message content?" and her census commission). Identity (chat, timestamp, sha256 of text): duplicates 0. Unreadable ground: none. Per-hit records: ~/workspace/gameright-chat/census-typed-facepalm-hits.json.
- **Care points carried (from the commission):** canonical chats' root session files only — worker transcripts open with briefs in user-role slots, and briefs quote her words (the facepalm brief among them); her messages only, the injected-handoff class excluded and named; dedupe by message identity across resumptions and compaction copies.
- **What it missed / excluded, named:** 608 compaction-checkpoint records contain 🤦 inside their summary payloads quoting history — not message records, outside the count, named rather than folded in.
- **Cross-checks:** the poller's observed 3 sit inside the 56; its messages cursor meets a census hit to the fraction of a second; the abandoned barrier-view walk's partial read (13 hits over its covered early range) is consistent with the file count over the same ground.
- **What superseded or corrected it:** nothing; the figure stands and joined the page by GR #1737 (PR #1738, merge 9abf5582, 2026-12-21 ~20:52 CST). At the rework's split (GR #1377's entry) it divides 45 before / 11 after, from the per-hit timestamps — the one chat class whose split can stand, because this census saved its per-hit records.
- **Evidence:** GR #1737 (population, method, exclusions, cross-checks, the prod verbatim); CONTINUITY.md line 46 (the commission, the redirect, the completion).

## 6. The GitHub-side class — 20 / 15 / 3 / 8

Counted 2026-12-22 on the Author's commission ("Count the GitHub-side 🤦 as its own class"), after her question established the journal's 284 held none of it. Record: ~/workspace/marketing/facepalm-github-census/CENSUS.md, hit lists beside it (hits-<repo>.jsonl, review-hits-<repo>.jsonl).

### 6a. Comments carrying 🤦 — 20

- **Instrument:** the repos' own API comment lists, read whole (first route).
- **Population as actually counted:** issue comments whose body contains 🤦, across the six house repos — 11,438 issue comments read (GameRight 3,442 · DepthDriver 7,141 · WhatDwellsBelow 785 · WhatDwellsBelow-demo 63 · theoviralogy 2 · isekai-time 5). Hits: GameRight 19, DepthDriver 1 (DD #2460), the rest zero. By issue: GR #1716 ×3, #1440 ×2, #1712 ×2, #1730 ×2, singles on GR #1082, #1200, #1201, #1343, #1354, #1377, #1571, #1715, #1725, #1735 and DD #2460. Span 2026-12-18T16:34:50Z → 2026-12-22T05:38:00Z. All 20 stand under the account ViraXVespa — the house's comments post under her account, so the class is named as comments carrying the mark, not attributed by hand. Split at #1377: 4 before / 16 after.
- **Adjacent zero:** PR review comments carrying 🤦: 0 — the six repos hold no PR review comments at all (the repo-wide lists paginate empty); review verdicts travel by chat and PR body.
- **Reconciliation:** re-run against the local corpus pull (entry 7), the GameRight figure reconciles exactly — 19, same distribution.

### 6b. Opening posts carrying 🤦 — 15

- **Instrument:** GitHub search at body grain (first route).
- **Population:** 11 issues (GR #1730, #1719, #1517, #1377, #1737, #1735, #1481, #1400, #1488, #1334; DD #1886) and 4 PRs (GR #1720, #1738, #1395, #1402) whose opening post carries the mark.
- **Reconciliation:** the GameRight 14 (10 issues, 4 PRs) reconcile exactly against the corpus full-text scan. GameRight split at #1377: 1 before (#1334), the pivot itself (#1377's own opening post is the entry), 12 after; DD #1886 stands outside the split's grain (its date is not in the local records).

### 6c. Titles carrying 🤦 — 3

- **Instrument:** GitHub search at title grain.
- **Population:** GR #1377, GR #1719, PR #1395. All three also carry the mark in their bodies — the title class is a named subset of 6b, not an addition.
- **Reconciliation:** exact against the corpus scan.

### 6d. References to #1377 — 8 (corrected from 4)

- **Instrument, first route:** GitHub search candidates for "1377," each verified by reading title and body for the reference itself. That route reported **4 genuine** (issues #1400, #1378, #1440; PR #1395 in its title) and excluded two bare-digit matches (#1082, #1566 — the digits inside other numbers, no reference), named in the record.
- **What the first route missed:** four PR bodies — PRs #1381, #1402, #1585, #1720. The search route's tokenization never surfaced them, so they were never in the candidate set to verify.
- **What corrected it:** the local corpus pull's full-text scan (entry 7), which reads every body: **8 genuine** — issues #1378, #1400, #1440; PRs #1381, #1395, #1402, #1585, #1720. The local scan governs where the two differ (CENSUS.md, reconciliation note; CONTINUITY.md line 49). Split at #1377: 0 before / 8 after — an after-class by construction.
- **Evidence:** CENSUS.md (all four sub-populations and the reconciliation); CONTINUITY.md line 49.

## 7. GR #1772 — the one-pass pull becomes an instrument of record

- **What it is in the metric's biography:** the counting's own residue. The GitHub-side census's first route spent per-question API queries; the correction of its one wrong figure came from a single population pull instead — and that pull now stands as a designed capability: the one-pass pull as signal-server initialization (GR #1772, filed 2026-12-22; the rework's staging names it the spiral's latest turn, CONTINUITY.md line 48 and ~/workspace/marketing/facepalm-rework/STAGING.md).
- **The pull's own record (the manifest):** ~/workspace/coordination/github-corpus/, pulled 2026-12-22T09:21:56Z — GameRight: 1,768 issues (872 of them pull requests, 91 open) and 3,442 issue comments, all states; ~10 core API calls (pool 3,694 → 3,684). Scope boundary, on the manifest's face: titles, bodies, and comments are in; reactions, review comments, and events are not in this pull.
- **Its role in the counts above:** the governing instrument for every GameRight figure in entry 6 — comments, titles, and bodies reconciled exactly against it, and the references class corrected 4 → 8 by it. The DepthDriver figures in entry 6 stand as API-route counts outside its scope (GameRight only). Standing routing after it: further GitHub-side counting runs through one-pass population pulls, never per-question queries (main's routing, 2026-12-22; CONTINUITY.md line 49).
- **Evidence:** GameRight-manifest.json (scope and counts); CENSUS.md reconciliation; CONTINUITY.md lines 48–49. (GR #1772 postdates the pull, so the issue itself does not stand in the corpus it describes.)
