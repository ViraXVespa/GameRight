"""GameRight's built-in toolsets: the handlers behind the federated registry.

The command *definitions* live in ``wdbtools.definitions`` (one module
per phase group), registered through the ``gameright.commands`` entry
point; the CLI itself ships in gameright-core. This package is the
transition home of the toolset code — the reorganization's steps move
each group into its own subpackage; what remains here is shot and
ship, whose splits are step 5's following PR and a later step.
"""

__version__ = "0.1.0"
