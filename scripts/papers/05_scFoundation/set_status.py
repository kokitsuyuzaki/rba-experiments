"""Update results/05_scFoundation/status.json: python set_status.py key=value ... (value parsed as JSON if possible)."""
import json, sys, datetime
p = '/home/ubuntu/rba-experiments/results/05_scFoundation/status.json'
s = json.load(open(p))
for kv in sys.argv[1:]:
    k, v = kv.split('=', 1)
    try: v = json.loads(v)
    except Exception: pass
    s[k] = v
s['updated'] = datetime.datetime.now().isoformat(timespec='seconds')
json.dump(s, open(p, 'w'), ensure_ascii=False, indent=1)
