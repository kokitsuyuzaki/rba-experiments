"""11 TxPert: regenerate the GEARS 'simulation' split of GEARS-Norman (TxPert §4.2.1: "pre-defined splits were
loaded from the GEARS setup"). Env rba-gears-split (cell-gears 0.1.2). Unmodified PertData.prepare_split;
data loading + GO filter as in PertData.load() (reuses scripts/gears_split_check.load_like_gears; cell graphs not built).
Writes split pkls under <data>/norman/splits (paper-specific dir, raw files are symlinks) and a JSON summary.
Usage: python -I make_gears_split.py --data /data/rba/processed/11_TxPert/gears_data --out <results dir>
"""
import argparse, json, hashlib, sys
from pathlib import Path
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")
from gears_split_check import load_like_gears, cond_type  # noqa: E402
import gears  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--seeds", default="1,2,3,4,5")
a = ap.parse_args()
pdat, n_raw, removed = load_like_gears(a.data)
summ = {"cell_gears_version": getattr(gears, "__version__", "unknown"), "n_cells_raw": n_raw,
        "n_cells_after_go_filter": int(pdat.adata.n_obs), "removed_by_go_filter": removed, "seeds": {}}
for s in [int(x) for x in a.seeds.split(",")]:
    pdat.prepare_split(split="simulation", seed=s)
    sp = Path(pdat.dataset_path) / "splits"
    files = sorted(sp.glob(f"norman_simulation_{s}_0.75*.pkl"))
    summ["seeds"][s] = {
        "files": {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in files},
        "n": {k: {t: sum(cond_type(c) == t for c in v) for t in ["single", "combo2", "ctrl"]}
              for k, v in pdat.set2conditions.items()},
        "subgroup_n": {k: len(v) for k, v in pdat.subgroup["test_subgroup"].items()},
    }
Path(a.out).mkdir(parents=True, exist_ok=True)
(Path(a.out) / "gears_split_summary.json").write_text(json.dumps(summ, indent=1))
print(json.dumps(summ, indent=1))
