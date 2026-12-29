"""GameRight signaling toolset: the excludable movement-signaling
module — the domain layer's append-only record of movement events
over the systems of record, the four issue conventions the signals
run on, the router that turns movement into signals, and the
reconciler that checks the layer against the sources.

The module is adopted per repo or left out entire; gameright-core
never imports it. GitHub issues remain the truth throughout: the
layer records that things happened, never what is true now, and
every signal the router emits live-resolves its state from the
source at handling time.
"""

__version__ = "0.3.9"
