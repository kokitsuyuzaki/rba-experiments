"""scripts/rba_interaction.py の合成データ検証（Phase 4E、計画 v0.4 §9.1 H3・§9.5 の 4E）。

期待値を手計算できる小さなデータで、残差の定義・診断モデルの縮退条件・
サンプリング単位（細胞ではなく摂動組合せ）の保証を検証する。

Run:  /data/conda/envs/rba-additive/bin/python -m pytest -q tests/
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rba_additive as ra  # noqa: E402
import rba_interaction as ri  # noqa: E402


def _means(d, genes=("g0", "g1", "g2")):
    df = pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in d.items()}).T
    df.columns = list(genes)
    df.index = pd.Index([ra.canonical_condition(k) for k in d], tupleize_cols=False)
    df.attrs["mode"] = "set"
    return df


# --------------------------------------------------------------------------- #
# 残差 / r2_vs_zero
# --------------------------------------------------------------------------- #
def test01_residual_table_exact():
    m = _means({"ctrl": [1, 1, 1], "A+ctrl": [2, 1, 1], "ctrl+B": [1, 3, 1],
                "A+B": [4, 4, 1]})
    R = ri.residual_table(m, [("A", "B")])
    # eps = mu_AB - mu_A - mu_B + mu_0 = [4,4,1]-[2,1,1]-[1,3,1]+[1,1,1] = [2,1,0]
    assert R.shape == (1, 3)
    np.testing.assert_allclose(R.to_numpy()[0], [2.0, 1.0, 0.0])


def test02_residual_table_skips_unobserved_singles():
    m = _means({"ctrl": [1, 1, 1], "A+ctrl": [2, 1, 1], "A+B": [4, 4, 1]})
    R = ri.residual_table(m, [("A", "B")])
    assert R.shape == (0, 3)


def test03_residual_table_requires_control():
    m = _means({"A+ctrl": [2, 1, 1], "ctrl+B": [1, 3, 1], "A+B": [4, 4, 1]})
    with pytest.raises(ValueError):
        ri.residual_table(m, [("A", "B")])


def test04_r2_vs_zero():
    y = np.array([1.0, -1.0, 2.0])
    assert ri.r2_vs_zero(y, y) == pytest.approx(1.0)
    assert ri.r2_vs_zero(y, np.zeros(3)) == pytest.approx(0.0)
    assert ri.r2_vs_zero(y, -y) == pytest.approx(-3.0)
    assert np.isnan(ri.r2_vs_zero(np.zeros(3), np.zeros(3)))


# --------------------------------------------------------------------------- #
# サンプリング単位の保証
# --------------------------------------------------------------------------- #
def test05_assert_cell_disjoint_ok():
    cells = ["ctrl", "ctrl", "A+ctrl", "A+B", "A+B", "C+D"]
    info = ri.assert_cell_disjoint(cells, ["ctrl", "A+ctrl", "A+B"], ["C+D"])
    assert info["n_cells_train"] == 5 and info["n_cells_test"] == 1
    assert info["n_cells_shared"] == 0


def test06_assert_cell_disjoint_detects_shared_condition():
    cells = ["ctrl", "A+B", "C+D"]
    with pytest.raises(AssertionError):
        ri.assert_cell_disjoint(cells, ["ctrl", "A+B"], ["A+B"])
    # ラベルの順序違い（B+A）も同じ条件として検出される
    with pytest.raises(AssertionError):
        ri.assert_cell_disjoint(cells, ["ctrl", "A+B"], ["B+A"])


# --------------------------------------------------------------------------- #
# Ridge 交互作用モデル
# --------------------------------------------------------------------------- #
def test07_interaction_ridge_cannot_extrapolate_to_unseen_pair():
    """未観測ペアの指示変数は列に無いので、予測は主効果のみになる（診断上の性質）。"""
    m = _means({"ctrl": [0, 0, 0], "A+ctrl": [1, 0, 0], "ctrl+B": [0, 1, 0],
                "ctrl+C": [0, 0, 1], "A+B": [5, 5, 5]})
    mod = ri.fit_interaction_ridge(m, lam_main=1e-8, lam_int=1e-8)
    assert ("A", "B") in mod["pair_vocab"] and ("A", "C") not in mod["pair_vocab"]
    p = ri.predict_interaction_ridge(mod, [("A", "B"), ("A", "C")])
    # 観測済みペアはほぼ完全に当てはまる
    np.testing.assert_allclose(p.loc[[("A", "B")]].to_numpy()[0], [5, 5, 5], atol=1e-3)
    # 未観測ペアは主効果のみ（交互作用の寄与 0）
    ac = p.loc[[("A", "C")]].to_numpy()[0]
    assert abs(ac[2] - 1.0) < 0.3 and ac[1] < 0.3


# --------------------------------------------------------------------------- #
# 低ランク交互作用モデル
# --------------------------------------------------------------------------- #
def test08_lowrank_recovers_rank1_interaction():
    """rank-1 の真の交互作用を、十分なペアがあれば未観測ペアでも回復できる。"""
    sim = ri.simulate_pseudobulk(n_single=12, n_combo=55, n_genes=30, main_scale=1.0,
                                 inter_scale=1.0, inter_rank=1, structure="lowrank",
                                 noise=0.0, seed=3)
    means = sim["means"]
    test_pairs = sim["pairs"][:5]
    train = means.drop(index=pd.Index(test_pairs, tupleize_cols=False))
    mod = ri.fit_lowrank_interaction(train, rank=1, lam_u=1e-3, lam_v=1e-3,
                                     n_init=4, max_iter=80, seed=1)
    pred, ok = ri.predict_lowrank_interaction(mod, test_pairs)
    assert ok.all()
    base = ra.fit_additive_single(train)
    bpred, _ = ra.predict_additive_single(base, test_pairs)
    truth = means.loc[pd.Index(test_pairs, tupleize_cols=False)].to_numpy()
    err_lr = ((pred.to_numpy() - truth) ** 2).mean()
    err_add = ((bpred.to_numpy() - truth) ** 2).mean()
    assert err_lr < 0.25 * err_add


def test09_lowrank_degenerates_to_additive_without_pairs():
    """学習ペアが無ければ Additive-Single と同じ予測になる。"""
    m = _means({"ctrl": [0, 0, 0], "A+ctrl": [1, 0, 0], "ctrl+B": [0, 1, 0]})
    mod = ri.fit_lowrank_interaction(m, rank=2, seed=0)
    assert mod["n_train_pairs"] == 0 and mod["fallback"]
    pred, ok = ri.predict_lowrank_interaction(mod, [("A", "B")])
    base, _ = ra.predict_additive_single(ra.fit_additive_single(m), [("A", "B")])
    np.testing.assert_allclose(pred.to_numpy(), base.to_numpy())


def test10_lowrank_not_applicable_without_control():
    m = _means({"A+ctrl": [1, 0, 0], "ctrl+B": [0, 1, 0], "A+B": [1, 1, 1]})
    mod = ri.fit_lowrank_interaction(m, rank=1, seed=0)
    pred, ok = ri.predict_lowrank_interaction(mod, [("A", "B")])
    assert not ok.any() and np.isnan(pred.to_numpy()).all()


# --------------------------------------------------------------------------- #
# 交互作用 kNN
# --------------------------------------------------------------------------- #
def test11_interaction_knn_averages_shared_gene_residuals():
    m = _means({"ctrl": [0, 0, 0], "A+ctrl": [0, 0, 0], "ctrl+B": [0, 0, 0],
                "ctrl+C": [0, 0, 0], "A+B": [2, 0, 0], "A+C": [4, 0, 0]})
    mod = ri.fit_interaction_knn(m)
    # eps(A,B)=[2,0,0], eps(A,C)=[4,0,0] -> by_gene[A]=[3,0,0], [B]=[2,0,0], [C]=[4,0,0]
    np.testing.assert_allclose(mod["by_gene"]["A"], [3.0, 0.0, 0.0])
    pred, ok = ri.predict_interaction_knn(mod, [("B", "C")])
    # B と C の平均 = ([2,0,0]+[4,0,0])/2 = [3,0,0]
    np.testing.assert_allclose(pred.to_numpy()[0], [3.0, 0.0, 0.0])
    assert ok.all()


# --------------------------------------------------------------------------- #
# 埋め込み ridge
# --------------------------------------------------------------------------- #
def test12_embedding_ridge_linear_recovery():
    rng = np.random.default_rng(0)
    emb = {f"G{i}": rng.normal(size=8) for i in range(10)}
    W = rng.normal(size=(8, 3))
    rows, idx = [], []
    for i in range(10):
        for j in range(i + 1, 10):
            v = emb[f"G{i}"] + emb[f"G{j}"]
            rows.append(v / np.linalg.norm(v) @ W)
            idx.append((f"G{i}", f"G{j}"))
    df = pd.DataFrame(rows, index=pd.Index(idx, tupleize_cols=False), columns=["g0", "g1", "g2"])
    df.attrs["mode"] = "set"
    train = df.iloc[:40]
    mod = ri.fit_embedding_ridge(train, emb, alpha=1e-8)
    pred, ok = ri.predict_embedding_ridge(mod, list(df.index[40:]), emb)
    assert ok.all()
    np.testing.assert_allclose(pred.to_numpy(), df.iloc[40:].to_numpy(), atol=1e-4)


def test13_embedding_ridge_marks_missing_embedding():
    emb = {"A": np.ones(4)}
    m = _means({"ctrl": [0, 0, 0], "A+ctrl": [1, 1, 1]})
    mod = ri.fit_embedding_ridge(m, emb, alpha=1.0)
    assert mod["n_train"] == 1
    pred, ok = ri.predict_embedding_ridge(mod, [("A", "B")], emb)
    assert not ok.any() and np.isnan(pred.to_numpy()).all()


# --------------------------------------------------------------------------- #
# シミュレーション生成過程
# --------------------------------------------------------------------------- #
def test14_simulate_structures_and_scale():
    for st in ("lowrank", "sparse", "random", "additive_gene", "none"):
        sim = ri.simulate_pseudobulk(n_single=10, n_combo=20, n_genes=15,
                                     inter_scale=0.5, structure=st, noise=0.0, seed=1)
        eps = sim["eps_true"].to_numpy()
        assert eps.shape == (20, 15)
        if st == "none":
            assert np.allclose(eps, 0.0)
        else:
            assert np.sqrt((eps ** 2).mean()) == pytest.approx(0.5, rel=1e-6)
        # 真値はノイズ 0 のとき means と一致
        np.testing.assert_allclose(sim["means"].to_numpy(), sim["means_true"].to_numpy())
        # 分解が正しく成り立つ
        R = ri.residual_table(sim["means_true"], sim["pairs"])
        np.testing.assert_allclose(R.to_numpy(), eps, atol=1e-9)


def test15_simulate_sparsity_and_noise():
    sim = ri.simulate_pseudobulk(n_single=10, n_combo=40, n_genes=10, structure="random",
                                 inter_sparsity=0.5, noise=0.0, seed=2)
    zero_rows = (np.abs(sim["eps_true"].to_numpy()).sum(axis=1) == 0).sum()
    assert 10 <= zero_rows <= 30
    s1 = ri.simulate_pseudobulk(n_single=8, n_combo=10, n_genes=5, noise=1.0,
                                cells_per_cond=100, seed=5)
    assert s1["noise_sd_per_condition"] == pytest.approx(0.1)
    assert not np.allclose(s1["means"].to_numpy(), s1["means_true"].to_numpy())


def test16_simulate_rejects_too_many_combos():
    with pytest.raises(ValueError):
        ri.simulate_pseudobulk(n_single=5, n_combo=100)
