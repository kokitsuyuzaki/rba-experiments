"""交互作用（非加法的効果）の診断モデルと学習曲線の共通関数（Phase 4E）。

事前登録: `docs/experiment_plan.md` v0.4 §9.1 (H3), §9.5 の 4E。

**重要（計画 §9.5 の 4E.2）**:
    ここに実装する Ridge 交互作用モデル・低ランク交互作用モデル・交互作用 kNN は
    **本研究の新規提案手法ではなく、非加法的効果の「学習可能性」を測るための診断モデル**である。
    原著手法の代替として提案するものではない。

定義（`scripts/rba_effects.py` と同じ）:
    delta_A  = mu_A - mu_0,  additive = delta_A + delta_B
    epsilon_AB = mu_AB - mu_A - mu_B + mu_0

サンプリング単位（計画 §9.5 の 4E.2）:
    学習・テストの分割単位は細胞ではなく**摂動組合せ（条件）**である。
    `assert_cell_disjoint` は、条件単位の分割が細胞単位でも排他であることをコードで保証する。

学習情報の範囲:
    すべての fit 関数は学習条件の pseudobulk のみを引数に取る。test 条件の発現値は
    どの fit 関数の引数にもならない（CLAUDE.md §2）。
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np
import pandas as pd

from rba_additive import (canonical_condition, condition_features, design_matrix,
                         fit_additive_single, predict_additive_single)

__all__ = [
    "assert_cell_disjoint",
    "residual_table",
    "r2_vs_zero",
    "fit_interaction_ridge",
    "predict_interaction_ridge",
    "fit_lowrank_interaction",
    "predict_lowrank_interaction",
    "fit_interaction_knn",
    "predict_interaction_knn",
    "fit_embedding_ridge",
    "predict_embedding_ridge",
    "simulate_pseudobulk",
]


# --------------------------------------------------------------------------- #
# 分割の健全性（細胞単位での排他性）
# --------------------------------------------------------------------------- #
def assert_cell_disjoint(cell_conditions: Sequence, train_conditions: Iterable,
                         test_conditions: Iterable, mode: str = "set") -> dict:
    """条件単位の分割が細胞単位でも排他であることを確認する。

    cell_conditions: 細胞ごとの条件ラベル（元データの obs 列）。
    同じ組合せの細胞が train と test の両方に入っていないことを、細胞の行番号の
    集合の積が空であることで確認する。違反があれば AssertionError。
    """
    keys = np.array([canonical_condition(c, mode=mode) for c in cell_conditions], dtype=object)
    tr = {canonical_condition(c, mode=mode) for c in train_conditions}
    te = {canonical_condition(c, mode=mode) for c in test_conditions}
    both = tr & te
    if both:
        raise AssertionError(f"条件が train と test の両方にある: {sorted(both)[:5]}")
    idx_tr = np.array([i for i, k in enumerate(keys) if k in tr], dtype=np.int64)
    idx_te = np.array([i for i, k in enumerate(keys) if k in te], dtype=np.int64)
    inter = np.intersect1d(idx_tr, idx_te)
    if inter.size:
        raise AssertionError(f"{inter.size} 細胞が train と test の両方に含まれる")
    return {"n_cells_train": int(idx_tr.size), "n_cells_test": int(idx_te.size),
            "n_cells_shared": 0, "n_conditions_train": len(tr), "n_conditions_test": len(te)}


# --------------------------------------------------------------------------- #
# 残差（非加法的効果）
# --------------------------------------------------------------------------- #
def residual_table(means: pd.DataFrame, pairs: Sequence[tuple], mode: str = "set") -> pd.DataFrame:
    """与えた二重摂動条件の epsilon = mu_AB - mu_A - mu_B + mu_0 を並べた行列。

    means は canonical index（`rba_additive.pseudobulk` の出力）。
    単独条件または対照が無い組合せは行を作らない（適用不能）。
    """
    if () not in means.index:
        raise ValueError("対照条件 () が means に無いため epsilon を定義できない")
    mu0 = means.loc[[()]].iloc[0].to_numpy(dtype=float)
    rows, idx = [], []
    for p in pairs:
        key = canonical_condition(p, mode=mode)
        feats = sorted(condition_features(key, mode), key=str)
        if len(feats) != 2:
            continue
        if mode != "set":
            raise ValueError("residual_table は mode='set' のみ対応")
        singles = [(f,) for f in feats]
        if key not in means.index or any(s not in means.index for s in singles):
            continue
        mab = means.loc[[key]].iloc[0].to_numpy(dtype=float)
        ma = means.loc[[singles[0]]].iloc[0].to_numpy(dtype=float)
        mb = means.loc[[singles[1]]].iloc[0].to_numpy(dtype=float)
        rows.append(mab - ma - mb + mu0)
        idx.append(key)
    return pd.DataFrame(np.array(rows) if rows else np.zeros((0, means.shape[1])),
                        index=pd.Index(idx, tupleize_cols=False), columns=means.columns)


def r2_vs_zero(y_true, y_pred) -> float:
    """ゼロ予測（= 非加法的効果を無視する Additive-Single）を基準とした決定係数。

    1 - SSE(y_pred) / SSE(0)。0 ならゼロ予測と同等、負ならゼロ予測より悪い。
    Pearson 相関は Additive-Single（予測が定数 0）で定義できないため、
    非加法的効果の予測精度の主尺度としてこれを用いる（計画 §9.4.5）。
    """
    t = np.asarray(y_true, dtype=np.float64).ravel()
    p = np.asarray(y_pred, dtype=np.float64).ravel()
    den = float((t ** 2).sum())
    return float(1.0 - ((t - p) ** 2).sum() / den) if den > 0 else np.nan


# --------------------------------------------------------------------------- #
# 1) Ridge 交互作用モデル（主効果 + ペア指示変数）
# --------------------------------------------------------------------------- #
def _pair_vocab(conds, mode):
    return [c for c in conds if len(condition_features(c, mode)) == 2]


def fit_interaction_ridge(train_means: pd.DataFrame, lam_main: float = 1e-2,
                          lam_int: float = 1e-2, mode: str = "set") -> dict:
    """主効果（遺伝子ごと）+ 観測されたペアごとの交互作用項の ridge 回帰。

    設計行列 = [切片, 主効果の指示変数, 学習で観測されたペアの指示変数]。
    切片は無罰則、主効果に lam_main、交互作用項に lam_int。
    **学習で観測されていないペアの指示変数は列に存在しないため、test ペアの予測は
    主効果のみになる**（構造を持たない交互作用項は未観測ペアへ外挿できない）。
    これは診断上の重要な性質であり、欠陥ではなく結果として報告する。
    """
    conds = list(train_means.index)
    gene_vocab = sorted({x for c in conds for x in condition_features(c, mode)}, key=str)
    pair_vocab = _pair_vocab(conds, mode)
    D_main = design_matrix(conds, gene_vocab, mode)            # 切片 + 主効果
    P = np.zeros((len(conds), len(pair_vocab)))
    pos = {p: j for j, p in enumerate(pair_vocab)}
    for i, c in enumerate(conds):
        if c in pos:
            P[i, pos[c]] = 1.0
    D = np.hstack([D_main, P])
    Y = train_means.to_numpy(dtype=float)
    pen = np.concatenate([[0.0], np.full(len(gene_vocab), lam_main),
                          np.full(len(pair_vocab), lam_int)])
    B = np.linalg.solve(D.T @ D + np.diag(pen), D.T @ Y)
    return {"mode": mode, "gene_vocab": gene_vocab, "pair_vocab": pair_vocab, "coef": B,
            "genes": list(train_means.columns), "lam_main": lam_main, "lam_int": lam_int,
            "train_conditions": conds}


def predict_interaction_ridge(model: dict, conditions: Sequence) -> pd.DataFrame:
    mode = model["mode"]
    conds = [canonical_condition(c, mode=mode) for c in conditions]
    D_main = design_matrix(conds, model["gene_vocab"], mode)
    pos = {p: j for j, p in enumerate(model["pair_vocab"])}
    P = np.zeros((len(conds), len(model["pair_vocab"])))
    for i, c in enumerate(conds):
        if c in pos:
            P[i, pos[c]] = 1.0
    pred = np.hstack([D_main, P]) @ model["coef"]
    return pd.DataFrame(pred, index=pd.Index(conds, tupleize_cols=False), columns=model["genes"])


# --------------------------------------------------------------------------- #
# 2) 低ランク交互作用モデル（診断モデル）
# --------------------------------------------------------------------------- #
def fit_lowrank_interaction(train_means: pd.DataFrame, rank: int = 2, lam_u: float = 1.0,
                            lam_v: float = 1.0, n_init: int = 3, max_iter: int = 30,
                            tol: float = 1e-6, seed: int = 0, mode: str = "set") -> dict:
    """epsilon_AB ≈ sum_r u[A,r] u[B,r] v[r,:] を交互最小二乗で当てはめる。

    - ベースは Additive-Single（学習に含まれる対照と単独摂動から作る）。
      予測は base + epsilon_hat。
    - 摂動遺伝子 A の潜在ベクトル u[A] は、A を含む学習ペアからのみ推定される。
      学習ペアに一度も現れない遺伝子の u は罰則により 0 付近に留まり、
      その結果 epsilon_hat ≈ 0（= Additive-Single に縮退）となる。
    - 初期値を n_init 通り試し、**学習損失**が最小のものを選ぶ（test は使わない）。

    本研究の提案手法ではなく、非加法的効果の学習可能性を測る診断モデルである。
    """
    base = fit_additive_single(train_means, mode=mode)
    pairs = _pair_vocab(list(train_means.index), mode)
    genes = list(train_means.columns)
    G = len(genes)
    usable = []
    for p in pairs:
        feats = sorted(condition_features(p, mode), key=str)
        if all((f,) in train_means.index for f in feats):
            usable.append((p, feats[0], feats[1]))
    if base["ctrl"] is None or not usable:
        return {"mode": mode, "rank": rank, "base": base, "U": {}, "V": np.zeros((rank, G)),
                "genes": genes, "n_train_pairs": 0, "train_loss": np.nan, "fallback": True}
    R_obs = residual_table(train_means, [p for p, _, _ in usable], mode=mode)
    pert = sorted({g for _, a, b in usable for g in (a, b)}, key=str)
    pidx = {g: i for i, g in enumerate(pert)}
    E = R_obs.to_numpy(dtype=float)
    ia = np.array([pidx[a] for _, a, _ in usable])
    ib = np.array([pidx[b] for _, _, b in usable])
    best = None
    for init in range(n_init):
        rng = np.random.default_rng(seed * 1000 + init)
        U = rng.normal(0.0, 0.1, size=(len(pert), rank))
        V = rng.normal(0.0, 0.1, size=(rank, G))
        prev = np.inf
        for _ in range(max_iter):
            # V ステップ: W = U[a]*U[b] を固定した ridge
            W = U[ia] * U[ib]
            V = np.linalg.solve(W.T @ W + lam_v * np.eye(rank), W.T @ E)
            # U ステップ: 摂動遺伝子ごとに座標降下
            for g, j in pidx.items():
                sel = np.where((ia == j) | (ib == j))[0]
                if sel.size == 0:
                    U[j] = 0.0
                    continue
                other = np.where(ia[sel] == j, ib[sel], ia[sel])
                M = U[other][:, :, None] * V[None, :, :]       # (n_sel, rank, G)
                A = np.einsum("nrg,nsg->rs", M, M) + lam_u * np.eye(rank)
                b = np.einsum("nrg,ng->r", M, E[sel])
                U[j] = np.linalg.solve(A, b)
            loss = float(((E - (U[ia] * U[ib]) @ V) ** 2).mean())
            if abs(prev - loss) <= tol * max(1.0, abs(prev)):
                prev = loss
                break
            prev = loss
        if best is None or prev < best[0]:
            best = (prev, U.copy(), V.copy())
    loss, U, V = best
    return {"mode": mode, "rank": rank, "base": base, "U": {g: U[pidx[g]] for g in pert},
            "V": V, "genes": genes, "n_train_pairs": len(usable), "train_loss": loss,
            "lam_u": lam_u, "lam_v": lam_v, "fallback": False}


def predict_lowrank_interaction(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """base（Additive-Single）+ 低ランク交互作用。base が適用不能な行は NaN。"""
    mode = model["mode"]
    pred, ok = predict_additive_single(model["base"], conditions)
    out = pred.to_numpy(dtype=float).copy()
    V, U = model["V"], model["U"]
    for i, c in enumerate(pred.index):
        feats = sorted(condition_features(c, mode), key=str)
        if len(feats) == 2 and ok.iloc[i]:
            ua, ub = U.get(feats[0]), U.get(feats[1])
            if ua is not None and ub is not None:
                out[i] += (ua * ub) @ V
    return pd.DataFrame(out, index=pred.index, columns=pred.columns), ok


# --------------------------------------------------------------------------- #
# 3) 交互作用 kNN（遺伝子を共有する学習ペアの残差平均）
# --------------------------------------------------------------------------- #
def fit_interaction_knn(train_means: pd.DataFrame, mode: str = "set") -> dict:
    """学習ペアの epsilon を遺伝子ごとに集計する（遺伝子を共有するペアの平均）。"""
    base = fit_additive_single(train_means, mode=mode)
    pairs = _pair_vocab(list(train_means.index), mode)
    usable = [p for p in pairs
              if all((f,) in train_means.index for f in condition_features(p, mode))]
    if base["ctrl"] is None or not usable:
        return {"mode": mode, "base": base, "by_gene": {}, "global": None,
                "genes": list(train_means.columns), "n_train_pairs": 0}
    R = residual_table(train_means, usable, mode=mode)
    by_gene: dict = {}
    for key, row in zip(R.index, R.to_numpy(dtype=float)):
        for f in condition_features(key, mode):
            by_gene.setdefault(f, []).append(row)
    return {"mode": mode, "base": base,
            "by_gene": {g: np.mean(v, axis=0) for g, v in by_gene.items()},
            "global": R.to_numpy(dtype=float).mean(axis=0),
            "genes": list(train_means.columns), "n_train_pairs": len(usable)}


def predict_interaction_knn(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """base + (ペアの 2 遺伝子それぞれの平均残差の平均)。どちらの遺伝子も学習ペアに
    現れない場合は全体平均を使う。学習ペアが無い場合は base のまま。"""
    mode = model["mode"]
    pred, ok = predict_additive_single(model["base"], conditions)
    out = pred.to_numpy(dtype=float).copy()
    bg, gl = model["by_gene"], model["global"]
    for i, c in enumerate(pred.index):
        feats = sorted(condition_features(c, mode), key=str)
        if len(feats) == 2 and ok.iloc[i] and bg:
            vs = [bg[f] for f in feats if f in bg]
            out[i] += np.mean(vs, axis=0) if vs else gl
    return pd.DataFrame(out, index=pred.index, columns=pred.columns), ok


# --------------------------------------------------------------------------- #
# 4) 埋め込み ridge（14 GenePert の線形回帰と同じ形。CPU で軽量）
# --------------------------------------------------------------------------- #
def fit_embedding_ridge(train_means: pd.DataFrame, embeddings: dict, alpha: float = 0.1,
                        mode: str = "set") -> dict:
    """条件の特徴量 = 構成遺伝子の埋め込みの和を L2 正規化したもの → 発現平均を ridge 回帰。

    GenePert（14）の `populate_X_y` + `sklearn.linear_model.Ridge` と同じ形
    （`/data/rba/processed/14_GenePert/src/GenePert/GenePertExperiment.py` L140–205, L289–291）。
    埋め込みの無い条件（対照を含む）は学習から除く（原著は乱数ベクトルを与えるが、
    乱数の寄与を学習曲線に混ぜないため本実装では除外する。逸脱として報告する）。
    """
    rows, Y = [], []
    for c in train_means.index:
        feats = sorted(condition_features(c, mode), key=str)
        if not feats or any(f not in embeddings for f in feats):
            continue
        v = np.sum([np.asarray(embeddings[f], dtype=float) for f in feats], axis=0)
        n = np.linalg.norm(v)
        if n == 0:
            continue
        rows.append(v / n)
        Y.append(train_means.loc[[c]].iloc[0].to_numpy(dtype=float))
    if not rows:
        return {"mode": mode, "coef": None, "intercept": None, "genes": list(train_means.columns),
                "alpha": alpha, "n_train": 0}
    X = np.array(rows)
    Y = np.array(Y)
    xm, ym = X.mean(axis=0), Y.mean(axis=0)
    Xc, Yc = X - xm, Y - ym
    n, d = Xc.shape
    if d > n:  # 双対形（数学的に同一。GenePT 埋め込みは 3,072 次元・条件数は数百なので高速）
        W = Xc.T @ np.linalg.solve(Xc @ Xc.T + alpha * np.eye(n), Yc)
    else:
        W = np.linalg.solve(Xc.T @ Xc + alpha * np.eye(d), Xc.T @ Yc)
    return {"mode": mode, "coef": W, "x_mean": xm, "y_mean": ym,
            "genes": list(train_means.columns), "alpha": alpha, "n_train": X.shape[0]}


def predict_embedding_ridge(model: dict, conditions: Sequence, embeddings: dict
                            ) -> tuple[pd.DataFrame, pd.Series]:
    mode = model["mode"]
    conds = [canonical_condition(c, mode=mode) for c in conditions]
    G = len(model["genes"])
    out = np.full((len(conds), G), np.nan)
    ok = np.zeros(len(conds), dtype=bool)
    if model.get("coef") is not None:
        for i, c in enumerate(conds):
            feats = sorted(condition_features(c, mode), key=str)
            if not feats or any(f not in embeddings for f in feats):
                continue
            v = np.sum([np.asarray(embeddings[f], dtype=float) for f in feats], axis=0)
            n = np.linalg.norm(v)
            if n == 0:
                continue
            out[i] = (v / n - model["x_mean"]) @ model["coef"] + model["y_mean"]
            ok[i] = True
    idx = pd.Index(conds, tupleize_cols=False)
    return pd.DataFrame(out, index=idx, columns=model["genes"]), pd.Series(ok, index=idx, name="applicable")


# --------------------------------------------------------------------------- #
# 5) シミュレーション（計画 §9.5 の 4E.3）
# --------------------------------------------------------------------------- #
def simulate_pseudobulk(n_single: int = 40, n_combo: int = 100, n_genes: int = 200,
                        main_scale: float = 1.0, inter_scale: float = 0.3,
                        inter_rank: int = 2, inter_sparsity: float = 0.0,
                        structure: str = "lowrank", noise: float = 0.1,
                        cells_per_cond: int = 100, seed: int = 0) -> dict:
    """人工データの条件平均（pseudobulk）を生成する。

    structure（非加法的効果の生成過程）:
      - "lowrank"   : eps_AB = sum_r u[A,r] u[B,r] v[r,:]（低ランクモデルに有利）
      - "sparse"    : ごく一部のペアだけに大きな eps（残りは 0）
      - "random"    : すべてのペアで独立な完全ランダム eps（構造なし）
      - "additive_gene": eps_AB = w[A,:] + w[B,:]（遺伝子ごとの「主効果的」交互作用。
                      主効果の再パラメータ化で吸収されうる構造）
      - "none"      : eps = 0（純粋な加法モデル）
    inter_sparsity: eps を持つペアの割合を 1-inter_sparsity にする（0 なら全ペア）。
    noise: 条件平均に乗る観測ノイズの SD。実際に加える SD は noise/sqrt(cells_per_cond)
           （細胞平均のサンプリング誤差を模す）。
    戻り値: means（真値 + ノイズ）, means_true（ノイズなし）, pairs, singles, eps_true。
    """
    rng = np.random.default_rng(seed)
    singles = [f"G{i:04d}" for i in range(n_single)]
    all_pairs = [(singles[i], singles[j]) for i in range(n_single) for j in range(i + 1, n_single)]
    if n_combo > len(all_pairs):
        raise ValueError(f"n_combo={n_combo} > 可能なペア数 {len(all_pairs)}")
    sel = rng.choice(len(all_pairs), size=n_combo, replace=False)
    pairs = [all_pairs[i] for i in sorted(sel)]
    mu0 = rng.normal(0.0, 1.0, size=n_genes)
    delta = rng.normal(0.0, main_scale, size=(n_single, n_genes))
    sidx = {g: i for i, g in enumerate(singles)}

    if structure == "lowrank":
        U = rng.normal(0.0, 1.0, size=(n_single, inter_rank))
        V = rng.normal(0.0, 1.0, size=(inter_rank, n_genes))
        eps = np.array([(U[sidx[a]] * U[sidx[b]]) @ V for a, b in pairs])
    elif structure == "random":
        eps = rng.normal(0.0, 1.0, size=(n_combo, n_genes))
    elif structure == "sparse":
        eps = np.zeros((n_combo, n_genes))
        k = max(1, int(round(0.1 * n_combo)))
        hot = rng.choice(n_combo, size=k, replace=False)
        eps[hot] = rng.normal(0.0, 1.0, size=(k, n_genes))
    elif structure == "additive_gene":
        Wg = rng.normal(0.0, 1.0, size=(n_single, n_genes))
        eps = np.array([Wg[sidx[a]] + Wg[sidx[b]] for a, b in pairs])
    elif structure == "none":
        eps = np.zeros((n_combo, n_genes))
    else:
        raise ValueError(f"unknown structure {structure!r}")
    if eps.size and np.abs(eps).sum() > 0:
        eps = eps / np.sqrt((eps ** 2).mean()) * inter_scale
    if inter_sparsity > 0 and n_combo:
        off = rng.random(n_combo) < inter_sparsity
        eps[off] = 0.0

    idx, rows = [()], [mu0]
    for g in singles:
        idx.append((g,))
        rows.append(mu0 + delta[sidx[g]])
    for (a, b), e in zip(pairs, eps):
        idx.append(tuple(sorted((a, b))))
        rows.append(mu0 + delta[sidx[a]] + delta[sidx[b]] + e)
    M = np.array(rows)
    cols = [f"g{j}" for j in range(n_genes)]
    index = pd.Index(idx, tupleize_cols=False)
    means_true = pd.DataFrame(M, index=index, columns=cols)
    sd = noise / np.sqrt(max(1, cells_per_cond))
    means = pd.DataFrame(M + rng.normal(0.0, sd, size=M.shape), index=index, columns=cols)
    for df in (means, means_true):
        df.attrs["mode"] = "set"
    return {"means": means, "means_true": means_true,
            "pairs": [tuple(sorted(p)) for p in pairs], "singles": singles,
            "eps_true": pd.DataFrame(eps, index=pd.Index([tuple(sorted(p)) for p in pairs],
                                                         tupleize_cols=False), columns=cols),
            "noise_sd_per_condition": sd,
            "params": {"n_single": n_single, "n_combo": n_combo, "n_genes": n_genes,
                       "main_scale": main_scale, "inter_scale": inter_scale,
                       "inter_rank": inter_rank, "inter_sparsity": inter_sparsity,
                       "structure": structure, "noise": noise,
                       "cells_per_cond": cells_per_cond, "seed": seed}}
