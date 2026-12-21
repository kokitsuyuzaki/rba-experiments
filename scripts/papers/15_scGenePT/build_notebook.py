"""Build notebooks/15_scGenePT.ipynb from templates/RBA.ipynb (structure) + paper-specific cells.
Run with the rba-jupyter python; execute afterwards with nbconvert (kernel rba-scgenept)."""
import json, copy
import nbformat as nbf

REPO = "/home/ubuntu/rba-experiments"
tpl = nbf.read(f"{REPO}/templates/RBA.ipynb", as_version=4)
setup_src = tpl.cells[2].source.replace('PAPER_ID, METHOD = "<NN>", "<Method>"', 'PAPER_ID, METHOD = "15", "scGenePT"')
env_src = [c.source for c in tpl.cells if c.cell_type == "code" and "def env_report" in c.source][0]
repro_src = [c.source for c in tpl.cells if c.cell_type == "code" and "def repro_table" in c.source][0]
save_src = [c.source for c in tpl.cells if c.cell_type == "code" and "def save_outputs" in c.source][0].replace("# save_outputs()", "save_outputs()")

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s))
code = lambda s: C.append(nbf.v4.new_code_cell(s))

md("""# RBA Notebook — `15 scGenePT`（追加コホート）

**Retrospective Benchmark Audit** — `templates/RBA.ipynb` に基づく。Phase 2（原著ベンチマークの再現）+ Phase 3（Baseline Audit・暫定 Claim Audit）。
kernel: `rba-scgenept`（`envs/15_scGenePT.yml`）。GPU 学習は `scripts/gpu_run.sh` 経由で別途実行し（`scripts/papers/15_scGenePT/`）、本 Notebook はその出力（`/data/rba/runs/15_scGenePT/`）を読み込んで集計する。
報告書: `docs/audits/15_scGenePT.md`。原著の**報告値**と RBA の**再現値**は別の列に記録する。""")
md("## 0. Setup（設定・キャッシュ・記録用の表）")
code(setup_src.replace('"dataset": "<name/version>", "split": "<original split definition>", "seeds": [],',
                       '"dataset": "Norman 2019, GEARS processed (Dataverse 6154020) via cell-gears 0.0.2 (no GO filter)",\n    "split": "GEARS simulation, cell-gears 0.0.2 prepare_split(seed=1), train_gene_set_size=0.75, combo_seen2_train_frac=0.75",\n    "seeds": [42, 23, 89, 30, 12],  # training seeds (same split)\n    "additive_mode": "set",'))
code("""sys.path.insert(0, str(REPO / "scripts" / "papers" / "15_scGenePT"))
import rba15 as R
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FIG_DIR = RES_DIR / "figures"; FIG_DIR.mkdir(exist_ok=True)
os.environ.setdefault("OMP_NUM_THREADS", "4")
import warnings  # silence known noisy warnings only
warnings.filterwarnings("ignore", message=".*was written without encoding metadata.*")
warnings.filterwarnings("ignore", message=".*encountered in divide.*", category=RuntimeWarning)
warnings.filterwarnings("ignore", category=ResourceWarning)
warnings.filterwarnings("ignore", message=".*IProgress not found.*")""")

md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scGenePT: Is language all you need for modeling single-cell perturbations? | bioRxiv v1 p.1 |
| Authors / Year / Venue | Istrate, Li, Karaletsos (CZI) / 2024 / bioRxiv preprint（査読版は未確認） | 文献監査 §1 |
| DOI / Preprint | 10.1101/2024.10.23.619972（v1） | bioRxiv API |
| Official code (commit) | github.com/czi-ai/scGenePT @ 5847c57（MIT） | 文献監査 §1 |
| Literature audit | `docs/literature/candidates/C06_scGenePT.md` | |""")

md("""## 2. Original Claims（主要比較は Baseline Audit 実行前に指定）
| Claim ID | 主張（引用） | 根拠とした Figure/Table | 尺度 | サブグループ | 主要比較か（事前指定） |
|---|---|---|---|---|---|
| C1 | "textual representations of genes provide additive and complementary value to gene representations learned from experimental data alone"（Abstract）。scGenePT > scGPT | Table 3 / 5（= 16 / 17 の一部） | **Pearson ΔTop20**（主）、Table 3 は 4 指標 | single / seen 0/2 / seen 1/2 / seen 2/2、test 全体 | **yes**（Pearson ΔTop20 × seen 2/2 が加法モデル適用可能な唯一のサブグループ） |
| C2 | "the increase is more proeminent in the two-gene perturbation setting"; "biggest jump ... in the two-gene, seen 0/2 setting"（§5.1） | Table 5 | Pearson ΔTop20 | seen 0/2 | yes（ただし加法モデル適用不能） |
| C3 | "protein information helps the most for modeling perturbation effects of interactions of combinations of genes"（Abstract） | Table 5（NCBI+UniProt） | Pearson ΔTop20 | two-gene | yes（seen 2/2 のみ加法比較可能） |
| C4 | "we are able to match or beat models that have extra knowledge ... (such as GEARS)"（§9）。原著自身が seen 0/2・全体では GEARS が上回ると記載（§5.4） | Table 16 / 17 | Pearson ΔTop20 他 | 全 | 副（GEARS / random / non-ctrl-mean は原著コード非公開のため再実行せず、報告値のみ） |

- 提案手法 A: **scGenePT_GO-all**（Table 3/5 で最良）と **scGenePT_NCBI+UniProt**（C3、Table 16/17 掲載）を主対象とし、加法モデルとの比較はそれぞれについて行う。
- 原著比較手法: scGPT（著者再学習）。GEARS / random perturbation / non-ctrl-mean は報告値のみ（§6.4 報告値参照）。
- 主要比較: Pearson ΔTop20 × seen 2/2（Table 5/17）。Table 3/16 の 4 指標は適用可能条件で再集計した副次的比較。""")

md("""## 3. Literature Audit（Phase 2 で判明した点・訂正）
`docs/literature/candidates/C06_scGenePT.md` を参照。Phase 2 での追加・訂正:
- 公開 subgroup pickle は cell-gears 0.0.2 で再生成したものと**バイト単位で同一**（md5 66b49231…）。Table 2 の two-gene test 69 は 79 の誤記である可能性が高い（9+52+18=79。§7）。
- `train.py` L262 は最終 epoch の `model` を test 評価し、保存されるのは val MSE 最良の `best_model`。公開 checkpoint 名は `best_model_*` であり、公開モデルは best_model の経路（`evaluate-perturbation.py`）に対応する。どちらが論文値を生んだかは §8 で両方を評価して比較する。
- GEARS 0.0.2 の `PertData.load` は control 細胞の対応付け（`create_cell_graph_dataset`）をグローバル numpy RNG で行い `data_pyg/cell_graphs.pkl` にキャッシュする。原著のキャッシュ作成時の RNG 状態は不明（評価の真値平均には影響しないが、各 test 細胞に対応付けられる control 入力が変わる）。""")

md("## 4. Computational Environment")
code(env_src.replace('for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "torch", "torch_geometric"]',
                     'for m in ["numpy", "pandas", "scipy", "scanpy", "anndata", "torch", "torch_geometric", "gears", "scgpt", "flash_attn"]'))
code("""DEVIATIONS += [
 {"item": "flash-attn 1.0.4 build", "original": "flash_attn==1.0.4 (H100, CUDA 未記載)", "rba": "ソースビルド（conda-forge CUDA 12.1 nvcc, gcc 11, setuptools 69.5.1 をビルド用に追加）。sm_80 コードを L40S (sm_89) で実行", "impact": "数値演算の差は小さいと想定（未検証）"},
 {"item": "GPU", "original": "H100", "rba": "L40S 48GB", "impact": "batch size 等は原著どおり"},
 {"item": "published checkpoint evaluation", "original": "evaluate-perturbation.py (flash-attn 無効)", "rba": "同じ経路・同じ batch 64（cell-gears 0.0.2 の test loader は第 1 引数 batch_size を使う）。scGenePT 5 本は無修正で完了。scGPT は CUDA メモリ断片化で OOM → expandable_segments allocator で再実行（失敗時のみ batch 16）", "impact": "allocator 設定は数値に影響しない。batch 16 に落とした場合のみ逸脱（推論のみで予測は不変と想定）"},
 {"item": "control pairing cache", "original": "不明（cell_graphs.pkl 作成時の numpy RNG 状態）", "rba": "set_seed(42) 直後の load で作成（seed 42 の初回 train.py 実行と同じ状態）", "impact": "test 入力 control 細胞の対応付けが原著と異なりうる"},
]
pd.DataFrame(DEVIATIONS)""")

md("## 5. Data Acquisition")
code("""prov = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t")
prov[["item", "md5", "size_bytes", "local_path"]]""")
md("""- S3 バケット `czi-scgenept-public` は**匿名 HTTPS で取得可能**（認証なし）。取得物: scGPT whole-human 事前学習（3 ファイル）、言語埋め込み 6 種、Norman seed 42 fine-tuned 6 本（scGPT, NCBI+UniProt, GO-all, GO-C, GO-F, GO-P。NCBI は S3 に無い）、Norman h5ad.gz。
- 学習データは cell-gears 0.0.2 の `PertData.load('norman')` が使う Dataverse 6154020 版（共有 raw）。S3 ミラー `training_data/norman_pert_data_adata.h5ad.gz` とは md5 は異なるが、**X・obs_names・var_names・condition・uns のキーが一致**することを確認した（`X` の最大差 0.0）。""")

md("## 6. Data Preprocessing")
code("""with warnings.catch_warnings():
    warnings.simplefilter("ignore")   # anndata OldFormatWarning for the 2022 GEARS h5ad
    adata = R.load_adata()
X = adata.X
rs = np.asarray(np.expm1(X[:2000].toarray()).sum(1)).ravel()
PREPROC = {"expression_scale": "GEARS 処理版 'log-normalized'（原著 §4.1）。expm1 の行和は一定でない（下記）ため、log1p(CP10k) かどうかは未確認",
           "gene_filter": "GEARS 処理版 5,045 遺伝子（原著: top 5000 HVG）", "n_cells": adata.n_obs, "n_genes": adata.n_vars,
           "X_dtype": str(X.dtype), "X_max": float(X.max()), "expm1_rowsum_first2000_min_median_max": [float(rs.min()), float(np.median(rs)), float(rs.max())],
           "n_conditions_incl_ctrl": int(adata.obs.condition.nunique()), "n_ctrl_cells": int((adata.obs.condition == "ctrl").sum()),
           "source_of_definition": "cell-gears 0.0.2 pertdata.py load(); scGenePT train.py load_dataloader()"}
UNCONFIRMED.append({"item": "正規化の詳細", "detail": "GEARS 処理版 Norman の正規化（log1p(CP10k) 等）は未確認（gears_split_check §6 と同じ）"})
PREPROC""")
code("""# scGPT vocab との一致（train.py の match_genes_to_scgpt_vocab と同じ判定）
vocab = json.load(open("/data/rba/models/15_scGenePT/s3/models/pretrained/scgpt/vocab.json"))
genes = adata.var["gene_name"].tolist()
print("genes in scGPT vocab:", sum(g in vocab for g in genes), "/", len(genes), "(tutorial 出力: 4547/5045)")""")

md("""## 7. Original Data Split
`scripts/papers/15_scGenePT/prep_split.py`（環境 `rba-scgenept`, cell-gears 0.0.2）で、`train.py` と同じ手順（`set_seed(42)` → `PertData("data/").load("norman")` → `prepare_split("simulation", seed=1)`）で `/data/rba/processed/15_scGenePT/data/norman/` に生成した。""")
code("""split_meta = json.load(open(RES_DIR / "split" / "split_meta.json"))
SETS, TEST_SUB = R.load_split()
show = {k: split_meta[k] for k in ["cell_gears_version", "h5ad_md5", "n_cells", "n_genes", "set_counts", "test_subgroup_counts", "val_subgroup_counts", "split_files_md5", "shipped_pkl_md5"]}
print(json.dumps(show, indent=1))
pd.DataFrame(split_meta["comparison_with_shipped"]).T""")
code("""def split_summary_orig(sets):
    rows = []
    for k in ("train", "val", "test"):
        cs = [c for c in sets[k] if c != "ctrl"]
        sing = [c for c in cs if "ctrl" in c.split("+")]
        rows.append({"set": k, "n_condition_labels(excl. ctrl)": len(cs), "n_single_labels": len(sing),
                     "n_single_genes": len({g for c in sing for g in c.split("+") if g != "ctrl"}), "n_two_gene": len(cs) - len(sing),
                     "n_cells": split_meta["set_counts"][k]["n_cells"]})
    return pd.DataFrame(rows)
split_summary_orig(SETS)""")
md("""- 原著 Table 2（Norman）: train two-gene 36 / single 70、val 16 / 8、test **69** / 27。再生成: train 36 / 70 遺伝子、val 16 / 8 遺伝子、test **79** / 27 遺伝子（37 ラベル）。test 79 = 9+52+18 は公開 pickle・tutorial 出力と一致し、Table 2 の 69 は誤記の可能性が高い（未確認として記録）。
- 他論文との照合（ハッシュのみ。ファイルは共有していない）: `/data/rba/processed/04_scGPT/precheck_split/subgroup.pkl`、`09_scLong`・`16_SC-MAMBA2` の seed 1 subgroup pkl が同じ md5（66b49231…）。cell-gears 0.1.2 + GO フィルタの seed 1（8cda8419…）とは異なる。
- **validation の使われ方**（`models/scGenePT.py` `train_model` L838–880）: 各 epoch 後に val の MSE（ランダム 1,536 遺伝子、`do_sample=True`）を計算し、最小の epoch のモデルを `best_model` として保持（early stop patience 10, 20 epochs）。学習データには統合しない。ただし `train.py` L262 の test 評価は `best_model` ではなく最終 epoch の `model`。""")
code("""UNCONFIRMED.append({"item": "Table 2 の test two-gene 69", "detail": "再生成・公開 pickle・tutorial は 79（9/52/18）。69 は誤記の可能性（未確認）"})
# Applicability (original subgroup definition vs. actual observation in training scope)
test_conds = list(TEST_SUB.index)
APP_T = {}
for scope, tr in {"train": SETS["train"], "train+val": SETS["train"] + SETS["val"]}.items():
    t = ra.applicability_table(tr, test_conds, mode="set")
    t["subgroup"] = TEST_SUB.loc[test_conds].values
    t["condition_label"] = test_conds
    APP_T[scope] = t
    APPLIC.append(ra.applicability_summary(t, group=t["subgroup"]).reset_index().assign(info_scope=scope, figure_table="Table 5/17, 3/16", split_or_seed="split seed 1"))
app_df = pd.concat(APPLIC); app_df""")
code("""t = APP_T["train"]; s2 = t[t.subgroup == "combo_seen2"]
val_single_genes = sorted({g for c in SETS["val"] if "ctrl" in c.split("+") for g in c.split("+") if g != "ctrl"})
print("val single genes:", val_single_genes)
s2[["condition_label", "n_genes_unseen_in_train", "n_singles_missing_in_train", "additive_single_applicable", "additive_regression_estimable"]]""")
md("""- GEARS の定義では seen 2/2 の 18 条件はすべて「両遺伝子 seen」だが、train のみでは **4 条件**（ETS2 を含む 3 条件、UBASH3A を含む 1 条件）の構成遺伝子が train に一度も現れない（単独摂動は val 側）。原著の定義と実際の学習データでの観測状況は一致しない（`gears_split_check.md` §3.1 と同型）。
- seen 0/2・seen 1/2・single は train / train+val のいずれでも適用 0 件 → 加法モデルとの比較不能。""")

md("""## 8. Original Benchmark Reproduction
3 つの経路を区別する:
1. **公開 checkpoint の再評価**（seed 42 のみ, S3）: `evaluate-perturbation.py` と同じ経路（`load_trained_scgenept_model`, flash-attn 無効, `compute_test_metrics`）。
2. **再学習（公式 train.py）**: `scripts/papers/15_scGenePT/train_eval.py` は `train.py` の `__main__` を同順で再現し、train.py が行う**最終 epoch モデル**の test 評価に加え、保存された **best_model**（val MSE 最小）も同じ関数で評価する。
3. 原著の報告値（Table 3/5/16/17）。

指標: Pearson ΔTop20 = GEARS 0.0.2 `deeper_analysis` の `pearson_delta_de`（条件ごと, top-20 DE, dropout 含む）、Pearson Δall = `pearson_delta`、MSE_Top20 = `compute_metrics` の `mse_de`、MSE_all = `mse`。サブグループ値 = 条件ごとの値の単純平均（`utils/evaluation.py` L36–60）。test 全体（Table 3）の値 = 116 条件の単純平均（原著の全体値の集計方法は未確認。文献監査 §10）。""")
code(repro_src)
code("""MODEL_NAMES = {"scgpt": "scGPT", "scgenept_ncbi_gpt": "scGenePT_NCBI", "scgenept_ncbi+uniprot_gpt": "scGenePT_NCBI+UniProt",
               "scgenept_go_f_gpt_concat": "scGenePT_GO-F", "scgenept_go_c_gpt_concat": "scGenePT_GO-C",
               "scgenept_go_p_gpt_concat": "scGenePT_GO-P", "scgenept_go_all_gpt_concat": "scGenePT_GO-all"}
REPORTED_T5 = pd.DataFrame({  # Table 5 / 17 : Pearson ΔTop20 (mean, ±)
 "scGPT": [(0.509, .03), (0.579, .08), (0.727, .04), (0.844, .03)], "scGenePT_NCBI": [(0.517, .04), (0.649, .03), (0.717, .06), (0.857, .04)],
 "scGenePT_NCBI+UniProt": [(0.507, .03), (0.660, .03), (0.745, .03), (0.872, .03)], "scGenePT_GO-F": [(0.521, .05), (0.633, .07), (0.731, .01), (0.857, .03)],
 "scGenePT_GO-C": [(0.529, .03), (0.615, .1), (0.746, .02), (0.860, .03)], "scGenePT_GO-P": [(0.507, .03), (0.629, .05), (0.736, .02), (0.857, .01)],
 "scGenePT_GO-all": [(0.510, .04), (0.662, .04), (0.745, .00), (0.874, .03)], "GEARS": [(0.448, .01), (0.785, .00), (0.737, .01), (0.869, .00)],
 "random perturbation": [(0.397, .04), (0.771, .06), (0.630, .01), (0.619, .00)], "non-ctrl-mean": [(0.397, .00), (0.741, .00), (0.656, .00), (0.640, .00)],
}, index=R.SUBGROUP_ORDER).T
REPORTED_T3 = pd.DataFrame({  # Table 3 / 16: (PearsonΔTop20, PearsonΔall, MSE_Top20, MSE_all) with ±
 "scGPT": [(0.665, .01), (0.534, .02), (0.223, .01), (0.00421, np.nan)], "scGenePT_NCBI": [(0.685, .03), (0.548, .03), (0.223, .03), (0.00415, np.nan)],
 "scGenePT_NCBI+UniProt": [(0.696, .01), (0.557, .02), (0.205, .02), (0.00403, np.nan)], "scGenePT_GO-F": [(0.686, .01), (0.554, .02), (0.216, .02), (0.00405, np.nan)],
 "scGenePT_GO-C": [(0.687, .03), (0.550, .02), (0.219, .01), (0.00405, np.nan)], "scGenePT_GO-P": [(0.682, .02), (0.543, .02), (0.220, .02), (0.00412, np.nan)],
 "scGenePT_GO-all": [(0.698, .02), (0.554, .02), (0.209, .02), (0.00400, np.nan)], "GEARS": [(0.710, .00), (0.573, .00), (0.177, .00), (0.00510, np.nan)],
 "random perturbation": [(0.604, .03), (0.495, .00), (0.340, .00), (0.00488, np.nan)], "non-ctrl-mean": [(0.608, .00), (0.571, .00), (0.337, .00), (0.00466, np.nan)],
}, index=["pearson_delta_de", "pearson_delta", "mse_de", "mse"]).T
REPORTED_T5.map(lambda x: f"{x[0]:.3f} ± {x[1]}")""")
code("""RUNS = Path("/data/rba/runs/15_scGenePT")
def load_percond(path):
    df = pd.read_csv(path, sep="\\t").set_index("condition")
    df["subgroup"] = TEST_SUB.reindex(df.index).values
    return df
PUB = {}
for mt in MODEL_NAMES:
    p = RUNS / "published_seed42" / mt / "rba_published_percondition.tsv"
    if p.exists(): PUB[MODEL_NAMES[mt]] = load_percond(p)
FT = {}   # FT[(model, path)][seed] = per-condition table ; path in {lastepoch, bestmodel}
for mt in MODEL_NAMES:
    for s in CONFIG["seeds"]:
        for path in ("lastepoch", "bestmodel"):
            p = RUNS / "outputs" / "norman" / mt / f"seed_{s}" / f"rba_{path}_percondition.tsv"
            if p.exists(): FT.setdefault((MODEL_NAMES[mt], path), {})[s] = load_percond(p)
print("published checkpoints evaluated:", list(PUB))
print("fine-tune runs available:", {k: sorted(v) for k, v in FT.items()})""")
code("""# GPU timing (1-epoch runs, seed 42) and published-checkpoint evaluation cost
TIM = []
for p in sorted((RUNS / "timing").glob("norman/*/seed_42/rba_run_info.json")) + sorted((RUNS / "published_seed42").glob("*/rba_run_info.json")):
    j = json.loads(p.read_text()); j["file"] = str(p.relative_to(RUNS)); TIM.append(j)
TIM_DF = pd.DataFrame(TIM)
for p in sorted((RUNS / "timing").glob("norman/*/seed_42/run.log")):
    ep = [l.strip() for l in p.read_text().splitlines() if "end of epoch" in l]
    print(p.parent.parent.name, ep[:1])
TIM_DF[[c for c in ["file", "train_seconds", "eval_seconds_one_model", "total_seconds", "seconds", "peak_gpu_mem_gb", "peak_rss_gb", "flash_attn_used", "best_model_ckpt_bytes"] if c in TIM_DF]] if len(TIM_DF) else "timing runs not yet executed"
""")
code("""def summarize(pc):
    out = {f"T5/{sg}": pc.loc[pc.subgroup == sg, "pearson_delta_de"].mean() for sg in R.SUBGROUP_ORDER}
    out.update({f"T3/{m}": pc[m].mean() for m in R.METRICS})
    return pd.Series(out)
rows = []
for name, pc in PUB.items():
    rows.append(summarize(pc).rename((name, "published ckpt seed42", 1)))
for (name, path), d in FT.items():
    S = pd.DataFrame({s: summarize(pc) for s, pc in d.items()})
    rows.append(S.mean(1).rename((name, f"retrained {path} mean", S.shape[1])))
    rows.append(S.std(1, ddof=1).rename((name, f"retrained {path} sd", S.shape[1])))
SUMMARY = pd.DataFrame(rows)
if len(SUMMARY): SUMMARY.index = pd.MultiIndex.from_tuples(SUMMARY.index, names=["method", "source", "n_seeds"])
SUMMARY.round(4)""")
code("""def add_repro(source_label, impl, getter, nrep_repro):
    for method in REPORTED_T5.index:
        for sg in R.SUBGROUP_ORDER:
            v = getter(method, f"T5/{sg}")
            if v is None: continue
            REPRO.append({"figure_table": "Table 5/17", "metric": "Pearson ΔTop20", "subgroup": R.SUBGROUP_LABEL[sg], "split_or_seed": "split1; " + source_label,
                          "method": method, "reported": REPORTED_T5.loc[method, sg][0], "reported_sd": REPORTED_T5.loc[method, sg][1],
                          "reproduced": v[0], "reproduced_sd": v[1], "n_rep_reported": 5, "n_rep_reproduced": nrep_repro(method),
                          "implementation": impl, "note": "reported ± = '95% interval' (定義未確認)"})
        for m in R.METRICS:
            v = getter(method, f"T3/{m}")
            if v is None: continue
            REPRO.append({"figure_table": "Table 3/16", "metric": R.METRICS[m], "subgroup": "test all (116, simple mean)", "split_or_seed": "split1; " + source_label,
                          "method": method, "reported": REPORTED_T3.loc[method, m][0], "reported_sd": REPORTED_T3.loc[method, m][1],
                          "reproduced": v[0], "reproduced_sd": v[1], "n_rep_reported": 5, "n_rep_reproduced": nrep_repro(method),
                          "implementation": impl, "note": "全体値の原著集計方法は未確認"})
def g_pub(method, key):
    if method not in PUB: return None
    return (summarize(PUB[method])[key], np.nan)
add_repro("published seed-42 checkpoint", "official (published checkpoint re-evaluated)", g_pub, lambda m: 1)
for path in ("lastepoch", "bestmodel"):
    def g_ft(method, key, path=path):
        d = FT.get((method, path))
        if not d: return None
        v = pd.Series({s: summarize(pc)[key] for s, pc in d.items()})
        return (v.mean(), v.std(ddof=1) if len(v) > 1 else np.nan)
    add_repro(f"retrained ({path})", "official (train.py logic; RBA wrapper adds best_model eval)" if path == "bestmodel" else "official (train.py as is)",
              g_ft, lambda m, path=path: len(FT.get((m, path), {})))
REPRO_DF = repro_table(REPRO)
if REPRO_DF.empty: REPRO_DF = pd.DataFrame(columns=["figure_table", "metric", "subgroup", "split_or_seed", "method", "reported", "reproduced", "reproduced_sd", "n_rep_reproduced", "abs_diff", "rel_diff", "within_10pct"])
REPRO_DF[REPRO_DF.figure_table == "Table 5/17"][["method", "subgroup", "split_or_seed", "reported", "reproduced", "reproduced_sd", "n_rep_reproduced", "abs_diff", "rel_diff", "within_10pct"]].round(3)""")
code("""REPRO_DF[REPRO_DF.figure_table == "Table 3/16"][["method", "metric", "split_or_seed", "reported", "reproduced", "reproduced_sd", "n_rep_reproduced", "abs_diff", "rel_diff", "within_10pct"]].round(4)""")
code("""# Ranking check: does scGenePT > scGPT hold in the reproduced values? (per source, per subgroup, Pearson ΔTop20)
def ranks(source_filter):
    d = REPRO_DF[(REPRO_DF.figure_table == "Table 5/17") & REPRO_DF.split_or_seed.str.contains(source_filter, regex=False)]
    if d.empty: return pd.DataFrame()
    return d.pivot_table(index="method", columns="subgroup", values="reproduced")[["single", "seen 0/2", "seen 1/2", "seen 2/2"]]
for src in ["published seed-42", "retrained (lastepoch)", "retrained (bestmodel)"]:
    r = ranks(src)
    if len(r): print("==", src); print(r.round(3).to_string()); print()""")

md("""## 9. Additive-Single / 10. Additive-Regression
- 学習情報範囲: 主 = 原著 train（ctrl 7,353 細胞を含む 138 条件）、副 = train+val（val は原著で best model 選択に使用。学習データには統合されない）。
- 表現空間: GEARS 処理版 Norman の発現値（5,045 遺伝子）をそのまま使用。`mode="set"`（scGPT/scGenePT の入力は perturbation flag の集合で、guide 位置・順序を区別しない。`A+ctrl` と `ctrl+A` の細胞は同じ単独摂動として平均）。評価は原著の条件ラベルどおり。
- 出力: 条件ごとの平均予測を各 test 細胞に複製して GEARS 0.0.2 の `compute_metrics` / `deeper_analysis` に渡す（`rba15.gears_eval`。原著手法の予測も条件平均で評価されるので同値）。""")
code("""ADD = {}
for scope, tr in {"train": SETS["train"], "train+val": SETS["train"] + SETS["val"]}.items():
    tm = R.train_pseudobulk(adata, tr)
    ra.assert_disjoint(tm.index, [c for c in test_conds], allow_control=False)
    m_s = ra.fit_additive_single(tm)
    p_s, ok_s = ra.predict_additive_single(m_s, test_conds)
    m_r = ra.fit_additive_regression(tm, lambdas=CONFIG["regression_lambdas"], n_folds=CONFIG["regression_cv_folds"], seed=0)
    p_r, ok_r = ra.predict_additive_regression(m_r, test_conds)
    p_s.index = p_r.index = test_conds; ok_s.index = ok_r.index = test_conds
    ADD[scope] = {"single": (p_s, ok_s), "regression": (p_r, ok_r), "reg_model": m_r, "n_train_conditions": len(tm)}
    print(scope, "| train conditions (canonical):", len(tm), "| ctrl source:", m_s["ctrl_source"],
          "| regression lambda:", m_r["lambda"], m_r["lambda_selection"], "| rank/params:", m_r["rank"], "/", m_r["n_params"])
    print("   CV loss:", {k: round(v, 6) for k, v in m_r["cv_loss"].items()}, "skipped:", m_r["cv_skipped_not_estimable"])
    print("   applicable Single:", int(ok_s.sum()), "Regression:", int(ok_r.sum()))""")
code("""def eval_additive():
    out = {}
    for scope in ADD:
        for kind in ("single", "regression"):
            p, ok = ADD[scope][kind]
            app = [c for c in test_conds if ok.loc[c]]
            out[(scope, kind)] = R.gears_eval(adata, p.loc[app])
    return out
ADD_EVAL = cached("additive_eval", eval_additive, inputs={"split_md5": split_meta["split_files_md5"], "lambdas": CONFIG["regression_lambdas"], "v": 1})
for k, v in ADD_EVAL.items():
    v["subgroup"] = TEST_SUB.reindex(v.index).values
    print(k, len(v), v[list(R.METRICS)].mean().round(4).to_dict())""")
code("""# Save condition-level additive predictions (small: <= 18 x 5045) and per-condition metrics
for (scope, kind), v in ADD_EVAL.items():
    v.to_csv(RES_DIR / f"additive_{kind}_{scope.replace('+', '_')}_percondition.tsv", sep="\\t")""")

md("""## 11. Baseline Audit
seen 2/2 の適用可能条件（train: 14、train+val: 18）で、原著手法（再現値）と加法モデルを**同じ条件集合**で再集計する。全条件の値（原著報告値・再現値）は区別して併記する。
原著手法の値は、利用可能な最も原著に近い経路の値を使う: 再学習（5 seed 平均。最終 epoch / best_model の両方）と公開 checkpoint（seed 42）を区別して示す。""")
code("""def method_percond(source):
    \"\"\"dict method -> per-condition DataFrame (seed-mean for retrained).\"\"\"
    out = {}
    if source == "published":
        return dict(PUB)
    path = source.split(":")[1]
    for (name, pth), d in FT.items():
        if pth == path and len(d):
            out[name] = sum(pc[list(R.METRICS)] for pc in d.values()) / len(d)
            out[name]["subgroup"] = TEST_SUB.reindex(out[name].index).values
    return out
# Primary = retrained:lastepoch, because train.py L262 evaluates the LAST-epoch `model` (not best_model);
# this code path was identified in the literature audit before any result was seen. bestmodel and the published
# checkpoints are reported alongside it.
SOURCES = [s for s in ["retrained:lastepoch", "retrained:bestmodel", "published"] if len(method_percond(s))]
BA = []
for src in SOURCES:
    MP = method_percond(src)
    for scope in ADD:
        for kind in ("single", "regression"):
            D = ADD_EVAL[(scope, kind)]
            app = list(D.index)
            for m in R.METRICS:
                row = {"source": src, "info_scope": scope, "additive": kind, "metric": R.METRICS[m], "n_applicable": len(app), "subset": "seen 2/2 applicable"}
                for name, pc in MP.items():
                    row[name] = pc.loc[app, m].mean()
                row[f"Additive-{kind.capitalize()}"] = D[m].mean()
                BA.append(row)
BA_DF = pd.DataFrame(BA, columns=["source", "info_scope", "additive", "metric", "n_applicable", "subset"] if not BA else None)
print("sources with original-method predictions:", SOURCES)
BA_DF[(BA_DF.metric == "Pearson ΔTop20")].round(4)""")
code("""BA_DF[(BA_DF.metric != "Pearson ΔTop20") & (BA_DF.info_scope == "train")].round(4)""")
code("""# Rank (point estimate) on the applicable subset, original methods only vs. with additive model
def rank_table(src, scope, kind, metric_key):
    MP = method_percond(src); D = ADD_EVAL[(scope, kind)]; app = list(D.index)
    vals = {n: pc.loc[app, metric_key].mean() for n, pc in MP.items()}
    hb = R.HIGHER_BETTER[metric_key]
    orig = pd.Series(vals).rank(ascending=not hb).astype(int)
    vals[f"Additive-{kind.capitalize()}"] = D[metric_key].mean()
    allr = pd.Series(vals).rank(ascending=not hb).astype(int)
    return pd.DataFrame({"value": pd.Series(vals), "rank_original_only": orig, "rank_with_additive": allr}).sort_values("rank_with_additive")
for src in SOURCES:
    print("==", src, "| train scope | Additive-Single | Pearson ΔTop20"); print(rank_table(src, "train", "single", "pearson_delta_de").round(4).to_string())
    print("==", src, "| train scope | Additive-Regression | Pearson ΔTop20"); print(rank_table(src, "train", "regression", "pearson_delta_de").round(4).to_string()); print()""")
code("""# Seed-level variation of the original methods on the additive-applicable subsets (NOT test-condition sampling)
rows = []
for (name, path), d in FT.items():
    for scope in ADD:
        app = list(ADD_EVAL[(scope, "single")].index)
        v = pd.Series({s: pc.loc[app, "pearson_delta_de"].mean() for s, pc in d.items()})
        rows.append({"method": name, "eval_path": path, "info_scope": scope, "n_applicable": len(app),
                     "mean": v.mean(), "sd_over_seeds": v.std(ddof=1), "n_seeds": len(v)})
SEEDVAR = pd.DataFrame(rows).sort_values(["eval_path", "info_scope", "method"])
SEEDVAR.to_csv(RES_DIR / "seed_variation_applicable_subset.tsv", sep="\t", index=False)
SEEDVAR.round(4)
""")
code("""# Figure: original Table 5 layout + the two additive models (applicable only to seen 2/2).
# Palette = dataviz reference categorical slots 1-5 in their validated fixed order (validator script needs node,
# which is not installed here; the order is used unmodified). Hatch on the additive bars = secondary encoding.
PAL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
TXT, GRID = "#191919", "#d5d5d5"
src = SOURCES[0] if SOURCES else None
if src:
    plt.rcdefaults()   # scanpy/scgpt change rcParams on import
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 7.5,
                         "figure.dpi": 110, "savefig.facecolor": "white", "figure.facecolor": "white"})
    MP = method_percond(src)
    path = src.split(":")[-1]
    names = [n for n in ["scGPT", "scGenePT_NCBI+UniProt", "scGenePT_GO-all"] if n in MP]
    def seed_vals(name, conds):
        d = FT.get((name, path), {})
        return pd.Series({s: pc.loc[conds, "pearson_delta_de"].mean() for s, pc in d.items()})
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.6), gridspec_kw={"width_ratios": [1.45, 1]})
    # --- left: all test conditions, by subgroup (original layout of Table 5)
    ax = axes[0]; w = 0.8 / (len(names) + 2)
    for i, n in enumerate(names):
        y, e = [], []
        for sg in R.SUBGROUP_ORDER:
            cs = [c for c in MP[n].index if TEST_SUB.get(c) == sg]
            v = seed_vals(n, cs); y.append(v.mean()); e.append(v.std(ddof=1) if len(v) > 1 else np.nan)
        ax.bar(np.arange(4) + i * w, y, w * 0.9, color=PAL[i], label=f"{n} ({len(seed_vals(n, list(MP[n].index)))} seeds)")
        ax.errorbar(np.arange(4) + i * w, y, yerr=e, fmt="none", ecolor=TXT, elinewidth=1, capsize=2.5)
    for j, kind in enumerate(("single", "regression")):
        ax.bar(3 + (len(names) + j) * w, ADD_EVAL[("train", kind)]["pearson_delta_de"].mean(), w * 0.9,
               color=PAL[3 + j], hatch="///", edgecolor="white", linewidth=0.6,
               label=f"Additive-{kind.capitalize()} (train scope; seen 2/2 only, 14/18 cond.)")
    ax.set_xticks(np.arange(4) + 0.35); ax.set_xticklabels([R.SUBGROUP_LABEL[s] for s in R.SUBGROUP_ORDER])
    ax.set_ylabel("Pearson ΔTop20"); ax.set_ylim(0, 1.18)
    ax.set_title("All test conditions per subgroup (Table 5 layout)", fontsize=9, color=TXT)
    ax.legend(fontsize=6.2, loc="upper left", framealpha=0.9)
    # --- right: identical applicable subset, all methods recomputed on it
    ax = axes[1]
    labels = names + ["Additive-Single", "Additive-Regression"]
    for j, scope in enumerate(["train", "train+val"]):
        app = list(ADD_EVAL[(scope, "single")].index)
        y = [seed_vals(n, app).mean() for n in names] + [ADD_EVAL[(scope, k)]["pearson_delta_de"].mean() for k in ("single", "regression")]
        e = [seed_vals(n, app).std(ddof=1) for n in names] + [np.nan, np.nan]
        x = np.arange(len(labels)) + j * 0.4
        cols = [PAL[i] for i in range(len(names))] + [PAL[3], PAL[4]]
        ax.bar(x, y, 0.36, color=cols, alpha=1.0 if j == 0 else 0.55,
               hatch=["", "", "", "///", "///"], edgecolor="white", linewidth=0.6,
               label=f"{scope} scope (n={len(app)})")
        ax.errorbar(x, y, yerr=e, fmt="none", ecolor=TXT, elinewidth=1, capsize=2.5)
    ax.set_xticks(np.arange(len(labels)) + 0.2); ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=7)
    ax.set_ylim(0.5, 1.06); ax.set_ylabel("Pearson ΔTop20")
    ax.set_title("seen 2/2, same applicable subset", fontsize=9, color=TXT)
    ax.legend(fontsize=6.5, loc="upper center", ncol=2, framealpha=0.95)
    for ax in axes:
        ax.yaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    fig.suptitle("scGenePT, Norman GEARS split seed 1: Pearson ΔTop20 with additive baselines", fontsize=9.5, y=1.015, color=TXT)
    fig.text(0.5, -0.1, f"Original methods: RBA retraining of the official code, 5 training seeds, {path} evaluation. "
             "Error bars = SD over seeds (training randomness only, not test-condition sampling). "
             "Additive models are deterministic and apply only to seen 2/2.", ha="center", fontsize=6.5, color="#666666", wrap=True)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "table5_with_additive.png", dpi=150, bbox_inches="tight")
    fig.savefig(FIG_DIR / "table5_with_additive.svg", bbox_inches="tight")
    plt.show()
""")
md("## 12. Metric Audit（副解析）\nPhase 4 の範囲のため本 Notebook では実施しない（参照モデル No-Change / Train Mean は未実行）。原著自身が non-ctrl-mean（≒Train Mean）を報告しており、seen 0/2 で scGenePT を上回る（Table 17: 0.741 vs ≤0.662）ことを記録のみする。")
md("## 13. Ablation Audit\n原著に非加法性専用の構成要素は無い。主要アブレーションは言語埋め込みの有無（scGPT vs scGenePT）と genePT_X（Table 12–15）、scGPT(−counts/−tokens)（Table 19）。追加実行はしない（Phase 4・承認後）。")

md("""## 14. Claim Audit（暫定）
**不確かさの階層と CI の方法（判定前に記述）**: split は 1 つ（seed 1）、学習 seed 5 回は同一 split 上の反復。experiment_plan §7.2-3 に従い、
原著手法の条件ごとの値を **seed 平均**したうえで、適用可能条件（seen 2/2: train 14 / train+val 18）を単位とする**対応のある bootstrap（10,000 回, percentile 95% CI）**で Δ = M(A) − M(D) の CI を求める。
感度解析として遺伝子クラスター bootstrap を併記する。seed 間変動（学習乱数）は別に記録する（test 条件の標本変動ではない）。MSE は符号を反転して「大きいほど良い」に揃える。
B* = 原著比較手法のうち再現値で最良のもの（再現したのは scGPT のみ。GEARS / random / non-ctrl-mean は原著報告値で参考比較のみ）。
主要比較 = Pearson ΔTop20 × seen 2/2（train 範囲）。その他は副次的比較（多重性未調整）。""")
code("""def verdict(lo, hi, mD, mB):
    if lo > 0:
        if not np.isfinite(mB): return "原著手法が有意に優位（B* 未取得のため維持/縮小は未判定）"
        return "優位性維持" if mD <= mB else "優位性縮小"
    if hi < 0: return "逆転"
    return "明確な差なし"
CL = []
for src in SOURCES:
    MP = method_percond(src)
    for A in ["scGenePT_GO-all", "scGenePT_NCBI+UniProt"]:
        if A not in MP: continue
        for scope in ADD:
            for kind in ("single", "regression"):
                D = ADD_EVAL[(scope, kind)]; app = list(D.index)
                for m in R.METRICS:
                    sgn = 1 if R.HIGHER_BETTER[m] else -1
                    a, d = sgn * MP[A].loc[app, m], sgn * D[m]
                    b = sgn * MP["scGPT"].loc[app, m] if "scGPT" in MP else pd.Series(np.nan, index=app)  # B* missing -> NaN
                    delta, lo, hi, n = R.paired_bootstrap(a, d)
                    _, glo, ghi, _ = R.gene_cluster_bootstrap(a, d)
                    CL.append({"source": src, "claim_id": "C1/C3", "original_method": A, "metric": R.METRICS[m], "subgroup": "seen 2/2 (applicable)",
                               "info_scope": scope, "additive_model": f"Additive-{kind.capitalize()}", "n_applicable": n, "n_total": 18,
                               "M_A": a.mean(), "M_D": d.mean(), "M_Bstar(scGPT)": b.mean(), "delta": delta, "ci_low": lo, "ci_high": hi,
                               "ci_method": "paired bootstrap over conditions (seed-mean), 10k", "gene_cluster_ci": f"[{glo:.4f}, {ghi:.4f}]",
                               "sig_direction": "original_better" if lo > 0 else ("additive_better" if hi < 0 else "no_clear_difference"),
                               "rank_reversal_point_estimate": bool(d.mean() > a.mean()), "equivalence_margin": "未設定 (v0.3)", "tost_result": "NA",
                               "verdict": verdict(lo, hi, d.mean(), b.mean()), "primary": (m == "pearson_delta_de" and scope == "train")})
CLAIMS_DF = pd.DataFrame(CL, columns=None if CL else ["source", "original_method", "additive_model", "n_applicable", "M_A", "M_D", "M_Bstar(scGPT)", "delta", "ci_low", "ci_high", "gene_cluster_ci", "verdict", "primary", "metric", "info_scope"])
CLAIMS_DF[CLAIMS_DF.primary.astype(bool)][["source", "original_method", "additive_model", "n_applicable", "M_A", "M_D", "M_Bstar(scGPT)", "delta", "ci_low", "ci_high", "gene_cluster_ci", "verdict"]].round(4)""")
code("""CLAIMS_DF[~CLAIMS_DF.primary.astype(bool) & (CLAIMS_DF.source == (SOURCES[0] if SOURCES else ""))][["original_method", "metric", "info_scope", "additive_model", "n_applicable", "M_A", "M_D", "delta", "ci_low", "ci_high", "verdict"]].round(4)""")
code("""# Claims whose subgroup has no applicable condition (recorded, not dropped)
for cid, sg in [("C1", "single"), ("C1", "seen 0/2"), ("C1", "seen 1/2"), ("C2", "seen 0/2"), ("C3", "seen 0/2 / seen 1/2")]:
    CL.append({"claim_id": cid, "subgroup": sg, "metric": "Pearson ΔTop20", "additive_model": "both", "n_applicable": 0,
               "verdict": "判定不能（加法比較不能）", "source": "-"})
CL.append({"claim_id": "C1 (Table 3 全体)", "subgroup": "test all 116", "metric": "4 metrics", "additive_model": "both", "n_applicable": "14 (train) / 18 (train+val)",
           "verdict": "全体値では比較不能。適用可能条件で再集計した結果は上表（副次的）", "source": "-"})
CL.append({"claim_id": "C4", "subgroup": "all", "metric": "Pearson ΔTop20 etc.", "additive_model": "both", "n_applicable": "-",
           "verdict": "GEARS 等は再実行していないため、加法モデルとは報告値参照で並べるのみ（§6.4）", "source": "-"})
CLAIMS = CL
pd.DataFrame(CL).tail(7)[["claim_id", "subgroup", "metric", "additive_model", "n_applicable", "verdict"]]""")
code("""# Reported-value reference comparison (§6.4): additive (seen 2/2 applicable subset) next to the paper's seen 2/2 values (18 conditions, different subset!)
ref = pd.DataFrame({"reported seen 2/2 (18 cond., Table 17)": REPORTED_T5["combo_seen2"].map(lambda x: x[0])})
for scope in ADD:
    for kind in ("single", "regression"):
        ref.loc[f"Additive-{kind.capitalize()} [{scope}, n={len(ADD_EVAL[(scope, kind)])}]", "RBA value on applicable subset"] = ADD_EVAL[(scope, kind)]["pearson_delta_de"].mean()
ref.round(3)""")

md("## 15. Limitations")
code("""UNCONFIRMED += [
 {"item": "論文値を生んだ評価経路", "detail": "train.py（最終 epoch）か evaluate-perturbation.py（best model）か。§8 で両方を評価し報告値との近さを比較（判断は報告書）"},
 {"item": "Table 3/16 全体値の集計方法", "detail": "116 条件の単純平均と仮定。原著のサブグループ値との整合性は scGPT 以外で取れない（文献監査 §10）"},
 {"item": "表中 ± の定義", "detail": "95% interval（半幅か SD か不明）"},
 {"item": "GEARS / random / non-ctrl-mean", "detail": "コード・設定非公開。再実行していない（報告値のみ）"},
 {"item": "公開 scGPT checkpoint", "detail": "seed42 公開重みは報告値を大きく下回り（seen2 0.597 vs 0.844）、RBA の 1 epoch 学習 scGPT とほぼ同値。学習初期の重みの疑い（原因未確認）。RBA 再学習 scGPT は報告値に近い"},
 {"item": "control 対応付けの RNG", "detail": "cell_graphs.pkl 作成時の RNG 状態が原著と異なりうる"},
]
lim = ["加法モデルの適用は seen 2/2 の 14/18（train）・18/18（train+val）に限られ、test 全体 116 条件の 12–16%。single / seen 0/2 / seen 1/2 の主張は加法モデルで検証できない。",
       "split が 1 つ（seed 1）のため、test 条件の標本変動は条件単位の bootstrap でしか評価できず、14–18 条件と少ない。",
       "seen 2/2 の 4 条件は、GEARS の定義では seen だが train に構成遺伝子が一度も出現しない（val 側）。",
       "公開 checkpoint は seed 42 のみ。5 seed の再学習は 3 モデル（scGPT, GO-all, NCBI+UniProt）に限定（他の 4 変種は未実行）。"]
print("\\n".join("- " + l for l in lim)); pd.DataFrame(UNCONFIRMED)""")

md("## 16. Summary（保存）")
code(save_src + """
SUMMARY.to_csv(RES_DIR / "summary_by_source.tsv", sep="\\t")
BA_DF.to_csv(RES_DIR / "baseline_audit_seen2.tsv", sep="\\t", index=False)
CLAIMS_DF.to_csv(RES_DIR / "claims_detailed.tsv", sep="\\t", index=False)""")

nb = nbf.v4.new_notebook()
nb.cells = C
nb.metadata = {"kernelspec": {"display_name": "rba-scgenept", "language": "python", "name": "rba-scgenept"}}
nbf.write(nb, f"{REPO}/notebooks/15_scGenePT.ipynb")
print("written", len(C), "cells")
