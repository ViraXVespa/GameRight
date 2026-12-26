from ciprovisionkit import *  # noqa: F401,F403
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from ciprovisionkit import CLASSIFY_CARRIED_IF, CLASSIFY_IF, COUPLED_FORM


class Render_part2:
    def test_the_requirements_step_carries_each_forms_condition(self):
        # The published form stands the step down on the
        # carry probe with the fetch and the run; the
        # coupled form conditions it on the classification
        # alone, like every step of that job.
        req_only = Provisioning((), None, (), requirements="requirements.txt")
        published = self.affected_steps(None, req_only)
        step = next(s for s in published if "pip install -r" in s)
        self.assertIn(CLASSIFY_CARRIED_IF, step)
        run = next(s for s in published if "Run the affected" in s)
        self.assertLess(published.index(step), published.index(run))
        coupled = self.affected_steps(COUPLED_FORM, req_only)
        step = next(s for s in coupled if "pip install -r" in s)
        self.assertIn(CLASSIFY_IF, step)
        self.assertNotIn("outputs.carried", step)
        run = next(s for s in coupled if "Run the affected" in s)
        self.assertLess(coupled.index(step), coupled.index(run))
