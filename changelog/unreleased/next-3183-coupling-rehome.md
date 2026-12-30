bump: minor
ship: yes
kind: changed
---

The coupling tool's carriage is re-homed (DD #3183, the joint decision on DepthDriver #2112's record under the Author's decision A, 2026-12-30): the tool's one home is this repo's tree, a coupled repo carries no copy of it, and its hooks and setup invoke the tool from the nested GameRight residence. `design/coupling.md` and the tool's own header and docstring state the one-home form; the byte-for-byte carriage both repos stood under since GR #2022 is retired. The tool's code is unchanged — what retires on this side is the carriage's statement.
