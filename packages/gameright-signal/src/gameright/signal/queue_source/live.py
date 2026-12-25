from __future__ import annotations
import json
import subprocess
import time
from ..queue_model import (
    JobRecord, QueueConfig, QueueReadError, ResultRecord, SECTIONS,
    QueueSnapshot, StagedEntry, epoch_of)
from .snapshots import QueueSource, snapshot_from_state
from .powershell import decode_host_output, live_ps, watch_ps


class LiveQueueSource(QueueSource):
    """Reads the real queue on the deployment's queue host over
    SSH (the same route and config the queue client itself uses).
    The host, the queue directory, and the ssh client config are
    the deployment's declared facts (QueueConfig); undeclared,
    the source cannot read and says so \u2014 a failed read, never a
    silent empty queue."""

    def __init__(self, config: QueueConfig | None = None,
                 clock=None, runner=None):
        self._config = config or QueueConfig()
        self._clock = clock or time.time
        self._runner = runner or subprocess.run

    def _run_ps(self, script: str) -> dict:
        """One EncodedCommand read over the deployment's ssh
        route — one command string, as the queue client's own
        route passes it, the script riding as an EncodedCommand
        so no quoting between here and PowerShell can mangle it.
        Returns the parsed JSON document; a failed or unparseable
        read raises QueueReadError."""
        config = self._config
        import base64
        encoded = base64.b64encode(
            script.encode("utf-16le")).decode("ascii")
        cmd = ["ssh"]
        if config.ssh_config:
            cmd += ["-F", config.ssh_config]
        cmd += [config.host,
                f"powershell -NoProfile -EncodedCommand {encoded}"]
        try:
            proc = self._runner(cmd, capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError,
                UnicodeDecodeError) as exc:
            # A decode error is a failed read in the read error's
            # named form, never a raw exception past the adapter
            # (GR #1706: the strict text-mode decode's
            # UnicodeDecodeError escaped both wraps and killed
            # the poll loop's derivation for a day).
            raise QueueReadError(f"ssh to {config.host} failed: {exc}")
        if proc.returncode != 0:
            raise QueueReadError(
                f"queue read on {config.host} exited {proc.returncode}: "
                f"{decode_host_output(proc.stderr).strip()[:200]}")
        text = decode_host_output(proc.stdout).lstrip("﻿")
        start = text.find("{")
        if start < 0:
            raise QueueReadError("queue read carried no JSON document")
        try:
            return json.loads(text[start:])
        except json.JSONDecodeError as exc:
            raise QueueReadError(f"queue read was not JSON: {exc}")

    def _read_watch(self):
        """(record, ok): the watcher's lock record from its own
        read. A failed read is (None, False) — the watch section
        degrades and the adapter freezes its last good record;
        a failed watch read never fails the queue read and never
        fabricates a tenancy."""
        try:
            record = self._run_ps(watch_ps(self._config.watch_lock_path))
        except QueueReadError:
            return None, False
        if not isinstance(record, dict) or "live" not in record:
            return None, False
        return record, True

    def snapshot(self) -> QueueSnapshot:
        config = self._config
        if not config.host or not config.queue_dir:
            raise QueueReadError(
                "the live queue source has no deployment "
                "configuration: QueueConfig.host and "
                "QueueConfig.queue_dir must be declared")
        blob = self._run_ps(live_ps(config.queue_dir))
        state = {"pending": [], "running": [], "done": [],
                 "staged": blob.get("staged") or [],
                 "pending_cpu": [], "running_cpu": [],
                 "chain_routes": blob.get("chain_routes") or {},
                 "sections": blob.get("sections") or {}}
        if config.watch_lock_path:
            watch, watch_ok = self._read_watch()
            state["watch"] = watch
            sections = dict(state["sections"])
            sections["watch"] = watch_ok
            state["sections"] = sections
        for item in blob.get("pending") or []:
            state["pending"].append(item["job"])
        for item in blob.get("running") or []:
            job = dict(item["job"])
            # The running job file's creation time on the host is
            # the start evidence (see queue_adapter's docstring).
            job.setdefault("started_at", item.get("file_created"))
            state["running"].append(job)
        for item in blob.get("pending_cpu") or []:
            state["pending_cpu"].append(item["job"])
        for item in blob.get("running_cpu") or []:
            job = dict(item["job"])
            job.setdefault("started_at", item.get("file_created"))
            state["running_cpu"].append(job)
        for pair in blob.get("done") or []:
            state["done"].append({"job": pair.get("job"),
                                  "result": pair.get("result") or {}})
        return snapshot_from_state(state, self._clock())
