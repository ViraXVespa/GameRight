from foundkit import *  # noqa: F401,F403
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
import gameright.core.found as found_module


class GitRunnerTests(unittest.TestCase):
    """The one git runner (issue #288): (code, stdout, stderr),
    never raising — the contract every former private copy's
    callers now share."""

    def _run_result(self, code=0, out="", err=""):
        return types.SimpleNamespace(
            returncode=code, stdout=out, stderr=err
        )

    def test_success_returns_all_three(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "abc\n", ""),
        ) as run:
            code, out, err = found_module._git(Path("/tree"), "rev-parse", "HEAD")
        self.assertEqual((code, out, err), (0, "abc\n", ""))
        argv = run.call_args.args[0]
        self.assertEqual(argv[:3], ["git", "-C", str(Path("/tree"))])
        self.assertEqual(run.call_args.kwargs["timeout"], 60)

    def test_nonzero_keeps_stderr(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(128, "", "fatal: nope"),
        ):
            code, out, err = found_module._git(Path("/tree"), "status")
        self.assertEqual((code, out, err), (128, "", "fatal: nope"))

    def test_spawn_failure_reads_as_code_1(self):
        with mock.patch.object(
            found_module.subprocess, "run", side_effect=OSError("no git")
        ):
            self.assertEqual(
                found_module._git(Path("/tree"), "status"), (1, "", "")
            )

    def test_timeout_parameter_reaches_the_spawn(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "", ""),
        ) as run:
            found_module._git(Path("/tree"), "tag", timeout=30)
        self.assertEqual(run.call_args.kwargs["timeout"], 30)

    def test_output_is_decoded_with_replacement(self):
        # Issue #832: the runner decodes with errors="replace", so
        # non-text bytes in a command's output cannot raise
        # UnicodeDecodeError inside the subprocess call.
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "", ""),
        ) as run:
            found_module._git(Path("/tree"), "status")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")

    def test_decode_error_reads_as_code_1(self):
        # Belt to the errors="replace" braces: a UnicodeDecodeError
        # escaping the spawn anyway still honours never-raises.
        with mock.patch.object(
            found_module.subprocess, "run",
            side_effect=UnicodeDecodeError(
                "utf-8", b"\xa4", 0, 1, "invalid start byte"
            ),
        ):
            self.assertEqual(
                found_module._git(Path("/tree"), "status"), (1, "", "")
            )

    def test_git_show_of_a_binary_blob_does_not_raise(self):
        # The type case from issue #832, end to end through real
        # git: a `git show` of a binary blob returns its exit code
        # and replacement-decoded text, never a raise.
        import subprocess as real_subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for argv in (
                ("init", "-q"),
                ("config", "user.email", "test@example.com"),
                ("config", "user.name", "Test"),
            ):
                real_subprocess.run(
                    ["git", "-C", str(root), *argv],
                    check=True, capture_output=True, text=True,
                )
            (root / "face.ttf").write_bytes(
                b"\x00\x01\xa4\xff" + bytes(range(256))
            )
            real_subprocess.run(
                ["git", "-C", str(root), "add", "-A"],
                check=True, capture_output=True, text=True,
            )
            real_subprocess.run(
                ["git", "-C", str(root), "commit", "-q", "-m", "binary"],
                check=True, capture_output=True, text=True,
            )
            code, out, _err = found_module._git(
                root, "show", "HEAD:face.ttf"
            )
            self.assertEqual(code, 0)
            self.assertIsInstance(out, str)


class GhSeamTests(unittest.TestCase):
    """The one gh seam (issue #288): stdout or None, JSON or None,
    and the on-path probe — the drift read's discipline."""

    def test_gh_returns_stdout_on_success(self):
        result = types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertEqual(found_module._gh("api", "repos/x"), "{}")

    def test_gh_none_on_failure_and_on_spawn_error(self):
        result = types.SimpleNamespace(returncode=1, stdout="", stderr="boom")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))
        with mock.patch.object(
            found_module.subprocess, "run", side_effect=OSError("no gh")
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))

    def test_gh_decodes_with_replacement_and_never_raises_on_decode(self):
        # Issue #832: _gh carries the same never-raises contract
        # as _git — replacement decoding at the spawn, and a
        # UnicodeDecodeError escaping anyway still reads as None.
        result = types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ) as run:
            self.assertEqual(found_module._gh("api", "repos/x"), "{}")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")
        with mock.patch.object(
            found_module.subprocess, "run",
            side_effect=UnicodeDecodeError(
                "utf-8", b"\xa4", 0, 1, "invalid start byte"
            ),
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))

    def test_gh_json_parses_and_degrades(self):
        result = types.SimpleNamespace(
            returncode=0, stdout='{"a": 1}', stderr=""
        )
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertEqual(found_module._gh_json("api", "x"), {"a": 1})
        result = types.SimpleNamespace(
            returncode=0, stdout="not json", stderr=""
        )
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertIsNone(found_module._gh_json("api", "x"))

    def test_gh_on_path(self):
        with mock.patch.object(
            found_module.shutil, "which", return_value="/usr/bin/gh"
        ):
            self.assertTrue(found_module._gh_on_path())
        with mock.patch.object(
            found_module.shutil, "which", return_value=None
        ):
            self.assertFalse(found_module._gh_on_path())


if __name__ == "__main__":
    unittest.main()
