from provekit import *  # noqa: F401,F403
from provebasekit import LoadGraphBucketTestsBase  # noqa: E402,F401

class LoadGraphBucketTests(LoadGraphBucketTestsBase):
    def test_declared_buckets_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 4)


    def test_undeclared_buckets_are_silent(self):
        found = load_graph(self._plain_tree(ROUTES))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 0)

    def test_empty_buckets_count_as_undeclared(self):
        found = load_graph(
            self._plain_tree(
                ROUTES + "conflicts_with: {}\nboot_max: {}\nfetch_ban: {}\nboot_budgets: {}\n"
            )
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 0)

    def test_conflicts_unknown_source_fails(self):
        self._lay(BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  sideways:\n    - ui\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with" in line and "sideways" in line for line in self._fails(found)))

    def test_conflicts_unknown_target_fails(self):
        self._lay(BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  combat:\n    - sideways\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with" in line and "sideways" in line for line in self._fails(found)))

    def test_conflicts_shared_token_fails(self):
        self._lay(BUCKET_ROUTES.replace("menus, pause screens", "menus, damage screens"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("share read_when tokens: damage" in line for line in self._fails(found)))

    def test_conflicts_shared_token_is_stemmed(self):
        # The demo's stemming folds plurals: "screens" and "screen"
        # are one trigger.
        self._lay(BUCKET_ROUTES.replace("damage", "screen"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("share read_when tokens: screen" in line for line in self._fails(found)))

    def test_conflicts_stopword_overlap_passes(self):
        # Sharing only function words is not sharing a trigger.
        self._lay(
            BUCKET_ROUTES.replace("strikes, melee weapons, damage", "the strikes")
            .replace("menus, pause screens", "the menus")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_conflicts_job_takes_its_doors_tokens(self):
        # GameRight routes carry no per-job phrase (the demo read a
        # separate job_read_when map): a job's tokens are its door's.
        self._lay(
            BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  melee:\n    - ui\n")
            .replace("menus, pause screens", "menus, damage screens")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("melee and ui" in line for line in self._fails(found)))

    def test_conflicts_doc_path_takes_its_routing_doors_tokens(self):
        self._lay(
            BUCKET_ROUTES.replace("  combat:\n    - ui\n", "  design/combat.md:\n    - ui\n")
            .replace("menus, pause screens", "menus, damage screens")
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("design/combat.md and ui" in line for line in self._fails(found)))

    def test_boot_max_unknown_key_fails(self):
        self._lay(BUCKET_ROUTES.replace("boot_max:\n  default:", "boot_max:\n  sideways:"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_max: sideways is not a boot path" in line for line in self._fails(found)))

    def test_boot_max_missing_entry_for_a_boot_path_fails(self):
        routes = BUCKET_ROUTES.replace(
            "    default: protocol/work-cycle.md\n",
            "    default: protocol/work-cycle.md\n    alt: protocol/alt.md\n",
        )
        self._lay(routes)
        write(self.root, "protocol/alt.md", "# Alt\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot path alt has no boot_max entry" in line for line in self._fails(found)))

    def test_boot_max_entry_must_list_boot_doc_and_agents(self):
        routes = BUCKET_ROUTES.replace(
            "    - AGENTS.md\n    - protocol/work-cycle.md\n    - design/constraints.md\n",
            "    - design/constraints.md\n",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        fails = self._fails(found)
        self.assertTrue(any("must list the boot doc itself" in line for line in fails))
        self.assertTrue(any("must list the agents file" in line for line in fails))

    def test_boot_max_listed_missing_root_doc_fails(self):
        # A root doc is not covered by the generic routed-doc check,
        # so the bucket reports it itself.
        routes = BUCKET_ROUTES.replace(
            "    - design/constraints.md\n", "    - design/constraints.md\n    - BOT.md\n"
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_max" in line and "BOT.md" in line for line in self._fails(found)))
