"""3 training seeds ([PS] config, seeds 0,1,2; split seed 1 fixed): reproduced subgroup means (mean, min, max over seeds) vs
reported, and paired comparison with the additive models using the per-condition SEED MEAN of SC-MAMBA2 (experiment_plan
§7.2: average seeds within the split, then condition-level paired bootstrap 10,000 + gene-cluster bootstrap).
Per-seed deltas are also listed. Usage: python aggregate_seeds.py <results dir> <label1> <label2> ..."""
import sys, numpy as np, pandas as pd
R, labs = sys.argv[1], sys.argv[2:]
rep = pd.read_csv(f"{R}/fig4a_reported_values.tsv", sep="\t")
allrep = rep.set_index(["panel", "metric", "method"]).value
per = pd.concat([pd.read_csv(f"{R}/reproduced_per_condition_{l}.tsv", sep="\t").assign(seed=l) for l in labs])
sm = per.groupby(["seed", "subgroup"])[["pearson_delta", "pearson_delta_de"]].mean()
rows = []
for l in labs:
    s = sm.loc[l]; s.loc["Average"] = s.mean()
    for p in s.index:
        for m in s.columns: rows.append({"seed": l, "panel": p, "metric": m, "value": s.loc[p, m]})
bys = pd.DataFrame(rows)
out = []
for (p, m), g in bys.groupby(["panel", "metric"]):
    r = allrep[(p, m, "SC-MAMBA2")]; mu = g.value.mean()
    others = rep[(rep.panel == p) & (rep.metric == m) & (rep.method != "SC-MAMBA2")].value
    out.append({"panel": p, "metric": m, "reported": r, "seed_mean": mu, "seed_min": g.value.min(), "seed_max": g.value.max(),
                "seed_sd": g.value.std(ddof=1), "n_seeds": len(g), "abs_diff": mu - r, "rel_diff": (mu - r) / abs(r),
                "reported_in_seed_range": g.value.min() <= r <= g.value.max(),
                "rank_seed_mean_among_reported": 1 + int((others > mu).sum()), "rank_reported": 1 + int((others > r).sum()),
                "max_seed_rank_best": 1 + int((others > g.value.max()).sum())})
t = pd.DataFrame(out); t.to_csv(f"{R}/repro_vs_reported_3seeds.tsv", sep="\t", index=False); print(t.round(4).to_string())
bys.to_csv(f"{R}/reproduced_subgroup_means_by_seed.tsv", sep="\t", index=False)
cm = per.groupby(["condition", "subgroup"])[["pearson_delta", "pearson_delta_de"]].mean().reset_index()
cm.to_csv(f"{R}/reproduced_per_condition_seedmean.tsv", sep="\t", index=False)
add = pd.read_csv(f"{R}/additive/additive_per_condition.tsv", sep="\t")
rng = np.random.default_rng(1); res = []
for (scope, meth), g in add.groupby(["info_scope", "method"]):
    m = g.merge(cm, on="condition", suffixes=("_add", "_A"))
    genes = sorted({x for c in m.condition for x in c.split("+") if x != "ctrl"})
    for met in ("pearson_delta", "pearson_delta_de"):
        d = (m[f"{met}_A"] - m[f"{met}_add"]).to_numpy(); bs = rng.choice(d, (10000, len(d))).mean(1); gc = []
        for _ in range(10000):
            draw = pd.Series(rng.choice(genes, len(genes))).value_counts()
            w = np.array([np.prod([draw.get(x, 0) for x in c.split("+") if x != "ctrl"]) for c in m.condition], float)
            if w.sum() > 0: gc.append((w * d).sum() / w.sum())
        ps = {}
        for l in labs:
            pl = per[per.seed == l].merge(g, on="condition", suffixes=("_A", "_add"))
            ps[l] = (pl[f"{met}_A"] - pl[f"{met}_add"]).mean()
        res.append({"info_scope": scope, "additive_model": meth, "metric": met, "subgroup": "Seen2", "n_applicable": len(d),
                    "M_A_seedmean": m[f"{met}_A"].mean(), "M_D": m[f"{met}_add"].mean(), "delta": d.mean(),
                    "ci_low": np.quantile(bs, .025), "ci_high": np.quantile(bs, .975), "gc_ci_low": np.quantile(gc, .025),
                    "gc_ci_high": np.quantile(gc, .975), **{f"delta_{l}": v for l, v in ps.items()}})
o = pd.DataFrame(res); o.to_csv(f"{R}/paired_comparison_3seeds.tsv", sep="\t", index=False); print(o.round(4).to_string())
