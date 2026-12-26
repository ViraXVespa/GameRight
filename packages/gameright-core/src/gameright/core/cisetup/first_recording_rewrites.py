from __future__ import annotations
from .managed import _managed


def _first_recording_rewrites(differing, rewritten, first_recording, platform, force, managed, provisioning, root, surfaces, form, guards, baseline_bases, change_bases, gate_offs, default_branch, renderable):
    if differing and first_recording and platform is not None and not force:
        # The run that records the platform for the first time
        # (the starter's block-keeping act, issue #946) changes
        # the stated form the standing files were generated
        # under: they were this generator's own form under the
        # previously-effective, unrecorded stated form. A file
        # matching that render is the generator's own earlier
        # form — it is rewritten under the recorded stated form
        # below and named in the lines — while a file matching
        # neither render is hand-maintained and still refuses.
        previous = {rel: text for rel, text, _e in _managed(
            None, provisioning, platform, root, surfaces, form, guards,
            baseline_bases, change_bases, gate_offs, default_branch, renderable,
        )}
        rewritten = [
            rel
            for rel, _text, existing in managed
            if rel in differing and existing is not None and previous.get(rel) == existing
        ]
        differing = [rel for rel in differing if rel not in rewritten]
    return ("ok", differing, rewritten)
