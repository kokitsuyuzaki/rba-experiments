"""Phase 5 統合解析の集計関数。

設計方針（docs/experiment_plan.md §9.6、CLAUDE.md §2）:

- **分子と分母を必ず一緒に返す。** 割合だけを返す関数を作らない。
- **階層の異なる単位を一つの割合にまとめない。** 論文・評価単位・テスト条件・split・seed は
  それぞれ別の関数で数える。`Count` は自分がどの単位を数えたかを `unit` に保持する。
- **判定不能をコホートから除外しない。** 分母は常に 17 のままで、判定不能は独立した区分として数える。
- 結果を見てから基準を変えないため、判定ラベルの集合は `VERDICTS` に固定する。

このモジュールは集計のみを行い、数値の生成は行わない。入力は Phase 2/3/4 の出力そのものである。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

import pandas as pd

__all__ = [
    "VERDICTS",
    "UNDECIDABLE_VERDICTS",
    "COHORTS",
    "Count",
    "load_ledger",
    "validate_ledger",
    "tabulate",
    "count_where",
    "stratify_by_cohort",
    "event_counts",
    "assert_partition",
]

#: 計画 §8.3 に事前登録した判定ラベル。結果を見た後に増減させない。
VERDICTS: tuple[str, ...] = (
    "優位性維持",
    "優位性縮小",
    "明確な差なし",
    "逆転",
    "評価尺度によって異なる",
    "判定不能（再現不能）",
    "判定不能（加法比較不能）",
    "判定不能（評価尺度が加法モデルに定義不能）",
)

#: 判定不能に当たるラベル（分母から除外せず、独立した区分として数える）。
UNDECIDABLE_VERDICTS: tuple[str, ...] = tuple(v for v in VERDICTS if v.startswith("判定不能"))

#: コホート区分。初期 11 本（01–11）と追加 6 本（12–17、2026-12-10 ユーザー承認）。
COHORTS: tuple[str, ...] = ("initial", "added")

_COHORT_SIZES: Mapping[str, int] = {"initial": 11, "added": 6}


@dataclass(frozen=True)
class Count:
    """分子・分母・単位を常に一緒に持つ集計結果。

    `rate` は分母が 0 のとき `None` を返す（0 除算を黙って 0 にしない）。
    """

    label: str
    n: int
    denominator: int
    unit: str
    note: str = ""
    members: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if self.n < 0 or self.denominator < 0:
            raise ValueError(f"負の件数: n={self.n}, denominator={self.denominator}")
        if self.n > self.denominator:
            raise ValueError(
                f"分子が分母を超えている: {self.label}: {self.n} / {self.denominator}"
            )
        if self.members and len(self.members) != self.n:
            raise ValueError(
                f"members の件数が n と一致しない: {self.label}: "
                f"{len(self.members)} != {self.n}"
            )

    @property
    def rate(self) -> float | None:
        if self.denominator == 0:
            return None
        return self.n / self.denominator

    def as_row(self) -> dict[str, object]:
        return {
            "label": self.label,
            "n": self.n,
            "denominator": self.denominator,
            "rate": self.rate,
            "unit": self.unit,
            "members": ";".join(self.members),
            "note": self.note,
        }


def counts_to_frame(counts: Sequence[Count]) -> pd.DataFrame:
    """Count の列を TSV にできる DataFrame に変換する。"""
    return pd.DataFrame([c.as_row() for c in counts])


def load_ledger(path: str) -> pd.DataFrame:
    """論文別台帳を読み、検証したうえで返す。"""
    df = pd.read_csv(path, sep="\t", dtype={"paper_id": int})
    validate_ledger(df)
    return df


def validate_ledger(df: pd.DataFrame) -> None:
    """台帳の分母の一貫性を検査する（計画 §9.6 の「分母を明示する」要件）。"""
    if len(df) != 17:
        raise AssertionError(f"監査コホートは 17 本である必要がある: {len(df)} 本")
    ids = sorted(df["paper_id"].tolist())
    if ids != list(range(1, 18)):
        raise AssertionError(f"paper_id は 1–17 の重複なしである必要がある: {ids}")
    bad = set(df["cohort"]) - set(COHORTS)
    if bad:
        raise AssertionError(f"未知のコホート: {sorted(bad)}")
    for cohort, size in _COHORT_SIZES.items():
        got = int((df["cohort"] == cohort).sum())
        if got != size:
            raise AssertionError(f"コホート {cohort} は {size} 本のはず: {got} 本")
    for col in ("verdict_single", "verdict_regression"):
        if col in df.columns:
            bad_v = set(df[col]) - set(VERDICTS)
            if bad_v:
                raise AssertionError(f"{col} に未登録の判定ラベル: {sorted(bad_v)}")


def tabulate(
    df: pd.DataFrame,
    column: str,
    *,
    unit: str = "論文",
    order: Sequence[str] | None = None,
    key: str = "label",
) -> list[Count]:
    """`column` の値ごとの件数を、分母を同じにそろえて数える。

    `order` を与えると、その順に並べ、出現しなかったラベルも n=0 で残す
    （「該当 0 件」を黙って落とさない）。全件の合計が分母に一致することを検査する。
    """
    if column not in df.columns:
        raise KeyError(f"台帳に列がない: {column}")
    denominator = len(df)
    labels = list(order) if order is not None else sorted(df[column].dropna().unique())
    counts: list[Count] = []
    for label in labels:
        sub = df[df[column] == label]
        counts.append(
            Count(
                label=str(label),
                n=len(sub),
                denominator=denominator,
                unit=unit,
                members=tuple(str(v) for v in sub[key]),
            )
        )
    assert_partition(counts, denominator, context=f"tabulate({column})")
    return counts


def count_where(
    df: pd.DataFrame,
    mask: "pd.Series[bool]",
    label: str,
    *,
    unit: str = "論文",
    note: str = "",
    key: str = "label",
) -> Count:
    """条件に当てはまる件数を、分母（台帳の行数）とともに返す。"""
    sub = df[mask.fillna(False)]
    return Count(
        label=label,
        n=len(sub),
        denominator=len(df),
        unit=unit,
        note=note,
        members=tuple(str(v) for v in sub[key]),
    )


def stratify_by_cohort(
    df: pd.DataFrame,
    column: str,
    *,
    unit: str = "論文",
    order: Sequence[str] | None = None,
) -> pd.DataFrame:
    """初期 11 / 追加 6 に層別した件数表を返す（各層で分母を分ける）。"""
    labels = list(order) if order is not None else sorted(df[column].dropna().unique())
    rows: list[dict[str, object]] = []
    for label in labels:
        row: dict[str, object] = {"label": str(label), "unit": unit}
        for cohort in COHORTS:
            sub = df[df["cohort"] == cohort]
            n = int((sub[column] == label).sum())
            row[f"n_{cohort}"] = n
            row[f"denominator_{cohort}"] = len(sub)
        row["n_all"] = int((df[column] == label).sum())
        row["denominator_all"] = len(df)
        rows.append(row)
    out = pd.DataFrame(rows)
    for cohort in COHORTS:
        total = int(out[f"n_{cohort}"].sum())
        if total != _COHORT_SIZES[cohort]:
            raise AssertionError(
                f"層 {cohort} の合計が {_COHORT_SIZES[cohort]} にならない: {total}"
            )
    return out


def event_counts(df: pd.DataFrame, model: str) -> list[Count]:
    """計画 §9.6.1 の 3 事象を**別々に**数える。

    - E1「原著手法より加法モデルが良い」: 判定が「逆転」
    - E2「加法モデルが全比較手法中で最良」: 点推定で原著手法と原著の比較手法すべてを上回る
    - E3「原著の優位性の主張が覆った」: 原著が優位性を主張しており、かつ E1 が成立し、
      かつ計画 §8.3 の但し書きによる留保（評価単位の限定・尺度の定義不能）が無い

    E3 の分母は 17 ではなく「原著が優位性を主張した論文数」である。
    01 CPA は Norman で優位性を主張していない（Phase 3 §3.2）ため E3 の分母から外れるが、
    コホート（17）からは外さない。
    """
    if model not in ("single", "regression"):
        raise ValueError(f"model は single か regression: {model!r}")
    verdict = df[f"verdict_{model}"]
    best = df[f"best_overall_{model}"]
    overturned = df[f"claim_overturned_{model}"]
    claims = df["orig_claims_superiority"]

    e1 = count_where(
        df,
        verdict == "逆転",
        "E1 原著手法より加法モデルが良い（判定=逆転）",
        note="分母は監査コホート 17 本。判定不能も分母に残す",
    )
    e2 = count_where(
        df,
        best == "yes",
        "E2 加法モデルが全比較手法中で最良（点推定）",
        note="原著手法と原著の比較手法すべてを点推定で上回る。有意性は問わない",
    )
    claims_n = int((claims == "yes").sum())
    sub = df[claims == "yes"]
    e3 = Count(
        label="E3 原著の優位性の主張が覆った",
        n=int((overturned == "yes").sum()),
        denominator=claims_n,
        unit="論文",
        note=(
            "分母は原著が優位性を主張した論文数。"
            "01 CPA は Norman で優位性を主張していないため分母外（Phase 3 §3.2）。"
            "評価単位が限定される論文・尺度が定義不能な論文は §8.3 の但し書きにより yes としない"
        ),
        members=tuple(str(v) for v in sub[sub["claim_overturned_" + model] == "yes"]["label"]),
    )
    return [e1, e2, e3]


def assert_partition(
    counts: Iterable[Count], denominator: int, *, context: str = ""
) -> None:
    """件数の合計が分母に一致し、重複・欠測が無いことを検査する。"""
    counts = list(counts)
    total = sum(c.n for c in counts)
    if total != denominator:
        raise AssertionError(
            f"{context}: 件数の合計 {total} が分母 {denominator} と一致しない"
            "（二重計上または欠測）"
        )
    seen: set[str] = set()
    for c in counts:
        dup = seen & set(c.members)
        if dup:
            raise AssertionError(f"{context}: 二重計上 {sorted(dup)}")
        seen |= set(c.members)
