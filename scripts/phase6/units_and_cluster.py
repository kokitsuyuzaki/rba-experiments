"""Phase 6 §3.3 (1)(2): 非加法的効果の予測性能の「単位」を分離し、組合せ単位の感度解析を行う。

読み取り専用。Phase 4C の `results/phase4/nonadditive/model_eps_percondition.tsv.gz` のみを入力とし、
Phase 2/3/4/5 の出力は一切書き換えない。出力は results/phase6/nonadditive/ 以下。

用語:
- 変種 (variant)  : `method` 列の 1 値。Phase 4C §6.2 の表の 1 行に対応する。
- 実行 (run)      : `run_id` 列の 1 値。分割 × 学習 seed（または公開 checkpoint）の 1 本。
- 条件 (condition): 正準化された二重摂動ラベル（`A+B`）。複数の変種・分割で重複して現れる。

使い方: OMP_NUM_THREADS=1 ... python -I scripts/phase6/units_and_cluster.py
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
SRC = os.path.join(ROOT, "results/phase4/nonadditive/model_eps_percondition.tsv.gz")
OUT = os.path.join(ROOT, "results/phase6/nonadditive")
os.makedirs(OUT, exist_ok=True)
RNG_SEED = 20261227
NBOOT = 10000

# Phase 4C §6.2 の 14 変種（原著手法のみ。BASE/参照モデルは除く）と、その素性。
# algorithm: 変種の背後にある手法（アルゴリズム）。GEARS と scGPT は 2 つの論文に重複して現れる。
VARIANT_META = {
    "GEARS": dict(paper="02", algorithm="GEARS", variant_axis="-",
                  provenance="02 の再学習", n_splits=5, runs_per_split=1, seed_axis="分割ごとに 1 run"),
    "AttentionPert": dict(paper="03", algorithm="AttentionPert", variant_axis="-",
                          provenance="03 の再学習", n_splits=5, runs_per_split=5, seed_axis="学習 seed 5 本/分割"),
    "scGPT": dict(paper="04", algorithm="scGPT", variant_axis="-",
                  provenance="04 の再学習", n_splits=1, runs_per_split=3, seed_axis="学習 seed 3 本"),
    "GEARS (retrained in 04 env)": dict(paper="04", algorithm="GEARS", variant_axis="-",
                                        provenance="04 環境での GEARS 再学習", n_splits=1, runs_per_split=3,
                                        seed_axis="学習 seed 3 本"),
    "Scouter (genept_v1)": dict(paper="08", algorithm="Scouter", variant_axis="遺伝子埋め込み=GenePT v1",
                                provenance="08 の再学習", n_splits=5, runs_per_split=1, seed_axis="分割ごとに 1 run"),
    "Scouter (scelmo)": dict(paper="08", algorithm="Scouter", variant_axis="遺伝子埋め込み=scELMo",
                             provenance="08 の再学習", n_splits=5, runs_per_split=1, seed_axis="分割ごとに 1 run"),
    "biolord": dict(paper="13", algorithm="biolord", variant_axis="-",
                    provenance="13 の再学習", n_splits=5, runs_per_split=3, seed_axis="学習 seed 3 本/分割"),
    "15 scgenept_go_all_gpt_concat": dict(paper="15", algorithm="scGenePT", variant_axis="注釈=GO all",
                                          provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1,
                                          seed_axis="公開 ckpt 1 本"),
    "15 scgenept_go_c_gpt_concat": dict(paper="15", algorithm="scGenePT", variant_axis="注釈=GO CC",
                                        provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1,
                                        seed_axis="公開 ckpt 1 本"),
    "15 scgenept_go_f_gpt_concat": dict(paper="15", algorithm="scGenePT", variant_axis="注釈=GO MF",
                                        provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1,
                                        seed_axis="公開 ckpt 1 本"),
    "15 scgenept_go_p_gpt_concat": dict(paper="15", algorithm="scGenePT", variant_axis="注釈=GO BP",
                                        provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1,
                                        seed_axis="公開 ckpt 1 本"),
    "15 scgenept_ncbi+uniprot_gpt": dict(paper="15", algorithm="scGenePT", variant_axis="注釈=NCBI+UniProt",
                                         provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1,
                                         seed_axis="公開 ckpt 1 本"),
    "15 scgpt": dict(paper="15", algorithm="scGPT", variant_axis="15 の比較手法として配布された ckpt",
                     provenance="公開 checkpoint (seed42)", n_splits=1, runs_per_split=1, seed_axis="公開 ckpt 1 本"),
    "SC-MAMBA2": dict(paper="16", algorithm="SC-MAMBA2", variant_axis="-",
                      provenance="16 の再学習", n_splits=1, runs_per_split=3, seed_axis="学習 seed 3 本"),
}
VARIANTS = list(VARIANT_META)
REFS = ["Additive-Single", "Additive-Regression", "REF_Additive-Scaled (diagnostic)", "No-Change (reference)"]


def boot_ci(vals, n=NBOOT, seed=RNG_SEED, stat=np.mean):
    """Phase 4C と同じ素朴な（行単位の）ブートストラップ。"""
    x = np.asarray(vals, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return np.nan, np.nan, np.nan, len(x)
    rng = np.random.default_rng(seed)
    bs = np.array([stat(x[rng.integers(0, len(x), len(x))]) for _ in range(n)])
    return float(stat(x)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), len(x)


def cluster_boot_ci(df, col, cluster="condition", n=NBOOT, seed=RNG_SEED):
    """組合せ（条件）をクラスタとした非パラメトリック・クラスタブートストラップ。

    クラスタを復元抽出し、選ばれたクラスタの**全行**を使って平均を取る。
    同じ摂動組合せが複数の分割・seed・変種で繰り返し評価されていることによる
    見かけの標本サイズの水増しを取り除く。
    """
    g = [v[col].to_numpy(float) for _, v in df.groupby(cluster, sort=True)]
    g = [a[np.isfinite(a)] for a in g]
    g = [a for a in g if len(a)]
    if len(g) < 2:
        return np.nan, np.nan, np.nan, len(g)
    allv = np.concatenate(g)
    rng = np.random.default_rng(seed)
    k = len(g)
    bs = np.empty(n)
    for i in range(n):
        idx = rng.integers(0, k, k)
        bs[i] = np.concatenate([g[j] for j in idx]).mean()
    return float(allv.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), k


def main():
    d = pd.read_csv(SRC, sep="\t")
    applic = d.query("n_singles_in_train == 2").copy()
    orig = applic[applic.method.isin(VARIANTS)].copy()

    # ---------- (1-a) 変種ごとの単位の内訳 ----------
    rows = []
    for v in VARIANTS:
        g = orig[orig.method == v]
        m = VARIANT_META[v]
        naive = boot_ci(g.eps_r2)
        clus = cluster_boot_ci(g, "eps_r2")
        rows.append(dict(
            variant=v, paper=m["paper"], algorithm=m["algorithm"], variant_axis=m["variant_axis"],
            provenance=m["provenance"], n_splits=m["n_splits"], runs_per_split=m["runs_per_split"],
            seed_axis=m["seed_axis"], n_runs=g.run_id.nunique(), n_split_ids=g.split_id.nunique(),
            n_rows=len(g), n_unique_conditions=g.condition.nunique(),
            rows_per_condition=round(len(g) / max(g.condition.nunique(), 1), 2),
            eps_r2_mean=naive[0], eps_r2_lo_naive=naive[1], eps_r2_hi_naive=naive[2],
            eps_r2_lo_cluster=clus[1], eps_r2_hi_cluster=clus[2],
            n_clusters=clus[3],
            ci_naive_below0="yes" if naive[2] < 0 else "no",
            ci_cluster_below0="yes" if clus[2] < 0 else "no",
        ))
    t1 = pd.DataFrame(rows).sort_values("eps_r2_mean", ascending=False)
    t1.to_csv(f"{OUT}/t1_variant_units_and_cluster_ci.tsv", sep="\t", index=False)

    # 参照モデルも同じ 2 種類の CI を出す（判定の対称性のため）
    rrows = []
    for v in REFS:
        g = applic[applic.method == v]
        if not len(g):
            continue
        naive = boot_ci(g.eps_r2)
        clus = cluster_boot_ci(g, "eps_r2")
        rrows.append(dict(reference_model=v, n_rows=len(g), n_unique_conditions=g.condition.nunique(),
                          eps_r2_mean=naive[0], eps_r2_lo_naive=naive[1], eps_r2_hi_naive=naive[2],
                          eps_r2_lo_cluster=clus[1], eps_r2_hi_cluster=clus[2], n_clusters=clus[3]))
    pd.DataFrame(rrows).to_csv(f"{OUT}/t2_reference_models_cluster_ci.tsv", sep="\t", index=False)

    # ---------- (1-b) 5 つの単位の階層 ----------
    uniq_cond = sorted(orig.condition.unique())
    genes_in_combos = sorted({g for c in uniq_cond for g in c.split("+")})
    hier = [
        dict(unit="手法・モデル変種 (variant)", count=len(VARIANTS),
             note="Phase 4C §6.2 の表の行数。同一論文の複数変種を含む（08 Scouter 2, 15 scGenePT 5 + scGPT 1）"),
        dict(unit="背後のアルゴリズム (algorithm)", count=orig.method.map(lambda m: VARIANT_META[m]["algorithm"]).nunique(),
             note="GEARS は 02 と 04 環境の 2 変種、scGPT は 04 と 15 公開 ckpt の 2 変種で重複する"),
        dict(unit="独立した論文 (paper)", count=orig.method.map(lambda m: VARIANT_META[m]["paper"]).nunique(),
             note="02, 03, 04, 08, 13, 15, 16。監査コホート 17 本のうち 7 本"),
        dict(unit="独立したデータセット (experiment)", count=1,
             note="Norman2019 (K562 CRISPRa) のみ。前処理違いを独立と数えない（CLAUDE.md §4 / brief §11）"),
        dict(unit="前処理版", count=orig.method.map(lambda m: VARIANT_META[m]["paper"]).nunique() and 1,
             note="本集計はすべて GEARS 版 Norman の 5,045 遺伝子空間 1 種類で行っている（Phase 4C §6.7）"),
        dict(unit="ユニークな摂動組合せ (condition)", count=len(uniq_cond),
             note="14 変種の評価条件の和集合。Norman の分解可能な 131 組合せのうちこの割合"),
        dict(unit="組合せに現れる遺伝子", count=len(genes_in_combos), note="上記組合せを構成する遺伝子の和集合"),
        dict(unit="手法×条件の行数 (rows)", count=len(orig),
             note="Phase 4C §6.2 の n 列の合計。**独立標本数ではない**"),
        dict(unit="実行 (run = 分割 × 学習 seed / ckpt)", count=orig.run_id.nunique(), note="14 変種ぶんの合計"),
        dict(unit="分割 (split_id)", count=orig.split_id.nunique(),
             note="論文ごとに別の cell-gears 分割ファイル。論文間で同名でも中身が異なる（CLAUDE.md §4）"),
    ]
    t3 = pd.DataFrame(hier)
    t3["denominator_note"] = "この表の数は互いに別の分母である。一つの割合にまとめない"
    t3.to_csv(f"{OUT}/t3_unit_hierarchy.tsv", sep="\t", index=False)

    # ---------- (2-a) 組合せ単位の集計 ----------
    recs = []
    for c, g in orig.groupby("condition"):
        sse = g.mse_model.to_numpy(float)
        sst = g.mse_zero_eps.to_numpy(float)
        recs.append(dict(
            condition=c,
            n_variants=g.method.nunique(), n_papers=g.paper.nunique(), n_rows=len(g),
            n_runs=g.run_id.nunique(), n_splits=g.split_id.nunique(),
            eps_obs_l2=float(g.eps_obs_l2.iloc[0]),
            frac_variants_eps_r2_gt0=float(g.groupby("method").eps_r2.mean().gt(0).mean()),
            n_variants_eps_r2_gt0=int(g.groupby("method").eps_r2.mean().gt(0).sum()),
            frac_rows_eps_r2_gt0=float((g.eps_r2 > 0).mean()),
            eps_r2_mean_over_rows=float(g.eps_r2.mean()),
            eps_r2_mean_over_variants=float(g.groupby("method").eps_r2.mean().mean()),
            eps_r2_pooled=float(1.0 - sse.sum() / sst.sum()) if sst.sum() > 0 else np.nan,
            eps_r2_best_variant=float(g.groupby("method").eps_r2.mean().max()),
            best_variant=str(g.groupby("method").eps_r2.mean().idxmax()),
        ))
    t4 = pd.DataFrame(recs).sort_values("eps_r2_mean_over_variants", ascending=False)
    t4.to_csv(f"{OUT}/t4_per_condition_summary.tsv", sep="\t", index=False)

    # 組合せ単位の全体統計（条件を 1 票とする）
    cond_stat = {}
    for col in ["eps_r2_mean_over_variants", "frac_variants_eps_r2_gt0", "eps_r2_pooled"]:
        m, lo, hi, n = boot_ci(t4[col])
        cond_stat[col] = dict(mean=m, lo=lo, hi=hi, n_conditions=n,
                              median=float(t4[col].median()))
    with open(f"{OUT}/t5_condition_level_overall.json", "w") as fh:
        json.dump(dict(
            n_unique_conditions=len(t4),
            n_conditions_with_any_variant_positive=int((t4.n_variants_eps_r2_gt0 > 0).sum()),
            n_conditions_with_majority_positive=int((t4.frac_variants_eps_r2_gt0 > 0.5).sum()),
            n_conditions_all_variants_positive=int((t4.frac_variants_eps_r2_gt0 == 1.0).sum()),
            bootstrap_over_conditions=cond_stat), fh, ensure_ascii=False, indent=1)

    # ---------- (2-b) 影響の大きい組合せの除外感度（変種ごとに leave-one-condition-out）----------
    loo = []
    for v in VARIANTS:
        g = orig[orig.method == v]
        base = g.eps_r2.mean()
        for c in sorted(g.condition.unique()):
            sub = g[g.condition != c]
            loo.append(dict(variant=v, dropped_condition=c, n_rows_dropped=int((g.condition == c).sum()),
                            eps_r2_mean_full=base, eps_r2_mean_without=float(sub.eps_r2.mean()),
                            delta=float(sub.eps_r2.mean() - base)))
    t6 = pd.DataFrame(loo)
    t6["abs_delta"] = t6.delta.abs()
    t6.sort_values("abs_delta", ascending=False).to_csv(f"{OUT}/t6_leave_one_condition_out.tsv",
                                                        sep="\t", index=False)

    # 最も影響の大きい条件を 1 / 5 / 10 件落としたときに CI の符号が変わるか
    drop_rows = []
    infl = (t6.groupby("dropped_condition").abs_delta.mean().sort_values(ascending=False))
    for k in (0, 1, 5, 10):
        drop = set(infl.index[:k])
        sub = orig[~orig.condition.isin(drop)]
        for v in VARIANTS:
            gg = sub[sub.method == v]
            if gg.condition.nunique() < 2:
                drop_rows.append(dict(n_dropped=k, variant=v, n_rows=len(gg), eps_r2_mean=np.nan,
                                      lo=np.nan, hi=np.nan, ci_below0="判定不能(条件 2 件未満)"))
                continue
            m, lo, hi, _ = cluster_boot_ci(gg, "eps_r2")
            drop_rows.append(dict(n_dropped=k, variant=v, n_rows=len(gg), eps_r2_mean=m, lo=lo, hi=hi,
                                  ci_below0="yes" if hi < 0 else "no"))
    pd.DataFrame(drop_rows).to_csv(f"{OUT}/t7_drop_influential_conditions.tsv", sep="\t", index=False)

    # ---------- 探索: ε R² が正の 手法×条件 ----------
    pos = orig[orig.eps_r2 > 0].copy()
    pos_sum = (pos.groupby(["paper", "method"])
               .agg(n_rows_positive=("eps_r2", "size"), n_cond_positive=("condition", "nunique"),
                    max_eps_r2=("eps_r2", "max"), median_positive=("eps_r2", "median"))
               .reset_index())
    tot = orig.groupby(["paper", "method"]).agg(n_rows=("eps_r2", "size"),
                                                n_cond=("condition", "nunique")).reset_index()
    pos_sum = tot.merge(pos_sum, on=["paper", "method"], how="left").fillna(0)
    pos_sum.to_csv(f"{OUT}/t8_positive_eps_r2_search.tsv", sep="\t", index=False)
    pos.sort_values("eps_r2", ascending=False).head(60)[
        ["paper", "method", "run_id", "split_id", "condition", "eps_r2", "eps_pearson",
         "eps_mag_ratio", "eps_obs_l2"]].to_csv(f"{OUT}/t9_top_positive_rows.tsv", sep="\t", index=False)

    print("wrote", OUT)
    print(t1[["variant", "paper", "n_rows", "n_unique_conditions", "eps_r2_mean",
              "eps_r2_hi_naive", "eps_r2_hi_cluster", "ci_cluster_below0"]].to_string(index=False))
    print(json.dumps(cond_stat, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
