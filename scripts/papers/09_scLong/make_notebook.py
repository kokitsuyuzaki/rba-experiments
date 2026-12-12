"""Generate notebooks/09_scLong.ipynb from templates/RBA.ipynb structure (cells filled for 09 scLong)."""
import json, nbformat as nbf
nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {"name": "rba-sclong", "display_name": "rba-sclong", "language": "python"}
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s))
code = lambda s: C.append(nbf.v4.new_code_cell(s))

md("""# RBA Notebook — `09 scLong`

**Retrospective Benchmark Audit** — `templates/RBA.ipynb` に基づく。データ・前処理・分割・評価尺度・集計は scLong 原著条件（公式コード GEARS/gears_reduce fork）に従う。
重い処理（分割生成・加法モデル・GPU 学習）は `scripts/papers/09_scLong/` のスクリプトで実行し、本 Notebook はその出力（`results/09_scLong/`）を読み込んで表・図・判定を作る。
原著の**報告値**と RBA の**再現値**は別の列に記録する。報告書: `docs/audits/09_scLong.md`。""")
md("## 0. Setup")
code('''import json, hashlib, os, platform, subprocess, sys, time, pickle, zipfile, glob, re
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra

PAPER_ID, METHOD = "09", "scLong"
RUN_DIR  = Path(f"/data/rba/runs/{PAPER_ID}_{METHOD}")
PROC_DIR = Path(f"/data/rba/processed/{PAPER_ID}_{METHOD}")
RES_DIR  = REPO / "results" / f"{PAPER_ID}_{METHOD}"
FIG_DIR  = RES_DIR / "figures"; FIG_DIR.mkdir(parents=True, exist_ok=True)
assert os.path.ismount("/data"), "/data is not mounted - stop (CLAUDE.md §4)"
CONFIG = {"dataset": "Norman 2019, GEARS dataverse file 6154020 (perturb_processed.h5ad, no GO filter in the scLong fork)",
          "split": "scLong GEARS fork (gears_reduce, version.py 0.0.2) simulation split, train_gene_set_size=0.75, combo_seen2_train_frac=0.75, val = second simulation split (0.9/0.9)",
          "split_seed_original": 1, "seeds_generated": [1, 2, 3, 4, 5],
          "metric_mse": "mse_top20_de_non_dropout (non_dropout_analysis)", "metric_pearson": "pearson_delta_top20_de_non_dropout (non_dropout_analysis)",
          "info_scope_primary": "train", "info_scope_sensitivity": "train+val",
          "regression_lambdas": [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], "regression_cv_folds": 5, "mode": "set"}
def git_rev():
    try: return subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception: return "unknown"
TIMING, REPRO, APPLIC, CLAIMS, DEVIATIONS, UNCONFIRMED = [], [], [], [], [], []
SUBS = ["Seen 0/2", "Seen 1/2", "Seen 2/2", "Seen 0/1"]''')

md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scLong: a billion-parameter foundation model for capturing long-range gene context in single-cell transcriptomics | Main p.1 |
| Authors / Year / Venue | Bai, Mo, Zhang, … Xie & Xing / 2026 / Nature Communications | Main p.1 |
| DOI / Preprint | 10.1038/s41467-026-69102-y / bioRxiv 10.1101/2024.11.09.622759 | |
| Official code (commit) | github.com/BaiDing1234/scLong @ 41b72021540918e4386c4f2264351d7a6cbeed99 (Zenodo 17510567) | |
| Literature audit | `docs/literature/09_scLong.md` | |""")

md("""## 2. Original Claims（主要比較は判定前に事前指定）
| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較か |
|---|---|---|---|---|---|
| C1 | "scLong outperformed the seven baseline methods in most cases, across both Pearson correlation and MSE metrics, and under various test scenarios, including Seen 0/2, Seen 1/2, Seen 2/2, and Seen 0/1" (Main p.4) | Fig. 2b, SI Table 1, SI Table 11 | MSE (top20 DE), Pearson (top20 DE, delta) | Seen 0/2, 1/2, 2/2, 0/1 | yes（加法比較は Seen 2/2 のみ適用可能） |
| C2 | "The improvement of scLong was particularly notable in the Seen 0/1 and Seen 0/2 scenarios" (Main p.4) | 同上 | 同上 | Seen 0/1, 0/2 | yes（加法モデル適用不能 → 判定不能（加法比較不能）） |
| C3 | "scLong consistently outperformed the additive model across all evaluation metrics" (SI §2.1); "substantial gains over the ALM, particularly in the Seen 0/2 and Seen 1/2 scenarios" (Discussion) | SI Table 1 | MSE, Pearson | 全 4 区分（ALM は Seen 2/2 以外の定義が不明） | yes（Seen 2/2） |

主要比較（事前指定）: Seen 2/2 × {MSE, Pearson} × {Additive-Single, Additive-Regression}、主解析 = train 情報範囲（適用可能部分集合）。
副次: train+val 情報範囲（全 18 条件）、seeds 2–5 の分割（原著は seed 1 のみ）。""")

md("""## 3. Literature Audit（Phase 2 で判明した点）
- 原著の数値は **split seed 1**（scLong 同梱 fork、GO フィルタなし）で得られたと判断した: No-Change の MSE（`mse_top20_de_non_dropout`）を seed 1 で再計算すると SI Table 1 の 0.503 / 0.689 / 0.604（Seen 0/2, 1/2, 2/2）と小数 3 桁で一致（§8）。seed 2–5 では一致しない。→ 5 runs は同一分割で、変動は学習の非決定性によるもの（README の `--seed=1` と整合）。
- 評価キー: MSE は `mse_top20_de_non_dropout`（non-dropout top20 DE; `adata.uns['top_non_dropout_de_20']`）。`mse_de`（rank_genes_groups 上位 20）では一致しない。Pearson は論文式(6)の delta 版で、同じ遺伝子集合の `pearson_delta_top20_de_non_dropout` が整合（No-Change の Pearson は数値誤差のみで ~0 のため値自体での特定は不可）。
- 論文の DE 定義（"highest variance"）とは異なり、コード上は rank_genes_groups 由来の non-dropout 上位 20。
- No-Change の Seen 0/1 (0.912) は再計算値 (0.303) と一致しない（原因不明、未確認）。
- 著者 SharePoint は匿名ゲストリンクで取得可能だった（ログイン不要）: ckpt 12.1 GB、`gears_data`（norman/go.csv は GEARS dataverse 版と異なる 689,021 行版）、Fig. 2b の 5 run 個別値 pkl。""")

md("## 4. Computational Environment")
code('''def env_report():
    rep = {"python": platform.python_version(), "executable": sys.executable, "git": git_rev(), "host": platform.node()}
    for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "torch", "torch_geometric"]:
        try: rep[m] = __import__(m).__version__
        except Exception: pass
    try:
        import torch; rep.update(torch_cuda=torch.version.cuda)
    except Exception: pass
    return rep
ENV = env_report(); ENV''')
code('''DEVIATIONS += [
 {"item": "torch install", "original": "conda pytorch 2.3.1 + pytorch-cuda 11.8", "rba": "pip torch==2.3.1+cu118", "impact": "同一版・同一 CUDA。想定影響なし"},
 {"item": "unused packages", "original": "sclong.yml の全パッケージ（jax, scvi-tools 等）", "rba": "摂動タスクで import するもののみ", "impact": "なし（摂動コードが import しない）"},
 {"item": "GPU / DDP", "original": "4 GPU DDP, batch 16/GPU, accumulation 8 (実効 512)", "rba": "1 GPU (torchrun nproc=1), batch 16, accumulation 32, loss×0.25 (RBA_LOSS_SCALE)", "impact": "実効 batch・勾配スケールは一致。BN は GPU ごと batch 16 で同じ。データ順序・乱数は異なる"},
 {"item": "cell_graphs.pkl ctrl pairing", "original": "非固定 np.random（再現不能）", "rba": "np.random.seed(0) で固定して生成", "impact": "入力 ctrl 細胞の組合せが原著と異なる（原著も run 間で固定とは限らない）"},
 {"item": "scfm_gene2vec_file", "original": "README で未指定（既定値は著者環境パス）", "rba": "SharePoint の selected_gene2vec_27k.npy", "impact": "パス変更のみ"},
]
pd.DataFrame(DEVIATIONS)''')

md("## 5. Data Acquisition")
code('''prov = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t"); prov[["item", "md5", "size_bytes", "local_path"]]''')

md("## 6. Data Preprocessing（原著どおり: GEARS 前処理済み Norman をそのまま使用）")
code('''import anndata as ad
A = ad.read_h5ad(PROC_DIR / "data/norman/perturb_processed.h5ad", backed="r")
x = A[:2000].X[:]; x = x.toarray() if hasattr(x, "toarray") else x
PREPROC = {"expression_scale": "GEARS perturb_processed.h5ad の X（非整数・log 正規化値; layers['counts'] あり）",
           "n_cells": A.n_obs, "n_genes": A.n_vars, "n_conditions": A.obs.condition.nunique(), "X_max_first2000": float(x.max()),
           "dtype": str(x.dtype), "GO_filter": "なし（fork の load(exclude_pert=set())）",
           "source_of_definition": "GEARS/gears_reduce/pertdata.py load(); train_dual_ddp_reduce_dec.py L40-46"}
PREPROC''')

md("## 7. Original Data Split（fork の `PertData.prepare_split` で再生成。`scripts/papers/09_scLong/split_and_baselines.py`）")
code('''meta = json.load(open(RES_DIR / "baselines/meta_runpairing.json"))
SPLITS = {int(s): json.load(open(RES_DIR / f"splits/seed{s}.json")) for s in range(1, 6)}
rows = []
for s, v in meta["seeds"].items():
    r = {"seed": int(s), "split_md5": v["split_md5"], **{f"n_cond_{k}": v[k] for k in ("train", "val", "test")},
         **{f"n_cells_{k}": n for k, n in v["n_cells"].items()}, **v["test_subgroup_n"]}
    rows.append(r)
split_tab = pd.DataFrame(rows); split_tab.to_csv(RES_DIR / "split_summary.tsv", sep="\\t", index=False); split_tab''')
md("""原著報告: train 58,134 / val 6,792 / test 26,279 細胞（Main p.4, p.13）。再生成 seed 1: train 51,283（ctrl 7,353 含む）/ val 8,024 / test 31,898 → **細胞数は一致しない**（条件構成は No-Change 値の一致から seed 1 と判断）。
差の原因は未確認（原著の細胞数が別版・別 seed の記述である可能性、または数え方の違い）。
validation の使い方: 各 epoch 後に val `mse_de` 最小のモデルを保存し、test はそのモデルで評価（gears_ddp.py `train()`）→ **モデル選択のみ**。""")
code('''UNCONFIRMED += [
 {"item": "細胞数 train/val/test", "detail": "論文 58,134/6,792/26,279 vs 再生成 seed1 51,283/8,024/31,898。No-Change MSE は seed1 で一致"},
 {"item": "No-Change Seen 0/1", "detail": "報告 0.912 vs 再計算 0.303（他 3 区分は一致）。原因不明"},
 {"item": "ALM の未見遺伝子カテゴリ", "detail": "Seen 0/2,1/2,0/1 の ALM 値の計算方法は論文・SI・コードに記載なし"},
 {"item": "ALM Seen 2/2", "detail": "報告 ALM 0.135/0.846 は RBA Additive-Single (train+val, 全18条件) 0.069/0.964 と大きく異なる。ALM の学習データ・定義は不明"},
]''')

md("## 8. Original Benchmark Reproduction")
code('''# reported values: Source Data (Fig 2b / SI Table 1) and authors' per-run pkl
z = zipfile.ZipFile("/data/rba/raw/sclong_sharepoint/Source_Data.zip")
sd = {sh: pd.read_excel(z.open("Source Data/fig2b_bar_supptable1.xlsx"), sheet_name=sh) for sh in ["Mean squared error", "Pearson correlation"]}
runs = pickle.load(open("/data/rba/raw/sclong_sharepoint/results/norman_mse_pod_pearson.pkl", "rb"))
rep_rows = []
for metric, key in (("MSE", "Mean squared error"), ("Pearson", "Pearson correlation")):
    for m in sd[key].columns:
        v = sd[key][m].to_numpy(); per = np.asarray(runs[key][m])[8:].reshape(4, 5)
        for i, sg in enumerate(SUBS):
            rep_rows.append({"metric": metric, "subgroup": sg, "method": m, "reported_mean": v[2*i], "reported_sd": v[2*i+1],
                             "runs": per[i].round(4).tolist(), "sd_ddof1_from_runs": per[i].std(ddof=1), "sd_ddof0_from_runs": per[i].std()})
REPORTED = pd.DataFrame(rep_rows)
ALM = {("MSE", "Seen 0/2"): 0.346, ("Pearson", "Seen 0/2"): 0.716, ("MSE", "Seen 1/2"): 0.343, ("Pearson", "Seen 1/2"): 0.765,
       ("MSE", "Seen 2/2"): 0.135, ("Pearson", "Seen 2/2"): 0.846, ("MSE", "Seen 0/1"): 0.233, ("Pearson", "Seen 0/1"): 0.509}
NOCH = {("MSE", "Seen 0/2"): 0.503, ("Pearson", "Seen 0/2"): 0.017, ("MSE", "Seen 1/2"): 0.689, ("Pearson", "Seen 1/2"): 0.031,
        ("MSE", "Seen 2/2"): 0.604, ("Pearson", "Seen 2/2"): -0.016, ("MSE", "Seen 0/1"): 0.912, ("Pearson", "Seen 0/1"): -0.012}
REPORTED.pivot_table(index=["metric", "method"], columns="subgroup", values="reported_mean")[SUBS].round(3)''')
code('''# No-Change reproduction (deterministic given the split): identifies split seed and metric key
summ = pd.read_csv(RES_DIR / "baselines/summary.tsv", sep="\\t")
nc = summ[summ.method == "NoChange_ctrlmean"]
t = nc.pivot_table(index="seed", columns="subgroup", values="mse_top20_de_non_dropout")[SUBS]
t.loc["reported"] = [NOCH[("MSE", s)] for s in SUBS]
t2 = nc.pivot_table(index="seed", columns="subgroup", values="mse_de")[SUBS]
print("mse_top20_de_non_dropout (No-Change = control mean):"); display(t.round(3))
print("mse_de (rank_genes_groups top20):"); display(t2.round(3))
for s in SUBS:
    REPRO.append({"figure_table": "SI Table 1", "metric": "MSE", "subgroup": s, "split_or_seed": "split seed 1", "method": "No-Change",
                  "reported": NOCH[("MSE", s)], "reported_sd": np.nan, "reproduced": t.loc[1, s], "reproduced_sd": np.nan,
                  "n_rep_reported": "報告なし", "n_rep_reproduced": 1, "implementation": "reimplementation (deterministic) + original eval code",
                  "note": "No-Change = control mean"})''')
code('''# GPU timing test (batch 16 = original per-GPU batch). User decision 2026-12-12: full training NOT run.
tl = [l for l in open("/data/rba/logs/09_scLong/timing_bs16.log") if l.startswith("RBA_TIMING")]
TIM = json.loads(tl[-1].split(" ", 1)[1]); TIM["total_gpu_hours_5runs"] = 5 * TIM["run_hours_est_16ep"]
TIMING.append({"step": "timing_bs16 (GPU)", **TIM}); display(pd.Series(TIM).round(3))
# scLong fine-tuning runs: none (user decision). Code kept so the table shows "not run".
def parse_run(log):
    out = {}
    for line in open(log, errors="ignore"):
        m = re.match(r"test_(combo_seen0|combo_seen1|combo_seen2|unseen_single)_(mse_top20_de_non_dropout|pearson_delta_top20_de_non_dropout): (\\S+)", line.strip())
        if m: out[(m.group(1), m.group(2))] = float(m.group(3))
    return out
SG = {"combo_seen0": "Seen 0/2", "combo_seen1": "Seen 1/2", "combo_seen2": "Seen 2/2", "unseen_single": "Seen 0/1"}
run_logs = sorted(glob.glob("/data/rba/logs/09_scLong/rep*.log"))
RUNS = {Path(l).stem: parse_run(l) for l in run_logs}
RUNS = {k: v for k, v in RUNS.items() if v}
print("completed scLong runs:", list(RUNS))
for metric, key in (("MSE", "mse_top20_de_non_dropout"), ("Pearson", "pearson_delta_top20_de_non_dropout")):
    for g, s in SG.items():
        r = REPORTED[(REPORTED.metric == metric) & (REPORTED.subgroup == s) & (REPORTED.method == "scLong")].iloc[0]
        vals = [v[(g, key)] for v in RUNS.values() if (g, key) in v]
        REPRO.append({"figure_table": "Fig 2b / SI Table 1", "metric": metric, "subgroup": s, "split_or_seed": "split seed 1", "method": "scLong",
                      "reported": r.reported_mean, "reported_sd": r.reported_sd, "reproduced": np.mean(vals) if vals else np.nan,
                      "reproduced_sd": np.std(vals, ddof=1) if len(vals) > 1 else np.nan, "n_rep_reported": 5, "n_rep_reproduced": len(vals),
                      "implementation": "official_modified (single-GPU patch)", "note": "" if vals else "実施せず（ユーザー判断 2026-12-12、見積もり 1 run ≈173 GPU h）"})
def repro_table(rows):
    df = pd.DataFrame(rows)
    df["abs_diff"] = df["reproduced"] - df["reported"]
    df["rel_diff"] = np.where(df["reported"].abs() > 1e-12, df["abs_diff"] / df["reported"].abs(), np.nan)
    for tol in (0.05, 0.10, 0.20): df[f"within_{int(tol*100)}pct"] = df["rel_diff"].abs() <= tol
    return df
repro_table(REPRO)''')

md("## 9–10. Additive-Single / Additive-Regression（`split_and_baselines.py --pairing`。学習は train / train+val の条件平均のみ。set mode: `A+ctrl` と `ctrl+A` は同一遺伝子として細胞数重みでプール。予測 = 原著手法と同じ入力 ctrl 細胞平均 + 加法シフト）")
code('''pc = pd.read_csv(RES_DIR / "baselines/per_condition_metrics_runpairing.tsv", sep="\\t")
sr = pd.read_csv(RES_DIR / "baselines/summary_runpairing.tsv", sep="\\t")
add = sr[sr.method.str.startswith("Additive")]
add.pivot_table(index=["method", "subgroup"], columns="seed", values=["mse_top20_de_non_dropout", "pearson_delta_top20_de_non_dropout", "n"]).round(3)''')
code('''pd.DataFrame({s: {k: (v[k]["lambda"], v[k]["sel"], f'rank {v[k]["rank"]}/{v[k]["n_params"]}') for k in v if k.startswith("regression")}
              for s, v in meta["seeds"].items()}).T''')

md("## 11. Baseline Audit（適用率と原著尺度での比較）")
code('''app = pd.concat([pd.read_csv(f, sep="\\t") for f in sorted(glob.glob(str(RES_DIR / "baselines/applicability_seed*_*.tsv")))])
APPL = app.groupby(["seed", "info_scope", "subgroup"]).agg(n_test=("condition", "size"), n_single_applicable=("additive_single_applicable", "sum"),
        n_regression_estimable=("additive_regression_estimable", "sum")).reset_index()
APPL["rate_single"] = APPL.n_single_applicable / APPL.n_test; APPL["rate_regression"] = APPL.n_regression_estimable / APPL.n_test
APPL["figure_table"] = "Fig 2b / SI Table 1"; APPL["original_split"] = APPL.seed == 1
APPLIC.append(APPL)
APPL[APPL.seed == 1]''')
md("""GEARS 定義の Seen 2/2（両遺伝子とも第 1 段階で train 遺伝子）18 条件のうち、train のみでは 14 条件が適用可能。残り 4 条件は構成遺伝子の単独摂動が第 2 段階で validation に移り、train に一切現れない（= 原著の定義上は seen だが、実際の学習データでは未観測）。Seen 0/2, 1/2, 0/1 は train / train+val とも適用 0 件。""")
code('''s1 = app[(app.seed == 1) & (app.subgroup == "Seen 2/2")].pivot_table(index="condition", columns="info_scope", values="additive_single_applicable")
s1''')
code('''# Report-value reference comparison (§6.4, secondary): Seen 2/2, all 18 conditions = train+val scope only
cmp_rows = []
for metric, key in (("MSE", "mse_top20_de_non_dropout"), ("Pearson", "pearson_delta_top20_de_non_dropout")):
    for m in ["GEARS", "Geneformer", "scGPT", "scFoundation", "UCE", "scLong"]:
        r = REPORTED[(REPORTED.metric == metric) & (REPORTED.subgroup == "Seen 2/2") & (REPORTED.method == m)].iloc[0]
        cmp_rows.append({"metric": metric, "method": m, "value": r.reported_mean, "sd": r.reported_sd, "n_cond": 18, "source": "reported (5 runs)"})
    cmp_rows.append({"metric": metric, "method": "ALM (original)", "value": ALM[(metric, "Seen 2/2")], "sd": np.nan, "n_cond": 18, "source": "reported"})
    cmp_rows.append({"metric": metric, "method": "No-Change", "value": NOCH[(metric, "Seen 2/2")], "sd": np.nan, "n_cond": 18, "source": "reported"})
    for nm in ["AdditiveSingle", "AdditiveRegression"]:
        for scope, n in (("trainval", 18), ("train", 14)):
            q = pc[(pc.method == f"{nm}_{scope}") & (pc.seed == 1) & (pc.subgroup == "Seen 2/2")]
            cmp_rows.append({"metric": metric, "method": f"{nm} ({scope})", "value": q[key].mean(), "sd": np.nan, "n_cond": len(q),
                             "source": "RBA (deterministic)" + ("" if len(q) == 18 else "; applicable subset only - not comparable to 18-condition values")})
CMP = pd.DataFrame(cmp_rows); CMP.to_csv(RES_DIR / "seen22_reported_vs_additive.tsv", sep="\\t", index=False)
CMP.round(4)''')
code('''# bootstrap CI (condition-level, 10,000) of the additive means on Seen 2/2 (split seed 1) - additive models only
rng = np.random.default_rng(0); BOOT = []
for nm in ["AdditiveSingle_train", "AdditiveRegression_train", "AdditiveSingle_trainval", "AdditiveRegression_trainval"]:
    q = pc[(pc.method == nm) & (pc.seed == 1) & (pc.subgroup == "Seen 2/2")]
    for key in ("mse_top20_de_non_dropout", "pearson_delta_top20_de_non_dropout"):
        v = q[key].to_numpy(); b = v[rng.integers(0, len(v), (10000, len(v)))].mean(1)
        BOOT.append({"method": nm, "metric": key, "n": len(v), "mean": v.mean(), "ci_low": np.quantile(b, .025), "ci_high": np.quantile(b, .975)})
pd.DataFrame(BOOT).round(4)''')
code('''# Figure: Fig 2b layout + additive models (Seen 2/2 only; other subgroups not applicable)
colors = {'GEARS': '#FFCC99', 'Geneformer': '#99CC99', 'scGPT': '#FF9999', 'scFoundation': '#D1B26F', 'UCE': '#99FFCC', 'scLong': '#CC99FF',
          'Additive-Single (train+val)': '#4C72B0', 'Additive-Regression (train+val)': '#1B9E77'}
fig, axs = plt.subplots(1, 2, figsize=(9, 2.6))
for ax, (metric, key) in zip(axs, (("MSE", "mse_top20_de_non_dropout"), ("Pearson", "pearson_delta_top20_de_non_dropout"))):
    w = 1.0 / 10
    for j, m in enumerate(list(colors)):
        for i, s in enumerate(SUBS):
            if m.startswith("Additive"):
                if s != "Seen 2/2": continue
                nm = "AdditiveSingle_trainval" if "Single" in m else "AdditiveRegression_trainval"
                q = pc[(pc.method == nm) & (pc.seed == 1) & (pc.subgroup == s)]
                ax.bar(i + j * w, q[key].mean(), w, color=colors[m], label=m if i == 2 else None, hatch="//")
            else:
                r = REPORTED[(REPORTED.metric == metric) & (REPORTED.subgroup == s) & (REPORTED.method == m)].iloc[0]
                ax.bar(i + j * w, r.reported_mean, w, yerr=r.reported_sd, color=colors[m], label=m if i == 0 else None)
    ax.set_xticks(np.arange(4) + 3.5 * w); ax.set_xticklabels(SUBS); ax.set_ylabel(metric + " (top20 DE)")
    ax.spines["right"].set_visible(False); ax.spines["top"].set_visible(False)
axs[1].legend(fontsize=6, frameon=False, bbox_to_anchor=(1.0, 1.0))
fig.suptitle("scLong Fig 2b (reported values, split seed 1) + RBA additive models (Seen 2/2, train+val scope, all 18 conditions; hatched)", fontsize=7)
fig.tight_layout(); fig.savefig(FIG_DIR / "fig2b_reported_plus_additive.png", dpi=150); fig.savefig(FIG_DIR / "fig2b_reported_plus_additive.svg")''')

md("## 12. Metric Audit（Phase 4 で実施。ここでは未実施）")
md("## 13. Ablation Audit（文献上: 非加法成分を除く比較なし。追加実行は承認後）")
md("""## 14. Claim Audit（暫定）
不確かさの階層（判定前に記述）: 原著は **split 1 つ（seed 1）× 学習 5 runs**。加法モデルは決定論的。
主解析の CI: split が 1 つなので、test 条件単位の対応付き bootstrap（10,000 回）で Δ = M(scLong) − M(D) を推定（scLong は 5 run 平均の条件別予測を使用）。遺伝子クラスター bootstrap を感度解析とする。
scLong の条件別予測は再現実行（GPU）が必要だが、**ユーザー判断（2026-12-12）により本学習は実施しない**（実測見積もり 1 run ≈173 GPU h、5 run ≈860 GPU h）。
→ Seen 2/2 の主判定は「判定不能（再現未完了）」で確定。報告値参照比較（§6.4）は副次として残す。""")
code('''for cid in ["C1", "C3"]:
    for metric in ["MSE", "Pearson"]:
        for d in ["Additive-Single", "Additive-Regression"]:
            CLAIMS.append({"claim_id": cid, "metric": metric, "subgroup": "Seen 2/2", "additive_model": d, "n_applicable": 14, "n_total": 18,
                           "delta": np.nan, "ci_low": np.nan, "ci_high": np.nan, "ci_method": "paired condition bootstrap (planned)",
                           "sig_direction": "", "rank_reversal_point_estimate": "", "equivalence_margin": "not set (v0.3)", "tost_result": "",
                           "verdict": "判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）",
                           "note": "副次（報告値参照比較 §6.4）: 全18条件・train+val 加法で、加法モデルが scLong 報告値を点推定で上回る（MSE・Pearson とも）。主判定ではない"})
        for s in ["Seen 0/2", "Seen 1/2", "Seen 0/1"]:
            for d in ["Additive-Single", "Additive-Regression"]:
                CLAIMS.append({"claim_id": cid, "metric": metric, "subgroup": s, "additive_model": d, "n_applicable": 0, "n_total": None,
                               "verdict": "判定不能（加法比較不能）", "note": "train / train+val とも適用 0 件"})
for metric in ["MSE", "Pearson"]:
    for s in ["Seen 0/2", "Seen 0/1"]:
        for d in ["Additive-Single", "Additive-Regression"]:
            CLAIMS.append({"claim_id": "C2", "metric": metric, "subgroup": s, "additive_model": d, "n_applicable": 0, "verdict": "判定不能（加法比較不能）"})
pd.DataFrame(CLAIMS)[["claim_id", "metric", "subgroup", "additive_model", "n_applicable", "verdict"]]''')
md("## 15. Limitations\n`DEVIATIONS`・`UNCONFIRMED` を参照。加法モデルの比較は Seen 2/2（14/18 条件、train+val で 18/18）に限られ、原著の主張の中心である Seen 0/1・0/2 には適用できない。")
code('''pd.DataFrame(UNCONFIRMED)''')
md("## 16. Summary（保存）")
code('''def save_outputs():
    out = {"repro": repro_table(REPRO), "applicability": pd.concat(APPLIC) if APPLIC else pd.DataFrame(),
           "claims": pd.DataFrame(CLAIMS), "deviations": pd.DataFrame(DEVIATIONS), "unconfirmed": pd.DataFrame(UNCONFIRMED),
           "timing": pd.DataFrame(TIMING), "reported_fig2b": REPORTED}
    for k, v in out.items(): v.to_csv(RES_DIR / f"{k}.tsv", sep="\\t", index=False)
    (RES_DIR / "environment.json").write_text(json.dumps(ENV, indent=2, default=str))
    (RES_DIR / "config.json").write_text(json.dumps(CONFIG, indent=2, default=str))
    return {k: len(v) for k, v in out.items()}
save_outputs()''')
nb.cells = C
nbf.write(nb, "/home/ubuntu/rba-experiments/notebooks/09_scLong.ipynb")
