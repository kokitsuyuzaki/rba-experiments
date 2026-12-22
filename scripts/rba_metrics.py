"""評価尺度の共通実装（Phase 4A Metric Audit）。

事前登録: docs/experiment_plan.md v0.4 §9.2。

方針:
  - 原著の評価関数を置き換えるためのものではない。原著の実装と**照合**し、
    論文間で同名の尺度の定義が違う場合にその差を明示するために使う。
  - すべての尺度は pseudobulk（条件ごとの平均発現ベクトル）に対して定義する。
    細胞分布に対する尺度（Wasserstein 等）は別途 `w2_per_gene` を用いる。
  - 向きは `HIGHER_IS_BETTER` で管理する。順位付けの際は必ずこれを参照すること。

引数の共通規約:
  y_true : 実測の平均発現ベクトル（当該条件）
  y_pred : 予測の平均発現ベクトル（当該条件）
  ctrl   : 対照の平均発現ベクトル（delta 系の尺度で使う）
  genes  : 評価対象の列（None なら全列）
"""
from __future__ import annotations

from typing import Callable, Sequence

import numpy as np

__all__ = ["METRICS", "HIGHER_IS_BETTER", "evaluate", "w2_per_gene",
           "direction_concordance", "rank_methods"]


def _prep(y_true, y_pred, ctrl=None, genes=None):
    y_true = np.asarray(y_true, dtype=np.float64).ravel()
    y_pred = np.asarray(y_pred, dtype=np.float64).ravel()
    c = None if ctrl is None else np.asarray(ctrl, dtype=np.float64).ravel()
    if genes is not None:
        idx = np.asarray(genes)
        y_true, y_pred = y_true[idx], y_pred[idx]
        if c is not None:
            c = c[idx]
    return y_true, y_pred, c


def _pearson(a: np.ndarray, b: np.ndarray) -> float:
    if a.size < 2 or a.std() == 0 or b.std() == 0:
        return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def _rankdata(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(x.size, dtype=np.float64)
    ranks[order] = np.arange(1, x.size + 1, dtype=np.float64)
    # 同順位の平均化
    sx = x[order]
    i = 0
    while i < sx.size:
        j = i
        while j + 1 < sx.size and sx[j + 1] == sx[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return ranks


# --------------------------------------------------------------------------- #
# 個々の尺度
# --------------------------------------------------------------------------- #
def mse(y_true, y_pred, ctrl=None, genes=None) -> float:
    t, p, _ = _prep(y_true, y_pred, ctrl, genes)
    return float(((t - p) ** 2).mean())


def rmse(y_true, y_pred, ctrl=None, genes=None) -> float:
    return float(np.sqrt(mse(y_true, y_pred, ctrl, genes)))


def mse_delta(y_true, y_pred, ctrl, genes=None) -> float:
    """対照との差分に対する MSE。"""
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    return float((((t - c) - (p - c)) ** 2).mean())


def normalized_mse_nochange(y_true, y_pred, ctrl, genes=None) -> float:
    """No-Change 予測（= 対照）の MSE で割った正規化 MSE。

    GEARS 系の「normalized MSE」に相当する。1 を超えると No-Change より悪い。
    """
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    den = float(((t - c) ** 2).mean())
    return float(((t - p) ** 2).mean() / den) if den > 0 else np.nan


def pearson_raw(y_true, y_pred, ctrl=None, genes=None) -> float:
    """生の発現量に対する Pearson 相関。

    発現量の桁の広がりが支配的になるため高い値が出やすい。Metric Audit では
    `pearson_delta` と必ず併記すること。
    """
    t, p, _ = _prep(y_true, y_pred, ctrl, genes)
    return _pearson(t, p)


def pearson_delta(y_true, y_pred, ctrl, genes=None) -> float:
    """対照との差分に対する Pearson 相関。"""
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    return _pearson(t - c, p - c)


def spearman_raw(y_true, y_pred, ctrl=None, genes=None) -> float:
    t, p, _ = _prep(y_true, y_pred, ctrl, genes)
    if t.size < 2:
        return np.nan
    return _pearson(_rankdata(t), _rankdata(p))


def spearman_delta(y_true, y_pred, ctrl, genes=None) -> float:
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    if t.size < 2:
        return np.nan
    return _pearson(_rankdata(t - c), _rankdata(p - c))


def r2_raw(y_true, y_pred, ctrl=None, genes=None) -> float:
    """決定係数（1 - SSE/SST、SST は y_true の分散）。"""
    t, p, _ = _prep(y_true, y_pred, ctrl, genes)
    sst = float(((t - t.mean()) ** 2).sum())
    return float(1.0 - ((t - p) ** 2).sum() / sst) if sst > 0 else np.nan


def r2_delta(y_true, y_pred, ctrl, genes=None) -> float:
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    dt, dp = t - c, p - c
    sst = float(((dt - dt.mean()) ** 2).sum())
    return float(1.0 - ((dt - dp) ** 2).sum() / sst) if sst > 0 else np.nan


def direction_concordance(y_true, y_pred, ctrl, genes=None) -> float:
    """対照からの変化の向きが一致した遺伝子の割合（0 の遺伝子は分母から外す）。"""
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    st, sp = np.sign(t - c), np.sign(p - c)
    m = st != 0
    return float((st[m] == sp[m]).mean()) if m.any() else np.nan


def frac_opposite_direction(y_true, y_pred, ctrl, genes=None) -> float:
    """向きが逆になった遺伝子の割合。"""
    v = direction_concordance(y_true, y_pred, ctrl, genes)
    return np.nan if not np.isfinite(v) else float(1.0 - v)


def magnitude_ratio(y_true, y_pred, ctrl, genes=None) -> float:
    """予測した効果の大きさ / 実測の効果の大きさ（L2 ノルム比）。

    1 より小さければ効果を過小評価、大きければ過大評価。相関では検出できない
    「向きは正しいが大きさが違う」誤りを明示するための尺度。
    """
    t, p, c = _prep(y_true, y_pred, ctrl, genes)
    den = float(np.sqrt(((t - c) ** 2).sum()))
    return float(np.sqrt(((p - c) ** 2).sum()) / den) if den > 0 else np.nan


METRICS: dict[str, Callable] = {
    "mse": mse,
    "rmse": rmse,
    "mse_delta": mse_delta,
    "normalized_mse_nochange": normalized_mse_nochange,
    "pearson_raw": pearson_raw,
    "pearson_delta": pearson_delta,
    "spearman_raw": spearman_raw,
    "spearman_delta": spearman_delta,
    "r2_raw": r2_raw,
    "r2_delta": r2_delta,
    "direction_concordance": direction_concordance,
    "frac_opposite_direction": frac_opposite_direction,
    "magnitude_ratio": magnitude_ratio,
}

HIGHER_IS_BETTER: dict[str, bool | None] = {
    "mse": False,
    "rmse": False,
    "mse_delta": False,
    "normalized_mse_nochange": False,
    "pearson_raw": True,
    "pearson_delta": True,
    "spearman_raw": True,
    "spearman_delta": True,
    "r2_raw": True,
    "r2_delta": True,
    "direction_concordance": True,
    "frac_opposite_direction": False,
    # 1 に近いほど良い（大小では評価できない）。順位付けに使う場合は |x-1| を使うこと。
    "magnitude_ratio": None,
}

_NEEDS_CTRL = {"mse_delta", "normalized_mse_nochange", "pearson_delta", "spearman_delta",
               "r2_delta", "direction_concordance", "frac_opposite_direction",
               "magnitude_ratio"}


def evaluate(y_true, y_pred, ctrl=None, genes=None,
             metrics: Sequence[str] | None = None) -> dict[str, float]:
    """指定した尺度をまとめて計算する。ctrl が無い尺度は NaN を返す。"""
    names = list(METRICS) if metrics is None else list(metrics)
    out = {}
    for name in names:
        fn = METRICS[name]
        if name in _NEEDS_CTRL and ctrl is None:
            out[name] = np.nan
        else:
            out[name] = fn(y_true, y_pred, ctrl, genes) if name in _NEEDS_CTRL \
                else fn(y_true, y_pred, ctrl, genes)
    return out


def w2_per_gene(x_true, x_pred) -> float:
    """細胞分布に対する 1 次元 Wasserstein-2 距離を遺伝子ごとに計算し平均する。

    x_true, x_pred は (細胞 × 遺伝子)。細胞数が異なる場合は分位点で揃える。
    決定論的な平均予測に対してこの尺度を使うと、分布の幅がゼロとみなされ
    必ず不利になる。計画 §9.2.6 のとおり、平均予測と生成モデルを無条件に
    この尺度で比較してはならない。
    """
    a = np.asarray(x_true, dtype=np.float64)
    b = np.asarray(x_pred, dtype=np.float64)
    q = np.linspace(0.0, 1.0, 101)
    qa = np.quantile(a, q, axis=0)
    qb = np.quantile(b, q, axis=0)
    return float(np.sqrt(((qa - qb) ** 2).mean(axis=0)).mean())


def rank_methods(scores: dict[str, float], metric: str) -> list[str]:
    """尺度の向きを考慮して手法名を良い順に並べる。"""
    hib = HIGHER_IS_BETTER.get(metric)
    items = [(k, v) for k, v in scores.items() if np.isfinite(v)]
    if hib is None:  # magnitude_ratio: 1 に近いほど良い
        items.sort(key=lambda kv: abs(kv[1] - 1.0))
    else:
        items.sort(key=lambda kv: kv[1], reverse=bool(hib))
    return [k for k, _ in items]
