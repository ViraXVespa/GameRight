"""The hitch form (issue #1360, carried from the demo's
tools/lib/perf/hitch_sink.py).

One small server does two jobs for the web legs: it serves the
export site (a run's site folder changes per export, so a
fresh folder is a fresh service-worker scope), and it takes
the running game's hitch rows — POSTed as one JSON object to
the declaration's hitch path — appending each to the run's
JSONL file tagged with the standing run's name, so several
runs sharing a sink never mix. `rows(root, run)` reads one
run's rows back, which is how the frame web leg waits for the
game's own bench row before it calls the run done.

Run it as a module (the frame form starts it this way):
  python -m gameright.godot.bench.hitch <site_dir> <port> <log_dir> <hitch_path>
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RUN = "run1"
LOCK = threading.Lock()


def rows(log_root: Path, run: str) -> list[dict]:
    path = log_root / "hitch.jsonl"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("wp_run") == run:
            out.append(row)
    return out


def make_server(site: Path, port: int, log_root: Path, hitch_path: str) -> ThreadingHTTPServer:
    log_root.mkdir(parents=True, exist_ok=True)
    sink_file = log_root / "hitch.jsonl"

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(site), **kw)

        def log_message(self, *a):
            pass

        def do_POST(self):
            if self.path.split("?")[0] != hitch_path:
                self.send_response(404)
                self.end_headers()
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                row = json.loads(self.rfile.read(n) or b"{}")
                if isinstance(row, dict):
                    row["wp_run"] = RUN
                    with LOCK:
                        with open(sink_file, "a", encoding="utf-8") as f:
                            f.write(json.dumps(row, sort_keys=True) + "\n")
            except (ValueError, OSError):
                pass
            self.send_response(204)
            self.end_headers()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(site: Path, port: int, log_root: Path, hitch_path: str) -> None:
    make_server(site, port, log_root, hitch_path).serve_forever()


def main(argv: list[str]) -> int:
    site, port, log_root, hitch_path = Path(argv[1]), int(argv[2]), Path(argv[3]), argv[4]
    serve(site, port, log_root, hitch_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
