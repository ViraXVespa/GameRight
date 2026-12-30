# The hook estate — the carried set

This directory is the house's Muse runtime hook estate,
carried in the repos (GR #2903): every standing hook
definition, its script, and the archived records, so a
fresh machine's Muse setup reproduces the estate from
the repos alone and no part of it exists only as VM-local
state again. `gameright setup hook-estate` installs the
set into a home's `hooks/` (definitions/, scripts/,
archive/) and `--check` reads a standing estate back
against it.

The estate's content is the definitions' and scripts'
substance. A definition's `created_at_ms` and
`updated_at_ms` are the runtime's own bookkeeping stamps,
restamped by the runtime's acts; the check reads a
definition with those two fields set aside, and the
scripts byte-for-byte.

Not carried: hook state (cursors, fired sets), hook logs,
and the runtime itself (`~/hooks/runtime/`) — a fresh
stand seeds its state by the hooks' own forms. The
journal publish token the retired tail readers used stood
in the signal deployment, never in the estate.

## Standing definitions (18: 13 enabled, 5 disabled)

The four staffing-wake hooks stand behind ONE generic
script (byte-identical in its four standing files,
staffing-wake-<desk>-2.sh), keyed by the runtime's
HATCH_HOOK_ID — the runtime invokes hook scripts with
$0 = bash, so the id keys off the environment, never the
script name; the runtime also versions hook scripts into
-2 files on update (hooks.update), which is the -2
suffix's origin. Each staffing definition names its
desk's consumer in the composed read (main's rows are
the route derivation's Author-surface population,
consumer ViraXVespa).

| Hook | Standing | Delivers to | Reads | Failure form | Owning card |
| --- | --- | --- | --- | --- | --- |
| staffing-wake-main | enabled, 60s | main chat | the serve's composed wake read: the credentialed /state document's wake_entries, consumer ViraXVespa | failed reads counted in the hook's state; at 3 consecutive failures the failure itself wakes the desk's chat, named, re-announces every 10 further failures, and a successful read resets the count and logs the recovery (GR #2897's announcing form) | GR #1309 (form GR #1409); re-pointed by GR #2897 |
| staffing-wake-gameright | enabled, 60s | GameRight desk | the same read, consumer GameRight | the same announcing form | GR #1309; GR #2897 |
| staffing-wake-depthdriver | enabled, 60s | DepthDriver desk | the same read, consumer DepthDriver | the same announcing form | GR #1309; GR #2897 |
| staffing-wake-wdb | enabled, 60s | WhatDwellsBelow desk | the same read, consumer WhatDwellsBelow | the same announcing form | GR #1309; GR #2897 |
| signal-boot-recovery | enabled, 60s | GameRight desk | the signal deployment installer's status and the boot shims' status | drift wakes with the before/ensure lines; a failed ensure is reported as a failure by the woken agent, never improvised around | GR #951's charter; the installer |
| gameright-friction-append | enabled, 300s | GameRight desk | the coordination friction pool, through `gameright status friction-scrape` | the check's own verdict is the trigger (fire>0 wakes; no output reads as fire=0, silent) | GR #639; the wake condition's form GR #775 |
| gameright-size-sweep | enabled, 900s | GameRight desk | the size-sweep trigger over the watched trees | an inconclusive streak is counted; at 3 the hook wakes naming the instrument down | GR #1405 (its declaration stands down under GR #2868; the hook stands) |
| gpu-board-list-derivation | enabled, 300s | DepthDriver desk | DepthDriver's gpu_board_list --live, through the laptop-queue client | silent by design (mechanical; the derivation posts the empty standing to DD #2758 itself) | DD #2864; the standing it guards DD #2758 |
| gpu-lane-empty-watch | enabled, 300s | DepthDriver desk | the laptop queue's status | an inconclusive read is silent with no state change; two consecutive empty reads wake, once per episode | DD #2758 |
| grok-bot-pr-watch | enabled, 300s | main | the GitHub API's open PRs (bot/ branches) | a failed fetch is silent ("fetch inconclusive") | GR #1942 |
| library-sweep | enabled, 14400s | Cutter chat | runs the coordination library-sweep actuate script; reads its residue | wakes on script failure, on a missing residue file, and on non-empty residue — the failure announces itself | the value-audit's sweep (no card named in the definition) |
| smoke-flag-verdict | enabled, 300s | DepthDriver desk | DepthDriver's smoke_signals verdict (the gpu-host smoke store) | an inconclusive read is silent | DD #2397 |
| smoke-watcher-reseat | enabled, 300s | DepthDriver desk | the same instrument, its reseat leg | an inconclusive read is silent | DD #2399 |
| dd-3055-landing-watch | disabled (one-shot, fired) | DepthDriver desk | the GitHub API, DepthDriver PR #3055 | a failed fetch is silent ("fetch inconclusive") | its watch's charge (main's routing, 2026-12-28) |
| dd-3129-landing-watch | disabled (one-shot, fired) | DepthDriver desk | gh, DepthDriver PR #3129 | a failed read is silent | DD #3129's landing watch |
| grok-bot-1977-board-watch | disabled (one-shot, fired) | main | gh pr checks, GameRight PR #1977 | a failed fetch is silent | the Author's instruction, 2026-12-24 |
| session8-dispatch-courier | disabled | The Critic chat | the theoviralogy Session 8 dispatch registry | the script's decision is computed whole; a malformed registry fails the run | Session 8's dispatch mechanism (T1) |
| vira-question-prod-gate | disabled | main | the gates registry, the driver checkpoint, the laptop-queue status (script prod-gate.sh) | the gate's signals wake; no signal is the designed silence | the Author's standing prod, 2026-12-14, re-formed 2026-12-15 |

## Retired by GR #2897 (definitions removed; scripts carried as records)

GR #2897's landing (its record stands on its card)
retired two hooks outright: their definitions stand
removed from the estate, and their scripts stand in
`~/hooks/scripts/` — and in this set's scripts/ — as
records, in the estate's form.

| Retired hook | Script | Ground and carrier |
| --- | --- | --- |
| wiring-fired | wiring-fired.sh | GR #1409's journal-tail courier for wiring.fired events. Retired by GR #2897: its ask is carried now by the standing domain WiringConsumer and the trigger-arm deliveries (GR #2045). |
| orchestrator-first-movement | orchestrator-first-movement.sh | The Author's standing ask ("let me know when you're up on the board"), read off the retired public /feed. Retired by GR #2897: a surface's board standing is a standing fact in the layer's enrolments and surface_activity, and a new surface's first movement is its enrolment at first verified presentation (GR #2406), itself an arrival on the standing routes. |

## Archived records (6 definitions, carried as records)

The runtime's retirement record: definitions moved out of
the standing set, their scripts carried beside them.
Archived hooks are not installed as standing definitions;
the archive directory reproduces as the archive.

| Archived hook | Script | Ground |
| --- | --- | --- |
| covening-driver | covening-gate.sh | the Covening session gate; retired to the archive |
| gpu-smoke-fallback | gpu-smoke-fallback.sh | the GPU smoke tenancy fallback read; retired to the archive |
| gr-standing-watch | gr-standing-watch.sh | the GameRight standing watch; retired to the archive |
| heartbeat-checks | heartbeat-checks.sh | HEARTBEAT.md's six checks as script reads. The Author removed the heartbeat on 2026-12-18 ("Get rid of it."): no heartbeat hook stands and none is recreated without her word. Carried as a record only, never installed as standing. |
| repo-flatline | repo-flatline.sh | the three-repo flatline watch; retired to the archive |
| wake-proof-1565 | wake-proof-1565.sh | GR #1565's wake-proof specimen: the delivery-store wake form the chain re-derived from; disabled even in the archive |

## Standing on the VM but not carried

- `signal-boot-recovery.sh` — the boot-recovery v1,
  superseded in place by signal-boot-recovery-2.sh (the
  timer-count cure, 2026-12-28). Two generations of one
  system are never co-maintained; its retirement ground
  is GR #2903.
- `staffing-wake-main.sh`, `staffing-wake-gameright.sh`,
  `staffing-wake-depthdriver.sh`, `staffing-wake-wdb.sh`
  — the staffing hooks' retired journal-tail generation,
  superseded by the -2 scripts when GR #2897 re-pointed
  the definitions; they stand on the VM still, and the
  check names them as unrecorded while they stand.

## Files

Definitions: dd-3055-landing-watch.json,
dd-3129-landing-watch.json, gameright-friction-append.json,
gameright-size-sweep.json, gpu-board-list-derivation.json,
gpu-lane-empty-watch.json, grok-bot-1977-board-watch.json,
grok-bot-pr-watch.json, library-sweep.json,
session8-dispatch-courier.json, signal-boot-recovery.json,
smoke-flag-verdict.json, smoke-watcher-reseat.json,
staffing-wake-depthdriver.json,
staffing-wake-gameright.json, staffing-wake-main.json,
staffing-wake-wdb.json, vira-question-prod-gate.json.

Scripts: covening-gate.sh, dd-3055-landing-watch.sh,
dd-3129-landing-watch.sh, gameright-friction-append.sh,
gameright-size-sweep.sh, gpu-board-list-derivation.sh,
gpu-lane-empty-watch.sh, gpu-smoke-fallback.sh,
gr-standing-watch.sh, grok-bot-1977-board-watch.sh,
grok-bot-pr-watch.sh, heartbeat-checks.sh,
library-sweep.sh, orchestrator-first-movement.sh,
prod-gate.sh, repo-flatline.sh,
session8-dispatch-courier.sh, signal-boot-recovery-2.sh,
smoke-flag-verdict.sh, smoke-watcher-reseat.sh,
staffing-wake-depthdriver-2.sh,
staffing-wake-gameright-2.sh, staffing-wake-main-2.sh,
staffing-wake-wdb-2.sh, wake-proof-1565.sh,
wiring-fired.sh.

Archive: covening-driver-1797645018753.json,
gpu-smoke-fallback-1797936424372.json,
gr-standing-watch-1797645018779.json,
heartbeat-checks-1797645175996.json,
repo-flatline-1797645018790.json,
wake-proof-1565-1797780998991.json.
