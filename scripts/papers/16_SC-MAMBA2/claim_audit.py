"""Reproduced SC-MAMBA2 values per subgroup + paired comparison with the additive models on the applicable conditions
(experiment_plan v0.3 §7.2: one split -> condition-level paired bootstrap 10,000 + gene-cluster bootstrap as sensitivity).
Usage: python claim_audit.py <run save_dir> <results dir> <label>"""
import pickle, sys, numpy as np, pandas as pd
RUN, R, LAB = sys.argv[1], sys.argv[2], sys.argv[3]
dr = pickle.load(open(f"{RUN}/deeper_res.pkl", "rb"))
sub = pickle.load(open(f"{RUN}/subgroup.pkl", "rb"))["test_subgroup"]
SG = {"combo_seen0": "Seen0", "combo_seen1": "Seen1", "combo_seen2": "Seen2", "unseen_single": "Single Unseen"}
rows = [{"method": f"SC-MAMBA2 (RBA {LAB})", "condition": c, "subgroup": SG[k], "pearson_delta": dr[c]["pearson_delta"],
         "pearson_delta_de": dr[c]["pearson_delta_de"]} for k, v in sub.items() for c in v]
rep = pd.DataFrame(rows); rep.to_csv(f"{R}/reproduced_per_condition_{LAB}.tsv", sep="\t", index=False)
means = rep.groupby("subgroup")[["pearson_delta", "pearson_delta_de"]].mean()
means.loc["Average"] = means.mean()          # equal-weight mean of 4 subgroup means ([DDP] overall_average_)
means.to_csv(f"{R}/reproduced_subgroup_means_{LAB}.tsv", sep="\t"); print(means.round(4))
add = pd.read_csv(f"{R}/additive/additive_per_condition.tsv", sep="\t")
rng = np.random.default_rng(1)
out = []
for (scope, meth), g in add.groupby(["info_scope", "method"]):
    m = g.merge(rep, on="condition", suffixes=("_add", "_A"))
    genes = sorted({x for c in m.condition for x in c.split("+") if x != "ctrl"})
    for met in ("pearson_delta", "pearson_delta_de"):
        d = (m[f"{met}_A"] - m[f"{met}_add"]).to_numpy()
        bs = rng.choice(d, (10000, len(d))).mean(1)
        # gene-cluster bootstrap: resample genes; keep conditions whose genes were all drawn, weighted by multiplicity
        gc = []
        for _ in range(10000):
            draw = pd.Series(rng.choice(genes, len(genes))).value_counts()
            w = np.array([np.prod([draw.get(x, 0) for x in c.split("+") if x != "ctrl"]) for c in m.condition], float)
            if w.sum() > 0: gc.append((w * d).sum() / w.sum())
        out.append({"info_scope": scope, "additive_model": meth, "metric": met, "subgroup": "Seen2", "n_applicable": len(d),
                    "M_A": m[f"{met}_A"].mean(), "M_D": m[f"{met}_add"].mean(), "delta": d.mean(),
                    "ci_low": np.quantile(bs, .025), "ci_high": np.quantile(bs, .975),
                    "gc_ci_low": np.quantile(gc, .025), "gc_ci_high": np.quantile(gc, .975), "n_gc_valid": len(gc)})
o = pd.DataFrame(out); o.to_csv(f"{R}/paired_comparison_{LAB}.tsv", sep="\t", index=False); print(o.round(4).to_string())
