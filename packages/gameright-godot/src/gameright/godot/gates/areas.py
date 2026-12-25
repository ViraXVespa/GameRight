# The scan's areas: the runs a sweep performs, named as the
# baselines name them. --areas selects among them (the demo's
# run-selection surface, in this scan's own terms); --list prints
# the table.
_WARNSCAN_AREAS: tuple[tuple[str, str], ...] = (
    ("import", "the headless editor import — the project loaded as "
               "the editor loads it"),
    ("boot", "the main scene run headless for 30 frames — the game's "
             "own startup path; runs only when project.godot "
             "declares a main scene"),
)
