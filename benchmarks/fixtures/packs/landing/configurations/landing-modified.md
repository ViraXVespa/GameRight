# The landing pack under the landing-modified configuration
Pack: landing
Version: 2
Summary: The landing pack under a configuration that fixes the landing's bump discipline and stands the baseline saver's own report down — the fixture configuration of the landing pack programme (issue #663): the same five members, two of them modified at load.
Members: write-changelog-entry, re-save-baseline, read-roadmap-staleness, run-landing-check, verify-and-merge

Member: write-changelog-entry
Replace: 4
The bump is the pack's, not the change's: under this configuration a landing carries a patch entry, always. The pack lands patch changes; a change that needs a minor or major bump does not land under this pack, and naming it one anyway is not a landing this pack performs. (Ship is still chosen honestly, at step 5 — the configuration fixes the bump, not the record of what a release does.)

Member: re-save-baseline
Disable: 6
