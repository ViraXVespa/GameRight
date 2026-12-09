"""GameRight Godot shot toolset: the shot group — screenshots and
image evidence for Godot projects — over gameright-core's
federated registry (step 5 of the GameRight reorganization).

The group was one 3,000-line module in the root distribution; it
is decomposed here along its own seams: ``protocol`` (the
--gameright-shot-* contract with a game's shot driver), ``driver``
(launching Godot), ``flows`` (flow files and the project survey),
``record`` (the textsize / movie / fullmap / tutorial modes),
``images`` (post-capture PNG work), and ``imgops`` + ``pngimg``
(the shared image machinery and the stdlib PNG codec it stands
on — the group's deliberate duplication, never imglib).
"""

__version__ = "0.1.4"
