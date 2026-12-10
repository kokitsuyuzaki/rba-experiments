"""Builds notebooks/03_AttentionPert.ipynb (cells only; execute with nbconvert, kernel rba-attentionpert).
Run with the rba-jupyter python: python build_notebook.py
"""
import nbformat
from nbformat.v4 import new_markdown_cell as md, new_code_cell as code

NB = "/home/ubuntu/rba-experiments/notebooks/03_AttentionPert.ipynb"
cells = []
A = cells.append

A(md("""# RBA Notebook — `03 AttentionPert`

**Retrospective Benchmark Audit**（`templates/RBA.ipynb` に基づく）。Phase 2（原著ベンチマーク再現）+ Phase 3（Baseline Audit・暫定 Claim Audit）。
データ・前処理・分割・評価尺度・集計は AttentionPert 原著（Bai et al. 2024, Bioinformatics 40(Suppl 1):i453）の条件に従う。
原著の**報告値**と RBA の**再現値**は別の列に記録する。確認できない情報は「未確認」と書く。

- kernel: `rba-attentionpert`（`envs/03_AttentionPert.yml`）。この Notebook は `scripts/papers/03_AttentionPert/build_notebook.py` で生成し nbconvert で実行。
- 重い処理（AttentionPert 学習）は Notebook 外で `scripts/gpu_run.sh` 経由（`scripts/papers/03_AttentionPert/run_split.sh`）で実行し、ここでは保存済み予測を読む（§8）。
- 報告書: `docs/audits/03_AttentionPert.md`"""))

A(md("## 0. Setup（設定・キャッシュ・記録用の表）"))
A(code('''import json, hashlib, os, platform, subprocess, sys, time, pickle, re, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
os.environ.setdefault("OMP_NUM_THREADS", "4")
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 40)

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "scripts" / "papers" / "03_AttentionPert"))
import rba_additive as ra
import ap_eval as E
import baseline as B

PAPER_ID, METHOD = "03", "AttentionPert"
RUN_DIR   = Path(f"/data/rba/runs/{PAPER_ID}_{METHOD}")      # large outputs (not in git)
PROC_DIR  = Path(f"/data/rba/processed/{PAPER_ID}_{METHOD}")
RES_DIR   = REPO / "results" / f"{PAPER_ID}_{METHOD}"         # small tables (in git)
FIG_DIR   = RES_DIR / "figures"
for d in (RUN_DIR, PROC_DIR, RES_DIR, FIG_DIR): d.mkdir(parents=True, exist_ok=True)
assert os.path.ismount("/data"), "/data is not mounted - stop (CLAUDE.md §4)"

AP_REPO   = "/data/rba/models/03_AttentionPert/src/AttentionPert"   # official code, commit 8746d1a
SPLIT_DIR = PROC_DIR / "data" / "norman" / "splits"                 # written by official PertData.prepare_split
PRED_DIR  = RUN_DIR / "preds"                                       # per-condition mean predictions (run_attnpert_rba.py)
H5AD      = PROC_DIR / "data" / "norman" / "perturb_processed.h5ad"

CONFIG = {
    "dataset": "GEARS-processed Norman 2019 (Dataverse 6154020, perturb_processed.h5ad md5 0b7f5cd2...), no GO filter (AttentionPert PertData)",
    "split": "attnpert DataSplitter simulation, train_gene_set_size=0.75, combo_seen2_train_frac=0.75, val=0.9/0.9 re-split",
    "seeds": [1, 2, 3, 4, 5], "repeats_per_split": 5, "epochs": 20, "batch_size": 128,
    "metrics_primary": {"mse_de": "mse_top20_de_non_dropout (non_dropout_analysis)", "pearson_delta_all": "pearson_delta (deeper_analysis)"},
    "info_scope_primary": "train", "info_scope_sensitivity": "train+val", "additive_mode": "set",
    "regression_lambdas": [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], "regression_cv_folds": 5, "regression_cv_seed": 0,
    "bootstrap_reps": 10000, "bootstrap_seed": 0,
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
REPRO, APPLIC, CLAIMS, DEVIATIONS, UNCONFIRMED = [], [], [], [], []'''))

A(md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | AttentionPert: accurately modeling multiplexed genetic perturbations with multi-scale effects | 本文 |
| Authors / Year / Venue | Bai D, Ellington CN, Mo S, Song L, Xing EP / 2024 / Bioinformatics 40(Suppl 1):i453–i461 (ISMB 2024) | 本文 |
| DOI / Preprint | 10.1093/bioinformatics/btae244 / bioRxiv 10.1101/2024.02.02.578656 | 本文, repo README |
| Official code (commit) | github.com/BaiDing1234/AttentionPert @ 8746d1a7 (2024-07-24), LICENSE なし | `git log` |
| Literature audit | `docs/literature/03_AttentionPert.md` | |"""))

A(md("""## 2. Original Claims（主要比較は Baseline Audit 実行前に指定）
主要比較は Phase 0 文献監査（`docs/literature/03_AttentionPert.md` §3, §4, §14, §19）で定めた対象をそのまま用いる:
**本文 Table 1（Split 1）+ Supp Table 3（Split 2–5）、尺度 MSE(DE)（top20 non-dropout DE）と ρΔ(all)、サブグループ seen 0/2・1/2・2/2**。
rel-MSE(DE) は同一条件集合上の Ctrl MSE による MSE の定数倍であり、split 内の順位・符号は MSE(DE) と同じなので、値は報告するが独立の判定単位にしない。

| Claim ID | 主張（引用） | 根拠 Figure/Table | 尺度 | サブグループ | 主要比較か |
|---|---|---|---|---|---|
| C1 | "AttentionPert outperforms all baseline models across these scenarios" | 本文 Table 1 (Split 1, 5 runs) | MSE(DE), ρΔ(all) | seen 0/2, 1/2, 2/2 | yes |
| C2 | "particularly in the most OOD scenario where both test genes are unseen in the train set" / "exceptional capability in ... novel multi-gene perturbations where none of the perturbed genes have been encountered" | 本文 Table 1 / §1 | MSE(DE), ρΔ(all) | seen 0/2 | yes |
| C3 | Split 2–5 の split ごとの比較（"split-by-split comparison"） | Supp Table 3 | MSE(DE), ρΔ(all) | seen 0/2, 1/2, 2/2 | yes（C1 の 5 split 版） |
| C4 | "This approach differs markedly from a simple additive model" / NA-bias "more accurately predicts nonadditive expression changes" | 本文 §3.4, Fig. 6, Table 3 (MSE(NAG)) | MSE(NAG) | seen 0/2, 1/2, 2/2 | no（副次。MSE(NAG) は Phase 4 対象） |
| C5 | "AttentionPert outperforms GEARS on all nine perturbations of the hardest seen 0/2 scenario ... 63 perturbations (~80%)" | 本文 Fig. 3 | 摂動別 MSE(DE) | Split 1 | no（GEARS の摂動別予測が無いため Phase 3 では判定しない） |

比較手法（原著）: Ctrl（control 平均）、CPA、GEARS。追加: Additive-Single、Additive-Regression（別々に判定）。"""))

A(md("""## 3. Literature Audit（Phase 2 で判明した点・訂正）
1. **分割**: AttentionPert は cell-gears を import せず、GEARS 0.0.x 系の `DataSplitter` を `attnpert/data_utils.py` に同梱している。`PertData.load()` は GO フィルタを行わない（`exclude_pert=set()`、`attnpert/pertdata.py` load()）。このため 91,205 細胞・全 284 条件が分割対象になり、cell-gears 0.1.2（GO フィルタあり）の seed 1 = 9/43/19 とは異なる。§7 で Supp Table 2 の 5 split すべてと一致することを確認。
2. **Supp Table 3 Split 4 の Ctrl ρΔ(all) seen0/2 = −5.609** は再現値（§8）から誤植と判断（値域外）。
3. **Ctrl の ρΔ(all)** は予測シフトがほぼ 0 ベクトル（control 平均そのもの）であり、報告値 0.013 等は control 平均を 2 回 float32 で計算した丸め誤差どうしの相関である（再現値も同じ丸め誤差で一致, §8）。性能を表す値ではない。
4. **補助ファイル**: 著者 SharePoint（縮約 GO graph, gene2vec.npy, gene2go_all.pkl, preds, csvs）はログイン要求のため取得していない。README 記載の公式手順（`get_go_auto` が `gene2go_all.pkl` から自動生成 / `gene2vec_example.py`）で再生成した（§5）。
5. **評価**: 学習中に出力される `compute_metrics` の `mse_de` は dropout を含む top20 DE。論文値は `non_dropout_analysis` の `mse_top20_de_non_dropout`（issue #2 の著者回答）。ρΔ(all) は `deeper_analysis` の `pearson_delta`。どちらも**条件平均**の比較。
6. **validation の使い方**: 毎 epoch の val `mse_de`（`compute_metrics`, dropout 込み top20 DE）最小の epoch を best model として test に使う（`attnpert/attnpert.py` train() の `if val_metrics['mse_de'] < min_val`）。val は勾配計算には使われない（モデル選択のみ）。"""))

A(md("## 4. Computational Environment"))
A(code('''def env_report():
    rep = {"python": platform.python_version(), "executable": sys.executable, "git": git_rev(), "host": platform.node()}
    for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "torch", "torch_geometric", "sklearn", "networkx"]:
        try: rep[m] = __import__(m).__version__
        except Exception: pass
    try:
        import torch; rep.update(torch_cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version())
    except Exception: pass
    try: rep["nvidia_driver"] = subprocess.check_output(["nvidia-smi", "--query-gpu=driver_version,name", "--format=csv,noheader"], text=True).strip()
    except Exception: pass
    rep["attnpert_commit"] = subprocess.check_output(["git", "-C", AP_REPO, "rev-parse", "HEAD"], text=True).strip()
    return rep
ENV = env_report(); ENV'''))
A(code('''DEVIATIONS += [
 {"item": "python", "original": "3.7.16 (anaconda defaults)", "rba": ENV["python"], "reason": "3.7.16 は defaults チャネルのみ。conda-forge の 3.7 系を使用", "impact": "小（同一マイナー版）"},
 {"item": "pytorch / pyg 取得元", "original": "conda pytorch=1.13.1 cu11.7 cudnn8.5 / conda pyg=2.3.0", "rba": f"pip torch {ENV.get('torch')} (CUDA {ENV.get('torch_cuda')}) / pip torch_geometric {ENV.get('torch_geometric')}",
  "reason": "conda (pytorch-cuda=11.7) が solve 不能。同一版の pip wheel", "impact": "小（同一版）。GPU は L40S (sm_89)"},
 {"item": "cell-gears 0.0.4", "original": "environment.yml に pip で記載", "rba": "未インストール", "reason": "attnpert/*.py・run_attnpert.py は gears を import しない", "impact": "なし"},
 {"item": "GPU", "original": "未記載（原著に GPU 機種の記載なし）", "rba": ENV.get("nvidia_driver", ""), "reason": "", "impact": "数値の非決定性"},
]
pd.DataFrame(DEVIATIONS)'''))

A(md("## 5. Data Acquisition"))
A(code('''PROV = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t"); PROV'''))
A(code('''def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
DATA_CHECK = {"perturb_processed.h5ad": md5(H5AD), "gene2go_all.pkl": md5(PROC_DIR / "data" / "gene2go_all.pkl"),
              "gene2vec_w2v.txt": md5(PROC_DIR / "data" / "gene2vec_dim_200_iter_9_w2v.txt")}
for f in ["gene2vec.npy", "go.csv", "data_pyg/cell_graphs.pkl"]:
    p = PROC_DIR / "data" / "norman" / f
    DATA_CHECK[f] = {"exists": p.exists(), "bytes": p.stat().st_size if p.exists() else None,
                     "md5": md5(p) if p.exists() and p.stat().st_size < 1e9 else "(not hashed: large)"}
DATA_CHECK'''))
A(code('''# Regenerated auxiliary files (official code paths; author SharePoint copies not accessible)
g2v = np.load(PROC_DIR / "data" / "norman" / "gene2vec.npy")
go = pd.read_csv(PROC_DIR / "data" / "norman" / "go.csv")
go_top = go.groupby("target").apply(lambda x: x.nlargest(21, ["importance"])).reset_index(drop=True)  # utils.get_similarity_network (k=20)
import scanpy as sc
adata = sc.read_h5ad(H5AD)
g2v_words = set(l.split(" ", 1)[0] for l in open(PROC_DIR / "data" / "gene2vec_dim_200_iter_9_w2v.txt").read().splitlines()[1:])
gene2go = pickle.load(open(PROC_DIR / "data" / "gene2go_all.pkl", "rb"))
genes = list(adata.var.gene_name)
AUX = {"gene2vec.npy shape": g2v.shape, "go.csv edges (Jaccard>0.1)": len(go), "go.csv genes": go["target"].nunique(),
       "reduced GO graph edges after top-(k+1)": len(go_top),
       "Gene2Vec coverage (RBA)": round(np.mean([g in g2v_words for g in genes]), 4), "Gene2Vec coverage (Supp Table 1)": 0.689,
       "GO coverage (RBA, gene2go_all.pkl)": round(np.mean([g in gene2go for g in genes]), 4), "GO coverage (Supp Table 1)": 0.632}
DEVIATIONS += [
 {"item": "縮約 GO graph (data/norman/go.csv)", "original": "著者 SharePoint 配布ファイル", "rba": "公式 attnpert.utils.get_go_auto で gene2go_all.pkl (GEARS Dataverse 6153417) から生成",
  "reason": "SharePoint はログイン要求（取得しない方針）。README は自動生成を公式手順として記載", "impact": f"GO coverage {AUX['GO coverage (RBA, gene2go_all.pkl)']} vs Supp Table 1 0.632: gene2go の版が著者と異なる可能性"},
 {"item": "gene2vec.npy", "original": "著者 SharePoint 配布ファイル（欠損遺伝子は多変量正規から乱数補完, seed なし）", "rba": "公式 gene2vec_example.py を np.random.seed(0) の下で実行",
  "reason": "同上", "impact": f"Gene2Vec coverage {AUX['Gene2Vec coverage (RBA)']} vs Supp Table 1 0.689。欠損遺伝子の乱数埋め込みは著者と異なる"},
 {"item": "control ペアリング (cell_graphs.pkl)", "original": "PertData.load 時に unseeded np.random.randint", "rba": "同コードを np.random.seed(0) の下で実行（gene2vec_example.py 内の PertData.load）",
  "reason": "再現性のため", "impact": "原著でも 1 回だけ乱数で決まる。著者の割当とは異なる"},
]
UNCONFIRMED += [{"item": "gene2go_all.pkl / Gene2Vec 処理の同一性", "detail": "著者 SharePoint 版と比較不能。coverage が Supp Table 1 と約 1 ポイント異なる（§5 AUX）"}]
AUX'''))

A(md("## 6. Data Preprocessing"))
A(code('''X = adata.X
conds_all = adata.obs.condition.unique().tolist()
PREPROC = {"expression_scale": "GEARS 前処理済み値をそのまま使用（log 正規化値と考えられる。正規化手順は GEARS 側に委譲され本論文に記載なし）",
           "gene_filter": "なし（GEARS 前処理版の 5,045 遺伝子）。GO フィルタも行わない (attnpert PertData.load)",
           "n_cells": adata.n_obs, "n_genes": adata.n_vars, "dtype": str(X.dtype), "sparse": type(X).__name__,
           "max": float(X.max()), "min": float(X.min()), "is_integer_first2000": bool(np.allclose(X[:2000].toarray() % 1, 0)),
           "n_conditions": len(conds_all), "n_ctrl_cells": int((adata.obs.condition == "ctrl").sum()),
           "n_single_labels": sum(1 for c in conds_all if c != "ctrl" and "ctrl" in c.split("+")),
           "n_combo": sum(1 for c in conds_all if "ctrl" not in c.split("+")),
           "n_pert_genes": len({g for c in conds_all for g in c.split("+") if g != "ctrl"}),
           "pert_genes_all_in_expression_genes": all(g in set(adata.var.gene_name) for c in conds_all for g in c.split("+") if g != "ctrl"),
           "uns_keys": sorted(adata.uns.keys()), "source_of_definition": "attnpert/pertdata.py load(); Supp §1.1, Supp Table 1",
           "supp_table1": "Norman: 91,205 cells, 5,045 genes, 105 single, 131 two-gene"}
PREPROC'''))

A(md("""## 7. Original Data Split
分割は **AttentionPert 公式の `PertData.prepare_split(split='simulation', seed=s)`**（`run_attnpert.py`）が GPU ジョブ内で `data/norman/splits/` に書いた pkl を読む（未実行の split は、同じ公式 `DataSplitter` を CPU で直接呼んだ事前生成 `scripts/papers/03_AttentionPert/make_split.py` を使い、その旨を表示）。両者の一致も確認する。"""))
A(code('''SPLITS = {}
for s in CONFIG["seeds"]:
    p = SPLIT_DIR / f"norman_simulation_{s}_0.75.pkl"
    src = SPLIT_DIR if p.exists() else RUN_DIR / "split_prelim"
    s2c, sub = B.load_split(str(src), s)
    SPLITS[s] = {"train": s2c["train"], "val": s2c["val"], "test": s2c["test"], "subgroups": sub["test_subgroup"],
                 "val_subgroups": sub["val_subgroup"], "source": str(src)}
same = {}
for s in CONFIG["seeds"]:
    q, qs = B.load_split(str(RUN_DIR / "split_prelim"), s)
    same[s] = all(sorted(q[k]) == sorted(SPLITS[s][k]) for k in ("train", "val", "test")) and \\
              all(sorted(qs["test_subgroup"][k]) == sorted(SPLITS[s]["subgroups"][k]) for k in B.SUBGROUPS)
print("split used == CPU pre-generation:", same)
print("source:", {s: ("official run (PertData.prepare_split)" if SPLITS[s]["source"] == str(SPLIT_DIR) else "CPU pre-generation (official DataSplitter)") for s in SPLITS})

SUPP_T2 = {1: (9, 52, 18), 2: (7, 52, 18), 3: (2, 39, 23), 4: (6, 44, 21), 5: (10, 58, 16)}  # Supp Table 2 (seen0/2, 1/2, 2/2)
rows = []
gs = lambda cs: {g for c in cs for g in c.split("+") if g != "ctrl"}
for s, sp in SPLITS.items():
    r = {"split": s}
    for k in ("train", "val", "test"):
        cs = sp[k]; r[f"{k}_n"] = len(cs)
        r[f"{k}_single"] = sum(1 for c in cs if c != "ctrl" and "ctrl" in c.split("+")); r[f"{k}_combo"] = sum(1 for c in cs if "ctrl" not in c.split("+"))
        r[f"{k}_cells"] = int(adata.obs.condition.isin(cs).sum())
    for k in B.SUBGROUPS: r[k] = len(sp["subgroups"][k])
    r["trainval_genes"] = len(gs(sp["train"] + sp["val"]))
    r["supp_t2_seen0/1/2"] = str(SUPP_T2[s]); r["match_supp_t2"] = (r["combo_seen0"], r["combo_seen1"], r["combo_seen2"]) == SUPP_T2[s] and r["trainval_genes"] == 78
    rows.append(r)
SPLIT_TABLE = pd.DataFrame(rows); SPLIT_TABLE.to_csv(RES_DIR / "split_summary.tsv", sep="\\t", index=False); SPLIT_TABLE.T'''))
A(code('''# Original subgroup definition vs actual observation in the training information scope (experiment_plan §5.4)
rows = []
for s, sp in SPLITS.items():
    for scope in ("train", "train+val"):
        tr = sp["train"] + (sp["val"] if scope == "train+val" else [])
        singles = {g for c in tr if c != "ctrl" and "ctrl" in c.split("+") for g in c.split("+") if g != "ctrl"}
        anyg = gs(tr)
        for k in ("combo_seen0", "combo_seen1", "combo_seen2"):
            for c in sp["subgroups"][k]:
                gl = c.split("+")
                rows.append({"split": s, "scope": scope, "subgroup": k, "condition": c,
                             "n_genes_with_single_in_scope": sum(g in singles for g in gl),
                             "n_genes_seen_any_in_scope": sum(g in anyg for g in gl)})
OBS = pd.DataFrame(rows)
OBS_SUM = OBS.groupby(["scope", "subgroup", "split", "n_genes_with_single_in_scope"]).size().unstack(fill_value=0)
OBS_SUM.to_csv(RES_DIR / "subgroup_vs_observed.tsv", sep="\\t"); OBS_SUM'''))
A(code('''SPLIT_META = {"h5ad_md5": DATA_CHECK["perturb_processed.h5ad"], "code": "attnpert PertData.prepare_split / DataSplitter @ " + ENV["attnpert_commit"][:7],
              "settings": CONFIG["split"], "files": {}}
for s in CONFIG["seeds"]:
    for suf in ("", "_subgroup"):
        p = Path(SPLITS[s]["source"]) / f"norman_simulation_{s}_0.75{suf}.pkl"
        SPLIT_META["files"][f"{p.parent.name}/{p.name}"] = md5(p)
(RES_DIR / "split_meta.json").write_text(json.dumps(SPLIT_META, indent=1)); SPLIT_META'''))

A(md("""## 8. Original Benchmark Reproduction
- **Ctrl**: control 平均を全テスト条件の予測とし、公式評価関数で計算（決定論的、1 回）。
- **AttentionPert**: 公式 `run_attnpert.py`（無修正）を `run_attnpert_rba.py` 経由で split ごとに `--repeat 5 --epochs 20 --batch_size 128 --valid_every 1` で実行（GPU, `scripts/gpu_run.sh`）。
  ラッパーは best-val model の test 予測の条件平均を保存するだけ。公式ログの `test_combo_seen*_mse_top20_de_non_dropout` / `_pearson_delta` と、保存予測から再計算した値の一致を確認する。
- **CPA / GEARS**: 原著 repo に実行スクリプト・設定が無い（文献監査 §8）ため本 Phase では未実行（**報告値のみ参照**）。"""))
A(code('''inf = E.load_official_inference(AP_REPO)
TEST_COMBOS = {s: [c for k in ("combo_seen0", "combo_seen1", "combo_seen2") for c in SPLITS[s]["subgroups"][k]] for s in SPLITS}
SG_OF = {s: {c: k for k in B.SUBGROUPS for c in SPLITS[s]["subgroups"][k]} for s in SPLITS}

def eval_ctrl():
    out = []
    for s in SPLITS:
        pc = E.evaluate_means(inf, adata, TEST_COMBOS[s], B.ctrl_prediction(adata, TEST_COMBOS[s]))
        out.append(pc.reset_index().assign(split=s, method="Ctrl", rep=0))
    return pd.concat(out, ignore_index=True)
PC_CTRL = cached("pc_ctrl", eval_ctrl, {"splits": {s: sorted(TEST_COMBOS[s]) for s in SPLITS}, "h5ad": DATA_CHECK["perturb_processed.h5ad"]})

def eval_attnpert():
    out = []
    for s in SPLITS:
        reps = B.load_attnpert_preds(str(PRED_DIR), s, CONFIG["repeats_per_split"], adata.n_vars)
        for j, pm in reps.items():
            conds = [c for c in TEST_COMBOS[s] if c in pm]
            pc = E.evaluate_means(inf, adata, conds, {c: pm[c] for c in conds})
            out.append(pc.reset_index().assign(split=s, method="AttentionPert", rep=j))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["condition", "split", "method", "rep", "mse_de", "pearson_delta_all"])
PRED_FILES = sorted(p.name for p in PRED_DIR.glob("split*_rep*.npz")) if PRED_DIR.exists() else []
PC_AP = cached("pc_attnpert", eval_attnpert, {"files": PRED_FILES, "mtimes": [os.path.getmtime(PRED_DIR / f) for f in PRED_FILES]})
print("AttentionPert prediction files:", PRED_FILES)'''))
A(code('''PC = pd.concat([PC_CTRL, PC_AP], ignore_index=True)
PC["subgroup"] = [SG_OF[s][c] for s, c in zip(PC.split, PC.condition)]
g = PC.groupby(["method", "split", "rep", "subgroup"])
RUNS = g[["mse_de", "pearson_delta_all"]].mean().join(g.size().rename("n")).reset_index()   # official aggregation: mean over conditions
ctrl_mse = RUNS[RUNS.method == "Ctrl"].set_index(["split", "subgroup"])["mse_de"]
RUNS["rel_mse_de"] = 100 * RUNS["mse_de"] / [ctrl_mse[(s, q)] for s, q in zip(RUNS.split, RUNS.subgroup)]
RUNS.to_csv(RES_DIR / "runs_subgroup_metrics.tsv", sep="\\t", index=False)

REP = pd.read_csv(RES_DIR / "reported_values.tsv", sep="\\t")
REP["reported"] = pd.to_numeric(REP["reported"]); REP["reported_sd"] = pd.to_numeric(REP["reported_sd"], errors="coerce")
sd1 = lambda x: x.std(ddof=1) if len(x) > 1 else np.nan
agg = RUNS.groupby(["method", "split", "subgroup"]).agg(
    mse_de=("mse_de", "mean"), mse_de_sd=("mse_de", sd1), rel_mse_de=("rel_mse_de", "mean"), rel_mse_de_sd=("rel_mse_de", sd1),
    pearson_delta_all=("pearson_delta_all", "mean"), pearson_delta_all_sd=("pearson_delta_all", sd1),
    n_rep=("rep", "nunique"), n_cond=("n", "first")).reset_index()
REPRO = []
for _, r in REP.iterrows():
    m = agg[(agg.method == r.method) & (agg.split == r.split) & (agg.subgroup == r.subgroup)]
    run = r.method in ("Ctrl", "AttentionPert")
    REPRO.append({"figure_table": r.source, "metric": r.metric, "subgroup": r.subgroup, "split_or_seed": r.split, "method": r.method,
                  "reported": r.reported, "reported_sd": r.reported_sd,
                  "reproduced": m[r.metric].iloc[0] if len(m) else np.nan, "reproduced_sd": m[r.metric + "_sd"].iloc[0] if len(m) else np.nan,
                  "n_rep_reported": 1 if r.method == "Ctrl" else 5, "n_rep_reproduced": int(m.n_rep.iloc[0]) if len(m) else 0,
                  "implementation": {"Ctrl": "official eval code", "AttentionPert": "official (+ prediction-capture wrapper)"}.get(r.method, "not run (reported only)"),
                  "note": "" if run else "CPA/GEARS: 実行コード・設定が原著 repo に無く未実行"})

def repro_table(rows):
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["abs_diff"] = df["reproduced"] - df["reported"]
    df["rel_diff"] = np.where(df["reported"].abs() > 1e-12, df["abs_diff"] / df["reported"].abs(), np.nan)
    for tol in (0.05, 0.10, 0.20):          # convenience thresholds only (experiment_plan §6.2)
        df[f"within_{int(tol*100)}pct"] = (df["rel_diff"].abs() <= tol).where(df["reproduced"].notna())
    df["within_2sd_reported"] = (df["abs_diff"].abs() <= 2 * df["reported_sd"]).where(df["reported_sd"].notna() & df["reproduced"].notna())
    return df
RT = repro_table(REPRO)
RT[RT.method == "Ctrl"].pivot_table(index=["split_or_seed", "subgroup"], columns="metric", values=["reported", "reproduced"]).round(4)'''))
A(code('''# Ctrl rho_Delta(all) with more digits (Split 4 seen0/2 reported "-5.609" is outside [-1, 1])
RUNS[(RUNS.method == "Ctrl")].pivot_table(index="split", columns="subgroup", values="pearson_delta_all").applymap(lambda v: f"{v:.5f}")'''))
A(code('''# AttentionPert: reproduced vs reported (Table 1 = split 1; Supp Table 3 = splits 2-5)
t = RT[(RT.method == "AttentionPert") & RT.reproduced.notna()]
if len(t):
    display(t[["split_or_seed", "subgroup", "metric", "reported", "reported_sd", "reproduced", "reproduced_sd", "n_rep_reproduced",
               "abs_diff", "rel_diff", "within_5pct", "within_10pct", "within_20pct", "within_2sd_reported"]].round(4))
else:
    print("AttentionPert predictions not available yet (GPU runs pending)")'''))
A(code('''# Cross-check: official log lines vs recomputation from saved mean predictions
def parse_logs():
    rows = []
    for s in CONFIG["seeds"]:
        f = Path(f"/data/rba/logs/03_AttentionPert/split{s}.log")
        if not f.exists(): continue
        rep = -1
        for line in f.read_text().splitlines():
            if "EXPERIMENT: " in line: rep += 1
            m = re.match(r"test_(combo_seen\\d|unseen_single)_(mse_top20_de_non_dropout|pearson_delta): (.+)", line.strip())
            if m: rows.append({"split": s, "rep": rep, "subgroup": m.group(1), "key": m.group(2), "log_value": float(m.group(3))})
    return pd.DataFrame(rows)
LOGV = parse_logs()
if len(LOGV):
    LOGV = LOGV[LOGV.subgroup != "unseen_single"].copy()
    k2m = {"mse_top20_de_non_dropout": "mse_de", "pearson_delta": "pearson_delta_all"}
    look = RUNS[RUNS.method == "AttentionPert"].set_index(["split", "rep", "subgroup"])
    LOGV["recomputed"] = [look[k2m[r.key]].get((r.split, r.rep, r.subgroup), np.nan) for r in LOGV.itertuples()]
    LOGV["abs_diff"] = (LOGV.log_value - LOGV.recomputed).abs()
    print("n log values:", len(LOGV), " max |log - recomputed|:", LOGV.abs_diff.max())
    LOGV.to_csv(RES_DIR / "log_vs_recomputed.tsv", sep="\\t", index=False)
else:
    print("no completed official logs yet")'''))
A(code('''# GPU resource measurements from the logs (epoch time, peak GPU memory)
def log_resources():
    rows = []
    for f in sorted(Path("/data/rba/logs/03_AttentionPert").glob("*.log")):
        txt = f.read_text()
        ep = [float(x) for x in re.findall(r"Time in mins: ([0-9.]+)", txt)]
        pk = [float(x) for x in re.findall(r"peak_gpu_alloc_GB=([0-9.]+)", txt)]
        st, en = re.search(r"# start: (\\S+)", txt), re.search(r"# end: (\\S+) rc=(\\d+)", txt)
        rows.append({"log": f.name, "n_epochs_logged": len(ep), "train_epoch_min_mean": np.mean(ep) if ep else np.nan,
                     "peak_gpu_alloc_GB": max(pk) if pk else np.nan, "start": st.group(1) if st else None,
                     "end": en.group(1) if en else None, "rc": en.group(2) if en else None})
    return pd.DataFrame(rows)
RES_LOG = log_resources(); RES_LOG.to_csv(RES_DIR / "gpu_resources.tsv", sep="\\t", index=False); RES_LOG'''))

A(md("""## 9. Additive-Single
学習情報範囲（主: train、感度: train+val。いずれも ctrl を含む）の単独摂動平均から `ŷ = ȳ_ctrl + Σ(ȳ_g − ȳ_ctrl)`。
`mode="set"`（AttentionPert の入力は遺伝子上の 0/1 摂動指示ベクトルで、`A+ctrl` と `ctrl+A`、`A+B` と `B+A` を区別しない: `attnpert/pertdata.py` create_cell_graph）。
発現空間は GEARS 版 Norman の値そのまま（5,045 遺伝子）。test の発現値は学習・λ 選択に使わない（`ra.assert_disjoint`）。
予測は条件平均ベクトルで、公式評価関数（条件平均どうしの比較）に差し込む（`ap_eval.build_test_res`）。評価対象遺伝子（top20 non-dropout DE）は原著どおり全データ由来の `adata.uns` を使う（原著手法と同一の評価処理）。"""))
A(md("""## 10. Additive-Regression
`ȳ_p = μ + Σ β_g`（リッジ、μ 罰則なし）。λ は学習情報範囲内部の 5-fold CV（多重摂動条件で fold、全遺伝子 MSE、seed 0）で選択。適用可否は推定可能性（デザイン行列の行空間）。"""))
A(code('''def run_additive():
    preds, apps, infos = {}, [], []
    for s in SPLITS:
        s2c = {k: SPLITS[s][k] for k in ("train", "val", "test")}
        sub = {"test_subgroup": SPLITS[s]["subgroups"]}
        for scope in ("train", "train+val"):
            p, app, info = B.fit_and_predict(adata, s2c, sub, scope, CONFIG["regression_lambdas"], CONFIG["regression_cv_folds"], CONFIG["regression_cv_seed"])
            preds[(s, scope)] = p
            apps.append(app.assign(split=s, scope=scope))
            infos.append({"split": s, "scope": scope, **{k: (json.dumps(v) if isinstance(v, dict) else v) for k, v in info.items()}})
    return preds, pd.concat(apps, ignore_index=True), pd.DataFrame(infos)
ADD_PREDS, ADD_APP, REG_INFO = cached("additive", run_additive, {"splits": {s: sorted(SPLITS[s]["train"]) + sorted(SPLITS[s]["val"]) for s in SPLITS}, "cfg": CONFIG,
                                                                  "rba_additive_md5": md5(REPO / "scripts" / "rba_additive.py")})
REG_INFO.to_csv(RES_DIR / "regression_lambda.tsv", sep="\\t", index=False)
REG_INFO[["split", "scope", "n_train_conditions", "rank", "n_params", "lambda", "lambda_selection", "cv_skipped_not_estimable"]]'''))
A(code('''def eval_additive():
    out = []
    for (s, scope), p in ADD_PREDS.items():
        pcs = B.evaluate_methods(inf, adata, {m: {c: v for c, v in d.items() if c in TEST_COMBOS[s]} for m, d in p.items()})
        if len(pcs): out.append(pcs.assign(split=s, scope=scope, rep=0))
    return pd.concat(out, ignore_index=True)
PC_ADD = cached("pc_additive", eval_additive, {"k": sorted(map(str, ADD_PREDS)), "add": md5(REPO / "scripts" / "rba_additive.py"), "splits": {s: sorted(TEST_COMBOS[s]) for s in SPLITS}})
PC_ADD["subgroup"] = [SG_OF[s][c] for s, c in zip(PC_ADD.split, PC_ADD.condition)]
PC_ADD.groupby(["scope", "method", "split", "subgroup"])[["mse_de", "pearson_delta_all"]].agg(["mean", "count"]).round(4)'''))

A(md("""## 11. Baseline Audit
### 11.1 適用率（評価単位 = split × サブグループ × 情報範囲）"""))
A(code('''app = ADD_APP[ADD_APP.subgroup != "unseen_single"]
APPLIC_T = app.groupby(["scope", "split", "subgroup"]).agg(
    n_test=("condition", "size"), n_single_applicable=("additive_single_applicable", "sum"),
    n_regression_estimable=("additive_regression_estimable", "sum")).reset_index()
APPLIC_T["rate_single"] = APPLIC_T.n_single_applicable / APPLIC_T.n_test
APPLIC_T["rate_regression"] = APPLIC_T.n_regression_estimable / APPLIC_T.n_test
APPLIC_T["figure_table"] = np.where(APPLIC_T.split == 1, "main Table 1", "Supp Table 3")
APPLIC = [APPLIC_T]
APPLIC_T.pivot_table(index=["scope", "subgroup"], columns="split", values=["n_test", "n_single_applicable", "n_regression_estimable"])'''))
A(md("""### 11.2 原著尺度での比較（同一条件集合で再集計）
- `all`: 原著どおりサブグループ全条件（Ctrl・AttentionPert。CPA/GEARS は報告値のみ）。
- `applicable_<D>_<scope>`: 加法モデル D が適用可能な条件のみ。Ctrl・AttentionPert も同じ条件集合で再集計。
AttentionPert は split ごとに 5 反復の平均（SD は反復間）。"""))
A(code('''def set_summary(pc, conds, metrics=("mse_de", "pearson_delta_all")):
    sub = pc[pc.condition.isin(conds)]
    r = sub.groupby("rep")[list(metrics)].mean()
    out = {m: r[m].mean() for m in metrics}
    out.update({m + "_sd": (r[m].std(ddof=1) if len(r) > 1 else np.nan) for m in metrics})
    out.update({"n": sub.condition.nunique(), "n_rep": len(r)})
    return out

rows = []
for s in SPLITS:
    for q in ("combo_seen0", "combo_seen1", "combo_seen2"):
        sets = {"all": SPLITS[s]["subgroups"][q]}
        for scope in ("train", "train+val"):
            a = ADD_APP[(ADD_APP.split == s) & (ADD_APP.scope == scope) & (ADD_APP.subgroup == q)]
            sets[f"applicable_Single_{scope}"] = a.loc[a.additive_single_applicable, "condition_label"].tolist()
            sets[f"applicable_Regression_{scope}"] = a.loc[a.additive_regression_estimable, "condition_label"].tolist()
        for setname, cs in sets.items():
            if not len(cs): continue
            for meth in ("Ctrl", "AttentionPert"):
                pc = PC[(PC.method == meth) & (PC.split == s)]
                if len(pc): rows.append({"split": s, "subgroup": q, "set": setname, "method": meth, **set_summary(pc, cs)})
            if setname != "all":
                D = "Additive-" + setname.split("_")[1]; scope = setname.split("_")[2]
                pa = PC_ADD[(PC_ADD.split == s) & (PC_ADD.scope == scope) & (PC_ADD.method == D)]
                rows.append({"split": s, "subgroup": q, "set": setname, "method": D, **set_summary(pa, cs)})
CMP = pd.DataFrame(rows)
ctrl_ref = CMP[CMP.method == "Ctrl"].set_index(["split", "subgroup", "set"])["mse_de"]
CMP["rel_mse_de"] = 100 * CMP.mse_de / [ctrl_ref.get((s, q, st), np.nan) for s, q, st in zip(CMP.split, CMP.subgroup, CMP.set)]
CMP.to_csv(RES_DIR / "comparison_by_set.tsv", sep="\\t", index=False)
CMP[CMP.set.isin(["all", "applicable_Single_train", "applicable_Regression_train"])].pivot_table(
    index=["subgroup", "split", "set"], columns="method", values=["mse_de", "pearson_delta_all"]).round(3)'''))
A(code('''# Table 1 (Split 1) style table with additive rows (reported CPA/GEARS kept separate)
def table1_like(split):
    out = []
    n_of = SPLIT_TABLE.set_index("split")
    for q in ("combo_seen0", "combo_seen1", "combo_seen2"):
        for meth in ("Ctrl", "CPA", "GEARS", "AttentionPert"):
            rp = REP[(REP.split == split) & (REP.method == meth) & (REP.subgroup == q)].set_index("metric")
            rr = CMP[(CMP.split == split) & (CMP.subgroup == q) & (CMP.set == "all") & (CMP.method == meth)]
            out.append({"subgroup": q, "method": meth, "set": "all", "n": int(n_of.loc[split, q]),
                        "MSE(DE) reported": rp.reported.get("mse_de"), "MSE(DE) reproduced": rr.mse_de.squeeze() if len(rr) else np.nan,
                        "MSE(DE) reproduced SD": rr.mse_de_sd.squeeze() if len(rr) else np.nan,
                        "rhoΔ reported": rp.reported.get("pearson_delta_all"), "rhoΔ reproduced": rr.pearson_delta_all.squeeze() if len(rr) else np.nan})
        for scope in ("train", "train+val"):
            for D in ("Single", "Regression"):
                cs = CMP[(CMP.split == split) & (CMP.subgroup == q) & (CMP.set == f"applicable_{D}_{scope}")]
                if not len(cs):
                    out.append({"subgroup": q, "method": f"Additive-{D} [{scope}]", "set": "-", "n": 0, "note": "判定不能（加法比較不能）: 適用可能条件 0"}); continue
                for meth in ("Ctrl", "AttentionPert", f"Additive-{D}"):
                    rr = cs[cs.method == meth]
                    if len(rr): out.append({"subgroup": q, "method": f"{meth} [{scope}]" if meth.startswith("Additive") else meth, "set": f"applicable_{D}_{scope}",
                                            "n": int(rr.n.squeeze()), "MSE(DE) reproduced": rr.mse_de.squeeze(), "MSE(DE) reproduced SD": rr.mse_de_sd.squeeze(),
                                            "rhoΔ reproduced": rr.pearson_delta_all.squeeze()})
    return pd.DataFrame(out)
T1 = table1_like(1); T1.to_csv(RES_DIR / "table1_with_additive.tsv", sep="\\t", index=False); T1.round(3)'''))
A(code('''import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
COL = {"Ctrl": "#9e9e9e", "CPA": "#f0a35e", "GEARS": "#d9534f", "AttentionPert": "#2e7d32", "Additive-Single": "#1f5fa8", "Additive-Regression": "#7fa7d9"}
def fig_split_panels(scope="train"):
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.4), sharex=True)
    xs = np.arange(1, 6)
    for j, q in enumerate(("combo_seen0", "combo_seen1", "combo_seen2")):
        for i, met in enumerate(("mse_de", "pearson_delta_all")):
            ax = axes[i, j]
            for k, meth in enumerate(("Ctrl", "CPA", "GEARS", "AttentionPert")):
                off = (k - 2.5) * 0.09
                rp = REP[(REP.method == meth) & (REP.subgroup == q) & (REP.metric == met)].set_index("split")
                if meth in ("CPA", "GEARS", "AttentionPert") and len(rp):
                    ax.errorbar(xs + off, rp.reported.reindex(xs), yerr=rp.reported_sd.reindex(xs), fmt="o", mfc="none", color=COL[meth], ms=4, lw=0.8,
                                label=f"{meth} (reported, all)")
                rr = CMP[(CMP.method == meth) & (CMP.subgroup == q) & (CMP.set == "all")].set_index("split")
                if len(rr):
                    ax.errorbar(xs + off + 0.03, rr[met].reindex(xs), yerr=rr[met + "_sd"].reindex(xs), fmt="o", color=COL[meth], ms=4, lw=0.8,
                                label=f"{meth} (reproduced, all)")
            for k, D in enumerate(("Single", "Regression")):
                ra_ = CMP[(CMP.method == f"Additive-{D}") & (CMP.subgroup == q) & (CMP.set == f"applicable_{D}_{scope}")].set_index("split")
                ap_ = CMP[(CMP.method == "AttentionPert") & (CMP.subgroup == q) & (CMP.set == f"applicable_{D}_{scope}")].set_index("split")
                if len(ra_):
                    ax.plot(xs + (k + 1.6) * 0.09, ra_[met].reindex(xs), "s", color=COL[f"Additive-{D}"], ms=5, label=f"Additive-{D} (applicable set)")
                    if len(ap_):
                        ax.plot(xs + (k + 1.6) * 0.09, ap_[met].reindex(xs), "x", color=COL["AttentionPert"], ms=6, label="AttentionPert on same applicable set")
                elif i == 0:
                    ax.text(0.5, 0.95 - 0.07 * k, f"Additive-{D}: applicable 0 (not comparable)", transform=ax.transAxes, ha="center", va="top", fontsize=7, color=COL[f"Additive-{D}"])
            ax.set_title(f"{q.replace('combo_', '')} - {'MSE(DE) (lower better)' if met == 'mse_de' else 'rhoDelta(all) (higher better)'}", fontsize=9)
            ax.set_xticks(xs); ax.grid(alpha=0.3, lw=0.5)
            if i == 1: ax.set_xlabel("split")
    hh, ll = [], []
    for ax in axes.ravel():
        for a, b in zip(*ax.get_legend_handles_labels()):
            if b not in ll: hh.append(a); ll.append(b)
    fig.legend(hh, ll, loc="lower center", ncol=3, fontsize=7, frameon=False)
    fig.suptitle(f"AttentionPert Table 1 (split 1) / Supp Table 3 (splits 2-5) + additive baselines (info scope: {scope})", fontsize=10)
    fig.tight_layout(rect=(0, 0.13, 1, 0.96))
    for ext in ("png", "svg"): fig.savefig(FIG_DIR / f"table1_supp3_additive_{scope.replace('+', 'plus')}.{ext}", dpi=100)
    return fig
fig_split_panels("train"); fig_split_panels("train+val"); plt.close("all")
print(sorted(p.name for p in FIG_DIR.iterdir()))'''))

A(md("""## 12. Metric Audit（副解析）
Phase 3 では実施しない（Phase 4）。Ctrl の ρΔ(all) が丸め誤差の相関であること（§3, §8）のみ記録した。"""))
A(md("""## 13. Ablation Audit（文献上の整理のみ）
- 本文 Table 5: NA-bias 除去で seen0/2 0.168, 1/2 0.196, 2/2 0.104（full 0.159/0.193/0.097）。PW only 0.172/0.202/0.120。
- 本文 Table 4: seen2/2 では改変 GEARS（cross-gene 無し + Rd）0.087±0.003 が AttentionPert 0.097±0.008 より低い。
- 非加法成分を除いた比較はあるが、**単独効果の和（加法予測）そのものとの定量比較は無い**（文献監査 §13）。追加実行は Phase 4 以降で承認後。"""))

A(md("""## 14. Claim Audit（暫定）
### 14.1 不確かさの推定方法（判定前に記述）
- 階層: split（5、test 条件集合が異なる）> seed（各 split 5 反復、学習乱数のみ）> test 摂動条件 > 遺伝子の共有（同じ遺伝子を含むペア）。同じ test ペアが複数 split に出る。
- **主: split 単位の対応のある差**。Δ_s = M(AttentionPert) − M(D)（M は大きいほど良い向き: MSE は符号反転）。AttentionPert は split 内で 5 反復の平均。
  同一 split・同一サブグループ・D の適用可能条件集合で計算。適用可能条件が 1 件以上ある split について t 分布 95% CI（df = 有効 split 数 − 1）。有効 split < 3 なら CI を出さない。
- 副: Split 1（本文 Table 1）単独について test 条件単位の対応付き bootstrap（10,000 回、seed 0）と遺伝子クラスター bootstrap（摂動遺伝子を復元抽出し、両遺伝子が抽出された条件を重複度の積で重み付け）。
- 判定（experiment_plan v0.3 §8.3）は主 CI で機械的に行う。B* = 原著比較手法（CPA, GEARS）の最良だが、本 Phase では**再現値が無く、報告値は全条件集合の値**。
  そのため `M(D) ≤ M(B*)`（維持 / 縮小の区別）は「全 split で適用可能集合 = 全条件集合」の場合に限り報告値で参考比較し、それ以外は「B* 比較不能」と注記する。
- 主解析は info scope = train、train+val は感度解析。尺度ごと・加法モデルごとに別判定。同等性は主張しない（マージン未設定）。"""))
A(code('''from scipy import stats
def oriented(v, metric): return -v if metric == "mse_de" else v

def split_deltas(D, scope, q, metric):
    rows = []
    for s in SPLITS:
        c = CMP[(CMP.split == s) & (CMP.subgroup == q) & (CMP.set == f"applicable_{D.split('-')[1]}_{scope}")]
        a, d = c[c.method == "AttentionPert"], c[c.method == D]
        if len(a) and len(d):
            rows.append({"split": s, "n": int(d.n.squeeze()), "A": a[metric].squeeze(), "A_sd_seeds": a[metric + "_sd"].squeeze(), "D": d[metric].squeeze(),
                         "delta": oriented(a[metric].squeeze(), metric) - oriented(d[metric].squeeze(), metric)})
    return pd.DataFrame(rows)

def t_ci(x):
    x = np.asarray(x, float); n = len(x)
    if n < 3: return (np.nan, np.nan)
    se = x.std(ddof=1) / np.sqrt(n); qq = stats.t.ppf(0.975, n - 1)
    return (x.mean() - qq * se, x.mean() + qq * se)

def verdict(lo, hi, b_star_note):
    if not np.isfinite(lo): return "判定不能（不確かさ推定不能）", "ci_unavailable"
    if lo > 0:
        v = {"D<=B*": "優位性維持", "D>B*": "優位性縮小"}.get(b_star_note, "原著手法が有意に優れる（維持/縮小は B* 比較不能）")
        return v, "original_better"
    if hi < 0: return "逆転", "additive_better"
    return "明確な差なし", "no_clear_difference"

CLAIMS = []
have_ap = len(PC_AP) > 0
nkey = lambda D: "n_single_applicable" if D.endswith("Single") else "n_regression_estimable"
for scope in ("train", "train+val"):
    for q, cid in (("combo_seen0", "C1/C2/C3"), ("combo_seen1", "C1/C3"), ("combo_seen2", "C1/C3")):
        for metric in ("mse_de", "pearson_delta_all"):
            for D in ("Additive-Single", "Additive-Regression"):
                at = APPLIC_T[(APPLIC_T.scope == scope) & (APPLIC_T.subgroup == q)]
                n_app, n_tot = int(at[nkey(D)].sum()), int(at.n_test.sum())
                rec = {"claim_id": cid, "metric": metric, "subgroup": q, "additive_model": D, "info_scope": scope,
                       "n_applicable": n_app, "n_total": n_tot, "ci_method": "t over splits (seed-averaged A, paired on applicable set)",
                       "equivalence_margin": "未設定", "tost_result": "実施せず"}
                if n_app == 0:
                    rec.update(verdict="判定不能（加法比較不能）", sig_direction="no_applicable",
                               note="全 split で構成遺伝子の単独摂動（および当該遺伝子を含む条件）が学習情報範囲に無い。代入はしない")
                elif not have_ap:
                    rec.update(verdict="未判定（AttentionPert 再現待ち）", sig_direction="pending")
                else:
                    sd = split_deltas(D, scope, q, metric)
                    lo, hi = t_ci(sd.delta)
                    full = all(int(at[at.split == s][nkey(D)].squeeze()) == int(at[at.split == s].n_test.squeeze()) for s in at.split)
                    bnote = "B* 比較不能"
                    if full:
                        bs = REP[(REP.method.isin(["CPA", "GEARS"])) & (REP.subgroup == q) & (REP.metric == metric)]
                        best = bs.groupby("split").reported.min() if metric == "mse_de" else bs.groupby("split").reported.max()
                        dv = sd.set_index("split").D
                        bnote = "D>B*" if np.mean([oriented(dv[s], metric) > oriented(best[s], metric) for s in sd.split]) > 0.5 else "D<=B*"
                    v, sig = verdict(lo, hi, bnote)
                    rec.update(n_splits=len(sd), M_A=sd.A.mean(), M_D=sd.D.mean(), delta=sd.delta.mean(), ci_low=lo, ci_high=hi,
                               rel_delta=sd.delta.mean() / abs(sd.D.mean()), sig_direction=sig, verdict=v,
                               rank_reversal_point_estimate=bool(sd.delta.mean() < 0), n_splits_D_better=int((sd.delta < 0).sum()), b_star=bnote,
                               note=("B* は報告値（全条件集合, split 多数決）による参考" if full else "適用可能集合が全条件集合と一致しない split があり B* 比較不能"))
                CLAIMS.append(rec)
CL = pd.DataFrame(CLAIMS); CL.to_csv(RES_DIR / "claims.tsv", sep="\\t", index=False)
CL[CL.info_scope == "train"].drop(columns=["ci_method", "equivalence_margin", "tost_result"], errors="ignore").round(4)'''))
A(code('''CL[CL.info_scope == "train+val"].drop(columns=["ci_method", "equivalence_margin", "tost_result"], errors="ignore").round(4)'''))
A(code('''# Per-split deltas (seen2/2) for transparency
if have_ap:
    PER_SPLIT = pd.concat([split_deltas(D, sc_, "combo_seen2", m).assign(D=D, scope=sc_, metric=m)
                           for D in ("Additive-Single", "Additive-Regression") for sc_ in ("train", "train+val") for m in ("mse_de", "pearson_delta_all")])
    PER_SPLIT.to_csv(RES_DIR / "per_split_deltas_seen2.tsv", sep="\\t", index=False)
    display(PER_SPLIT.round(4))'''))
A(code('''# Secondary: Split 1 condition-level paired bootstrap and gene-cluster bootstrap (seen2/2)
def boot_split1(D, scope, metric, B_=CONFIG["bootstrap_reps"]):
    if not have_ap: return None
    col = "additive_single_applicable" if D.endswith("Single") else "additive_regression_estimable"
    conds = ADD_APP[(ADD_APP.split == 1) & (ADD_APP.scope == scope) & (ADD_APP.subgroup == "combo_seen2") & ADD_APP[col]].condition_label.tolist()
    if not conds: return None
    a = PC_AP[(PC_AP.split == 1) & PC_AP.condition.isin(conds)].groupby("condition")[metric].mean()
    d = PC_ADD[(PC_ADD.split == 1) & (PC_ADD.scope == scope) & (PC_ADD.method == D) & PC_ADD.condition.isin(conds)].set_index("condition")[metric]
    diff = (oriented(a, metric) - oriented(d, metric)).loc[conds].to_numpy()
    rng = np.random.default_rng(CONFIG["bootstrap_seed"])
    bs = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(B_)])
    genes_ = sorted({x for c in conds for x in c.split("+")}); gi = {x: i for i, x in enumerate(genes_)}
    pairs = np.array([[gi[x] for x in c.split("+")] for c in conds])
    bg = []
    for _ in range(B_):
        cnt = np.bincount(rng.integers(0, len(genes_), len(genes_)), minlength=len(genes_))
        w = cnt[pairs[:, 0]] * cnt[pairs[:, 1]]
        if w.sum() > 0: bg.append((w * diff).sum() / w.sum())
    return {"D": D, "scope": scope, "metric": metric, "n": len(diff), "delta": diff.mean(), "n_conditions_D_better": int((diff < 0).sum()),
            "cond_boot_lo": np.quantile(bs, 0.025), "cond_boot_hi": np.quantile(bs, 0.975),
            "gene_boot_lo": np.quantile(bg, 0.025), "gene_boot_hi": np.quantile(bg, 0.975), "gene_boot_valid": len(bg)}
BOOT = pd.DataFrame([r for r in (boot_split1(D, sc_, m) for D in ("Additive-Single", "Additive-Regression") for sc_ in ("train", "train+val")
                                  for m in ("mse_de", "pearson_delta_all")) if r])
if len(BOOT): BOOT.to_csv(RES_DIR / "split1_bootstrap_seen2.tsv", sep="\\t", index=False)
BOOT.round(4)'''))

A(md("""## 15. Limitations
- CPA・GEARS は実行していない（原著 repo に実行コード・設定なし）。B* は報告値のみで、加法モデルの適用可能部分集合上の値が無い。
- seen 0/2・seen 1/2（本文 Table 1 の 3 列中 2 列、原著の最も強い主張 C2 を含む）は加法モデル 2 種とも適用可能条件 0 → 判定不能（加法比較不能）。
- seen 2/2 は train のみでは原著定義の一部の条件で単独摂動が validation 側にある（§7）。
- 縮約 GO graph・gene2vec.npy・control ペアリングは公式コードで再生成（著者ファイルと同一ではない）。
- 同じ test ペアが複数 split に出るため、split 単位の t 区間は独立性を過大評価しうる。"""))
A(code('''pd.DataFrame(DEVIATIONS)'''))
A(code('''UNCONFIRMED += [{"item": "CPA / GEARS の実行設定", "detail": "原著に batch size 128 以外の記載なし。実行スクリプトなし"},
                {"item": "Supp Table 3 Split 4 Ctrl ρΔ(all) seen0/2 = −5.609", "detail": "値域外。再現値から誤植と判断（原値は未確認）"}]
pd.DataFrame(UNCONFIRMED)'''))
A(md("## 16. Summary（保存）"))
A(code('''def save_outputs():
    out = {"repro": repro_table(REPRO), "applicability": pd.concat(APPLIC) if APPLIC else pd.DataFrame(),
           "claims": pd.DataFrame(CLAIMS), "deviations": pd.DataFrame(DEVIATIONS),
           "unconfirmed": pd.DataFrame(UNCONFIRMED), "timing": pd.DataFrame(TIMING),
           "per_condition_ctrl_attnpert": PC, "per_condition_additive": PC_ADD}
    for k, v in out.items(): v.to_csv(RES_DIR / f"{k}.tsv", sep="\\t", index=False)
    (RES_DIR / "environment.json").write_text(json.dumps(ENV, indent=2, default=str))
    (RES_DIR / "config.json").write_text(json.dumps(CONFIG, indent=2, default=str))
    (RES_DIR / "preprocessing.json").write_text(json.dumps(PREPROC, indent=2, default=str))
    return {k: len(v) for k, v in out.items()}
save_outputs()'''))

nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "rba-attentionpert", "display_name": "rba-attentionpert", "language": "python"}
nbformat.write(nb, NB)
print("written", NB, len(cells))
