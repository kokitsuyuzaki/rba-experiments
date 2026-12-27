"""Phase 6 §3.3 (3): 遺伝子を単位とした ε R² の感度解析。

Phase 4C が保存している `model_eps_percondition.tsv.gz` は条件ごとのノルムと指標だけで、
遺伝子方向の残差を持たない。そこで Phase 4C と同じ予測ファイル（読み取りのみ）から
ε_obs と ε̂ を遺伝子方向に作り直し、**遺伝子を単位とした** R² を集計する。

評価対象の 手法×条件 は `model_eps_percondition.tsv.gz` の
`n_singles_in_train == 2` 行（Phase 4C §6.2 の主判定集合）と厳密に一致させる。

出力: results/phase6/nonadditive/g*.tsv(.gz), g*_boot.json
"""
from __future__ import annotations

import glob
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rba_effects as RE  # noqa: E402

CACHE = "/data/rba/processed/phase4c"
OUT = os.path.join(ROOT, "results/phase6/nonadditive")
SRC = os.path.join(ROOT, "results/phase4/nonadditive/model_eps_percondition.tsv.gz")
NORMAN_GEARS = "/data/rba/raw/gears/norman/perturb_processed.h5ad"
os.makedirs(OUT, exist_ok=True)
RNG_SEED = 20261227
NBOOT = 10000

VARIANTS = [
    "GEARS", "AttentionPert", "scGPT", "GEARS (retrained in 04 env)",
    "Scouter (genept_v1)", "Scouter (scelmo)", "biolord",
    "15 scgenept_go_all_gpt_concat", "15 scgenept_go_c_gpt_concat",
    "15 scgenept_go_f_gpt_concat", "15 scgenept_go_p_gpt_concat",
    "15 scgenept_ncbi+uniprot_gpt", "15 scgpt", "SC-MAMBA2",
]


def canon(lab):
    return str(RE.canonical_labels([lab])[0])


def load_pb(prefix="norman_gears", scale="lognorm"):
    z = np.load(os.path.join(CACHE, prefix + "_pseudobulk.npz"), allow_pickle=True)
    conds = [str(c) for c in z["conditions"]]
    genes = [str(g) for g in z["gene_name"]]
    return pd.DataFrame(z["pb_" + scale], index=conds, columns=genes), z, genes


PB, Z, GENES = load_pb()
VARN = [str(v) for v in Z["var_names"]]
MU0 = PB.loc["ctrl"].to_numpy()


# ---------------- 予測値ローダ（Phase 4C notebook §8 と同じ読み方。書き込みはしない）--------
def _canon_index(df):
    df = df.copy()
    df.index = [canon(i) for i in df.index]
    return df.groupby(level=0).mean()


def _npz_pred(path, cond_key, pred_key, gene_key=None):
    z = np.load(path, allow_pickle=True)
    if gene_key and gene_key in z.files:
        assert [str(g) for g in z[gene_key]] == GENES, f"gene order mismatch: {path}"
    return _canon_index(pd.DataFrame(z[pred_key], index=[str(c) for c in z[cond_key]], columns=GENES))


def _pkl_df_pred(path):
    d = pickle.load(open(path, "rb"))
    d.columns = GENES
    return _canon_index(d)


def _biolord_pred(run, split):
    rows = {}
    for f in sorted(glob.glob(os.path.join(run, f"pred_split{split}_*.pkl"))):
        for k, v in pickle.load(open(f, "rb")).items():
            rows[canon(str(k).split("_")[1])] = np.asarray(v[1], dtype=float)
    return pd.DataFrame(rows).T.set_axis(GENES, axis=1) if rows else None


def _mamba_pred(path):
    z = np.load(path, allow_pickle=True)
    lab = np.array([canon(c) for c in z["pert_cat"]])
    return pd.DataFrame(z["pred"], columns=GENES).groupby(lab).mean()


def pred_loader(run_id):
    """run_id -> 予測行列（条件 x 遺伝子）。Phase 4C の REGISTRY と同じ対応。"""
    if run_id.startswith("02_GEARS_split"):
        s = run_id.rsplit("split", 1)[1]
        return _npz_pred(f"/data/rba/runs/02_GEARS/gears_seed{s}/test_means.npz",
                         "perts", "pred_mean", "genes")
    if run_id.startswith("03_AttentionPert_"):
        _, _, sp, rp = run_id.split("_")
        return _npz_pred(f"/data/rba/runs/03_AttentionPert/preds/{sp}_{rp}.npz",
                         "conditions", "pred_mean")
    if run_id.startswith("04_"):
        _, nm, sd = run_id.split("_")
        return _npz_pred(f"/data/rba/runs/04_scGPT/{nm}_{sd}/test_condition_means.npz",
                         "conditions", "pred_mean")
    if run_id.startswith("08_Scouter_"):
        emb = run_id[len("08_Scouter_"):].rsplit("_split", 1)[0]
        s = run_id.rsplit("split", 1)[1]
        return _pkl_df_pred(f"/data/rba/runs/08_Scouter/scouter_{emb}/pred_means_{s}.pkl")
    if run_id.startswith("13_biolord_"):
        sd = run_id.split("_")[2].replace("seed", "")
        s = run_id.rsplit("split", 1)[1]
        return _biolord_pred(f"/data/rba/runs/13_biolord/biolord/cpu_lr0.1_seed{sd}", s)
    if run_id.startswith("15_"):
        nm = run_id[3:]
        return _npz_pred(f"/data/rba/runs/15_scGenePT/published_seed42/{nm}/rba_published_condmeans.npz",
                         "conditions", "pred", "genes")
    if run_id.startswith("16_SC-MAMBA2_"):
        sd = run_id.rsplit("_", 1)[1]
        return _mamba_pred(f"/data/rba/runs/16_SC-MAMBA2/full_ps_{sd}/test_res.npz")
    raise KeyError(run_id)


def de20_index():
    import anndata as ad
    a = ad.read_h5ad(NORMAN_GEARS, backed="r")
    gmap = {str(g): i for i, g in enumerate(VARN)}
    out = {}
    for k, v in a.uns["top_non_dropout_de_20"].items():
        parts = str(k).split("_")
        cond = canon(parts[1] if len(parts) >= 3 else parts[0])
        idx = [gmap[str(x)] for x in v if str(x) in gmap]
        if len(idx) == 20:
            out[cond] = np.array(idx)
    return out


def boot_ratio(sse, sst, n=NBOOT, seed=RNG_SEED):
    """遺伝子を単位とした復元抽出で pooled R² = 1 - ΣSSE/ΣSST の 95%CI を作る。"""
    g = len(sse)
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    for i in range(n):
        idx = rng.integers(0, g, g)
        out[i] = 1.0 - sse[idx].sum() / sst[idx].sum()
    return float(1.0 - sse.sum() / sst.sum()), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def main():
    d = pd.read_csv(SRC, sep="\t")
    applic = d.query("n_singles_in_train == 2")
    applic = applic[applic.method.isin(VARIANTS)]
    G = len(GENES)
    sse = {v: np.zeros(G) for v in VARIANTS}
    sst = {v: np.zeros(G) for v in VARIANTS}
    nrow = {v: 0 for v in VARIANTS}
    DE20 = de20_index()
    de_hits = np.zeros(G, dtype=int)   # 評価した 手法×条件 のうち、その遺伝子が top20DE に入った回数
    n_eval = 0

    for run_id, g in applic.groupby("run_id"):
        v = g.method.iloc[0]
        P = pred_loader(run_id)
        for c in g.condition:
            a, b = c.split("+")
            add = MU0 + (PB.loc[a].to_numpy() - MU0) + (PB.loc[b].to_numpy() - MU0)
            eo = PB.loc[c].to_numpy() - add
            ep = P.loc[c].to_numpy() - add
            sse[v] += (ep - eo) ** 2
            sst[v] += eo ** 2
            nrow[v] += 1
            n_eval += 1
            if c in DE20:
                de_hits[DE20[c]] += 1
        del P

    # ---- 遺伝子 x 変種の R² ----
    recs = []
    for v in VARIANTS:
        r2 = np.where(sst[v] > 0, 1.0 - sse[v] / np.where(sst[v] > 0, sst[v], 1), np.nan)
        recs.append(pd.DataFrame({"gene": GENES, "variant": v, "n_rows": nrow[v],
                                  "sse": sse[v], "sst": sst[v], "gene_r2": r2}))
    PG = pd.concat(recs, ignore_index=True)
    PG.to_csv(f"{OUT}/g1_gene_by_variant_r2.tsv.gz", sep="\t", index=False)

    # ---- 遺伝子単位の集計（全変種をプール: 行を等重み）----
    SSE = np.sum([sse[v] for v in VARIANTS], axis=0)
    SST = np.sum([sst[v] for v in VARIANTS], axis=0)
    ctrl_expr = MU0
    var_across = PB.loc[[c for c in PB.index if c != "ctrl"]].to_numpy().var(axis=0)
    gene_tab = pd.DataFrame({
        "gene": GENES,
        "sse_pooled": SSE, "sst_pooled": SST,
        "gene_r2_pooled": np.where(SST > 0, 1.0 - SSE / np.where(SST > 0, SST, 1), np.nan),
        "sst_share": SST / SST.sum(),
        "ctrl_mean_lognorm": ctrl_expr,
        "var_across_conditions": var_across,
        "n_de20_hits": de_hits,
        "in_any_de20": de_hits > 0,
        "n_variants_gene_r2_gt0": [int(np.nansum([1 for v in VARIANTS
                                                  if sst[v][i] > 0 and 1 - sse[v][i] / sst[v][i] > 0]))
                                   for i in range(G)],
    })
    gene_tab.to_csv(f"{OUT}/g2_gene_level_pooled.tsv.gz", sep="\t", index=False)

    # ---- 遺伝子単位ブートストラップ（全体・変種別）----
    boot = {"n_method_condition_rows": int(n_eval), "n_genes": G,
            "all_genes": dict(zip(["r2", "lo", "hi"], boot_ratio(SSE, SST)))}
    per_variant = []
    for v in VARIANTS:
        r2, lo, hi = boot_ratio(sse[v], sst[v])
        per_variant.append(dict(variant=v, n_rows=nrow[v], gene_pooled_r2=r2, lo=lo, hi=hi,
                                ci_below0="yes" if hi < 0 else "no"))
    pd.DataFrame(per_variant).to_csv(f"{OUT}/g3_gene_bootstrap_by_variant.tsv", sep="\t", index=False)

    # ---- 層別: 発現量・分散・DE リスト ----
    strat = []

    def add_strat(name, mask):
        if mask.sum() < 2:
            return
        r2, lo, hi = boot_ratio(SSE[mask], SST[mask])
        strat.append(dict(stratum=name, n_genes=int(mask.sum()),
                          sst_share=float(SST[mask].sum() / SST.sum()),
                          pooled_r2=r2, lo=lo, hi=hi, ci_below0="yes" if hi < 0 else "no"))

    add_strat("全遺伝子", np.ones(G, bool))
    q = np.quantile(ctrl_expr, [1 / 3, 2 / 3])
    add_strat("対照発現 下位1/3", ctrl_expr <= q[0])
    add_strat("対照発現 中位1/3", (ctrl_expr > q[0]) & (ctrl_expr <= q[1]))
    add_strat("対照発現 上位1/3", ctrl_expr > q[1])
    qv = np.quantile(var_across, [1 / 3, 2 / 3])
    add_strat("条件間分散 下位1/3", var_across <= qv[0])
    add_strat("条件間分散 中位1/3", (var_across > qv[0]) & (var_across <= qv[1]))
    add_strat("条件間分散 上位1/3", var_across > qv[1])
    add_strat("いずれかの条件の top20DE に入る", de_hits > 0)
    add_strat("どの条件の top20DE にも入らない", de_hits == 0)
    # ε の寄与が大きい遺伝子の除外感度
    order = np.argsort(-SST)
    for k in (10, 50, 100, 360, 1298):
        mask = np.ones(G, bool)
        mask[order[:k]] = False
        add_strat(f"|ε| 寄与 上位 {k} 遺伝子を除外", mask)
    for k in (10, 50, 100, 360):
        mask = np.zeros(G, bool)
        mask[order[:k]] = True
        add_strat(f"|ε| 寄与 上位 {k} 遺伝子のみ", mask)
    pd.DataFrame(strat).to_csv(f"{OUT}/g4_gene_strata.tsv", sep="\t", index=False)

    with open(f"{OUT}/g5_gene_bootstrap_overall.json", "w") as fh:
        json.dump(boot, fh, ensure_ascii=False, indent=1)

    print(json.dumps(boot, ensure_ascii=False, indent=1))
    print(pd.DataFrame(per_variant).to_string(index=False))
    print(pd.DataFrame(strat).to_string(index=False))
    pos = gene_tab[gene_tab.gene_r2_pooled > 0]
    print(f"gene_r2_pooled > 0 の遺伝子: {len(pos)} / {G} "
          f"(ε の二乗和に占める割合 {pos.sst_share.sum():.4f})")


if __name__ == "__main__":
    main()
