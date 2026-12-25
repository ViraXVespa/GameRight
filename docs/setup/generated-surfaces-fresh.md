## Keeping generated surfaces fresh, and the sweep workflows

### Keeping generated surfaces fresh: the commit-time hook and the verify read

Generated surfaces are derived content. They are kept fresh
where they are caused — at commit time — and CI's part is to
check that they were, authoring nothing.

`gameright setup hooks` installs a pre-commit hook: a commit
that touches a generated surface's inputs regenerates the
surface — twice, the second pass changing nothing the first
did not already settle (the double-render idempotence law) —
and stages what the render changed into the commit being
made, so the surfaces ride the commit that causes them. No
bot authors them after the fact. The hook's discipline
stands under `gameright setup hooks` in docs/core.md.

CI verifies, and only verifies. A tree carrying a surface
with a render gets a `generated` job in its checks workflow,
running the one verify-only read:

```
gameright setup verify --root .
```

The read renders every declared surface twice in a scratch
worktree of the committed tree — one worktree per surface,
so each surface is judged against the judged tree alone,
the two passes standing on one board snapshot — and compares
the committed files against the settled render. Each surface
is judged in its own adjudicated form: a tree-input surface
(the registry surfaces, the code map, the size baselines,
the CI workflows, the showcase site) standing behind its
render fails the job, naming the surface and its stale
paths; a render that does not settle fails as a render
defect; the roadmap, whose render takes the live board —
an input outside the tree — is named as a regeneration note
when it stands behind the board read, never a failure (the
roadmap check's standing discipline). The judged tree is
never written, and each scratch worktree is removed in the
act. The same read runs by hand: it is the catch for a
commit made without the hook (never installed, or git's own
`--no-verify`).

This division replaced the auto-render (issue #1308): the
workflow that re-rendered the surfaces on every push to the
default branch and committed the result back — by direct
push, or as a landing-cure pull request from the standing
cure branch where branch protection refused the push — is
retired, and with it every bot-authored commit and
bot-authored pull request this setup produced. A tree still
carrying `.github/workflows/gameright-autorender.yml`
carries the retirement's leftover: `gameright setup ci
--check` names it as such. Delete the file. The workflow
files themselves move the way they always did on the seat
route: a worker running `gameright setup ci` under an
identity that holds the workflows right, in a regeneration
pull request — the platform refuses a workflow-file push
from a job's own token (GH013), so no job ever pushed one.

One case remains, and it is a thirty-second fix: two live
branches that both change the source and render can still
conflict on the generated files when they merge. Resolve it
by re-rendering the merged source once (`gameright doc
roadmap render`) and committing the result; the conflict
was never in the generated files, only in which render of
the merged source is current. The merge driver
(`gameright setup merge-driver`) automates exactly that for
the surfaces it declares.

Other CI systems: the read is one command (above). Run it
from a job that fires on pull requests and pushes, in a
checkout of the tree, and the same verification holds.

### The PR sweep's workflow

A second generated workflow stands apart from the checks
workflow: a tree
that carries the PR sweep's settings file, `.github/pr-sweep.yml`,
earns `.github/workflows/gameright-pr-sweep.yml` from the same
`setup ci` generation — written, drift-read by `--check`, and
regenerated at commit time on the same terms. It is not a check on
the tree's changes, so no job for it stands in the checks
workflow (a comment there says why, where its job would have
stood): `gameright status pr-sweep` is a scheduled actor over
the repo's open pull requests. The workflow runs it hourly and
on manual dispatch (with a dry-run input) — triggers no commit
message can suppress — under the least permissions its acts
need, installing the latest published gameright and reporting
the version it resolved before the sweep runs, like every
generated job. What the sweep judges, and the settings it
reads, stand in docs/status.md.

### The claims sweep's workflow

A fourth generated workflow stands on the same terms: a tree
that carries the claims sweep's settings file,
`.github/claims-sweep.yml`, earns
`.github/workflows/gameright-claims-sweep.yml`. It is not a
check either, so no job for it stands in the checks workflow:
`gameright status claims-sweep` and `gameright status
claims-event` are actors over the repo's issues, reconciling
the claim board to the claims ledger. The workflow carries
two jobs under one concurrency group — an event job that
handles a comment's posting or an issue's closing as it
lands, and a sweep job that walks the board hourly and on
manual dispatch for what no event announces — under the
least permissions the acts need (`issues: write`,
`contents: read`), installing gameright in the tree's form
and reporting the version it resolved, like every generated
job. What the sweep does, and the settings it reads, stand
in docs/status.md.

It prints one line per declared dep — found (with version and where)
or MISSING with how to get it — and **fails** while any required dep
is absent. Run it after installing, and run it first when a tool
misbehaves on a new machine. CI installs the declared deps it can
(ffmpeg, xvfb, fontconfig, tesseract-ocr, Pillow) before running the test suite, so
dep-backed tests run there instead of skipping. CI also
installs the gameright-img package from `packages/gameright-img`
(its deps stay declared in that package's own pyproject, per
the deps.toml boundary) and runs its suite, so the
OpenCV-backed tests run in CI too.
