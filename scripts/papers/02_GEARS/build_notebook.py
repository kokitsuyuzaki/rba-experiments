"""Build notebooks/02_GEARS.ipynb from templates/RBA.ipynb structure (run with rba-jupyter python), then execute it
with the rba-gears kernel:  jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=rba-gears
Heavy steps (GEARS training on GPU, additive fitting) are NOT re-run here; their cached outputs are loaded."""
import nbformat as nbf

REPO = "/home/ubuntu/rba-experiments"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md("""# RBA Notebook — `02 GEARS`

**Retrospective Benchmark Audit** — `templates/RBA.ipynb` の構造に従う。データ・前処理・分割・評価尺度・集計は GEARS 原著（Roohani et al. 2023 Nat Biotechnol）の条件に従う（`docs/experiment_plan.md` v0.3）。
kernel: `rba-gears`。重い処理（GPU 学習・加法モデル当てはめ）は `scripts/papers/02_GEARS/` のスクリプトで実行済みで、ここでは保存済みの結果を読み込む:

| 処理 | スクリプト | 出力 |
|---|---|---|
| データ読込・分割・GO グラフ（CPU） | `prep_data.py` | `results/02_GEARS/prep_summary.json`, `/data/rba/processed/02_GEARS/data/` |
| GEARS / No-Perturb 学習・評価（GPU, gpu_run.sh） | `run_gears.py`, `run_all.sh` | `/data/rba/runs/02_GEARS/{gears,no_perturb}_seed{1..5}/` |
| Additive-Single / Additive-Regression（CPU） | `additive.py` | `results/02_GEARS/additive/` |
| 評価尺度（GEARS 0.1.1 inference.py の平均ベース再実装） | `gears_eval.py` | — |
| 集計・不確かさ・図 | `analyze.py` | `results/02_GEARS/*.tsv`, `results/02_GEARS/figures/` |
"""))
C.append(md("## 0. Setup"))
C.append(code(f"""import json, sys, os, platform
from pathlib import Path
import numpy as np, pandas as pd
REPO = Path("{REPO}")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "scripts/papers/02_GEARS"))
import rba_additive as ra, gears_eval as ge, analyze as an
RES = REPO / "results/02_GEARS"; RUNS = Path("/data/rba/runs/02_GEARS")
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
os.environ.setdefault("OMP_NUM_THREADS", "4")"""))
C.append(md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Predicting transcriptional outcomes of novel multigene perturbations with GEARS | Nat Biotechnol 42:927–935 (2024; online 2023-08-17) |
| DOI | 10.1038/s41587-023-01905-6 | |
| Official code | snap-stanford/GEARS（cell-gears 0.1.1 = git 5866c6b を使用）; 図再現 yhr91/GEARS_misc @ f882118 | Code availability |
| Literature audit | `docs/literature/02_GEARS.md` | |"""))
C.append(md("""## 2. Original Claims（主要比較は結果を見る前に `results/02_GEARS/primary_comparisons.json` に記入, 2026-12-10T13:02Z）
| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較 |
|---|---|---|---|---|---|
| C1 | "GEARS improves performance by more than 30% across all cases (Fig. 2f), with the highest improvement of 53% observed when both perturbed genes in the combination are unseen." | Fig. 2f | normalized MSE top-20 DE (`mse_top20_de_non_dropout` ÷ No-Perturb) | 0/1/2 unseen of 2 (= code combo_seen2/1/0) | **yes（0/2 unseen = combo_seen2、加法適用可能集合、train 範囲）** |
| C2 | Supplementary Table 6: GEARS MSE 0.216 vs CPA 0.354 vs No Perturb 0.551 | SI Table 6 | MSE, Pearson DE | Norman 全テスト | no（副次） |
| C3 | Fig. 2c/2d: Pearson delta / 逆方向率で CPA より良い | Fig. 2c,d | pearson_delta, frac_opposite_direction | 1+2 遺伝子 | no（副次） |

加法比較は combo_seen1 / combo_seen0 では適用可能条件 0 件（Phase 1）→ 判定不能（加法比較不能）。"""))
C.append(md("""## 3. Literature Audit（Phase 2 で判明した点）
- Fig. 2f の数値は GEARS_misc/paper/Fig2f.ipynb で非公開 wandb プロジェクト `kexinhuang/pert_gnn_simulation_norman2019` の run `gears2_seed1..5`, `No_Perturb_1..5`, `CPA_1..5`, `Linear_grnboost_top50_linear_1..5` から作図。ノートブック出力に印字された相対改善 0.324 / 0.472 / 0.538 は論文の −32.4 / −47.2 / −53.8 % と一致。
- それらの run を生成したコード版は特定できない（wandb 非公開、匿名アクセス不可でログインしない）。候補: (a) GEARS_misc の同梱 `gears/`（GEARS git 0a7d43b, 2023-01-22 と実質同一。/dfs パスがハードコードされ単体では動かない）、(b) `paper/fig2_train.py`（2023-11-30, "Tested with GEARS v 0.1.1"）、(c) `reproduce_preprint_results.ipynb`（pip v0.0.4）。**本監査は著者が Fig. 2 用学習スクリプトとして公開した (b) を cell-gears 0.1.1 で実行**。
- 分割: 0.1.1 + `default_pert_graph=False` の分割は Phase 1（0.1.2, 既定 GO グラフ）と pkl がバイト一致（GO フィルタで除かれる 7 条件も同一）。"""))
C.append(md("## 4. Computational Environment"))
C.append(code("""import importlib.metadata as im, torch, torch_geometric, scanpy, sklearn
print({"python": platform.python_version(), "cell-gears": im.version("cell-gears"), "torch": torch.__version__, "cuda": torch.version.cuda,
       "torch_geometric": torch_geometric.__version__, "scanpy": scanpy.__version__, "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__})
infos = {p.name: json.load(open(p / "run_info.json")) for p in sorted(RUNS.glob("*_seed*")) if (p / "run_info.json").exists()}
pd.DataFrame({k: {kk: v[kk] for kk in ["epochs", "data_seconds", "train_seconds", "train_seconds_per_epoch", "peak_vram_gb", "peak_rss_gb"]} for k, v in infos.items()}).T"""))
C.append(md("""逸脱: wandb 記録なし（`weight_bias_track=False`）、`torch.manual_seed(seed)` を追加（原著は torch 乱数を固定しない）、device `cuda`、GO グラフ作成の Pool を 25→4（出力同一）、torch/PyG 版は原著未記載（requirements 無固定）のため L40S 対応版を選択、scikit-learn は pip 依存解決で 1.7.2。"""))
C.append(md("## 5–6. Data / Preprocessing"))
C.append(code("""prep = json.load(open(RES / "prep_summary.json")); print(pd.read_csv(RES / "provenance.tsv", sep="\\t")[["item", "md5_or_sha256", "local_path"]].to_string())
{k: prep[k] for k in ["gears_version", "n_cells_raw", "n_cells_after_go_filter", "n_genes", "conditions_after_filter", "conditions_removed_by_go_filter", "h5ad_md5", "go_graph_edges"]}"""))
C.append(md("発現スケール: GEARS 処理済み h5ad の値（log 正規化、最大 8.90）をそのまま使う（前処理は原著提供データで、本監査では再処理しない）。"))
C.append(md("## 7. Original Data Split"))
C.append(code("""pd.DataFrame({s: {**v["set_sizes_conditions"], **v["test_subgroup_sizes"]} for s, v in prep["splits"].items()}).T"""))
C.append(md("""validation の使われ方: `GEARS.train()`（cell-gears 0.1.1 gears.py）で各 epoch 後に val の `mse_de` を計算し、最小の epoch のモデルを `best_model` としてテストに用いる（モデル選択のみ。学習データには入らない）。"""))
C.append(md("## 8. Original Benchmark Reproduction"))
C.append(code("""val = an.validate_eval_helper()   # gears_eval (means-based) vs GEARS inference.py output
val.groupby("metric").max_abs_diff.max()"""))
C.append(code("""r = an.main()
r["fig2f"]"""))
C.append(code("""r["si_table6"]"""))
C.append(md("## 9–10. Additive-Single / Additive-Regression"))
C.append(code("""lam = json.load(open(RES / "additive/lambda.json"))
pd.DataFrame(lam).T[["lambda", "selection", "rank", "n_params", "n_train_conditions_canonical"]]"""))
C.append(md("## 11. Baseline Audit"))
C.append(code("""app = pd.read_csv(RES / "applicability.tsv", sep="\\t"); app.pivot_table(index=["info_scope", "seed"], columns="subgroup", values=["n_test", "n_single_applicable", "n_regression_estimable"])"""))
C.append(code("""sv = pd.read_csv(RES / "baseline_audit_subset_values.tsv", sep="\\t")
sv.pivot_table(index=["scope", "additive_model", "metric"], columns="method", values="value", aggfunc="mean").round(4)"""))
C.append(code("""from IPython.display import Image, display
f = RES / "figures/fig2f_reproduction_with_additive.png"
display(Image(str(f))) if f.exists() else print("GEARS 本番未完了: 図は未作成")
pd.read_csv(RES / "reported_reference_additive.tsv", sep="\\t")"""))
C.append(md("## 12–13. Metric / Ablation Audit\nPhase 4 で実施（本 Notebook では行わない）。"))
C.append(md("## 14. Claim Audit（暫定）"))
C.append(code("""f = RES / "claim_audit_provisional.tsv"
pd.read_csv(f, sep="\\t").round(4) if f.exists() and "claims" in r else "GEARS 本番未完了: 暫定 Claim Audit 未実施"
"""))
C.append(md("""判定の B* は再現値のある原著比較手法 = No-Perturb。CPA・GRN は統括エージェント決定（2026-12-10）により再実行せず報告値のみ（GRN は非公開部分の再実装が必要、CPA は GPU 時間に余裕があれば後日再検討）。同等性は主張しない（v0.3）。Fig. 2f を生成したコード版（非公開 wandb run）は未確認で、本 Notebook の GEARS 値は「fig2_train.py + cell-gears 0.1.1」による再現値。"""))
C.append(md("## 15. Limitations\n`docs/audits/02_GEARS.md` §8 を参照（コード版の不確定性、CPA/GRN 未再実行、5 split の t 区間は split 間でテスト条件を共有）。"))
nb = nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"display_name": "rba-gears", "language": "python", "name": "rba-gears"}})
nbf.write(nb, f"{REPO}/notebooks/02_GEARS.ipynb")
print("written")
