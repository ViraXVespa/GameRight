## The prove ruleset: `design/prove_rules.yaml`

The selection above is the *default* ruleset. A tree can declare
its own in `design/prove_rules.yaml` (issue #277 — the demo kept
its prove ruleset as data, `tools/data/prove_rules.json`; this is
that mechanism in this repo's declaration shape, parsed with the
same subset discipline as `design/routes.yaml`). The file's
`checks:` mapping overrides the default per check; an absent
check, or an empty entry, keeps its default. A tree may instead
stand each check's entry in its own fragment under
`design/prove_rules.d/` — one file per check, carrying that
check's entry as its top level (GR #2474; this tree's ruleset
stands in that form, its `prove_rules.yaml` carrying the header
alone) — and the loader composes the two forms, refusing a
check declared in both. Each entry takes:

```yaml
checks:
  catalogs:
    classes: [drift, stale]
  selftests:
    enabled: false
  docs-size:
    limit: 12000
    tiers:
      door:
        limit: 4000
        when: ["README.md", "docs/README.md"]
      reference:
        limit: 20000
        when: ["docs/reference/*.md"]
```

The entry forms a ruleset entry can carry stand in
[ruleset-entries.md](ruleset-entries.md); the failure
classes, the verdict addresses, and the address-keyed
selection stand in
[ruleset-classes-and-verdict-addresses.md](ruleset-classes-and-verdict-addresses.md).
