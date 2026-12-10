"""Build notebooks/04_scGPT.ipynb from templates/RBA.ipynb (structure) + 04-specific cells. Run with rba-jupyter python.
The notebook itself is executed with the rba-scgpt kernel (it imports scgpt.utils.compute_perturbation_metrics)."""
import json
import nbformat as nbf

REPO = "/home/ubuntu/rba-experiments"
tpl = nbf.read(f"{REPO}/templates/RBA.ipynb", as_version=4)
md = lambda s: nbf.v4.new_markdown_cell(s.strip("\n"))
code = lambda s: nbf.v4.new_code_cell(s.strip("\n"))

setup = tpl.cells[2].source.replace('PAPER_ID, METHOD = "<NN>", "<Method>"', 'PAPER_ID, METHOD = "04", "scGPT"')
setup = setup.replace('''CONFIG = {            # every setting that affects results; hashed into cache keys
    "dataset": "<name/version>", "split": "<original split definition>", "seeds": [],''',
'''CONFIG = {            # every setting that affects results; hashed into cache keys
    "dataset": "GEARS-processed Norman (Dataverse 6154020, perturb_processed.h5ad md5 0b7f5cd2...)",
    "split": "GEARS simulation, cell-gears 0.0.2 prepare_split(split='simulation', seed=1), train_gene_set_size=0.75, combo_seen2_train_frac=0.75",
    "scgpt_train_seeds": SCGPT_SEEDS, "gears_train_seeds": GEARS_SEEDS,
    "bootstrap_n": 10000,''')
setup = setup.replace("import rba_additive as ra", "import rba_additive as ra\nsys.path.insert(0, str(REPO / 'scripts' / 'papers' / '04_scGPT'))\nimport rba04")
setup = setup.replace("PAPER_ID, METHOD", "SCGPT_SEEDS = [s for s in (0, 1, 2) if (Path('/data/rba/runs/04_scGPT') / f'scgpt_seed{s}' / 'test_condition_means.npz').exists()]\nGEARS_SEEDS = [s for s in (0, 1, 2) if (Path('/data/rba/runs/04_scGPT') / f'gears_seed{s}' / 'test_condition_means.npz').exists()]\nPAPER_ID, METHOD", 1)

cells = [
md("""
# RBA Notebook — `04 scGPT`

**Retrospective Benchmark Audit**（`templates/RBA.ipynb` に基づく）。対象: Cui et al. 2024 Nat Methods「scGPT」の摂動応答予測ベンチマーク
（掲載版 Supp Table 6、Norman データ、GEARS simulation split）。kernel: `rba-scgpt`。
本 Notebook は学習を行わない。学習（GPU）は `scripts/gpu_run.sh` 経由で実行済みの run ディレクトリ（`/data/rba/runs/04_scGPT/`）を読み込む。
報告値（原著）と再現値（RBA）は別列に記録する。確認できない事項は「未確認」と記す。
"""),
md("## 0. Setup（設定・キャッシュ・記録用の表）"),
code(setup),
md("""
## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | scGPT: toward building a foundation model for single-cell multi-omics using generative AI | Nat Methods 21:1470–1480 (2024) |
| Authors / Year / Venue | Cui H, Wang C, Maan H, Pang K, Luo F, Duan N, Wang B / 2024 / Nature Methods | Europe PMC 38409223 |
| DOI / Preprint | 10.1038/s41592-024-02201-0 / bioRxiv 10.1101/2023.04.30.538439 | |
| Official code (commit) | Zenodo 10.5281/zenodo.10466117 `scGPT-release-branch_reproducibility.zip`（md5 e5fd68c4…）`tutorials/Fig3_AB_PerturbPred.py` | 掲載版 Code availability |
| Literature audit | `docs/literature/04_scGPT.md` | |
"""),
md("""
## 2. Original Claims（判定前に記入, 2026-12-10）
| Claim ID | 主張（引用/要約） | 根拠とした Figure/Table | 尺度 | サブグループ | 主要比較か（事前指定） |
|---|---|---|---|---|---|
| C1 | Norman で scGPT が GEARS・LR より高い Pearson_delta（0.583 vs 0.547 / 0.532） | 掲載版 Supp Table 6 | Pearson_delta（全 5,045 遺伝子） | test 全体（single+combo 合算, 116 条件） | yes |
| C2 | 同 Pearson_delta+de（0.742 vs 0.715 / 0.697） | 掲載版 Supp Table 6 | Pearson_delta on top-20 DE（`pearson_de_delta`） | 同上 | yes |
| C0 | 抄録 "superior performance across diverse downstream applications. This includes ... perturbation response prediction" | 抄録 | – | – | 参考（C1/C2 で判定） |

- 原著は pooled 値のみ報告。加法モデルは combo_seen2（の train で単独が観測された部分）にしか適用できないため、
  **加法比較は combo_seen2 適用可能部分集合で全手法を再集計**して行う（experiment_plan v0.3 §5.4, §8.3）。pooled の報告値と部分集合上の加法値は比較しない。
- 主要比較: C1・C2 × combo_seen2（適用可能部分集合, 主: train 情報範囲）× {Additive-Single, Additive-Regression}。他のサブグループ・尺度は副次的（多重性未補正）。
- Adamson / Replogle（単独摂動のみ）と reverse perturbation（Fig. 3F,G）は多重摂動予測の定量ベンチマークではないため本監査の主対象外（文献監査 §4, §17）。
"""),
md("""
## 3. Literature Audit（Phase 2 で判明した点・訂正）
- 公開 whole-human チェックポイント（Google Drive, 匿名取得）の `args.json` の `save_dir` は `.../cellxgene_census_human-May23-08-36-2023` で、
  再現スクリプト `Fig3_AB_PerturbPred.py` L55 の `load_model` と同名（同一 run と判断。重みのバイト同一性は原著側のハッシュが無く未確認）。
- `poetry.lock` は cell-gears **0.0.1** を固定。0.0.1 と 0.0.2 の差分は `gears/model.py`（GEARS モデル本体）と `version.py` のみで、
  データ読み込み・分割・`deeper_analysis` は同一（sdist の diff で確認）。scGPT の結果には影響しない。GEARS ベースラインには影響しうる（0.0.2 を使用）。
- LR ベースラインのコードは Zenodo スナップショットに存在しない（`grep -ri "linear regression|LinearRegression|Ridge"` で 0 件）。定義未確認のため再実行しない（報告値のみ）。
- モデル選択は val の生発現 `pearson`（L507）。val は early stopping・モデル選択にのみ使用し、学習には使わない（L473–524）。
- 学習時、train/val から `ctrl` 条件を除く（L148–153）。対照細胞は入力（GEARS の対照細胞ランダム対応づけ）と評価の対照平均に使われる。
"""),
md("## 4. Computational Environment"),
code(tpl.cells[7].source + """
DEVIATIONS += [
 {"item": "python", "original": "3.7.13 (notebook metadata); pyproject >=3.7.13,<3.11", "rba": ENV["python"], "reason": "allowed range; all poetry.lock pins have 3.9 wheels"},
 {"item": "cell-gears", "original": "<0.0.3 (poetry.lock 0.0.1)", "rba": "0.0.2", "reason": "0.0.1 vs 0.0.2 differ only in gears/model.py; split/data/inference identical"},
 {"item": "flash-attn", "original": "^1.0.1 (lock 1.0.1), README <1.0.5", "rba": "1.0.1 built from sdist with CUDA 11.7.1 nvcc (user-level toolkit), sm_80 cubin on sm_89", "reason": "GPU L40S (sm_89)"},
 {"item": "GPU", "original": "unconfirmed (A100 in Supp Table 7 for integration)", "rba": ENV.get("gpu"), "reason": "available hardware"},
 {"item": "wandb", "original": "online logging", "rba": "WANDB_MODE=disabled", "reason": "no external logging; no effect on training"},
 {"item": "code patch", "original": "Fig3_AB_PerturbPred.py", "rba": "scripts/papers/04_scGPT/Fig3_AB_PerturbPred.rba.patch", "reason": "paths, env-var seed/epochs, extra saving of per-condition means and VRAM log; no change to model/training/eval logic"},
]
pd.DataFrame(DEVIATIONS)
"""),
md("## 5. Data Acquisition"),
code("""
DATA = pd.read_csv(RES_DIR / "provenance.tsv", sep="\\t")
DATA[["item", "md5", "size_bytes", "local_path", "retrieved"]]
"""),
md("## 6. Data Preprocessing（GEARS 処理済み Norman をそのまま使用。原著も GEARS 版を使用: 文献監査 §5–6）"),
code("""
import anndata as ad
adata = ad.read_h5ad("/data/rba/processed/04_scGPT/norman/perturb_processed.h5ad")
X = adata.X
rs = np.asarray(np.expm1(X[:5000].toarray()).sum(1)).ravel()
PREPROC = {"expression_scale": "log1p of library-size-normalised counts, then restricted to 5,045 genes (expm1 row sums not constant)",
           "n_cells": adata.n_obs, "n_genes": adata.n_vars, "dtype": str(X.dtype), "max": float(X.max()),
           "expm1_rowsum_q": np.percentile(rs, [0, 50, 100]).round(1).tolist(),
           "n_conditions": int(adata.obs.condition.nunique()), "n_ctrl_cells": int((adata.obs.condition == "ctrl").sum()),
           "go_filter": "none (cell-gears 0.0.2 load() has no GO filter; 0.1.2 removes 7 conditions)",
           "source_of_definition": "cell-gears 0.0.2 pertdata.py load(); scGPT Fig3_AB_PerturbPred.py L143-147"}
ctrl_adata = adata[adata.obs["condition"] == "ctrl"]
PREPROC
"""),
md("## 7. Original Data Split（cell-gears 0.0.2 が公式 run 中に生成した分割ファイルを読み込む）"),
code(tpl.cells[14].source + """
import pickle
s2c, sub = rba04.load_split()
pre_s2c = pickle.load(open("/data/rba/processed/04_scGPT/precheck_split/set2conditions.pkl", "rb"))
pre_sub = pickle.load(open("/data/rba/processed/04_scGPT/precheck_split/subgroup.pkl", "rb"))
assert {k: sorted(v) for k, v in s2c.items()} == {k: sorted(v) for k, v in pre_s2c.items()}, "official split != precheck"
assert all(sorted(sub["test_subgroup"][k]) == sorted(pre_sub["test_subgroup"][k]) for k in sub["test_subgroup"])
SPLITS = {1: {"train": s2c["train"], "val": s2c["val"], "test": s2c["test"], "subgroups": sub["test_subgroup"]}}
grp = rba04.subgroup_of(sub)
test_conds = sorted(s2c["test"])
SUBGROUP_COUNTS = {k: len(v) for k, v in sub["test_subgroup"].items()}
print("split file md5:", hashlib.md5(open(rba04.SPLIT_PKL, "rb").read()).hexdigest(), "subgroup md5:", hashlib.md5(open(rba04.SUBGROUP_PKL, "rb").read()).hexdigest())
print("test subgroups:", SUBGROUP_COUNTS, "| val subgroups:", {k: len(v) for k, v in sub["val_subgroup"].items()})
print("expected (scGenePT 0.0.2 pickle / AttentionPert Split 1): seen0 9, seen1 52, seen2 18, unseen_single 37")
split_summary(SPLITS)
"""),
md("""
- validation の使われ方: scGPT は val の生発現 Pearson で best epoch を選択し early stopping（patience 10, 15 epoch 上限）。val は学習に使わない。
  GEARS（0.0.2）は val の top-20 DE MSE で best epoch を選択（`gears.py` train()）。
- 加法モデルの主解析は train のみ、感度解析は train+val（experiment_plan v0.3 §5.0）。
"""),
md("## 8. Original Benchmark Reproduction"),
code(tpl.cells[16].source + """
RUNS = Path("/data/rba/runs/04_scGPT")
REPORTED = {("scGPT", "pearson_delta"): 0.583, ("scGPT", "pearson_de_delta"): 0.742,
            ("GEARS", "pearson_delta"): 0.547, ("GEARS", "pearson_de_delta"): 0.715,
            ("LR", "pearson_delta"): 0.532, ("LR", "pearson_de_delta"): 0.697}
var = list(adata.var_names)
truth_obs = rba04.condition_means(adata, test_conds)          # observed test means (evaluation truth only)
PERCOND = {}   # (method, seed) -> per-condition metric table on all 116 test conditions
for meth, seeds in (("scGPT", SCGPT_SEEDS), ("GEARS", GEARS_SEEDS)):
    for s in seeds:
        pred, truth, ncell = rba04.load_npz_means(RUNS / f"{meth.lower()}_seed{s}" / "test_condition_means.npz", var)
        assert set(pred.index) == set(test_conds)
        assert np.allclose(truth.loc[test_conds].to_numpy(), truth_obs.loc[test_conds].to_numpy(), atol=1e-4)
        PERCOND[(meth, s)] = rba04.per_condition_metrics(pred.loc[test_conds], truth_obs, ctrl_adata)
        # check: pooled mean equals the run's own logged test_metrics.json (original code path)
        logged = json.load(open(RUNS / f"{meth.lower()}_seed{s}" / "test_metrics.json"))
        for k in rba04.METRICS:
            assert abs(PERCOND[(meth, s)][k].mean() - logged[k]) < 1e-3, (meth, s, k, PERCOND[(meth, s)][k].mean(), logged[k])
print({k: len(v) for k, v in PERCOND.items()})
"""),
code("""
def pooled(meth, metric, conds=None):
    vals = [PERCOND[(meth, s)][metric].reindex(conds if conds is not None else test_conds).mean() for s in (SCGPT_SEEDS if meth == "scGPT" else GEARS_SEEDS)]
    return np.mean(vals), (np.std(vals, ddof=1) if len(vals) > 1 else np.nan), len(vals), vals
AVAIL = [m for m, ss in (("scGPT", SCGPT_SEEDS), ("GEARS", GEARS_SEEDS)) if ss]
print("methods with finished runs:", AVAIL)
for meth in ("scGPT", "GEARS"):
    for metric in ("pearson_delta", "pearson_de_delta"):
        if meth not in AVAIL:
            REPRO.append({"figure_table": "Supp Table 6 (Norman)", "metric": metric, "subgroup": "all test (pooled, 116)", "split_or_seed": "-", "method": meth,
                          "reported": REPORTED[(meth, metric)], "reported_sd": np.nan, "reproduced": np.nan, "reproduced_sd": np.nan, "n_rep_reported": "未確認",
                          "n_rep_reproduced": 0, "implementation": "run pending (GPU queue)", "note": "未実行（実行待ち）"})
            continue
        m, sd, n, vals = pooled(meth, metric)
        REPRO.append({"figure_table": "Supp Table 6 (Norman)", "metric": metric, "subgroup": "all test (pooled, 116)", "split_or_seed": "split seed 1; train seeds " + str(SCGPT_SEEDS if meth == "scGPT" else GEARS_SEEDS),
                      "method": meth, "reported": REPORTED[(meth, metric)], "reported_sd": np.nan, "reproduced": m, "reproduced_sd": sd,
                      "n_rep_reported": "未確認 (SD なし)", "n_rep_reproduced": n,
                      "implementation": "official_modified" if meth == "scGPT" else "official (cell-gears 0.0.2 defaults; paper's GEARS settings unconfirmed)",
                      "note": "per-seed: " + ", ".join(f"{v:.3f}" for v in vals)})
for metric in ("pearson_delta", "pearson_de_delta"):
    REPRO.append({"figure_table": "Supp Table 6 (Norman)", "metric": metric, "subgroup": "all test (pooled, 116)", "split_or_seed": "-", "method": "LR",
                  "reported": REPORTED[("LR", metric)], "reported_sd": np.nan, "reproduced": np.nan, "reproduced_sd": np.nan, "n_rep_reported": "未確認",
                  "n_rep_reproduced": 0, "implementation": "not run (definition unconfirmed)", "note": "報告値参照のみ"})
repro = repro_table(REPRO); repro
"""),
code("""
# per-subgroup values from the same predictions (paper reports pooled only -> no reported value)
SUBG = []
for g, cs in sub["test_subgroup"].items():
    for meth in AVAIL:
        for metric in ("pearson_delta", "pearson_de_delta"):
            m, sd, n, vals = pooled(meth, metric, sorted(cs))
            SUBG.append({"subgroup": g, "n_conditions": len(cs), "method": meth, "metric": metric, "mean_over_seeds": m, "sd_over_seeds": sd, "n_seeds": n})
subg = pd.DataFrame(SUBG) if not SUBG else pd.DataFrame(SUBG).pivot_table(index=["subgroup", "n_conditions"], columns=["metric", "method"], values="mean_over_seeds")
subg.round(3)
"""),
code("""
# cross-check with the original code's own subgroup log (deeper_analysis, GEARS 0.0.2): pearson_delta / pearson_delta_de
for s in SCGPT_SEEDS:
    raw = json.load(open(RUNS / f"scgpt_seed{s}" / "test_subgroup_raw.json"))
    print(s, {g: {m: round(float(np.mean(v)), 3) for m, v in d.items() if m in ("pearson_delta", "pearson_delta_de")} for g, d in raw.items()})
"""),
code("""
# training trace (val pearson used for model selection) and timing / VRAM
tr = []
for s in SCGPT_SEEDS:
    for l in open(RUNS / f"scgpt_seed{s}" / "val_metrics_by_epoch.jsonl"):
        tr.append({"seed": s, **json.loads(l)})
tr = pd.DataFrame(tr); tr.round(4) if len(tr) else "no scGPT run finished yet"
"""),
md("## 9. Additive-Single"),
code("""
scopes = {"train": s2c["train"], "train+val": s2c["train"] + s2c["val"]}
ADD = {}
for scope, conds in scopes.items():
    tm = rba04.train_means(adata, conds)
    ra.assert_disjoint(tm.index, test_conds)
    ADD[scope] = rba04.additive_predictions(tm, test_conds, CONFIG["regression_lambdas"], CONFIG["regression_cv_folds"], seed=0)
    ms = ADD[scope]["single"][2]
    print(scope, "ctrl source:", ms["ctrl_source"], "| n single effects:", len(ms["effects"]), "| n train conditions (canonical):", len(tm))
"""),
md("""
対照平均: GEARS の分割では `ctrl` 条件は train に属し（全対照細胞 7,353）、scGPT も同じ対照細胞を入力として使う。
したがって Additive-Single の対照は学習情報範囲内（`training_control`）。A+ctrl と ctrl+A は set mode で同一遺伝子の単独摂動として統合（scGPT の pert flag も順序を区別しない）。
"""),
md("## 10. Additive-Regression"),
code("""
for scope in scopes:
    mr = ADD[scope]["regression"][2]
    print(scope, "lambda", mr["lambda"], mr["lambda_selection"], "rank", mr["rank"], "/", mr["n_params"], "cv", {k: round(v, 5) for k, v in mr["cv_loss"].items()}, "skipped", mr["cv_skipped_not_estimable"])
"""),
md("## 11. Baseline Audit"),
code("""
APP = {}
for scope, conds in scopes.items():
    t = ra.applicability_table(conds, test_conds)
    t["subgroup"] = [grp[c] for c in test_conds]; t["condition_label"] = test_conds
    APP[scope] = t
    s = ra.applicability_summary(t, group=t["subgroup"]).reset_index().rename(columns={"group": "subgroup"})
    s["info_scope"] = scope; s["figure_table"] = "Supp Table 6 (Norman)"; s["split_or_seed"] = "split seed 1"
    APPLIC.append(s)
app = pd.concat(APPLIC); app
"""),
code("""
# original subgroup definition vs actual observation in train (GEARS 2nd-stage val split)
t = APP["train"]
t[t.subgroup == "combo_seen2"][["condition_label", "n_genes_unseen_in_train", "n_singles_missing_in_train", "additive_single_applicable", "additive_regression_estimable"]]
"""),
code("""
# additive per-condition metrics with the original metric function
for scope in scopes:
    for model in ("single", "regression"):
        p, ok, _ = ADD[scope][model]
        PERCOND[(f"Additive-{model.capitalize()}[{scope}]", 0)] = rba04.per_condition_metrics(p.loc[test_conds][ok.loc[test_conds].to_numpy()], truth_obs, ctrl_adata)

def seedavg(meth):
    keys = [k for k in PERCOND if k[0] == meth]
    return sum(PERCOND[k] for k in keys) / len(keys)          # per-condition metric averaged over training seeds

METHODS = AVAIL + ["Additive-Single[train]", "Additive-Regression[train]", "Additive-Single[train+val]", "Additive-Regression[train+val]"]
SA = {m: seedavg(m) for m in METHODS}
RES = []
for scope in scopes:
    t = APP[scope]
    sets = {"combo_seen2 (all, %d)" % (t.subgroup == "combo_seen2").sum(): t[t.subgroup == "combo_seen2"].condition_label.tolist(),
            "combo_seen2 ∩ Single-applicable [%s]" % scope: t[(t.subgroup == "combo_seen2") & t.additive_single_applicable].condition_label.tolist(),
            "combo_seen2 ∩ Regression-estimable [%s]" % scope: t[(t.subgroup == "combo_seen2") & t.additive_regression_estimable].condition_label.tolist()}
    for sname, cs in sets.items():
        for metric in ("pearson_delta", "pearson_de_delta"):
            for m in METHODS:
                if scope not in m and m.startswith("Additive"):
                    continue
                v = SA[m][metric].reindex(cs)
                RES.append({"info_scope": scope, "condition_set": sname, "n": len(cs), "metric": metric, "method": m,
                            "value": v.mean() if v.notna().all() else np.nan, "n_available": int(v.notna().sum())})
res = pd.DataFrame(RES)
res_w = res.pivot_table(index=["info_scope", "condition_set", "n", "metric"], columns="method", values="value")
res_w.round(3)
"""),
code("""
# ranks on the applicable subset (point estimates), original methods only vs with additive models
RANK = []
for (scope, sname, n, metric), row in res_w.iterrows():
    if "∩" not in sname: continue
    orig = row[[m for m in AVAIL if m in row.index]].dropna()
    allm = row.dropna()
    for m in allm.index:
        RANK.append({"info_scope": scope, "condition_set": sname, "metric": metric, "method": m, "value": allm[m],
                     "rank_original_only": int(orig.rank(ascending=False)[m]) if m in orig.index else np.nan,
                     "rank_with_additive": int(allm.rank(ascending=False)[m])})
rank = pd.DataFrame(RANK); rank.round(3)
"""),
code("""
# figure: Supp Table 6 re-drawn (pooled, reported vs reproduced) + combo_seen2 applicable subset with additive models
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
FIG = RES_DIR / "figures"; FIG.mkdir(exist_ok=True)
fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
for ax, metric in zip(axes[:2], ("pearson_delta", "pearson_de_delta")):
    r = repro[repro.metric == metric]
    x = np.arange(len(r)); ax.bar(x - 0.2, r.reported, 0.4, label="reported (Supp Table 6)", color="#9aa5b1")
    ax.bar(x + 0.2, r.reproduced, 0.4, yerr=r.reproduced_sd.fillna(0), label="reproduced (RBA)", color="#2f6db5")
    ax.set_xticks(x); ax.set_xticklabels(r.method); ax.set_title(f"Norman, all 116 test conds: {metric}", fontsize=9); ax.set_ylim(0, 1)
axes[0].legend(fontsize=7, loc="lower left")
ax = axes[2]
sub_t = res[(res.info_scope == "train") & res.condition_set.str.contains("Single-applicable")]
mlist = ["scGPT", "GEARS", "Additive-Single[train]", "Additive-Regression[train]"]
mlist_avail = [m for m in mlist if m in METHODS]
cols = ["#2f6db5", "#e08a2c", "#3a9b5b", "#8b5fbf"]
for i, metric in enumerate(("pearson_delta", "pearson_de_delta")):
    for j, m in enumerate(mlist):
        if m not in mlist_avail: continue
        v = sub_t[(sub_t.metric == metric) & (sub_t.method == m)].value
        ax.bar(i + (j - 1.5) * 0.2, v, 0.2, color=cols[j], label=m if i == 0 else None)
ax.set_xticks([0, 1]); ax.set_xticklabels(["pearson_delta", "pearson_de_delta"]); ax.set_ylim(0, 1)
ax.set_title(f"combo_seen2 ∩ additive-applicable (train), n={int(sub_t.n.iloc[0])}", fontsize=9); ax.legend(fontsize=7, loc="lower left")
plt.tight_layout(); fig.savefig(FIG / "supp_table6_norman_with_additive.png", dpi=110); fig.savefig(FIG / "supp_table6_norman_with_additive.svg")
"""),
md("## 12. Metric Audit（副解析）— Phase 4 で実施。Phase 3 では行わない。"),
md("## 13. Ablation Audit — 文献上のみ（文献監査 §12: 事前学習データ量のアブレーションのみ。非加法成分の除去比較なし）。追加実行は承認後。"),
md("""
## 14. Claim Audit（暫定）
不確かさの階層: split 1 つ（GEARS simulation, split seed 1）× scGPT 学習 seed（`SCGPT_SEEDS`）× test 摂動条件 × 遺伝子共有。
split が 1 つなので experiment_plan v0.3 §7.2(3) に従い、**test 条件単位の対応付き bootstrap（10,000 回, percentile 95% CI）**を主とし、
遺伝子クラスター bootstrap を感度解析とする。学習 seed は条件ごとに平均してから bootstrap する（seed 間変動は §8 で別記）。
判定は §8.3 を機械的に適用。B* = 原著比較手法のうち再現値で最良（再実行できたのは GEARS のみ。LR は定義未確認で再実行不能のため B* に含められない）。
同等性マージンは設定しない（v0.3）。
"""),
code("""
CL = []
for scope in scopes:
    t = APP[scope]
    for model, col in (("Single", "additive_single_applicable"), ("Regression", "additive_regression_estimable")):
        cs = t[(t.subgroup == "combo_seen2") & t[col]].condition_label.tolist()
        D = f"Additive-{model}[{scope}]"
        for cid, metric in (("C1", "pearson_delta"), ("C2", "pearson_de_delta")):
            d = SA[D][metric].reindex(cs)
            if "scGPT" not in AVAIL:
                CL.append({"claim_id": cid, "metric": metric, "subgroup": f"combo_seen2 ∩ {model}-applicable", "info_scope": scope,
                           "additive_model": f"Additive-{model}", "n_applicable": len(cs), "n_total_subgroup": int((t.subgroup == 'combo_seen2').sum()),
                           "n_total_test": len(test_conds), "M_additive": d.mean(), "verdict": "判定保留（scGPT 再現 run 実行待ち）",
                           "note": "additive value computed; scGPT/GEARS values on the same subset pending"})
                continue
            a = SA["scGPT"][metric].reindex(cs)
            b = SA["GEARS"][metric].reindex(cs) if "GEARS" in AVAIL else pd.Series(np.nan, index=cs)
            est, lo, hi, n = rba04.paired_bootstrap(a, d, CONFIG["bootstrap_n"])
            _, glo, ghi, _ = rba04.gene_cluster_bootstrap(a, d, CONFIG["bootstrap_n"])
            sig = "original_better" if lo > 0 else ("additive_better" if hi < 0 else "no_clear_difference")
            MD, MB = d.mean(), b.mean()
            verdict = {"original_better": ("優位性維持" if MD <= MB else "優位性縮小") if np.isfinite(MB) else "原著が有意に優位（B* 未再現のため維持/縮小は保留）", "additive_better": "逆転", "no_clear_difference": "明確な差なし"}[sig]
            CL.append({"claim_id": cid, "metric": metric, "subgroup": f"combo_seen2 ∩ {model}-applicable", "info_scope": scope,
                       "additive_model": f"Additive-{model}", "n_applicable": n, "n_total_subgroup": int((t.subgroup == 'combo_seen2').sum()), "n_total_test": len(test_conds),
                       "M_scGPT": a.mean(), "M_additive": MD, "M_GEARS(B*)": MB, "delta (M(A)-M(D))": est, "ci_low": lo, "ci_high": hi,
                       "ci_method": "paired bootstrap over test conditions (10k)", "gene_cluster_ci": f"[{glo:.3f}, {ghi:.3f}]",
                       "sig_direction": sig, "rank_reversal_point_estimate": bool(MD > a.mean()),
                       "equivalence_margin": "not set (v0.3)", "tost_result": "n/a",
                       "verdict": verdict + ("" if scope == "train" else "（感度解析）"),
                       "note": "pooled 116-condition claim cannot be evaluated for additive models (applicable only to combo_seen2)"})
CLAIMS += CL
claims = pd.DataFrame(CL); claims.round(3)
"""),
md("""
## 15. Limitations
- 原著は pooled（single+combo, 116 条件）の値のみを報告しており、加法モデルはその 12–16%（combo_seen2 の一部）にしか適用できない。加法比較は原著の主張そのもの（pooled）ではなく、その部分集合での比較である。
- 適用可能条件が 14（train）/ 18（train+val）件と少なく、split は 1 つ。CI は test 条件の標本変動のみを反映し、split 間変動を反映しない。
- LR ベースラインは定義不明で再実行していない。GEARS のハイパーパラメータは原著で未記載のため cell-gears 0.0.2 既定値。
- 学習時の 1,536 遺伝子ランダム抽出や AMP により run 間変動がある（seed 間 SD を §8 に記載）。
"""),
code("""
UNCONFIRMED += [
 {"item": "LR baseline definition", "reason": "main text paywalled; no code in Zenodo snapshot"},
 {"item": "GEARS hyperparameters / version used for Supp Table 6", "reason": "not described in SI; preprint v2 says same setting"},
 {"item": "number of runs / seeds behind Supp Table 6", "reason": "no SD reported"},
 {"item": "byte identity of public whole-human checkpoint with the run used in the paper", "reason": "only run name matches (args.json save_dir)"},
 {"item": "control-cell pairing (random, created at load) used by authors", "reason": "data_pyg/cell_graphs.pkl not published"},
]
"""),
md("## 16. Summary（保存）"),
code(tpl.cells[-1].source.replace("# save_outputs()", """save_outputs()
res.to_csv(RES_DIR / "baseline_audit_subset_values.tsv", sep="\\t", index=False)
rank.to_csv(RES_DIR / "baseline_audit_ranks.tsv", sep="\\t", index=False)
pd.DataFrame(SUBG).to_csv(RES_DIR / "subgroup_values.tsv", sep="\\t", index=False)
if len(tr): tr.to_csv(RES_DIR / "scgpt_val_trace.tsv", sep="\\t", index=False)
pd.concat({f"{k[0]}|{k[1]}": v for k, v in PERCOND.items()}).to_csv(RES_DIR / "per_condition_metrics.tsv", sep="\\t")
pd.concat(APP).to_csv(RES_DIR / "applicability_by_condition.tsv", sep="\\t")""")),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "rba-scgpt", "display_name": "rba-scgpt", "language": "python"}})
nbf.write(nb, f"{REPO}/notebooks/04_scGPT.ipynb")
print("written")
