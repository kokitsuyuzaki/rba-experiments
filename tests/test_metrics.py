"""scripts/rba_metrics.py の合成データ検証（Phase 4A、計画 v0.4 §9.2.2）。

期待値を手計算できる小さなデータで各尺度を検証し、計画 §9.2.4 で問う
「No-Change でも高いスコアが出ないか」「Pearson は効果の大きさの誤りを検出できるか」を
テストとして固定する。

Run:  /data/conda/envs/rba-additive/bin/python -m pytest -q tests/
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rba_metrics as rm  # noqa: E402

CTRL = np.array([1.0, 10.0, 100.0, 1000.0])
TRUE = np.array([2.0, 12.0, 103.0, 1004.0])  # delta = (1, 2, 3, 4)


def test01_perfect_prediction():
    s = rm.evaluate(TRUE, TRUE, CTRL)
    assert s["mse"] == pytest.approx(0.0)
    assert s["pearson_raw"] == pytest.approx(1.0)
    assert s["pearson_delta"] == pytest.approx(1.0)
    assert s["r2_delta"] == pytest.approx(1.0)
    assert s["direction_concordance"] == pytest.approx(1.0)
    assert s["magnitude_ratio"] == pytest.approx(1.0)
    assert s["normalized_mse_nochange"] == pytest.approx(0.0)


def test02_hand_computed_mse_and_delta():
    pred = np.array([2.0, 12.0, 103.0, 1000.0])  # 最後の遺伝子だけ 4 ずれる
    assert rm.mse(TRUE, pred) == pytest.approx(16.0 / 4)
    # delta 空間でも同じ差になる（ctrl を両辺から引くだけなので）
    assert rm.mse_delta(TRUE, pred, CTRL) == pytest.approx(4.0)


def test03_nochange_scores_high_on_raw_pearson():
    """No-Change 予測（= 対照）は生の発現の相関では 1 近くになるが、
    delta 空間の相関では定義できない（予測 delta が全ゼロ）。計画 §9.2.4 の中心的論点。"""
    s = rm.evaluate(TRUE, CTRL, CTRL)
    assert s["pearson_raw"] > 0.999
    assert np.isnan(s["pearson_delta"])
    assert s["normalized_mse_nochange"] == pytest.approx(1.0)
    assert s["magnitude_ratio"] == pytest.approx(0.0)


def test04_pearson_delta_blind_to_magnitude():
    """向きは正しいが大きさが半分の予測は、Pearson delta では 1 のまま。
    magnitude_ratio と MSE だけが誤りを検出する。"""
    pred = CTRL + 0.5 * (TRUE - CTRL)
    s = rm.evaluate(TRUE, pred, CTRL)
    assert s["pearson_delta"] == pytest.approx(1.0)
    assert s["spearman_delta"] == pytest.approx(1.0)
    assert s["direction_concordance"] == pytest.approx(1.0)
    assert s["magnitude_ratio"] == pytest.approx(0.5)
    assert s["mse_delta"] > 0
    assert s["r2_delta"] < 1.0


def test05_sign_flipped_prediction():
    pred = CTRL - (TRUE - CTRL)
    s = rm.evaluate(TRUE, pred, CTRL)
    assert s["pearson_delta"] == pytest.approx(-1.0)
    assert s["direction_concordance"] == pytest.approx(0.0)
    assert s["frac_opposite_direction"] == pytest.approx(1.0)
    assert s["magnitude_ratio"] == pytest.approx(1.0)  # 大きさは正しい
    assert s["normalized_mse_nochange"] == pytest.approx(4.0)  # (2d)^2 / d^2


def test06_normalized_mse_relative_to_nochange():
    """正規化 MSE が 1 を超えるのは No-Change より悪いときだけ。"""
    better = CTRL + 0.9 * (TRUE - CTRL)
    worse = CTRL + 3.0 * (TRUE - CTRL)
    assert rm.normalized_mse_nochange(TRUE, better, CTRL) == pytest.approx(0.01)
    assert rm.normalized_mse_nochange(TRUE, worse, CTRL) == pytest.approx(4.0)


def test07_gene_subset_changes_the_value():
    """評価遺伝子の選択で値が変わることを固定する（Top DEG 限定の効果）。"""
    pred = np.array([2.0, 12.0, 103.0, 1100.0])
    full = rm.mse(TRUE, pred)
    top = rm.mse(TRUE, pred, genes=[0, 1, 2])     # 誤差の大きい遺伝子を外す
    assert top == pytest.approx(0.0)
    assert full > top


def test08_rank_methods_respects_direction():
    mse_scores = {"good": 0.1, "bad": 1.0}
    assert rm.rank_methods(mse_scores, "mse") == ["good", "bad"]
    r_scores = {"good": 0.9, "bad": 0.1}
    assert rm.rank_methods(r_scores, "pearson_delta") == ["good", "bad"]
    # magnitude_ratio は 1 に近いほど良い
    mag = {"over": 1.4, "near": 1.05, "under": 0.5}
    assert rm.rank_methods(mag, "magnitude_ratio") == ["near", "over", "under"]


def test09_main_effect_only_vs_nonadditive_only():
    """主効果のみ正しい予測と非加法的効果のみ正しい予測を、
    全効果の尺度と非加法的効果の尺度で別々に評価できることを確認する。"""
    add = np.array([1.0, 2.0, 3.0, 4.0])
    eps = np.array([0.0, 0.0, 2.0, -2.0])
    observed = CTRL + add + eps
    main_only = CTRL + add             # epsilon = 0
    eps_only = CTRL + eps              # 主効果を落とした予測
    # 全効果では主効果のみのほうが良い
    assert rm.mse(observed, main_only) < rm.mse(observed, eps_only)
    # 非加法的効果だけを取り出すと、主効果のみの予測は epsilon を 0 と予測している
    pred_eps_main_only = (main_only - CTRL) - add
    pred_eps_eps_only = (eps_only - CTRL) - add
    assert rm.mse(eps, pred_eps_main_only) == pytest.approx((eps ** 2).mean())
    assert rm.mse(eps, pred_eps_eps_only) > 0


def test10_w2_zero_for_identical_and_penalizes_point_mass():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, size=(500, 3))
    assert rm.w2_per_gene(a, a) == pytest.approx(0.0, abs=1e-12)
    point = np.repeat(a.mean(axis=0, keepdims=True), 500, axis=0)
    # 平均は合っているが分布の幅がないので W2 は 0 にならない（§9.2.6 の注意点）
    assert rm.w2_per_gene(a, point) > 0.5


def test11_r2_can_be_negative():
    pred = CTRL.copy()  # No-Change
    assert rm.r2_delta(TRUE, pred, CTRL) < 0
