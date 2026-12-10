"""Safely inspect GeneCompass GEARS config pickle (no code execution: torch/other classes replaced by stubs)."""
import pickle, sys, json, collections

class Stub:
    def __init__(self, name): self.name = name
    def __call__(self, *a, **k): return ('<%s>' % self.name, [x if isinstance(x,(int,float,str,tuple)) else type(x).__name__ for x in a[:4]])
    def __repr__(self): return '<stub %s>' % self.name

class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module == 'collections' and name == 'OrderedDict':
            return collections.OrderedDict
        return Stub(f'{module}.{name}')
    def persistent_load(self, pid):
        return ('<persistent>', str(pid)[:80])

cfg = SafeUnpickler(open(sys.argv[1], 'rb')).load()
out = {}
for k, v in cfg.items():
    if isinstance(v, list):
        out[k] = {'len': len(v), 'head': v[:10], 'tail': v[-5:]}
    else:
        out[k] = v if isinstance(v, (int, float, str, bool, type(None))) else repr(v)[:200]
print(json.dumps(out, indent=1, default=str))
if len(sys.argv) > 2:
    json.dump({k: v for k, v in cfg.items() if isinstance(v, list)}, open(sys.argv[2], 'w'))
