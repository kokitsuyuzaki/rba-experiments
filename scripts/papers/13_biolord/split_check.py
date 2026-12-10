"""Compare the regenerated GEARS(aa1e003) simulation splits (13_biolord processed dir) with
(a) the split{s}/subgroup{s} columns stored in figshare norman2019_biolord.h5ad and
(b) the Phase 1 cell-gears 0.1.2 splits. Writes results/13_biolord/split_check.tsv and split_counts.tsv."""
import pickle
import sys

import pandas as pd

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts/papers/13_biolord")
import analysis as A  # noqa: E402

NEW = "/data/rba/processed/13_biolord/gears_data/norman2019/splits/norman2019_simulation_{s}_0.75{x}.pkl"
P1 = "/data/rba/processed/phase1_gears_split_cellgears0.1.2/splits/norman_simulation_{s}_0.75{x}.pkl"
RES = "/home/ubuntu/rba-experiments/results/13_biolord/"


def load(p):
    with open(p, "rb") as f:
        return pickle.load(f)  # files written by GEARS in our own runs


a, cond, _ = A.load_data()
rows, counts = [], []
rename = {"train": "train", "val": "test", "test": "ood"}
for s in range(1, 6):
    sets_fs, sub_fs = A.split_sets(a, s)
    new, newsub = load(NEW.format(s=s, x="")), load(NEW.format(s=s, x="_subgroup"))["test_subgroup"]
    p1, p1sub = load(P1.format(s=s, x="")), load(P1.format(s=s, x="_subgroup"))["test_subgroup"]
    present = set(cond)
    for k in ["train", "val", "test"]:
        n_new = set(new[k]) & present  # GEARS split lists contain only GO-filtered conditions anyway
        rows.append({"seed": s, "set": k, "n_new": len(set(new[k])), "n_figshare": len(sets_fs[rename[k]]),
                     "new_eq_figshare": set(new[k]) == set(sets_fs[rename[k]]),
                     "n_phase1_0.1.2": len(set(p1[k])), "new_eq_phase1": set(new[k]) == set(p1[k])})
    for g in A.SUBGROUPS:
        rows.append({"seed": s, "set": g, "n_new": len(newsub[g]), "n_figshare": len(sub_fs[g]),
                     "new_eq_figshare": set(newsub[g]) == set(sub_fs[g]),
                     "n_phase1_0.1.2": len(p1sub[g]), "new_eq_phase1": set(newsub[g]) == set(p1sub[g])})
    o = a.obs[f"split{s}"].astype(str)
    counts.append({"seed": s, **{f"cells_{k}": int((o == k).sum()) for k in ["train", "test", "ood"]}})
df = pd.DataFrame(rows)
df.to_csv(RES + "split_check.tsv", sep="\t", index=False)
pd.DataFrame(counts).to_csv(RES + "split_cell_counts.tsv", sep="\t", index=False)
print(df.to_string())
print(pd.DataFrame(counts))
print("ALL EQUAL figshare:", df.new_eq_figshare.all(), " phase1:", df.new_eq_phase1.all())
