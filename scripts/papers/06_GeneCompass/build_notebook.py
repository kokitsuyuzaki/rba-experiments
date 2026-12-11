"""Build notebooks/06_GeneCompass.ipynb from templates/RBA.ipynb (fills the template sections). Execute separately:
  /data/conda/envs/rba-jupyter/bin/jupyter nbconvert --to notebook --execute --inplace \
      --ExecutePreprocessor.kernel_name=rba-genecompass --ExecutePreprocessor.timeout=7200 notebooks/06_GeneCompass.ipynb
"""
import json, copy
REPO = '/home/ubuntu/rba-experiments'
tpl = json.load(open(f'{REPO}/templates/RBA.ipynb'))


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n')}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n')}


C = tpl['cells']
cells = []
cells.append(md("""
# RBA Notebook — `06 GeneCompass`

**Retrospective Benchmark Audit**（`templates/RBA.ipynb` 準拠）。kernel: `rba-genecompass`。
重い処理（データ再構成・分割・GEARS 学習・加法モデル評価）は `scripts/papers/06_GeneCompass/` のスクリプトで実行し、
本 Notebook は結果ファイルの読み込み・検証・表と図の作成を行う（出力が無い CPU 処理は本 Notebook から実行する）。
報告書: `docs/audits/06_GeneCompass.md`。
"""))
cells.append(C[1])
setup = ''.join(C[2]['source']).replace('PAPER_ID, METHOD = "<NN>", "<Method>"', 'PAPER_ID, METHOD = "06", "GeneCompass"')
setup = setup.replace('"dataset": "<name/version>", "split": "<original split definition>", "seeds": [],',
                      '"dataset": "GEARS Norman (Dataverse 6154020) restricted to GeneCompass token vocabulary = 3,040 genes (author config gene_list)",\n'
                      '    "split": "geares (GEARS 0.0.3 based) simulation, train_gene_set_size 0.75, combo_seen2_train_frac 0.75", "seeds": [1],\n'
                      '    "gears_comparator": {"package": "cell-gears 0.0.3", "hidden_size": 64, "epochs": 10, "batch_size": 16, "test_batch_size": 64},\n'
                      '    "additive_mode": "set",')
cells.append(code(setup + "\nSCRIPTS = REPO / 'scripts/papers/06_GeneCompass'\nPY = sys.executable\n"))
cells.append(md("""
## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | GeneCompass: deciphering universal gene regulatory mechanisms with a knowledge-informed cross-species foundation model | Cell Res 34:830–845 (2024) |
| Authors / Year / Venue | Yang X, Liu G, Feng G, et al. / 2024 / Cell Research | |
| DOI / Preprint | 10.1038/s41422-024-01034-y / bioRxiv 10.1101/2023.09.26.559542 | |
| Official code (commit) | github.com/xCompass-AI/GeneCompass @ 59e5e48（2026-09-04、Phase 0 監査と同一。以後の更新なし） | |
| Literature audit | `docs/literature/06_GeneCompass.md` | |
"""))
cells.append(md("""
## 2. Original Claims（判定前に記入・主要比較を事前指定）
摂動予測は「GEARS の遺伝子 embedding を GeneCompass embedding に置換」したもの。比較対象は GEARS のみ。数値表・source data なし（図読み）。

| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較か |
|---|---|---|---|---|---|
| C1 | "a decrease of 15.4% in the MSE for the top 20 DEGs" | Fig. 5b | Top20 DE MSE | 全摂動（1+2 遺伝子混合） | yes（ただし two-gene 単独の値は無い） |
| C2 | Spearman ρ "increasing from 79.8% to 82.0% … observed in both one-gene and two-gene" | Fig. 5c, S9b (two-gene 0.854→0.865) | Spearman ρ（予測 vs 真の変化） | **two-gene** | **yes** |
| C3 | 誤方向 DEG 数 "a decrease of 13.7% from 336 to 290" | Fig. 5d, S9f（two-gene ≈173→159、図読み） | 誤方向数 | **two-gene** | **yes** |
| C4 | "deviation reduction of 5.9% for one-gene and 12.5% for two-gene" | Fig. 5e（two-gene ≈7.24→6.96）, 5f | Top20 DEG deviation / better 割合 | **two-gene** | **yes** |

主要比較 = two-gene サブグループの C2–C4 と、全体値しか無い C1。one-gene と S9c–e（logFC）は副次的比較（多重性未考慮）。
"""))
cells.append(md("""
## 3. Literature Audit（Phase 2 で判明した点）
1. **3,040 遺伝子の正体を特定**: 公開 config `model_folder/config_0617id_only_.pkl`（実体あり、安全な unpickler で読取）の `gene_list` は、
   GEARS 版 Norman 5,045 遺伝子のうち GeneCompass token 辞書（`prior_knowledge/human_mouse_tokens.pickle`, Ensembl ID）に含まれる遺伝子と**順序まで完全一致**。
   同 config: `hidden_size=64`, `num_perts=9853`, `damoxing_type='id_only'`, decoder 16, k=20, coexpress 0.4, direction_lambda 0.1。
2. **GEARS 用 GeneCompass embedding は依然非公開**（issue #21/#25 未回答、fork 23 件に追加ファイルなし、ScienceDB の 2 データセット
   SUZOdk1y（Base/Small 重み）と Z7juIn（issue #20 で案内、Immune/CPA データと 55M id_value_fourPrior モデル）にも GEARS/Norman 関連なし）。
   `id_only` は prior を使わない事前学習アブレーション版であり、公開 checkpoint（4 prior 込みの Base/Small）とは別モデル。768→64 の変換方法はどこにも記述がない。
   → **embedding 再生成は論文・コードの記述では一意に決まらない。2026-12-11 ユーザー判断により独自再生成は実施しない。**
3. **評価集合の推定**: 論文の "102 one-gene and 128 two-gene" は、GEARS 0.0.3 の GO フィルタ後 Norman の全摂動（単独 102 遺伝子／148 ラベル、組合せ 128）と**完全一致**。
   simulation seed 1 の test（組合せ 71）とは一致しない。著者コード `geares/gears.py` `plot_perturbation` は `predict()` で任意の摂動を予測し
   top20 non-dropout DEG の |median(真の変化) − 予測変化| を計算する（Fig. 5g/S9h–j の作図コード）。
   → Fig. 5c–f は**学習に使われた摂動を含む全摂動**で評価された可能性がある（未確認・仮説 H_all）。
4. geares は GEARS 0.0.3 の改変版（`version.py` 0.0.3、`data_utils.py`/`inference.py` は実質同一）。比較手法 GEARS は cell-gears 0.0.3 として再現する。
"""))
cells.append(C[6])
cells.append(C[7])
cells.append(md("""
原著指定（`downstream_tasks/gears/gears.yml`）: Python 3.10.14, PyTorch 2.3.1 (CUDA 11.8), PyG 2.5.3, scanpy 1.10.2, anndata 0.10.8, numpy 1.26.4, pandas 2.2.2, scipy 1.14.0, scikit-learn 1.5.0, dcor 0.6。
差異は下の `DEVIATIONS`。
"""))
cells.append(code("""
DEVIATIONS += [
 {"item": "scikit-learn", "original": "1.5.0", "used": ENV.get("sklearn", "1.7.2"), "reason": "pip 依存解決で更新（geares は TheilSenRegressor/metrics のみ使用）", "impact": "低（未検証）"},
 {"item": "data preprocessing env", "original": "rba-genecompass", "used": "rba-gears (anndata 0.11.4, scanpy 1.10.4)", "reason": "conda 作成待ちの間に CPU 前処理を実行", "impact": "verify_de_env.py で DE リスト・X の同一性を確認（§6）"},
 {"item": "GeneCompass embedding", "original": "id_only_emb.pickle 等（非公開）", "used": "なし（GeneCompass arm 未実行）", "reason": "非公開・生成手順不明", "impact": "原著手法の再現不能"},
 {"item": "cell filter (cell.pkl)", "original": "GeneCompass 前処理の細胞選択（非公開）", "used": "全細胞", "reason": "非公開", "impact": "DE 遺伝子・分割内細胞数が原著と異なる可能性"},
 {"item": "expression of 3040-gene data", "original": "norman_already_pre/perturb_processed.h5ad（非公開）", "used": "GEARS X の列部分集合（再正規化なし）", "reason": "非公開", "impact": "未確認"},
 {"item": "GEARS comparator settings", "original": "論文に記載なし", "used": "cell-gears 0.0.3, hidden 64, 10 epochs, bs 16/64（GeneCompass 側 config・gears_work.py に合わせた）", "reason": "未記載", "impact": "未確認"},
]
UNCONFIRMED += [
 {"item": "評価集合", "detail": "Fig.5c–f / S9 が全 230 摂動（train 含む）か simulation test か per-perturbation leave-out か"},
 {"item": "Fig.5 の embedding 種別", "detail": "公開 config は id_only。論文図がどれかは不明"},
 {"item": "768→64 次元変換", "detail": "記述なし"},
 {"item": "deviation の真値", "detail": "コードは median、bioRxiv 本文は average。摂動間集計（平均/合計）も未記載"},
 {"item": "Spearman の点集合", "detail": "top20 non-dropout DEG と仮定"},
 {"item": "GEARS 比較条件", "detail": "版・遺伝子集合・epoch・hidden"},
]
pd.DataFrame(DEVIATIONS)
"""))
cells.append(C[9])
cells.append(code("""
prov = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t")
DATA = {r["item"]: r.to_dict() for _, r in prov.iterrows()}
prov[["item", "md5", "size_bytes", "local_path", "note"]]
"""))
cells.append(C[11])
cells.append(code("""
# Reconstruction + DE + split (geares, unmodified). Re-run only if outputs are missing.
meta_p = RES_DIR / "dataset_split_meta.json"
if not meta_p.exists():
    subprocess.run([PY, str(SCRIPTS / "prepare_data_split.py"), str(RES_DIR / "author_config_gene_list.json")], check=True)
META = json.loads(meta_p.read_text())
PREPROC = {"expression_scale": "GEARS perturb_processed.h5ad の X（log 正規化値と考えられる, max %.2f）を列部分集合" % META["x_max"],
           "gene_filter": "GEARS Norman 5,045 遺伝子 ∩ GeneCompass token 辞書 = 3,040（作者 config gene_list と一致: %s）" % META["gene_list_equals_author_config"],
           "n_cells": META["n_obs_after_go_filter"], "n_genes": META["n_vars"],
           "source_of_definition": "hexincode.ipynb cell 1/3/5; config_0617id_only_.pkl; geares/pertdata.py new_data_process/load"}
v = RUN_DIR / "verify_de_env.log"
print(open("/data/tmp/06_verify_de.log").read().splitlines()[-3:] if os.path.exists("/data/tmp/06_verify_de.log") else "verification log missing")
PREPROC
"""))
cells.append(C[13])
cells.append(code("""
sets = pd.read_csv(RES_DIR / "split_sets_seed1.tsv", sep="\\t")
SPLITS = {}
SPLITS[1] = {k: sets.loc[sets.set == k, "condition"].tolist() for k in ("train", "val", "test")}
SPLITS[1]["subgroups"] = {g: sets.loc[sets.test_subgroup == g, "condition"].tolist() for g in sets.test_subgroup.dropna().unique()}
print("split md5", META["split_md5"], "| test subgroups", META["test_subgroup"])
print("GO-filtered totals: single labels", (sets.n_genes == 1).sum(), "| single genes",
      len({g for c in sets.condition[sets.n_genes == 1] for g in c.split('+') if g != 'ctrl'}), "| combos", (sets.n_genes == 2).sum())
display(sets.groupby(["set", "n_genes"]).agg(n_conditions=("condition", "size"), n_cells=("n_cells", "sum")))
print("validation use (geares/gears.py train): best epoch = min validation top-20 DE MSE (model selection only)")
"""))
cells.append(C[15])
cells.append(C[16])
cells.append(code("""
rep = pd.read_csv(RES_DIR / "reported_values.tsv", sep="\\t")
display(rep)
run_info = RUN_DIR / "gears003_seed1" / "run_info_ep10.json"
GEARS_DONE = run_info.exists()
print("GEARS comparator (10 epochs) finished:", GEARS_DONE)
"""))
cells.append(md("""
### 8.1 GeneCompass arm: 実行不能
非公開の embedding（`id_only_emb.pickle` 等）と生成手順（768→64 変換を含む）が無いため実行しない（§3）。区分: **実行不能（非公開）**（2026-12-11 ユーザー判断: 独自再生成は実施しない）。

### 8.2 GEARS comparator arm（cell-gears 0.0.3）
GPU キューで実行済み（`gears003_main_ep10` rc=0, 2026-12-11T00:09:59Z、ログ `/data/rba/logs/06_GeneCompass/gears003_{smoke_ep1,main_ep10}.log`）。
"""))
cells.append(code("""
# (re)run additive evaluation (+ GEARS comparator predictions if present) and paired bootstrap
summ_p = RES_DIR / "metrics_summary.tsv"
need = (not summ_p.exists()) or (GEARS_DONE and "GEARS(reproduced)" not in pd.read_csv(summ_p, sep="\\t").method.unique())
if need:
    subprocess.run([PY, str(SCRIPTS / "evaluate.py")], check=True, env={**os.environ, "OMP_NUM_THREADS": "4"})
SUMM = pd.read_csv(summ_p, sep="\\t")
PP = pd.read_csv(RES_DIR / "metrics_per_perturbation.tsv", sep="\\t")
if GEARS_DONE:
    if not (RES_DIR / "paired_bootstrap_gears_vs_additive.tsv").exists():
        subprocess.run([PY, str(SCRIPTS / "bootstrap_compare.py")], check=True)
    info = json.loads(run_info.read_text()); display(info)
    g = SUMM[(SUMM.method == "GEARS(reproduced)") & (SUMM.subset == "method_applicable")]
    gm = lambda es, col: float(g.loc[g.eval_set == es, col].iloc[0])
    for es, lab in [("E2_all_128_combos", "two-gene (all 128; H_all)"), ("E1_test_all_combos", "two-gene (seed1 test 71)")]:
        REPRO += [
         {"figure_table": "S9b", "metric": "spearman_change", "subgroup": lab, "split_or_seed": "sim seed1", "method": "GEARS", "reported": 0.854, "reproduced": gm(es, "spearman_pooled")},
         {"figure_table": "S9f", "metric": "wrong_direction_count", "subgroup": lab, "split_or_seed": "sim seed1", "method": "GEARS", "reported": 173, "reproduced": gm(es, "wrong_dir_sum")},
         {"figure_table": "Fig5e", "metric": "deviation(median)", "subgroup": lab, "split_or_seed": "sim seed1", "method": "GEARS", "reported": 7.24, "reproduced": gm(es, "dev_median")},
         {"figure_table": "Fig5e", "metric": "deviation(mean)", "subgroup": lab, "split_or_seed": "sim seed1", "method": "GEARS", "reported": 7.24, "reproduced": gm(es, "dev_mean")},
        ]
    REPRO += [{"figure_table": "Fig5b", "metric": "top20_DE_MSE", "subgroup": "test (GEARS built-in, 1+2 gene)", "split_or_seed": "sim seed1", "method": "GEARS", "reported": 0.201, "reproduced": info["test_metrics"]["mse_de"]}]
    for r in REPRO:
        r.update(reported_sd=None, reproduced_sd=None, n_rep_reported=1, n_rep_reproduced=1, implementation="official (cell-gears 0.0.3) on reconstructed data",
                 note="reported = figure read / text; evaluation set of the paper unconfirmed")
repro_table(REPRO)
"""))
cells.append(C[17])
cells.append(code("""
appl = pd.read_csv(RES_DIR / "additive_applicability.tsv", sep="\\t")
for scope in ["train", "train+val"]:
    t = appl[(appl.scope == scope) & (appl.set == "test")]
    s = ra.applicability_summary(t, group=t.test_subgroup).assign(info_scope=scope, figure_table="Fig5/S9 two-gene (E1 test)", split_or_seed="sim seed1")
    APPLIC.append(s.reset_index())
    t2 = appl[appl.scope == scope]
    s2 = ra.applicability_summary(t2, group=t2.set).assign(info_scope=scope, figure_table="Fig5/S9 two-gene (E2 all 128, by set)", split_or_seed="sim seed1")
    APPLIC.append(s2.reset_index())
A = pd.concat(APPLIC); A
"""))
cells.append(md("""
GEARS 定義の combo_seen2（19 件）のうち train のみで適用可能なのは 15 件。残り 4 件は構成単独摂動が validation 側に移っており、
**実際の train には観測されない**（原著定義のサブグループと実際の観測状況の不一致、`docs/gears_split_check.md` と同じ現象）。seen0/seen1 は 0 件（加法比較不能）。
"""))
cells.append(C[19])
cells.append(code("""
for scope in ["train", "train_val"]:
    print(scope, json.loads((RES_DIR / f"additive_regression_fit_{scope}.json").read_text()))
"""))
cells.append(C[21])
cells.append(code("""
cols = ["eval_set", "subset", "method", "scope", "n_total", "n", "mse_de", "dev_median", "dev_mean", "wrong_dir_sum", "spearman_pooled"]
show = SUMM[SUMM.eval_set.isin(["E1_test_all_combos", "E1_test_combo_seen2", "E2_all_128_combos", "E2_train_combos", "E2_val_combos"])]
display(show[cols].round(4))
if (RES_DIR / "paired_bootstrap_gears_vs_additive.tsv").exists():
    display(pd.read_csv(RES_DIR / "paired_bootstrap_gears_vs_additive.tsv", sep="\\t").round(4))
"""))
cells.append(code("""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FIG = RES_DIR / "figures"; FIG.mkdir(exist_ok=True)
def val(es, meth, scope, col, subset="method_applicable"):
    r = SUMM[(SUMM.eval_set == es) & (SUMM.method == meth) & (SUMM.scope == scope) & (SUMM.subset == subset)]
    if not (len(r) and r["n"].iloc[0] > 0): return (np.nan, 0)
    v, n = float(r[col].iloc[0]), int(r["n"].iloc[0])
    return (v / n if col == "wrong_dir_sum" else v, n)
panels = [("spearman_pooled", "S9b two-gene Spearman ρ\\n(higher better)", 0.854, 0.865),
          ("wrong_dir_sum", "S9f two-gene wrong-direction count PER perturbation\\n(lower better; reported /128)", 173/128, 159/128),
          ("dev_median", "Fig.5e two-gene top20 DEG deviation\\n(lower better; median truth = code)", 7.24, 6.96)]
fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
for ax, (col, title, rg, rc) in zip(axes, panels):
    labels, vals, colors = ["GEARS\\n(reported)", "GeneCompass\\n(reported)"], [rg, rc], ["#4a78a8", "#d9463b"]
    if GEARS_DONE:
        v_, n_ = val("E2_all_128_combos", "GEARS(reproduced)", "train", col); labels.append(f"GEARS repro\\nall128 n={n_}"); vals.append(v_); colors.append("#9db8d6")
    for meth, c in [("Additive-Single", "#555555"), ("Additive-Regression", "#999999")]:
        v_, n_ = val("E2_all_128_combos", meth, "train", col); labels.append(f"{meth.split('-')[1]}\\nall128 n={n_}"); vals.append(v_); colors.append(c)
        v_, n_ = val("E1_test_all_combos", meth, "train", col); labels.append(f"{meth.split('-')[1]}\\ntest n={n_}"); vals.append(v_); colors.append(c)
    ax.bar(range(len(vals)), vals, color=colors); ax.set_xticks(range(len(vals))); ax.set_xticklabels(labels, fontsize=7)
    ax.set_title(title, fontsize=9)
fig.suptitle("06 GeneCompass: reported values (figure read, all 128 two-gene combos) vs additive models on different condition sets\\n"
             "(reference comparison only, experiment_plan §6.4; additive info scope = train; 'all128' Regression is in-sample for train combos)", fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "fig5e_S9bf_reference_comparison.png", dpi=110); fig.savefig(FIG / "fig5e_S9bf_reference_comparison.svg")
plt.close(fig); print("saved", FIG / "fig5e_S9bf_reference_comparison.png")
"""))
cells.append(C[23])
cells.append(md("Phase 4 対象。本 Notebook では行わない（deviation の mean/median 版の併記は原著定義の曖昧さによるもので、追加尺度ではない）。"))
cells.append(C[24])
cells.append(md("原著のアブレーション（Supp. Table S3/S4）は摂動予測タスクを含まない。コードの prior 別 embedding 切替（id_only, +genefam 等）の結果は論文に無い。非加法成分を除いた比較はない。"))
cells.append(C[25])
cells.append(code("""
for cid, metric, sub in [("C1", "top20_DE_MSE", "all"), ("C2", "spearman_change", "two-gene"), ("C3", "wrong_direction_count", "two-gene"), ("C4", "deviation_top20", "two-gene")]:
    for dm in ["Additive-Single", "Additive-Regression"]:
        CLAIMS.append({"claim_id": cid, "metric": metric, "subgroup": sub, "additive_model": dm,
                       "n_applicable": None, "n_total": None, "delta (M(A)-M(D))": None, "ci_low": None, "ci_high": None,
                       "ci_method": "-", "sig_direction": "-", "rank_reversal_point_estimate": "-", "equivalence_margin": "not set (v0.3)",
                       "tost_result": "-", "verdict": "判定不能（再現不能）",
                       "note": "原著手法 A=GeneCompass(GEARS+embedding) を実行できない（embedding 非公開、独自再生成は実施しない=2026-12-11 ユーザー判断）。報告値参照比較は §11 図・報告書 §6（主判定と区別）"})
pd.DataFrame(CLAIMS)
"""))
cells.append(C[26])
cells.append(md("""
- 原著手法は実行不能。加法モデルは原著の評価コード定義（GEARS `compute_metrics`、`plot_perturbation`）を再実装した評価関数で計算（`scripts/papers/06_GeneCompass/evaluate.py`）。
- 再構成データは遺伝子集合のみ原著と一致が確認でき、細胞選択・発現値は未確認。
- 原著の評価集合が不明なため、E1（simulation seed1 test）と E2（全 128 組合せ）を併記。E2 の Additive-Regression は train 組合せに対し in-sample。
- 単一 split・単一 seed。不確かさは条件単位 bootstrap と遺伝子クラスター bootstrap（GEARS comparator 完了後）。
"""))
cells.append(C[27])
cells.append(C[28])
cells.append(code("save_outputs()"))
nb = copy.deepcopy(tpl)
nb['cells'] = cells
nb['metadata']['kernelspec'] = {'display_name': 'rba-genecompass', 'language': 'python', 'name': 'rba-genecompass'}
json.dump(nb, open(f'{REPO}/notebooks/06_GeneCompass.ipynb', 'w'), indent=1, ensure_ascii=False)
print('written')
