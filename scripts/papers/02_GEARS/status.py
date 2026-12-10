"""Update results/02_GEARS/status.json: python status.py key=value ... (JSON values allowed)."""
import json, sys, datetime
from pathlib import Path
P = Path(__file__).resolve().parents[3] / "results/02_GEARS/status.json"
s = json.loads(P.read_text())
for kv in sys.argv[1:]:
    k, v = kv.split("=", 1)
    try:
        v = json.loads(v)
    except Exception:
        pass
    s[k] = v
s["updated"] = datetime.datetime.now().isoformat(timespec="seconds")
P.write_text(json.dumps(s, ensure_ascii=False, indent=1))
