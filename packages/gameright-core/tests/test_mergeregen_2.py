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
        # GR #2027: the fixture's only surface is the roadmap,
        # which renders at the merge — the install routes
        # nothing for it, and the block stands empty of
        # patterns while the install's own report names the
        # surface as standing outside the routing.
        self.assertNotIn("ROADMAP.md", attributes)
        self.assertNotIn("roadmap-badge.json", attributes)
        self.assertIn("publish-rendered surfaces", stream.getvalue())
        self.assertIn("roadmap", stream.getvalue())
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
        self.assertIn(
            "(rendered at the publish, GR #2027)", "\n".join(listed.lines)
        )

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
