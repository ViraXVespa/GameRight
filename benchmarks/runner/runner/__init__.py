#!/usr/bin/env python3
"""Benchmark runner mechanics: clone, prepare, snapshot, verify.

Automates only the mechanical steps of the benchmark protocol (see
../README.md). Dispatching agents and reading their token usage are hub
steps and are deliberately not faked here.

Work area: the suite is self-contained with this repo (the owner's
architecture ruling, 2026-12-13: "all of this benchmark stuff should be
specific to the GameRight repo"). Golden setup snapshots, subject trees,
run state, and the scorer-side key custody live in the repo-defined work
area, benchmarks/work/ under the repo root — never committed (gitignored),
and never scattered across a machine's home directories. The subject game
is still never committed here (fetch-don't-vendor); it lives in the work
area as state, not in the tree as content.
Default work root: <repo root>/benchmarks/work, derived from this file's
location so any clone on any machine resolves its own; override with
--work-root or $GAMERIGHT_BENCH_WORK (a deliberate override is named
configuration, not sprawl).

Commands:
  clone          --subject S --dest DIR     pristine clone at the pinned commit
  prepare        --subject S --arm A [--dest DIR]
                                            a fresh starting tree for one run:
                                            without = pristine clone;
                                            with-simple/with-full = copy of the
                                            tier's golden snapshot. Default
                                            dest is the fixed run-tree path
                                            the job prompt names.
  snapshot-setup --subject S --tier T --from DIR [--arena-path P]
                                            record a setup session's tree as
                                            the tier's golden snapshot
  verify         --subject S [--tier T]     check golden snapshots against the
                                            setup manifest's basics
  check-env      --subject S --arm A        the per-arm environment check
                                            (README: Environment control):
                                            the CLI half — for the with
                                            arms including the topology
                                            assertions (the PATH CLI
                                            resolves into the run's own
                                            environment and answers with
                                            the subject's pinned version),
                                            and the MCP attach evidence,
                                            produced by probing the server
                                            (mcpprobe.py) — never a manual
                                            assertion
"""
from __future__ import annotations
import os
import shutil
import mcpprobe
from .checkenv import cmd_check_env  # noqa: F401
from .cli import main  # noqa: F401
from .clone import (
    clone_at_pin,  # noqa: F401
    cmd_clone,  # noqa: F401
    cmd_prepare,  # noqa: F401
    cmd_snapshot_setup,  # noqa: F401
    cmd_verify,  # noqa: F401
    golden_dir,  # noqa: F401
    snapshot_record_path,  # noqa: F401
)
from .subjects import (
    ARMS,  # noqa: F401
    ARM_TO_TIER,  # noqa: F401
    CLONE_SUBJECTS,  # noqa: F401
    SUBJECTS,  # noqa: F401
    TIERS,  # noqa: F401
    default_work_root,  # noqa: F401
    fail,  # noqa: F401
    parse_version,  # noqa: F401
    run_env_dir,  # noqa: F401
    subject_expected_version,  # noqa: F401
)
