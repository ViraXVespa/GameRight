#!/usr/bin/env bash
# Session 8 completion-triggered dispatch courier (T1).
# Polls the dispatch registry; when an armed pair's trigger fires, wakes the
# courier worker with the pair's delivery payload. The worker sends the pokes
# and appends the receipts. State lives in ~/hooks/state/; dry runs compute
# the same decision but write no state.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

REGISTRY="/home/hatch/workspace/theoviralogy/session8-dispatch-registry.json"
STATE_DIR="/home/hatch/hooks/state"
STATE="$STATE_DIR/session8-dispatch-courier.json"
mkdir -p "$STATE_DIR"
[ -f "$STATE" ] || echo '{"candidates":{},"wake_emitted":{}}' > "$STATE"

python3 - "$REGISTRY" "$STATE" << 'PYEOF' > /tmp/courier-decision.json
import json, subprocess, sys, os

registry_path, state_path = sys.argv[1], sys.argv[2]
dry = os.environ.get("HATCH_HOOK_DRY_RUN") == "1"
reg = json.load(open(registry_path))
state = json.load(open(state_path))
state.setdefault("candidates", {})
state.setdefault("wake_emitted", {})

fire = None
for pair in reg["pairs"]:
    pid = str(pair["pair"])
    if not pair.get("armed") or pid in state["wake_emitted"]:
        continue
    trig = pair["trigger"]
    if trig["type"] == "git-head":
        out = subprocess.run(
            ["git", "-C", trig["repo"], "rev-parse", trig["branch"]],
            capture_output=True, text=True)
        head = out.stdout.strip()
        if out.returncode != 0 or not head or head == trig["baseline"]:
            state["candidates"].pop(pid, None)
            continue
        cand = state["candidates"].get(pid)
        if cand and cand.get("head") == head:
            cand["polls"] = cand.get("polls", 0) + 1
        else:
            cand = {"head": head, "polls": 1}
            state["candidates"][pid] = cand
        if cand["polls"] >= trig.get("stable_polls", 2):
            fire = {"pair": pair["pair"], "head": head,
                    "input": pair["input"], "recipients": pair["recipients"]}
            state["wake_emitted"][pid] = {"head": head}
            state["candidates"].pop(pid, None)
            break
    elif trig["type"] == "file-exists":
        if os.path.exists(trig["path"]):
            fire = {"pair": pair["pair"], "file": trig["path"],
                    "input": pair["input"], "recipients": pair["recipients"]}
            state["wake_emitted"][pid] = {"file": trig["path"]}
            break

if not dry:
    json.dump(state, open(state_path, "w"), indent=2)

print(json.dumps({"fire": fire}))
PYEOF

FIRE=$(jq -c '.fire' /tmp/courier-decision.json)
if [ "$FIRE" != "null" ]; then
  PAIR=$(jq -r '.pair' <<< "$FIRE")
  wake "Session 8 pair $PAIR successor dispatch: trigger fired" "$FIRE"
else
  silent "no armed pair's trigger has fired"
fi
