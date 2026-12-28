bump: patch
ship: yes
kind: changed

When the docs-size check trips on grown docs or baseline drift, the grown docs are slimmed down by splitting them into a facade and sibling pages under their size budget, or the baseline is reassessed explicitly; undeclared growth is not left to pile up on main. The reconciler noticing, the Surface Monitor, and the Surface Adapter design pages, which had grown past their recorded sizes, are split that way, and each resulting page stands under its budget.
