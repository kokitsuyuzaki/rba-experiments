#!/usr/bin/env python
"""Phase 7 T4 (査読指摘 Mo-7) — 事後探索の陽性数に対する帰無期待値（CPU のみ・読み取りのみ）。

原稿 Results 5 の探索的な陽性数
  (i) 「76 of 5,045 genes に正の pooled ε R²」
  (ii) 「113 組合せ中 22（実測は 23）で少なくとも 1 変種が正」
  (iii) 「14 変種中 13 が少なくとも 1 条件で正」
に対して、偶然ならいくつ陽性になるかを **条件スワップ帰無**（condition-swap null）で出す。

帰無の作り方（Supplementary Methods S9.3 が言及する condition-swap null と同じ発想。
ただし S9.3 で既計算・保存されているのは `eps_pearson_permnull_mean` という
**手法ごとのスカラー 1 個（相関、20 反復の平均）** だけで、遺伝子別・組合せ別の走査には使えない。
そこで同じ予測ファイルから走査と同じ単位で作り直す）:

  各 手法変種 v について、評価行（split × 条件）の予測残差 ε̂ はそのままに、
  比較相手の観測残差を **別の条件のもの** に入れ替える（derangement）。
    SSE_null[g] = Σ (ε̂_c[g] − ε_obs[π(c)][g])²,  SST_null[g] = Σ ε_obs[π(c)][g]²
  これを B 回繰り返し、観測と同じ走査（遺伝子別 pooled R² > 0 の遺伝子数、
  手法×条件の eps_r2 > 0 の行数、少なくとも 1 変種が正の条件数）を数える。

評価対象の 手法×条件 は scripts/phase6/gene_unit.py と厳密に同じ
（`model_eps_percondition.tsv.gz` の `n_singles_in_train == 2` かつ VARIANTS に含まれる行）。
予測の読み込みは gene_unit.py の `pred_loader` をそのまま再利用する（読み取りのみ）。

出力: results/phase7/posthoc_positive_null_expectation.tsv
実行: /data/conda/envs/rba-additive/bin/python -I scripts/phase7/posthoc_null_expectation.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
sys.path.insert(0, os.path.join(ROOT, "scripts", "phase6"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import gene_unit as GU  # noqa: E402  (module-level load は読み取りのみ)

OUT = os.path.join(ROOT, "results/phase7")
NBOOT = 200
SEED = 20261227
os.makedirs(OUT, exist_ok=True)


def build_residuals():
    """手法変種ごとに (条件ラベル配列, ε_obs 行列, ε̂ 行列) を作る。"""
    d = pd.read_csv(GU.SRC, sep="\t")
    applic = d.query("n_singles_in_train == 2")
    applic = applic[applic.method.isin(GU.VARIANTS)]
    store = {v: {"cond": [], "eo": [], "ep": []} for v in GU.VARIANTS}
    for run_id, g in applic.groupby("run_id"):
        v = g.method.iloc[0]
        P = GU.pred_loader(run_id)
        for c in g.condition:
            a, b = c.split("+")
            add = (GU.MU0 + (GU.PB.loc[a].to_numpy() - GU.MU0)
                   + (GU.PB.loc[b].to_numpy() - GU.MU0))
            store[v]["cond"].append(c)
            store[v]["eo"].append(GU.PB.loc[c].to_numpy() - add)
            store[v]["ep"].append(P.loc[c].to_numpy() - add)
        del P
    for v in GU.VARIANTS:
        store[v]["cond"] = np.array(store[v]["cond"])
        store[v]["eo"] = np.asarray(store[v]["eo"], dtype=float)
        store[v]["ep"] = np.asarray(store[v]["ep"], dtype=float)
    return store


def scan_counts(store, perm=None):
    """走査結果（遺伝子別・行別・条件別の陽性数）を返す。perm=None なら観測。"""
    G = len(GU.GENES)
    SSE = np.zeros(G)
    SST = np.zeros(G)
    n_rows_pos = 0
    n_rows = 0
    pos_conds = set()
    all_conds = set()
    variants_with_pos = 0
    per_variant = {}
    for v in GU.VARIANTS:
        eo, ep, cond = store[v]["eo"], store[v]["ep"], store[v]["cond"]
        idx = np.arange(len(cond)) if perm is None else perm[v]
        O = eo[idx]
        sse_rows = ((ep - O) ** 2).sum(axis=1)
        sst_rows = (O ** 2).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            r2_rows = 1.0 - sse_rows / sst_rows
        SSE += ((ep - O) ** 2).sum(axis=0)
        SST += (O ** 2).sum(axis=0)
        pos = r2_rows > 0
        n_rows += len(cond)
        n_rows_pos += int(pos.sum())
        all_conds.update(cond.tolist())
        pos_conds.update(cond[pos].tolist())
        variants_with_pos += int(pos.any())
        per_variant[v] = int(pos.sum())
    with np.errstate(divide="ignore", invalid="ignore"):
        gene_r2 = np.where(SST > 0, 1.0 - SSE / np.where(SST > 0, SST, 1.0), np.nan)
    gpos = gene_r2 > 0
    return dict(positives_per_positive_condition=(n_rows_pos / len(pos_conds)
                                                  if pos_conds else 0.0),
                n_genes_pos=int(np.nansum(gpos)),
                sst_share_of_positive_genes=float(SST[gpos].sum() / SST.sum()),
                n_rows_pos=n_rows_pos, n_rows=n_rows,
                n_cond_pos=len(pos_conds), n_cond=len(all_conds),
                n_variants_with_any_pos=variants_with_pos,
                pooled_r2_all_genes=float(1.0 - SSE.sum() / SST.sum()),
                per_variant=per_variant)


def derangement(n, rng):
    """同じ位置に戻らない順列（n == 1 のときは入れ替え不能なので None）。"""
    if n < 2:
        return None
    for _ in range(200):
        p = rng.permutation(n)
        if not (p == np.arange(n)).any():
            return p
    p = rng.permutation(n)                       # 保険: 固定点だけ 1 つずらす
    fix = np.where(p == np.arange(n))[0]
    for i in fix:
        j = (i + 1) % n
        p[i], p[j] = p[j], p[i]
    return p


def main():
    store = build_residuals()
    obs = scan_counts(store)
    print("observed:", {k: v for k, v in obs.items() if k != "per_variant"})
    print("per variant positive rows:", obs["per_variant"])

    # 条件が 1 件しかない変種は derangement が作れない -> 帰無では「入れ替えなし」のまま
    # （その変種は帰無でも観測と同じ寄与を持つ。表に明記する）
    rng = np.random.default_rng(SEED)
    undeangeable = [v for v in GU.VARIANTS if len(store[v]["cond"]) < 2]
    nulls = []
    for b in range(NBOOT):
        perm = {}
        for v in GU.VARIANTS:
            n = len(store[v]["cond"])
            p = derangement(n, rng)
            perm[v] = np.arange(n) if p is None else p
        nulls.append(scan_counts(store, perm))
        if (b + 1) % 50 == 0:
            print(f"  null {b + 1}/{NBOOT}", flush=True)

    rows = []
    for key, obs_label in [
        ("n_genes_pos", "genes with pooled eps R2 > 0 (of 5,045)"),
        ("sst_share_of_positive_genes", "share of total eps energy carried by those genes"),
        ("n_rows_pos", "method x condition rows with eps R2 > 0"),
        ("n_cond_pos", "combinations with >= 1 variant positive (of 113)"),
        ("n_variants_with_any_pos", "variants positive in >= 1 condition (of 14)"),
        ("positives_per_positive_condition",
         "positive rows per positive combination (concentration, not a count)"),
        ("pooled_r2_all_genes", "pooled eps R2 over all genes (not a count)"),
    ]:
        x = np.array([n[key] for n in nulls], dtype=float)
        rows.append(dict(
            quantity=key, description=obs_label,
            observed=obs[key],
            null_mean=float(x.mean()), null_sd=float(x.std(ddof=1)),
            null_median=float(np.median(x)), null_p2_5=float(np.percentile(x, 2.5)),
            null_p97_5=float(np.percentile(x, 97.5)),
            null_min=float(x.min()), null_max=float(x.max()),
            frac_null_ge_observed=float((x >= obs[key]).mean()),
            n_null_draws=NBOOT))
    T = pd.DataFrame(rows)
    T["null_definition"] = (
        "condition-swap: within each method variant, the predicted residual of each evaluated "
        "row is scored against the OBSERVED residual of a different condition (derangement of "
        "the variant's rows); 200 draws, seed 20261227")
    T["scan_set"] = (f"{obs['n_rows']} method x condition rows, {len(GU.VARIANTS)} variants, "
                     f"{obs['n_cond']} unique combinations, {len(GU.GENES)} genes; identical to "
                     "scripts/phase6/gene_unit.py (model_eps_percondition.tsv.gz, "
                     "n_singles_in_train == 2)")
    T["caveat"] = ("variants with a single evaluated row cannot be deranged and keep their "
                   "observed pairing in the null: "
                   + (";".join(undeangeable) if undeangeable else "(none)"))
    T.to_csv(os.path.join(OUT, "posthoc_positive_null_expectation.tsv"), sep="\t", index=False)
    print(T[["quantity", "observed", "null_mean", "null_sd", "null_p2_5", "null_p97_5",
             "frac_null_ge_observed"]].to_string(index=False))


if __name__ == "__main__":
    main()
