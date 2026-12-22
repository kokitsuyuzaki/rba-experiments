"""主効果・非加法的効果の分解と再現性評価の共通関数（Phase 4C / 4D）。

事前登録: docs/experiment_plan.md v0.4 §9.4, §9.5。

定義（条件ごとの平均発現ベクトル）:
    delta_A   = mu_A  - mu_0
    delta_B   = mu_B  - mu_0
    additive  = delta_A + delta_B
    observed  = mu_AB - mu_0
    epsilon   = mu_AB - mu_A - mu_B + mu_0   (= observed - additive)

注意（計画 §9.4.4）:
    additive と epsilon は直交しないため、二乗ノルム比を説明分散率と解釈してはならない。
    本モジュールは norm 比とあわせて cos 類似度・内積も返す。

本モジュールは評価専用である。ここで計算した残差をモデルの学習に使ってはならない（§9.4.6）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

from rba_additive import CTRL_TOKENS, canonical_condition

__all__ = [
    "Triple",
    "canonical_labels",
    "find_triples",
    "pseudobulk_matrix",
    "decompose",
    "effect_table",
    "split_half_pseudobulk",
    "downsample_pseudobulk",
    "reliability",
]


# --------------------------------------------------------------------------- #
# 条件の組み立て
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Triple:
    """単独摂動が両方とも観測されている二重摂動条件。"""

    combo: str          # 元データでの二重摂動条件ラベル
    gene_a: str
    gene_b: str
    single_a: str       # 元データでの単独摂動条件ラベル
    single_b: str
    control: str

    @property
    def key(self) -> str:
        return f"{self.gene_a}+{self.gene_b}"


def _gene_set(label: str, sep: str = "+") -> frozenset:
    key = canonical_condition(label, sep=sep)
    return frozenset(key)


def canonical_labels(conditions: Iterable[str], sep: str = "+",
                     control_label: str = "ctrl") -> np.ndarray:
    """生の条件ラベルを、位置を区別しない正規ラベルに写す。

    GEARS 版 Norman では同じ単独摂動が `KLF1+ctrl` と `ctrl+KLF1` の 2 ラベルに
    分かれている（105 遺伝子中 47 遺伝子が該当し、片方のラベルだけを使うと
    その遺伝子の細胞の約 43% を捨てることになる）。
    本モジュールの関数（`pseudobulk_matrix`, `split_half_pseudobulk`,
    `downsample_pseudobulk`, `find_triples`）に渡す前にこの関数でラベルを揃えると、
    両向きの細胞がまとめて集約される。

    `mode="positional"`（guide 位置を区別する解析）ではこの関数を使ってはならない。

    返り値の正規ラベル: 対照は `control_label`、単独は `A`、二重は `A+B`（辞書順）。
    """
    out = []
    for c in conditions:
        genes = sorted(canonical_condition(str(c), sep=sep))
        out.append(control_label if not genes else sep.join(genes))
    return np.asarray(out, dtype=object)


def find_triples(conditions: Iterable[str], sep: str = "+",
                 control_label: str | None = None) -> list[Triple]:
    """観測条件のラベル列から、分解可能な (AB, A, B, ctrl) の組を列挙する。

    「観測されている」とは、その条件のラベルが `conditions` に存在することを指す。
    学習・テストの区別はしない（分解は実測値の性質を見るためのものなので、
    Phase 3 の適用可能性判定とは別概念である）。
    """
    labels = list(dict.fromkeys(str(c) for c in conditions))
    singles: dict[str, str] = {}
    combos: list[tuple[str, tuple[str, str]]] = []
    ctrl_labels: list[str] = []

    for lab in labels:
        genes = _gene_set(lab, sep=sep)
        if len(genes) == 0:
            ctrl_labels.append(lab)
        elif len(genes) == 1:
            g = next(iter(genes))
            singles.setdefault(g, lab)
        elif len(genes) == 2:
            a, b = sorted(genes)
            combos.append((lab, (a, b)))

    if control_label is not None:
        ctrl = control_label
    elif ctrl_labels:
        ctrl = ctrl_labels[0]
    else:
        return []

    triples = []
    for lab, (a, b) in combos:
        if a in singles and b in singles:
            triples.append(Triple(combo=lab, gene_a=a, gene_b=b,
                                  single_a=singles[a], single_b=singles[b],
                                  control=ctrl))
    return triples


# --------------------------------------------------------------------------- #
# pseudobulk
# --------------------------------------------------------------------------- #
def _densify(block) -> np.ndarray:
    if hasattr(block, "toarray"):
        return np.asarray(block.toarray(), dtype=np.float64)
    return np.asarray(block, dtype=np.float64)


def pseudobulk_matrix(X, conditions: Sequence, genes: Sequence[str] | None = None,
                      cell_index: Sequence[int] | None = None,
                      agg: str = "mean") -> pd.DataFrame:
    """条件ごとに細胞を集約した行列を返す（行 = 条件、列 = 遺伝子）。

    cell_index を与えると、その行だけを使う（split-half / downsampling 用）。
    agg は "mean"（既定）または "median"。
    """
    conds = np.asarray(conditions)
    if cell_index is not None:
        idx = np.asarray(cell_index, dtype=np.int64)
        conds = conds[idx]
    else:
        idx = None

    order = pd.unique(conds)
    rows, keep = [], []
    for c in order:
        sel = np.flatnonzero(conds == c)
        if sel.size == 0:
            continue
        rowsel = sel if idx is None else idx[sel]
        block = _densify(X[np.sort(rowsel)])
        rows.append(np.median(block, axis=0) if agg == "median" else block.mean(axis=0))
        keep.append(c)
    out = pd.DataFrame(np.vstack(rows), index=pd.Index(keep, name="condition"))
    if genes is not None:
        out.columns = list(genes)
    return out


# --------------------------------------------------------------------------- #
# 分解
# --------------------------------------------------------------------------- #
def decompose(mu0: np.ndarray, muA: np.ndarray, muB: np.ndarray,
              muAB: np.ndarray) -> dict[str, np.ndarray]:
    mu0 = np.asarray(mu0, dtype=np.float64)
    muA = np.asarray(muA, dtype=np.float64)
    muB = np.asarray(muB, dtype=np.float64)
    muAB = np.asarray(muAB, dtype=np.float64)
    delta_a = muA - mu0
    delta_b = muB - mu0
    additive = delta_a + delta_b
    observed = muAB - mu0
    return {
        "delta_a": delta_a,
        "delta_b": delta_b,
        "additive": additive,
        "observed": observed,
        "epsilon": observed - additive,
    }


def _norms(v: np.ndarray) -> tuple[float, float]:
    return float(np.abs(v).sum()), float(np.sqrt((v ** 2).sum()))


def effect_table(means: pd.DataFrame, triples: Sequence[Triple]) -> pd.DataFrame:
    """各組合せについて効果量の要約を返す。

    二乗ノルム比ではなく、L1/L2 ノルム、ノルム比、cos 類似度、内積を返す
    （計画 §9.4.4: 直交しないため説明分散率とは解釈しない）。
    """
    recs = []
    for t in triples:
        for lab in (t.control, t.single_a, t.single_b, t.combo):
            if lab not in means.index:
                break
        else:
            d = decompose(means.loc[t.control].to_numpy(),
                          means.loc[t.single_a].to_numpy(),
                          means.loc[t.single_b].to_numpy(),
                          means.loc[t.combo].to_numpy())
            add, eps, obs = d["additive"], d["epsilon"], d["observed"]
            add_l1, add_l2 = _norms(add)
            eps_l1, eps_l2 = _norms(eps)
            obs_l1, obs_l2 = _norms(obs)
            da_l1, da_l2 = _norms(d["delta_a"])
            db_l1, db_l2 = _norms(d["delta_b"])
            denom = add_l2 * eps_l2
            recs.append({
                "combo": t.combo, "gene_a": t.gene_a, "gene_b": t.gene_b,
                "delta_a_l1": da_l1, "delta_a_l2": da_l2,
                "delta_b_l1": db_l1, "delta_b_l2": db_l2,
                "additive_l1": add_l1, "additive_l2": add_l2,
                "epsilon_l1": eps_l1, "epsilon_l2": eps_l2,
                "observed_l1": obs_l1, "observed_l2": obs_l2,
                "ratio_l1": eps_l1 / add_l1 if add_l1 > 0 else np.nan,
                "ratio_l2": eps_l2 / add_l2 if add_l2 > 0 else np.nan,
                "ratio_l2_observed": eps_l2 / obs_l2 if obs_l2 > 0 else np.nan,
                "cos_additive_epsilon": float(add @ eps / denom) if denom > 0 else np.nan,
                "dot_additive_epsilon": float(add @ eps),
            })
    return pd.DataFrame.from_records(recs)


# --------------------------------------------------------------------------- #
# split-half / downsampling
# --------------------------------------------------------------------------- #
def _halves(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    perm = rng.permutation(n)
    cut = n // 2
    return perm[:cut], perm[cut:2 * cut]


def split_half_pseudobulk(X, conditions: Sequence, conditions_to_split: Sequence[str],
                          rng: np.random.Generator, genes: Sequence[str] | None = None,
                          agg: str = "mean", min_cells: int = 4):
    """条件ごとに細胞を 2 分割し、2 つの独立した pseudobulk を返す。

    計画 §9.5.1 のとおり、**対照も含めて分割する**。対照を共有すると
    対照の推定誤差が両側に等しく入り、差分の再現性を過大評価する。

    細胞数が min_cells 未満の条件は除外し、その一覧を 3 番目の戻り値で返す。
    """
    conds = np.asarray(conditions)
    rows_a, rows_b, keep, dropped = [], [], [], []
    for c in conditions_to_split:
        sel = np.flatnonzero(conds == c)
        if sel.size < max(min_cells, 2):
            dropped.append(c)
            continue
        ia, ib = _halves(sel.size, rng)
        for store, part in ((rows_a, ia), (rows_b, ib)):
            block = _densify(X[np.sort(sel[part])])
            store.append(np.median(block, axis=0) if agg == "median" else block.mean(axis=0))
        keep.append(c)
    idx = pd.Index(keep, name="condition")
    cols = list(genes) if genes is not None else None
    a = pd.DataFrame(np.vstack(rows_a), index=idx, columns=cols)
    b = pd.DataFrame(np.vstack(rows_b), index=idx, columns=cols)
    return a, b, dropped


def downsample_pseudobulk(X, conditions: Sequence, conditions_to_use: Sequence[str],
                          n_cells: int, rng: np.random.Generator,
                          genes: Sequence[str] | None = None, agg: str = "mean"):
    """各条件から n_cells 個の細胞を非復元抽出して pseudobulk を作る。

    細胞数が n_cells 未満の条件は除外し、一覧を返す。
    """
    conds = np.asarray(conditions)
    rows, keep, dropped = [], [], []
    for c in conditions_to_use:
        sel = np.flatnonzero(conds == c)
        if sel.size < n_cells:
            dropped.append(c)
            continue
        pick = rng.choice(sel, size=n_cells, replace=False)
        block = _densify(X[np.sort(pick)])
        rows.append(np.median(block, axis=0) if agg == "median" else block.mean(axis=0))
        keep.append(c)
    cols = list(genes) if genes is not None else None
    out = pd.DataFrame(np.vstack(rows), index=pd.Index(keep, name="condition"), columns=cols)
    return out, dropped


def reliability(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    """2 つの独立推定値の再現性。

    Pearson r と、同一スケールでの一致度（concordance, Lin's CCC）、
    および相対 L2 誤差を返す。Spearman–Brown 補正は呼び出し側で、
    仮定を明記したうえで適用すること（計画 §9.5.4）。
    """
    a = np.asarray(a, dtype=np.float64).ravel()
    b = np.asarray(b, dtype=np.float64).ravel()
    if a.size != b.size or a.size < 2:
        return {"pearson": np.nan, "ccc": np.nan, "rel_l2": np.nan, "n": a.size}
    sa, sb = a.std(), b.std()
    r = float(np.corrcoef(a, b)[0, 1]) if sa > 0 and sb > 0 else np.nan
    cov = float(((a - a.mean()) * (b - b.mean())).mean())
    denom = sa ** 2 + sb ** 2 + (a.mean() - b.mean()) ** 2
    ccc = float(2 * cov / denom) if denom > 0 else np.nan
    nrm = np.sqrt(((a + b) ** 2).sum() / 4)
    rel = float(np.sqrt(((a - b) ** 2).sum()) / nrm) if nrm > 0 else np.nan
    return {"pearson": r, "ccc": ccc, "rel_l2": rel, "n": a.size}


def spearman_brown(r_half: float, k: float = 2.0) -> float:
    """Spearman–Brown 補正。

    仮定: 2 つの半分が平行測定（同じ真値・同じ誤差分散・誤差無相関）であること。
    この仮定が成立しない場合（バッチ効果・細胞数の偏りなど）は用いない（計画 §9.5.4）。
    """
    if not np.isfinite(r_half):
        return np.nan
    return float(k * r_half / (1 + (k - 1) * r_half))
