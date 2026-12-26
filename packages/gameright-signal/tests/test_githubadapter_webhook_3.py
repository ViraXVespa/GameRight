from githubadapterkit import *  # noqa: F401,F403
class WebhookCheckRunSettlement_part2:
    def test_a_head_the_pr_left_behind_derives_nothing(self):
        payload = check_run_payload()
        payload["check_run"]["pull_requests"][0]["head"]["sha"] = "someolderhead"
        def forbidden(repo, sha):
            raise AssertionError("the read was consulted for a stale head")

        events = self.derive(payload, forbidden)
        self.assertEqual(events, [])

    def test_two_prs_on_one_head_each_fire(self):
        events = self.derive(check_run_payload(prs=(11, 12)),
                             checks_facts(self.RED_RUNS, self.SUITES))
        self.assertEqual(
            types(events),
            ["ci.settled", "ci.settled", "ci.red", "ci.red"])
        self.assertEqual(
            [e.refs["pr"] for e in events if e.type == "ci.red"], [11, 12])

    def test_a_settlement_flip_on_one_head_records_both(self):
        # The verdict word rides the record's key, so a
        # re-run flip on the same head lands as its own
        # movement instead of colliding with the first
        # settlement's dedupe key (GR #1698).
        green = self.derive(check_run_payload(),
                            checks_facts(self.GREEN_RUNS, self.SUITES))
        red = self.derive(check_run_payload(),
                          checks_facts(self.RED_RUNS, self.SUITES))
        self.assertNotEqual(green[0].dedupe_key, red[0].dedupe_key)
        self.assertEqual(green[0].refs["head_sha"], red[0].refs["head_sha"])
