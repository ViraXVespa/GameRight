## The scenario census: every posture, dispositioned

The scenario profile states one axis of usage —
coordination, above. The census (issue #945) took
every other axis a real user can differ on and gave
each a disposition on the record: **adopt** (the
posture is a stated scenario, its shape stated),
**exclude deliberately** (out of scope, as a decision
with its reason), or **stand down by name** (the
system detects the posture and says plainly what does
not apply). A posture with no disposition would leave
its behaviour to accident; none stands undispositioned.
Each disposition below is judged against the tree as
it stands, and names its evidence.

- **Git without GitHub — adopt.** The posture is the
  scenario block's `source_control` key (#944): under
  `local-git` the board lives outside GitHub — every
  GitHub surface stands down by name, local surfaces
  keep working, the packet accepts path-only pool
  entries, and the changelog states why its compare
  links are absent when the origin is not github.com;
  under `none`, source control is off and the
  git-purpose surfaces stand down by name too. A
  non-GitHub host that speaks the GitHub API is served
  inside the `github` state: the API surfaces read
  their host from `GITHUB_API_URL`. The starter's
  generation phase takes the posture's behaviour too
  (#1124): under `local-git` and `none` it renders no
  CI workflow files and names the stand-down in the
  run's output, in the same words `setup ci` speaks;
  workflow files already standing from an earlier
  `github` run are left standing by name — named in
  the output, never compared or removed.
- **Windows-native — adopt.** The posture is the
  platform fact (#946): the platform is detected,
  recorded, and read by every platform-shaped
  construction — program names, command-line grammar,
  the generated CI's runner form, line endings. The
  boundary stands named inside the adoption: `macos`
  is a stated platform name whose constructions
  follow the POSIX forms, and its runner form is
  `macos-latest` with Godot's `Godot.app` bundle and
  Homebrew for the declared programs (issue #2295) —
  a tree recording a platform with no
  runner form is refused at generation in plain
  words. The coverage sweep's two Windows cures were
  the adoption's own tail, and both have landed: the
  block writers' write form (#1093) and the prove
  fallback's venv layout under the Windows runner
  form (#1092).
- **Offline — adopt the stated form, not new
  machinery.** The per-surface degradation already
  existed and was mostly honest — a published figure
  degrades to `unknown`, never a fabricated zero; an
  install's expected-version chain ends at "no
  source"; a board gauge reads unmeasured. What the
  census added (#948) is the posture itself: one
  reachability probe per process states it, and
  a surface that degrades for reachability names the
  posture as the shared cause, in shared words, then
  states its own consequence. A read that fails for
  another reason keeps its own words — the posture is
  stated when it is the cause, not as a guess.
- **Human-only operation — adopt.** The posture is
  the route profile's `operator` fact (#950): `agent`
  by default, `human` the other closed value, refused
  in plain words otherwise and refused on route
  entries. A human profile renders the operator doc
  in place of the agent setup doc — the route's steps
  in second person, the profile's facts as the
  operator's own, agent-only machinery named as not
  applying — and `doc skills --operator human` prints
  the skills in the same voice; a shipped example
  profile rides the local route. The coordination
  machinery a person does not need is the solo
  profile's deliberate skip, so the axes compose: a
  human operator in a solo tree is served by both.
- **Read-only evaluation — adopt.** The posture is
  the scenario block's `read_only` key (#944),
  sharing the source-control key's home: under it,
  acting surfaces take their read form where one
  stands (a sweep's dry run, the packet's dry run)
  or stand down by name, and the packet carries the
  posture in its fields. The adoption's named tail:
  the full acting-surface classification over the
  whole registry — every acting surface wired to its
  read form or its stand-down — is filed as its own
  build (#1123), stated on #944's landing
  record and carried out there, not here.
- **Other engines — adopt the fact; exclude the
  toolsets deliberately.** The engine is a declared
  fact of the tree (#949): `godot`, `other`, or
  `none`, recorded beside the scenario block and read
  by the surfaces whose behaviour differs by engine;
  a Godot surface refusing a tree that declares
  another engine names the declaration as its reason,
  and the portable path — the design-doc core, the
  non-Godot route, the docs — is stated whole.
  Unity, Unreal, or other-engine toolsets are
  excluded as a decision: they would be new product
  scope, not a posture, and the engine fact is where
  such scope would state itself if it ever
  lands.

The census also found axes the filing did not list.
Each stands stated in its own home, recorded
here so the set is complete in one place:

- **Platform** — the running and recorded platform
  (#946), the platform fact above.
- **The agent axis** — which agent harness serves the
  tree: stated by the route profiles, with the
  bundled skills laid down natively where each
  harness loads them (#947). The census's sharpening
  stands as its evidence: what good are skills if an
  agent doesn't use them as skills?
- **CI host — exclude deliberately.** The generated
  CI is GitHub Actions only. Generation for other CI
  hosts is out of scope as a decision: the portable
  surface is the headless commands the workflows run,
  wired by hand on any other host, as the posture
  section above states. A generator per host would
  multiply the generated surface for a posture the
  command form already serves.

The axes compose: a tree carries one profile, one
posture pair, one platform fact, one engine fact, and
a profile per route, each stated independently
in the homes above — no axis's disposition borrows
another's. The builds the adopted postures still
need stand filed and named in their dispositions;
this census carries the record, not those builds.
