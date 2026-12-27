#!/usr/bin/env python
"""Phase 6 §3.4: 非加法的効果 ε の「低ランク性」と「遺伝子加法性」の関係を厳密化する。

本スクリプトは **診断目的の再評価** であり、新規の予測モデルを一切作らない
（CLAUDE.md §1 の禁止事項「新規の非加法予測モデルの開発」に触れない）。

Phase 4E §12.4 が報告した「約 13%」は、2 つの**縮約推定量どうしの交差評価スコアの差**
（rank 10 打ち切り SVD の R²_true 0.629 − それを遺伝子加法空間へ射影したものの R²_true 0.495）であり、
**直交分解による厳密な成分比率ではない**。本スクリプトは後者（厳密な直交分解）を計算して併記する。

入力（すべて読み取りのみ）:
  /data/rba/cache/phase4e/norman_gears_pseudobulk.pkl   （条件 × 遺伝子 pseudobulk, lognorm）
  /data/rba/processed/phase4c/eps_splithalf_lognorm.npz （EA, EB: 20 反復の半分割 ε 推定）
出力: results/phase6/lowrank/*.tsv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "/home/ubuntu/rba-experiments/scripts")

CACHE = Path("/data/rba/cache/phase4e")
PH4C = Path("/data/rba/processed/phase4c")
OUT = Path("/home/ubuntu/rba-experiments/results/phase6/lowrank")
OUT.mkdir(parents=True, exist_ok=True)

RANKS = (1, 2, 3, 5, 10, 20, 46, 73, 131)


# --------------------------------------------------------------------------- #
def load():
    means = pd.read_pickle(CACHE / "norman_gears_pseudobulk.pkl")
    combos = [c for c in means.index if len(c) == 2]
    singles = [c for c in means.index if len(c) == 1]
    genes = sorted({g for c in combos for g in c})
    gi = {g: i for i, g in enumerate(genes)}
    M = np.zeros((len(combos), len(genes)))
    for i, c in enumerate(combos):
        M[i, gi[c[0]]] = 1.0
        M[i, gi[c[1]]] = 1.0
    z = np.load(PH4C / "eps_splithalf_lognorm.npz", allow_pickle=True)
    return means, combos, singles, genes, M, z["EA"], z["EB"]


def eps_observed(means, combos):
    """ε_AB = μAB - μA - μB + μ0 を pseudobulk から直接作る（行順は combos と同一）。"""
    mu0 = means.loc[[()]].to_numpy()[0]
    E = np.zeros((len(combos), means.shape[1]))
    ok = []
    for i, c in enumerate(combos):
        a, b = (c[0],), (c[1],)
        if a in means.index and b in means.index:
            E[i] = (means.loc[[c]].to_numpy()[0] - means.loc[[a]].to_numpy()[0]
                    - means.loc[[b]].to_numpy()[0] + mu0)
            ok.append(i)
    return E, ok


def spectrum_stats(ev):
    """Phase 4E / 4C と**同一定義**（notebooks/22_LearningCurve.ipynb cell 74 `spectrum_stats`）。
    PR = (Σλ)²/Σλ², erank = exp(−Σ p log p) with p = s/Σs (s = √λ), n90/n50 は λ の累積。
    neg_frac = −Σ(負の固有値)/Σ(正の固有値)（個数比ではない）。"""
    ev = np.sort(np.asarray(ev, dtype=float))[::-1]
    pos = np.clip(ev, 0, None)
    tot = pos.sum()
    pr = tot ** 2 / (pos ** 2).sum()
    s = np.sqrt(pos)
    p = s / s.sum()
    p = p[p > 0]
    erank = float(np.exp(-(p * np.log(p)).sum()))
    cum = np.cumsum(pos) / tot
    return dict(PR=float(pr), erank=erank,
                n90=int(np.searchsorted(cum, 0.9) + 1), n50=int(np.searchsorted(cum, 0.5) + 1),
                top1_frac=float(pos[0] / tot),
                neg_frac=float(-ev[ev < 0].sum() / tot) if (ev < 0).any() else 0.0)


# --------------------------------------------------------------------------- #
def main():
    means, combos, singles, genes, M, EA, EB = load()
    n_rep, n_combo, n_gene = EA.shape
    # col(M) の正規直交基底 Q（131 × rank(M)）。Pi = Q Qᵀ は厳密に対称冪等になる。
    Um, Sm, _ = np.linalg.svd(M, full_matrices=False)
    rank_M = int((Sm > Sm[0] * 1e-10).sum())
    Q = Um[:, :rank_M]
    Pi = Q @ Q.T
    rank_M_np = int(np.linalg.matrix_rank(M))
    Eobs_pb, ok = eps_observed(means, combos)
    Emean = ((EA + EB) / 2).mean(axis=0)

    log = {
        "n_combos": n_combo, "n_genes_expr": n_gene,
        "n_pert_genes_in_combos": len(genes), "n_singles": len(singles),
        "rank_of_design_M": rank_M,
        "rank_of_design_M_numpy": rank_M_np,
        "trace_Pi": float(np.trace(Pi)),
        "subspace_dim_fraction": rank_M / n_combo,
        "frob_eps_from_pseudobulk": float(np.linalg.norm(Eobs_pb)),
        "frob_eps_mean_of_splithalf": float(np.linalg.norm(Emean)),
        "rowwise_corr_pseudobulk_vs_splithalf": float(
            np.corrcoef(Eobs_pb.ravel(), Emean.ravel())[0, 1]),
        "n_combos_with_both_singles": len(ok),
    }
    print(json.dumps(log, indent=1))

    # ---------------------------------------------------------------- (b) 厳密な直交分解
    rows = []
    for name, E in [("eps_observed_pseudobulk", Eobs_pb),
                    ("eps_observed_splithalf_mean", Emean)]:
        tot = float((E * E).sum())
        prj = float(((Q.T @ E) ** 2).sum())          # = ||Pi E||_F^2
        rows.append(dict(matrix=name, correction="none", stat="exact_orthogonal",
                         total_sq=tot, proj_sq=prj, perp_sq=tot - prj,
                         proj_frac=prj / tot, perp_frac=1 - prj / tot, sd_proj_frac=np.nan))

    # ノイズ補正: <Pi EA_r, EB_r> / <EA_r, EB_r> は ||Pi eps_true||^2 / ||eps_true||^2 の比の推定
    num, den = [], []
    for r in range(n_rep):
        a, b = EA[r], EB[r]
        den.append(float((a * b).sum()))
        num.append(float(((Q.T @ a) * (Q.T @ b)).sum()))
    num = np.asarray(num); den = np.asarray(den)
    frac = num / den
    rows.append(dict(matrix="eps_true_noise_corrected", correction="splithalf_crossproduct",
                     stat="exact_orthogonal",
                     total_sq=float(den.mean()), proj_sq=float(num.mean()),
                     perp_sq=float((den - num).mean()),
                     proj_frac=float(frac.mean()), perp_frac=float(1 - frac.mean()),
                     sd_proj_frac=float(frac.std(ddof=1))))

    # 帰無参照: 行方向に等方な行列なら射影比の期待値は rank(M)/n_combo
    rng = np.random.default_rng(20261227)
    iso = []
    for _ in range(5):
        g = rng.standard_normal((n_combo, 200))
        iso.append(float(((Q.T @ g) ** 2).sum() / (g * g).sum()))
    rows.append(dict(matrix="isotropic_null_reference", correction="none",
                     stat="exact_orthogonal", total_sq=np.nan, proj_sq=np.nan, perp_sq=np.nan,
                     proj_frac=float(np.mean(iso)), perp_frac=float(1 - np.mean(iso)),
                     sd_proj_frac=float(np.std(iso, ddof=1))))
    D = pd.DataFrame(rows)
    D.to_csv(OUT / "lowrank_orthogonal_decomposition.tsv", sep="\t", index=False,
             float_format="%.6g")
    print(D.to_string(index=False))

    # ------------------------------------------------- (a) 縮約推定量どうしの交差評価スコア差
    Mp = np.linalg.pinv(M)
    cross = []
    for r in range(n_rep):
        for d, (f, e) in enumerate([(EA[r], EB[r]), (EB[r], EA[r])]):
            dd = float((f * e).sum())

            def r2(P):
                return (2 * float((P * e).sum()) - float((P * P).sum())) / dd

            G = M @ (Mp @ f)
            U, S, Vt = np.linalg.svd(f, full_matrices=False)
            for k in (5, 10, 20):
                P = (U[:, :k] * S[:k]) @ Vt[:k]
                Pg = M @ (Mp @ P)
                cross.append(dict(rep=r, direction=d, k=k,
                                  r2_svd_only=r2(P),
                                  r2_svd_then_gene_additive=r2(Pg),
                                  diff=r2(P) - r2(Pg),
                                  energy_frac_in_gene_additive=float((Pg * Pg).sum()
                                                                    / (P * P).sum()),
                                  r2_gene_additive_ls=r2(G)))
    # (a) と (b) を橋渡しする診断: 直交補成分のうち、rank-k 縮約推定量が回収できている割合。
    #     R²_true を部分空間ごとに分けて計算する（分母もその部分空間に射影した不偏推定）。
    comp = []
    for r in range(n_rep):
        for d, (f, e) in enumerate([(EA[r], EB[r]), (EB[r], EA[r])]):
            fp, ep = Q.T @ f, Q.T @ e                       # 平行成分（係数表現）
            fo, eo = f - Q @ fp, e - Q @ ep                 # 直交補成分
            den_par = float((fp * ep).sum())
            den_perp = float((fo * eo).sum())
            U, S, Vt = np.linalg.svd(f, full_matrices=False)
            for k in (5, 10, 20):
                P = (U[:, :k] * S[:k]) @ Vt[:k]
                Pp = Q.T @ P
                Po = P - Q @ Pp
                comp.append(dict(
                    rep=r, direction=d, k=k,
                    r2_parallel=(2 * float((Pp * ep).sum()) - float((Pp * Pp).sum())) / den_par,
                    r2_perp=(2 * float((Po * eo).sum()) - float((Po * Po).sum())) / den_perp,
                    perp_share_of_eps_true=den_perp / (den_par + den_perp)))
    CP = pd.DataFrame(comp).groupby("k")[["r2_parallel", "r2_perp",
                                         "perp_share_of_eps_true"]].agg(["mean", "std"])
    CP.columns = ["_".join(c) for c in CP.columns]
    CP = CP.reset_index()
    CP.to_csv(OUT / "lowrank_component_recovery.tsv", sep="\t", index=False, float_format="%.6g")
    print(CP.to_string(index=False))

    C = pd.DataFrame(cross)
    Cs = (C.groupby("k")[["r2_svd_only", "r2_svd_then_gene_additive", "diff",
                          "energy_frac_in_gene_additive", "r2_gene_additive_ls"]]
          .agg(["mean", "std"]))
    Cs.columns = ["_".join(c) for c in Cs.columns]
    Cs = Cs.reset_index()
    Cs.to_csv(OUT / "lowrank_crossfit_scorediff.tsv", sep="\t", index=False,
              float_format="%.6g")
    print(Cs.to_string(index=False))

    # -------------------------------------------- in-sample の低ランク近似（説明分散の割合）
    # 観測 ε
    sv = np.linalg.svd(Emean, compute_uv=False)
    ev_obs = sv ** 2
    # ノイズ補正スペクトル: S = mean_r (EA EB^T + EB EA^T)/2 の固有値
    S = np.zeros((n_combo, n_combo))
    for r in range(n_rep):
        a, b = EA[r], EB[r]
        ab = a @ b.T
        S += (ab + ab.T) / 2
    S /= n_rep
    ev_true = np.linalg.eigvalsh(S)[::-1]

    ins = []
    for k in RANKS:
        if k > n_combo:
            continue
        ins.append(dict(rank=k,
                        insample_frac_var_observed=float(ev_obs[:k].sum() / ev_obs.sum()),
                        insample_frac_var_noise_corrected=float(
                            ev_true[:k].sum() / ev_true[ev_true > 0].sum())))
    I = pd.DataFrame(ins)
    I.to_csv(OUT / "lowrank_insample_spectrum.tsv", sep="\t", index=False, float_format="%.6g")
    print(I.to_string(index=False))

    st = pd.DataFrame([dict(matrix="eps_observed(splithalf mean)", **spectrum_stats(ev_obs)),
                       dict(matrix="eps_true(noise corrected)", **spectrum_stats(ev_true))])
    # 直交補成分（遺伝子加法で表せない部分）が低ランクかどうか
    Pperp = np.eye(n_combo) - Pi
    Sperp = Pperp @ S @ Pperp
    Spar = Pi @ S @ Pi
    st = pd.concat([st, pd.DataFrame([
        dict(matrix="eps_true projected onto gene-additive space",
             **spectrum_stats(np.linalg.eigvalsh(Spar)[::-1])),
        dict(matrix="eps_true orthogonal complement",
             **spectrum_stats(np.linalg.eigvalsh(Sperp)[::-1]))])], ignore_index=True)
    st.to_csv(OUT / "lowrank_component_spectra.tsv", sep="\t", index=False, float_format="%.6g")
    print(st.to_string(index=False))

    insample_vs_outofsample(I)
    json.dump(log, open(OUT / "lowrank_verification.json", "w"), indent=1)


# --------------------------------------------------------------------------- #
LC = Path("/home/ubuntu/rba-experiments/results/phase4/learning_curve")


def insample_vs_outofsample(I):
    """(3) 「131 組の行列を低ランク近似できる」ことと「未観測ペアを予測できる」ことを分ける表。

    既存の Phase 4E 出力を再集計するのみ（新規の学習は行わない）。
      col 1: in-sample  — 観測済み 131 組の行列そのものの rank-k 近似が説明する二乗ノルムの割合
      col 2: 交差当てはめ — 細胞を半分割し、片半分の rank-k 打ち切りをもう片半分で評価した R²_true
                            （ペアとしては 131 組すべてを見ている。予測ではない）
      col 3: out-of-sample — 未観測ペアを予測したときの ε R²（低ランク診断モデル、学習 91 組）
    """
    cf = pd.read_csv(LC / "eps_crossfit_summary.tsv", sep="\t")
    cf = cf[cf.model == "truncated_svd"][["k", "mean", "std"]].rename(
        columns={"k": "rank", "mean": "crossfit_r2_true", "std": "crossfit_r2_true_sd"})
    sens = pd.read_csv(LC / "lowrank_sensitivity_summary.tsv", sep="\t")
    sens = sens[(sens.gene_set == "all") & (sens.n_train_combos == 91)]
    oos = (sens.groupby("rank")["eps_r2_vs_zero"]
           .agg(oos_eps_r2_best_over_lambda="max",
                oos_eps_r2_worst_over_lambda="min").reset_index())
    lc = pd.read_csv(LC / "learning_curve_summary.tsv", sep="\t")
    lc = lc[(lc.gene_set == "all") & (lc.n_train_combos == 91)
            & lc.model.str.startswith("lowrank_r")]
    lc["rank"] = lc.model.str.replace("lowrank_r", "").astype(int)
    lc = lc[["rank", "eps_r2_vs_zero_mean"]].rename(
        columns={"eps_r2_vs_zero_mean": "oos_eps_r2_cv_selected_lambda"})
    T = (I.merge(cf, on="rank", how="left").merge(oos, on="rank", how="left")
         .merge(lc, on="rank", how="left"))
    T.to_csv(OUT / "lowrank_insample_vs_outofsample.tsv", sep="\t", index=False,
             float_format="%.6g")
    print(T.to_string(index=False))


if __name__ == "__main__":
    main()
