# Publishing GameRight to PyPI

How the nine GameRight distributions get to PyPI — and the one-time
setup only Vira can do, because it lives on her PyPI account.

## How publishing works here

- **Trusted publishing (OIDC).** No PyPI API tokens exist anywhere —
  not in this repo, not in GitHub secrets. Each PyPI project names
  this repository, the `publish.yml` workflow, and the `pypi`
  environment as its trusted publisher; GitHub mints a short-lived
  identity token for the run and PyPI takes that as proof. If the
  publisher configuration on PyPI doesn't match, the upload is
  refused.
- **Manual, always.** `.github/workflows/publish.yml` runs only on
  `workflow_dispatch` — a person opens Actions → "Publish to PyPI"
  → Run workflow and picks a target: one distribution, or `all`.
  Nothing publishes on push, on tag, or on pull request.
- **Main only.** The workflow's first job refuses to run from any
  ref other than `main`.
- **One job per distribution.** The matrix is derived from the tree
  (the root `pyproject.toml` plus `packages/*/pyproject.toml`), each
  distribution builds its own sdist + wheel, passes `twine check`,
  and publishes from its own job under the `pypi` environment, so
  one failure doesn't strand the set half-published silently. The
  run's summary page states plainly which distributions published
  and which did not.
- **The normal publish is `all`.** The root `gameright` metapackage
  pins the other eight at exact versions, so it only *installs*
  once all nine are on PyPI at the version line. Publishing a single
  distribution is for fixing one package forward, not the routine
  path.

## One-time setup on PyPI (Vira's steps)

Trusted publishing has two halves: the workflow in this repo
(done), and a **pending trusted publisher** registered on PyPI for
each project (yours). Until a project's publisher exists, its
publish job will fail at the upload step — nothing else breaks.

For **each** of the nine project names —

- `gameright`
- `gameright-core`
- `gameright-doc`
- `gameright-media`
- `gameright-look`
- `gameright-prove`
- `gameright-img`
- `gameright-godot`
- `gameright-godot-shot`

— do this once:

1. Sign in to [pypi.org](https://pypi.org) and open
   **Account settings → Publishing**
   (<https://pypi.org/manage/account/publishing/>).
2. Under **Add a new pending publisher**, choose **GitHub** and
   fill in:
   - **PyPI Project Name:** the project name from the list above
   - **Owner:** `ViraXVespa`
   - **Repository name:** `GameRight`
   - **Workflow name:** `publish.yml`
   - **Environment name:** `pypi`
3. Add the publisher. Repeat for the next name.

A pending publisher holds the name and the trust configuration;
the project itself is created by the first successful publish run
against it.

## The release flow

1. **Bump the version line first.** Versions come from the
   changelog machinery, never from hand-edited version strings:
   land the change entries, assemble the release with
   `gameright doc changelog`, merge the release PR, and let the
   release workflow place the tag. The assembled release stamps
   all nine distributions to the same new version — they share one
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
