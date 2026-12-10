"""Per-condition test metrics of a finished scLong run from its recorded predictions (-record_pred),
using the ORIGINAL evaluation functions on (pred mean, truth mean) per condition.
Cell order = test loader order (shuffle=False): set2conditions['test'] order x cells per condition in cell_graphs.pkl.
Usage: python eval_preds.py <rep> ; output results/09_scLong/scLong_runs/rep<rep>_per_condition.tsv"""
import sys, glob, re, pickle, numpy as np, pandas as pd, scipy.sparse as sp
sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts/papers/09_scLong")
sys.path.insert(0, "/data/rba/runs/09_scLong/src/scLong"); sys.path.insert(0, "/data/rba/runs/09_scLong/src/scLong/GEARS")
from split_and_baselines import evaluate_means, load_adata, cond_means, SUB
rep = sys.argv[1]
D = "/data/rba/processed/09_scLong/data/norman"
s2c = pickle.load(open(f"{D}/splits/norman_simulation_1_0.75.pkl", "rb")); sub = pickle.load(open(f"{D}/splits/norman_simulation_1_0.75_subgroup.pkl", "rb"))
cg = pickle.load(open(f"{D}/data_pyg/cell_graphs.pkl", "rb"))
labels = np.concatenate([[c] * len(cg[c]) for c in s2c["test"]]); del cg
files = sorted(glob.glob(f"/data/rba/runs/09_scLong/rep{rep}/result_process/preds/scLong_rep{rep}/b*_*.npz"),
               key=lambda f: int(re.search(r"/b(\d+)_", f).group(1)))
adata = load_adata(); G = adata.n_vars
preds = []
for f in files:
    B = int(re.search(r"_(\d+)\.npz", f).group(1))
    m = sp.load_npz(f).toarray().reshape(B, -1, 3)
    preds.append(m[:, :G, 1])
P = np.concatenate(preds); assert len(P) == len(labels), (len(P), len(labels))
pm = pd.DataFrame(P).groupby(labels).mean(); pm.columns = adata.var_names
means, _ = cond_means(adata)
grp = {c: SUB[k] for k, v in sub["test_subgroup"].items() for c in v}
ev = evaluate_means(adata, pm, means, list(pm.index)); ev["subgroup"] = ev.condition.map(grp); ev["rep"] = rep
import os; os.makedirs("/home/ubuntu/rba-experiments/results/09_scLong/scLong_runs", exist_ok=True)
ev.to_csv(f"/home/ubuntu/rba-experiments/results/09_scLong/scLong_runs/rep{rep}_per_condition.tsv", sep="\t", index=False)
print(ev.groupby("subgroup")[["mse_top20_de_non_dropout", "pearson_delta_top20_de_non_dropout"]].mean())
