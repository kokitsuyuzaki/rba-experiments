"""Update results/09_scLong/status.json: python set_status.py key=value ... (value parsed as JSON if possible)."""
import json, sys
from datetime import datetime, timezone
p = "/home/ubuntu/rba-experiments/results/09_scLong/status.json"
d = json.load(open(p))
for kv in sys.argv[1:]:
    k, v = kv.split("=", 1)
    try: v = json.loads(v)
    except Exception: pass
    d[k] = v
d["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
