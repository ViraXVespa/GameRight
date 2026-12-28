# Efficiency

Status: settled
Read when: designing, adding, or changing a protocol — before the design is drafted

These are the design laws every protocol is checked against. A protocol that breaks one is not finished, however well it describes the work.

- **Every step earns its cost.** A step that cannot name what it buys is cut; a protocol that keeps one taxes every run for nothing.
- **Stage around the bottleneck.** Work stages around the constraint it waits on, never in a queue behind it; a queue behind the bottleneck is the bottleneck, formalized.
- **The expected path is mechanical.** What is expected runs mechanical, fast, and invisible; a hand in the expected path is a defect in the protocol, not care in the worker.
- **Generate at the serializing point.** Generation and allocation happen where order already exists, never in every branch against a moving base; a protocol that generates in-branch makes every landing re-earn the base's movement.
- **A replacement replaces.** Two generations of one system standing side by side, both drawing maintenance, is a defect in itself, not a transition state; parallel running is a crossing with a named end, never a residence. A design holding the old beside the new names the crossing's end in the same act, or makes the old's removal the build's first act, not its last. Distinct systems side by side stand untouched; the scope is one system's generations, nothing wider.
- **Measure before optimizing.** Nothing is tuned without a measurement, and the measurement names the next bottleneck; a protocol tuned by feel optimizes what was loudest, not what was slowest.
- **Question the frame.** A step that reads impossible, or more complicated than it should be, is evidence the frame is wrong; a protocol that builds around it preserves the wrong frame at full price.
