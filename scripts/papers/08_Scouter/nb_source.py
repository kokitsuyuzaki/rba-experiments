# %% [markdown]
# # RBA Notebook — `08 Scouter`
#
# **Retrospective Benchmark Audit** — `templates/RBA.ipynb` に基づく。Phase 2（原著ベンチマーク再現）+ Phase 3（Baseline Audit・暫定 Claim Audit）。
# データ・前処理・分割・評価尺度・集計は**原著（Scouter, Nat Comput Sci 2025）の条件**に従う（`docs/experiment_plan.md` v0.3）。
#
# - kernel: `rba-scouter`（`envs/08_Scouter.yml`）。Scouter の学習は GPU キュー（`scripts/gpu_run.sh`）で別途実行し、本 Notebook はその出力を読み込む。
# - 生成元: `scripts/papers/08_Scouter/nb_source.py`（percent 形式）→ `build_notebook.py`。
# - 原著の**報告値**（Zenodo deposit / scouter_misc の `results/norman.csv`）と RBA の**再現値**は別の列に記録する。

# %% [markdown]
# ## 0. Setup（設定・キャッシュ・記録用の表）

# %%
import json, hashlib, os, platform, subprocess, sys, time, pickle, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra

PAPER_ID, METHOD = "08", "Scouter"
RUN_DIR   = Path(f"/data/rba/runs/{PAPER_ID}_{METHOD}")      # large outputs (not in git)
PROC_DIR  = Path(f"/data/rba/processed/{PAPER_ID}_{METHOD}")
RES_DIR   = REPO / "results" / f"{PAPER_ID}_{METHOD}"         # small tables (in git)
FIG_DIR   = RES_DIR / "figures"
for d in (RUN_DIR, PROC_DIR, RES_DIR, FIG_DIR): d.mkdir(parents=True, exist_ok=True)
assert os.path.ismount("/data"), "/data is not mounted - stop (CLAUDE.md §4)"
os.environ.setdefault("OMP_NUM_THREADS", "4")

CONFIG = {
    "dataset": "Norman 2019, GEARS-processed (Dataverse datafile 6154020, perturb_processed.h5ad md5 0b7f5cd203a27ff6e54c242213885ccc)",
    "split_main": "Scouter subgroup() split (scouter_misc code/Scouter/run_scouter_norman.py L47-80), split seed 1-5",
    "split_comparators": "GEARS simulation split (cell-gears 0.1.2, GO-filtered), seed 1-5 (GEARS/biolord in Fig. 2e,f)",
    "seeds": [1, 2, 3, 4, 5], "model_seed": 24,
    "embedding_main": "scELMo Gene-GPT 3.5 (ensem_emb_gpt3.5all_new.pickle) - as in run_scouter_norman.py L92",
    "embedding_sensitivity": "GenePT V1 GPT_3_5_gene_embeddings.pickle (paper text says GenePT)",
    "metric": "NormMSE and 1-PCC(delta) on top-20 non-dropout DEGs (all data, perturbed genes removed); pooled median over 5 splits",
    "info_scope_primary": "train", "info_scope_sensitivity": "train+val", "additive_mode": "set",
    "regression_lambdas": [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], "regression_cv_folds": 5, "regression_cv_seed": 0,
    "uncertainty": "per-split median difference, t-interval over splits (df = n_splits-1), 95%",
    "figure_ci": "pooled median, 50% bootstrap CI (as Fig. 2e,f; 1000 resamples, seed 0)",
}

def git_rev():
    try: return subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception: return "unknown"

def cached(name, fn, inputs: dict, seed=None):
    """Run fn() once; store result (pickle) + provenance (json). Key = name + inputs + seed."""
    key = hashlib.sha1(json.dumps({"name": name, "inputs": inputs, "seed": seed}, sort_keys=True, default=str).encode()).hexdigest()[:12]
    obj, meta = RUN_DIR / "cache" / f"{name}_{key}.pkl", RUN_DIR / "cache" / f"{name}_{key}.json"
    obj.parent.mkdir(exist_ok=True)
    if obj.exists():
        print(f"[cache hit] {obj.name}", json.loads(meta.read_text())["created"]); return pd.read_pickle(obj)
    t0 = time.time(); res = fn(); dt = time.time() - t0
    pd.to_pickle(res, obj)
    meta.write_text(json.dumps({"name": name, "inputs": inputs, "seed": seed, "git": git_rev(),
                                "created": datetime.now(timezone.utc).isoformat(), "seconds": dt}, indent=2, default=str))
    TIMING.append({"step": name, "seconds": round(dt, 1), "cache_key": key}); return res

TIMING = []
REPRO, APPLIC, CLAIMS, DEVIATIONS, UNCONFIRMED = [], [], [], [], []

import anndata as ad
from scipy import stats
from sklearn.metrics import mean_squared_error as skmse
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEP  = Path("/data/rba/raw/scouter_zenodo17239635/scouter_deposit")   # Zenodo 10.5281/zenodo.17239635 (members extracted)
MISC = Path("/data/rba/cache/08_Scouter/src/scouter_misc")             # GitHub scouter_misc @ 6f2c83e
H5   = PROC_DIR / "gears_data/norman/perturb_processed.h5ad"           # symlink to shared raw
RUN_MAIN, RUN_GENEPT, RUN_GSPLIT = RUN_DIR / "scouter_scelmo", RUN_DIR / "scouter_genept_v1", RUN_DIR / "scouter_scelmo_gears_split"
SUBS = ["seen2", "seen1", "seen0"]           # two-gene subgroups of Fig. 2e,f
METRICS = ["NormMSE", "1-PCC"]

# %% [markdown]
# ## 1. Paper Information
# | 項目 | 内容 | 出典 |
# |---|---|---|
# | Title | Scouter predicts transcriptional responses to genetic perturbations with large language model embeddings | 本文 |
# | Authors / Year / Venue | Ouyang Zhu, Jun Li / 2025（issue 2026）/ Nature Computational Science 6:21–28（Brief Communication） | 本文 |
# | DOI / Preprint | 10.1038/s43588-025-00912-8 / bioRxiv 10.1101/2024.12.06.627290 | 本文 |
# | Official code (commit) | `PancakeZoy/scouter` fe2a73b（scouter-learn 0.1.10 + bf763aa 修正）, `PancakeZoy/scouter_misc` 6f2c83e, Zenodo 10.5281/zenodo.17239635（`scouter_deposit.zip`, md5 9fc6406670c7b0826ba63369bf8b3402） | GitHub / Zenodo API |
# | Literature audit | `docs/literature/08_Scouter.md` | |

# %% [markdown]
# ## 2. Original Claims（主要比較は評価前に指定）
#
# | Claim ID | 主張（引用） | 根拠 Figure | 尺度 | サブグループ | 主要比較か |
# |---|---|---|---|---|---|
# | C1 | "Scouter substantially outperforms biolord and GEARS, with MSE and 1 − PCC values that are less than a half (34.7% and 38.2%) of those of biolord and less than a quarter (21.2% and 22.6%) of those of GEARS." | Fig. 2e,f（SD: Fig2f/g; scouter_misc `results/norman.csv`） | normalized MSE, 1−PCC（top-20 non-dropout DEG） | seen0 / seen1 / seen2（2 遺伝子） | **yes**（尺度 2 × サブグループ 3） |
# | C2 | Abstract: "... reducing errors from state-of-the-art GO-term-based methods (GEARS and biolord) by half or more." | Fig. 2a,b,e,f | 同上 | 単独 + 2 遺伝子 | 副（C1 の要約。2 遺伝子部分は C1 で判定） |
# | C3 | "Scouter's performance is even more pronounced in two-gene perturbation cases compared to single-gene cases." | Fig. 2e,f vs 2a,b | 同上 | single vs seen* | 副（加法モデルは単独摂動に定義されないため加法比較の対象外） |
# | C4 | 非加法性: "the response to a two-gene perturbation can often be markedly different from the sum ... Scouter outperforms GEARS in this regard." | SI Sec. 3, SI Fig. 6–9 | GI スコア | 72 組合せ | 副（Phase 4 で扱う。今回は判定しない） |
# | C5 | 基盤モデル比較（scGPT, scELMo, scFoundation） | Fig. 2l–n | 同上 | single/seen* | 副（今回は再実行しない。報告値のみ記録） |
#
# **主要比較（事前指定）**: C1 の 6 単位（{NormMSE, 1−PCC} × {seen0, seen1, seen2}）。各単位で Scouter（A）と Additive-Single / Additive-Regression（D）を**別々に**判定する。
# 他は副次的比較で多重性の補正はしない（Holm 補正 p 値を参考に併記）。
#
# **原著の比較構造（重要）**: Fig. 2e,f の Scouter は独自 `subgroup()` 分割、GEARS・biolord は GEARS simulation 分割で評価されており、
# **test 組合せは手法間で異なる**（文献監査 §7）。主解析はこの原著の比較を原著どおり再現する。同一 test 集合での比較は §11b の**追加解析**として分離する。

# %% [markdown]
# ## 3. Literature Audit（Phase 2 で判明した点・訂正）
# - Zenodo deposit（4.15 GB zip）は**中身を range 読み出しで確認**し、Norman 関連のみ抽出した（全体はダウンロードしていない）。含まれるもの: Fig. 2e,f の元になった
#   `results/Scouter/Scouter_norman_{1..5}.pkl`・`Scouter_norman_result.csv`、`results/GEARS/GEARS_norman_*`・`results/biolord/biolord_norman_*`（予測値）、`results/degs_all.pkl`、
#   学習スクリプト（GitHub 版と diff なし）、scGPT/scELMo 比較の出力、GI 用 split・モデル。**データ（h5ad）と埋め込みは含まれない**（`data/README.md` のみ）。
# - deposit・GitHub とも Norman の Scouter は `embd_path_list['scELMo']` を使う（`run_scouter_norman.py` L92）。本文 Methods は GenePT（ada-002）と記述。→ **主解析は scELMo（数値を生成した実装）**、GenePT V1 は感度解析（§8.4）。
# - Fig. 2e,f の GEARS/biolord の test 集合は、cell-gears 0.1.2（GO フィルタ後）で再生成した GEARS simulation split（seed 1–5）と**全 20 単位で完全一致**（§7）。
#   文献監査で未確認だった「single 185 行」の理由: GEARS の `unseen_single` は `A+ctrl` と `ctrl+A` を別条件として数える（26 遺伝子 / split, 計 185 ラベル）。
# - Scouter の `subgroup()` 分割は anndata 0.12 / pandas 2.2 でも原著 test 集合と**全 20 単位で完全一致**（§7）。
# - コード所見: `Scouter.train()` の early stopping は `best_model_state_dict = self.network.state_dict()`（L220）で**複製せずに参照を保持**するため、
#   最後に `load_state_dict` しても実質的に**最終 epoch の重み**が使われる（PyTorch の state_dict はパラメータテンソルへの参照を返す）。原著の数値もこの挙動で生成されたと考えられるため修正しない。

# %% [markdown]
# ## 4. Computational Environment

# %%
def env_report():
    rep = {"python": platform.python_version(), "executable": sys.executable, "git": git_rev(), "host": platform.node()}
    for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "torch", "sklearn"]:
        try: rep[m] = __import__(m).__version__
        except Exception: pass
    try:
        import importlib.metadata as im; rep["scouter-learn"] = im.version("scouter-learn")
    except Exception: rep["scouter-learn"] = "not installed in this env"
    try:
        import torch; rep.update(cuda_available=torch.cuda.is_available(), torch_cuda=torch.version.cuda)
    except Exception: pass
    try: rep["nvidia_driver"] = subprocess.check_output(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"], text=True).strip()
    except Exception: pass
    rep["scouter_git"] = "fe2a73bdda02c9ec639bd55dabe758da2f7ff335"; rep["scouter_misc_git"] = "6f2c83e5a32505038060155ca8257fa094732e35"
    return rep
ENV = env_report(); ENV

# %%
run_infos = {}
for tag, d in [("main_scelmo", RUN_MAIN), ("sens_genept_v1", RUN_GENEPT), ("add_gears_split", RUN_GSPLIT)]:
    for s in CONFIG["seeds"]:
        f = d / f"run_info_{s}.json"
        if f.exists(): run_infos[(tag, s)] = json.loads(f.read_text())
RUNINFO = pd.DataFrame([{"run": k[0], "split": k[1], "device": v["device"], "torch": v["torch"], "n_epochs_run": v["n_epochs_run"],
                         "seconds_train": round(v["seconds_train"], 1), "seconds_total": round(v["seconds_total"], 1),
                         "peak_vram_gb": round(v["peak_vram_gb"] or 0, 3), "n_train_cells": v["n_train_cells"], "n_val_cells": v["n_val_cells"],
                         "n_test_cells": v["n_test_cells"], "unmatched_genes": len(v["unmatched_genes"])} for k, v in run_infos.items()])
RUNINFO

# %%
DEVIATIONS += [
    {"item": "environment", "original": "unpinned (setup.py lower bounds); A40 GPU; Python 3.11 (pyc in deposit)",
     "rba": f"python {ENV['python']}, torch {ENV.get('torch')}, scanpy {ENV.get('scanpy')}, anndata {ENV.get('anndata')}; NVIDIA L40S",
     "impact": "GPU/library differences may change training trajectories (results/README.md: exact reproducibility across PyTorch releases not guaranteed)"},
    {"item": "scouter package", "original": "pip install scouter-learn (version not recorded)", "rba": "git fe2a73b (= 0.1.10 + bf763aa fix of key_label in split_TrainVal; no effect with key_label='condition')", "impact": "none expected"},
    {"item": "runner script", "original": "code/Scouter/run_scouter_norman.py", "rba": "scripts/papers/08_Scouter/run_scouter_norman_rba.py (diff saved: run_scouter_norman.diff): paths as arguments, one split per call, extra outputs saved; training/evaluation calls unchanged", "impact": "none expected"},
]

# %% [markdown]
# ## 5. Data Acquisition
# 取得記録の正本は `results/08_Scouter/provenance.tsv`。

# %%
PROV = pd.read_csv(RES_DIR / "provenance.tsv", sep="\t")
PROV

# %% [markdown]
# ## 6. Data Preprocessing
# Scouter は GEARS 前処理済み `perturb_processed.h5ad` をそのまま使う（`run_scouter_norman.py` L91–97）。条件名は `condition_sort` で `A+B`=`B+A`、`ctrl+A`→`A+ctrl` に統一。
# Scouter 側は GO フィルタを**行わない**（GEARS の `PertData.load` は行う）。埋め込みにない遺伝子を含む条件は `setup_ad` で除外されるが、scELMo・GenePT V1 とも Norman の 105 遺伝子すべてを含む（除外 0）。

# %%
adata = ad.read_h5ad(H5)
X = adata.X.tocsr()
GENES = adata.var.gene_name.astype(str).tolist()
LAB_RAW = adata.obs.condition.astype(str).values
LAB = np.array(["+".join(sorted(c.split("+"))) for c in LAB_RAW])            # Scouter condition_sort
rs = np.asarray(X[:5000].expm1().sum(axis=1)).ravel()
PREPROC = {"expression_scale": "log1p of size-factor normalised counts (GEARS-processed; expm1 row sums below)",
           "n_cells": adata.n_obs, "n_genes": adata.n_vars, "dtype": str(X.dtype), "X_max": float(X.max()),
           "expm1_rowsum_first5000_min_median_max": [float(rs.min()), float(np.median(rs)), float(rs.max())],
           "n_conditions_raw_labels": int(pd.Series(LAB_RAW).nunique()), "n_conditions_scouter_labels": int(pd.Series(LAB).nunique()),
           "n_ctrl_cells": int((LAB == "ctrl").sum()),
           "n_single_scouter": int(sum(("ctrl" in c.split("+")) and c != "ctrl" for c in set(LAB))),
           "n_combo_scouter": int(sum("ctrl" not in c.split("+") for c in set(LAB))),
           "source_of_definition": "scouter_misc code/Scouter/run_scouter_norman.py L91-110; scouter ScouterData.setup_ad"}
PREPROC

# %% [markdown]
# 照合: 91,205 細胞・5,045 遺伝子・単独 105・組合せ 131（文献監査 §5 の SD Fig1d と一致）。expm1 の行和は一定ではない（GEARS 前処理の正規化方法の詳細は未確認のまま。原著どおりスケールは変更しない）。

# %%
# pseudobulk means per canonical condition (set mode; 'A+ctrl' == 'ctrl+A'), computed once from all cells.
MEANS = cached("pseudobulk_set", lambda: ra.pseudobulk(X, LAB_RAW, genes=GENES, mode="set"), {"h5ad_md5": "0b7f5cd203a27ff6e54c242213885ccc"})
POS = {k: i for i, k in enumerate(MEANS.index)}
CTRL = MEANS.iloc[POS[()]].to_numpy(dtype=np.float64)     # all control cells (== Scouter train ctrl: ctrl is in every set)
def key(label):  return ra.canonical_condition(label)       # 'A+ctrl' -> ('A',), 'B+A' -> ('A','B')
def truth(label): return MEANS.iloc[POS[key(label)]].to_numpy(dtype=np.float64)
DEG = pickle.load(open(DEP / "results/degs_all.pkl", "rb"))["norman"]   # published: top-20 non-dropout DEG minus perturbed genes (get_degs.py)
print(len(MEANS), "conditions;", len(DEG), "DEG entries")

# %% [markdown]
# ## 7. Original Data Split
# - **Scouter**: `subgroup(list(adata.obs.condition.unique()), seed=split)`。単独を test/val/train = 20/5/75%、組合せを「構成遺伝子の単独が train に何個あるか」で seen0/1/2 に分け、各群を 20/10/70%。
#   本文 Methods の「80% を 90/10 に分割（GEARS・biolord に準拠）」とは異なる（論文とコードの不一致, 文献監査 §7）。分割表は `scripts/papers/08_Scouter/run_scouter_norman_rba.py` の `subgroup()`（原著コードの複製）で生成。
# - **GEARS / biolord**: GEARS simulation split（`prepare_split('simulation', seed)`; cell-gears 0.1.2, GO フィルタ後; `make_gears_splits.py`）。
# - validation の使われ方: Scouter = 各 epoch の val loss による early stopping（patience 5, 改善 >0.001）と（参照保持のため実質無効な）best model 復元、
#   およびハイパーパラメータ（λ, lr, γ）のグリッド選択（全 split の val 平均; 本文 "Selection of hyperparameters"）。学習データには統合しない。
#   GEARS = val での best model 選択。biolord = `split{seed}` の 'test'（= GEARS val）で early stopping（patience 200 = max_epochs のため実質停止しない）。

# %%
SC_SPLIT = {s: pd.read_csv(PROC_DIR / f"scouter_split_table_{s}.tsv", sep="\t", index_col=0) for s in CONFIG["seeds"]}
GE_SPLIT = pd.read_csv(PROC_DIR / "gears_split/gears_split_conditions.tsv", sep="\t")
GSUB = {"unseen_single": "single", "combo_seen0": "seen0", "combo_seen1": "seen1", "combo_seen2": "seen2"}
GE_SPLIT["subgroup"] = GE_SPLIT.gears_subgroup.map(GSUB).fillna("")
PUB = pd.read_csv(DEP / "results/norman.csv", index_col=0)             # Fig. 2e,f source table (per perturbation)
assert PUB.equals(pd.read_csv(MISC / "results/norman.csv", index_col=0)), "deposit and GitHub norman.csv differ"
PUB["cond"] = [i.split("_")[1] if m == "biolord" else i for i, m in zip(PUB.index, PUB.Method)]

rows = []
for s in CONFIG["seeds"]:
    t = SC_SPLIT[s]
    if (RUN_MAIN / f"split_table_{s}.tsv").exists():
        assert t.equals(pd.read_csv(RUN_MAIN / f"split_table_{s}.tsv", sep="\t", index_col=0)), "split used in GPU run differs"
    for sg in ["single"] + SUBS:
        reg = set(t[(t.group == "test") & (t.subgroup == sg)].index)
        pub = set(PUB[(PUB.Method == "Scouter") & (PUB.split == s) & (PUB.subgroup == sg)].cond)
        regg = set(GE_SPLIT[(GE_SPLIT.seed == s) & (GE_SPLIT.group == "test") & (GE_SPLIT.subgroup == sg)].condition)
        pubg = set(PUB[(PUB.Method == "GEARS") & (PUB.split == s) & (PUB.subgroup == sg)].cond)
        pubb = set(PUB[(PUB.Method == "biolord") & (PUB.split == s) & (PUB.subgroup == sg)].cond)
        rows.append({"split": s, "subgroup": sg, "scouter_test_regen": len(reg), "scouter_test_published": len(pub), "scouter_identical": reg == pub,
                     "gears_test_regen": len(regg), "gears_test_published": len(pubg), "gears_identical": regg == pubg, "biolord_identical": regg == pubb,
                     "overlap_scouter_vs_gears_test(canonical)": len({key(c) for c in reg} & {key(c) for c in regg})})
SPLITCHK = pd.DataFrame(rows); SPLITCHK

# %%
def set_sizes(tab, by):
    return tab.groupby(by).size().unstack(fill_value=0)
sc_sizes = pd.concat({s: SC_SPLIT[s].assign(kind=np.where(SC_SPLIT[s].subgroup == "single", "single", "combo")).groupby(["group", "kind"]).size() for s in CONFIG["seeds"]}, axis=1).T
ge_sizes = GE_SPLIT.assign(kind=np.where(GE_SPLIT.condition == "ctrl", "ctrl", np.where(GE_SPLIT.condition.str.contains("ctrl"), "single_label", "combo"))).groupby(["seed", "group", "kind"]).size().unstack([1, 2], fill_value=0)
display(sc_sizes); display(ge_sizes)

# %% [markdown]
# Scouter split の train/val/test は 5 split とも条件数が同じ（単独 79/5/21、組合せは seen 群ごとの 70/10/20%）。test の組合せ数は split 1–5 で 26/25/24/25/25 と少ない（seen0 は 1–2 件）。

# %% [markdown]
# ## 8. Original Benchmark Reproduction
# ### 8.1 原著評価コードの確認（公開予測値の再評価）
# `Combine_Results.ipynb` cell 0 の `read_metric`（GEARS/biolord 用）を複製し、deposit の予測 pkl から `norman.csv` が再現されるかを確認する。
# Scouter は `Scouter.evaluate()`（Pred = 300 予測細胞の平均, Ctrl = train 対照平均, Truth = 当該条件の全細胞平均）を deposit の pkl（DEG 上の予測細胞）で再計算する。

# %%
EXCLUDE = ['GARS', 'WDR61', 'C12orf45', 'INTS2', 'POLR2B', 'ZNF720', 'PRELID3B', 'C5orf30', 'SPATA5L1']   # Combine_Results cell 0
def read_metric(path, method):
    """Copy of scouter_misc code/plot_main/Combine_Results.ipynb cell 0 read_metric (dataset='norman')."""
    dict_split = pickle.load(open(path, "rb")); out = {}
    for k, v in dict_split.items():
        if any(g in k for g in EXCLUDE): continue
        true, pred, ctrl, _ = v.values()
        pert_key = k.split("_")[1] if method == "biolord" else k
        pert_key = "+".join(sorted(pert_key.split("+")))
        de_idx = DEG[pert_key]
        t, p, c = true[de_idx], pred[de_idx], ctrl[de_idx]
        out[k] = {"NormMSE": skmse(t, p) / skmse(t, c), "Pearson": stats.pearsonr(t - c, p - c)[0]}
    return pd.DataFrame.from_dict(out, orient="index")

def published_comparators():
    rows = []
    for meth, d in [("GEARS", "GEARS"), ("biolord", "biolord")]:
        for s in CONFIG["seeds"]:
            for sg, g in [("single", "unseen_single"), ("seen0", "combo_seen0"), ("seen1", "combo_seen1"), ("seen2", "combo_seen2")]:
                m = read_metric(DEP / f"results/{d}/{d}_norman_{g}_{s}.pkl", meth)
                rows.append(m.assign(split=s, subgroup=sg, Method=meth))
    df = pd.concat(rows); df["1-PCC"] = 1 - df["Pearson"]
    return df
CMP = cached("published_comparators_reeval", published_comparators, {"deposit": "zenodo17239635"})
CMP["cond"] = [i.split("_")[1] if m == "biolord" else i for i, m in zip(CMP.index, CMP.Method)]
chk = []
for meth in ["GEARS", "biolord"]:
    a = CMP[CMP.Method == meth].reset_index(drop=True); b = PUB[PUB.Method == meth].reset_index(drop=True)
    chk.append({"method": meth, "n_reeval": len(a), "n_published": len(b), "same_order_labels": bool((a.cond.values == b.cond.values).all()),
                "max_abs_diff_NormMSE": float(np.abs(a.NormMSE.values - b.NormMSE.values).max()), "max_abs_diff_1-PCC": float(np.abs(a["1-PCC"].values - b["1-PCC"].values).max())})
pd.DataFrame(chk)

# %%
def scouter_pkl_metrics(path):
    d = pickle.load(open(path, "rb")); out = {}
    for k, v in d.items():
        p = v["Pred"].mean(axis=0); c = v["Ctrl"].mean(axis=0); t = v["Truth"].mean(axis=0)
        out[k] = {"NormMSE": skmse(t, p) / skmse(t, c), "Pearson": stats.pearsonr(t - c, p - c)[0], "n_deg": len(v["DE_idx"]),
                  "deg_equal_degs_all": list(map(int, v["DE_idx"])) == list(map(int, DEG[k]))}
    return pd.DataFrame.from_dict(out, orient="index")
SC_PUB_PKL = pd.concat([scouter_pkl_metrics(DEP / f"results/Scouter/Scouter_norman_{s}.pkl").assign(split=s) for s in CONFIG["seeds"]])
SC_PUB = PUB[PUB.Method == "Scouter"].copy()
m = SC_PUB.reset_index().merge(SC_PUB_PKL.reset_index(), on=["index", "split"], suffixes=("_pub", "_pkl"))
print("Scouter deposit pkl vs norman.csv: n =", len(m), " max|dNormMSE| =", np.abs(m.NormMSE_pub - m.NormMSE_pkl).max(),
      " max|d(1-PCC)| =", np.abs(m["1-PCC"] - (1 - m.Pearson)).max(), " DEG == degs_all for all:", bool(SC_PUB_PKL.deg_equal_degs_all.all()),
      " n_deg distribution:", SC_PUB_PKL.n_deg.value_counts().to_dict())
PKLCHK = m.assign(ok=(m.NormMSE_pub - m.NormMSE_pkl).abs() < 1e-5).groupby("split").agg(n=("ok", "size"), n_match=("ok", "sum"),
          max_abs_diff=("NormMSE_pkl", lambda v: float((m.loc[v.index, "NormMSE_pub"] - v).abs().max())))
PKLCHK

# %% [markdown]
# 所見: deposit の `Scouter_norman_{1..4}.pkl` は `norman.csv`（図の元データ）と完全一致するが、**`Scouter_norman_5.pkl` は split 5 の全 46 条件で一致しない**
# （同じ split・同じ test 条件だが別の学習実行の出力と考えられる。Fig. 2h の例示図 `Fig2_hi.ipynb` はこの split 5 pkl を読む）。図 2e,f の報告値には `norman.csv` を用いる。
#
# ### 8.2 評価関数の既知入力での検証（RBA 実装 → 原著 `evaluate()`）
# 加法モデルの予測は平均ベクトルなので、`Scouter.evaluate()` と同一の式を平均ベクトルに適用する関数 `eval_mean()` を用いる。
# RBA の再実行で保存した予測平均（300 細胞平均, 全遺伝子）を `eval_mean()` に入れ、同じ run の `evaluate()` 出力と一致することを確認する。

# %%
def eval_mean(label, pred_full, ctrl=None):
    """Scouter.evaluate() / read_metric formula for a predicted MEAN expression vector (all genes)."""
    de = np.asarray(DEG[label], dtype=int)
    c = (CTRL if ctrl is None else ctrl)[de]; t = truth(label)[de]; p = np.asarray(pred_full, dtype=np.float64)[de]
    return skmse(t, p) / skmse(t, c), stats.pearsonr(t - c, p - c)[0]

def load_run(d, tag):
    out = []
    for s in CONFIG["seeds"]:
        f = d / f"Scouter_norman_result_{s}.csv"
        if not f.exists(): continue
        r = pd.read_csv(f, index_col=0); r["1-PCC"] = 1 - r["Pearson"]; r["split"] = s; out.append(r)
    return pd.concat(out).assign(Method=tag) if out else pd.DataFrame()
SC_RBA = load_run(RUN_MAIN, "Scouter (RBA re-run)")
print("RBA main runs available:", sorted(SC_RBA.split.unique()) if len(SC_RBA) else "none")
if len(SC_RBA):
    pm = pd.read_pickle(RUN_MAIN / "pred_means_1.pkl")
    v = [(c, *eval_mean(c, pm.loc[c].values)) for c in pm.index]
    v = pd.DataFrame(v, columns=["cond", "NormMSE_eval_mean", "Pearson_eval_mean"]).set_index("cond").join(SC_RBA[SC_RBA.split == 1][["NormMSE", "Pearson"]])
    print("eval_mean vs Scouter.evaluate() (split 1): max|dNormMSE| =", float((v.NormMSE_eval_mean - v.NormMSE).abs().max()),
          " max|dPearson| =", float((v.Pearson_eval_mean - v.Pearson).abs().max()))
    d1 = pickle.load(open(RUN_MAIN / "degs_top20_non_dropout_1.pkl", "rb"))
    gidx = {g: i for i, g in enumerate(GENES)}
    same = all(sorted(set(map(int, d1[c])) - {gidx[g] for g in c.split("+") if g != "ctrl"}) == list(map(int, DEG[c])) for c in DEG)
    print("RBA-run DEG (scELMo run) == published degs_all (GenePT V1 run):", same)

# %% [markdown]
# ### 8.3 Fig. 2e,f の再現（報告値 vs 再現値）
# 報告値 = 原著 `norman.csv` の pooled median（5 split をプールした摂動単位の中央値）。再現値 = RBA の Scouter 再実行（scELMo, 公式コード）。GEARS・biolord は公開予測値の再評価（§8.1）。

# %%
def pooled(df, sg, metric):
    x = df[df.subgroup == sg][metric].dropna()
    return float(x.median()) if len(x) else np.nan, len(x)

def boot_ci(x, level=0.5, n=1000, seed=0):
    x = np.asarray(pd.Series(x).dropna());
    if len(x) == 0: return (np.nan, np.nan)
    rng = np.random.default_rng(seed); b = np.median(rng.choice(x, size=(n, len(x)), replace=True), axis=1)
    return tuple(np.quantile(b, [(1 - level) / 2, 1 - (1 - level) / 2]))

for sg in SUBS + ["single"]:
    for metric in METRICS:
        for meth, rep_df, rep_impl in [("Scouter", SC_RBA, "official (re-run, scELMo)"),
                                        ("biolord", CMP[CMP.Method == "biolord"], "published_predictions_reevaluated"),
                                        ("GEARS", CMP[CMP.Method == "GEARS"], "published_predictions_reevaluated")]:
            rv, rn = pooled(PUB[PUB.Method == meth], sg, metric)
            pv, pn = pooled(rep_df, sg, metric) if len(rep_df) else (np.nan, 0)
            per_split = rep_df[rep_df.subgroup == sg].groupby("split")[metric].median() if len(rep_df) else pd.Series(dtype=float)
            REPRO.append({"figure_table": "Fig. 2e" if metric == "NormMSE" else "Fig. 2f", "metric": metric, "subgroup": sg, "split_or_seed": "pooled 1-5",
                          "method": meth, "reported": rv, "reported_sd": np.nan, "reproduced": pv,
                          "reproduced_sd": float(per_split.std()) if len(per_split) > 1 else np.nan,
                          "n_rep_reported": rn, "n_rep_reproduced": pn, "implementation": rep_impl,
                          "note": "reported_sd: original reports only 50% bootstrap CI; reproduced_sd = SD of per-split medians"})

# %%
def repro_table(rows):
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["abs_diff"] = df["reproduced"] - df["reported"]
    df["rel_diff"] = np.where(df["reported"].abs() > 1e-12, df["abs_diff"] / df["reported"].abs(), np.nan)
    for tol in (0.05, 0.10, 0.20):
        df[f"within_{int(tol*100)}pct"] = df["rel_diff"].abs() <= tol
    return df
REPRO_DF = repro_table(REPRO)
REPRO_DF[["figure_table", "subgroup", "method", "reported", "reproduced", "rel_diff", "within_5pct", "within_10pct", "within_20pct", "n_rep_reported", "n_rep_reproduced", "implementation"]].round(4)

# %%
# per-perturbation agreement of the re-run with the published Scouter values + ranking / conclusion check
if len(SC_RBA):
    mm = SC_RBA.reset_index().merge(SC_PUB.reset_index(), on=["index", "split"], suffixes=("_rba", "_pub"))
    print("per-perturbation Spearman(re-run, published): NormMSE", round(stats.spearmanr(mm.NormMSE_rba, mm.NormMSE_pub)[0], 3),
          " 1-PCC", round(stats.spearmanr(mm["1-PCC_rba"], mm["1-PCC_pub"])[0], 3), " n =", len(mm))
    rk = []
    for sg in SUBS:
        for metric in METRICS:
            r = REPRO_DF[(REPRO_DF.subgroup == sg) & (REPRO_DF.metric == metric)].set_index("method")
            rk.append({"subgroup": sg, "metric": metric,
                       "rank_reported": " < ".join(r.reported.sort_values().index), "rank_reproduced": " < ".join(r.reproduced.sort_values().index),
                       "ratio_Scouter/biolord_reported": r.loc["Scouter", "reported"] / r.loc["biolord", "reported"],
                       "ratio_Scouter/biolord_reproduced": r.loc["Scouter", "reproduced"] / r.loc["biolord", "reproduced"],
                       "ratio_Scouter/GEARS_reported": r.loc["Scouter", "reported"] / r.loc["GEARS", "reported"],
                       "ratio_Scouter/GEARS_reproduced": r.loc["Scouter", "reproduced"] / r.loc["GEARS", "reproduced"]})
    RANKS = pd.DataFrame(rk)
    display(RANKS.round(3))
    print("C1 magnitude (mean over seen0/1/2 of median ratios):")
    print(RANKS.groupby("metric")[[c for c in RANKS.columns if c.startswith("ratio")]].mean().round(3))

# %% [markdown]
# 本文の値: Scouter/biolord = 34.7%（MSE）・38.2%（1−PCC）、Scouter/GEARS = 21.2%・22.6%。報告値列はこれを再現している（Fig2_fg.ipynb の改善率 0.65/0.62/0.79/0.77 の補数）。

# %%
def fig_repro():
    meths = [("Scouter (published)", PUB[PUB.Method == "Scouter"], "#EFC000"), ("Scouter (RBA re-run)", SC_RBA, "#8C6D00"),
             ("biolord (published pred.)", CMP[CMP.Method == "biolord"], "#0073C2"), ("GEARS (published pred.)", CMP[CMP.Method == "GEARS"], "#CD534C")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=110)
    for ax, metric in zip(axes, METRICS):
        w = 0.2
        for j, (name, df, col) in enumerate(meths):
            if not len(df): continue
            med = [pooled(df, sg, metric)[0] for sg in SUBS]
            ci = [boot_ci(df[df.subgroup == sg][metric]) for sg in SUBS]
            x = np.arange(len(SUBS)) + (j - 1.5) * w
            ax.bar(x, med, w, color=col, edgecolor="black", linewidth=0.5, label=name)
            ax.errorbar(x, med, yerr=[[m - c[0] for m, c in zip(med, ci)], [c[1] - m for m, c in zip(med, ci)]], fmt="none", ecolor="black", lw=0.8)
        ax.set_xticks(range(len(SUBS))); ax.set_xticklabels(SUBS); ax.set_ylabel(f"{metric} on top-20 DEGs (pooled median, 50% CI)")
    axes[0].legend(fontsize=7)
    fig.suptitle("Fig. 2e,f reproduction (Scouter: Scouter split; biolord/GEARS: GEARS split - different test sets)", fontsize=9)
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig2ef_reproduction.png"); fig.savefig(FIG_DIR / "fig2ef_reproduction.svg"); plt.close(fig)
fig_repro()

# %% [markdown]
# ![](../results/08_Scouter/figures/fig2ef_reproduction.png)
#
# ### 8.4 感度解析: GenePT V1 埋め込み（本文 Methods の記述）
# 原著の数値を生んだ実装は scELMo（§3）。本文の記述どおり GenePT（V1 = `GPT_3_5_gene_embeddings.pickle`, get_degs.py / GI 解析で使用）に替えた場合の値。主解析ではない。

# %%
SC_GENEPT = load_run(RUN_GENEPT, "Scouter (GenePT V1)")
if len(SC_GENEPT):
    t = pd.DataFrame({(meth, metric): {sg: pooled(df, sg, metric)[0] for sg in SUBS + ["single"]}
                      for meth, df in [("published", SC_PUB), ("re-run scELMo", SC_RBA), ("re-run GenePT V1", SC_GENEPT)] for metric in METRICS})
    display(t.round(4))
else:
    print("GenePT V1 runs not available")

# %% [markdown]
# ## 9. Additive-Single / 10. Additive-Regression
# - 学習情報範囲: 主 = 原著 train の条件（対照を含む）、感度 = train+val。test 条件の発現値は使わない（`ra.assert_disjoint`）。
# - 表現空間: GEARS 版 log 正規化値・5,045 遺伝子（原著と同じ）。`mode="set"`（Scouter は `condition_sort` で順序を区別しない。GEARS もモデル入力は順序を区別しない）。
# - 出力: 摂動平均ベクトル。Scouter の評価は予測細胞の平均を用いるので、平均ベクトルをそのまま `eval_mean()` に入れる（§8.2 で式の一致を確認）。
# - 評価遺伝子: 原著と同じ `degs_all`（全データで計算された DEG。原著手法と同一の評価処理として適用し、学習には使わない）。対照平均 = train 対照平均（= 全対照細胞）。
# - 2 通りの test 集合に適用する: (a) **Scouter split**（Scouter と対応のある比較 = 主解析）、(b) **GEARS split**（GEARS・biolord と対応のある比較; 原著比較手法 B* との順位確認）。

# %%
def fit_additive(train_labels, test_labels, tag):
    tr = sorted({key(c) for c in train_labels}, key=str); te = [key(c) for c in test_labels]
    tm = MEANS.iloc[[POS[k] for k in tr]].copy(); tm.attrs["mode"] = "set"
    ra.assert_disjoint(tm.index, te)
    ms = ra.fit_additive_single(tm); ps, oks = ra.predict_additive_single(ms, te)
    mr = ra.fit_additive_regression(tm, lambdas=CONFIG["regression_lambdas"], n_folds=CONFIG["regression_cv_folds"], seed=CONFIG["regression_cv_seed"])
    pr, okr = ra.predict_additive_regression(mr, te)
    info = {"tag": tag, "n_train_conditions": len(tr), "lambda": mr["lambda"], "lambda_selection": mr["lambda_selection"], "rank": mr["rank"],
            "n_params": mr["n_params"], "cv_loss": mr["cv_loss"], "cv_skipped": mr["cv_skipped_not_estimable"], "ctrl_source": ms["ctrl_source"]}
    return ps.to_numpy(), oks.to_numpy(), pr.to_numpy(), okr.to_numpy(), info

def run_additive():
    rows, infos, applic = [], [], []
    for scheme in ["scouter_split", "gears_split"]:
        for s in CONFIG["seeds"]:
            if scheme == "scouter_split":
                t = SC_SPLIT[s]; tr_l = list(t[t.group == "train"].index) + ["ctrl"]; trv_l = tr_l + list(t[t.group == "val"].index)
                te = t[(t.group == "test") & t.subgroup.isin(SUBS)]; te_l, te_sg = list(te.index), list(te.subgroup)
            else:
                g = GE_SPLIT[GE_SPLIT.seed == s]; tr_l = list(g[g.group == "train"].condition); trv_l = tr_l + list(g[g.group == "val"].condition)
                te = g[(g.group == "test") & g.subgroup.isin(SUBS) & ~g.condition.apply(lambda k: any(x in k for x in EXCLUDE))]
                te_l, te_sg = list(te.condition), list(te.subgroup)
            for scope, trl in [("train", tr_l), ("train+val", trv_l)]:
                ps, oks, pr, okr, info = fit_additive(trl, te_l, f"{scheme}/{s}/{scope}")
                infos.append({"scheme": scheme, "split": s, "scope": scope, **info})
                at = ra.applicability_table(trl, te_l); at["subgroup"] = te_sg
                for sg in SUBS:
                    a = at[at.subgroup == sg]
                    applic.append({"figure_table": "Fig. 2e,f", "scheme": scheme, "subgroup": sg, "split_or_seed": s, "info_scope": scope, "n_test": len(a),
                                   "n_single_applicable": int(a.additive_single_applicable.sum()), "n_regression_estimable": int(a.additive_regression_estimable.sum()),
                                   "rate_single": a.additive_single_applicable.mean() if len(a) else np.nan,
                                   "rate_regression": a.additive_regression_estimable.mean() if len(a) else np.nan,
                                   "n_with_gene_unseen_in_scope": int((a.n_genes_unseen_in_train > 0).sum()),
                                   "n_with_single_missing_in_scope": int((a.n_singles_missing_in_train > 0).sum())})
                for i, (lab, sg) in enumerate(zip(te_l, te_sg)):
                    sl = "+".join(sorted(lab.split("+")))
                    for meth, P, ok in [("Additive-Single", ps, oks), ("Additive-Regression", pr, okr)]:
                        nm, pc = eval_mean(sl, P[i]) if ok[i] else (np.nan, np.nan)
                        rows.append({"scheme": scheme, "split": s, "scope": scope, "label": lab, "cond": sl, "subgroup": sg, "Method": meth,
                                     "applicable": bool(ok[i]), "NormMSE": nm, "Pearson": pc, "1-PCC": 1 - pc if ok[i] else np.nan})
    return pd.DataFrame(rows), pd.DataFrame(infos), pd.DataFrame(applic)
ADD, ADD_INFO, APPLIC_DF = cached("additive_v1", run_additive, {"cfg": {k: CONFIG[k] for k in ["regression_lambdas", "regression_cv_folds", "regression_cv_seed", "additive_mode"]}, "code": "v1"})
APPLIC = APPLIC_DF.to_dict("records")
ADD_INFO[["scheme", "split", "scope", "n_train_conditions", "lambda", "lambda_selection", "rank", "n_params", "cv_skipped"]]

# %% [markdown]
# Additive-Regression の λ は train 内部の 5-fold CV（多重摂動条件で fold、全遺伝子 MSE）で選択。GEARS split のデザイン行列はフルランク。
# Scouter split の split 3/4/5 は rank = パラメータ数 − 1（単独が train に無い 2 遺伝子が同じ 1 つの train 組合せにのみ現れる等で個別の主効果が識別不能）。
# 適用判定は推定可能性（行空間）で行うため、そのような遺伝子を含む test 組合せは「推定不能」となる。
#
# **biolord（原著比較手法）との関係（experiment_plan §5.5）**: Scouter の biolord スクリプト（`run_biolord_norman.py` L203–217）は seen2 で両単独が train にあれば
# 「観測単独平均の和 − ctrl」を返すが、単独平均は `A+ctrl` ラベルの細胞のみ（`df_single_pert_val.isin([p])` が最初の行を取る）から計算され、`ctrl+A` の細胞は使われない。
# 本 Notebook の Additive-Single は両ラベルの細胞をプールする（set mode）。公開 biolord 予測（両単独が train にある GEARS split seen2）の多くは `A+ctrl` のみの和と 1e-5 の精度で一致し、プール版 Additive-Single とは一致しない（件数は §11.2 の確認セル）。

# %% [markdown]
# ## 11. Baseline Audit
# ### 11.1 適用可能性（Fig. 2e,f の評価単位ごと）
# - Scouter split の seen2 は定義上（構成遺伝子の単独が train_single）Additive-Single 適用可能。seen1/seen0 は単独が train に無い遺伝子を含むので Additive-Single は適用不能。
#   ただし Scouter split では、単独が test/val にある遺伝子でも **train の組合せに出現**していれば Additive-Regression で主効果が推定可能（原著定義のサブグループと実際の train 観測の区別）。
# - GEARS split では seen2 の一部が適用不能（第 2 段階で構成遺伝子が val に移る; `docs/gears_split_check.md`）。

# %%
ap = APPLIC_DF.groupby(["scheme", "info_scope", "subgroup"])[["n_test", "n_single_applicable", "n_regression_estimable", "n_with_gene_unseen_in_scope"]].sum()
ap["rate_single"] = ap.n_single_applicable / ap.n_test; ap["rate_regression"] = ap.n_regression_estimable / ap.n_test
ap.round(3)

# %% [markdown]
# ### 11.2 原著尺度での比較（pooled median; 全条件 vs 適用可能条件）
# A = Scouter（RBA 再実行, Scouter split）、B = biolord / GEARS（公開予測値, GEARS split）、D = 加法モデル（各 split, scope=train）。
# 「適用可能条件」の列では、**同じ split の同じ条件集合**で全手法を再集計する（Scouter split では Scouter と D、GEARS split では biolord・GEARS と D）。

# %%
SC_RBA_L = SC_RBA.reset_index().rename(columns={"index": "cond"}).assign(scheme="scouter_split", scope="-") if len(SC_RBA) else pd.DataFrame(columns=["cond", "NormMSE", "1-PCC", "split", "subgroup"])
SC_PUB_L = SC_PUB.reset_index(drop=True)[["cond", "NormMSE", "1-PCC", "split", "subgroup"]].assign(Method="Scouter (published)", scheme="scouter_split", scope="-")
CMP_L = CMP.reset_index(drop=True)[["cond", "NormMSE", "1-PCC", "split", "subgroup", "Method"]].assign(scheme="gears_split", scope="-")
CMP_L["cond"] = CMP_L.cond.map(lambda c: "+".join(sorted(c.split("+"))))
ADD_T = ADD[ADD.scope == "train"]

def subset_table(scheme, base_methods, sg, metric, add_method):
    """pooled medians of all methods on the conditions where add_method is applicable (same scheme/split/cond)."""
    a = ADD_T[(ADD_T.scheme == scheme) & (ADD_T.subgroup == sg) & (ADD_T.Method == add_method)]
    keys = set(zip(a[a.applicable].split, a[a.applicable].cond))
    out = {"n_all": len(a), "n_applicable": len(keys), f"{add_method}": float(a[a.applicable][metric].median()) if keys else np.nan}
    for name, df in base_methods:
        d = df[(df.subgroup == sg)]
        out[f"{name} (all)"] = float(d[metric].median()) if len(d) else np.nan
        dd = d[[k in keys for k in zip(d.split, d.cond)]]
        out[f"{name} (applicable)"] = float(dd[metric].median()) if len(dd) else np.nan
    return out

rows = []
for metric in METRICS:
    for sg in SUBS:
        for add_method in ["Additive-Single", "Additive-Regression"]:
            r1 = subset_table("scouter_split", [("Scouter", SC_RBA_L), ("Scouter-pub", SC_PUB_L)], sg, metric, add_method)
            r2 = subset_table("gears_split", [("biolord", CMP_L[CMP_L.Method == "biolord"]), ("GEARS", CMP_L[CMP_L.Method == "GEARS"])], sg, metric, add_method)
            rows.append({"metric": metric, "subgroup": sg, "additive": add_method, **{f"S:{k}": v for k, v in r1.items()}, **{f"G:{k}": v for k, v in r2.items()}})
BASE = pd.DataFrame(rows)
BASE.round(4)

# %%
# biolord (as run by Scouter authors) vs Additive-Single on GEARS-split seen2 (experiment_plan §5.5)
LABSET = set(LAB_RAW)
def label_mean(lab): return np.asarray(X[LAB_RAW == lab].mean(axis=0)).ravel().astype(np.float64)
rows = []
for s in CONFIG["seeds"]:
    d = pickle.load(open(DEP / f"results/biolord/biolord_norman_combo_seen2_{s}.pkl", "rb"))
    g = ADD_T[(ADD_T.scheme == "gears_split") & (ADD_T.split == s) & (ADD_T.Method == "Additive-Single")].set_index("label")
    tr = set(GE_SPLIT[(GE_SPLIT.seed == s) & (GE_SPLIT.group == "train")].condition)
    for k, v in d.items():
        lab = k.split("_")[1]; a, b = lab.split("+")
        both_train = all((f"{x}+ctrl" in tr) or (f"ctrl+{x}" in tr) for x in (a, b))
        r = {"split": s, "cond": lab, "both_singles_in_train": both_train}
        if all(f"{x}+ctrl" in LABSET for x in (a, b)):
            r["maxdiff_vs_Actrl_only_sum"] = float(np.abs(label_mean(f"{a}+ctrl") + label_mean(f"{b}+ctrl") - CTRL - v["Pred"]).max())
        if both_train:
            pooled_pred = MEANS.iloc[POS[(a,)]].to_numpy(float) + MEANS.iloc[POS[(b,)]].to_numpy(float) - CTRL
            r["maxdiff_vs_pooled_AdditiveSingle"] = float(np.abs(pooled_pred - v["Pred"]).max())
        rows.append(r)
BIOLORD_VS_ADD = pd.DataFrame(rows)
bt = BIOLORD_VS_ADD[BIOLORD_VS_ADD.both_singles_in_train]
print("both singles in GEARS train:", len(bt), "| biolord == sum of 'A+ctrl'-only means (max diff < 1e-4):", int((bt.maxdiff_vs_Actrl_only_sum < 1e-4).sum()),
      "| biolord == pooled Additive-Single (< 1e-4):", int((bt.maxdiff_vs_pooled_AdditiveSingle < 1e-4).sum()))
BIOLORD_VS_ADD.groupby("both_singles_in_train")[["maxdiff_vs_Actrl_only_sum", "maxdiff_vs_pooled_AdditiveSingle"]].describe().T.round(5)

# %% [markdown]
# ### 11.3 図: Fig. 2e,f に加法モデルを追加
# 左列 = Scouter split（Scouter の test 集合）、右列 = GEARS split（biolord・GEARS の test 集合）。加法モデルの棒は適用可能条件のみ（n/N を表示）。
# 原著図と同様に手法間で test 集合が異なる点に注意（同一集合の比較は §11b）。

# %%
def fig_additive():
    cols = {"Scouter (published)": "#EFC000", "Scouter (RBA re-run)": "#8C6D00", "biolord": "#0073C2", "GEARS": "#CD534C", "Additive-Single": "#4DAF4A", "Additive-Regression": "#984EA3"}
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), dpi=110)
    for i, metric in enumerate(METRICS):
        for j, (scheme, base) in enumerate([("scouter_split", [("Scouter (published)", SC_PUB_L)] + ([("Scouter (RBA re-run)", SC_RBA_L)] if len(SC_RBA) else [])),
                                            ("gears_split", [("biolord", CMP_L[CMP_L.Method == "biolord"]), ("GEARS", CMP_L[CMP_L.Method == "GEARS"])])]):
            ax = axes[i, j]; series = []
            for name, df in base:
                series.append((name, [df[df.subgroup == sg][metric] for sg in SUBS], [len(df[df.subgroup == sg]) for sg in SUBS]))
            for am in ["Additive-Single", "Additive-Regression"]:
                a = ADD_T[(ADD_T.scheme == scheme) & (ADD_T.Method == am)]
                series.append((am, [a[(a.subgroup == sg) & a.applicable][metric] for sg in SUBS], [(int(a[(a.subgroup == sg)].applicable.sum()), int((a.subgroup == sg).sum())) for sg in SUBS]))
            w = 0.8 / len(series)
            for k, (name, vals, ns) in enumerate(series):
                x = np.arange(len(SUBS)) + (k - (len(series) - 1) / 2) * w
                med = [v.median() if len(v) else np.nan for v in vals]; ci = [boot_ci(v) for v in vals]
                ax.bar(x, med, w, color=cols[name], edgecolor="black", linewidth=0.5, label=name)
                ax.errorbar(x, med, yerr=[[np.nan_to_num(m - c[0]) for m, c in zip(med, ci)], [np.nan_to_num(c[1] - m) for m, c in zip(med, ci)]], fmt="none", ecolor="black", lw=0.7)
                for xx, mm_, n in zip(x, med, ns):
                    lab = f"{n[0]}/{n[1]}" if isinstance(n, tuple) else f"{n}"
                    ax.text(xx, (0 if np.isnan(mm_) else mm_), lab, ha="center", va="bottom", fontsize=5, rotation=90)
            ax.set_xticks(range(len(SUBS))); ax.set_xticklabels(SUBS); ax.set_ylabel(f"{metric} (pooled median, 50% CI)")
            ax.set_title(("Scouter split (Scouter's test sets)" if scheme == "scouter_split" else "GEARS split (biolord/GEARS test sets)"), fontsize=8)
            if i == 0: ax.legend(fontsize=6)
    fig.suptitle("08 Scouter, Norman two-gene: Fig. 2e,f + additive baselines (info scope = train; additive bars on applicable conditions)", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG_DIR / "fig2ef_with_additive.png"); fig.savefig(FIG_DIR / "fig2ef_with_additive.svg"); plt.close(fig)
fig_additive()

# %% [markdown]
# ![](../results/08_Scouter/figures/fig2ef_with_additive.png)
#
# ### 11.4 Fig. 2h の例（ETS2+IKZF3, split 5, seen2）に加法モデルを追加

# %%
def fig_example(label="ETS2+IKZF3", s=5):
    if not (RUN_MAIN / f"pred_means_{s}.pkl").exists(): return None
    pm = pd.read_pickle(RUN_MAIN / f"pred_means_{s}.pkl")
    if label not in pm.index: return None
    de = np.asarray(DEG[label], dtype=int); names = [GENES[i] for i in de]
    a = ADD_T[(ADD_T.scheme == "scouter_split") & (ADD_T.split == s)]
    t = SC_SPLIT[s]; tr_l = list(t[t.group == "train"].index) + ["ctrl"]
    ps, oks, pr, okr, _ = fit_additive(tr_l, [label], "example")
    df = pd.DataFrame({"True": truth(label)[de] - CTRL[de], "Scouter (RBA)": pm.loc[label].values[de] - CTRL[de],
                       "Additive-Single": ps[0][de] - CTRL[de], "Additive-Regression": pr[0][de] - CTRL[de]}, index=names).sort_values("True", ascending=False)
    ax = df.plot.bar(figsize=(11, 3.5), width=0.8, color=["#868686", "#EFC000", "#4DAF4A", "#984EA3"], edgecolor="black", linewidth=0.3)
    ax.axhline(0, color="black", lw=0.5); ax.set_ylabel("change over control (log-normalised)"); ax.set_title(f"{label} (Scouter split {s}, seen2): top-20 DEGs", fontsize=9)
    plt.tight_layout(); plt.savefig(FIG_DIR / "fig2h_example_ETS2_IKZF3.png"); plt.close()
    return pd.Series({m: eval_mean(label, v) for m, v in [("Scouter (RBA)", pm.loc[label].values), ("Additive-Single", ps[0]), ("Additive-Regression", pr[0])]})
fig_example()

# %% [markdown]
# ## 11b. 追加解析（主解析と分離）: 同一 test 集合での比較（GEARS split 上で Scouter を再学習）
# 原著 Fig. 2e,f は手法間で test 集合が異なる。ここでは Scouter を GEARS split（seed 1–5, GO フィルタ後の条件）で再学習し、biolord・GEARS・加法モデルと**同じ test 条件**で比較する。
# 原著の分割を変更した比較であり、**原著条件の再現ではない**（Claim Audit の判定には使わない）。Scouter のハイパーパラメータは原著値のまま（λ=0.05, lr=0.001）。

# %%
SC_GS = load_run(RUN_GSPLIT, "Scouter (GEARS split)")
if len(SC_GS):
    SC_GS_L = SC_GS.reset_index().rename(columns={"index": "cond"})
    SC_GS_L = SC_GS_L[~SC_GS_L.cond.apply(lambda k: any(x in k for x in EXCLUDE))]
    rows = []
    for metric in METRICS:
        for sg in SUBS:
            base = {"Scouter (GEARS split)": SC_GS_L, "biolord": CMP_L[CMP_L.Method == "biolord"], "GEARS": CMP_L[CMP_L.Method == "GEARS"]}
            r = {"metric": metric, "subgroup": sg}
            for n, d in base.items():
                r[f"{n} (all)"] = d[d.subgroup == sg][metric].median(); r[f"n {n}"] = int((d.subgroup == sg).sum())
            for am in ["Additive-Single", "Additive-Regression"]:
                a = ADD_T[(ADD_T.scheme == "gears_split") & (ADD_T.Method == am) & (ADD_T.subgroup == sg) & ADD_T.applicable]
                keys = set(zip(a.split, a.cond)); r[f"{am} n_app"] = len(keys); r[am] = a[metric].median() if len(a) else np.nan
                for n, d in base.items():
                    dd = d[(d.subgroup == sg)]; dd = dd[[k in keys for k in zip(dd.split, dd.cond)]]
                    r[f"{n} on {am}-applicable"] = dd[metric].median() if len(dd) else np.nan
            rows.append(r)
    SAME = pd.DataFrame(rows); display(SAME.round(4))
else:
    SAME = pd.DataFrame(); print("GEARS-split Scouter runs not available")

# %% [markdown]
# ## 12. Metric Audit（副解析）
# Phase 4 で実施（今回は行わない）。原著尺度（normalized MSE, 1−PCC on top-20 DEG）のみを主解析とした。
#
# ## 13. Ablation Audit
# 原著に「非加法成分を除いた比較」（例: Scouter の 2 遺伝子予測と Scouter 単独予測の和）は**ない**（文献監査 §12）。2 遺伝子入力は埋め込みの和を MLP に入れる構造。
# 埋め込み劣化・置換のアブレーションは単独摂動 4 データセットのみで Norman を含まない。追加実行は Baseline Audit 後に承認を得て行う。

# %% [markdown]
# ## 14. Claim Audit（暫定）
# **不確かさの階層と CI の方法（判定前に記述）**: 評価は split（5; test 条件集合が異なる）× test 摂動条件。seed 反復はない（モデル seed 24 固定）。
# 同じ組合せが複数 split の test に現れうる（Scouter split は seed ごとに独立に無作為分割）。§7.2 (2) に従い、split ごとに適用可能条件上の中央値の差
# Δ_s = median_s(D) − median_s(A)（尺度は小さいほど良いので Δ>0 は Scouter が良い）を単位とし、split 間で t 区間（95%, df = 適用可能条件のある split 数 − 1）を求める。
# 適用可能条件が 1 件以上ある split が 2 未満のときは CI を計算せず「明確な差なし」とは書かずに「不確かさ推定不能」と記録する。
#
# M(D) と M(B*) の比較（優位性「維持」と「縮小」の区別）: B* = biolord・GEARS のうち再現値（公開予測値の再評価）で良い方。**同一 test 集合**（GEARS split で D が適用可能な条件）上の pooled median で比較する。
# GEARS split で D の適用可能条件が 0 の単位では、原著と同じ「別 test 集合間」の比較（D: Scouter split の適用可能条件, B*: GEARS split の全条件）を用い、その旨を注記する。

# %%
def t_ci(d, level=0.95):
    d = np.asarray(d, dtype=float); n = len(d)
    if n < 2: return (np.nan, np.nan, np.nan)
    m, se = d.mean(), d.std(ddof=1) / np.sqrt(n)
    if se == 0: return (m, m, 1.0 if m == 0 else 0.0)
    h = stats.t.ppf(0.5 + level / 2, n - 1) * se
    return (m - h, m + h, float(2 * stats.t.sf(abs(m / se), n - 1)))

def claim_rows(A_df, A_name, scope="train", tag="main"):
    out = []
    add = ADD[ADD.scope == scope]
    for metric in METRICS:
        for sg in SUBS:
            for am in ["Additive-Single", "Additive-Regression"]:
                a = add[(add.scheme == "scouter_split") & (add.Method == am) & (add.subgroup == sg)]
                n_total = len(a); app = a[a.applicable]
                A = A_df[A_df.subgroup == sg].set_index(["split", "cond"])[metric]
                D = app.set_index(["split", "cond"])[metric]
                common = D.index.intersection(A.index)
                deltas = [D.loc[common][D.loc[common].index.get_level_values(0) == s].median() - A.loc[common][A.loc[common].index.get_level_values(0) == s].median()
                          for s in sorted(set(common.get_level_values(0)))]
                lo, hi, p = t_ci(deltas)
                mA, mD = (A.loc[common].median(), D.loc[common].median()) if len(common) else (np.nan, np.nan)
                # B* on the same (GEARS split) applicable subset
                g = add[(add.scheme == "gears_split") & (add.Method == am) & (add.subgroup == sg) & add.applicable]
                keys = set(zip(g.split, g.cond))
                bstar = {}
                for bn in ["biolord", "GEARS"]:
                    dd = CMP_L[(CMP_L.Method == bn) & (CMP_L.subgroup == sg)]
                    if keys:
                        bstar[bn] = dd[[k in keys for k in zip(dd.split, dd.cond)]][metric].median()
                    else:
                        bstar[bn] = dd[metric].median()
                bname = min(bstar, key=bstar.get); mB = bstar[bname]
                mD_cmp = g[metric].median() if keys else mD
                cmp_basis = "same test set (GEARS split, D-applicable)" if keys else "different test sets (D: Scouter split applicable; B*: GEARS split all) as in original"
                if len(common) == 0:
                    sig, verdict = "NA", "判定不能（加法比較不能）"
                elif np.isnan(lo):
                    sig, verdict = "CI_not_estimable", "判定不能（不確かさ推定不能: 適用可能条件のある split < 2）"
                elif lo > 0:
                    sig = "original_better"; verdict = "優位性維持" if mD_cmp >= mB else "優位性縮小"
                elif hi < 0:
                    sig, verdict = "additive_better", "逆転"
                else:
                    sig, verdict = "no_clear_difference", "明確な差なし"
                out.append({"claim_id": "C1", "analysis": tag, "A": A_name, "metric": metric, "subgroup": sg, "additive_model": am, "info_scope": scope,
                            "n_applicable": len(common), "n_total": n_total, "n_splits_with_applicable": len(deltas),
                            "median_A_applicable": mA, "median_D_applicable": mD, "delta (M(A)-M(D)) = mean_s[med_s(D)-med_s(A)]": float(np.mean(deltas)) if deltas else np.nan,
                            "ci_low": lo, "ci_high": hi, "p_t": p, "ci_method": "t over per-split median differences (95%)",
                            "rel_delta (/|M(D)|)": (float(np.mean(deltas)) / abs(mD)) if deltas and mD else np.nan,
                            "sig_direction": sig, "rank_reversal_point_estimate": bool(mD < mA) if len(common) else None,
                            "B*": bname, "M(B*)": mB, "M(D) for B* comparison": mD_cmp, "B*_comparison_basis": cmp_basis,
                            "D_beats_B*_point": bool(mD_cmp < mB) if not np.isnan(mD_cmp) else None,
                            "equivalence_margin": "not set (v0.3)", "tost_result": "not performed", "verdict": verdict})
    return out

# A for the main verdict: RBA re-run if available; otherwise the published per-perturbation values (category: published predictions re-evaluated)
if len(SC_RBA):
    A_MAIN, A_NAME = SC_RBA_L, "Scouter (RBA re-run)"
else:
    A_MAIN, A_NAME = SC_PUB.reset_index(drop=True), "Scouter (published values; re-run pending)"
print("A for main verdict:", A_NAME)
CLAIMS = claim_rows(A_MAIN, A_NAME)
CLAIMS_DF = pd.DataFrame(CLAIMS)
CLAIMS_DF

# %%
if len(CLAIMS_DF):
    ok = CLAIMS_DF.p_t.notna()
    pv = CLAIMS_DF.loc[ok, "p_t"].values; order = np.argsort(pv); m_ = len(pv); adj = np.empty(m_)
    run = 0
    for r, i in enumerate(order):
        run = max(run, min(1, (m_ - r) * pv[i])); adj[i] = run
    CLAIMS_DF.loc[ok, "p_holm(reference)"] = adj
    # claim-level summary per additive model: does the verdict differ between the two metrics?
    summ = []
    for (sg, am), g in CLAIMS_DF.groupby(["subgroup", "additive_model"]):
        v = g.set_index("metric").verdict
        summ.append({"subgroup": sg, "additive_model": am, "NormMSE": v.get("NormMSE"), "1-PCC": v.get("1-PCC"),
                     "combined": v.iloc[0] if v.nunique() == 1 else "評価尺度によって異なる"})
    CLAIM_SUMMARY = pd.DataFrame(summ); display(CLAIM_SUMMARY)
    # sensitivity: train+val scope, and published Scouter as A
    SENS = pd.DataFrame(claim_rows(A_MAIN, A_NAME, scope="train+val", tag="sens_train+val") +
                        (claim_rows(SC_PUB.reset_index(drop=True), "Scouter (published values)", tag="sens_published_A") if len(SC_RBA) else []))
    display(SENS[["analysis", "metric", "subgroup", "additive_model", "n_applicable", "median_A_applicable", "median_D_applicable", "ci_low", "ci_high", "verdict"]].round(4))

# %% [markdown]
# ## 15. Limitations
# - Fig. 2e,f の手法間比較は test 集合が異なる（原著どおり再現）。加法モデルと Scouter の判定は Scouter split 上の対応のある比較、B* との比較は GEARS split 上の同一集合で行った。
# - Scouter split の seen0 は split あたり 1–2 件、seen1 は 8–12 件と少なく、split 単位の t 区間は幅が広い。
# - Additive-Single は Scouter split の seen1/seen0 に構造的に適用不能。Additive-Regression はこれらの一部（欠けた遺伝子が train の組合せに出現する場合）にのみ適用可能。
# - GEARS・biolord は再学習せず公開予測値の再評価（§6.2 区分「原著の公開済み予測値による再評価」）。
# - DEG は test を含む全データから計算（原著の評価処理。加法モデルの学習には使わない）。
# - 同等性マージンは設定していない（v0.3）。「明確な差なし」は同等を意味しない。

# %%
UNCONFIRMED += [
    {"item": "GEARS 前処理の正規化方法（log1p(CP10k) 等）", "reason": "expm1 行和が一定でない; GEARS 側の処理を未確認"},
    {"item": "原著 Scouter 実行時の torch/scanpy/GPU 以外の版", "reason": "原著は版を記録していない"},
    {"item": "Fig. 2 パネル文字（凡例 a–n vs SD b–o）", "reason": "出版版 Figure 画像未確認（文献監査 §4）"},
    {"item": "biolord / GEARS の再学習による再現", "reason": "今回は公開予測値の再評価のみ（再学習は次の作業）"},
]

# %% [markdown]
# ## 16. Summary（保存）

# %%
def save_outputs():
    out = {"repro": repro_table(REPRO), "applicability": APPLIC_DF, "claims": CLAIMS_DF, "deviations": pd.DataFrame(DEVIATIONS),
           "unconfirmed": pd.DataFrame(UNCONFIRMED), "timing": pd.DataFrame(TIMING), "split_check": SPLITCHK, "baseline_medians": BASE,
           "additive_fit_info": ADD_INFO.drop(columns=["cv_loss", "cv_skipped"]).assign(cv_loss=ADD_INFO.cv_loss.astype(str)),
           "run_info": RUNINFO}
    if "SENS" in globals(): out["claims_sensitivity"] = SENS
    if "CLAIM_SUMMARY" in globals(): out["claim_summary"] = CLAIM_SUMMARY
    if len(SAME): out["additional_same_testset"] = SAME
    for k, v in out.items(): v.to_csv(RES_DIR / f"{k}.tsv", sep="\t", index=False)
    per = pd.concat([d[["cond", "split", "subgroup", "NormMSE", "1-PCC"]].assign(Method=n, scheme=sch, scope=sc)
                     for n, d, sch, sc in [("Scouter (RBA re-run)", SC_RBA_L, "scouter_split", "-"), ("Scouter (published)", SC_PUB_L, "scouter_split", "-")]
                     if len(d)] + [CMP_L.assign(scope="-")[["cond", "split", "subgroup", "NormMSE", "1-PCC", "Method", "scheme", "scope"]],
                                   ADD[["cond", "split", "subgroup", "NormMSE", "1-PCC", "Method", "scheme", "scope", "applicable"]]]
                    + ([SC_GS_L[["cond", "split", "subgroup", "NormMSE", "1-PCC"]].assign(Method="Scouter (GEARS split, additional)", scheme="gears_split", scope="-")] if len(SAME) else []))
    per.to_csv(RES_DIR / "per_condition_metrics.tsv.gz", sep="\t", index=False, compression="gzip")
    (RES_DIR / "environment.json").write_text(json.dumps(ENV, indent=2, default=str))
    (RES_DIR / "config.json").write_text(json.dumps(CONFIG, indent=2, default=str))
    return {k: len(v) for k, v in out.items()}
save_outputs()
