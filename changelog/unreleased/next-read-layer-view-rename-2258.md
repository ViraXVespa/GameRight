bump: minor
ship: yes
kind: fixed

The read-layer apply no longer refuses a view column rename (issue #2258). CREATE OR REPLACE VIEW cannot rename, drop, reorder or retype a standing column, so an adoption carrying such a change — GR #2239's stale-to-alive rename is the standing specimen — failed at that statement until the old view was dropped by hand, as GR #2240's discharge dropped the three stale-carrying views. The apply's probe now reads the standing and composed column sets beside the deparsed definitions: where the standing columns do not stand as an exact prefix of the build's, the apply drops the view and recreates it inside its own act, the cascade's dependents (its prepared panel, the composed state view and its panel) rebuilt by the diff later in the acts' order, so the layer reads whole again at the apply's close. Renames are a standing evolution of the layer; the hand act in the mechanical path is retired.
