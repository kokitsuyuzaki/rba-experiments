"""scripts/rba_effects.py の合成データ検証（Phase 4C/4D、計画 v0.4 §9.4・§9.5）。

期待値を手計算できる小さなデータを使い、分解・ノルム比・split-half・downsampling を検証する。

Run:  /data/conda/envs/rba-additive/bin/python -m pytest -q tests/
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rba_effects as re  # noqa: E402


def test01_find_triples_basic():
    conds = ["ctrl", "A+ctrl", "ctrl+B", "A+B", "C+ctrl", "C+D", "A+B+C"]
    tr = re.find_triples(conds)
    keys = sorted(t.key for t in tr)
    # A+B のみ両方の単独が観測されている。C+D は D の単独が無い。三重は対象外。
    assert keys == ["A+B"]
    t = tr[0]
    assert t.combo == "A+B" and t.control == "ctrl"
    assert {t.single_a, t.single_b} == {"A+ctrl", "ctrl+B"}


def test02_decompose_exact():
    mu0 = np.array([1.0, 2.0, 3.0])
    muA = np.array([2.0, 2.0, 3.0])   # delta_a = (1, 0, 0)
    muB = np.array([1.0, 4.0, 3.0])   # delta_b = (0, 2, 0)
    muAB = np.array([3.0, 4.0, 8.0])  # observed = (2, 2, 5)
    d = re.decompose(mu0, muA, muB, muAB)
    assert np.allclose(d["delta_a"], [1, 0, 0])
    assert np.allclose(d["delta_b"], [0, 2, 0])
    assert np.allclose(d["additive"], [1, 2, 0])
    assert np.allclose(d["observed"], [2, 2, 5])
    # epsilon = observed - additive = (1, 0, 5)
    assert np.allclose(d["epsilon"], [1, 0, 5])


def test03_pure_additive_has_zero_epsilon():
    rng = np.random.default_rng(0)
    mu0 = rng.normal(5, 1, 20)
    da, db = rng.normal(0, 1, 20), rng.normal(0, 1, 20)
    d = re.decompose(mu0, mu0 + da, mu0 + db, mu0 + da + db)
    assert np.allclose(d["epsilon"], 0.0, atol=1e-12)


def test04_effect_table_norms_and_nonorthogonality():
    means = pd.DataFrame(
        [[1.0, 2.0, 3.0], [2.0, 2.0, 3.0], [1.0, 4.0, 3.0], [3.0, 4.0, 8.0]],
        index=pd.Index(["ctrl", "A+ctrl", "ctrl+B", "A+B"], name="condition"),
    )
    tr = re.find_triples(means.index)
    tab = re.effect_table(means, tr)
    assert len(tab) == 1
    row = tab.iloc[0]
    # additive = (1,2,0): L1 = 3, L2 = sqrt(5); epsilon = (1,0,5): L1 = 6, L2 = sqrt(26)
    assert row["additive_l1"] == pytest.approx(3.0)
    assert row["additive_l2"] == pytest.approx(np.sqrt(5))
    assert row["epsilon_l1"] == pytest.approx(6.0)
    assert row["epsilon_l2"] == pytest.approx(np.sqrt(26))
    assert row["ratio_l2"] == pytest.approx(np.sqrt(26) / np.sqrt(5))
    # 内積 = 1*1 + 2*0 + 0*5 = 1 -> 直交しない（§9.4.4 の確認）
    assert row["dot_additive_epsilon"] == pytest.approx(1.0)
    assert row["cos_additive_epsilon"] == pytest.approx(1.0 / (np.sqrt(5) * np.sqrt(26)))


def test05_squared_norms_do_not_add_up():
    """二乗ノルムの和が観測効果の二乗ノルムに一致しないことを明示的に確認する。

    これが成り立たないからこそ、二乗ノルム比を説明分散率と解釈してはならない。
    """
    means = pd.DataFrame(
        [[1.0, 2.0, 3.0], [2.0, 2.0, 3.0], [1.0, 4.0, 3.0], [3.0, 4.0, 8.0]],
        index=pd.Index(["ctrl", "A+ctrl", "ctrl+B", "A+B"], name="condition"),
    )
    tab = re.effect_table(means, re.find_triples(means.index))
    row = tab.iloc[0]
    lhs = row["additive_l2"] ** 2 + row["epsilon_l2"] ** 2
    rhs = row["observed_l2"] ** 2
    assert lhs != pytest.approx(rhs)
    # 差はちょうど 2 * 内積
    assert rhs - lhs == pytest.approx(2 * row["dot_additive_epsilon"])


def test06_pseudobulk_matrix_mean_and_subset():
    X = np.array([[0.0, 0.0], [2.0, 4.0], [10.0, 10.0], [20.0, 30.0]])
    conds = ["a", "a", "b", "b"]
    pb = re.pseudobulk_matrix(X, conds, genes=["g1", "g2"])
    assert np.allclose(pb.loc["a"], [1.0, 2.0])
    assert np.allclose(pb.loc["b"], [15.0, 20.0])
    # cell_index で部分集合を使う
    pb2 = re.pseudobulk_matrix(X, conds, genes=["g1", "g2"], cell_index=[0, 2])
    assert np.allclose(pb2.loc["a"], [0.0, 0.0])
    assert np.allclose(pb2.loc["b"], [10.0, 10.0])


def test07_split_half_splits_control_too():
    rng = np.random.default_rng(1)
    X = np.repeat(np.arange(12, dtype=float)[:, None], 3, axis=1)
    conds = ["ctrl"] * 6 + ["A+ctrl"] * 6
    a, b, dropped = re.split_half_pseudobulk(X, conds, ["ctrl", "A+ctrl"], rng)
    assert dropped == []
    assert list(a.index) == ["ctrl", "A+ctrl"]
    # 2 つの半分は重複しない細胞から作られる -> 一般に値が異なる
    assert not np.allclose(a.loc["ctrl"], b.loc["ctrl"])
    # 両半分の平均は全体平均に一致する（6 細胞を 3+3 に分けるため）
    assert np.allclose((a.loc["ctrl"] + b.loc["ctrl"]) / 2, np.arange(6).mean())


def test08_split_half_drops_small_conditions():
    rng = np.random.default_rng(2)
    X = np.zeros((5, 2))
    conds = ["a", "a", "a", "a", "b"]
    a, b, dropped = re.split_half_pseudobulk(X, conds, ["a", "b"], rng, min_cells=4)
    assert dropped == ["b"] and list(a.index) == ["a"]


def test09_downsample_respects_n_and_drops():
    rng = np.random.default_rng(3)
    X = np.repeat(np.arange(10, dtype=float)[:, None], 2, axis=1)
    conds = ["a"] * 7 + ["b"] * 3
    out, dropped = re.downsample_pseudobulk(X, conds, ["a", "b"], n_cells=5, rng=rng)
    assert dropped == ["b"] and list(out.index) == ["a"]
    # 抽出された 5 細胞の平均なので、a の全細胞 (0..6) の範囲に入る
    assert 0.0 <= out.loc["a"].iloc[0] <= 6.0


def test10_reliability_identity_and_opposite():
    v = np.array([1.0, -2.0, 3.0, 0.5])
    same = re.reliability(v, v)
    assert same["pearson"] == pytest.approx(1.0)
    assert same["ccc"] == pytest.approx(1.0)
    assert same["rel_l2"] == pytest.approx(0.0)
    opp = re.reliability(v, -v)
    assert opp["pearson"] == pytest.approx(-1.0)


def test11_spearman_brown_monotone():
    assert re.spearman_brown(0.5) == pytest.approx(2 * 0.5 / 1.5)
    assert re.spearman_brown(1.0) == pytest.approx(1.0)
    assert re.spearman_brown(0.0) == pytest.approx(0.0)


def test12_canonical_labels_pools_both_orientations():
    """GEARS 版 Norman のように単独摂動が 2 ラベルに分かれている場合、
    正規ラベルに揃えると両向きの細胞がまとめて集約されることを確認する。"""
    raw = ["ctrl", "KLF1+ctrl", "ctrl+KLF1", "A+B", "B+A", "ctrl"]
    lab = re.canonical_labels(raw)
    assert list(lab) == ["ctrl", "KLF1", "KLF1", "A+B", "A+B", "ctrl"]
    # 正規ラベルで pseudobulk を取ると両向きの細胞が 1 行にまとまる
    X = np.array([[0.0], [2.0], [4.0], [10.0], [20.0], [6.0]])
    pb = re.pseudobulk_matrix(X, lab, genes=["g"])
    assert pb.loc["KLF1", "g"] == pytest.approx(3.0)   # (2 + 4) / 2
    assert pb.loc["A+B", "g"] == pytest.approx(15.0)   # (10 + 20) / 2
    assert pb.loc["ctrl", "g"] == pytest.approx(3.0)   # (0 + 6) / 2
    # 生ラベルのままだと 4 行に分かれ、片方しか単独摂動に採用されない
    tr_raw = re.find_triples(raw)
    tr_can = re.find_triples(pd.unique(lab))
    assert [t.key for t in tr_raw] == [] or all(t.key != "A+B" or
           t.single_a in ("A+ctrl", "ctrl+A") for t in tr_raw)
    assert [t.key for t in tr_can] == []  # A, B の単独条件は無いので三つ組も無い


def test13_canonical_labels_then_find_triples():
    raw = ["ctrl", "A+ctrl", "ctrl+A", "ctrl+B", "A+B"]
    lab = pd.unique(re.canonical_labels(raw))
    assert sorted(lab) == ["A", "A+B", "B", "ctrl"]
    tr = re.find_triples(lab)
    assert len(tr) == 1
    t = tr[0]
    assert t.combo == "A+B" and t.single_a == "A" and t.single_b == "B" and t.control == "ctrl"
