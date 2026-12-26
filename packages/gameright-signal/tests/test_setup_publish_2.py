from __future__ import annotations
from setuppublishkit import *  # noqa: F401,F403
from gameright.signal.setup import load_deployment, run_setup  # noqa: E402
from setuppublishkit import R


class SetupPublish_part2:
    def test_setup_writes_the_deployment_declarations(self):
        # The deployment's own declarations (the house-ism sweep's
        # cure, #951): display_tz and flag_receiver stand in
        # deployment.json under role defaults until the deployment
        # declares its own, and the default first agent is the role.
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.fields["agents"] == ["orchestrator"]
        config = load_deployment(str(root))
        assert config["display_tz"] == "UTC" and config["flag_receiver"] == "flag-desk"
        root2 = self.tmp_path / "deployment2"
        run_setup(str(root2), [R], ["ops"], display_tz="America/Chicago", flag_receiver="review-desk")
        config2 = load_deployment(str(root2))
        assert config2["display_tz"] == "America/Chicago"
        assert config2["flag_receiver"] == "review-desk"
