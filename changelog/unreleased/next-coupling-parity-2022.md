bump: patch
ship: no
kind: fixed

The coupling tool is carried identically by GameRight and DepthDriver again (GR #2022). The `tools/coupling.py` entry now loads its `tools/coupling/` pieces by file path, so a reader that loads the entry under the name `coupling` (DepthDriver's coupling tests) gets the tool rather than the entry itself, and the pieces re-export every name the single file defined before the split. `design/coupling.md` now describes the identical tool as that entry plus its pieces.
