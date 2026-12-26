"""Phase 5 の集計関数の検証。

方針: まず**期待値を手計算できる小さな人工台帳**で関数を検証し（positive control と、
判定不能・欠測を含むケース）、そのうえで実際の 17 論文台帳の分母の一貫性を検査する。
"""

from __future__ import annotations

import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import rba_phase5 as p5  # noqa: E402

LEDGER = os.path.join(os.path.dirname(__file__), "..", "results", "phase5", "paper_ledger.tsv")


def _toy(n_initial: int = 11, n_added: int = 6) -> pd.DataFrame:
    """手計算できる人工台帳。既定では実コホートと同じ 11 + 6 = 17 本。

    判定は意図的に偏らせてある:
      - 逆転 4 本（うち 1 本は優位性主張なし = E3 の分母外）
      - 明確な差なし 2 本、判定不能（再現不能）3 本、残りは優位性維持
    """
    rows = []
    for i in range(1, n_initial + n_added + 1):
        cohort = "initial" if i <= n_initial else "added"
        if i <= 4:
            verdict, best = "逆転", "yes"
        elif i <= 6:
            verdict, best = "明確な差なし", "no"
        elif i <= 9:
            verdict, best = "判定不能（再現不能）", "undecidable"
        else:
            verdict, best = "優位性維持", "no"
        claims = "no" if i == 1 else "yes"  # 1 本だけ優位性を主張していない
        rows.append(
            dict(
                paper_id=i,
                label=f"{i:02d} toy",
                cohort=cohort,
                verdict_single=verdict,
                verdict_regression=verdict,
                best_overall_single=best,
                best_overall_regression=best,
                orig_claims_superiority=claims,
                # 逆転 4 本のうち、主張ありかつ留保なしは 2 本だけ（3 と 4）
                claim_overturned_single=("yes" if i in (3, 4) else ("n/a" if i == 1 else "no")),
                claim_overturned_regression=("yes" if i in (3, 4) else ("n/a" if i == 1 else "no")),
            )
        )
    return pd.DataFrame(rows)


# --- Count の不変条件 -------------------------------------------------------

def test01_count_rate_is_numerator_over_denominator():
    c = p5.Count(label="x", n=3, denominator=12, unit="論文")
    assert c.rate == pytest.approx(0.25)
    assert c.as_row()["n"] == 3 and c.as_row()["denominator"] == 12


def test02_count_rejects_numerator_above_denominator():
    with pytest.raises(ValueError):
        p5.Count(label="x", n=5, denominator=4, unit="論文")


def test03_count_with_zero_denominator_returns_none_not_zero():
    """分母 0 の割合を 0 と書かない（0 除算を黙って潰さない）。"""
    assert p5.Count(label="x", n=0, denominator=0, unit="論文").rate is None


def test04_count_members_must_match_n():
    with pytest.raises(ValueError):
        p5.Count(label="x", n=2, denominator=5, unit="論文", members=("a",))


# --- tabulate / count_where -------------------------------------------------

def test05_tabulate_counts_match_hand_computation():
    df = _toy()
    counts = {c.label: c for c in p5.tabulate(df, "verdict_single")}
    assert counts["逆転"].n == 4 and counts["逆転"].denominator == 17
    assert counts["明確な差なし"].n == 2
    assert counts["判定不能（再現不能）"].n == 3
    assert counts["優位性維持"].n == 8
    assert counts["逆転"].rate == pytest.approx(4 / 17)


def test06_tabulate_keeps_zero_count_labels_when_order_given():
    """該当 0 件のラベルを黙って落とさない。"""
    df = _toy()
    labels = [c.label for c in p5.tabulate(df, "verdict_single", order=p5.VERDICTS)]
    assert labels == list(p5.VERDICTS)
    zero = {c.label: c.n for c in p5.tabulate(df, "verdict_single", order=p5.VERDICTS)}
    assert zero["優位性縮小"] == 0


def test07_tabulate_asserts_sum_equals_denominator():
    """区分が台帳を覆っていない場合は、黙って通さず例外にする。"""
    df = _toy()
    with pytest.raises(AssertionError):
        p5.tabulate(df, "verdict_single", order=("逆転",))


def test08_count_where_reports_denominator_and_members():
    df = _toy()
    c = p5.count_where(df, df["best_overall_single"] == "yes", "best")
    assert (c.n, c.denominator) == (4, 17)
    assert c.members == ("01 toy", "02 toy", "03 toy", "04 toy")


def test09_count_where_treats_missing_as_false():
    """欠測を True 側に数えない。"""
    df = _toy()
    df.loc[0, "best_overall_single"] = None
    c = p5.count_where(df, df["best_overall_single"] == "yes", "best")
    assert c.n == 3


# --- 3 事象の分離 -----------------------------------------------------------

def test10_three_events_are_counted_separately_with_own_denominators():
    df = _toy()
    e1, e2, e3 = p5.event_counts(df, "single")
    assert (e1.n, e1.denominator) == (4, 17)   # 逆転
    assert (e2.n, e2.denominator) == (4, 17)   # 点推定で最良
    # E3 の分母は「優位性を主張した論文」16 本。分子は留保なしの 2 本だけ。
    assert (e3.n, e3.denominator) == (2, 16)
    assert e3.rate == pytest.approx(2 / 16)


def test11_event3_denominator_excludes_papers_without_a_superiority_claim():
    """優位性を主張していない論文は E3 の分母から外れるが、コホートからは外さない。"""
    df = _toy()
    _, _, e3 = p5.event_counts(df, "single")
    assert e3.denominator == len(df) - 1 == 16
    # コホートの分母は 17 のまま
    assert p5.tabulate(df, "verdict_single")[0].denominator == 17


def test12_event_counts_rejects_unknown_model():
    with pytest.raises(ValueError):
        p5.event_counts(_toy(), "both")


# --- 層別 -------------------------------------------------------------------

def test13_stratify_splits_denominators_11_and_6():
    df = _toy()
    out = p5.stratify_by_cohort(df, "verdict_single", order=p5.VERDICTS)
    assert out["denominator_initial"].unique().tolist() == [11]
    assert out["denominator_added"].unique().tolist() == [6]
    assert int(out["n_all"].sum()) == 17
    rev = out[out["label"] == "逆転"].iloc[0]
    assert int(rev["n_initial"]) == 4 and int(rev["n_added"]) == 0


def test14_stratify_detects_a_broken_cohort_total():
    df = _toy()
    df.loc[0, "verdict_single"] = "未登録ラベル"
    with pytest.raises(AssertionError):
        p5.stratify_by_cohort(df, "verdict_single", order=p5.VERDICTS)


# --- 二重計上・欠測の検出 ---------------------------------------------------

def test15_assert_partition_detects_double_counting():
    a = p5.Count(label="a", n=2, denominator=3, unit="論文", members=("x", "y"))
    b = p5.Count(label="b", n=1, denominator=3, unit="論文", members=("y",))
    with pytest.raises(AssertionError):
        p5.assert_partition([a, b], 3, context="toy")


def test16_assert_partition_detects_missing_rows():
    a = p5.Count(label="a", n=2, denominator=5, unit="論文", members=("x", "y"))
    with pytest.raises(AssertionError):
        p5.assert_partition([a], 5, context="toy")


# --- 台帳の検証 -------------------------------------------------------------

def test17_validate_rejects_wrong_cohort_size():
    df = _toy(n_initial=10, n_added=7)
    df["verdict_single"] = "逆転"
    df["verdict_regression"] = "逆転"
    with pytest.raises(AssertionError):
        p5.validate_ledger(df)


def test18_validate_rejects_unregistered_verdict_label():
    df = _toy()
    df.loc[0, "verdict_single"] = "だいたい同じ"
    with pytest.raises(AssertionError):
        p5.validate_ledger(df)


def test19_validate_rejects_duplicate_paper_id():
    df = _toy()
    df.loc[1, "paper_id"] = 1
    with pytest.raises(AssertionError):
        p5.validate_ledger(df)


# --- 実台帳との照合 ---------------------------------------------------------

@pytest.mark.skipif(not os.path.exists(LEDGER), reason="台帳が未生成")
def test20_real_ledger_passes_validation():
    df = p5.load_ledger(LEDGER)
    assert len(df) == 17
    assert int((df["cohort"] == "initial").sum()) == 11
    assert int((df["cohort"] == "added").sum()) == 6


@pytest.mark.skipif(not os.path.exists(LEDGER), reason="台帳が未生成")
def test21_real_ledger_reproduces_phase3_verdict_counts():
    """docs/phase3_report.md §3.1 の内訳と一致することを固定する。"""
    df = p5.load_ledger(LEDGER)
    single = {c.label: c.n for c in p5.tabulate(df, "verdict_single", order=p5.VERDICTS)}
    reg = {c.label: c.n for c in p5.tabulate(df, "verdict_regression", order=p5.VERDICTS)}
    assert single["逆転"] == 7
    assert single["明確な差なし"] == 2
    assert single["評価尺度によって異なる"] == 3
    assert single["判定不能（再現不能）"] == 5
    assert single["優位性維持"] == 0 and single["優位性縮小"] == 0
    assert reg["逆転"] == 10
    assert reg["明確な差なし"] == 1
    assert reg["評価尺度によって異なる"] == 1
    assert reg["判定不能（再現不能）"] == 5
    assert sum(single.values()) == sum(reg.values()) == 17


@pytest.mark.skipif(not os.path.exists(LEDGER), reason="台帳が未生成")
def test22_real_ledger_all_papers_use_norman2019_as_primary():
    """17 論文すべての主データセットが Norman2019 であること（Phase 4E §2）。"""
    df = p5.load_ledger(LEDGER)
    assert set(df["dataset_primary"]) == {"Norman2019"}
    assert set(df["cell_line"]) == {"K562"}


@pytest.mark.skipif(not os.path.exists(LEDGER), reason="台帳が未生成")
def test23_real_ledger_numerators_never_exceed_their_denominator():
    df = p5.load_ledger(LEDGER)
    for model in ("single", "regression"):
        for c in p5.event_counts(df, model):
            assert c.n <= c.denominator
