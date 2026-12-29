bump: patch
ship: yes
kind: changed

The refresh shape's claims (issue #2551). GR #2551's landed cure (PR #2570) grew two baselined files past their recorded sizes: the read layer's refresh module (21,892 to 24,507 bytes — the scoped refresh and its dependency-graph read) and its panels module (10,666 to 12,383 bytes — the composition standing on the prepared panels). Both raises stand recorded here under the card, byte-verified against the files as they stand on main; the re-save's whole-population sweep was pruned by record in the act, so the claims this landing carries are the refresh shape's own growth and nothing else's.
