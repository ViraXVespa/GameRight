## Which version a setup installs — the subject's pin governs

The canonical prompt tells a user to install the latest
published release and not to pin; this suite's setups install
at a subject's pinned version, and subject records pin
versions that are not the current release. The reconciliation,
stated once, here:

- **A subject's pin governs its setups.** The version a
  subject's record pins is the version its setup sessions and
  job cells run — not the current release. A pin is what keeps
  a subject's rows comparable across campaigns; the current
  release is what a *new* subject's record pins when the
  record is written.
- **The canonical prompt is taken at the pin's release tag**
  (The setup phase, below): the prompt text a setup session
  receives is the pinned version's own published text, so the
  "install the latest published release" it carries is that
  version's instruction, written at its own time.
- **A fresh setup on an old pin installs the pin.** When a
  setup runs for a subject pinned behind the current release,
  the session installs the pinned version into the run
  environment (`pip install gameright==<pin>`); for benchmark
  runs the pin overrides the prompt's latest-always wording,
  and the row records the version actually installed, as every
  row does. The standing-golden branch already works this
  way: the hub installs the golden's version as environment
  preparation (The setup phase, *The install when a setup
  stands*).

Every other surface that states a version rule for this suite
points here instead of restating the reconciliation.
