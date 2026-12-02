#!/usr/bin/env bash
# Terminate every pod named factory-* (or all pods with --all), then list what remains.
cd "$(dirname "$0")/../.." || exit 2
exec /opt/sv/bin/python - "$@" <<'PY'
import sys
from factory.cloud import runpod
allp = "--all" in sys.argv
try:
    for p in runpod.list_pods():
        if allp or (p.get("name") or "").startswith("factory-"):
            runpod.terminate(p["id"]); print("terminated", p["id"], p.get("name"))
    left = runpod.list_pods()
except runpod.RunPodError as e:
    sys.exit(f"ERROR: {e}")
print("remaining pods:", [f"{p['id']} {p.get('name')}" for p in left] or "none")
PY
