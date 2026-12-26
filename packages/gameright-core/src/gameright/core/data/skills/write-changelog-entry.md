# Writing a changelog entry
Skill: write-changelog-entry
Version: 7
Applies when: a change is ready and needs its changelog entry
Summary: Name the entry, write the fence-less entry, and pass the changelog check.
Routes: local, cloud

Address: this work stands at `core.changelog` — resolve it with `gameright look route --job core.changelog` and read the manual it names only on FAIL or for a flag.

Every change — code, docs, CI, anything — adds exactly one entry file to `changelog/unreleased/`, in the same change as the work. A version is never guessed or copied from a package version.

1. Derive before you write. Run `gameright doc changelog next` and read its scope line: entries on other in-flight branches stand in no pool it can read — when they land they move the derivation your entry's name rests on. On a branch, anchor the derivation to the base the change check will judge: `gameright doc changelog next --base-ref origin/<base-branch>`.
<!-- gameright-setting:changelog_mode:pooled:start -->
2. Name the file for the pool, in `changelog/unreleased/`, the slug in a few words: `<version>-<slug>.md`, the version `next` derives — the base (the newest version heading in `CHANGELOG.md`) raised by the largest pending bump (or by your bump, when yours is the largest).
<!-- gameright-setting:changelog_mode:pooled:end -->
<!-- gameright-setting:changelog_mode:sequential:start -->
2. Name the file with the versionless working name, in `changelog/unreleased/`, the slug in a few words: `next-<slug>.md`. A number is an auto-increment assignment — authoring never claims one; the landing step assigns it from the live chain at landing (step 6). No number to collide, no rename cycle to pay.
<!-- gameright-setting:changelog_mode:sequential:end -->
<!-- gameright-setting:changelog_mode:labelled:start -->
2. Name the file under the label the derivation currently makes yours, in `changelog/unreleased/`, the slug in a few words: `<version>-<slug>.md` — provisional, and the working name `next-<slug>.md` is lawful there too. A number is an auto-increment assignment — authoring never claims one; the landing step assigns it from the live chain at landing (step 6). No number to collide, no rename cycle to pay.
<!-- gameright-setting:changelog_mode:labelled:end -->
3. Choose the bump honestly: the bump declares compatibility — `major` breaking, `minor` additive, `patch` a fix; never a habit or a calendar act. Below 1.0 the deriver applies SemVer §4's reading (breaking or additive steps the minor position).
<!-- gameright-setting:changelog_mode:pooled:start -->
   One stray minor pulls the whole release up with it.
<!-- gameright-setting:changelog_mode:pooled:end -->
4. Choose ship honestly. `ship: yes` when a consumer can observe the change; `ship: no` for repo-internal work — docs, CI, release machinery. Ship never moves the version; it records what a release does.
5. Write the entry: the three header lines, a blank line, then plain words stating what changed and why. The third line, `kind:`, is the entry's Keep a Changelog category (`added`, `changed`, `deprecated`, `removed`, `fixed`, `security`) — the group its summary stands under at assembly; choose it as honestly as the bump. No `---` fences anywhere — a fenced header does not parse, and the check refuses it:

   bump: patch
   ship: yes
   kind: fixed

   What changed, in plain words.

<!-- gameright-setting:changelog_mode:pooled:start -->
6. Verify. `gameright doc changelog check` passes with your entry in the pool.
<!-- gameright-setting:changelog_mode:pooled:end -->
<!-- gameright-setting:changelog_mode:sequential:start -->
6. Verify, and know the landing. `gameright doc changelog check` passes with your entry in the pool: a sequential working entry is judged by its position-to-be, the step the landing step assigns, which the check prints. Before such a change merges, the landing step runs on its branch — `gameright doc changelog land --base-ref origin/<base-branch>` — assigning each entry its number from the live chain (naming a working entry, correcting a taken name) as one mechanical commit; then merge proceeds. A claimed sequential label is still judged strictly; a refusal states the expected name.
<!-- gameright-setting:changelog_mode:sequential:end -->
<!-- gameright-setting:changelog_mode:labelled:start -->
6. Verify, and know the landing. `gameright doc changelog check` passes with your entry in the pool: any entry in a labelled repo, whatever name it carries, is judged by its position-to-be, the step the landing step assigns, which the check prints. Before such a change merges, the landing step runs on its branch — `gameright doc changelog land --base-ref origin/<base-branch>` — assigning each entry its number from the live chain (naming a working entry, replacing a provisional label, correcting a taken name) as one mechanical commit; then merge proceeds. A labelled repo's labels are judged once landed, by the local check's chain walk.
<!-- gameright-setting:changelog_mode:labelled:end -->
