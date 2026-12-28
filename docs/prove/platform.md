## The platform sweep: `gameright prove platform`

```
gameright prove platform [--root .] [--case ID] [--list] [--python PATH]
                         [--timeout 900] [--jobs 1] [--out report.json]
```

Runs the cases `design/platform_cases.yaml` declares for the running
platform. The design stands in [prove-platform.md](../../design/prove-platform.md).

```yaml
scope:
  linux: "what the sweep covers on Linux"
  windows: "what the sweep covers on Windows"
  macos: "what the sweep covers on macOS"
cases:
  starter:
    covers: [setup]
    why: "the starter lays down a working tree"
    tests:
      - tests/test_starter.py
    known: ["macos=owner/repo#123"]
  deps:
    covers: [deps]
    why: "the required programs stand"
    run: "{gameright} prove deps --root ."
    judge: result
```

| Setting | Meaning |
| --- | --- |
| `covers`, `why` | Required. The areas the case stands for and its claim. |
| `tests` | Test module paths. A listed suite module leaves the per-change runs. A module outside suite discovery may be named by part: `tests/checks.py::Class`. |
| `run` | A command line, run without a shell. `{python}`, `{gameright}` and `{godot}` resolve on the machine. |
| `judge` | `exit` (default), `result` or `expect`, as in prove cases. |
| `platforms` | Where the case runs. Default: all three. |
| `needs` | Programs the case needs. A missing one makes the case UNRUNNABLE. `godot` is found as GameRight finds it and handed to the case as `GODOT_BIN`. |
| `known` | `<platform>=<owner>/<repo>#<issue>`. Read through `gh`. |
| `timeout` | Seconds for this case. |

Verdicts are PASS, FAIL, KNOWN, UNRUNNABLE and SKIPPED. The sweep
fails on any FAIL or UNRUNNABLE. `--python` names the interpreter
that runs the tree's tests when it differs from GameRight's own.
The `--out` report lists every failing test of each case.

To move a test family into the sweep, add its modules to a case.
