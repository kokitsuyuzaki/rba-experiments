#!/usr/bin/env python
"""Phase 7 — 査読指摘 Mo-2 / Mo-3 / Mo-4 / M-7 の再集計（CPU のみ・読み取りのみ）。

docs/phase7/referee_review.md §6 B 表のうち、既存の中間生成物から再集計すれば足りる項目を
機械的に出し直す。新規の学習・推論は行わない。results/ 以下の既存ファイルは一切書き換えない。
出力はすべて results/phase7/ 以下。

  T1 (Mo-3) : No-Change 識別比を 指標 × subgroup × gene set × 集計統計量 ごとに再集計
              -> results/phase7/nochange_discrimination_by_slice.tsv
  T2 (Mo-2) : evaluation pack の棚卸し（4 ファイルの pack 一覧・pack 数・論文数）
              -> results/phase7/evaluation_pack_inventory.tsv
  T3 (Mo-4) : NaN -> 0 置換の影響の定量
              -> results/phase7/nan_to_zero_impact.tsv
  T5 (M-7)  : ベンチマーク設計の独立性クロス表と distinct 設計数
              -> results/phase7/benchmark_design_crosstab.tsv
                 results/phase7/benchmark_design_distinct_counts.tsv

実行: /data/conda/envs/rba-additive/bin/python -I scripts/phase7/denominator_recompute.py
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
MA = os.path.join(ROOT, "results/phase4/metric_audit")
NC = os.path.join(ROOT, "results/phase4/noise_ceiling")
LC = os.path.join(ROOT, "results/phase4/learning_curve")
OUT = os.path.join(ROOT, "results/phase7")
# results/phase5 は別エージェントが再実行しうるので scratchpad のコピーを読む（CLAUDE.md 指示）
P5COPY = "/tmp/claude-1000/s/183012991968/scratchpad/r2/phase5"
os.makedirs(OUT, exist_ok=True)

PAPER_OF_PACK = {
    "01_CPA": 1, "02_GEARS": 2, "03_AttentionPert": 3, "04_scGPT": 4, "05_scFoundation": 5,
    "06_GeneCompass": 6, "07_AIDO.Cell": 7, "08_Scouter": 8, "09_scLong": 9, "10_PertAdapt": 10,
    "11_TxPert": 11, "12_scLAMBDA": 12, "13_biolord": 13, "14_GenePert": 14,
    "14_GenePert_wessels": 14, "15_scGenePT": 15, "16_SC-MAMBA2": 16, "17_SAMS-VAE": 17,
}


# --------------------------------------------------------------------------------------
# T1 — Mo-3: No-Change 識別比のスライス別再提示
# --------------------------------------------------------------------------------------
def t1_nochange_slices() -> pd.DataFrame:
    """`nochange_discrimination.tsv.gz` の ratio を、スライスごとに min/median/max で出し直す。

    ratio の向きは尺度ごとに揃えられている（`ratio < 1` = target が No-Change より良い,
    `> 1` = No-Change のほうが良い）。検算:
      - 誤差系（mse / rmse / mse_delta / normalized_mse_nochange）: ratio = value_target / value_nochange
      - 相関系（pearson_raw / r2_raw ほか）                      : ratio = value_nochange / value_target
    `ratio_interpretable == False`（例: r2_delta のように符号が変わりうる量）は除外する。
    """
    d = pd.read_csv(os.path.join(MA, "nochange_discrimination.tsv.gz"), sep="\t")
    s = d[d.is_proposed_method & d.ratio_interpretable & d.ratio.notna()].copy()
    s["subgroup"] = s["subgroup"].astype(str)

    rows = []

    def add(metric, scope, label, gs, ag, sub):
        if len(sub) == 0:
            return
        r = sub.ratio.to_numpy(float)
        packs = sorted(sub["pack"].unique())
        rows.append(dict(
            metric=metric, subgroup_scope=scope, subgroup_label=label, gene_set=gs, agg_stat=ag,
            n_rows=len(sub), n_packs=sub["pack"].nunique(), n_papers=sub.paper_id.nunique(),
            ratio_min=float(r.min()), ratio_median=float(np.median(r)), ratio_max=float(r.max()),
            n_rows_ge_0_98=int((r >= 0.98).sum()), n_rows_ge_1_00=int((r >= 1.0).sum()),
            n_rows_lt_0_90=int((r < 0.90).sum()),
            packs=";".join(packs)))

    for metric, dm in s.groupby("metric"):
        for gs, dg in dm.groupby("gene_set"):
            for ag, da in dg.groupby("agg_stat"):
                add(metric, "pooled", "__pooled__", gs, ag, da[da.subgroup == "__pooled__"])
                own = da[(da.subgroup != "__pooled__") & (da.subgroup != "nan")]
                add(metric, "own_subgroups_all", "ALL_OWN_SUBGROUPS", gs, ag, own)
                for lab, dl in own.groupby("subgroup"):
                    add(metric, "own_subgroup_single", lab, gs, ag, dl)
                add(metric, "any", "POOLED+OWN", gs, ag,
                    da[da.subgroup != "nan"])

    T = pd.DataFrame(rows).sort_values(
        ["metric", "gene_set", "agg_stat", "subgroup_scope", "subgroup_label"])
    T.to_csv(os.path.join(OUT, "nochange_discrimination_by_slice.tsv"), sep="\t", index=False)
    return T


def t1_fig3b_check() -> pd.DataFrame:
    """Fig 3b 凡例「the ratio is at least 0.98 in all 13 packs」の検証。

    Fig 3b の作り方（scripts/phase6/make_figures.py L717-760）を再現する:
      metric=pearson_raw, gene_set=all, agg_stat=mean, 代表的な提案手法 1 つ,
      その論文自身の subgroup 全体の平均（無い場合 __pooled__）。
    """
    nc = pd.read_csv(os.path.join(MA, "nochange_discrimination.tsv.gz"), sep="\t")
    rep = {"01_CPA": "CPA", "02_GEARS": "GEARS", "03_AttentionPert": "AttentionPert",
           "04_scGPT": "scGPT", "05_scFoundation": "scFoundation", "07_AIDO.Cell": "AIDO.Cell",
           "08_Scouter": "Scouter", "12_scLAMBDA": "scLAMBDA", "13_biolord": "biolord",
           "14_GenePert": "GenePert_GPT-4", "15_scGenePT": "scGenePT_GO-all",
           "16_SC-MAMBA2": "SC-MAMBA2", "17_SAMS-VAE": "SAMS-VAE",
           # Fig 3b が落としている 14 番目の pack（14 GenePert の第 2 データセット）も検算する
           "14_GenePert_wessels": "GenePert_GPT-4"}
    sel = nc[(nc.metric == "pearson_raw") & (nc.gene_set == "all") & (nc.agg_stat == "mean")
             & nc.is_proposed_method]
    rows = []
    for pack, target in rep.items():
        s = sel[(sel["pack"] == pack) & (sel.target == target)]
        if len(s) == 0:
            continue
        sub = s[(s.subgroup != "__pooled__") & s.subgroup.notna()]
        if len(sub) > 0:
            vt, vn, agg, n = sub.value_target.mean(), sub.value_nochange.mean(), "mean over subgroups", len(sub)
        else:
            p = s[s.subgroup == "__pooled__"].iloc[0]
            vt, vn, agg, n = p.value_target, p.value_nochange, "__pooled__", 0
        rows.append(dict(pack=pack, in_fig3b=(pack != "14_GenePert_wessels"),
                         proposed_method=target, value_target=vt, value_nochange=vn,
                         ratio_nochange_over_target=vn / vt, aggregation=agg, n_subgroups=n))
    return pd.DataFrame(rows).sort_values("ratio_nochange_over_target", ascending=False)


# --------------------------------------------------------------------------------------
# T2 — Mo-2: evaluation pack の棚卸し
# --------------------------------------------------------------------------------------
def t2_pack_inventory() -> pd.DataFrame:
    nc = pd.read_csv(os.path.join(MA, "nochange_discrimination.tsv.gz"), sep="\t")
    rc = pd.read_csv(os.path.join(MA, "rank_changes.tsv.gz"), sep="\t")
    dg = pd.read_csv(os.path.join(MA, "degenerate_de_nochange_evidence.tsv"), sep="\t")
    ds = pd.read_csv(os.path.join(MA, "degenerate_de_scan.tsv"), sep="\t")
    nz = pd.read_csv(os.path.join(MA, "nan_to_zero_affected_methods.tsv"), sep="\t")
    mi = pd.read_csv(os.path.join(MA, "metric_inventory.tsv"), sep="\t", dtype=str)
    pm = pd.read_csv(os.path.join(MA, "primary_metric_mapping.tsv"), sep="\t")
    pc = pd.read_csv(os.path.join(MA, "pack_consistency_checks.tsv"), sep="\t")
    var = pd.read_csv(os.path.join(LC, "dataset_variants.tsv"), sep="\t")

    # 論文 -> 前処理版（dataset_variants.tsv の papers 列）
    pre = {}
    for _, r in var.iterrows():
        for p in str(r["papers"]).split(","):
            p = p.strip()
            if p:
                pre.setdefault(p, []).append(f"{r['variant_id']} [{r['dataset']}]")

    packs = sorted(set(nc["pack"]) | set(rc["pack"]) | set(dg["pack"]) | set(pc["pack"]))
    rows = []
    for pk in packs:
        pid = PAPER_OF_PACK[pk]
        pid2 = f"{pid:02d}"
        n = nc[nc["pack"] == pk]
        r = rc[rc["pack"] == pk]
        g = dg[dg["pack"] == pk]
        sc = ds[ds["pack"] == pk]
        methods_nc = sorted(set(n.target))
        methods_rc = sorted(set(r.method_1) | set(r.method_2))
        prop_nc = sorted(set(n.loc[n.is_proposed_method, "target"]))
        prop_dg = sorted(set(g.loc[g.is_proposed, "method"])) if len(g) else []
        subs = sorted(x for x in set(n.subgroup.astype(str)) if x not in ("__pooled__", "nan"))
        rows.append(dict(
            pack=pk, paper_id=pid2,
            dataset=("Wessels2023 (CaRPool-seq)" if pk.endswith("_wessels") else "Norman2019"),
            preprocessing_variant=";".join(pre.get(pid2, ["未確認"])),
            primary_metric_in_paper=(pm.loc[pm["pack"] == pk, "primary_metric_in_paper"].iloc[0]
                                     if (pm["pack"] == pk).any() else "未確認"),
            mapped_metric=(pm.loc[pm["pack"] == pk, "mapped_metric"].iloc[0]
                           if (pm["pack"] == pk).any() else "未確認"),
            mapped_gene_set=(pm.loc[pm["pack"] == pk, "mapped_gene_set"].iloc[0]
                             if (pm["pack"] == pk).any() else "未確認"),
            subgroup_labels=";".join(subs) if subs else "(pooled only)",
            n_subgroup_labels=len(subs),
            # ファイル別の在不在
            in_nochange_discrimination=len(n) > 0,
            in_rank_changes=len(r) > 0,
            in_degenerate_de_evidence=len(g) > 0,
            in_degenerate_de_scan=len(sc) > 0,
            in_nan_to_zero_affected=bool((nz["pack"] == pk).any()),
            in_metric_inventory=bool((mi.paper_id == pid2).any()),
            # 提案手法の有無
            has_proposed_in_nochange=len(prop_nc) > 0,
            proposed_methods_nochange=";".join(prop_nc) if prop_nc else "(none)",
            has_proposed_in_rank_changes=bool(
                set(prop_nc) & set(methods_rc)) if prop_nc else False,
            has_proposed_in_degenerate=len(prop_dg) > 0,
            n_methods_nochange=len(methods_nc), n_methods_rank_changes=len(methods_rc),
            methods_rank_changes=";".join(methods_rc),
            n_degenerate_conditions=(int(sc.loc[sc.de_key == "de20_idx", "n_degenerate"].iloc[0])
                                     if (sc.de_key == "de20_idx").any() else -1),
        ))
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(OUT, "evaluation_pack_inventory.tsv"), sep="\t", index=False)
    return T


# --------------------------------------------------------------------------------------
# T3 — Mo-4: NaN -> 0 置換の影響の定量
# --------------------------------------------------------------------------------------
def t3_nan_to_zero() -> pd.DataFrame:
    """置換あり/なしの差を、保存済みの値だけから出せるところまで出す。

    決定的な事実: GEARS 系の `if np.isnan(val): val = 0` は、すべて
    `if m == 'pearson'` / `if m != 'mse'` の分岐の内側にある
    （/data/conda/envs/rba-gears/lib/python3.10/site-packages/gears/inference.py の
      L85-91, L99-105, L211-223, L340-357, L465-477, L536-548, L554-566, L571-583,
      L587-600, L604-617）。MSE は `else` 分岐で計算され置換されない（L352-354）。
    GEARS Fig. 2f の分子・分母はどちらも `mse_top20_de_non_dropout`（MSE）なので、
    置換は Fig. 2f の正規化 MSE を動かしえない（差は厳密に 0）。
    """
    nz = pd.read_csv(os.path.join(MA, "nan_to_zero_affected_methods.tsv"), sep="\t")
    rows = []

    # (1) GEARS Fig. 2f（看板数値）: 置換の対象外。差は厳密に 0。
    fv = os.path.join(ROOT, "results/phase6/02_GEARS/final_values.json")
    import json
    with open(fv) as fh:
        FV = json.load(fh)
    for m, v in FV["final_values_normalized"].items():
        rows.append(dict(
            target="02_GEARS Fig.2f normalised MSE (combo_seen2, Additive-applicable subset)",
            method=m, metric="mse_top20_de_non_dropout / No-Perturb constant 0.647798",
            value_with_substitution=v, value_without_substitution=v, difference=0.0,
            computable="yes",
            basis=("gears/inference.py: the NaN->0 branch is gated on m=='pearson' / m!='mse' "
                   "(L85-91, L99-105, L211-223, L340-357, L465-477, L536-617); mse is computed "
                   "in the else branch (L352-354) and is never substituted. Numerator and "
                   "denominator of Fig.2f are both MSE, so the substitution cannot move it. "
                   "Values: results/phase6/02_GEARS/final_values.json"),
            note="影響は向きではなく機構の問題: この尺度には置換が作用しない"))

    # (2) top-20 DE Pearson-delta（置換が実際に作用する尺度）
    for _, r in nz.iterrows():
        wo = r["mean_excluding_nan"]
        rows.append(dict(
            target=f"{r['pack']} top-20 DE Pearson-delta (reference model)",
            method=r["method"],
            metric="pearson_delta on top-20 DE genes, mean over conditions",
            value_with_substitution=float(r["mean_with_nan_as_zero"]),
            value_without_substitution=(float(wo) if pd.notna(wo) else np.nan),
            difference=np.nan,
            computable="no (undefined without substitution)",
            basis=("results/phase4/metric_audit/nan_to_zero_affected_methods.tsv: "
                   f"n_nan = {int(r['n_nan'])} of n_conditions = {int(r['n_conditions'])} "
                   "(= 100%), so excluding NaN leaves no condition to average"),
            note=("置換は『定義不能』を 0.0 に変える。『置換なし』の値は数として存在しないので "
                  "差を作れない。対象は参照モデル（No-Change / No-Perturb / Ctrl）のみ")))

    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(OUT, "nan_to_zero_impact.tsv"), sep="\t", index=False)
    return T


# --------------------------------------------------------------------------------------
# T5 — M-7: ベンチマーク設計の独立性クロス表
# --------------------------------------------------------------------------------------
# 分割生成コード/版は docs/audits/*.md から人手で転記した（行番号を出典列に記録）。
# 推測はしない。確認できないものは「未確認」。
SPLIT_GEN = {
    "01": ("CPA author notebook `Norman19.ipynb` cell 49 -> h5ad obs split2-14 columns "
           "(unseeded shuffle, not regenerable); inner train/test by "
           "sklearn train_test_split(test_size=0.2, random_state=42)",
           "author-specific (not GEARS)", "docs/audits/01_CPA.md L40-41"),
    "02": ("cell-gears 0.1.1 `PertData.prepare_split('simulation', seed)`, "
           "train_gene_set_size=0.75, combo_seen2_train_frac=0.75",
           "GEARS DataSplitter", "docs/audits/02_GEARS.md L50"),
    "03": ("bundled `DataSplitter` (GEARS 0.0.x lineage, no GO filter) via "
           "`PertData.prepare_split('simulation', seed=split)`",
           "GEARS DataSplitter", "docs/audits/03_AttentionPert.md L52-53"),
    "04": ("cell-gears 0.0.2 `PertData.prepare_split('simulation', seed=1)` (no GO filter)",
           "GEARS DataSplitter", "docs/audits/04_scGPT.md L13, L38"),
    "05": ("scFoundation fork's bundled `DataSplitter` (fork gears version.py 0.0.2 + mods), "
           "GO-filtered load() path",
           "GEARS DataSplitter", "docs/audits/05_scFoundation.md L54, L154"),
    "06": ("bundled `geares` package (version.py 0.0.3, modified) "
           "`prepare_split('simulation', seed=1)`",
           "GEARS DataSplitter", "docs/audits/06_GeneCompass.md L72-73"),
    "07": ("scFoundation GEARS fork `DataSplitter` (version.py 0.0.2 + mods), load() path "
           "with GO filter",
           "GEARS DataSplitter", "docs/audits/07_AIDO.Cell.md L26, L49"),
    "08": ("Scouter's own `subgroup()` splitter (primary); GEARS simulation split "
           "(cell-gears 0.1.2, GO-filtered) only as an additional analysis",
           "author-specific (not GEARS)", "docs/audits/08_Scouter.md L39-40"),
    "09": ("bundled fork `GEARS/gears_reduce` (version.py 0.0.2, no GO filter) "
           "`prepare_split('simulation', seed)`",
           "GEARS DataSplitter", "docs/audits/09_scLong.md L24, L41"),
    "10": ("official `gears/data_utils.py` `DataSplitter.split_data` "
           "(train_gene_set_size=0.75 argparse default)",
           "GEARS DataSplitter", "docs/audits/10_PertAdapt.md L43"),
    "11": ("cell-gears 0.1.2 `PertData.prepare_split('simulation', seed)`; "
           "set2conditions / subgroup dicts read as-is",
           "GEARS DataSplitter", "docs/audits/11_TxPert.md L39"),
    "12": ("`sclambda.utils.data_split(adata, seed)` (author re-implementation of the "
           "GEARS-style simulation split, 0.75/0.75, 0.9/0.9 for val)",
           "author re-implementation of GEARS scheme", "docs/audits/12_scLAMBDA.md L47"),
    "13": ("GEARS git aa1e003 `PertData.prepare_split('simulation', seed=1..5)`",
           "GEARS DataSplitter", "docs/audits/13_biolord.md L34, L57"),
    "14": ("`sklearn.model_selection.KFold(n_splits=5, shuffle=True, random_state=2024)` over "
           "`adata.obs['condition'].unique()` (run_kfold_experiments L500-510)",
           "author-specific (not GEARS)", "docs/audits/14_GenePert.md L32"),
    "15": ("cell-gears 0.0.2 `PertData.prepare_split('simulation', seed=1)` (no GO filter)",
           "GEARS DataSplitter", "docs/audits/15_scGenePT.md L51"),
    "16": ("cell-gears 0.0.2 `PertData.prepare_split('simulation', seed=1)` (no GO filter)",
           "GEARS DataSplitter", "docs/audits/16_SC-MAMBA2.md L48"),
    "17": ("`NormanOODCombinationDataModule._get_split_labels` (data_module.py L268-336), "
           "frac_combinations_test=0.25, split_seed 0-4 x f in {0,.25,.5,.75,1}",
           "author-specific (not GEARS)", "docs/audits/17_SAMS-VAE.md L58, L62"),
}


def t5_design_crosstab():
    var = pd.read_csv(os.path.join(LC, "dataset_variants.tsv"), sep="\t")
    pm = pd.read_csv(os.path.join(MA, "primary_metric_mapping.tsv"), sep="\t")
    mi = pd.read_csv(os.path.join(MA, "metric_inventory.tsv"), sep="\t", dtype=str)
    oi = pd.read_csv(os.path.join(MA, "official_metric_impls.tsv"), sep="\t", dtype=str)
    nzi = pd.read_csv(os.path.join(MA, "nan_to_zero_implementations.tsv"), sep="\t")
    nc = pd.read_csv(os.path.join(MA, "nochange_discrimination.tsv.gz"), sep="\t")
    reg = pd.read_csv(os.path.join(ROOT, "docs/audit_registry.tsv"), sep="\t", dtype=str)

    # 論文 -> 前処理版。主データ（role == "primary"、論文ごとに 1 つ）と、
    # 比較手法用・第 2 データセットを含む全体を分けて持つ。
    inv = pd.read_csv(os.path.join(LC, "dataset_inventory.tsv"), sep="\t", dtype=str)
    prim = inv[inv.role == "primary"].drop_duplicates("paper_id").set_index("paper_id")
    pre, grp = {}, {}
    for _, r in var.iterrows():
        for p in str(r["papers"]).split(","):
            p = p.strip()
            if p:
                pre.setdefault(p, []).append(str(r["variant_id"]))
                grp.setdefault(p, []).append(str(r["content_group"]))

    rows = []
    for _, r in reg.iterrows():
        pid = str(r["id"]).zfill(2)
        packs = [pk for pk, v in PAPER_OF_PACK.items() if f"{v:02d}" == pid]
        subs = sorted(x for x in set(nc[nc["pack"].isin(packs)].subgroup.astype(str))
                      if x not in ("__pooled__", "nan"))
        pmr = pm[pm["pack"].isin(packs)]
        # 主要尺度の公式実装（importable=True の行のうち、主要尺度を含むもの）
        impl = oi[(oi.paper_id == pid) & (oi.importable == "True")]
        impl_mod = sorted({os.path.basename(str(m)) for m in impl.module_path.dropna()})
        impl_call = sorted({str(c).split("(")[0].strip() for c in impl["callable"].dropna()})
        nsub = int(nzi.loc[nzi.paper_id.astype(str).str.zfill(2) == pid,
                           "n_nan_to_zero"].sum())
        gen, genfam, gensrc = SPLIT_GEN[pid]
        rows.append(dict(
            paper_id=pid, method=r["method"],
            preprocessing_variant_primary=(str(prim.loc[pid, "variant_id"])
                                           if pid in prim.index else "未確認"),
            preprocessing_content_group=(str(prim.loc[pid, "content_group"])
                                         if pid in prim.index else "未確認"),
            preprocessing_variants_all=";".join(sorted(set(pre.get(pid, ["未確認"])))),
            preprocessing_content_groups_all=";".join(sorted(set(grp.get(pid, ["未確認"])))),
            split_generator_code_version=gen,
            split_generator_family=genfam,
            split_generator_source=gensrc,
            split_scheme_registry=str(r["split"]),
            subgroup_definition=(";".join(subs) if subs else
                                 ("no seen0/1/2 subgroups (author-specific split)"
                                  if pid in ("17", "14") else "(pooled only / 未確認)")),
            primary_metric_in_paper=(pmr.primary_metric_in_paper.iloc[0] if len(pmr) else "未確認"),
            primary_metric_mapped=(";".join(sorted(set(pmr.mapped_metric))) if len(pmr) else "未確認"),
            primary_metric_gene_set=(";".join(sorted(set(pmr.mapped_gene_set))) if len(pmr) else "未確認"),
            eval_impl_modules=";".join(impl_mod) if impl_mod else "(none importable)",
            eval_impl_callables=";".join(impl_call) if impl_call else "(none importable)",
            eval_impl_is_gears_inference=any("inference.py" in m for m in impl_mod),
            n_nan_to_zero_sites=nsub,
            has_nan_to_zero=nsub > 0,
        ))
    X = pd.DataFrame(rows)
    X.to_csv(os.path.join(OUT, "benchmark_design_crosstab.tsv"), sep="\t", index=False)

    # ---- distinct 設計数 -------------------------------------------------------------
    def nuniq(cols):
        return int(X[list(cols)].astype(str).drop_duplicates().shape[0])

    design_cols = ["preprocessing_content_group", "split_generator_family",
                   "primary_metric_mapped"]
    design_groups = (X.groupby(design_cols).paper_id
                     .apply(lambda s: "+".join(sorted(s))).reset_index())
    design_members = " | ".join(
        f"({r[0]}, {r[1]}, {r[2]}) = {r[3]}" for r in design_groups.itertuples(index=False))
    design_groups.to_csv(os.path.join(OUT, "benchmark_design_distinct_groups.tsv"),
                         sep="\t", index=False)

    # (preprocessing, split-generator, primary metric) の distinct 組合せ数。
    # 粒度を 2 つ出す（査読者が求めた「1 つの数値」は coarse を使う）。
    counts = [
        dict(definition="papers in the cohort", granularity="-", n=len(X),
             members=";".join(X.paper_id)),
        dict(definition="distinct primary experiments (datasets)", granularity="-",
             n=X.query("paper_id != '14'").assign(d="Norman2019").d.nunique() + 0,
             members="Norman2019 (17/17 as the primary dataset); Wessels2023 only as an "
                     "additional analysis for 14 GenePert"),
        dict(definition="distinct preprocessing variants of the primary data (files)",
             granularity="file",
             n=X.preprocessing_variant_primary.nunique(),
             members=";".join(sorted(set(X.preprocessing_variant_primary)))),
        dict(definition="distinct preprocessing content groups of the primary data",
             granularity="content (barcodes / nnz / X-sum matched)",
             n=X.preprocessing_content_group.nunique(),
             members=";".join(sorted(set(X.preprocessing_content_group)))),
        dict(definition="distinct split-generator families", granularity="coarse",
             n=X.split_generator_family.nunique(),
             members=";".join(sorted(set(X.split_generator_family)))),
        dict(definition="distinct split-generator code+version strings", granularity="fine",
             n=X.split_generator_code_version.nunique(), members="(see crosstab)"),
        dict(definition="distinct mapped primary metrics", granularity="metric family",
             n=X.primary_metric_mapped.nunique(),
             members=";".join(sorted(set(X.primary_metric_mapped)))),
        dict(definition="distinct (mapped primary metric, gene set)", granularity="metric family",
             n=nuniq(["primary_metric_mapped", "primary_metric_gene_set"]), members=""),
        dict(definition="**distinct (preprocessing content group, split-generator family, "
                        "mapped primary metric)**", granularity="coarse",
             n=nuniq(design_cols), members=design_members),
        dict(definition="distinct (preprocessing content group, split-generator code+version, "
                        "mapped primary metric + gene set)", granularity="fine",
             n=nuniq(["preprocessing_content_group", "split_generator_code_version",
                      "primary_metric_mapped", "primary_metric_gene_set"]), members=""),
        dict(definition="papers whose official evaluation code is gears/inference.py",
             granularity="-", n=int(X.eval_impl_is_gears_inference.sum()),
             members=";".join(X.loc[X.eval_impl_is_gears_inference, "paper_id"])),
        dict(definition="papers containing the GEARS-lineage NaN->0 substitution",
             granularity="-", n=int(X.has_nan_to_zero.sum()),
             members=";".join(X.loc[X.has_nan_to_zero, "paper_id"])),
    ]
    C = pd.DataFrame(counts)
    C.to_csv(os.path.join(OUT, "benchmark_design_distinct_counts.tsv"), sep="\t", index=False)
    return X, C


# --------------------------------------------------------------------------------------
def main():
    pd.set_option("display.width", 220)
    print("=== T1: No-Change discrimination ratio by slice ===")
    T1 = t1_nochange_slices()
    key = T1[(T1.metric.isin(["pearson_raw", "r2_raw"]))]
    print(key[["metric", "subgroup_scope", "gene_set", "agg_stat", "n_rows", "n_packs",
               "n_papers", "ratio_min", "ratio_median", "ratio_max"]]
          .query("subgroup_scope in ['pooled','own_subgroups_all']").to_string(index=False))
    print("\n--- Fig 3b recipe check ---")
    F = t1_fig3b_check()
    print(F.to_string(index=False))
    print("min ratio among the 13 Fig-3b packs:",
          F.loc[F.in_fig3b, "ratio_nochange_over_target"].min())
    print("min ratio including 14_GenePert_wessels:",
          F.ratio_nochange_over_target.min())

    print("\n=== T2: evaluation pack inventory ===")
    T2 = t2_pack_inventory()
    print(T2[["pack", "paper_id", "dataset", "in_nochange_discrimination", "in_rank_changes",
              "in_degenerate_de_evidence", "in_nan_to_zero_affected",
              "has_proposed_in_nochange", "n_methods_rank_changes",
              "n_degenerate_conditions"]].to_string(index=False))
    for col in ["in_nochange_discrimination", "in_rank_changes", "in_degenerate_de_evidence",
                "in_degenerate_de_scan", "in_nan_to_zero_affected"]:
        s = T2[T2[col]]
        print(f"{col}: {len(s)} packs / {s.paper_id.nunique()} papers")
    s = T2[T2.has_proposed_in_nochange]
    print(f"packs containing the study's own method: {len(s)} packs / {s.paper_id.nunique()} papers")

    print("\n=== T3: NaN->0 impact ===")
    T3 = t3_nan_to_zero()
    print(T3[["target", "method", "value_with_substitution", "value_without_substitution",
              "difference", "computable"]].to_string(index=False))

    print("\n=== T5: benchmark design crosstab ===")
    X, C = t5_design_crosstab()
    print(X[["paper_id", "method", "preprocessing_content_group", "split_generator_family",
             "primary_metric_mapped", "primary_metric_gene_set",
             "eval_impl_is_gears_inference", "n_nan_to_zero_sites"]].to_string(index=False))
    print()
    print(C[["definition", "granularity", "n"]].to_string(index=False))


if __name__ == "__main__":
    main()
