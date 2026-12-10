"""02 GEARS — aggregate reproduction + Baseline Audit (CPU). Called from notebooks/02_GEARS.ipynb.

Inputs : /data/rba/runs/02_GEARS/{gears,no_perturb}_seed{s}/  (run_gears.py)
         results/02_GEARS/additive/seed{s}_{train,trainval}_metrics.tsv (additive.py)
Outputs: results/02_GEARS/*.tsv and figures/
Uncertainty (experiment_plan §7.2): seeds 1-5 are 5 different splits (each also a different training run), so the
unit is the per-split mean difference Δ_s; 95% t-interval over the 5 splits (df=4). Splits share test conditions.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = Path("/data/rba/runs/02_GEARS")
RES = REPO / "results/02_GEARS"
SEEDS = [1, 2, 3, 4, 5]
SUB_LABEL = {"combo_seen2": "0/2 unseen", "combo_seen1": "1/2 unseen", "combo_seen0": "2/2 unseen",
             "unseen_single": "1/1 unseen"}
METRICS = ["mse_top20_de_non_dropout", "pearson_delta", "frac_opposite_direction_top20_non_dropout", "mse_de",
           "pearson_delta_top20_de_non_dropout"]
HIGHER_BETTER = {"pearson_delta": True, "pearson_delta_top20_de_non_dropout": True}

# Fig. 2f, read visually from the published PNG (y axis 1.0 at px 696, 0.2 at px 1003 in a 2100-px-wide rendering;
# reading uncertainty about ±0.01). Relative improvements printed in the figure: -32.4 / -47.2 / -53.8 % vs CPA.
FIG2F_REPORTED = pd.DataFrame([
    ("GEARS", "combo_seen2", 0.23), ("GEARS", "combo_seen1", 0.33), ("GEARS", "combo_seen0", 0.41),
    ("CPA", "combo_seen2", 0.34), ("CPA", "combo_seen1", 0.63), ("CPA", "combo_seen0", 0.89),
    ("GRN", "combo_seen2", 0.79), ("GRN", "combo_seen1", 0.85), ("GRN", "combo_seen0", 0.93),
], columns=["method", "subgroup", "reported_normalized_visual"])
FIG2F_REL_IMPROVEMENT = {"combo_seen2": 0.324, "combo_seen1": 0.472, "combo_seen0": 0.538}  # GEARS vs CPA
SI_TABLE6 = {"No-Perturb": (0.551, 0.029, 0.004, 0.006), "CPA": (0.354, 0.049, 0.440, 0.036),
             "CPA+KG": (0.333, 0.046, 0.504, 0.029), "GEARS": (0.216, 0.053, 0.556, 0.030)}  # MSE±, PearsonDE±


def load_original():
    rows = []
    for s in SEEDS:
        for model, name in [("gears", "GEARS"), ("no_perturb", "No-Perturb")]:
            f = RUNS / f"{model}_seed{s}" / "test_metrics_per_condition.tsv"
            if f.exists():
                d = pd.read_csv(f, sep="\t")
                d.insert(0, "method", name)
                d.insert(1, "seed", s)
                rows.append(d)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def load_additive(scope):
    rows = [pd.read_csv(RES / "additive" / f"seed{s}_{scope}_metrics.tsv", sep="\t") for s in SEEDS]
    return pd.concat(rows, ignore_index=True)


def load_applicability(scope):
    rows = []
    for s in SEEDS:
        t = pd.read_csv(RES / "additive" / f"seed{s}_{scope}_applicability.tsv", sep="\t")
        t["seed"] = s
        rows.append(t)
    return pd.concat(rows, ignore_index=True)


def validate_eval_helper():
    """Recompute GEARS metrics from saved means with gears_eval and compare with GEARS's own output."""
    import pickle
    import scanpy as sc
    sys.path.insert(0, str(HERE))
    import gears_eval as ge
    ad = sc.read_h5ad("/data/rba/processed/02_GEARS/data/norman/perturb_processed.h5ad")
    split = pickle.load(open("/data/rba/processed/02_GEARS/data/norman/splits/norman_simulation_1_0.75.pkl", "rb"))
    ad = ad[ad.obs.condition.isin(set(sum(split.values(), [])))]
    ctx = ge.eval_context(ad)
    out = []
    for s in SEEDS:
        for model in ["gears", "no_perturb"]:
            d = RUNS / f"{model}_seed{s}"
            if not (d / "test_means.npz").exists():
                continue
            z = np.load(d / "test_means.npz", allow_pickle=True)
            pred = pd.DataFrame(z["pred_mean"], index=z["perts"])
            truth = pd.DataFrame(z["truth_mean"], index=z["perts"])
            truth_ad = ge.truth_means(ad, list(z["perts"]))
            mine = ge.evaluate_means(pred, truth, ctx).set_index("condition")
            ref = pd.read_csv(d / "test_metrics_per_condition.tsv", sep="\t").set_index("condition")
            for m in ["mse_top20_de_non_dropout", "mse_de", "pearson_delta", "pearson_de",
                      "frac_opposite_direction_top20_non_dropout", "pearson_delta_top20_de_non_dropout"]:
                out.append({"run": f"{model}_seed{s}", "metric": m,
                            "max_abs_diff": float(np.nanmax(np.abs(mine[m] - ref.loc[mine.index, m])))})
            out.append({"run": f"{model}_seed{s}", "metric": "truth_mean_vs_adata_mean",
                        "max_abs_diff": float(np.abs(truth.to_numpy() - truth_ad.to_numpy()).max())})
    return pd.DataFrame(out)


def fig2f_table(orig):
    """Fig. 2f normalisation exactly as GEARS_misc/paper/Fig2f.ipynb: per run subgroup mean / mean over the No-Perturb runs."""
    m = "mse_top20_de_non_dropout"
    agg = orig[orig.subgroup.isin(SUB_LABEL)].groupby(["method", "seed", "subgroup"], as_index=False)[m].mean()
    norm = agg[agg.method == "No-Perturb"].groupby("subgroup")[m].mean()
    agg["normalized"] = agg[m] / agg.subgroup.map(norm)
    return agg, norm


def tci(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return np.nan, np.nan, np.nan, n
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    h = stats.t.ppf(0.975, n - 1) * se
    return m, m - h, m + h, n


def subset_comparison(orig, add, scope, subgroup="combo_seen2", metrics=METRICS):
    """All methods on the conditions where the additive model D is applicable (per seed)."""
    rows, deltas = [], []
    for D in ["Additive-Single", "Additive-Regression"]:
        for s in SEEDS:
            a = add[(add.method == D) & (add.seed == s) & (add.subgroup == subgroup)]
            conds = set(a.condition)
            for m in metrics:
                vals = {D: a[m].mean()}
                for meth in ["GEARS", "No-Perturb"]:
                    o = orig[(orig.method == meth) & (orig.seed == s) & (orig.condition.isin(conds))]
                    vals[meth] = o[m].mean() if len(o) else np.nan
                for k, v in vals.items():
                    rows.append({"scope": scope, "additive_model": D, "seed": s, "subgroup": subgroup, "metric": m,
                                 "method": k, "n_conditions": len(conds), "value": v})
                sign = 1 if HIGHER_BETTER.get(m, False) else -1  # M oriented so that larger = better
                deltas.append({"scope": scope, "additive_model": D, "seed": s, "subgroup": subgroup, "metric": m,
                               "n_conditions": len(conds),
                               "delta_MA_minus_MD": sign * (vals["GEARS"] - vals[D])})
    return pd.DataFrame(rows), pd.DataFrame(deltas)


def claim_table(deltas, subset_vals):
    out = []
    for (scope, D, sg, m), g in deltas.groupby(["scope", "additive_model", "subgroup", "metric"]):
        mean, lo, hi, n = tci(g.delta_MA_minus_MD)
        v = subset_vals[(subset_vals.scope == scope) & (subset_vals.additive_model == D) & (subset_vals.metric == m)]
        mv = v.groupby("method").value.mean()
        hb = HIGHER_BETTER.get(m, False)
        better = (lambda x, y: x > y) if hb else (lambda x, y: x < y)
        if lo > 0:
            sig = "original_better"
        elif hi < 0:
            sig = "additive_better"
        else:
            sig = "no_clear_difference"
        # B* = best reproduced original comparator = No-Perturb (CPA / GRN not re-run; see report)
        d_beats_bstar = better(mv[D], mv["No-Perturb"])
        if sig == "original_better":
            verdict = "優位性縮小" if d_beats_bstar else "優位性維持"
        elif sig == "additive_better":
            verdict = "逆転"
        else:
            verdict = "明確な差なし"
        ranks = mv[["GEARS", "No-Perturb", D]].rank(ascending=not hb)
        out.append({"scope": scope, "additive_model": D, "subgroup": sg, "metric": m,
                    "n_applicable_per_seed": ",".join(str(x) for x in g.n_conditions),
                    "GEARS": mv["GEARS"], "No-Perturb": mv["No-Perturb"], "additive": mv[D],
                    "delta_mean": mean, "ci_low": lo, "ci_high": hi, "n_splits": n,
                    "ci_method": "t over 5 splits (per-split mean difference)",
                    "sig_direction": sig, "rank_GEARS_with_additive": int(ranks["GEARS"]),
                    "rank_reversal_point_estimate": bool(ranks[D] < ranks["GEARS"]),
                    "verdict": verdict})
    return pd.DataFrame(out)


def make_figures(f2, subset_vals, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    outdir.mkdir(parents=True, exist_ok=True)
    order = ["combo_seen2", "combo_seen1", "combo_seen0"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    colors = {"GEARS": "#fc8d62", "CPA": "#66c2a5", "GRN": "#e78ac3", "Additive-Single": "#1f78b4",
              "Additive-Regression": "#6a3d9a"}
    for j, sg in enumerate(order):
        g = f2[(f2.method == "GEARS") & (f2.subgroup == sg)].normalized
        m, lo, hi, _ = tci(g)
        ax.errorbar(j + 0.1, m, yerr=[[m - lo], [hi - m]], fmt="o", color=colors["GEARS"],
                    label="GEARS (reproduced, 5 splits, 95% t-CI)" if j == 0 else None)
        ax.scatter([j + 0.1] * len(g), g, s=8, color=colors["GEARS"], alpha=0.5)
        for k, meth in enumerate(["GRN", "CPA", "GEARS"]):
            r = FIG2F_REPORTED[(FIG2F_REPORTED.method == meth) & (FIG2F_REPORTED.subgroup == sg)]
            ax.scatter(j - 0.3 + 0.1 * k, r.reported_normalized_visual, marker="x", color=colors[meth],
                       label=f"{meth} (reported, read from Fig. 2f)" if j == 0 else None)
    ax.axhline(1, ls="--", lw=0.8, color="grey")
    ax.set_xticks(range(3), [SUB_LABEL[s] for s in order])
    ax.set_ylabel("Normalized MSE of top-20 DE genes\n(÷ No-Perturb, all test combos)")
    ax.set_title("Fig. 2f (Norman): reproduction, all test conditions")
    ax.legend(fontsize=7, loc="upper left")
    ax = axes[1]
    sv = subset_vals[(subset_vals.metric == "mse_top20_de_non_dropout")]
    xt = []
    for i, (scope, D) in enumerate([(s, d) for s in ["train", "trainval"] for d in ["Additive-Single", "Additive-Regression"]]):
        v = sv[(sv.scope == scope) & (sv.additive_model == D)]
        npm = v[v.method == "No-Perturb"].set_index("seed").value
        for k, meth in enumerate(["GEARS", D]):
            x = v[v.method == meth].set_index("seed").value / npm  # normalized on the same subset per split
            m, lo, hi, _ = tci(x)
            ax.errorbar(i + (k - 0.5) * 0.3, m, yerr=[[m - lo], [hi - m]], fmt="o", color=colors[meth])
            ax.scatter([i + (k - 0.5) * 0.3] * len(x), x, s=8, color=colors[meth], alpha=0.5)
        xt.append(f"{D.replace('Additive-', 'Add-')}\n{scope}")
    ax.set_xticks(range(4), xt, fontsize=8)
    ax.axhline(1, ls="--", lw=0.8, color="grey")
    ax.set_ylim(bottom=0)
    ax.set_ylabel("MSE top-20 DE ÷ No-Perturb (same subset)")
    ax.set_title("0/2 unseen, applicable subset\norange = GEARS, blue/purple = additive")
    fig.tight_layout()
    fig.savefig(outdir / "fig2f_reproduction_with_additive.png", dpi=110)
    fig.savefig(outdir / "fig2f_reproduction_with_additive.svg")
    plt.close(fig)


def main():
    orig = load_original()
    f2, norm = fig2f_table(orig)
    f2.to_csv(RES / "fig2f_per_seed.tsv", sep="\t", index=False)
    summ = f2.groupby(["method", "subgroup"]).normalized.agg(["mean", "std", "count"]).reset_index()
    ci = f2.groupby(["method", "subgroup"]).normalized.apply(lambda x: pd.Series(tci(x)[1:3], index=["ci_low", "ci_high"])).unstack().reset_index()
    summ = summ.merge(ci, on=["method", "subgroup"]).merge(FIG2F_REPORTED, on=["method", "subgroup"], how="left")
    summ["abs_diff"] = summ["mean"] - summ.reported_normalized_visual
    summ["rel_diff"] = summ.abs_diff / summ.reported_normalized_visual
    summ.to_csv(RES / "fig2f_reproduction.tsv", sep="\t", index=False)
    # SI Table 6 candidates: overall test mean over all test conditions, mean±SD across 5 runs
    t6 = orig.groupby(["method", "seed"])[["mse_top20_de_non_dropout", "mse_de", "pearson_delta", "pearson_delta_de",
                                         "pearson_de"]].mean().groupby("method").agg(["mean", "std"])
    t6.columns = ["_".join(c) for c in t6.columns]
    t6.to_csv(RES / "si_table6_candidates.tsv", sep="\t")
    allrows, alldeltas = [], []
    apps = []
    for scope in ["train", "trainval"]:
        add = load_additive(scope)
        v, d = subset_comparison(orig, add, scope)
        allrows.append(v)
        alldeltas.append(d)
        ap = load_applicability(scope)
        ap = ap[ap.subgroup.isin(SUB_LABEL)]
        g = ap.groupby(["seed", "subgroup"]).agg(n_test=("condition", "size"),
                                                 n_single_applicable=("additive_single_applicable", "sum"),
                                                 n_regression_estimable=("additive_regression_estimable", "sum"),
                                                 n_gene_unseen_in_scope=("n_genes_unseen_in_train", lambda x: int((x > 0).sum()))).reset_index()
        g["info_scope"] = scope
        apps.append(g)
    subset_vals = pd.concat(allrows)
    deltas = pd.concat(alldeltas)
    subset_vals.to_csv(RES / "baseline_audit_subset_values.tsv", sep="\t", index=False)
    deltas.to_csv(RES / "baseline_audit_deltas_per_split.tsv", sep="\t", index=False)
    pd.concat(apps).to_csv(RES / "applicability.tsv", sep="\t", index=False)
    # Reported-value reference (experiment_plan §6.4; NOT the main comparison): additive on its applicable subset,
    # normalised with the Fig. 2f constant (mean No-Perturb MSE over the full subgroup, reproduced runs).
    ref = subset_vals[(subset_vals.metric == "mse_top20_de_non_dropout")].copy()
    ref["normalized_fig2f_constant"] = ref.value / ref.subgroup.map(norm)
    ref = ref.groupby(["scope", "additive_model", "method"]).normalized_fig2f_constant.agg(["mean", "std", "count"]).reset_index()
    ref.to_csv(RES / "reported_reference_additive.tsv", sep="\t", index=False)
    out = {"fig2f": summ, "si_table6": t6, "norm": norm, "reported_reference": ref}
    if (orig.method == "GEARS").any() and orig[orig.method == "GEARS"].seed.nunique() == len(SEEDS):
        claims = claim_table(deltas, subset_vals)
        claims.to_csv(RES / "claim_audit_provisional.tsv", sep="\t", index=False)
        make_figures(f2, subset_vals, RES / "figures")
        out["claims"] = claims
    return out


if __name__ == "__main__":
    r = main()
    pd.set_option("display.width", 250)
    for k, v in r.items():
        print("==", k)
        print(v)
