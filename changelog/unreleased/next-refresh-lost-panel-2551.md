bump: patch
ship: yes
kind: fixed

The scoped cycle keeps a lost panel in every scope (issue #2551, the successor act). PR #2570's squash landed the refresh shape's first form; this act lands its second. A panel that does not stand at a cycle's moment is absent from the dependency graph the scope is read from, so the scoped refresh never attempted it and its loss drew no deferral — GR #1891's form broken for exactly the panel-loss case. A panel the graph does not cover now stands in every scope: the refresh attempts it, the database defers it, and the cycle's keys stand for the retry. The specimens the shape re-forms stand restated in the cascade form the composition's dependency requires — the deferred refresh's, the lost panel's, the serve refresher's dropped panel, and the composition's whole read, which refreshes before it reads. The refresh module's claim stands re-saved at its final size under the card.
