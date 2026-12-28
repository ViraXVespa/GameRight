bump: patch
ship: yes
kind: fixed

The signal-update tool's `--base` default names the standing root again (issue #2283). The default stood at `C:\Users\Vira\Muse\signal`, the tree the re-home migration (issue #2276) retired and deleted; the deployment lives at `C:\Users\Vira\GameRight\signal`, and the default now names it. The tool's tests carry the default — a run through the entry with no `--base` is captured at the update seam and judged against the standing root — and the encoding test's sample string names the standing root too, so no standing reference to the retired path remains in the tool or its tests. A census of the same class across the repo and the deployment's own scripts found no other standing reference: the remaining copies stand in named checkouts of older main (the coupled checkout, the deployment's course-checkouts), which are records of their head, not live roots.
