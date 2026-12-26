from mergeregenkit import *  # noqa: F401,F403
import io
from gameright.core import cli, mergeregen
from gameright.core.mergeregen import (
    conflicted_paths,
    drive,
    install_driver,
    list_generated,
    resolve_merges,
    surface_generated,
)


class MergeDriver_part2:
    def test_install_list_uninstall_through_the_cli(self):
        stream = io.StringIO()
        code = cli.main(
            ["setup", "merge-driver", "--install", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        attributes = (self.tree.work / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("ROADMAP.md merge=gameright-regen", attributes)
        self.assertIn("roadmap-badge.json merge=gameright-regen", attributes)
        # The config half is read as file bytes, not through
        # git: this VM's git wrapper strips merge.*.driver
        # config on the next git invocation, so a `git config
        # --get` here would report the wrapper's act, not the
        # install's. On a stock git both keys stand in the file.
        config = (self.tree.work / ".git" / "config").read_text(encoding="utf-8")
        self.assertIn("gameright.core.mergeregen", config)
        self.assertIn("%O %A %B %L %P", config)

        again = install_driver(self.tree.work)
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual(
            (self.tree.work / ".gitattributes").read_text(encoding="utf-8"),
            attributes,
        )

        listed = list_generated(self.tree.work)
        self.assertEqual(listed.status, "PASS", listed.lines)
        self.assertIn("the roadmap surface", "\n".join(listed.lines))

        stream = io.StringIO()
        code = cli.main(
            ["setup", "merge-driver", "--uninstall", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertFalse((self.tree.work / ".gitattributes").exists())
        config = (self.tree.work / ".git" / "config").read_text(encoding="utf-8")
        self.assertNotIn("gameright-regen", config)
