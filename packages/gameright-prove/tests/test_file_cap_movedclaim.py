from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapMovedBaseTestsBase  # noqa: E402,F401

class FileCapMovedBaseTests(FileCapMovedBaseTestsBase):
    def test_a_dupe_claim_written_against_an_older_base_still_covers(self):
        # The dupe half under the same scoping: the base gains a
        # third path under its own record after the merge base;
        # the change's claim, chained from the merge base's
        # paths to its own third path, still covers.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/x/dup.py", 10)
        sized(self.root, "src/y/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": ["src/x/dup.py", "src/y/dup.py"],
                }
            ]
        )
        self._commit_all("the divergence point")
        divergence = self._head()
        sized(self.root, "src/z/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/x/dup.py",
                        "src/y/dup.py",
                        "src/z/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/x/dup.py", "src/y/dup.py"],
                            "to": [
                                "src/x/dup.py",
                                "src/y/dup.py",
                                "src/z/dup.py",
                            ],
                            "reason": "a sibling landing's duplicate",
                            "issue": "#999",
                        }
                    ],
                }
            ]
        )
        self._commit_all("the base moves under a sibling landing")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", divergence)
        sized(self.root, "src/w/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/x/dup.py",
                        "src/y/dup.py",
                        "src/w/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/x/dup.py", "src/y/dup.py"],
                            "to": [
                                "src/x/dup.py",
                                "src/y/dup.py",
                                "src/w/dup.py",
                            ],
                            "reason": "this change's duplicate, declared",
                            "issue": "#1243",
                        }
                    ],
                }
            ]
        )
        self._commit_all("the change")
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "PASS", found.lines)
