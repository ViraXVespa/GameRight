bump: patch
ship: yes
kind: fixed

## Bare path-form consumers carry the registry's load-time dependency (GR #2924)

The no-install form's first standing consumers inside this
repo — the release-tag job, the changelog push audit, and
CI's deps proof — consume the checkout by path in bare
interpreters, where the registry now composes every tree
provider: gameright-doc's registrar imports yaml at load
time, and a bare interpreter without it met the load as a
raw ModuleNotFoundError (the release-tag job's failure on
PR #2954's merge is the specimen). Measured at the cure,
yaml is the one module the nine registrars need at load
time. The three workflows now install pyyaml before their
path-form invocations, each stating the reason in place;
and a tree registrar that cannot load in the consuming
interpreter refuses in plain words — naming the missing
module, the provider, and the remedy — instead of a
traceback. The refusal still propagates: the surface
never silently shrinks.
