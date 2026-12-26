from __future__ import annotations
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


SCRIPT = ROOT / "tools" / "landing-run.py"


HEAD = "1" * 40


MERGE = "2" * 40


def _load():
    spec = importlib.util.spec_from_file_location("landing_run", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pr(merged: bool) -> dict:
    base = {
        "number": 4242, "title": "A landing", "body": "",
        "head": {"sha": HEAD, "ref": "feat/x"},
        "base": {"ref": "main"},
    }
    if merged:
        base.update({"state": "closed", "merged": True,
                     "merged_at": "2026-12-18T00:00:00Z",
                     "merge_commit_sha": MERGE,
                     "mergeable": None, "mergeable_state": "unknown"})
    else:
        base.update({"state": "open", "merged": False,
                     "merge_commit_sha": None,
                     "mergeable": True, "mergeable_state": "clean"})
    return base


def _runs(sha: str, failing: str | None = None) -> dict:
    def run(name, conclusion):
        return {"name": name, "status": "completed",
                "conclusion": conclusion,
                "started_at": "2026-12-18T00:00:00Z",
                "head_sha": sha, "check_suite": {"id": 7}}
    return {"total_count": 2, "check_runs": [
        run("tests", "failure" if failing == "tests" else "success"),
        run("prove", "failure" if failing == "prove" else "success"),
    ]}


FAKE_GH = r'''
import json, os, sys
from datetime import datetime, timezone
argv = sys.argv[1:]
d = os.environ["FAKE_GH_DIR"]
with open(os.path.join(d, "calls.log"), "a", encoding="utf-8") as fh:
    fh.write(" ".join(argv) + "\n")
def load(name):
    with open(os.path.join(d, name), encoding="utf-8") as fh:
        return json.load(fh)
if argv[:1] == ["api"]:
    path = argv[1]
    if "/pulls/" in path:
        merged = os.path.exists(os.path.join(d, "merged.marker"))
        print(json.dumps(load("pr_merged.json" if merged else "pr_open.json")))
    elif "/commits/" in path:
        sha = path.split("/commits/")[1].split("/")[0]
        merge_sha = load("pr_merged.json")["merge_commit_sha"]
        print(json.dumps(load("cr_merge.json" if sha == merge_sha else "cr_head.json")))
    elif path.endswith("/git/refs"):
        kv = {}
        it = iter(argv[2:])
        for tok in it:
            if tok == "-f":
                k, v = next(it).split("=", 1)
                kv[k] = v
        with open(os.path.join(d, "tag.json"), "w", encoding="utf-8") as fh:
            json.dump(kv, fh)
        print(json.dumps({"ref": kv.get("ref"), "object": {"sha": kv.get("sha")}}))
    elif "/git/ref/tags/" in path:
        kv = load("tag.json")
        print(json.dumps({"ref": "refs/tags/x", "object": {"sha": kv.get("sha")}}))
    else:
        print("{}")
    sys.exit(0)
if argv[:2] == ["pr", "merge"]:
    open(os.path.join(d, "merged.marker"), "w").close()
    sys.exit(0)
if argv[:2] == ["workflow", "run"]:
    sys.exit(0)
if argv[:2] == ["run", "list"]:
    if os.environ.get("FAKE_GH_RUNS_MODE") == "old":
        runs = [{"databaseId": 50, "status": "completed",
                 "conclusion": "success", "createdAt": "2020-01-01T00:00:00Z"}]
    else:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        runs = [{"databaseId": 99, "status": "completed",
                 "conclusion": "success", "createdAt": now}]
    print(json.dumps(runs))
    sys.exit(0)
if argv[:2] == ["release", "create"]:
    print("https://example.invalid/releases/v")
    sys.exit(0)
if argv[:2] == ["release", "view"]:
    print(json.dumps({"tagName": argv[2]}))
    sys.exit(0)
sys.exit(1)
'''
