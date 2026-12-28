## `gameright setup ci`: the tree's checks, wired into GitHub Actions

The checks are CI-ready — headless commands with exit codes — and
this command writes the wiring. It reads the tree, finds the check
surfaces the tree actually carries, and generates
`.github/workflows/gameright.yml` — one job per wired surface.
Every job installs the latest published gameright at run time
(issue #392: no generated file pins a consumer to the version
that generated it) and reports the version it resolved, in its
log and step summary, before its check runs:

- the **changelog scheme** (`CHANGELOG.md`, or entries under
  `changelog/unreleased/`) → a pull-request job running
  `doc changelog check` over the change set diffed against the PR
  base — the pattern GameRight's own `changelog-pr` workflow uses;
- `design/roadmap.yaml` → `doc roadmap check`;
- `design/code-map.md` → `doc code-map check`;
- `design/routes.yaml` → `prove contracts`, and the routing check
  itself, `prove load-graph` — the pair the starter's lay-down
  relies on, so the routing graph is CI-checked from day one
  (issue #141);
- `design/tasks/` → `doc task check`;
- code files under the tree's code roots → `prove file-cap`;
- any `.gd` file in the tree → `prove script-cap`;
- `design/prove_rules.yaml` → the diff-driven umbrella itself,
  `prove prove` over the PR range, in the changelog job's
  shape (pull-request only, shallow checkout, ref
  deepened to merge base): the tree declared its ruleset,
  so CI runs its selection. docs-size gets no job of its
  own — it is the flat INFO sweep, which cannot fail, so a
  job for it would be a
  vacuous green; its tier judgement rides the prove job, where
  the ruleset drives it. A carried deps declaration gets none either:
  `prove deps` proves a machine is set up for the tools (the
  declared external programs actually installed), and a stock
  CI runner is never that machine, so its job would be red from
  its first run without saying anything about the tree (issue
  #361) — the workflow says so in a comment where the job would
  have stood, and the check's home is a set-up machine.

```
gameright setup ci                  # generate .github/workflows/gameright.yml
gameright setup ci --check          # drift read only
```

Other CI systems get no generator: [setup.md](../setup.md) lists the
raw commands the workflow runs, so GitLab/Jenkins users wire the
same checks by hand.


| Job | Open |
| --- | --- |
| The trigger discipline, the applicability mirror, the drift read and its deviations, and the remainder records | [ci-triggers-and-drift.md](ci-triggers-and-drift.md) |
| The classify form, the declared forms (coupled consumers and declared guards), and the generated-surfaces job | [ci-classify-and-declared-forms.md](ci-classify-and-declared-forms.md) |
