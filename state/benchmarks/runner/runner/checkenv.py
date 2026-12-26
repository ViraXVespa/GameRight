from __future__ import annotations
import json
import shlex
import shutil
import subprocess
from pathlib import Path
import mcpprobe
from .subjects import _inside, fail, parse_version, run_env_dir, subject_expected_version


def cmd_check_env(args) -> int:
    cli = shutil.which("gameright")
    subject = getattr(args, "subject", None)
    if args.arm == "without":
        if cli:
            # The symmetric topology assertion: the WITHOUT arm's CLI
            # must not resolve into a run environment. Any other CLI
            # on PATH is contamination too (Environment control: the
            # WITHOUT column's CLI is absent, not merely elsewhere).
            if subject:
                run_env = run_env_dir(args.work_root, subject)
                if run_env.is_dir() and _inside(
                        Path(cli).resolve(), run_env.resolve()):
                    return fail(
                        f"WITHOUT arm contaminated: the gameright CLI "
                        f"on PATH at {cli} resolves into the run "
                        f"environment at {run_env} — WITHOUT cells are "
                        "dispatched without the run environment "
                        "activated, on the machine's plain environment")
            return fail(f"WITHOUT arm contaminated: gameright CLI on PATH "
                        f"at {cli}")
        print("check-env: CLI absent — OK for WITHOUT")
        print("check-env: MANUAL — assert no GameRight MCP server is "
              "configured or connected in the run environment, then record "
              "--env-cli absent --env-mcp absent")
        return 0
    # The with arms verify the topology the protocol claims (issue
    # #568): the CLI on PATH resolves — through any symlinks — into
    # the run's own environment, and answers with the pinned version.
    # Both facts are per-run, so the run's subject is not optional
    # information: without it there is no run environment to verify
    # against, and presence alone proved nothing (Trace R).
    if not subject:
        return fail(f"{args.arm} arm: no --subject given — check-env "
                    "verifies the run's own environment, and a run "
                    "belongs to a subject; name it with --subject "
                    "<subject-id> so check-env can find the run "
                    "environment (benchmarks/work/<subject-id>/run-env/) "
                    "and the subject's pinned version")
    expected = (getattr(args, "expected_version", None)
                or subject_expected_version(subject))
    if not expected:
        return fail(f"{args.arm} arm: subject '{subject}' pins no "
                    "expected GameRight version in its record — "
                    "check-env cannot verify the version half of the "
                    "topology; pin the version in the subject record "
                    "or name it with --expected-version")
    if not cli:
        return fail(f"{args.arm} arm: gameright CLI not on PATH — install "
                    "from PyPI at the pinned version first")
    run_env = run_env_dir(args.work_root, subject)
    if not run_env.is_dir():
        return fail(f"{args.arm} arm: no run environment at {run_env} — "
                    "the hub creates the run environment at run setup "
                    "(README: The install topology); a gameright CLI "
                    "found anywhere else belongs to no run, and "
                    "check-env verifies the run's own install only")
    resolved = Path(cli).resolve()
    run_env_resolved = run_env.resolve()
    if not _inside(resolved, run_env_resolved):
        return fail(f"{args.arm} arm: the gameright CLI on PATH at {cli} "
                    f"resolves to {resolved}, outside the run's own "
                    f"environment at {run_env} — a CLI resolving to a "
                    "sibling environment, a system install, or a dev "
                    "checkout fails check-env exactly as a dead MCP "
                    "surface does; repair the environment and re-check "
                    "before the job prompt is given")
    version_text = subprocess.run(
        [cli, "--version"], capture_output=True, text=True
    ).stdout.strip()
    version = parse_version(version_text)
    if version is None:
        return fail(f"{args.arm} arm: the gameright CLI at {resolved} "
                    f"answers --version with no readable version "
                    f"({version_text or 'no output'}) — check-env cannot "
                    "verify it against the pinned version")
    if version != expected:
        return fail(f"{args.arm} arm: the gameright CLI at {resolved} "
                    f"answers with version {version}, but the run for "
                    f"subject '{subject}' pins {expected} — install "
                    "from PyPI at the pinned version into the run "
                    "environment and re-check")
    print(f"check-env: CLI present ({version_text or version}) at "
          f"{resolved} — inside the run's own environment ({run_env}), "
          f"at the pinned version {expected} — OK for {args.arm}")
    # The MCP half is evidence, not assertion (issue #480): probe the
    # configured server — attach, read the catalog, dispatch a call —
    # and print the bundle the recorder accepts, so a verified row is
    # recorded from this output, not from the operator's word.
    if args.mcp_server:
        server_cmd = shlex.split(args.mcp_server)
    else:
        server_cmd = [cli, "doc", "mcp"]
    try:
        evidence = mcpprobe.probe_mcp(server_cmd)
    except mcpprobe.ProbeError as exc:
        return fail(
            f"{args.arm} arm: MCP surface NOT verified — {exc}. "
            "A run on an unverified surface is invalid and is "
            "re-run, not recorded; fix the attach and re-check "
            "BEFORE the job prompt is given")
    print(f"check-env: MCP evidence — server: "
          f"{evidence['server_command']} "
          f"({evidence['server_name']} {evidence['server_version']}, "
          f"protocol {evidence['protocol_version']})")
    call_name = evidence['call_tool']
    if evidence.get('call_op'):
        call_name += f" (op {evidence['call_op']})"
    print(f"check-env: MCP evidence — catalog: "
          f"{evidence['catalog_count']} tools discoverable "
          f"(surface: {evidence['surface_shape']}), "
          f"{call_name} among them")
    print(f"check-env: MCP evidence — call: {call_name} "
          f"{json.dumps(evidence['call_arguments'])} -> "
          f"{evidence['call_result']} "
          f"(sha256 {evidence['call_result_sha256'][:12]}…, "
          f"{evidence['call_result_bytes']} bytes)")
    bundle = json.dumps(evidence, sort_keys=True)
    print(f"check-env: MCP evidence JSON: {bundle}")
    print(f"check-env: MCP verified (mechanism: "
          f"{evidence['mechanism']}) — record --env-cli present "
          f"--env-mcp verified --env-mcp-mechanism "
          f"\"{evidence['mechanism']}\" --env-mcp-evidence '{bundle}'")
    return 0
