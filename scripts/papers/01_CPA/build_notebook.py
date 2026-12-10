"""Build notebooks/01_CPA.ipynb from templates/RBA.ipynb structure (run with rba-jupyter python), then execute
with: jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=rba-cpa notebooks/01_CPA.ipynb"""
import nbformat as nbf
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md("""# RBA Notebook — `01 CPA`

**Retrospective Benchmark Audit** — `templates/RBA.ipynb` に基づく。対象: Lotfollahi et al. 2023 MSB, **Fig. 5D**（Norman 2019 の二重摂動 131 組合せ, split2–14）。
重い処理（CPA 学習・評価）は `scripts/gpu_run.sh` 経由のスクリプトで実行し、本 Notebook はその出力（TSV）を読み込んで集計する。
報告値（図からの読み取り）と再現値は別の列に記録する。"""))
C.append(md("## 0. Setup"))
C.append(code("""import json, os, sys, platform, subprocess, hashlib
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "scripts/papers/01_CPA"))
import rba_additive as ra
import analysis as an
PAPER_ID, METHOD = "01", "CPA"
RUN_DIR = Path("/data/rba/runs/01_CPA"); PROC_DIR = Path("/data/rba/processed/01_CPA"); RES_DIR = REPO / "results/01_CPA"
FIG_DIR = RES_DIR / "figures"; FIG_DIR.mkdir(parents=True, exist_ok=True)
assert os.path.ismount("/data")
CONFIG = {"dataset": "cpa_binaries.tar: datasets/Norman2019_prep_new.h5ad (2021-04-13)",
          "split": "obs columns split2..split14 of the released h5ad (unseeded shuffle in Norman19.ipynb cell 49; not regenerable)",
          "seeds": {"cpa_model_seed": 0, "np_random_seed": 420, "cell_split_random_state": 42, "random_baseline_subsample_random_state": 0},
          "info_scope_primary": "train (split=='train' cells)", "info_scope_sensitivity": "train+test ('test' = in-distribution held-out cells used for CPA early stopping / LR schedule)",
          "regression_lambdas": [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], "regression_cv_folds": 5, "additive_mode": "set"}
REPRO, APPLIC, CLAIMS, DEVIATIONS, UNCONFIRMED = [], [], [], [], []"""))
C.append(md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Predicting cellular responses to complex perturbations in high-throughput screens | MSB 19:e11517 |
| Authors / Year / Venue | Lotfollahi, Klimovskaia Susmelj, De Donno, … Theis / 2023 / Mol Syst Biol | |
| DOI | 10.15252/msb.202211517 | |
| Official code | facebookresearch/CPA @ 50e283a（実装）, theislab/cpa-reproducibility @ d5d1e56（図・学習スクリプト） | |
| Literature audit | `docs/literature/01_CPA.md` | |"""))
C.append(md("""## 2. Original Claims と主要比較（判定前に記入, `results/01_CPA/primary_comparison_preregistered.json`）
| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較 |
|---|---|---|---|---|---|
| C1 | "Surprisingly, The baseline approach achieved accurate predictions on par with both CPA and linear models" / "a linear model or simple baseline can provide accurate predictions on mean" | Fig 5D | R² mean（全 5,000 HVG / DEG） | 131 OOD 組合せ（13 split） | yes（CPA の優位性主張ではない） |
| C2 | CPA は未観測の組合せを高精度に予測できる（Fig 5D/E の高い R²） | Fig 5D | 同上 | 同上 | yes（記述的） |

主要比較: A=CPA, B*={linear（原著コード版）, random} の再現値上の最良, D={Additive-Single, Additive-Regression}（別々）。
集計: split ごとの条件 R² の**中央値**（原著図が箱ひげ図のため）、Δ_s=中央値_s(CPA)−中央値_s(D)、13 split で t 区間。副: split 平均、条件単位 Wilcoxon（記述的）。
注: この集計方法は、CPA を学習・評価する前に、ただし加法モデルを含む非 CPA ベースラインの試行評価（DEG R² に極端な負の外れ値があることを確認）の後に決めた。潜在的バイアスとして記録する。"""))
C.append(md("""## 3. Literature Audit（Phase 2 での追記・訂正）
- DEG 数: 公開 h5ad の `uns['rank_genes_groups_cov']` は各条件 **20 遺伝子**（Norman19.ipynb cell 37 の n_genes=20 と一致）。Fig 5D キャプションの "top 100 DEGs" はこの h5ad と不一致。
- `single_perturb_ids`（Fig4d.ipynb cell 3）は未定義のまま。遺伝子名（105 個）と仮定すると、linear baseline の DEG R² 分布が原著図と 0.002 以内で一致した（§8）。
- 学習: `patience=500` はチェックポイント（20 epoch ごと）単位で数えるため、max_epochs=2000 では実質的に早期停止は起きない。停止条件は 2000 epoch または `max_minutes=240`。保存されるのは**最終 epoch** のモデル（best ではない）。`test`（分布内の保持細胞）は LR スケジューラ/早期停止の判定のみに使用。全組合せ版（fig4_model）は 2000 epoch・166 分（SuppFig_11.ipynb cell 8）。
- 箱ひげ: キャプションは min/max だが、コードは seaborn 既定（1.5 IQR, showfliers=False）。"""))
C.append(md("## 4. Computational Environment"))
C.append(code("""def env_report():
    rep = {"python": platform.python_version(), "executable": sys.executable}
    for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "sklearn", "torch"]:
        try: rep[m] = __import__(m).__version__
        except Exception as e: rep[m] = f"n/a ({e.__class__.__name__})"
    try:
        import torch; rep.update(torch_cuda=torch.version.cuda)
    except Exception: pass
    rep["cpa_code"] = "facebookresearch/CPA@50e283a (/data/rba/raw/cpa/code/fbCPA)"
    return rep
ENV = env_report(); ENV"""))
C.append(code("""DEVIATIONS += [
 {"item": "torch", "original": "1.10.0+cu102", "rba": "1.10.1+cu113", "reason": "cu102 has no sm_80+ kernels (L40S sm_89)"},
 {"item": "torch shared lib", "original": "-", "rba": "PT_GNU_STACK PF_X cleared in libtorch_cpu.so (scripts/papers/01_CPA/clear_execstack.py)", "reason": "host glibc refuses executable stack"},
 {"item": "seml/sacred/MongoDB wrapper", "original": "seml/norman_splits.py via SLURM", "rba": "scripts/papers/01_CPA/train_split.py (same API call & hparams)", "reason": "cluster-specific infrastructure"},
 {"item": "PYTHONHASHSEED", "original": "unset", "rba": "0", "reason": "determinism; affects only set-iteration order before OneHotEncoder (sorted) -> no effect expected"},
 {"item": "hardware / wall-clock limit", "original": "unknown GPU; max_minutes=240", "rba": "L40S; max_minutes=240 kept", "reason": "number of epochs depends on speed; recorded per split"},
]
pd.DataFrame(DEVIATIONS)"""))
C.append(md("## 5. Data Acquisition"))
C.append(code("""prov = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t"); prov[~prov["item"].str.contains("member") | prov["url"].str.contains("prep_new.h5ad")]"""))
C.append(md("## 6. Data Preprocessing（公開 h5ad をそのまま使用。原著 Norman19.ipynb の処理済み）"))
C.append(code("""import scanpy as sc, scipy.sparse as sp
adata = sc.read(PROC_DIR / "Norman2019_prep_new.h5ad")
X = adata.X
rs = np.expm1(X[:2000].toarray()).sum(1)
PREPROC = {"shape": adata.shape, "dtype": str(X.dtype), "max": float(X.max()), "expm1_rowsum_first2000_median": float(np.median(rs)),
           "expression_scale": "sc.pp.normalize_total (default target = median total) -> log1p -> HVG 5000 (subset) [Norman19.ipynb cell 25]",
           "n_conditions": adata.obs.condition.nunique(), "n_ctrl_cells": int((adata.obs.condition == "ctrl").sum()),
           "deg_list_length": sorted({len(v) for v in adata.uns["rank_genes_groups_cov"].values()})}
PREPROC"""))
C.append(md("## 7. Original Data Split（h5ad の split2–14 列。Norman19.ipynb cell 50 の印字と照合）"))
C.append(code("""import ast
printed = [ast.literal_eval(l.split("] ")[0] + "]") for l in open(RES_DIR / "repro_nb_split2_14_printed.txt")]
rows = []
for i, p in enumerate(printed):
    s = f"split{i+2}"; o = adata.obs
    ood = set(o.loc[o[s] == "ood", "condition"].unique())
    rows.append({"split": s, "n_ood_conditions": len(ood), "matches_notebook_print": ood == set(p),
                 **{f"n_cells_{k}": int((o[s] == k).sum()) for k in ["train", "test", "ood"]},
                 "n_train_conditions": o.loc[o[s] == "train", "condition"].nunique()})
SPLIT_TAB = pd.DataFrame(rows); SPLIT_TAB.to_csv(RES_DIR / "split_summary.tsv", sep="\\t", index=False); SPLIT_TAB"""))
C.append(code("""conds = adata.obs.condition.unique().tolist()
singles = {g for c in conds if "ctrl" in c and c != "ctrl" for g in c.split("+") if g != "ctrl"}
dbl_genes = {g for c in conds if "ctrl" not in c for g in c.split("+")}
print("single genes", len(singles), "| genes in doubles", len(dbl_genes), "| double genes lacking single:", dbl_genes - singles)
print("each OOD combo appears in exactly one split:", sum(SPLIT_TAB.n_ood_conditions), "== 131")"""))
C.append(md("""validation の使われ方: CPA は `test`（非 OOD 細胞の 20%）で 20 epoch ごとに R² を計算し LR スケジューラ・早期停止判定に使う（`cpa/api.py` train L300–330, `cpa/model.py` early_stopping L403–417）。モデル選択（best checkpoint の保存）はしない。予測の入力は `test` の対照細胞（Fig4d.ipynb cell 14）。"""))
C.append(md("## 8. Original Benchmark Reproduction（Fig. 5D）"))
C.append(code("""cpa_tsv = RUN_DIR / "eval/cpa_eval.tsv"
D = an.load_long(RUN_DIR / "eval/baselines.tsv", cpa_tsv if cpa_tsv.exists() else None)
print("CPA evaluated:", cpa_tsv.exists()); D.groupby("model").size()"""))
C.append(code("""rep = pd.read_csv(RES_DIR / "reported_values_fig5d_read.tsv", sep="\\t")
MAP = {"CPA": "cpa", "linear": "linear_code", "random": "random"}
for _, r in rep.iterrows():
    m = MAP[r.method]
    if m not in set(D.model): rr = np.nan
    else: rr = an.box_stats(D.loc[D.model == m, r.metric])[r.stat]
    REPRO.append({"figure_table": "Fig5D", "metric": r.metric, "subgroup": "131 OOD combos (13 splits)", "method": r.method, "stat": r.stat,
                  "reported": r.reported_value, "read_precision": r.read_precision, "reproduced": rr,
                  "implementation": "official" if m != "cpa" else "official (min. env update)"})
R = pd.DataFrame(REPRO); R["abs_diff"] = R.reproduced - R.reported
R["rel_diff"] = R.abs_diff / R.reported.abs()
for t in (0.05, 0.10, 0.20): R[f"within_{int(t*100)}pct"] = R.rel_diff.abs() <= t
R.to_csv(RES_DIR / "repro.tsv", sep="\\t", index=False); R.round(4)"""))
C.append(code("""ORDER = [m for m in ["cpa", "linear_code", "random", "additive_single_train", "additive_regression_train"] if m in set(D.model)]
BOX = pd.DataFrame([{"method": an.LABEL[m], "metric": met, **an.box_stats(D.loc[D.model == m, met])}
                    for met in ["R2_mean", "R2_mean_DE"] for m in ORDER + ["linear_paper", "additive_single_train_test", "additive_regression_train_test"]])
BOX.to_csv(RES_DIR / "fig5d_box_stats.tsv", sep="\\t", index=False); BOX.round(4)"""))
C.append(code("""if "random_cpa_api" in set(D.model):
    w = D[D.model.isin(["random", "random_cpa_api"])].pivot_table(index=["split", "condition"], columns="model", values="R2_mean_DE")
    print("random baseline: our script vs cpa_api.evaluate_r2 max |diff| =", float((w.random - w.random_cpa_api).abs().max()))
ep = RUN_DIR / "eval/cpa_eval.tsv"
if ep.exists():
    e = pd.read_csv(ep, sep="\\t"); print("CPA epochs per split:", e.groupby("model_split").n_epochs.first().to_dict())"""))
C.append(md("## 9–10. Additive-Single / Additive-Regression（`scripts/papers/01_CPA/eval_baselines.py`、mode='set'、主: train 細胞、副: train+test 細胞）"))
C.append(code("""meta = json.load(open(RUN_DIR / "eval/baselines_meta.json"))
REG = pd.DataFrame([{"key": k, **{x: v[x] for x in ["n_train_conditions", "lambda", "lambda_selection", "rank", "n_params", "single_applicable", "regression_estimable", "n_ood"]}}
                    for k, v in meta.items() if "linear_code" not in k])
REG"""))
C.append(md("## 11. Baseline Audit（Fig. 5D に加法モデルを追加）"))
C.append(code("""for scope in ["train", "train_test"]:
    for s in range(2, 15):
        v = meta[f"split{s}_{scope}"]
        APPLIC.append({"figure_table": "Fig5D", "subgroup": "OOD doubles", "split_or_seed": f"split{s}", "info_scope": scope, "n_test": v["n_ood"],
                       "n_single_applicable": v["single_applicable"], "n_regression_estimable": v["regression_estimable"]})
A = pd.DataFrame(APPLIC); A["rate_single"] = A.n_single_applicable / A.n_test; A["rate_regression"] = A.n_regression_estimable / A.n_test
A.to_csv(RES_DIR / "applicability.tsv", sep="\\t", index=False); A.groupby("info_scope")[["n_test", "n_single_applicable", "n_regression_estimable"]].sum()"""))
C.append(code("""EN = {"cpa": "CPA", "linear_code": "linear (orig. code)", "random": "baseline (random)", "additive_single_train": "Additive-Single", "additive_regression_train": "Additive-Regression"}
pal = dict(zip([EN[m] for m in ORDER], sns.color_palette("tab10", len(ORDER))))
P = D[D.model.isin(ORDER)].melt(id_vars=["split", "condition", "model"], value_vars=["R2_mean", "R2_mean_DE"])
P["method"] = P.model.map(EN); P["variable"] = P.variable.map({"R2_mean": "R2 mean (all 5,000 HVG)", "R2_mean_DE": "R2 mean (DEG, 20)"})
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for i, v in enumerate(["R2 mean (all 5,000 HVG)", "R2 mean (DEG, 20)"]):
    sns.boxplot(data=P[P.variable == v], x="method", y="value", order=[EN[m] for m in ORDER], palette=pal, showfliers=False, ax=ax[i])
    ax[i].set_title(v); ax[i].set_xlabel(""); ax[i].tick_params(axis="x", rotation=30)
ax[0].set_ylabel("R2 (per OOD combination)")
fig.suptitle("Fig. 5D reproduction + additive baselines (Norman, split2-14, 131 combos; whiskers 1.5 IQR, fliers hidden as original)", fontsize=9)
fig.tight_layout(); fig.savefig(FIG_DIR / "fig5d_repro_with_additive.png", dpi=110); fig.savefig(FIG_DIR / "fig5d_repro_with_additive.svg"); plt.show()"""))
C.append(md("## 12. Metric Audit（副解析, Phase 4 で扱う。ここでは記載のみ）\n原著尺度は log 正規化発現の**絶対値**の R²（delta ではない）。対照プロファイルだけで高値になる（random baseline の全遺伝子 R² 中央値 ≈0.98）。delta 空間の評価は Phase 4。"))
C.append(md("## 13. Ablation Audit\nNorman では非加法成分を除いた比較は報告なし（linear decoder 版スクリプトのみ存在、結果は未報告）。追加実行は Phase 4 以降で承認後。"))
C.append(md("## 14. Claim Audit（暫定）\n不確かさの階層: split 13（各 OOD 組合せは 1 split にのみ出現）/ seed 1（反復なし）/ test 条件 10–11 per split / 遺伝子共有（未補正）。CI: split 単位の Δ_s に対する t 区間（§7.2-2）。"))
C.append(code("""rows = []
if "cpa" in set(D.model):
    for metric in ["R2_mean", "R2_mean_DE"]:
        for agg in ["median", "mean"]:
            comp = {b: an.paired_split_ci(D, "cpa", b, metric, agg) for b in ["linear_code", "random"]}
            Bstar = max(comp, key=lambda b: comp[b]["M_D"]); M_B = comp[Bstar]["M_D"]
            for Dm in ["additive_single_train", "additive_regression_train", "additive_single_train_test", "additive_regression_train_test", "linear_code", "random"]:
                r = an.paired_split_ci(D, "cpa", Dm, metric, agg)
                ranks_orig = sorted(["cpa", "linear_code", "random"], key=lambda m: -an.paired_split_ci(D, "cpa", m, metric, agg)["M_D"] if m != "cpa" else -r["M_A"])
                allm = {"cpa": r["M_A"], **{b: comp[b]["M_D"] for b in comp}, Dm: r["M_D"]}
                r.update(B_star=Bstar, M_Bstar=M_B, rank_cpa_original_only=1 + sum(comp[b]["M_D"] > r["M_A"] for b in comp),
                         rank_cpa_with_D=1 + sum(v > r["M_A"] for k, v in allm.items() if k != "cpa"),
                         rank_reversal_point=r["M_D"] > r["M_A"],
                         verdict=an.verdict(r, M_B) if Dm.startswith("additive") else "(参考: 原著比較手法)",
                         analysis="primary" if (agg == "median" and Dm in ["additive_single_train", "additive_regression_train"]) else "secondary/sensitivity")
                rows.append(r)
CL = pd.DataFrame(rows); CL.to_csv(RES_DIR / "claims.tsv", sep="\\t", index=False)
CL.round(4) if len(CL) else "CPA not yet evaluated" """))
C.append(code("""if len(CL):
    per = []
    for metric in ["R2_mean", "R2_mean_DE"]:
        w = D[D.model.isin(ORDER)].pivot_table(index=["split", "condition"], columns="model", values=metric).groupby(level="split").median()
        w["metric"] = metric; per.append(w.reset_index())
    PER = pd.concat(per); PER.to_csv(RES_DIR / "per_split_medians.tsv", sep="\\t", index=False); display(PER.round(4))"""))
C.append(md("## 15. Limitations\n`DEVIATIONS` 参照。報告値は図からの読み取り（Fig4d.ipynb の出力画像。出版版 Fig 5D の画像は取得できず未照合）。CPA は split あたり 1 回学習のみ（原著と同じ）で学習乱数の変動は評価していない。遺伝子共有による依存は CI に反映していない。"))
C.append(md("## 16. Summary（保存）"))
C.append(code("""pd.DataFrame(DEVIATIONS).to_csv(RES_DIR / "deviations.tsv", sep="\\t", index=False)
(RES_DIR / "environment.json").write_text(json.dumps(ENV, indent=2, default=str)); (RES_DIR / "config.json").write_text(json.dumps(CONFIG, indent=2, default=str))
sorted(p.name for p in RES_DIR.iterdir())"""))
nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"display_name": "rba-cpa", "language": "python", "name": "rba-cpa"}
nbf.write(nb, "/home/ubuntu/rba-experiments/notebooks/01_CPA.ipynb"); print("written")
