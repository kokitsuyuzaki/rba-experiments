#!/usr/bin/env python
"""Phase 6 §3.1 — 02 GEARS 正規化 MSE の規約を 3 軸に分解して全組合せを再計算する。

入力（すべて読み取りのみ）:
  /data/rba/runs/02_GEARS/{gears,no_perturb}_seed{1..5}/test_metrics_per_condition.tsv
  results/02_GEARS/additive/seed{s}_{scope}_metrics.tsv
  results/02_GEARS/additive/seed{s}_{scope}_applicability.tsv
  /data/rba/processed/02_GEARS/data/norman/splits/norman_simulation_{s}_0.75.pkl  (§6 の用語整理)

出力: results/phase6/02_GEARS/*.tsv / *.json
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path("/home/ubuntu/rba-experiments")
RUNS = Path("/data/rba/runs/02_GEARS")
ADD = ROOT / "results/02_GEARS/additive"
OUT = ROOT / "results/phase6/02_GEARS"
SEEDS = [1, 2, 3, 4, 5]
SUBGROUP = "combo_seen2"

# 軸 1: 評価対象遺伝子 -> 列名（原著コードでの定義）
GENE_AXIS = {
    "top_non_dropout_de_20": "mse_top20_de_non_dropout",   # inference.py:261 non_dropout_analysis
    "rank_genes_groups_cov_all[:20]": "mse_de",            # pertdata.py:559-579 -> compute_metrics
    "all_genes": "mse",                                     # compute_metrics
}


def load_original():
    rows = []
    for s in SEEDS:
        for d, name in [("gears", "GEARS"), ("no_perturb", "No-Perturb")]:
            f = RUNS / f"{d}_seed{s}" / "test_metrics_per_condition.tsv"
            t = pd.read_csv(f, sep="\t")
            t["seed"], t["method"] = s, name
            rows.append(t)
    return pd.concat(rows, ignore_index=True)


def load_additive(scope):
    rows = []
    for s in SEEDS:
        rows.append(pd.read_csv(ADD / f"seed{s}_{scope}_metrics.tsv", sep="\t"))
    return pd.concat(rows, ignore_index=True)


def tci(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return np.nan, np.nan, np.nan, n
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    h = stats.t.ppf(0.975, n - 1) * se
    return m, m - h, m + h, n


def main():
    orig = load_original()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    per_seed_rows = []

    for scope in ["train", "trainval"]:
        add = load_additive(scope)
        for D in ["Additive-Single", "Additive-Regression"]:
            a = add[(add.method == D) & (add.subgroup == SUBGROUP)]
            # 適用可能条件集合（seed ごと）
            conds = {s: set(a[a.seed == s].condition) for s in SEEDS}
            for gene_label, col in GENE_AXIS.items():
                # --- 分子: seed ごとの条件平均 ---
                num = {}
                for meth in ["GEARS", D, "No-Perturb"]:
                    num[meth] = {}
                    for s in SEEDS:
                        if meth == D:
                            v = a[(a.seed == s)][col]
                        else:
                            o = orig[(orig.method == meth) & (orig.seed == s)
                                     & (orig.condition.isin(conds[s]))]
                            v = o[col]
                        num[meth][s] = float(v.mean()) if len(v) else np.nan
                # --- 分母の候補 ---
                np_all = orig[(orig.method == "No-Perturb") & (orig.subgroup == SUBGROUP)]
                np_all_per_seed = {s: float(np_all[np_all.seed == s][col].mean()) for s in SEEDS}
                den = {
                    # D1: Fig2f.ipynb の公式規約（全 combo_seen2 条件・No-Perturb 5 run 平均 = 定数）
                    "D1_fig2f_constant_all_combo_seen2": {s: float(np.mean(list(np_all_per_seed.values()))) for s in SEEDS},
                    # D2: 適用可能部分集合上の No-Perturb（seed ごと）
                    "D2_noperturb_subset_per_seed": {s: num["No-Perturb"][s] for s in SEEDS},
                    # D3: 適用可能部分集合上の No-Perturb 5 seed 平均（定数）
                    "D3_noperturb_subset_constant": {s: float(np.nanmean(list(num["No-Perturb"].values()))) for s in SEEDS},
                    # D4: 全 combo_seen2 条件上の No-Perturb（seed ごと）
                    "D4_noperturb_all_combo_seen2_per_seed": np_all_per_seed,
                }
                for den_label, dv in den.items():
                    for meth in ["GEARS", D, "No-Perturb"]:
                        ratios = np.array([num[meth][s] / dv[s] for s in SEEDS], float)
                        # 軸 3a: 比の平均（seed ごとに比 -> seed 平均）
                        mor = float(np.nanmean(ratios))
                        # 軸 3b: 平均の比（分子 seed 平均 / 分母 seed 平均）
                        rom = float(np.nanmean([num[meth][s] for s in SEEDS]) / np.nanmean([dv[s] for s in SEEDS]))
                        for agg_label, val in [("mean-of-ratios", mor), ("ratio-of-means", rom)]:
                            rows.append({"scope": scope, "additive_model": D, "gene_set": gene_label,
                                         "metric_col": col, "denominator": den_label,
                                         "aggregation": agg_label, "method": meth, "value": val})
                        for s in SEEDS:
                            per_seed_rows.append({"scope": scope, "additive_model": D, "gene_set": gene_label,
                                                  "denominator": den_label, "method": meth, "seed": s,
                                                  "n_conditions": len(conds[s]),
                                                  "numerator": num[meth][s], "denominator_value": dv[s],
                                                  "ratio": float(ratios[SEEDS.index(s)])})
    allv = pd.DataFrame(rows)
    allv.to_csv(OUT / "norm_mse_all_combinations.tsv", sep="\t", index=False)
    pd.DataFrame(per_seed_rows).to_csv(OUT / "norm_mse_per_seed.tsv", sep="\t", index=False)

    # --- 旧報告値 3 値との照合（train 範囲） ---
    DOC = {"GEARS": 0.220, "Additive-Single": 0.078, "Additive-Regression": 0.059}
    recs = []
    t = allv[allv.scope == "train"]
    for (gs, dn, ag), g in t.groupby(["gene_set", "denominator", "aggregation"]):
        vals = {}
        vals["GEARS"] = g[(g.method == "GEARS") & (g.additive_model == "Additive-Single")].value.iloc[0]
        for D in ["Additive-Single", "Additive-Regression"]:
            vals[D] = g[(g.method == D) & (g.additive_model == D)].value.iloc[0]
        rel = {k: abs(vals[k] - DOC[k]) / DOC[k] for k in DOC}
        recs.append({"gene_set": gs, "denominator": dn, "aggregation": ag,
                     "GEARS": vals["GEARS"], "Additive-Single": vals["Additive-Single"],
                     "Additive-Regression": vals["Additive-Regression"],
                     "rel_diff_GEARS": rel["GEARS"], "rel_diff_Single": rel["Additive-Single"],
                     "rel_diff_Regression": rel["Additive-Regression"],
                     "max_rel_diff": max(rel.values()),
                     "all_within_1pct": bool(max(rel.values()) < 0.01),
                     "all_within_5pct": bool(max(rel.values()) < 0.05)})
    rec = pd.DataFrame(recs).sort_values("max_rel_diff")
    rec.to_csv(OUT / "norm_mse_vs_documented.tsv", sep="\t", index=False)

    # --- 判定（t 検定）: 生の尺度と正規化尺度の両方で ---
    claim = []
    for scope in ["train", "trainval"]:
        add = load_additive(scope)
        for D in ["Additive-Single", "Additive-Regression"]:
            a = add[(add.method == D) & (add.subgroup == SUBGROUP)]
            conds = {s: set(a[a.seed == s].condition) for s in SEEDS}
            for gene_label, col in GENE_AXIS.items():
                per_seed_delta_raw, per_seed_delta_norm = [], []
                npall = orig[(orig.method == "No-Perturb") & (orig.subgroup == SUBGROUP)]
                const = float(np.mean([npall[npall.seed == s][col].mean() for s in SEEDS]))
                for s in SEEDS:
                    g_ = orig[(orig.method == "GEARS") & (orig.seed == s) & (orig.condition.isin(conds[s]))][col].mean()
                    d_ = a[a.seed == s][col].mean()
                    # Δ = M(GEARS) - M(additive), M は「大きいほど良い」向き（MSE は符号反転）
                    per_seed_delta_raw.append(-(g_) - (-(d_)))
                    per_seed_delta_norm.append((-(g_) - (-(d_))) / const)
                for lab, arr in [("raw", per_seed_delta_raw), ("normalized_D1", per_seed_delta_norm)]:
                    m, lo, hi, n = tci(arr)
                    claim.append({"scope": scope, "additive_model": D, "gene_set": gene_label,
                                  "scale": lab, "delta_mean": m, "ci_low": lo, "ci_high": hi, "n_splits": n,
                                  "ci_excludes_zero": bool(np.isfinite(lo) and (lo * hi > 0)),
                                  "direction": "additive better" if m < 0 else "GEARS better",
                                  "per_seed": ";".join(f"{v:.6f}" for v in arr)})
    pd.DataFrame(claim).to_csv(OUT / "claim_recheck.tsv", sep="\t", index=False)

    # --- §6 用語整理: 分割ラベル / 実際の単独摂動観測 / Additive-Single 適用可能集合 ---
    term = []
    for s in SEEDS:
        ap_tr = pd.read_csv(ADD / f"seed{s}_train_applicability.tsv", sep="\t")
        ap_tv = pd.read_csv(ADD / f"seed{s}_trainval_applicability.tsv", sep="\t")
        for sg in ["combo_seen0", "combo_seen1", "combo_seen2"]:
            t_ = ap_tr[ap_tr.subgroup == sg]
            v_ = ap_tv[ap_tv.subgroup == sg]
            term.append({
                "seed": s, "split_label": sg,
                "paper_label": {"combo_seen2": "0/2 unseen (= 2/2 seen)",
                                "combo_seen1": "1/2 unseen", "combo_seen0": "2/2 unseen"}[sg],
                "n_test_conditions": len(t_),
                "n_both_singles_in_train": int((t_.n_singles_missing_in_train == 0).sum()),
                "n_one_single_missing_in_train": int((t_.n_singles_missing_in_train == 1).sum()),
                "n_two_singles_missing_in_train": int((t_.n_singles_missing_in_train == 2).sum()),
                "n_genes_unseen_in_train_gt0": int((t_.n_genes_unseen_in_train > 0).sum()),
                "n_control_in_train": int(t_.control_in_training_scope.sum()),
                "n_single_applicable_train": int(t_.additive_single_applicable.sum()),
                "n_single_applicable_trainval": int(v_.additive_single_applicable.sum()),
            })
    pd.DataFrame(term).to_csv(OUT / "unit_terminology.tsv", sep="\t", index=False)

    # 不一致条件の明細（combo_seen2 なのに train に単独が無い条件）
    mism = []
    for s in SEEDS:
        ap_tr = pd.read_csv(ADD / f"seed{s}_train_applicability.tsv", sep="\t")
        bad = ap_tr[(ap_tr.subgroup == "combo_seen2") & (ap_tr.n_singles_missing_in_train > 0)]
        for _, r in bad.iterrows():
            ap_tv = pd.read_csv(ADD / f"seed{s}_trainval_applicability.tsv", sep="\t")
            tv = ap_tv[ap_tv.condition == r.condition]
            mism.append({"seed": s, "condition": r.condition,
                         "n_singles_missing_in_train": int(r.n_singles_missing_in_train),
                         "n_genes_unseen_in_train": int(r.n_genes_unseen_in_train),
                         "single_reason": r.single_reason,
                         "applicable_in_trainval": bool(tv.additive_single_applicable.iloc[0]) if len(tv) else None})
    pd.DataFrame(mism).to_csv(OUT / "combo_seen2_single_missing.tsv", sep="\t", index=False)

    print(rec.head(12).to_string(index=False))
    print()
    print(pd.DataFrame(claim)[lambda d: (d.scope == "train") & (d.gene_set == "top_non_dropout_de_20")]
          [["additive_model", "scale", "delta_mean", "ci_low", "ci_high", "ci_excludes_zero"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
