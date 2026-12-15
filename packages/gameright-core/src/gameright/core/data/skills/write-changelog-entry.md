# Writing a changelog entry
Skill: write-changelog-entry
Version: 2
Applies when: a change is ready and needs its changelog entry — every change carries exactly one, in the same PR as the change
Summary: Name the entry for the repo's mode — the pooled derived label, or the versionless working name a sequential entry carries until the landing step assigns its number — write the fence-less entry, and pass the changelog check.
Routes: local, cloud

Every change — code, docs, CI, anything — adds exactly one entry file to `changelog/unreleased/`, in the same change as the work. How the file is named depends on the repo's derivation mode; in neither mode is a version ever guessed or copied from a package version.

1. Read the mode. `changelog/mode`, beside the changelog it governs, declares it: one line, `mode: pooled`; no file means the default, sequential. A mode file that cannot be read is a problem to report — never a default to fall back on silently.
2. Derive before you write. Run `gameright doc changelog next` in the tree and read all of it, including the scope line: it names the pool the derivation read, and entries standing on other in-flight branches are in no pool it can read — when they land they move the derived version (pooled) or the chain a sequential number is assigned from (sequential). On a branch, anchor the derivation to the base the change check will judge: `gameright doc changelog next --base-ref origin/<base-branch>`.
3. Name the file for the mode, in `changelog/unreleased/`, the slug a few words naming the change. Pooled: `<version>-<slug>.md`, the version the one `next` derives — the base (the newest version heading in `CHANGELOG.md`) raised by the largest pending bump; when your own bump is the largest, or the pool stands empty, it is the base raised by your bump. Sequential: the versionless working name `next-<slug>.md`. A sequential number is an auto-increment assignment only — authoring never claims one. The landing step assigns the chain's next number from the live chain when the change lands (step 7); there is no number to collide, and no rename cycle to pay.
4. Choose the bump honestly. `patch` is the default — fixes, docs, ordinary additions of the usual kind. `minor` and `major` are deliberate acts, taken when the change's scale or the repo's own record calls for them, never by habit: in a pooled repo one stray minor pulls the whole release up with it.
5. Choose ship honestly. `ship: yes` when the change alters behaviour a consumer of the tools can observe; `ship: no` for repo-internal work — docs, CI, release machinery. Ship never moves the version; it only records what a release does.
6. Write the entry: the two header lines, a blank line, then plain words stating what changed and why it matters. No `---` fences anywhere — a fenced header does not parse, and the check refuses it:

   bump: patch
   ship: yes

   What changed, in plain words.

7. Verify, and know the landing. `gameright doc changelog check` passes over the tree with your entry in the pool: a sequential working entry is judged by its position-to-be — the step the landing step assigns if the chain stands as read — and the check prints it. Before a sequential change merges, the landing step runs on its branch: `gameright doc changelog land --base-ref origin/<base-branch>` assigns each working entry its number from the live chain, and corrects a claimed name the chain's movement has taken, as one mechanical commit; then the merge proceeds. A claimed sequential label is the transition's form: the check still judges it, and a refusal states the expected name — rename to it, or leave the correction to the landing step.
