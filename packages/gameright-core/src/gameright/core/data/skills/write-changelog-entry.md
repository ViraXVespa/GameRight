# Writing a changelog entry
Skill: write-changelog-entry
Version: 5
Applies when: a change is ready and needs its changelog entry — every change carries exactly one, in the same PR as the change
Summary: Name the entry for the repo's mode — pooled derived label, sequential working name, or labelled provisional label — write the fence-less entry, and pass the changelog check.
Routes: local, cloud

Address: this work stands at `core.changelog` — resolve it with `gameright look route --job core.changelog` and read the manual it names.

Every change — code, docs, CI, anything — adds exactly one entry file to `changelog/unreleased/`, in the same change as the work. How the file is named depends on the repo's derivation mode; in no mode is a version guessed or copied from a package version.

1. Read the mode. `changelog/mode` declares it in one line — `mode: pooled`; no file means the default, sequential; a version-labelled repo declares `mode: labelled`. A mode file that cannot be read is a problem to report, never a silent default.
2. Derive before you write. Run `gameright doc changelog next` and read its scope line: entries on other in-flight branches are in no pool it can read — when they land they move the derived version (pooled) or the chain it is assigned from. On a branch, anchor the derivation to the base the change check will judge: `gameright doc changelog next --base-ref origin/<base-branch>`.
3. Name the file for the mode, in `changelog/unreleased/`, the slug a few words naming the change. Pooled: `<version>-<slug>.md`, the version the one `next` derives — the base (the newest version heading in `CHANGELOG.md`) raised by the largest pending bump (or by your bump, when yours is the largest). Sequential: the versionless working name `next-<slug>.md`. Labelled: `<version>-<slug>.md` under the label the derivation currently makes yours — provisional, never a claim, and the working name is lawful there too. A sequential or labelled number is an auto-increment assignment — authoring never claims one; the landing step assigns it from the live chain at landing (step 7). No number to collide, no rename cycle to pay.
4. Choose the bump honestly: the bump declares compatibility — `major` breaking, `minor` additive, `patch` a fix; never a habit or a calendar act. In a pooled repo one stray minor pulls the whole release up with it. Below 1.0 the deriver applies SemVer §4's reading (breaking or additive steps the minor position).
5. Choose ship honestly. `ship: yes` when a consumer can observe the change; `ship: no` for repo-internal work — docs, CI, release machinery. Ship never moves the version; it records what a release does.
6. Write the entry: the three header lines, a blank line, then plain words stating what changed and why. The third line, `kind:`, is the entry's Keep a Changelog category (`added`, `changed`, `deprecated`, `removed`, `fixed`, `security`) — the group its summary stands under at assembly; choose it as honestly as the bump. No `---` fences anywhere — a fenced header does not parse, and the check refuses it:

   bump: patch
   ship: yes
   kind: fixed

   What changed, in plain words.

7. Verify, and know the landing. `gameright doc changelog check` passes with your entry in the pool: a sequential working entry — and any entry in a labelled repo, whatever name it carries — is judged by its position-to-be, the step the landing step would assign, which the check prints. Before such a change merges, the landing step runs on its branch — `gameright doc changelog land --base-ref origin/<base-branch>` — assigning each entry its number from the live chain (naming a working entry, replacing a provisional label, correcting a taken name) as one mechanical commit; then the merge proceeds. A claimed sequential label is still judged strictly; a refusal states the expected name. A labelled repo's labels are judged once landed, by the local check's chain walk.
