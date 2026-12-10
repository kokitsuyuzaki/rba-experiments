"""11 TxPert: aggregate per-condition Pearson-delta tables (run_eval.py) into Fig. 3B / Fig. 11 style summaries,
paired comparisons Additive vs General baseline, and the reported-value (digitised) comparison.
Usage: python -I aggregate.py --runs results/11_TxPert/eval --out results/11_TxPert
"""
import argparse, json
from pathlib import Path
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats

ap = argparse.ArgumentParser(); ap.add_argument("--runs", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args(); out = Path(a.out)
M = ["General", "AS_train", "AR_train", "AS_trainval", "AR_trainval", "ExpRepro_mean"]
tabs = []
for d in sorted(Path(a.runs).glob("norman_*_s*")):
    if not (d / "per_condition.tsv").exists(): continue
    t = pd.read_csv(d / "per_condition.tsv", sep="\t")
    _, variant, s = d.name.split("_"); t["variant"] = variant; t["seed"] = int(s[1:]); tabs.append(t)
T = pd.concat(tabs, ignore_index=True)
T.to_csv(out / "per_condition_all.tsv", sep="\t", index=False)
dbl = T[T.n_genes == 2]
SUBSETS = {  # name -> (row filter, description)
    "overall_all_test": (lambda x: x.n_genes >= 1, "Fig11 Overall = all test conditions incl. unseen singles (= official test_pearson_delta)"),
    "overall_doubles": (lambda x: x.n_genes == 2, "all test doubles (alternative reading of Fig11 Overall)"),
    "seen2_gears": (lambda x: x.subgroup_gears == "combo_seen2", "Fig3B / Fig11 Both: GEARS combo_seen2 definition"),
    "seen2_AS_applicable_train": (lambda x: (x.subgroup_gears == "combo_seen2") & x.AS_applicable_train, "combo_seen2 with both singles actually in train"),
    "seen2_AS_applicable_trainval": (lambda x: (x.subgroup_gears == "combo_seen2") & x.AS_applicable_trainval, "combo_seen2 with both singles in train+val"),
    "seen1_gears": (lambda x: x.subgroup_gears == "combo_seen1", "Fig11 One single seen"),
    "seen0_gears": (lambda x: x.subgroup_gears == "combo_seen0", "Fig11 No single seen"),
    "unseen_single": (lambda x: x.subgroup_gears == "unseen_single", "unseen singles (not part of doubles figs)"),
}
rows = []
for (variant, seed), g in T.groupby(["variant", "seed"]):
    for sn, (f, desc) in SUBSETS.items():
        x = g[f(g)]
        r = {"variant": variant, "seed": seed, "subset": sn, "n_conditions": len(x),
             "n_AS_applicable_train": int(x.AS_applicable_train.sum()), "n_AR_estimable_train": int(x.AR_estimable_train.sum()),
             "n_AS_applicable_trainval": int(x.AS_applicable_trainval.sum()), "n_AR_estimable_trainval": int(x.AR_estimable_trainval.sum()),
             "general_all_local": int((x.general_mode == x.n_genes.astype(str) + "/" + x.n_genes.astype(str) + "_local").sum())}
        for m in M:
            r[m] = x[m].mean() if x[m].notna().all() and len(x) else np.nan  # NaN if method not applicable to every condition
            r[m + "_n_nonNA"] = int(x[m].notna().sum())
        rows.append(r)
S = pd.DataFrame(rows); S.to_csv(out / "subset_summary_by_seed.tsv", sep="\t", index=False)
agg = S.groupby(["variant", "subset"]).agg({**{m: ["mean", "std"] for m in M}, "n_conditions": ["mean", "min", "max"],
                                             "n_AS_applicable_train": ["mean", "min", "max"]})
agg.columns = ["_".join(c) for c in agg.columns]; agg.reset_index().to_csv(out / "subset_summary.tsv", sep="\t", index=False)

# paired differences on the applicable subset (same conditions for both methods)
rng = np.random.default_rng(0); P = []
for variant in T.variant.unique():
    for sn in ["seen2_AS_applicable_train", "seen2_AS_applicable_trainval"]:
        f = SUBSETS[sn][0]; scope = "train" if sn.endswith("_train") else "trainval"
        for A, B in [(f"AS_{scope}", "General"), (f"AR_{scope}", "General"), (f"AS_{scope}", f"AR_{scope}")]:
            per_seed = []
            for seed, g in T[T.variant == variant].groupby("seed"):
                x = g[f(g)].dropna(subset=[A, B]); dlt = (x[A] - x[B]).to_numpy()
                bs = [rng.choice(dlt, len(dlt)).mean() for _ in range(10000)] if len(dlt) > 1 else [np.nan]
                per_seed.append(dlt.mean())
                P.append({"variant": variant, "subset": sn, "A": A, "B": B, "seed": seed, "n": len(dlt), "mean_diff": dlt.mean(),
                          "boot_lo": np.percentile(bs, 2.5), "boot_hi": np.percentile(bs, 97.5),
                          "max_abs_diff": np.abs(dlt).max() if len(dlt) else np.nan})
            ps = np.array(per_seed); tq = stats.t.ppf(0.975, len(ps) - 1)
            P.append({"variant": variant, "subset": sn, "A": A, "B": B, "seed": "splits_1-5", "n": len(ps), "mean_diff": ps.mean(),
                      "boot_lo": ps.mean() - tq * ps.std(ddof=1) / np.sqrt(len(ps)), "boot_hi": ps.mean() + tq * ps.std(ddof=1) / np.sqrt(len(ps)),
                      "max_abs_diff": np.nan})
pd.DataFrame(P).to_csv(out / "paired_differences.tsv", sep="\t", index=False)
print(agg.reset_index().to_string())
print(pd.DataFrame(P).query("seed=='splits_1-5'").to_string())
