from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainrelay,
    domainwake,
)
from domainwakekit import DESK, REPO, SEAT, _field, _issue, _payload, _pr
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402


class DomainWakePostgres_part5:
    # -- the routing re-derived (GR #2184) --

    def _consumers(self, kind):
        return [row[0] for row in self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE kind = %s ORDER BY id", (kind,)).fetchall()]

    def _seed_repo_assignment(self, desk_name, repo_full):
        owner, _, name = repo_full.partition("/")
        root = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES (%s, 'desk')"
            " RETURNING id", (desk_name,)).fetchone()[0]
        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES (%s, %s) RETURNING id", (owner, name)).fetchone()[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, %s, %s, 'signal.wake-surface', 2)",
            (root, desk_name, repo))
        self.db.commit()
        return root, repo

    # -- the outside judgment: the author beside the branch --

    def test_the_principal_from_a_desk_branch_lands_no_row(self):
        config = AdapterConfig(principal_login="ViraXVespa")
        writes = self.writer.github_webhook(
            "pull_request", _payload(
                "opened", pull_request=_pr(
                    branch="dd-2184-routing", author="ViraXVespa")),
            config=config)
        self.assertNotIn("wake.outside-pr", writes)
        self.assertEqual(self._wakes("outside-pr"), [])

    def test_a_foreign_author_from_a_seat_branch_lands_its_row(self):
        config = AdapterConfig(principal_login="ViraXVespa")
        writes = self.writer.github_webhook(
            "pull_request", _payload(
                "opened", pull_request=_pr(
                    branch="seat/2184-x", author="outside-worker")),
            config=config)
        self.assertIn("wake.outside-pr", writes)
        self.assertEqual(len(self._wakes("outside-pr")), 1)
        self.assertEqual(self._consumers("outside-pr"), ["ViraXVespa"])

    def test_an_outside_namespace_under_the_principal_lands_its_row(self):
        config = AdapterConfig(principal_login="ViraXVespa")
        writes = self.writer.github_webhook(
            "pull_request", _payload(
                "opened", pull_request=_pr(
                    branch="bot/harness-x", author="ViraXVespa")),
            config=config)
        self.assertIn("wake.outside-pr", writes)
        self.assertEqual(len(self._wakes("outside-pr")), 1)

    # -- the derived consumer, per class --

    def test_a_blocker_entry_states_its_owning_desk(self):
        self._seed_repo_assignment(DESK, REPO)
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        self.assertEqual(self._consumers("blocker-card"), [DESK])

    def test_a_same_desk_blocked_by_states_the_desk(self):
        self._seed_repo_assignment(DESK, REPO)
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1855),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))
        self.assertEqual(self._consumers("blocker-card"), [DESK])

    def test_a_cross_desk_blocked_by_states_main(self):
        self._seed_repo_assignment(DESK, REPO)
        self._seed_repo_assignment(
            "DepthDriver", "ViraXVespa/DepthDriver")
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1855),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={
                    "full_name": "ViraXVespa/DepthDriver"}))
        self.assertEqual(self._consumers("blocker-card"), ["ViraXVespa"])

    def test_a_principal_comment_states_its_owning_desk(self):
        self._seed_repo_assignment(DESK, REPO)
        config = AdapterConfig(principal_login="ViraXVespa")
        self.writer.github_webhook(
            "issue_comment", _payload(
                "created", issue=_issue(),
                comment={"id": 4242, "body": "a ruling",
                         "user": {"login": "ViraXVespa"},
                         "created_at": "2026-12-22T08:30:00Z",
                         "html_url": "https://example.invalid/c"}),
            config=config)
        self.assertEqual(
            self._consumers("principal-comment"), [DESK])

    def test_the_stopped_forms_state_their_consumers(self):
        from gameright.signal.envelope import make_event

        desk, seat = self._seed_desk_and_seat()
        self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " SELECT 'ViraXVespa', 'GameRight'"
            " WHERE NOT EXISTS (SELECT 1 FROM repositories"
            " WHERE owner = 'ViraXVespa' AND name = 'GameRight')")
        self.db.commit()
        relay = domainrelay.RelayWriter(self.db)
        relay.ask(SEAT, DESK, "the door names no job I hold")
        self.writer.worker_exit(
            SEAT, died=True, exit_state="exit code 3", at=3000.0)
        event = make_event(
            "worker.flag_stopped", worker=SEAT,
            sub_contact=DESK, occurred_at=1500.0, observed_at=1500.0,
            provenance="observed",
            source_key="test:part5:flag",
            source_record={}, ingress="surfacemonitor",
            refs={"issue_ref": "", "parent": "",
                  "species": "approval", "act_blocked": "the push",
                  "tree": "seat/tree"})
        self.writer.worker_event(event)
        pairs = dict(self.db.execute(
            "SELECT refs ->> 'form', consumer"
            " FROM standing_wake_entries"
            " WHERE kind = 'worker-stopped'").fetchall())
        self.assertEqual(pairs["relay"], DESK)
        self.assertEqual(pairs["launcher"], DESK)
        self.assertEqual(pairs["flag-stop"], "ViraXVespa")

    # -- the seat's repo/issue fallback (GR #2267) --

    def _seed_parentless(self, name):
        return self.db.execute(
            "INSERT INTO workers (name, kind) VALUES (%s, '')"
            " RETURNING id", (name,)).fetchone()[0]

    def _seed_issue(self, repo, number):
        self.db.execute(
            "INSERT INTO issues (repository_id, number)"
            " VALUES (%s, %s)", (repo, number))

    def _revival_row(self, worker, tree=""):
        domainwake.record_wake(
            self.db, domainwake.KIND_WORKER_STOPPED,
            "a cleared seat stands to be revived",
            worker_id=worker,
            refs={"form": "flag-revival", "tree": tree})
        self.db.commit()

    def test_a_parentless_seat_routes_by_its_names_repo_issue(self):
        _, dd_repo = self._seed_repo_assignment(
            "DepthDriver", "ViraXVespa/DepthDriver")
        self._seed_issue(dd_repo, 2990)
        seat = self._seed_parentless("dd-2990-declared-deps")
        self.db.commit()
        self._revival_row(seat)
        self.assertEqual(
            self._consumers("worker-stopped"), ["DepthDriver"])

    def test_a_nameless_seat_routes_by_its_trees_repo_issue(self):
        _, repo = self._seed_repo_assignment(DESK, REPO)
        self._seed_issue(repo, 2135)
        seat = self._seed_parentless(
            "aec4e677-0240-4f37-89ea-d46194bd8258")
        self.db.commit()
        self._revival_row(
            seat, tree="/home/worktrees/GameRight/2135-work-records")
        self.assertEqual(self._consumers("worker-stopped"), [DESK])

    def test_a_main_seat_routes_to_the_author_surface(self):
        self._seed_repo_assignment(DESK, REPO)
        seat = self._seed_parentless("main-2286-taxonomy")
        self.db.commit()
        self._revival_row(seat)
        self.assertEqual(
            self._consumers("worker-stopped"), ["ViraXVespa"])

    def test_a_parentless_seat_no_form_reads_states_null(self):
        seat = self._seed_parentless("an-unformed-worker")
        self.db.commit()
        self._revival_row(seat)
        self.assertEqual(self._consumers("worker-stopped"), [None])

    def test_the_composition_governs_where_it_speaks(self):
        _, dd_repo = self._seed_repo_assignment(
            "DepthDriver", "ViraXVespa/DepthDriver")
        self._seed_issue(dd_repo, 2990)
        desk, _ = self._seed_desk_and_seat()
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('dd-2990-declared-deps', 'seat', %s)"
            " RETURNING id", (desk,)).fetchone()[0]
        self.db.commit()
        self._revival_row(seat)
        self.assertEqual(self._consumers("worker-stopped"), [DESK])

    def test_a_standing_condition_on_a_parentless_seat_falls_back(self):
        _, dd_repo = self._seed_repo_assignment(
            "DepthDriver", "ViraXVespa/DepthDriver")
        self._seed_issue(dd_repo, 2990)
        seat = self._seed_parentless("dd-2990-declared-deps")
        self.db.commit()
        domainwake.record_wake(
            self.db, domainwake.KIND_STANDING_CONDITION,
            "a quiet seat", worker_id=seat,
            refs={"condition": "quiet-seat-residue"})
        self.db.commit()
        self.assertEqual(
            self._consumers("standing-condition"), ["DepthDriver"])

    def test_a_standing_condition_states_its_subjects_desk(self):
        desk, seat = self._seed_desk_and_seat()
        domainwake.record_wake(
            self.db, domainwake.KIND_STANDING_CONDITION,
            "a quiet seat", worker_id=seat,
            refs={"condition": "quiet-seat-residue"})
        self.db.commit()
        self.assertEqual(
            self._consumers("standing-condition"), [DESK])

    def test_the_record_classes_state_record_and_age_into_nothing(self):
        desk, seat = self._seed_desk_and_seat()
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        issue_id = self.db.execute(
            "SELECT issue_id FROM wake_entries").fetchone()[0]
        domainwake.record_wake(
            self.db, domainwake.KIND_SEAT_UNREFILLED,
            "a standing unfilled outcome", worker_id=seat, refs={})
        domainwake.record_wake(
            self.db, domainwake.KIND_CLAIM_REFUSED,
            "a standing refusal", issue_id=issue_id, refs={})
        self.db.execute(
            "UPDATE wake_entries SET entered_at ="
            " clock_timestamp() - interval '2 hours'")
        self.db.commit()
        self.assertEqual(
            self._consumers("seat-unrefilled"), ["record"])
        self.assertEqual(
            self._consumers("claim-refused"), ["record"])
        # Past their hour, the records picture nothing:
        # wake-undisposed names only the blocker row.
        rows = self.db.execute(
            "SELECT row_id FROM standing_conditions"
            " WHERE condition = 'wake-undisposed'").fetchall()
        blocker_id = self.db.execute(
            "SELECT id FROM wake_entries"
            " WHERE kind = 'blocker-card'").fetchone()[0]
        self.assertEqual([row[0] for row in rows], [blocker_id])
