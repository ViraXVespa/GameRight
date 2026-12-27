# Prove firing record — every standing test, classified by whether it has ever caught anything

The standing evidence the test-cut course (GR #2028) stages from, in the form
DepthDriver's firing record (DD #2661) proved. Built for GR #2025.

- **Anchor:** main at `f727be17cfda0cffacd849a247d61dc0760475d8` (Merge PR #2198), the
  head the population was enumerated at.
- **Window:** the CI workflow's whole standing run history — 2,702 runs,
  2026-12-10T21:35Z to 2026-12-27T12:10Z, of which 302 concluded failure; every failed
  run's `tests`-job log was read. No retention darkness stands in the window: the
  oldest run's log still reads.
- **Sources:** the board's own history (CI run logs via `gh`) for firings; the suites'
  own enumeration (the unittest loader, per suite) for the population; main's
  first-parent history at the anchor (904 commits since 2026-12-09) for follow-fixes.

## Limits, stated plainly

- The "GameRight checks" workflow's prove selftests (the root suite only) were not
  mined; the CI workflow's `tests` job is the firing source.
- Pull-request runs run only the suites their change touches, so a test silent in
  this record is *never fired in the record* — the record does not claim it never ran.
- The follow-fix window closes at the anchor: a firing whose cure landed after
  `f727be17c` is invisible to the rule and is adjudicated by hand where it stands
  (six cases, named below).
- 367 distinct test ids fired in the window but do not stand at the anchor (872
  firings) — tests removed or renamed during the window's churn, including 13
  `unittest.loader._FailedTest` suite-load error rows. They stand outside the
  classified population and are counted here, not classified.

## The classification rules (stated before application, on GR #2025's start record)

- **Population:** every test the suites' own loader enumerates at the anchor head.
- **Firing:** a FAIL or ERROR block naming the test in a CI `tests`-job log in the window.
- **Mass-failure run:** a run with ≥10 distinct failing tests; every firing inside one
  is environmental by construction (one shared break reddening the board).
- **(a) Fired, true catch:** a non-mass firing followed within 21 days on main by a
  commit touching product code the test covers (the `gameright.*` modules its file
  imports).
- **(b) Fired, environmental only:** every firing is a mass-run firing, carries
  environmental exception text (missing module/file, connection, timeout), or was
  followed only by test-file-only fixes (a test defect).
- **(c) Never fired:** no firing in the window.
- **Unreached:** the board's runner never starts the test (below) — not class (c).

## Reconciliation against the suites' own enumeration

The loader enumerates **7,567** test occurrences at the anchor (7,556 distinct
(suite, id) keys — 11 ids stand twice inside their suite). The anchor head's own
full-corpus CI run (52096724170, push at `f727be17c`) reports per-suite "Ran N"
counts summing to **7,291**, and nine of ten suites match the loader exactly. The
tenth, gameright-signal, diverges by 276, fully accounted: 21 signal test classes
raise `SkipTest` in `setUpClass` when `GAMERIGHT_TEST_POSTGRES_DSN` names no
reachable server (the board has none), so the board's runner never starts their
**276 methods**. A recording runner at the anchor's signal tree reproduced the
board's count exactly (ran 1,019 of 1,295 loaded; 21 class-level skips).

**7,567 enumerated − 276 unreached = 7,291 board-reached.** The 276 are classed
unreached, never as never-fired.

## The record

| Suite | Standing | (a) true catch | (b) environmental only | (c) never fired | Unreached |
|---|---:|---:|---:|---:|---:|
| root | 385 | 4 | 54 | 327 | 0 |
| gameright-core | 3292 | 9 | 1 | 3282 | 0 |
| gameright-doc | 619 | 1 | 8 | 610 | 0 |
| gameright-godot | 359 | 3 | 0 | 356 | 0 |
| gameright-godot-shot | 301 | 0 | 9 | 292 | 0 |
| gameright-img | 48 | 0 | 0 | 48 | 0 |
| gameright-look | 56 | 3 | 0 | 53 | 0 |
| gameright-media | 261 | 0 | 0 | 261 | 0 |
| gameright-prove | 940 | 4 | 10 | 926 | 0 |
| gameright-signal | 1295 | 3 | 0 | 1016 | 276 |
| **All** | **7556** | **27** | **82** | **7171** | **276** |

57 of the 302 failed runs were mass-failure runs (≥10 distinct failing tests).
109 standing tests fired in the window; 27 of them caught something real.

## Specimens — one of each class, traced to its evidence

- **(a)** `gameright-prove :: test_doorjoin.CheckDoorTests.test_every_check_joins_to_its_systems_doors`
  — fired in run 51677405244 (2026-12-24T22:20:57Z) with `AssertionError: 14 != 13`;
  main commit `cb9b683d5795d78380fd506dd45f23cd849bd25b` followed inside the window
  touching `packages/gameright-prove/src/gameright/prove/doorjoin.py`, the product
  file the test's module covers.
- **(b)** `gameright-doc :: test_roadmap_packet_parity.ParityTests.test_ahead_fixture_agrees`
  — fired exactly once, inside mass-failure run 50944230723 (2026-12-22T01:24:04Z),
  a run carrying ≥10 distinct failing tests off one shared break; never fired
  outside it and no product fix followed.
- **(c)** `gameright-img :: test_groundtruth.GroundTruthKeytest.test_keyer_against_constructed_truth`
  — stands in the anchor population; no FAIL/ERROR block names it in any of the 302
  failed runs' logs.

## Hand adjudications (named, per the rule that exceptions are named)

Six tests fired on the adopt-schema classification gap — standing registry commands
with no ACCESS rule, silently defaulting to write — and their cure (PR #2200: product
code in `gameright/core/mcp/access_2.py` and `gameright/core/readonly/classes_late.py`,
plus the showcase framing record) merged at 2026-12-27T11:20:45Z, *after* the anchor
that bounds the follow-fix window, so the rule could not see the fix. The defect was
real standing product state, not environment and not test defect; all six are classed
**(a)** on that ground, verified from PR #2200's file list:

- `gameright-core::test_cli_2.PartialInstallTests.test_core_only_menu_marks_unserved_groups`
- `gameright-core::test_federation_1.CoreOnlySurface.test_no_providers_means_cores_own_commands_only`
- `gameright-core::test_federation_1.CoreOnlySurface.test_provider_commands_merge_with_cores`
- `gameright-core::test_readonly_1.CompletenessTests.test_every_command_classified`
- `gameright-prove::test_mcp_parity.StandingCheckTests.test_the_check_passes_on_the_standing_registry`
- `gameright-prove::test_mcp_parity.StandingCheckTests.test_the_op_serves_through_the_mcp_root`

## Per-family table

A class-(c) test is reachable by elimination inside its family row: the appendix
names every fired and every unreached test, so a standing test in a family that
appears in neither list is class (c).

| Suite | Test file | Standing | (a) | (b) | (c) | Unreached |
|---|---|---:|---:|---:|---:|---:|
| gameright-core | test_agentroutes | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_changelog_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_changelog_11 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_changelog_12 | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_changelog_13 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_changelog_14 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_changelog_15 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_changelog_16 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_changelog_17 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_changelog_2 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_changelog_3 | 28 | 0 | 0 | 28 | 0 |
| gameright-core | test_changelog_6 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_changelog_8 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_changelog_9 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_changelog_gather_witnesses_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_changelog_gather_witnesses_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_changelog_gather_witnesses_3 | 5 | 1 | 0 | 4 | 0 |
| gameright-core | test_changelog_labelled_1 | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_changelog_labelled_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_changelog_landing_1 | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_changelog_landing_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_changelog_landing_3 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_changelog_modes_1 | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_changelog_modes_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_changelog_pooled_1 | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_changelog_slug_rename | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_changelog_weekly_1 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_changelog_weekly_2 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_changelog_weekly_3 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_changelog_weekly_4 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_changelog_weekly_5 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_cibaseline_1 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_cibaseline_2 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_ciclassify | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_cideviations_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_cideviations_2 | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_cideviations_3 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_ciform_1 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_ciform_2 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_ciform_3 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_ciform_4 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_ciprovision_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_ciprovision_2 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_ciprovision_3 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_ciprovision_5 | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_ciprovision_6 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_ciremainders | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_cisetup_1 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_cisetup_3 | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_cisetup_5 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_cisetup_6 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_cisetup_7 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_cisetup_8 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_cisetup_carry_1 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_cisetup_carry_2 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_cisetup_home | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_cisetup_install | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_cisetup_steps_1 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_cli_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_cli_2 | 10 | 1 | 0 | 9 | 0 |
| gameright-core | test_cli_3 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_commitrender_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_commitrender_2 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_commitrender_3 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_consolidate | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_contract | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_deps_1 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_deps_2 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_deps_3 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_deps_4 | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_doclayout | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_enginefact | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_federation_1 | 5 | 2 | 0 | 3 | 0 |
| gameright-core | test_federation_2 | 1 | 0 | 0 | 1 | 0 |
| gameright-core | test_flowcheck_1 | 30 | 0 | 0 | 30 | 0 |
| gameright-core | test_flowcheck_2 | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_flowcheck_3 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_flowprove_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_flowprove_2 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_flowreentry_1 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_flowreentry_3 | 1 | 0 | 0 | 1 | 0 |
| gameright-core | test_flowreview_1 | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_flowreview_2 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_flowreview_3 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_flowrun_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_flowrun_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_flowrun_3 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_flowsteps_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_flowsteps_2 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_flowsteps_3 | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_flowsteps_4 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_flowsteps_5 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_flowstops_1 | 20 | 0 | 0 | 20 | 0 |
| gameright-core | test_flowstops_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_flowstore_1 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_flowstore_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_found_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_found_2 | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_found_3 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_found_4 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_found_5 | 24 | 0 | 0 | 24 | 0 |
| gameright-core | test_found_7 | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_generate_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_generate_2 | 7 | 1 | 0 | 6 | 0 |
| gameright-core | test_generate_3 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_generateall_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_generateall_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_humanoperator_1 | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_humanoperator_2 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_judge_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_judge_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_judge_3 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_judge_parity | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_judge_records | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_mcp_1 | 22 | 0 | 0 | 22 | 0 |
| gameright-core | test_mcp_2 | 17 | 1 | 0 | 16 | 0 |
| gameright-core | test_mcpclient | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_mcpfresh | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_mcpfresh_attach | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_mcpproviders | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_mcpproxy | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_mcpverify | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_mergeregen_1 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_mergeregen_3 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_mergerender | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_outputstore_1 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_outputstore_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_packmembers_1 | 24 | 0 | 0 | 24 | 0 |
| gameright-core | test_packmembers_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_platformfact_1 | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_platformfact_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_posture_1 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_posture_2 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_progressive | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_reachability | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_readonly_1 | 12 | 2 | 1 | 9 | 0 |
| gameright-core | test_readonly_2 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_retireact | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_routedrift_1 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_routedrift_3 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_routesread | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_rulings_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_rulings_2 | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_scenarioprofile_1 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_scenarioprofile_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_scenarioprofile_3 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_scenarioprofile_4 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_scenarioprofile_5 | 1 | 0 | 0 | 1 | 0 |
| gameright-core | test_session | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_setupinstall | 13 | 1 | 0 | 12 | 0 |
| gameright-core | test_setuproof_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_setuproof_2 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_setuproof_3 | 1 | 0 | 0 | 1 | 0 |
| gameright-core | test_skillpacks_1 | 20 | 0 | 0 | 20 | 0 |
| gameright-core | test_skillpacks_2 | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_skillpacks_3 | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_skillplace_1 | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_skillplace_2 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_skillregistry | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_skillregistry_live | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_skills_1 | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_skills_2 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_skills_3 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_skills_4 | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_skills_5 | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_skills_guard | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_skills_routes | 23 | 0 | 0 | 23 | 0 |
| gameright-core | test_skillsettings_1 | 21 | 0 | 0 | 21 | 0 |
| gameright-core | test_skillsettings_2 | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_skillsettings_3 | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_skillsettings_4 | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_sliceadjust | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_sliceexpand | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_slicehandoff_commit | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_sliceindex | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_sliceopen | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_sliceplan | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_starter_1 | 27 | 0 | 0 | 27 | 0 |
| gameright-core | test_starter_5 | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_starter_6 | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_starter_8 | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_statusactive_claims | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_statusactive_standalone | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusbullets_gather | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusbullets_parse | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusclaim_act | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_statusclaimassign_retired | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusclaimassign_sweep | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_statusclaimjournal | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusclaimledger | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_statusclaimrelease | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusclaims_grammar | 20 | 0 | 0 | 20 | 0 |
| gameright-core | test_statusclaims_ledger | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_statusclaims_modes | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statusclaims_section | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statusclaims_standalone | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusclaimssweep_events | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusclaimssweep_handlers | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statusclaimssweep_labels | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statusclaimssweep_naming | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusclosure_sweep | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_statusdecisions_cards | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_statusdecisions_handlers | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusdecisions_lag | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_statusdecisions_open | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_statusdecisions_register | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusdispatch_check | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusdispatch_parse | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_statusdispatch_render | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statusdoors | 22 | 0 | 0 | 22 | 0 |
| gameright-core | test_statusfigures_extract | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_statusfigures_run | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statusflow_generate | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_statusflow_populate | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusfriction | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_statusfrictionact | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusfrictionfire | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_statusgatecheck_handlers | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_statusgatecheck_verdicts | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_statusgates_handlers | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusgates_registry | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_statusgauges_badge | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_statusgauges_packet | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusgauges_standalone | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusissuesort_events | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusissuesort_handlers | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_statusissuesort_router | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusissuesort_witness | 14 | 0 | 0 | 14 | 0 |
| gameright-core | test_statuslanding_coverage | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statuslanding_handlers | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statuslanding_issues | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statuslanding_parse | 23 | 0 | 0 | 23 | 0 |
| gameright-core | test_statuslanding_runs | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusmechanism_compute | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusmechanism_grammar | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusmechanism_packet | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_statusmechanism_standalone | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusorient_anchored | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statusorient_bundle | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statuspacket_checkout | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statuspacket_config | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statuspacket_db | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statuspacket_derivation | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statuspacket_doors | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statuspacket_example | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_statuspacket_github | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statuspacket_itemstates | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statuspacket_roadmap | 21 | 0 | 0 | 21 | 0 |
| gameright-core | test_statuspacket_shape | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statuspacket_stamps | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusprreceipt | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_statusprscan | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statusprsweep_block | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statusprsweep_cure | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_statusprsweep_handlers | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusprverify_derived | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusprverify_dual | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_statusprverify_handlers | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusprverify_loss | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusprverify_merge | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_statusprverify_serve | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statusprverify_table_rows | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusreceipts_runs | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_statusreceipts_verdicts | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_statusreceiptsdraft | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_statusrecord | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusreport_clocks | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statusreport_refusals | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_statusreport_render | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statusrows_records | 26 | 0 | 0 | 26 | 0 |
| gameright-core | test_statusrows_runs | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusscripture_handlers | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_statusscripture_records | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statusseat | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_statussignal_handlers | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_statussignal_resolution | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_statussource_local | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statussource_registries | 15 | 0 | 0 | 15 | 0 |
| gameright-core | test_statussource_runs | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_statustool | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_statusverify_handlers | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_statusverify_judge | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_suiterun | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_suiterun_modules | 3 | 0 | 0 | 3 | 0 |
| gameright-core | test_suiteshard | 16 | 0 | 0 | 16 | 0 |
| gameright-core | test_sweep | 24 | 0 | 0 | 24 | 0 |
| gameright-core | test_sweepapi | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_sweepcheck_1 | 24 | 0 | 0 | 24 | 0 |
| gameright-core | test_sweepcheck_2 | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_sweepcred | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_sweepretire_1 | 19 | 0 | 0 | 19 | 0 |
| gameright-core | test_sweepretire_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_sweepretireact | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_watch_generated | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_watch_mergeable | 18 | 0 | 0 | 18 | 0 |
| gameright-core | test_watch_verdicts | 17 | 0 | 0 | 17 | 0 |
| gameright-core | test_watch_waiting | 13 | 0 | 0 | 13 | 0 |
| gameright-core | test_watchact_codemap | 8 | 0 | 0 | 8 | 0 |
| gameright-core | test_watchact_defaults | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_watchact_flags | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_watchact_generated | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_watchact_ledger | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_watchact_ledgeract | 2 | 0 | 0 | 2 | 0 |
| gameright-core | test_watchact_routine | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_watchact_rows | 7 | 0 | 0 | 7 | 0 |
| gameright-core | test_watchact_shot | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_watchact_waiting | 5 | 0 | 0 | 5 | 0 |
| gameright-core | test_watchact_workflows | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_watchcourse_course | 4 | 0 | 0 | 4 | 0 |
| gameright-core | test_watchcourse_speciation | 12 | 0 | 0 | 12 | 0 |
| gameright-core | test_watchlabel | 10 | 0 | 0 | 10 | 0 |
| gameright-core | test_watchqueue_door | 6 | 0 | 0 | 6 | 0 |
| gameright-core | test_watchqueue_standing | 11 | 0 | 0 | 11 | 0 |
| gameright-core | test_watchserve_cli | 9 | 0 | 0 | 9 | 0 |
| gameright-core | test_watchserve_http | 1 | 0 | 0 | 1 | 0 |
| gameright-core | test_wheelsmoke | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_codemap_check | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_codemap_check_trees | 11 | 0 | 0 | 11 | 0 |
| gameright-doc | test_codemap_cli | 10 | 0 | 0 | 10 | 0 |
| gameright-doc | test_codemap_coverage | 13 | 0 | 0 | 13 | 0 |
| gameright-doc | test_codemap_format | 28 | 0 | 0 | 28 | 0 |
| gameright-doc | test_codemap_patch | 14 | 0 | 0 | 14 | 0 |
| gameright-doc | test_codemap_sweep | 16 | 0 | 0 | 16 | 0 |
| gameright-doc | test_codemapsync | 19 | 0 | 0 | 19 | 0 |
| gameright-doc | test_doc_cli | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_doc_patch_apply | 13 | 0 | 0 | 13 | 0 |
| gameright-doc | test_doc_patch_replace | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_doc_patch_write | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_doc_task | 30 | 0 | 0 | 30 | 0 |
| gameright-doc | test_doc_task_encoding | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_doc_tunable | 17 | 0 | 0 | 17 | 0 |
| gameright-doc | test_doc_tunable_discovered | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_docrestored | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_drift_links | 7 | 0 | 0 | 7 | 0 |
| gameright-doc | test_drift_values | 16 | 0 | 0 | 16 | 0 |
| gameright-doc | test_prune_cli | 3 | 0 | 0 | 3 | 0 |
| gameright-doc | test_prune_runs | 9 | 0 | 0 | 9 | 0 |
| gameright-doc | test_roadmap_ahead | 6 | 0 | 0 | 6 | 0 |
| gameright-doc | test_roadmap_also_cites | 6 | 0 | 0 | 6 | 0 |
| gameright-doc | test_roadmap_also_cites_unit | 7 | 0 | 0 | 7 | 0 |
| gameright-doc | test_roadmap_board | 17 | 0 | 0 | 17 | 0 |
| gameright-doc | test_roadmap_derivation | 4 | 0 | 0 | 4 | 0 |
| gameright-doc | test_roadmap_derivation_surface | 9 | 0 | 0 | 9 | 0 |
| gameright-doc | test_roadmap_derived_state | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_roadmap_diagnose_derived | 2 | 0 | 0 | 2 | 0 |
| gameright-doc | test_roadmap_diagnose_surfaces | 8 | 0 | 0 | 8 | 0 |
| gameright-doc | test_roadmap_doors_external | 8 | 0 | 0 | 8 | 0 |
| gameright-doc | test_roadmap_doors_parse | 10 | 0 | 0 | 10 | 0 |
| gameright-doc | test_roadmap_doors_surface | 12 | 0 | 0 | 12 | 0 |
| gameright-doc | test_roadmap_drift | 17 | 0 | 0 | 17 | 0 |
| gameright-doc | test_roadmap_edits | 10 | 0 | 0 | 10 | 0 |
| gameright-doc | test_roadmap_judge | 4 | 0 | 1 | 3 | 0 |
| gameright-doc | test_roadmap_labels_surface | 10 | 0 | 0 | 10 | 0 |
| gameright-doc | test_roadmap_labels_unit | 10 | 0 | 0 | 10 | 0 |
| gameright-doc | test_roadmap_milestones_adoption | 8 | 0 | 0 | 8 | 0 |
| gameright-doc | test_roadmap_milestones_plan | 14 | 0 | 0 | 14 | 0 |
| gameright-doc | test_roadmap_pace | 14 | 0 | 0 | 14 | 0 |
| gameright-doc | test_roadmap_packet_parity | 8 | 0 | 7 | 1 | 0 |
| gameright-doc | test_roadmap_parser | 14 | 0 | 0 | 14 | 0 |
| gameright-doc | test_roadmap_pen | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_roadmap_pillar_drift | 5 | 0 | 0 | 5 | 0 |
| gameright-doc | test_roadmap_render | 9 | 0 | 0 | 9 | 0 |
| gameright-doc | test_roadmap_rows_grammar | 18 | 0 | 0 | 18 | 0 |
| gameright-doc | test_roadmap_rows_surface | 6 | 0 | 0 | 6 | 0 |
| gameright-doc | test_roadmap_snapshot | 4 | 0 | 0 | 4 | 0 |
| gameright-doc | test_roadmap_stretch | 4 | 0 | 0 | 4 | 0 |
| gameright-doc | test_roadmap_sync | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_roadmap_sync_cli | 9 | 0 | 0 | 9 | 0 |
| gameright-doc | test_roadmap_v3_edits | 11 | 0 | 0 | 11 | 0 |
| gameright-doc | test_roadmap_v3_parser | 15 | 0 | 0 | 15 | 0 |
| gameright-doc | test_roadmap_v3_render | 6 | 0 | 0 | 6 | 0 |
| gameright-doc | test_scaffold_design | 12 | 0 | 0 | 12 | 0 |
| gameright-doc | test_scaffold_refusals | 16 | 1 | 0 | 15 | 0 |
| gameright-godot | test_checkers | 4 | 0 | 0 | 4 | 0 |
| gameright-godot | test_dupes | 15 | 0 | 0 | 15 | 0 |
| gameright-godot | test_enginefact_gates | 4 | 0 | 0 | 4 | 0 |
| gameright-godot | test_extract_bridge | 5 | 0 | 0 | 5 | 0 |
| gameright-godot | test_extract_gates | 15 | 0 | 0 | 15 | 0 |
| gameright-godot | test_extract_pass | 10 | 0 | 0 | 10 | 0 |
| gameright-godot | test_gates_bin | 3 | 0 | 0 | 3 | 0 |
| gameright-godot | test_gates_degradation | 6 | 0 | 0 | 6 | 0 |
| gameright-godot | test_gates_real | 13 | 0 | 0 | 13 | 0 |
| gameright-godot | test_gates_relative_root | 7 | 0 | 0 | 7 | 0 |
| gameright-godot | test_gates_smoke | 7 | 0 | 0 | 7 | 0 |
| gameright-godot | test_gates_warnparse | 4 | 0 | 0 | 4 | 0 |
| gameright-godot | test_gates_warnscan_baseline | 10 | 0 | 0 | 10 | 0 |
| gameright-godot | test_gates_warnscan_dead | 2 | 0 | 0 | 2 | 0 |
| gameright-godot | test_gates_warnscan_repeat | 10 | 0 | 0 | 10 | 0 |
| gameright-godot | test_gates_warnscan_selection | 9 | 0 | 0 | 9 | 0 |
| gameright-godot | test_hostify | 5 | 0 | 0 | 5 | 0 |
| gameright-godot | test_lint_blanks | 12 | 0 | 0 | 12 | 0 |
| gameright-godot | test_lint_move | 13 | 0 | 0 | 13 | 0 |
| gameright-godot | test_lint_requal | 12 | 0 | 0 | 12 | 0 |
| gameright-godot | test_lint_split | 10 | 0 | 0 | 10 | 0 |
| gameright-godot | test_look | 5 | 0 | 0 | 5 | 0 |
| gameright-godot | test_pageshash | 5 | 0 | 0 | 5 | 0 |
| gameright-godot | test_prove_baseline | 9 | 0 | 0 | 9 | 0 |
| gameright-godot | test_prove_change_base | 7 | 0 | 0 | 7 | 0 |
| gameright-godot | test_prove_declared_roots | 8 | 0 | 0 | 8 | 0 |
| gameright-godot | test_prove_gdtoolkit | 13 | 0 | 0 | 13 | 0 |
| gameright-godot | test_prove_negative | 7 | 0 | 0 | 7 | 0 |
| gameright-godot | test_prove_script_cap | 12 | 0 | 0 | 12 | 0 |
| gameright-godot | test_pysplit | 8 | 0 | 0 | 8 | 0 |
| gameright-godot | test_release | 3 | 0 | 0 | 3 | 0 |
| gameright-godot | test_ship_atomicity | 3 | 0 | 0 | 3 | 0 |
| gameright-godot | test_ship_check | 12 | 0 | 0 | 12 | 0 |
| gameright-godot | test_ship_content | 13 | 0 | 0 | 13 | 0 |
| gameright-godot | test_ship_engine | 13 | 3 | 0 | 10 | 0 |
| gameright-godot | test_ship_export | 12 | 0 | 0 | 12 | 0 |
| gameright-godot | test_ship_itch | 9 | 0 | 0 | 9 | 0 |
| gameright-godot | test_ship_mips | 6 | 0 | 0 | 6 | 0 |
| gameright-godot | test_ship_notes | 6 | 0 | 0 | 6 | 0 |
| gameright-godot | test_ship_postexport | 7 | 0 | 0 | 7 | 0 |
| gameright-godot | test_standalone | 2 | 0 | 0 | 2 | 0 |
| gameright-godot | test_unused | 17 | 0 | 0 | 17 | 0 |
| gameright-godot | test_unused_chunk | 6 | 0 | 0 | 6 | 0 |
| gameright-godot-shot | test_bake | 3 | 0 | 0 | 3 | 0 |
| gameright-godot-shot | test_campaign_freeze | 4 | 0 | 4 | 0 | 0 |
| gameright-godot-shot | test_campaign_runs | 6 | 0 | 0 | 6 | 0 |
| gameright-godot-shot | test_caserun | 11 | 0 | 0 | 11 | 0 |
| gameright-godot-shot | test_curve | 3 | 0 | 0 | 3 | 0 |
| gameright-godot-shot | test_enginefact_shot | 5 | 0 | 0 | 5 | 0 |
| gameright-godot-shot | test_movie_fixture | 1 | 0 | 0 | 1 | 0 |
| gameright-godot-shot | test_protocolgen | 12 | 0 | 0 | 12 | 0 |
| gameright-godot-shot | test_shot2_capture | 9 | 0 | 0 | 9 | 0 |
| gameright-godot-shot | test_shot2_cli | 5 | 0 | 0 | 5 | 0 |
| gameright-godot-shot | test_shot2_cli_flows | 4 | 0 | 0 | 4 | 0 |
| gameright-godot-shot | test_shot2_cli_fullmap | 7 | 0 | 0 | 7 | 0 |
| gameright-godot-shot | test_shot2_cli_movie | 8 | 0 | 0 | 8 | 0 |
| gameright-godot-shot | test_shot2_cli_refusals | 5 | 0 | 0 | 5 | 0 |
| gameright-godot-shot | test_shot2_cli_textsize | 6 | 0 | 0 | 6 | 0 |
| gameright-godot-shot | test_shot2_cli_textsize_rows | 13 | 0 | 0 | 13 | 0 |
| gameright-godot-shot | test_shot2_flows_states | 17 | 0 | 0 | 17 | 0 |
| gameright-godot-shot | test_shot2_fullmap | 10 | 0 | 0 | 10 | 0 |
| gameright-godot-shot | test_shot2_gaps | 4 | 0 | 0 | 4 | 0 |
| gameright-godot-shot | test_shot2_gaps_malformed | 8 | 0 | 0 | 8 | 0 |
| gameright-godot-shot | test_shot2_movie | 12 | 0 | 0 | 12 | 0 |
| gameright-godot-shot | test_shot2_movie_cut | 3 | 0 | 0 | 3 | 0 |
| gameright-godot-shot | test_shot2_movie_lenient | 5 | 0 | 0 | 5 | 0 |
| gameright-godot-shot | test_shot2_ocr | 10 | 0 | 0 | 10 | 0 |
| gameright-godot-shot | test_shot2_review | 7 | 0 | 0 | 7 | 0 |
| gameright-godot-shot | test_shot2_scenes | 6 | 0 | 0 | 6 | 0 |
| gameright-godot-shot | test_shot2_show | 10 | 0 | 0 | 10 | 0 |
| gameright-godot-shot | test_shot2_textsize | 13 | 0 | 0 | 13 | 0 |
| gameright-godot-shot | test_shot2_zoom | 16 | 0 | 0 | 16 | 0 |
| gameright-godot-shot | test_shot3 | 8 | 0 | 0 | 8 | 0 |
| gameright-godot-shot | test_shot_bake | 8 | 0 | 0 | 8 | 0 |
| gameright-godot-shot | test_shot_capture | 13 | 0 | 0 | 13 | 0 |
| gameright-godot-shot | test_shot_crop | 8 | 0 | 0 | 8 | 0 |
| gameright-godot-shot | test_shot_diff | 13 | 0 | 0 | 13 | 0 |
| gameright-godot-shot | test_shot_gaps | 10 | 0 | 0 | 10 | 0 |
| gameright-godot-shot | test_shot_inspect | 4 | 0 | 0 | 4 | 0 |
| gameright-godot-shot | test_shot_png | 5 | 0 | 0 | 5 | 0 |
| gameright-godot-shot | test_timeline_cli | 6 | 0 | 5 | 1 | 0 |
| gameright-godot-shot | test_timeline_stage | 3 | 0 | 0 | 3 | 0 |
| gameright-img | test_groundtruth | 1 | 0 | 0 | 1 | 0 |
| gameright-img | test_img_deps | 8 | 0 | 0 | 8 | 0 |
| gameright-img | test_img_golden | 12 | 0 | 0 | 12 | 0 |
| gameright-img | test_img_output | 11 | 0 | 0 | 11 | 0 |
| gameright-img | test_img_unreadable | 5 | 0 | 0 | 5 | 0 |
| gameright-img | test_keytest | 1 | 0 | 0 | 1 | 0 |
| gameright-img | test_keytest_cmd | 5 | 0 | 0 | 5 | 0 |
| gameright-img | test_overlay | 3 | 0 | 0 | 3 | 0 |
| gameright-img | test_selftest | 1 | 0 | 0 | 1 | 0 |
| gameright-img | test_standalone | 1 | 0 | 0 | 1 | 0 |
| gameright-look | test_context | 10 | 3 | 0 | 7 | 0 |
| gameright-look | test_context_root | 4 | 0 | 0 | 4 | 0 |
| gameright-look | test_flowgather | 5 | 0 | 0 | 5 | 0 |
| gameright-look | test_look_cli | 2 | 0 | 0 | 2 | 0 |
| gameright-look | test_look_func_route | 12 | 0 | 0 | 12 | 0 |
| gameright-look | test_look_stat_changed | 6 | 0 | 0 | 6 | 0 |
| gameright-look | test_look_xref | 6 | 0 | 0 | 6 | 0 |
| gameright-look | test_look_xref_roots | 8 | 0 | 0 | 8 | 0 |
| gameright-look | test_output | 3 | 0 | 0 | 3 | 0 |
| gameright-media | test_animatic | 9 | 0 | 0 | 9 | 0 |
| gameright-media | test_animatic_span | 8 | 0 | 0 | 8 | 0 |
| gameright-media | test_book | 4 | 0 | 0 | 4 | 0 |
| gameright-media | test_capturereview | 11 | 0 | 0 | 11 | 0 |
| gameright-media | test_composite | 7 | 0 | 0 | 7 | 0 |
| gameright-media | test_media_audio | 8 | 0 | 0 | 8 | 0 |
| gameright-media | test_media_audiocheck_math | 2 | 0 | 0 | 2 | 0 |
| gameright-media | test_media_clip | 13 | 0 | 0 | 13 | 0 |
| gameright-media | test_media_clip_output | 11 | 0 | 0 | 11 | 0 |
| gameright-media | test_media_clip_refusals | 14 | 0 | 0 | 14 | 0 |
| gameright-media | test_media_compose | 7 | 0 | 0 | 7 | 0 |
| gameright-media | test_media_compose_montage | 7 | 0 | 0 | 7 | 0 |
| gameright-media | test_media_compose_pure | 17 | 0 | 0 | 17 | 0 |
| gameright-media | test_media_compose_sidecar | 6 | 0 | 0 | 6 | 0 |
| gameright-media | test_media_compose_spec_fields | 10 | 0 | 0 | 10 | 0 |
| gameright-media | test_media_compose_spec_montage | 21 | 0 | 0 | 21 | 0 |
| gameright-media | test_media_compose_spec_refusals | 22 | 0 | 0 | 22 | 0 |
| gameright-media | test_media_frames | 5 | 0 | 0 | 5 | 0 |
| gameright-media | test_media_freezescan | 4 | 0 | 0 | 4 | 0 |
| gameright-media | test_media_movies | 15 | 0 | 0 | 15 | 0 |
| gameright-media | test_media_promo | 11 | 0 | 0 | 11 | 0 |
| gameright-media | test_media_registry | 6 | 0 | 0 | 6 | 0 |
| gameright-media | test_media_seq | 9 | 0 | 0 | 9 | 0 |
| gameright-media | test_media_seqframes | 2 | 0 | 0 | 2 | 0 |
| gameright-media | test_media_sfx | 9 | 0 | 0 | 9 | 0 |
| gameright-media | test_media_sfx_refusals | 15 | 0 | 0 | 15 | 0 |
| gameright-media | test_media_sfx_synth | 5 | 0 | 0 | 5 | 0 |
| gameright-media | test_panelbook | 3 | 0 | 0 | 3 | 0 |
| gameright-prove | test_affected | 17 | 0 | 0 | 17 | 0 |
| gameright-prove | test_affected_ci | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_affected_doors | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_affected_removed | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_affected_removed_specimen | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_affected_run_RunShapeTests | 8 | 0 | 0 | 8 | 0 |
| gameright-prove | test_affected_run_ScopeTests | 3 | 0 | 0 | 3 | 0 |
| gameright-prove | test_affected_run_ShardTests | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_affected_verdict | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_baseline_ledger_AdjudicationTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_baseline_ledger_AssemblyTests | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_baseline_ledger_CliBoundaryTests | 6 | 0 | 0 | 6 | 0 |
| gameright-prove | test_baselinerecords_ClaimsTests | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_baselinerecords_CureForksTests | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_baselinerecords_FoldTests | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_baselinerecords_GitSpecimenTests | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_baselinerecords_MergeCycleTests | 1 | 0 | 0 | 1 | 0 |
| gameright-prove | test_baselinerecords_SavePathTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_baselinereport_BandFlowTests | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_baselinereport_FileCapFlowTests | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_baselinereport_JudgeCurrencyReportTests | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_baselines_landing_growth | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_baselines_landing_landing | 3 | 0 | 0 | 3 | 0 |
| gameright-prove | test_baselines_landing_render | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_baselines_landing_renderform | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_botstatus_JobTableTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_botstatus_MeasureTests | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_botstatus_RoutingTests | 8 | 0 | 0 | 8 | 0 |
| gameright-prove | test_botstatus_TaskQueueTests | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_captioncorr | 12 | 0 | 0 | 12 | 0 |
| gameright-prove | test_casederive_ClassesOnVerdictsTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_casederive_DerivedSurfaceTests | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_caseexec_JudgeTests | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_caseexec_WindowsGrammarTests | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_caseledger | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_caserunner_SelectionTests | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_caserunner_UmbrellaTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_cases_CoverageTests | 14 | 0 | 0 | 14 | 0 |
| gameright-prove | test_cases_DeclarationTests | 23 | 0 | 0 | 23 | 0 |
| gameright-prove | test_cases_ListingTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_ciclassify | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_clusterreport_CheckTests | 12 | 0 | 0 | 12 | 0 |
| gameright-prove | test_clusterreport_EmitTests | 3 | 0 | 0 | 3 | 0 |
| gameright-prove | test_component_tier_DocsSizeChangeBaseTests | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_component_tier_DocsSizeComponentTests | 12 | 0 | 0 | 12 | 0 |
| gameright-prove | test_component_tier_FileCapComponentTests | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_component_tier_FileComponentsDeclarationTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_conddeps | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_conddeps_exercise | 4 | 0 | 0 | 4 | 0 |
| gameright-prove | test_diffsemantics_DiffDriftTests | 16 | 0 | 0 | 16 | 0 |
| gameright-prove | test_diffsemantics_DiffStaleTests | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_diffsemantics_DiffUmbrellaTests | 6 | 0 | 3 | 3 | 0 |
| gameright-prove | test_doc_dupes | 17 | 0 | 0 | 17 | 0 |
| gameright-prove | test_doorjoin | 9 | 1 | 0 | 8 | 0 |
| gameright-prove | test_facadegraph_FacadeUnitTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_facadegraph_ShapeReadTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_file_cap_bands | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_file_cap_baseline | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_file_cap_baselineform | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_file_cap_baselinesave | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_file_cap_caps | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_file_cap_changebase | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_file_cap_changeclaim | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_file_cap_dispatch | 8 | 0 | 0 | 8 | 0 |
| gameright-prove | test_file_cap_dupes | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_file_cap_movedbase | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_file_cap_movedclaim | 1 | 0 | 0 | 1 | 0 |
| gameright-prove | test_file_cap_ratchet | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_file_cap_ratchetraise | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_file_cap_types | 25 | 0 | 0 | 25 | 0 |
| gameright-prove | test_floorcheck | 18 | 0 | 0 | 18 | 0 |
| gameright-prove | test_loadaudit | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_mcp_parity | 16 | 2 | 0 | 14 | 0 |
| gameright-prove | test_message_scan_ConfigTests | 16 | 0 | 0 | 16 | 0 |
| gameright-prove | test_message_scan_ScanTests | 14 | 0 | 0 | 14 | 0 |
| gameright-prove | test_parser_equivalence_ConsumerAgreementTests | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_parser_equivalence_ScanWordingPinsTests | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_prove_address_JobSelectionTests | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_prove_address_UmbrellaStampTests | 8 | 0 | 1 | 7 | 0 |
| gameright-prove | test_prove_catalogs | 18 | 0 | 1 | 17 | 0 |
| gameright-prove | test_prove_derivation | 17 | 0 | 0 | 17 | 0 |
| gameright-prove | test_prove_diff | 12 | 0 | 0 | 12 | 0 |
| gameright-prove | test_prove_docssize | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_prove_docssizebaseline | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_prove_index | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_prove_landing | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_prove_landingderive | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_prove_loadgraphbucket | 14 | 0 | 0 | 14 | 0 |
| gameright-prove | test_prove_loadgraphbuckets | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_prove_loadgraphfacade | 2 | 0 | 0 | 2 | 0 |
| gameright-prove | test_prove_loadgraphstatus | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_prove_loadgraphtruth | 8 | 0 | 0 | 8 | 0 |
| gameright-prove | test_prove_ruleset | 10 | 0 | 2 | 8 | 0 |
| gameright-prove | test_prove_rulesetbase | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_prove_rulesetgate | 5 | 0 | 2 | 3 | 0 |
| gameright-prove | test_prove_rulesetumbrella | 3 | 1 | 0 | 2 | 0 |
| gameright-prove | test_prove_selection_always | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_prove_selection_carried | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_prove_selection_coverage | 11 | 0 | 0 | 11 | 0 |
| gameright-prove | test_prove_selftests | 13 | 0 | 0 | 13 | 0 |
| gameright-prove | test_prove_selfteststimeout | 7 | 0 | 0 | 7 | 0 |
| gameright-prove | test_prove_vocabulary | 12 | 0 | 0 | 12 | 0 |
| gameright-prove | test_regate_ReGateTests | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_regate_SeparationFixture | 5 | 0 | 0 | 5 | 0 |
| gameright-prove | test_shotcases | 10 | 0 | 0 | 10 | 0 |
| gameright-prove | test_surfacegate | 9 | 0 | 0 | 9 | 0 |
| gameright-prove | test_triage | 18 | 0 | 0 | 18 | 0 |
| gameright-prove | test_triage_integration | 1 | 0 | 1 | 0 | 0 |
| gameright-prove | test_wordban | 17 | 0 | 0 | 17 | 0 |
| gameright-signal | test_agentfeed_1 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_agentfeed_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-signal | test_assigner_1 | 21 | 0 | 0 | 21 | 0 |
| gameright-signal | test_assigner_2 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_boardroute_held | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_boardstate_1 | 16 | 0 | 0 | 16 | 0 |
| gameright-signal | test_boardstate_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_boardstate_3 | 17 | 0 | 0 | 17 | 0 |
| gameright-signal | test_boardstate_5 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_boardstate_6 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_capture_slice | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_census | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_ciwake | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_claiming | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_cli_dispatch_1 | 3 | 1 | 0 | 2 | 0 |
| gameright-signal | test_conventions | 9 | 0 | 0 | 9 | 0 |
| gameright-signal | test_convert | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_deliveryread | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_dependents | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_direction | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_domainassign_1 | 23 | 0 | 0 | 0 | 23 |
| gameright-signal | test_domainchain_1 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_domainchain_2 | 17 | 0 | 0 | 0 | 17 |
| gameright-signal | test_domainconditions_1 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_domainconditions_3 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_domainconsume_1 | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_domainconsume_10 | 21 | 0 | 0 | 21 | 0 |
| gameright-signal | test_domainconsume_2 | 10 | 0 | 0 | 0 | 10 |
| gameright-signal | test_domainconsume_5 | 21 | 0 | 0 | 0 | 21 |
| gameright-signal | test_domainingress_1 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_domainingress_2 | 7 | 0 | 0 | 0 | 7 |
| gameright-signal | test_domaininit_1 | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_domaininit_2 | 9 | 0 | 0 | 9 | 0 |
| gameright-signal | test_domaininit_4 | 16 | 0 | 0 | 16 | 0 |
| gameright-signal | test_domaininit_7 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_domaininit_9 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_domainlaunch | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_domainmonitor | 5 | 0 | 0 | 0 | 5 |
| gameright-signal | test_domainorder_1 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_domainorder_2 | 11 | 0 | 0 | 0 | 11 |
| gameright-signal | test_domainpool | 2 | 0 | 0 | 0 | 2 |
| gameright-signal | test_domainpool_command | 1 | 0 | 0 | 0 | 1 |
| gameright-signal | test_domainpool_cycle | 4 | 0 | 0 | 0 | 4 |
| gameright-signal | test_domainread_1 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_domainread_2 | 27 | 0 | 0 | 0 | 27 |
| gameright-signal | test_domainrelay_1 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_domainrelay_2 | 14 | 0 | 0 | 0 | 14 |
| gameright-signal | test_domainruntime_1 | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_domainschema_1 | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_domainschema_2 | 16 | 0 | 0 | 0 | 16 |
| gameright-signal | test_domainserve_1 | 9 | 0 | 0 | 9 | 0 |
| gameright-signal | test_domainserve_2 | 14 | 0 | 0 | 0 | 14 |
| gameright-signal | test_domainserve_6 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_domainshadow_1 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_domainshadow_2 | 8 | 0 | 0 | 0 | 8 |
| gameright-signal | test_domainwake_1 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_domainwake_2 | 34 | 0 | 0 | 0 | 34 |
| gameright-signal | test_domainwrite_1 | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_domainwrite_2 | 50 | 0 | 0 | 0 | 50 |
| gameright-signal | test_emission_derive_1 | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_emission_derive_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_emit_command_1 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_emit_command_3 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_envelope | 30 | 0 | 0 | 30 | 0 |
| gameright-signal | test_feed_route_3 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_figcheck | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_flagemit_1 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_flagemit_2 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_flags_adapter | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_ghaccess | 18 | 0 | 0 | 18 | 0 |
| gameright-signal | test_githubadapter_live_1 | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_githubadapter_live_2 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_githubadapter_poll | 20 | 0 | 0 | 20 | 0 |
| gameright-signal | test_githubadapter_webhook_1 | 15 | 0 | 0 | 15 | 0 |
| gameright-signal | test_githubadapter_webhook_2 | 16 | 0 | 0 | 16 | 0 |
| gameright-signal | test_githubadapter_webhook_4 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_gpu_standing | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_gpuaccount_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-signal | test_grokdriver_1 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_grokdriver_2 | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_grokdriver_conformance_1 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_guided_setup | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_handover_drill | 1 | 0 | 0 | 1 | 0 |
| gameright-signal | test_heavy_adapter | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_ingressmodes | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_landing_partial | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_landing_pool | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_landingcheck | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_landingclose | 19 | 0 | 0 | 19 | 0 |
| gameright-signal | test_landingwake | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_lines_1 | 21 | 0 | 0 | 21 | 0 |
| gameright-signal | test_lines_2 | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_mergeregen_1 | 17 | 0 | 0 | 17 | 0 |
| gameright-signal | test_mergeregen_2 | 6 | 0 | 0 | 6 | 0 |
| gameright-signal | test_movement_suite_1 | 20 | 0 | 0 | 20 | 0 |
| gameright-signal | test_movement_suite_5 | 1 | 0 | 0 | 1 | 0 |
| gameright-signal | test_one_token | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_page_census | 2 | 2 | 0 | 0 | 0 |
| gameright-signal | test_privacy_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_prverdict_1 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_prverdict_2 | 1 | 0 | 0 | 1 | 0 |
| gameright-signal | test_queue_adapter_1 | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_queue_adapter_3 | 12 | 0 | 0 | 12 | 0 |
| gameright-signal | test_queue_adapter_4 | 9 | 0 | 0 | 9 | 0 |
| gameright-signal | test_queue_adapter_5 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_queue_adapter_6 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_reconciler | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_resourcemonitor | 3 | 0 | 0 | 3 | 0 |
| gameright-signal | test_resourcequeue | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_roadmapcheck | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_router_store | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_setup_publish_2 | 1 | 0 | 0 | 0 | 1 |
| gameright-signal | test_setup_publish_3 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_staffing_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_staffing_2 | 13 | 0 | 0 | 13 | 0 |
| gameright-signal | test_staffing_store_board | 1 | 0 | 0 | 0 | 1 |
| gameright-signal | test_staffingwake | 14 | 0 | 0 | 14 | 0 |
| gameright-signal | test_standing_1 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_standing_2 | 5 | 0 | 0 | 5 | 0 |
| gameright-signal | test_standing_4 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_statefold_1 | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_statefold_2 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_statefold_3 | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_statefold_4 | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_statefold_5 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_statefold_6 | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_statefold_7 | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_surfaceadapter | 7 | 0 | 0 | 7 | 0 |
| gameright-signal | test_surfacemonitor_1 | 13 | 0 | 0 | 13 | 0 |
| gameright-signal | test_surfacemonitor_2 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_surfacerealizer | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_sustained | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_trigger_receipts_1 | 2 | 0 | 0 | 2 | 0 |
| gameright-signal | test_typedstore_1 | 7 | 0 | 0 | 0 | 7 |
| gameright-signal | test_typedstore_2 | 3 | 0 | 0 | 0 | 3 |
| gameright-signal | test_wake_script | 4 | 0 | 0 | 4 | 0 |
| gameright-signal | test_workerclose | 11 | 0 | 0 | 11 | 0 |
| gameright-signal | test_workerset_1 | 20 | 0 | 0 | 20 | 0 |
| gameright-signal | test_workerset_2 | 10 | 0 | 0 | 10 | 0 |
| gameright-signal | test_workerset_3 | 8 | 0 | 0 | 8 | 0 |
| gameright-signal | test_worktreepool | 7 | 0 | 0 | 7 | 0 |
| root | test_benchmark_campaign_rows | 6 | 0 | 0 | 6 | 0 |
| root | test_benchmark_campaign_states | 8 | 0 | 0 | 8 | 0 |
| root | test_benchmark_check_env_topology | 15 | 0 | 0 | 15 | 0 |
| root | test_benchmark_flow_record | 11 | 0 | 0 | 11 | 0 |
| root | test_benchmark_isolation_preflight | 2 | 0 | 0 | 2 | 0 |
| root | test_benchmark_isolation_verdicts | 4 | 0 | 0 | 4 | 0 |
| root | test_benchmark_pack_fixture | 9 | 1 | 0 | 8 | 0 |
| root | test_benchmark_pack_fixtures_assembly | 3 | 0 | 0 | 3 | 0 |
| root | test_benchmark_pack_fixtures_full_flow | 9 | 0 | 0 | 9 | 0 |
| root | test_benchmark_pack_fixtures_prove | 5 | 0 | 0 | 5 | 0 |
| root | test_benchmark_pack_record_add | 11 | 0 | 0 | 11 | 0 |
| root | test_benchmark_pack_record_compare | 6 | 0 | 0 | 6 | 0 |
| root | test_benchmark_prove_record | 12 | 0 | 0 | 12 | 0 |
| root | test_benchmark_record_arms | 11 | 0 | 0 | 11 | 0 |
| root | test_benchmark_record_boot | 7 | 0 | 0 | 7 | 0 |
| root | test_benchmark_record_check_env | 5 | 0 | 0 | 5 | 0 |
| root | test_benchmark_record_evidence | 11 | 0 | 0 | 11 | 0 |
| root | test_benchmark_record_godot | 9 | 0 | 0 | 9 | 0 |
| root | test_benchmark_record_prepare | 8 | 0 | 0 | 8 | 0 |
| root | test_benchmark_record_versions | 3 | 0 | 0 | 3 | 0 |
| root | test_benchmark_token_usage | 6 | 0 | 0 | 6 | 0 |
| root | test_checks_named_states_release | 5 | 0 | 0 | 5 | 0 |
| root | test_checks_named_states_watch | 5 | 0 | 0 | 5 | 0 |
| root | test_command_coverage_map | 3 | 0 | 3 | 0 | 0 |
| root | test_coupling_tool | 8 | 0 | 0 | 8 | 0 |
| root | test_gameright_core_package | 1 | 0 | 0 | 1 | 0 |
| root | test_gameright_doc_package | 1 | 0 | 0 | 1 | 0 |
| root | test_gameright_godot_package | 6 | 3 | 0 | 3 | 0 |
| root | test_gameright_godot_shot_package | 2 | 0 | 1 | 1 | 0 |
| root | test_gameright_img_package | 1 | 0 | 1 | 0 | 0 |
| root | test_gameright_look_package | 1 | 0 | 0 | 1 | 0 |
| root | test_gameright_media_package | 1 | 0 | 0 | 1 | 0 |
| root | test_gameright_prove_package | 1 | 0 | 1 | 0 | 0 |
| root | test_gameright_signal_package | 1 | 0 | 1 | 0 | 0 |
| root | test_grok_pretool_hook | 5 | 0 | 0 | 5 | 0 |
| root | test_heavy_queue_needs | 6 | 0 | 0 | 6 | 0 |
| root | test_heavy_queue_orphans | 4 | 0 | 0 | 4 | 0 |
| root | test_heavy_queue_serial | 6 | 0 | 0 | 6 | 0 |
| root | test_landing_run_procedure | 5 | 0 | 0 | 5 | 0 |
| root | test_metapackage | 4 | 0 | 0 | 4 | 0 |
| root | test_pages_workflow | 1 | 0 | 0 | 1 | 0 |
| root | test_receipts_collect | 6 | 0 | 0 | 6 | 0 |
| root | test_showcase_cards | 5 | 0 | 5 | 0 | 0 |
| root | test_showcase_freshness | 5 | 0 | 4 | 1 | 0 |
| root | test_signal_capture_review | 8 | 0 | 0 | 8 | 0 |
| root | test_signal_update | 5 | 0 | 0 | 5 | 0 |
| root | test_signaling_demo_direction | 5 | 0 | 5 | 0 | 0 |
| root | test_signaling_demo_items | 7 | 0 | 7 | 0 | 0 |
| root | test_signaling_demo_monitors | 5 | 0 | 5 | 0 | 0 |
| root | test_signaling_demo_order | 4 | 0 | 4 | 0 | 0 |
| root | test_signaling_demo_scene | 6 | 0 | 6 | 0 | 0 |
| root | test_signaling_demo_shell | 3 | 0 | 2 | 1 | 0 |
| root | test_signaling_demo_supply | 5 | 0 | 5 | 0 | 0 |
| root | test_signaling_demo_triggers | 4 | 0 | 4 | 0 | 0 |
| root | test_signaling_fit_01 | 6 | 0 | 0 | 6 | 0 |
| root | test_signaling_fit_02 | 5 | 0 | 0 | 5 | 0 |
| root | test_signaling_fit_03 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_04 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_05 | 4 | 0 | 0 | 4 | 0 |
| root | test_signaling_fit_06 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_07 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_08 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_09 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_10 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_11 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_12 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_13 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_14 | 4 | 0 | 0 | 4 | 0 |
| root | test_signaling_fit_15 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_16 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_17 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_18 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_19 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_20 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_21 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_22 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_23 | 4 | 0 | 0 | 4 | 0 |
| root | test_signaling_fit_24 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_25 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_26 | 1 | 0 | 0 | 1 | 0 |
| root | test_signaling_fit_27 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_28 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_29 | 2 | 0 | 0 | 2 | 0 |
| root | test_signaling_fit_30 | 5 | 0 | 0 | 5 | 0 |
| root | test_signaling_fit_31 | 3 | 0 | 0 | 3 | 0 |
| root | test_signaling_fit_32 | 2 | 0 | 0 | 2 | 0 |
| root | test_try_it_prompt | 3 | 0 | 0 | 3 | 0 |
| root | test_watch_install | 7 | 0 | 0 | 7 | 0 |

## Appendix — every fired test, with its evidence

### Class (a) — fired, true catch

- `gameright-core::test_changelog_gather_witnesses_3.JurisdictionSplitTests.test_pooled_jurisdictions` — run 52073548805 (2026-12-27), exception `AssertionError: False is not true : []`; fix `3d21a252794a` touching `packages/gameright-core/src/gameright/core/changelog/__init__.py`.
- `gameright-core::test_cli_2.PartialInstallTests.test_core_only_menu_marks_unserved_groups` — hand-adjudicated (above): firings from run 52042626048; cure PR #2200, merged after the anchor.
- `gameright-core::test_federation_1.CoreOnlySurface.test_no_providers_means_cores_own_commands_only` — hand-adjudicated (above): firings from run 52042626048; cure PR #2200, merged after the anchor.
- `gameright-core::test_federation_1.CoreOnlySurface.test_provider_commands_merge_with_cores` — hand-adjudicated (above): firings from run 52042626048; cure PR #2200, merged after the anchor.
- `gameright-core::test_generate_2.NoCheckoutTests.test_repo_root_finds_the_checkout` — run 52057892086 (2026-12-27), exception `AssertionError: None != PosixPath('/home/runner/work/GameRight/GameRight')`; fix `4b9e9f0eb3e6` touching `packages/gameright-core/src/gameright/core/generate/__init__.py`.
- `gameright-core::test_mcp_2.ClassificationTests.test_every_command_is_classified` — run 51958017881 (2026-12-26), exception `+ []`; fix `083139e68c25` touching `packages/gameright-core/src/gameright/core/registry/__init__.py`.
- `gameright-core::test_readonly_1.CompletenessTests.test_every_command_classified` — hand-adjudicated (above): firings from run 52042626048; cure PR #2200, merged after the anchor.
- `gameright-core::test_readonly_1.GateSpecimenTests.test_reading_calls_run_as_called` — run 51958017881 (2026-12-26), exception `AssertionError: True is not false : lint pysplit reading specimen must read`; fix `083139e68c25` touching `packages/gameright-core/src/gameright/core/registry/__init__.py`.
- `gameright-core::test_setupinstall.RouteSurfaceTests.test_prescribed_name_installs_carry_upgrade` — run 49622958616 (2026-12-15), exception `-  'README.md: way. Clone this repo, `pip install gameright`, and run these']`; fix `3cb01533115d` touching `packages/gameright-core/src/gameright/core/setupinstall.py`.
- `gameright-doc::test_scaffold_refusals.StarterTreeTests.test_scaffold_into_a_starter_tree` — run 51750587821 (2026-12-25), exception `FileNotFoundError: [Errno 2] No such file or directory: '/opt/hostedtoolcache/Python/3.12.`; fix `777ac2c87da5` touching `packages/gameright-doc/src/gameright/doc/scaffold/__init__.py`.
- `gameright-godot::test_ship_engine.EngineCheckTests.test_bare_check_resolves_the_declared_pin` — run 51749222371 (2026-12-25), exception `AttributeError: module 'gameright.core.deps' has no attribute 'shutil'`; fix `e87aa072cae3` touching `packages/gameright-godot/src/gameright/godot/ship/__init__.py`.
- `gameright-godot::test_ship_engine.EngineCheckTests.test_bare_legacy_tree_resolves_4_7_2` — run 51749222371 (2026-12-25), exception `AttributeError: module 'gameright.core.deps' has no attribute 'shutil'`; fix `e87aa072cae3` touching `packages/gameright-godot/src/gameright/godot/ship/__init__.py`.
- `gameright-godot::test_ship_engine.EngineCheckTests.test_bare_wrong_only_pin_names_the_mismatch` — run 51749222371 (2026-12-25), exception `AttributeError: module 'gameright.core.deps' has no attribute 'shutil'`; fix `e87aa072cae3` touching `packages/gameright-godot/src/gameright/godot/ship/__init__.py`.
- `gameright-look::test_context.CliBudgetTests.test_oversized_packet_is_budgeted_and_overflow_is_kept` — run 50248050139 (2026-12-18), exception `AssertionError: 41 not less than or equal to 40`; fix `d709917226ce` touching `packages/gameright-core/src/gameright/core/__init__.py`.
- `gameright-look::test_context.PacketTests.test_empty_root_degrades_without_crashing` — run 51929470246 (2026-12-26), exception `AssertionError: 1 != 0`; fix `f85664325eb1` touching `packages/gameright-core/src/gameright/core/cli/__init__.py`, `packages/gameright-core/src/gameright/core/found/__init__.py`, `packages/gameright-core/src/gameright/core/registry/__init__.py`.
- `gameright-look::test_context.PacketTests.test_missing_root_degrades_without_crashing` — run 51929470246 (2026-12-26), exception `AssertionError: 1 != 0`; fix `f85664325eb1` touching `packages/gameright-core/src/gameright/core/cli/__init__.py`, `packages/gameright-core/src/gameright/core/found/__init__.py`, `packages/gameright-core/src/gameright/core/registry/__init__.py`.
- `gameright-prove::test_doorjoin.CheckDoorTests.test_every_check_joins_to_its_systems_doors` — run 51677405244 (2026-12-24), exception `AssertionError: 14 != 13`; fix `cb9b683d5795` touching `packages/gameright-prove/src/gameright/prove/doorjoin.py`.
- `gameright-prove::test_mcp_parity.StandingCheckTests.test_the_check_passes_on_the_standing_registry` — hand-adjudicated (above): firings from run 52092930421; cure PR #2200, merged after the anchor.
- `gameright-prove::test_mcp_parity.StandingCheckTests.test_the_op_serves_through_the_mcp_root` — hand-adjudicated (above): firings from run 52092930421; cure PR #2200, merged after the anchor.
- `gameright-prove::test_prove_rulesetumbrella.ProveRulesetTests.test_this_trees_own_ruleset_validates` — run 51792766777 (2026-12-25), exception `+ ['front', 'index', 'page', 'subpage']`; fix `f85664325eb1` touching `packages/gameright-core/src/gameright/core/starter/__init__.py`.
- `gameright-signal::test_cli_dispatch_1.CliDispatchTests.test_publish_with_a_leading_dash_token_via_cli` — run 51976664042 (2026-12-26), exception `AssertionError: signal serve did not come up on its port`; fix `2ce1bad59711` touching `packages/gameright-signal/src/gameright/signal/publish/__init__.py`.
- `gameright-signal::test_page_census.PageCensusTests.test_every_standing_component_is_drawn_and_labelled` — run 51752758870 (2026-12-25), exception `ValueError: substring not found`; fix `f7bdedabee7b` touching `packages/gameright-signal/src/gameright/signal/typedstore/__init__.py`.
- `gameright-signal::test_page_census.PageCensusTests.test_the_six_specimens_name_the_landed_chain` — run 51752758870 (2026-12-25), exception `ValueError: substring not found`; fix `f7bdedabee7b` touching `packages/gameright-signal/src/gameright/signal/typedstore/__init__.py`.
- `root::test_benchmark_pack_fixture.ConfigurationAssembly.test_landing_modified_assembles_through_the_product` — run 50418530328 (2026-12-19), exception `gameright.core.skills.SkillError: landing: member 'write-changelog-entry': the assembled t`; fix `d2f395cce3d4` touching `packages/gameright-core/src/gameright/core/statusprjudge/__init__.py`.
- `root::test_gameright_godot_package.KitLayout.test_kit_imports_without_the_toolset` — run 49427492437 (2026-12-15), exception `AssertionError: ['depgraph', 'dupes', 'unused']`; fix `cdf3a0f53d64` touching `packages/gameright-godot/src/gameright/godot/__init__.py`.
- `root::test_gameright_godot_package.KitRegistry.test_two_checkers` — run 49427492437 (2026-12-15), exception `+ ['dupes', 'unused']`; fix `cdf3a0f53d64` touching `packages/gameright-godot/src/gameright/godot/__init__.py`.
- `root::test_gameright_godot_package.StandaloneGodot.test_godot_toolset_runs_without_wdbtools` — run 49427492437 (2026-12-15), exception `AssertionError: ['doc changelog', 'doc mcp', 'doc routes', 'doc skills', 'flow about', 'fl`; fix `cdf3a0f53d64` touching `packages/gameright-godot/src/gameright/godot/__init__.py`.

### Class (b) — fired, environmental only

- `gameright-core::test_readonly_1.GateSpecimenTests.test_specimens_cover_the_governed_predicates` — 1 firing(s), reasons: test-defect; first run 52076218865 (2026-12-27).
- `gameright-doc::test_roadmap_judge.RoadmapJudgeTests.test_check_verdict_names_the_real_install` — 1 firing(s), reasons: mass; first run 49168060452 (2026-12-13).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_ahead_fixture_agrees` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_ahead_never_settles_a_stored_done` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_also_cites_source_derives_like_the_field_source` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_degradation_agrees` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_milestone_fixture_agrees` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_pillar_fixture_agrees_including_the_stretch_phase` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-doc::test_roadmap_packet_parity.ParityTests.test_strict_consumption_agrees` — 1 firing(s), reasons: mass; first run 50944230723 (2026-12-22).
- `gameright-godot-shot::test_campaign_freeze.CampaignFreezeTests.test_freeze_limits_fail_and_pass_with_measured_numbers` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_campaign_freeze.CampaignFreezeTests.test_freeze_total_limit_names_its_own_sentence` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_campaign_freeze.CampaignFreezeTests.test_malformed_freeze_limits_refuse_pre_write` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_campaign_freeze.CampaignFreezeTests.test_no_freeze_limits_means_no_scan` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_timeline_cli.TimelineCliTests.test_absent_and_bad_catalogs` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_timeline_cli.TimelineCliTests.test_count_mismatch_refuses_and_keeps_frames` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_timeline_cli.TimelineCliTests.test_frames_only_capture_passes_and_writes_manifest` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_timeline_cli.TimelineCliTests.test_refusals` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-godot-shot::test_timeline_cli.TimelineCliTests.test_verify_catches_a_nondeterministic_stage` — 2 firing(s), reasons: mass; first run 49264105504 (2026-12-14).
- `gameright-prove::test_diffsemantics_DiffUmbrellaTests.DiffUmbrellaTests.test_block_allow_keeps_the_release_marker_and_stands_drift` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_diffsemantics_DiffUmbrellaTests.DiffUmbrellaTests.test_ruleset_allow_stands_the_drift_down` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_diffsemantics_DiffUmbrellaTests.DiffUmbrellaTests.test_ruleset_can_disable_diff_drift` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_prove_address_UmbrellaStampTests.CheckAddressTests.test_each_check_stands_at_its_job_under_its_door` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_prove_catalogs.CatalogsTests.test_row_naming_no_command_notes_the_index` — 3 firing(s), reasons: mass, test-defect; first run 52056740118 (2026-12-27).
- `gameright-prove::test_prove_ruleset.ProveRulesetTests.test_ruleset_disables_a_check` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_prove_ruleset.ProveRulesetTests.test_ruleset_reclasses_a_failure` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_prove_rulesetgate.ProveRulesetTests.test_gate_off_umbrella_carries_the_failure_apart` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_prove_rulesetgate.ProveRulesetTests.test_gate_off_umbrella_green_when_nothing_standing_fails` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `gameright-prove::test_triage_integration.TriageIntegrationTests.test_both_planted_species_are_named` — 2 firing(s), reasons: mass; first run 52074073590 (2026-12-27).
- `root::test_command_coverage_map.CommandCoverageTests.test_every_command_is_named_in_the_combined_suites` — 10 firing(s), reasons: mass; first run 52092930421 (2026-12-27).
- `root::test_command_coverage_map.CommandCoverageTests.test_every_command_is_suite_referenced_or_carries_a_named_reason` — 4 firing(s), reasons: mass; first run 52092930421 (2026-12-27).
- `root::test_command_coverage_map.CommandCoverageTests.test_named_reasons_are_current` — 2 firing(s), reasons: mass; first run 52097726046 (2026-12-27).
- `root::test_gameright_godot_shot_package.StandaloneShot.test_shot_toolset_runs_without_wdbtools` — 43 firing(s), reasons: mass, test-defect; first run 49135355970 (2026-12-13).
- `root::test_gameright_img_package.StandaloneImg.test_img_toolset_runs_without_wdbtools` — 42 firing(s), reasons: mass, test-defect; first run 49445504106 (2026-12-15).
- `root::test_gameright_prove_package.StandaloneProve.test_prove_toolset_runs_without_wdbtools` — 50 firing(s), reasons: mass, test-defect; first run 49264105504 (2026-12-14).
- `root::test_gameright_signal_package.StandaloneSignal.test_signal_toolset_runs_without_wdbtools` — 57 firing(s), reasons: env-text, mass, test-defect; first run 50175653428 (2026-12-17).
- `root::test_showcase_cards.ShowcaseCompletenessTests.test_every_catalog_command_has_exactly_one_card` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_showcase_cards.ShowcaseCompletenessTests.test_generator_validation_catches_an_unframed_command` — 1 firing(s), reasons: mass; first run 52056740118 (2026-12-27).
- `root::test_showcase_cards.ShowcaseFreshInstallFramingTests.test_every_installed_command_is_framed` — 13 firing(s), reasons: mass; first run 52056740118 (2026-12-27).
- `root::test_showcase_cards.ShowcaseInstallLineTests.test_declared_packages_match_discovery` — 13 firing(s), reasons: mass; first run 52056740118 (2026-12-27).
- `root::test_showcase_cards.ShowcaseInstallLineTests.test_rendered_cards_carry_the_declared_package` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_showcase_freshness.ShowcaseFreshnessTests.test_generation_is_clean_and_deterministic` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_showcase_freshness.ShowcaseFreshnessTests.test_generation_settles_on_disk` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_showcase_freshness.ShowcaseHeaderTests.test_header_and_footer_carry_the_derived_version_and_count` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_showcase_freshness.ShowcaseStampTests.test_fresh_generation_pages_carry_the_stamp` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_direction.SignalingDemoDirectionTests.test_a_direction_travels_only_under_the_mode` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_direction.SignalingDemoDirectionTests.test_direction_events_fold_into_nothing` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_direction.SignalingDemoDirectionTests.test_direction_is_never_collected_into_a_list` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_direction.SignalingDemoDirectionTests.test_facepalm_events_fold_into_nothing` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_direction.SignalingDemoDirectionTests.test_the_triggers_view_stands_on_the_census` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_an_item_with_no_number_is_labelled_by_its_title` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_phase_reads_as_distance_and_per_phase_motion` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_popup_text_is_the_messages_own_content` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_the_derivation_never_names_understand` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_the_door_groupings_stand_on_the_page` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_the_grouping_composes_door_first_then_phase` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_items.SignalingDemoItemsTests.test_the_guip_phase_step_stands_on_the_page` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_monitors.SignalingDemoMonitorsTests.test_a_quiet_receipt_is_not_a_delivery_in_the_pages_fold` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_monitors.SignalingDemoMonitorsTests.test_page_reads_the_envelopes_epoch_timestamps` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_monitors.SignalingDemoMonitorsTests.test_the_flag_stop_stands_on_the_page_as_a_state` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_monitors.SignalingDemoMonitorsTests.test_the_monitors_stand_in_the_bar_and_the_panel` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_monitors.SignalingDemoMonitorsTests.test_the_orphan_finish_closes_what_it_names` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_order.SignalingDemoOrderTests.test_lines_travel_with_their_workers_not_into_a_feed` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_order.SignalingDemoOrderTests.test_the_controls_stand_in_the_bottom_strip` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_order.SignalingDemoOrderTests.test_the_legend_stands_behind_its_toggle` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_order.SignalingDemoOrderTests.test_the_page_order_is_the_rederived_order` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_desks_stand_by_existence` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_the_current_work_stands_in_the_scene_and_its_flyouts` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_the_flyout_anchors_under_the_fit` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_the_movement_figures_read_the_journal_only` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_the_stacking_law_arranges_the_whole_sequence` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_scene.SignalingDemoSceneTests.test_workers_carry_a_number_tag` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_shell.SignalingShellTests.test_demo_generation_is_deterministic` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_shell.SignalingShellTests.test_page_is_generated_and_no_feed_is` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_supply.SignalingDemoSupplyTests.test_no_livestream_control_stands_on_the_page` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_supply.SignalingDemoSupplyTests.test_tap_opens_a_flyout_at_the_node` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_supply.SignalingDemoSupplyTests.test_the_screen_text_joins_the_popup_supply` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_supply.SignalingDemoSupplyTests.test_the_supply_cures_stand_in_the_page` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_supply.SignalingDemoSupplyTests.test_workers_carry_their_pr_ci_indicator` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_triggers.SignalingDemoTriggersTests.test_the_prepared_life_binds_the_read_layer` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_triggers.SignalingDemoTriggersTests.test_the_prepared_members_stand_in_the_read_layer` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_triggers.SignalingDemoTriggersTests.test_the_triggers_stand_as_points_in_the_graph` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).
- `root::test_signaling_demo_triggers.SignalingDemoTriggersTests.test_the_triggers_view_states_are_three_visible_states` — 36 firing(s), reasons: mass; first run 52042626048 (2026-12-27).

### Unreached — the board's runner never starts these (276, all gameright-signal)

- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_a_take_against_a_live_hold_changes_zero_rows`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_an_unnamed_repository_stays_unclaimable`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_grouping_in_falls_together_on_a_member_leg`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_grouping_in_takes_the_grouping_whole`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_next_in_commits_nothing_itself`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_next_in_names_a_contended_head`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_next_in_names_its_legs`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_assign_next_in_names_the_cap_leg`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_bound_repos_and_doors_scope_the_relation`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_no_prepped_worktree_takes_no_issue`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_past_holders_are_the_history_twins_record`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_record_for_names_desks_by_their_repositories`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_refusals_name_themselves`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_seat_cap_is_the_assignments_tables_limit`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_staged_grouping_reads_readiness_off_the_record`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_staged_grouping_reads_the_draw_without_taking`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_act_seats_claims_takes_and_opens_the_job`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_gate_named_and_missing_gates_the_claim`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_queue_takes_stand_as_their_own_acts`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_record_is_idempotent_and_a_moved_cap_updates`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_record_refuses_a_repository_that_does_not_stand`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_the_record_stands_roots_entries_and_the_derivation`
- `gameright-signal::test_domainassign_1.DomainAssignPostgresTests.test_two_concurrent_seatings_yield_one_claim_and_one_job`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_blocked_successor_stands_on_member_standing`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_chain_leg_grades_actual_over_leg`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_grouping_member_successor_draws_loose_not_whole`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_held_successor_stands_on_the_contended_leg`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_loose_pick_grades_agreement_when_the_seating_takes_it`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_loose_pick_grades_chose_differently`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_loose_pick_grades_shadow_unfilled`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_loose_pick_grades_stale_face`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_successor_the_record_does_not_hold_stands_on_no_work`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_a_terminal_declaration_falls_back`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_an_action_declaration_falls_back`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_an_unprepared_successor_stands_on_head_unprepared`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_another_occasions_declaration_falls_back`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_no_declaration_falls_back_to_the_grouping_draw`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_the_declared_successor_draws_loose`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_the_narrowed_draw_refuses_a_finished_worker_by_name`
- `gameright-signal::test_domainchain_2.DomainChainPostgresTests.test_the_narrowed_draw_takes_the_named_card`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_a_dead_letter_is_named_not_skipped`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_a_failed_firing_stands_as_a_row`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_a_rerouted_movement_dedupes`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_a_wiring_condition_fires_once_per_standing`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_an_empty_recipient_refuses_by_name`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_claim_take_routes_to_the_holders_desk`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_issue_close_routes_the_prerequisite`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_pr_standings_route`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_silence_wakes_nothing`
- `gameright-signal::test_domainconsume_2.DomainConsumePostgresTests.test_the_reconciler_corrects_the_four_divergences`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_blocked_member_stands_named`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_discharge_wake_disposes_acted_when_seated`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_discharge_wake_disposes_no_act_with_its_standing`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_discharge_wake_stands_without_its_desks_occasion`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_finish_at_capacity_refills_the_seat`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_finish_no_relation_names_writes_no_row`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_grouping_seats_whole`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_grouping_with_a_claimed_member_is_not_the_draw`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_parked_seat_is_never_the_candidate`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_parked_workers_finish_triggers_no_refill`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_a_start_notice_moves_nothing`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_an_unready_grouping_stands_named_and_fills_nothing_past_it`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_at_cap_stands_named`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_no_grouping_stands_named`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_no_waiting_seat_stands_named`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_the_freed_seats_gate_rides_the_refill`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_the_grouping_lands_from_the_boards_own_events`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_the_head_unprepared_stands_named_and_nothing_fills_past_it`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_the_reserve_seat_refills_only_on_priority_work`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_the_same_finish_rewoken_dedupes`
- `gameright-signal::test_domainconsume_5.DomainRefillPostgresTests.test_triages_order_governs_the_draw`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_credential_never_reaches_the_stored_body`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_display_is_absent_while_the_livestream_stands_off`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_display_reads_the_stored_rows_while_running`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_figures_accounting_counts_the_landed_flag`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_receive_fires_a_key_notice_at_commit`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_receive_stores_the_processed_row`
- `gameright-signal::test_domainingress_2.IngressPostgresTests.test_redelivery_writes_no_second_row`
- `gameright-signal::test_domainmonitor.DomainMonitorPostgresTests.test_a_handoff_turns_the_member_finished`
- `gameright-signal::test_domainmonitor.DomainMonitorPostgresTests.test_an_unknown_event_type_refuses`
- `gameright-signal::test_domainmonitor.DomainMonitorPostgresTests.test_the_baseline_lands_nothing_and_the_chain_lands`
- `gameright-signal::test_domainmonitor.DomainMonitorPostgresTests.test_the_composed_member_states_the_observation`
- `gameright-signal::test_domainmonitor.DomainMonitorPostgresTests.test_the_same_movement_lands_once`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_a_desk_the_order_excepts_stands_unscoped`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_a_lifted_order_binds_nothing`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_a_pool_less_order_binds_nothing`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_an_excepted_grouping_seats_despite_the_order`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_an_in_pool_pick_seats_under_a_standing_order`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_an_order_scoped_elsewhere_binds_nothing_here`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_an_out_of_pool_pick_stands_unfilled_on_the_order`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_an_unlifted_order_stands`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_nonconformance_stands_in_the_conditions`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_the_orders_closing_lifts_it`
- `gameright-signal::test_domainorder_2.DomainOrderPostgresTests.test_the_standing_orders_view_states_the_terms`
- `gameright-signal::test_domainpool.DomainPoolPrepareDrawTests.test_prepare_stands_prepped_rows_on_verified_trees`
- `gameright-signal::test_domainpool.DomainPoolPrepareDrawTests.test_the_draw_takes_a_row_the_fill_prepared`
- `gameright-signal::test_domainpool_command.WorktreesCommandDomainTests.test_the_command_drives_the_domain_fill`
- `gameright-signal::test_domainpool_cycle.DomainPoolReleaseCycleTests.test_a_release_by_a_non_holder_refuses`
- `gameright-signal::test_domainpool_cycle.DomainPoolReleaseCycleTests.test_a_tree_that_cannot_be_reset_is_quarantined`
- `gameright-signal::test_domainpool_cycle.DomainPoolReleaseCycleTests.test_release_resets_a_dirtied_tree_and_drops_its_branch`
- `gameright-signal::test_domainpool_cycle.DomainPoolReleaseCycleTests.test_the_cycle_reaps_a_take_whose_job_stands_finished`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_deferred_refresh_keeps_its_keys_and_retries_whole`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_draw_binds_the_prepared_state_until_refresh`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_finished_job_stands_in_the_prepared_panel`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_finished_observation_dissolves_out_of_the_set`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_finished_row_with_an_unfinished_observation`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_a_write_refreshes_the_prepared_state_by_record`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_finished_workers_dissolve_out_of_the_current_set`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_movement_carries_the_claimed_issues_trace`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_movement_carries_the_host_queue_trace`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_movement_carries_the_pull_requests_trace`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_movements_without_a_lifecycle_row_stand_observed`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_no_figure_table_stands`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_observed_seat_stands_on_observation_alone`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_per_panel_views_read_alone`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_pr_verdict_carries_the_standing_output_form`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_pr_verdict_composes_from_the_rows_checks`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_pr_verdict_judges_only_the_standing_heads_runs`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_pr_verdict_names_the_unknown`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_pr_verdict_over_a_blank_head_is_unknown`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_quiet_ground_names_the_waits`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_read_panel_reads_the_prepared_state`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_read_series_answers_the_samples_window`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_standing_state_reads_whole_in_one_request`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_the_census_is_a_query`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_the_conditions_stand_named_in_the_document`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_the_emission_row_enriches_and_never_duplicates`
- `gameright-signal::test_domainread_2.DomainReadPostgresTests.test_worker_rows_carry_the_last_movement_stamp`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_answer_wakes_the_waiter_and_clears_its_flag`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_ask_is_idempotent_by_flag_and_by_id`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_ask_parks_and_stands_in_the_prepared_document`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_authority_target_root_and_main_only`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_close_by_hand_is_read_as_the_answer`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_cut_call_reattaches_and_reads_the_answer`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_desk_consumer_names_the_standing_ask`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_reattach_to_another_workers_entry_refuses`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_relay_calls_dispatch_through_the_cli`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_restart_leaves_the_parked_state_standing`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_resume_refuses_over_an_unanswered_entry`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_schema_applies_to_a_standing_database`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_second_answer_refuses`
- `gameright-signal::test_domainrelay_2.DomainRelayPostgresTests.test_wait_cut_at_its_bound_leaves_everything_standing`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_a_died_worker_carries_its_exit_state_exactly`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_a_standing_schema_gains_the_died_form`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_a_standing_schema_gains_the_discharge_wake_kind`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_can_claim_derives_through_assignments`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_claim_is_a_slot_and_a_take_never_displaces`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_concurrent_applies_both_complete`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_figure_flags_stand_in_the_closed_set`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_history_twin_closes_on_update_and_delete`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_parentage_levels_derive_from_the_parent`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_queue_checks_carry_the_rules`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_schema_stands_whole_and_restands`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_state_as_of_is_a_period_query`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_the_apply_writes_the_standing_record`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_the_condition_pictures_an_unadopted_amendment`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_work_record_names_exactly_one_item_and_closes_whole`
- `gameright-signal::test_domainschema_2.DomainSchemaPostgresTests.test_worktree_and_job_name_each_other`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_a_worker_publication_lands_and_the_state_reads_it`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_an_unmapped_publication_is_named_and_writes_nothing`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_health_states_ready_when_a_composition_stands`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_pr_verdict_refuses_the_journal_forms_issue_parameter`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_state_declares_not_ready_when_no_composition_stands`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_state_declares_not_ready_when_the_layer_does_not_answer`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_domain_answers_carry_no_journal_head_field`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_feed_refuses_with_the_retirement_named`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_health_answer_carries_the_domain_standing`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_refresher_thread_survives_a_dropped_panel_and_a_dead_ear`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_state_answer_carries_the_samples_series`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_state_survives_a_serve_restart_whole`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_the_webhook_writes_through_the_domain_side`
- `gameright-signal::test_domainserve_2.DomainServePostgresTests.test_trigger_firing_follows_the_receipts_rule`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_a_computation_leaves_no_standing_writes`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_a_leg_grades_actual_over_leg_against_the_next_seating`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_a_narrowed_pick_grades_chose_differently`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_a_pick_taken_in_the_interval_grades_stale_face`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_a_refill_cycle_grades_its_computation_agreement`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_the_command_reads_the_record_whole`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_the_record_read_returns_both_halves`
- `gameright-signal::test_domainshadow_2.DomainShadowPostgresTests.test_the_reserve_grades_a_standing_pick_shadow_unfilled`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_blocker_entry_states_its_owning_desk`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_card_outside_the_class_lands_no_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_cross_desk_blocked_by_states_main`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_death_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_discharge_with_no_grouping_lands_no_wake`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_disposed_entry_ages_into_nothing`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_flag_stop_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_foreign_author_from_a_seat_branch_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_fresh_entry_stands_inside_its_hour`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_loose_beginning_is_disposed_on_the_blockers_close`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_principal_comment_states_its_owning_desk`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_priority_entry_on_the_same_card_stands_untouched`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_relay_ask_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_same_desk_blocked_by_states_the_desk`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_seats_opening_lands_no_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_a_standing_condition_states_its_subjects_desk`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_an_outside_namespace_under_the_principal_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_an_unclaimed_entry_ages_into_a_standing_condition`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_an_unfilled_outcome_lands_no_wake_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_blocked_by_entered_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_blocker_card_at_its_opening`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_blocker_card_at_the_labeling_that_enters_it`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_discharge_lands_on_the_blockers_close`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_discharge_lands_on_the_relations_removal`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_disposition_ends_the_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_no_act_names_its_reason_or_is_refused`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_outside_opening_lands_its_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_beginning_is_disposed_on_the_blockers_close`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_beginning_is_disposed_on_the_relations_removal`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_notice_fires_at_the_writes_commit`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_panel_and_the_document_carry_the_rows`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_principal_from_a_desk_branch_lands_no_row`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_record_classes_state_record_and_age_into_nothing`
- `gameright-signal::test_domainwake_2.DomainWakePostgresTests.test_the_stopped_forms_state_their_consumers`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_a_moved_head_turns_the_check_set_over`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_a_redelivered_finish_writes_no_second_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_a_reported_death_without_an_open_job_writes_its_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_blocked_by_lands_from_its_event`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_check_run_fact_lands_by_head_after_the_merge`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_check_run_fact_merges_onto_the_pr_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_claim_record_comment_takes_for_the_named_claimant`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_explicit_parent_governs_over_the_derivation`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_clears_the_workers_held_claims`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_declaim_rides_the_claims_channel`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_for_a_never_started_worker_writes_no_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_holding_no_claim_writes_nothing_extra`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_naming_no_resolvable_item_writes_no_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_without_an_open_job_writes_the_record_whole`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_finish_writes_from_the_workers_standing_item`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_flag_stop_writes_and_clears`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_flat_form_start_joins_desk_from_sub_contact`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_issue_labels_replace_whole`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_issue_webhook_upserts_and_redelivery_noops`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_label_board_claim_names_no_holder`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_marker_claim_takes_for_the_author`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_no_holder_claim_fires_no_claim_notice`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_non_principal_comment_lands_no_wake_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_notices_fire_with_key_payloads`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_parentage_lands_from_its_event`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_parentless_seat_joins_its_desk_at_its_next_write`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_principal_comment_fires_the_wake_notice`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_principal_comment_lands_its_wake_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_pull_request_upsert_and_merge_state`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_push_row_stands_beside_the_documents_leg`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_push_writes_its_own_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_refused_push_rolls_its_row_back`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_refused_release_leaves_its_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_refused_take_fires_no_wake_notice`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_refused_take_leaves_its_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_resource_refusal_is_its_own_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_resource_started_without_a_standing_row_writes_nothing`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_resource_transitions_progress_one_row`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_retired_desk_stamp_reads_as_the_standing_name`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_underivable_desk_lands_parentless_and_mints_nothing`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_exit_clean_writes_finished`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_exit_death_without_exit_state_is_refused`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_exit_death_writes_died_with_exit_state`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_exit_for_a_never_standing_worker_writes_no_record`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_exit_without_an_open_job_writes_the_record_whole`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_lifecycle_writes_worker_and_job`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_start_naming_untracked_issue_opens_no_job`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_start_short_ref_opens_the_job`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worker_start_unknown_repo_name_opens_no_job`
- `gameright-signal::test_domainwrite_2.DomainWritePostgresTests.test_worktree_movements_take_and_retire`
- `gameright-signal::test_setup_publish_2.SetupDeclarationsPostgresTests.test_setup_writes_the_deployment_declarations`
- `gameright-signal::test_staffing_store_board.StoreBoardParityTests.test_the_store_board_names_the_same_heads_as_the_live_board`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_board_text_tables_no_claim`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_delivery_is_a_row_and_the_mark_is_the_ack`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_drawn_set_derives_from_the_registry`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_evaluations_stand_including_refusals`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_holders_answer_from_the_journal_derivation`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_issue_row_reads_back_in_record_shape`
- `gameright-signal::test_typedstore_1.TypedStoreTests.test_store_board_states_only_what_the_store_carries`
- `gameright-signal::test_typedstore_2.TypedStorePostgresTests.test_open_completes_while_a_reader_stands_wedged`
- `gameright-signal::test_typedstore_2.TypedStorePostgresTests.test_open_refuses_named_inside_its_bound_when_migration_blocked`
- `gameright-signal::test_typedstore_2.TypedStorePostgresTests.test_reads_leave_no_open_transaction`

