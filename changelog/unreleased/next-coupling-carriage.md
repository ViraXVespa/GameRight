bump: patch
ship: yes
kind: changed
---

The coupling tool's carriage is restated in its settled form (issue #2961). The joint decision on DepthDriver #2112's record stands in its refined form: GameRight's tree carries the tool as its source, and a coupled repo's copy is generated from that source by the pull's own machinery — setup writes it, advance refreshes it when the source moved — marked generated in its header and never edited in the coupled tree; a drift read in `status` names a copy standing behind its source. `design/coupling.md` (with statement 79 entered on the piece), the tool entry's header, and the coupling package's docstring now state the generated-copy form; the no-copy statement the re-homing first carried is superseded. The tool's code is unchanged — what moves is the carriage's statement.
