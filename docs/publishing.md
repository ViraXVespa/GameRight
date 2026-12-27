# Publishing GameRight to PyPI

How the nine GameRight distributions get to PyPI — and the one-time
setup only Vira can do, because it lives on her PyPI account.

## Release machinery is built at release time

Nothing on this page is development infrastructure. The wheels,
the packaging proofs, the installed-package surfaces, and the
release process itself are built and proved when a release is
being made — not during development, and not as standing checks
on ordinary work (the Author's ruling, 2026-12-26: "We don't
deal with release stuff until it's time to release. That's just
a pointless tax."). Introducing release-form work early treats
a pre-release product as a ready one and taxes every change in
the interval for a surface nothing consumes yet.

During development the checkout is the word: tests run against
the source tree, and nothing needs an installed wheel to be
proved. The instance the bar names is the packaging trio —
`build-wheels`, `list-packages`, `wheelhouse` — which stood as
required checks on every pull request until GR #1972 moved
them into the publish process below, where they run at the
moment they mean something.

## How publishing works here

- **Trusted publishing (OIDC).** No PyPI API tokens exist anywhere —
  not in this repo, not in GitHub secrets. Each PyPI project names
  this repository, the `publish.yml` workflow, and its own GitHub
  environment as its trusted publisher; GitHub mints a short-lived
  identity token for the run and PyPI takes that as proof. If the
  publisher configuration on PyPI doesn't match, the upload is
  refused. The environments are per-distribution — `pypi` for the
  `gameright` metapackage, `pypi-<name>` for each other
  distribution — because PyPI binds one (repository, workflow,
  environment) configuration to exactly one project; a second
  project claiming the same configuration is refused.
- **Manual, always.** `.github/workflows/publish.yml` runs only on
  `workflow_dispatch` — a person opens Actions → "Publish to PyPI"
  → Run workflow and picks a target: one distribution, or `all`.
  Nothing publishes on push, on tag, or on pull request.
- **Main only.** The workflow's first job refuses to run from any
  ref other than `main`.
- **One job per distribution.** The matrix is derived from the tree
  (the root `pyproject.toml` plus `packages/*/pyproject.toml`), each
  distribution builds its own sdist + wheel, passes `twine check`,
  and publishes from its own job under its own environment, so
  one failure doesn't strand the set half-published silently. The
  run's summary page states plainly which distributions published
  and which did not.
- **The built set is proved before any leg publishes.** The
  packaging trio stands in this workflow beside the guard:
  `list-packages` derives the distribution set from the tree,
  `build-wheels` builds the whole set into one wheelhouse,
  verifies the built set against the listing, and twine-checks
  it, and the `wheelhouse` job installs the metapackage from
  the built set alone into a clean venv and smokes the full
  registry from it. The publish legs wait on that job — a set
  that does not install does not publish. (The trio stood as
  required checks on every pull request until GR #1972 moved
  them here, where their proofs are read against the release's
  own artefacts.)
- **The normal publish is `all`.** The root `gameright` metapackage
  pins the other nine at exact versions, so it only *installs*
  once all ten are on PyPI at the version line. Publishing a single
  distribution is for fixing one package forward, not the routine
  path.

## One-time setup on PyPI (Vira's steps)

Trusted publishing has two halves: the workflow in this repo
(done), and a **pending trusted publisher** registered on PyPI for
each project (yours). Until a project's publisher exists, its
publish job will fail at the upload step — nothing else breaks.

Each project registers with **its own environment name** — PyPI
binds one (repository, workflow, environment) configuration to
exactly one project. The environment name is a rule, not a list
to maintain by hand: the `gameright` metapackage registers as
`pypi`, and every other distribution registers as `pypi-` plus
its project name. That is the same mapping the publish
workflow's plan job derives from the tree's `pyproject.toml`
files on every run (`.github/workflows/publish.yml`), so the
workflow is the source of truth for which distributions exist;
this table is the rule worked out for the distributions the
tree carries today:

| PyPI project | Environment name |
| --- | --- |
| `gameright` | `pypi` |
| `gameright-core` | `pypi-gameright-core` |
| `gameright-doc` | `pypi-gameright-doc` |
| `gameright-media` | `pypi-gameright-media` |
| `gameright-look` | `pypi-gameright-look` |
| `gameright-prove` | `pypi-gameright-prove` |
| `gameright-img` | `pypi-gameright-img` |
| `gameright-godot` | `pypi-gameright-godot` |
| `gameright-godot-shot` | `pypi-gameright-godot-shot` |

A distribution the tree gains later needs no edit to this
page: its environment name is its project name under the rule
above, and the plan job derives it the same way when it
publishes.

The `gameright` row is **already registered** (with environment
`pypi`) and is correct exactly as it stands — do not change it.
For each of the other nine, do this once:

1. Sign in to [pypi.org](https://pypi.org) and open
   **Account settings → Publishing**
   (<https://pypi.org/manage/account/publishing/>).
2. Under **Add a new pending publisher**, choose **GitHub** and
   fill in:
   - **PyPI Project Name:** the project name
   - **Owner:** `ViraXVespa`
   - **Repository name:** `GameRight`
   - **Workflow name:** `publish.yml`
   - **Environment name:** that project's environment under the
     rule above — `pypi-<name>`, or plain `pypi` for the
     `gameright` metapackage itself
3. Add the publisher. Repeat for the next name.

A pending publisher holds the name and the trust configuration;
the project itself is created by the first successful publish run
against it.

## The release flow

1. **Name the version first.** The releaser names the version the
   release takes — never a hand-edited version string, and never
   a derivation: land the change entries, assemble the release
   with `gameright doc changelog assemble --version M.m.p`,
   merge the release PR, and let the
   release workflow place the tag. `gameright doc changelog next`
   prints the pending pool's suggestion as advice beside the
   name; it names nothing and gates nothing. The assembled
   release stamps
   all ten distributions to the same named version — they share one
   unified version line, metapackage pins included.
2. **Dispatch the publish.** On `main`, run the "Publish to PyPI"
   workflow with target `all` (or a single distribution when fixing
   one package forward).
3. **Read the run summary.** It lists every selected distribution
   and its outcome. A distribution that didn't publish is re-run by
   dispatching again with that single target — after fixing
   whatever made it fail.

## Published versions are immutable

PyPI never accepts a second upload of the same version, and a
file, once published, cannot be replaced. So:

- A bad release is **yanked** on PyPI (hidden from normal installs)
  and **superseded** by a fixed release at a new version — never
  re-uploaded, never edited in place.
- A version number, once used, is spent, even if every file from
  it is yanked. The next release takes the next number.
