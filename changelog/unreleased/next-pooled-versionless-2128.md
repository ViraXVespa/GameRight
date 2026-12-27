bump: minor
ship: yes
kind: added

Pooled changelog entries ride versionless and take the derived version at the pool assignment (GR #2128): the pool loader admits the working name under the pooled mode, the change check judges a versionless pooled entry by its derived position and prints it, the landing planner derives the pool's one version instead of a chain step, and the pool-assignment change set — renames only, byte-exact, judged against the planner's recomputation — extends to the pooled derivation. This entry itself rides in the form the change prescribes: versionless, in GameRight's pooled pool.
