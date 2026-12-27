"""Phase 6 §3.3 (4): 「モデル自身の単独摂動予測」を基準とした ε スキルスコア。

(a) 実測の単独摂動効果を基準 … Phase 4C §6.2 の主表。ε R² < 0 は
    「二重摂動の予測誤差が Additive-Single より大きい」ことしか意味しない。
(b) モデル自身が予測した単独摂動効果を基準 … ε̂⁽ᵇ⁾ = μ̂AB − μ̂A − μ̂B + μ0。
    これはモデル自身の加法予測からの逸脱が実測 ε と合っているかを測る。

GPU は使わない（再学習・新規推論をしない）。既存の予測ファイルに**単独摂動条件の予測が
保存されている手法だけ**を対象に (b) を計算し、できなかったものは理由とともに残す。

出力: results/phase6/nonadditive/o*.tsv / o*_inventory.tsv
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
os.makedirs(OUT, exist_ok=True)
RNG_SEED = 20261227
NBOOT = 10000


def canon(lab):
    return str(RE.canonical_labels([lab])[0])


def load_pb(prefix, scale="lognorm"):
    z = np.load(os.path.join(CACHE, prefix + "_pseudobulk.npz"), allow_pickle=True)
    conds = [str(c) for c in z["conditions"]]
    M = np.asarray(z["pb_" + scale])
    return pd.DataFrame(M, index=conds), [str(g) for g in z["gene_name"]], z


def metrics(eps_obs, eps_pred):
    sse = float(((eps_obs - eps_pred) ** 2).sum())
    sst = float((eps_obs ** 2).sum())
    na, nb = float(np.linalg.norm(eps_obs)), float(np.linalg.norm(eps_pred))
    r = (float(np.corrcoef(eps_obs, eps_pred)[0, 1])
         if eps_obs.std() > 0 and eps_pred.std() > 0 else np.nan)
    return dict(eps_obs_l2=na, eps_pred_l2=nb,
                eps_r2_ownsingle=(1 - sse / sst) if sst > 0 else np.nan,
                eps_pearson_ownsingle=r,
                eps_mag_ratio_ownsingle=(nb / na) if na > 0 else np.nan,
                sse=sse, sst=sst)


def boot_ci(vals, n=NBOOT, seed=RNG_SEED):
    x = np.asarray(vals, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return np.nan, np.nan, np.nan, len(x)
    rng = np.random.default_rng(seed)
    bs = np.array([x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)])
    return float(x.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), len(x)


def cluster_boot_ci(df, col, cluster="condition", n=NBOOT, seed=RNG_SEED):
    g = [v[col].to_numpy(float) for _, v in df.groupby(cluster, sort=True)]
    g = [a[np.isfinite(a)] for a in g]
    g = [a for a in g if len(a)]
    if len(g) < 2:
        return np.nan, np.nan, np.nan, len(g)
    rng = np.random.default_rng(seed)
    k = len(g)
    bs = np.array([np.concatenate([g[j] for j in rng.integers(0, k, k)]).mean() for _ in range(n)])
    return (float(np.concatenate(g).mean()), float(np.percentile(bs, 2.5)),
            float(np.percentile(bs, 97.5)), k)


# ===================== 12 scLAMBDA（全 234 条件の予測が保存されている）=====================
def run_sclambda(rows):
    PB, GENES, _ = load_pb("norman_sclambda")
    mu0 = PB.loc["ctrl"].to_numpy()
    for sd in range(10):
        run = f"/data/rba/runs/12_scLAMBDA/main/seed{sd}"
        if not os.path.exists(run + "/conditions.txt"):
            continue
        meta = json.load(open(run + "/meta.json"))
        assert len(meta["genes"]) == len(GENES), "gene count mismatch (scLAMBDA)"
        raw = [l.strip() for l in open(run + "/conditions.txt") if l.strip()]
        lab = [canon(c) for c in raw]
        split = json.load(open(f"/data/rba/processed/12_scLAMBDA/splits/split_seed{sd}.json"))
        test = {canon(c) for v in split["test_subgroup"].values() for c in v}
        sg = {canon(c): k for k, v in split["test_subgroup"].items() for c in v}
        for mode, fn in (("generate", "pred_generate_mean.npy"), ("predict", "pred_predict_mean.npy")):
            P = pd.DataFrame(np.load(f"{run}/{fn}"), index=lab).groupby(level=0).mean()
            for c in [x for x in P.index if "+" in x]:
                a, b = c.split("+")
                if not {a, b, c} <= set(P.index) or c not in PB.index:
                    continue
                if a not in PB.index or b not in PB.index:
                    continue
                eo = PB.loc[c].to_numpy() - PB.loc[a].to_numpy() - PB.loc[b].to_numpy() + mu0
                eb = P.loc[c].to_numpy() - P.loc[a].to_numpy() - P.loc[b].to_numpy() + mu0
                # (a) 実測の単独摂動効果を基準（= Additive-Single に対するスキルスコア）
                ea = P.loc[c].to_numpy() - (PB.loc[a].to_numpy() + PB.loc[b].to_numpy() - mu0)
                tr = {canon(x) for x in split["train"]}
                rec = dict(paper="12", method=f"scLAMBDA ({mode})", space="scLAMBDA 版 5,044 遺伝子",
                           run_id=f"12_scLAMBDA_seed{sd}_{mode}", split_id=f"12/seed{sd}", condition=c,
                           condition_role=("test" if c in test else "train/val"),
                           subgroup_original=sg.get(c, "train/val"),
                           n_singles_in_train=int(a in tr) + int(b in tr))
                rec.update(metrics(eo, eb))
                ma = metrics(eo, ea)
                rec.update({k.replace("ownsingle", "obssingle"): v for k, v in ma.items()
                            if "ownsingle" in k})
                rows.append(rec)


# ============ 05 scFoundation / 07 AIDO.Cell（test に 25 の単独摂動が含まれる）============
def run_scfound(rows):
    PB, GENES, _ = load_pb("norman_scfound")
    assert GENES[:3] == ["A1BG", "A1CF", "A2M"], GENES[:3]
    mu0 = PB.loc["ctrl"].to_numpy()

    runs = []
    for d in sorted(glob.glob("/data/rba/runs/05_scFoundation/*/test_res_best")):
        nm = os.path.basename(os.path.dirname(d))
        pm = np.load(d + "/pred_mean_by_pert.npy", mmap_mode="r")
        labs = [canon(x) for x in np.load(d + "/pred_mean_perts.npy", allow_pickle=True)]
        runs.append(("05", f"05 {nm}", f"05_{nm}", "05/split1",
                     pd.DataFrame(np.asarray(pm), index=labs).groupby(level=0).mean()))
    for f in sorted(glob.glob("/data/rba/runs/07_AIDO.Cell/*/rba_test_results.pkl")):
        nm = os.path.basename(os.path.dirname(f))
        r = pickle.load(open(f, "rb"))
        mp = r["mean_pred"]
        labs = [canon(k) for k in mp]
        M = pd.DataFrame(np.stack([np.asarray(v, float) for v in mp.values()]),
                         index=labs).groupby(level=0).mean()
        runs.append(("07", f"07 {nm}", f"07_{nm}", "07/split1", M))

    for paper, method, run_id, split_id, P in runs:
        assert P.shape[1] == len(GENES), (run_id, P.shape)
        for c in [x for x in P.index if "+" in x]:
            a, b = c.split("+")
            if a not in P.index or b not in P.index:
                continue
            if not {a, b, c} <= set(PB.index):
                continue
            eo = PB.loc[c].to_numpy() - PB.loc[a].to_numpy() - PB.loc[b].to_numpy() + mu0
            eb = P.loc[c].to_numpy() - P.loc[a].to_numpy() - P.loc[b].to_numpy() + mu0
            rec = dict(paper=paper, method=method, space="scFoundation/AIDO.Cell 版 19,264 遺伝子",
                       run_id=run_id, split_id=split_id, condition=c,
                       condition_role="test", subgroup_original="combo_seen0 (両単独が test)")
            rec.update(metrics(eo, eb))
            rows.append(rec)


# ===================== 14 GenePert（5-fold CV。fold 内に単独が揃う組合せ）=====================
def run_genepert(rows):
    PB, GENES, _ = load_pb("norman_gears")
    mu0 = PB.loc["ctrl"].to_numpy()
    base = "/data/rba/runs/14_GenePert/norman"
    if not os.path.isdir(base):
        return
    for fi in range(5):
        kf = f"{base}/_fold{fi}_keys.json"
        if not os.path.exists(kf):
            continue
        keys = [canon(k) for k in json.load(open(kf))]
        for p in sorted(glob.glob(f"{base}/_pred_*_fold{fi}_*.npy")):
            tag = os.path.basename(p)[len("_pred_"):-4]
            emb, rest = tag.split(f"_fold{fi}_", 1)
            P = pd.DataFrame(np.load(p), index=keys).groupby(level=0).mean()
            for c in [x for x in P.index if "+" in x]:
                a, b = c.split("+")
                if a not in P.index or b not in P.index:
                    continue
                if not {a, b, c} <= set(PB.index):
                    continue
                eo = PB.loc[c].to_numpy() - PB.loc[a].to_numpy() - PB.loc[b].to_numpy() + mu0
                eb = P.loc[c].to_numpy() - P.loc[a].to_numpy() - P.loc[b].to_numpy() + mu0
                rec = dict(paper="14", method=f"GenePert {emb} {rest.rstrip('_')}",
                           space="GEARS 版 5,045 遺伝子", run_id=f"14_{emb}_{rest}_fold{fi}",
                           split_id=f"14/fold{fi}", condition=c, condition_role="test (CV fold)",
                           subgroup_original="同一 fold に両単独あり")
                rec.update(metrics(eo, eb))
                rows.append(rec)


def main():
    rows = []
    run_sclambda(rows)
    print("scLAMBDA rows:", len(rows), flush=True)
    n0 = len(rows)
    run_scfound(rows)
    print("scFound/AIDO rows:", len(rows) - n0, flush=True)
    n0 = len(rows)
    run_genepert(rows)
    print("GenePert rows:", len(rows) - n0, flush=True)

    NEW = pd.DataFrame(rows)
    NEW.to_csv(f"{OUT}/o1_ownsingle_new_percondition.tsv.gz", sep="\t", index=False)

    # ---- 集計（条件クラスタ bootstrap つき）----
    agg = []
    for (paper, method, role), g in NEW.groupby(["paper", "method", "condition_role"]):
        m, lo, hi, n = boot_ci(g.eps_r2_ownsingle)
        cm, clo, chi, nc = cluster_boot_ci(g, "eps_r2_ownsingle")
        agg.append(dict(paper=paper, method=method, condition_role=role, space=g.space.iloc[0],
                        n_rows=len(g), n_unique_conditions=g.condition.nunique(), n_runs=g.run_id.nunique(),
                        eps_r2_own_mean=m, lo_naive=lo, hi_naive=hi,
                        lo_cluster=clo, hi_cluster=chi, n_clusters=nc,
                        eps_r2_own_median=float(g.eps_r2_ownsingle.median()),
                        frac_gt0=float((g.eps_r2_ownsingle > 0).mean()),
                        eps_pearson_own_mean=float(g.eps_pearson_ownsingle.mean()),
                        eps_mag_ratio_own_median=float(g.eps_mag_ratio_ownsingle.median()),
                        verdict=("0 を上回る" if clo > 0 else
                                 ("0 を下回る" if chi < 0 else "明確な差なし"))))
    A = pd.DataFrame(agg).sort_values(["paper", "method", "condition_role"])
    A.to_csv(f"{OUT}/o2_ownsingle_new_summary.tsv", sep="\t", index=False)

    # ---- Phase 4C が既に計算していた (b)（GEARS 版空間、combo_seen0）を同じ CI で再集計 ----
    d = pd.read_csv(SRC, sep="\t")
    own = d.dropna(subset=["eps_r2_ownsingle"]).copy()
    rows2 = []
    for method, g in own.groupby("method"):
        m, lo, hi, n = boot_ci(g.eps_r2_ownsingle)
        cm, clo, chi, nc = cluster_boot_ci(g, "eps_r2_ownsingle")
        rows2.append(dict(method=method, source="Phase 4C §6.3", n_rows=len(g),
                          n_unique_conditions=g.condition.nunique(), n_runs=g.run_id.nunique(),
                          eps_r2_own_mean=m, lo_naive=lo, hi_naive=hi, lo_cluster=clo, hi_cluster=chi,
                          n_clusters=nc, frac_gt0=float((g.eps_r2_ownsingle > 0).mean()),
                          eps_mag_ratio_own_median=float(g.eps_mag_ratio_ownsingle.median()),
                          verdict=("0 を上回る" if clo > 0 else
                                   ("0 を下回る" if chi < 0 else "明確な差なし"))))
    pd.DataFrame(rows2).sort_values("eps_r2_own_mean", ascending=False).to_csv(
        f"{OUT}/o3_ownsingle_phase4c_recomputed_ci.tsv", sep="\t", index=False)

    # ---- 12 scLAMBDA: (a) と (b) を同じ条件集合で並べる ----
    sl = NEW[NEW.paper == "12"].copy()
    rows3 = []
    for (method, role, ns), g in sl.groupby(["method", "condition_role", "n_singles_in_train"]):
        for ref, col in (("(a) 実測単独基準", "eps_r2_obssingle"), ("(b) モデル自身の単独基準", "eps_r2_ownsingle")):
            cm, clo, chi, nc = cluster_boot_ci(g, col)
            rows3.append(dict(method=method, condition_role=role, n_singles_in_train=int(ns),
                              reference=ref, n_rows=len(g), n_unique_conditions=g.condition.nunique(),
                              eps_r2_mean=cm, lo_cluster=clo, hi_cluster=chi, n_clusters=nc,
                              frac_gt0=float((g[col] > 0).mean()),
                              verdict=("0 を上回る" if clo > 0 else
                                       ("0 を下回る" if chi < 0 else "明確な差なし"))))
    pd.DataFrame(rows3).to_csv(f"{OUT}/o4_sclambda_a_vs_b.tsv", sep="\t", index=False)
    print(pd.DataFrame(rows3).to_string(index=False))

    print(A.to_string(index=False))
    print(pd.DataFrame(rows2).sort_values("eps_r2_own_mean", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
