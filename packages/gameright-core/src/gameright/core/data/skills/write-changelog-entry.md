# Writing a changelog entry
Skill: write-changelog-entry
Version: 1
Applies when: a change is ready and needs its changelog entry — every change carries exactly one, in the same PR as the change
Summary: Derive the entry's version label from the repo's own pool, write the fence-less entry, and pass the changelog check.
Routes: local, cloud

Every change — code, docs, CI, anything — adds exactly one entry file to `changelog/unreleased/`, in the same change as the work. The version in its name is derived from the repo's standing pool, never guessed and never copied from a package version.

1. Read the mode. `changelog/mode`, beside the changelog it governs, declares it: one line, `mode: pooled`; no file means the default, sequential. A mode file that cannot be read is a problem to report — never a default to fall back on silently.
2. Derive before you write. Run `gameright doc changelog next` in the tree and read all of it, including the scope line: it names the pool the derivation read, and entries standing on other in-flight branches are in no pool it can read — when they land they move the derived version (pooled) or renumber the chain (sequential). On a branch, anchor the derivation to the base the change check will judge: `gameright doc changelog next --base-ref origin/<base-branch>`.
3. Name the file `<version>-<slug>.md` in `changelog/unreleased/`, the slug a few words naming the change. Pooled: the version is the one `next` derives — the base (the newest version heading in `CHANGELOG.md`) raised by the largest pending bump; when your own bump is the largest, or the pool stands empty, it is the base raised by your bump. Sequential: the version is the chain end `next` prints, raised by your bump.
4. Choose the bump honestly. `patch` is the default — fixes, docs, ordinary additions of the usual kind. `minor` and `major` are deliberate acts, taken when the change's scale or the repo's own record calls for them, never by habit: in a pooled repo one stray minor pulls the whole release up with it.
5. Choose ship honestly. `ship: yes` when the change alters behaviour a consumer of the tools can observe; `ship: no` for repo-internal work — docs, CI, release machinery. Ship never moves the version; it only records what a release does.
6. Write the entry: the two header lines, a blank line, then plain words stating what changed and why it matters. No `---` fences anywhere — a fenced header does not parse, and the check refuses it:

   bump: patch
   ship: yes

   What changed, in plain words.

7. Verify. `gameright doc changelog check` passes over the tree with your entry in the pool. If a label is refused, the refusal states the expected name — rename the file to it. The name is a label, not a promise: a sibling entry landing first can move it, and renaming to the stated name is the whole remedy.
