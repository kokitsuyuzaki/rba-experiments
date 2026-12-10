"""Build notebooks/10_PertAdapt.ipynb from templates/RBA.ipynb structure, filling paper-specific cells that load the
saved results (heavy steps were run as scripts; see cell comments). Execute with: jupyter nbconvert --execute (kernel rba-additive)."""
import json, copy
T = json.load(open('/home/ubuntu/rba-experiments/templates/RBA.ipynb'))
def md(s): return {'cell_type': 'markdown', 'metadata': {}, 'source': s}
def code(s): return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s}
C = []
C.append(md("""# RBA Notebook — `10 PertAdapt`

PertAdapt (Bai, Song, Xing; Bioinformatics 42 Suppl_1 btag307, 2026; bioRxiv 10.1101/2025.11.21.689655)。対象: **Table 1（Norman, top-20 DE の MSE / Pearson, Overall・seen 0/2・1/2・2/2）**。
報告書: `docs/audits/10_PertAdapt.md`。重い処理（GPU 学習、cell graph 作成、加法モデル評価）はスクリプトで実行し、本 Notebook はその保存結果を読み込んで表示・集計する（各セルに実行スクリプトを記載）。
kernel: `rba-additive`（表示・集計のみ）。学習・評価環境は `rba-pertadapt`。"""))
C.append(md("## 0. Setup"))
C.append(code("""import json, os, sys, pickle
from pathlib import Path
import numpy as np, pandas as pd
REPO = Path('/home/ubuntu/rba-experiments'); RES = REPO/'results/10_PertAdapt'
sys.path.insert(0, str(REPO/'scripts')); import rba_additive as ra
assert os.path.ismount('/data')
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 30)
CONFIG = {'dataset': 'Norman (scFoundation-preprocessed, PertAdapt OneDrive gse133344_k562gi_oe_pert227_84986_19264_withtotalcount)',
          'split': 'GEARS simulation split (PertAdapt gears/data_utils.py), train_gene_set_size=0.75, combo_seen2_train_frac=0.75',
          'seeds_model': [1], 'seeds_additive': [1, 2, 3, 4, 5],
          'info_scope_primary': 'train', 'info_scope_sensitivity': 'train+val',
          'regression_lambdas': [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], 'regression_cv_folds': 5, 'mode': 'set'}
CONFIG"""))
C.append(md("""## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | PertAdapt: Unlocking Single-Cell Foundation Models for Genetic Perturbation Prediction via Condition-Sensitive Adaptation | bioRxiv v1 |
| Authors / Year / Venue | Ding Bai, Le Song, Eric P. Xing / 2026 / Bioinformatics 42(Suppl_1) btag307 | |
| DOI / Preprint | 10.1093/bioinformatics/btag307 / 10.1101/2025.11.21.689655 | |
| Official code (commit) | github.com/BaiDing1234/PertAdapt @ 63882d6 | |
| Literature audit | `docs/literature/10_PertAdapt.md` | |"""))
C.append(md("""## 2. Original Claims（判定前に記入・主要比較を事前指定）
| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較 |
|---|---|---|---|---|---|
| C1 | "Across all evaluation scenarios, PertAdapt consistently outperforms prior baseline models, regardless of the chosen backbone." (§3.1) | Table 1 | MSE, Pearson (top-20 DE) | Overall, seen0, seen1, seen2 | yes |
| C2 | "The largest gain ... seen 2/2 scenario, where PertAdapt with the scFoundation backbone reduces MSE by 42.6% and increases the Pearson correlation by 2.9%." (§3.1) | Table 1 | MSE, Pearson | seen2 | yes |
| C3 | "PertAdapt substantially surpasses the linear baseline" (§3.2; single-gene 文脈) | Table 2 | — | — | no（多重摂動対象外） |

主要比較: Table 1 × {MSE, Pearson} × {Overall, seen2}（加法モデルが適用可能な部分集合で）。seen0/seen1 は加法モデル適用 0 件（判定不能）。それ以外は副次的比較（多重性未調整）。
本監査で再現・比較するのは scFoundation+PertAdapt（`scFoundation/PertAdapter`）。AIDO.Cell+PertAdapt は未実行。"""))
C.append(md("## 3. Literature Audit（Phase 2 で判明した点）\n報告書 §2–§5 参照。主な点: lr はスクリプト 0.01（論文 1e-3）を使用、StepLR(γ=0.5)、loss×5、L_all は非ゼロ遺伝子のみ、モデル選択は val top-20 DE MSE、配布スクリプトは seed 1 のみ、ベースラインのコードは非公開。"))
C.append(md("## 4. Computational Environment"))
C.append(code("""print(open(REPO/'envs/10_PertAdapt.yml').read())
st = json.load(open(RES/'status.json')); st['environment'], st['gpu_estimate']"""))
C.append(md("## 5. Data Acquisition"))
C.append(code("pd.read_csv(RES/'provenance.tsv', sep='\\t')"))
C.append(md("## 6. Data Preprocessing\n著者の前処理済み h5ad（normalize_total + log1p、19,264 遺伝子、`preprocess/preprocess.py`）をそのまま使用。GO フィルタ（`pertdata.py` load）で IER5L を含む 2 条件が除外され 225 条件・84,143 細胞。"))
C.append(code("""import anndata as ad
a = ad.read_h5ad('/data/rba/raw/pertadapt_onedrive/norman/perturb_processed.h5ad', backed='r')
c = a.obs.condition.astype(str)
{'shape': a.shape, 'n_conditions': c.nunique(), 'n_ctrl_cells': int((c=='ctrl').sum()),
 'n_single_conditions': int(c[c.str.contains('ctrl') & (c!='ctrl')].nunique()), 'n_combo_conditions': int(c[~c.str.contains('ctrl')].nunique()),
 'X_dtype': str(a.X.dtype)}"""))
C.append(md("## 7. Original Data Split\n公式 `DataSplitter`（seed 1–5）。seed 1 は公式学習ジョブ内でも生成され、事前生成と一致を確認（報告書 §4）。"))
C.append(code("""rows=[]
for s in range(1,6):
    d = pickle.load(open(f'/data/rba/processed/10_PertAdapt/split_precheck/seed{s}.pkl','rb'))
    rows.append({'seed': s, **{f'n_{k}': len(v) for k,v in d['set2conditions'].items()}, **{f'test_{k}': len(v) for k,v in d['subgroup']['test_subgroup'].items()},
                 **{f'val_{k}': len(v) for k,v in d['subgroup']['val_subgroup'].items()}})
pd.DataFrame(rows)"""))
C.append(md("## 8. Original Benchmark Reproduction（seed 1, scFoundation+PertAdapt, 公式コード + 最小修正）"))
C.append(code("""t1 = pd.read_csv(RES/'table1_seed1.tsv', sep='\\t') if (RES/'table1_seed1.tsv').exists() else None
t1"""))
C.append(md("## 9–10. Additive-Single / Additive-Regression\n`scripts/papers/10_PertAdapt/eval_additive.py`（公式 `compute_metrics` に差し込み、PertAdapt と同じ対照細胞の平均 + 予測シフト）。λ は train 内部 CV。"))
C.append(code("""for f in ['regression_fit_train.json','regression_fit_train_val.json']:
    p = RES/'seed1'/f
    if p.exists(): print(f, json.load(open(p)))
pd.read_csv(RES/'applicability_summary_seeds1-5.tsv', sep='\\t')"""))
C.append(md("## 11. Baseline Audit（適用可能部分集合で全手法を再集計）"))
C.append(code("""sub = pd.read_csv(RES/'subset_comparison_seed1.tsv', sep='\\t') if (RES/'subset_comparison_seed1.tsv').exists() else None
sub"""))
C.append(code("""bt = pd.read_csv(RES/'bootstrap_seed1.tsv', sep='\\t') if (RES/'bootstrap_seed1.tsv').exists() else None
bt"""))
C.append(md("### 11b. 副解析: 5 seed での加法モデル（pseudobulk 直接評価）と報告値の参照比較（報告値参照比較, §6.4）"))
C.append(code("""d = pd.read_csv(RES/'per_condition_metrics_direct_seeds1-5.tsv', sep='\\t')
g = d.groupby(['method','scope','subgroup','seed'])[['mse_de','pearson_de']].mean().groupby(['method','scope','subgroup']).agg(['mean','std'])
g.round(4)"""))
C.append(code("pd.read_csv(RES/'reported_table1.tsv', sep='\\t')"))
C.append(md("## 12. Metric Audit（副解析）\nPhase 4 で実施。観察のみ: 細胞数の少ない条件では top-20 DE に『条件内で全細胞 0・対照で低発現』の遺伝子が並び、真値が定数のため Pearson が NaN→0 となる（全手法共通）。"))
C.append(md("## 13. Ablation Audit\n原著 Table 3（FM / PA / AM / L_adapt）。非加法成分を除いた比較は無い。追加実行なし。"))
C.append(md("## 14. Claim Audit（暫定）\n不確かさ: 原著は 5 split 平均だが本再現は PertAdapt 1 split（seed 1）・1 学習 seed のため、§7.2(3) に従い split 内で test 条件単位の対応付き bootstrap（10,000 回）と遺伝子クラスター bootstrap（感度）。split 間変動は含まない。判定は報告書 §7。"))
C.append(code("""ca = RES/'claim_audit.tsv'
pd.read_csv(ca, sep='\\t') if ca.exists() else None"""))
C.append(md("## 15. Limitations\n報告書 §5（逸脱）・§8（未確認事項）参照。"))
C.append(md("## 16. Summary"))
C.append(code("json.load(open(RES/'status.json'))"))
T['cells'] = C
T['metadata']['kernelspec'] = {'name': 'rba-additive', 'display_name': 'rba-additive', 'language': 'python'}
json.dump(T, open('/home/ubuntu/rba-experiments/notebooks/10_PertAdapt.ipynb', 'w'), indent=1, ensure_ascii=False)
