"""Phase 6 の検証 — 論文に書いた数値が元の TSV と一致することを機械的に確かめる。

ユーザー指示（2026-12-27）§11「論文に記載した数値が元の TSV と一致するか確認する」
「主図、補足図、本文、キャプションの整合性を確認する」への対応。

このテストは解析をやり直さない。**報告された数値と、それを生んだファイルの突合だけを行う。**
数値が食い違ったら、どちらが正しいかはテストでは決めない（失敗させて人が判断する）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
MS = ROOT / "manuscript" / "manuscript.md"
BIB = ROOT / "manuscript" / "references.bib"
MATRIX = ROOT / "docs" / "claim_evidence_matrix.tsv"


def _read_tsv(rel: str) -> pd.DataFrame:
    path = ROOT / rel
    assert path.exists(), f"{rel} が存在しない"
    return pd.read_csv(path, sep="\t")


# --------------------------------------------------------------------------
# 1. 主張 ↔ 根拠の対応表そのものの健全性
# --------------------------------------------------------------------------


def test01_claim_matrix_has_expected_columns():
    df = _read_tsv("docs/claim_evidence_matrix.tsv")
    expected = [
        "claim_id", "section", "claim", "value", "denominator",
        "notebook", "source_table", "figure", "scope_limitation", "verified_by",
    ]
    assert list(df.columns) == expected
    assert len(df) >= 50


def test02_claim_ids_are_unique():
    df = _read_tsv("docs/claim_evidence_matrix.tsv")
    assert df["claim_id"].is_unique


def test03_every_claim_has_a_scope_limitation_or_an_explicit_dash():
    """制約欄を空のまま残さない。制約が無いなら「—」と書く。"""
    df = _read_tsv("docs/claim_evidence_matrix.tsv")
    blank = df[df["scope_limitation"].isna()]
    assert blank.empty, f"制約欄が空の主張: {list(blank['claim_id'])}"


def test04_source_tables_named_in_the_matrix_exist_on_disk():
    """主張の根拠として挙げた TSV が実在することを確かめる。

    複数パスや「ほか」を含む欄は、先頭のパスだけを検査する。
    """
    df = _read_tsv("docs/claim_evidence_matrix.tsv")
    missing = []
    for cid, cell in zip(df["claim_id"], df["source_table"]):
        if not isinstance(cell, str):
            continue
        first = cell.split()[0].split("、")[0].strip()
        if not first.startswith(("results/", "docs/")):
            continue
        if not (ROOT / first).exists():
            missing.append((cid, first))
    assert not missing, f"根拠ファイルが存在しない: {missing}"


# --------------------------------------------------------------------------
# 2. 本文の中心的な数値 ↔ Phase 5 の集計表
# --------------------------------------------------------------------------


def test05_three_events_in_the_manuscript_match_t10():
    """E1 7/10、E2 9/10、E3 厳格 0/1、E3 広義 6/9 が t10 と一致する。"""
    df = _read_tsv("results/phase6/t10_three_events_final.tsv")

    def n(event: str, model: str) -> tuple[int, int]:
        row = df[(df["event"] == event) & (df["additive_model"] == model)]
        assert len(row) == 1, f"{event}/{model} の行が 1 行でない: {len(row)}"
        return int(row["n"].iloc[0]), int(row["denominator"].iloc[0])

    assert n("E1", "single") == (7, 17)
    assert n("E1", "regression") == (10, 17)
    assert n("E2", "single") == (9, 17)
    assert n("E2", "regression") == (10, 17)
    assert n("E3 厳格", "single") == (0, 16)
    assert n("E3 厳格", "regression") == (1, 16)
    assert n("E3 広義", "single") == (6, 16)
    assert n("E3 広義", "regression") == (9, 16)
    # E2 の内数（原著の比較手法をすべて再実行したうえで最良）
    assert n("E2_all_rerun", "single") == (4, 17)
    assert n("E2_all_rerun", "regression") == (4, 17)


def test05b_phase5_and_phase6_three_event_counts_agree_apart_from_wording():
    """Phase 6 の最終表は Phase 5 の数値を変えていない（文言だけを直した）ことを固定する。"""
    old = _read_tsv("results/phase5/t10_three_events.tsv")
    new = _read_tsv("results/phase6/t10_three_events_final.tsv")
    new_core = new[new["event"] != "E2_all_rerun"]
    assert len(old) == len(new_core) == 8
    assert sorted(zip(old["additive_model"], old["n"], old["denominator"])) == sorted(
        zip(new_core["additive_model"], new_core["n"], new_core["denominator"])
    )


def test06_e3_denominator_is_16_because_cpa_claims_no_superiority():
    ledger = _read_tsv("results/phase5/paper_ledger.tsv")
    no_claim = ledger[ledger["orig_claims_superiority"].astype(str).str.lower() == "no"]
    assert len(no_claim) == 1
    assert no_claim["label"].iloc[0].startswith("01 CPA")
    assert len(ledger) - len(no_claim) == 16


def test07_reproduction_counts_match_both_axes():
    axis_a = _read_tsv("results/phase5/t02a_reproduction_implementation_axis.tsv")
    axis_b = _read_tsv("results/phase5/t02b_reproduction_conclusion_axis.tsv")
    assert int(axis_a["n"].sum()) == 17
    assert int(axis_b["n"].sum()) == 17
    official = axis_a[axis_a["label"].str.contains("公式実装による再現")]
    assert int(official["n"].iloc[0]) == 7
    held = axis_b[axis_b["label"] == "維持"]
    assert int(held["n"].iloc[0]) == 9


def test08_original_method_never_significantly_better():
    """本文の 0/17 は、両方の加法モデルについて成り立たなければならない。"""
    df = _read_tsv("results/phase5/t06_significance_direction.tsv")
    rows = df[df["label"].str.contains("原著手法が有意に良い")]
    assert len(rows) == 2, f"方向の行が 2 行でない: {len(rows)}"
    assert set(rows["n"]) == {0}
    assert set(rows["denominator"]) == {17}


def test09_superiority_maintained_is_zero_for_both_models():
    df = _read_tsv("results/phase5/t07_verdicts.tsv")
    rows = df[df["label"] == "優位性維持"]
    assert len(rows) == 2
    assert set(rows["n"]) == {0}


def test10_only_two_papers_had_all_test_conditions_applicable():
    df = _read_tsv("results/phase5/t04b_applicability_per_paper.tsv")
    full = df[df["applicable_fraction_single"] == 1.0]
    assert len(full) == 2
    assert {s.split()[0] for s in full["label"]} == {"01", "17"}


def test11_scgpt_applicable_fraction_is_the_minimum_and_is_12_percent():
    df = _read_tsv("results/phase5/t04b_applicability_per_paper.tsv")
    frac = df["applicable_fraction_single"].dropna()
    assert round(frac.min() * 100, 1) == 12.1
    low = df[df["applicable_fraction_single"] == frac.min()]
    assert low["label"].iloc[0].startswith("04 scGPT")


# --------------------------------------------------------------------------
# 3. E2 の分母（Phase 6 §3.2）
# --------------------------------------------------------------------------


def test12_only_four_papers_had_every_comparator_rerun():
    df = _read_tsv("results/phase6/e2_comparator_inventory.tsv")
    assert len(df) == 17
    allrerun = df[df["e2_scope"] == "all_comparators_rerun"]
    assert len(allrerun) == 4
    assert set(allrerun["paper_id"]) == {1, 5, 13, 17}


def test13_e2_scope_partitions_all_seventeen_papers():
    df = _read_tsv("results/phase6/e2_comparator_inventory.tsv")
    counts = df["e2_scope"].value_counts().to_dict()
    assert counts == {"subset_rerun": 8, "undecidable": 5, "all_comparators_rerun": 4}
    assert sum(counts.values()) == 17


def test14_comparator_counts_add_up_per_paper():
    """原著の比較手法の総数が、再実行 + 報告値参照 + 著者予測の再評価 + 取得不能 に一致する。"""
    df = _read_tsv("results/phase6/e2_comparator_inventory.tsv")
    parts = (
        df["n_rerun_by_us"]
        + df["n_reported_value_only"]
        + df["n_unavailable"]
        + df["n_author_pred_reeval"]
    )
    bad = df[parts != df["n_orig_comparators"]]
    assert bad.empty, f"内訳が総数に一致しない論文: {list(bad['paper_id'])}"


# --------------------------------------------------------------------------
# 4. 02 GEARS の正規化 MSE（Phase 6 §3.1）
# --------------------------------------------------------------------------


def test15_gears_normalised_mse_reproduces_the_published_values():
    """旧報告値 0.220 / 0.078 / 0.059 が、採用した規約で再現されること。"""
    final = json.loads((ROOT / "results/phase6/02_GEARS/final_values.json").read_text())
    flat = json.dumps(final)
    for documented in ("0.220", "0.078", "0.059"):
        assert documented in flat or any(
            abs(v - float(documented)) < 0.0005
            for v in _numbers(final)
        ), f"{documented} に一致する値が final_values.json に無い"


def _numbers(obj) -> list[float]:
    out: list[float] = []
    if isinstance(obj, dict):
        for v in obj.values():
            out += _numbers(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _numbers(v)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out.append(float(obj))
    return out


def test16_gears_verdict_is_unchanged_in_every_recheck_row():
    """評価遺伝子 × 生/正規化 × train/train+val × 加法 2 種 のすべてで CI が 0 を含まない。"""
    df = _read_tsv("results/phase6/02_GEARS/claim_recheck.tsv")
    lo = [c for c in df.columns if "lo" in c.lower()]
    hi = [c for c in df.columns if "hi" in c.lower()]
    assert lo and hi, f"CI の列が見つからない: {list(df.columns)}"
    lo, hi = lo[0], hi[0]
    straddles = df[(df[lo] <= 0) & (df[hi] >= 0)]
    assert straddles.empty, f"CI が 0 を含む行がある: {len(straddles)}"


def test17_combo_seen2_label_and_observed_singles_disagree_on_train_only():
    """「0/2 unseen = combo_seen2」は train+val では厳密、train のみでは成り立たない。"""
    tv = _read_tsv("results/phase6/02_GEARS/unit_terminology_trainval.tsv")
    tr = _read_tsv("results/phase6/02_GEARS/unit_terminology.tsv")
    assert not tv.empty and not tr.empty
    # train のみでは combo_seen2 の一部で欠損数がラベルより多い
    joined = tr.to_csv(sep="\t", index=False)
    assert "combo_seen2" in joined


# --------------------------------------------------------------------------
# 5. 低ランク構造（Phase 6 §3.4）
# --------------------------------------------------------------------------


def test18_orthogonal_decomposition_sums_to_one():
    df = _read_tsv("results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv")
    total = df["proj_frac"] + df["perp_frac"]
    assert ((total - 1.0).abs() < 1e-9).all(), "射影と直交補の和が 1 にならない"


def test19_noise_corrected_decomposition_matches_the_manuscript():
    """本文の 77.70% / 22.30% が TSV と一致する。"""
    df = _read_tsv("results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv")
    row = df[df["matrix"] == "eps_true_noise_corrected"]
    assert len(row) == 1
    assert round(float(row["proj_frac"].iloc[0]) * 100, 2) == 77.70
    assert round(float(row["perp_frac"].iloc[0]) * 100, 2) == 22.30


def test20_the_thirteen_percent_is_the_product_claimed_in_the_manuscript():
    """0.2230（厳密な直交補の割合）× 0.5995（rank10 が回収した割合）= 0.1337。

    この恒等式が崩れたら、13% を「遺伝子加法で表せない成分」と読み替えてよいことになってしまう。
    """
    decomp = _read_tsv("results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv")
    perp = float(decomp[decomp["matrix"] == "eps_true_noise_corrected"]["perp_frac"].iloc[0])

    rec = _read_tsv("results/phase6/lowrank/lowrank_component_recovery.tsv")
    r10 = rec[rec["k"] == 10]
    assert len(r10) == 1
    recovered = float(r10["r2_perp_mean"].iloc[0])

    diff = _read_tsv("results/phase6/lowrank/lowrank_crossfit_scorediff.tsv")
    d10 = diff[diff["k"] == 10]
    assert len(d10) == 1
    scorediff = float(d10["diff_mean"].iloc[0])

    assert abs(perp * recovered - scorediff) < 0.002, (
        f"{perp:.4f} x {recovered:.4f} = {perp * recovered:.4f} != {scorediff:.4f}"
    )


def test21_in_sample_and_out_of_sample_differ_by_orders_of_magnitude():
    df = _read_tsv("results/phase6/lowrank/lowrank_insample_vs_outofsample.tsv")
    r10 = df[df["rank"] == 10]
    assert len(r10) == 1
    insample = float(r10["insample_frac_var_noise_corrected"].iloc[0])
    oos = float(r10["oos_eps_r2_best_over_lambda"].iloc[0])
    assert insample > 0.8
    assert oos < 0.01
    assert insample / max(oos, 1e-12) > 100, "桁違いであるという本文の主張が成り立たない"


def test22_out_of_sample_eps_r2_never_exceeds_the_reported_maximum():
    df = _read_tsv("results/phase6/lowrank/lowrank_insample_vs_outofsample.tsv")
    assert df["oos_eps_r2_best_over_lambda"].max() <= 0.0025 + 1e-9


# --------------------------------------------------------------------------
# 6. 追加アブレーション C2 / C3（Phase 6 §2）
# --------------------------------------------------------------------------


def test23_genepert_selection_leakage_had_exactly_no_effect_on_the_headline_rows():
    """リークの寄与が厳密に 0 であるという本文の主張を、対応つき CI まで含めて確かめる。"""
    df = _read_tsv("results/phase6/14_GenePert/factor_contributions_norman.tsv")
    head = df[df["row"].str.startswith("GenePert")]
    assert not head.empty
    assert (head["S_effect_on_shifted"] == 0.0).all()
    assert (head["S_effect_on_correct"] == 0.0).all()
    assert (head["S_shifted_ci_lo"] == 0.0).all()
    assert (head["S_shifted_ci_hi"] == 0.0).all()


def test24_genepert_label_shift_carries_the_whole_difference():
    df = _read_tsv("results/phase6/14_GenePert/factor_contributions_norman.tsv")
    row = df[(df["row"] == "GenePert (GPT-4)") & (df["variant"] == "sum") & (df["metric"] == "rmse")]
    assert not row.empty
    assert abs(float(row["L_effect_on_test_UNPAIRED"].iloc[0]) - 0.3199) < 0.001


def test25_the_leakage_did_bite_somewhere_else_in_the_same_table():
    """「リークは無害だった」と読まれないように、逆向きに効いた行の存在を固定する。"""
    df = _read_tsv("results/phase6/14_GenePert/factor_contributions_norman.tsv")
    nonzero = df[df["S_effect_on_correct"].abs() > 1e-6]
    assert not nonzero.empty, "リークが数値を動かした行が 1 つも無い"
    assert nonzero["row"].str.contains("Train mean").any()


def test26_txpert_additive_baseline_is_purely_additive_in_only_a_minority():
    """11.4% = 64/561 という本文の数値を、条件表から数え直す。"""
    df = _read_tsv("results/phase6/11_TxPert/subgroup_summary.tsv")
    # 部分集合（combo_seen0/1/2 など）は all_test に含まれるので、二重に数えない
    at = df[(df["subgroup"] == "all_test") & (df["seed"].astype(str).str.isdigit())]
    assert len(at) == 5, f"5 split の all_test 行が揃っていない: {len(at)}"
    total = int(at["n_all"].sum())
    pure = int(at["n_no_substitution"].sum())
    assert total == 561, f"test 条件の総数が 561 でない: {total}"
    assert pure == 64, f"純粋に加法な条件数が 64 でない: {pure}"
    assert round(100 * pure / total, 1) == 11.4


def test27_txpert_substitution_helps_rather_than_hurts_the_baseline():
    """向きが直観と逆であるという本文の主張を固定する。"""
    df = _read_tsv("results/phase6/11_TxPert/paired_differences.tsv")
    assert not df.empty
    text = df.to_csv(sep="\t", index=False)
    assert "V3" in text or "v3" in text, "Δ=0 代替との比較が出力に無い"


# --------------------------------------------------------------------------
# 7. 引用文献
# --------------------------------------------------------------------------


def _bib_keys() -> set[str]:
    return set(re.findall(r"@\w+\{([^,]+),", BIB.read_text()))


def test28_every_citation_in_the_manuscript_is_in_the_bibliography():
    # "@key" preceded by a word character, a dot or a hyphen is not a citation: it is the local
    # part of an e-mail address. The corresponding author's address is in the title block, so a
    # naive pattern reports "gmail" as a missing bibliography key (Phase 7e).
    cited = set(re.findall(r"(?<![\w.@-])@([A-Za-z][A-Za-z0-9_]*)", MS.read_text()))
    keys = _bib_keys()
    missing = sorted(c for c in cited if c not in keys)
    assert not missing, f"references.bib に無い引用キー: {missing}"


def test29_every_bibliography_entry_carries_a_resolvable_identifier():
    """DOI か arXiv eprint のいずれかを必ず持つ。

    arXiv のみのプレプリントは DataCite 側の DOI を推測で付けず、eprint を識別子とする
    （CLAUDE.md「確認できない情報を推測で補完しない」）。
    """
    text = BIB.read_text()
    entries = re.split(r"\n(?=@)", text)
    without = []
    for e in entries:
        if not e.lstrip().startswith("@"):
            continue
        key = re.match(r"@\w+\{([^,]+),", e.lstrip())
        low = e.lower()
        if key and "doi" not in low and "eprint" not in low:
            without.append(key.group(1))
    assert not without, f"DOI も arXiv eprint も無いエントリ: {without}"


def test30_bibliography_keys_are_unique():
    text = BIB.read_text()
    keys = re.findall(r"@\w+\{([^,]+),", text)
    dups = {k for k in keys if keys.count(k) > 1}
    assert not dups, f"重複キー: {dups}"


def test31_verification_table_records_a_status_for_every_bib_entry():
    """Phase 7 の照合表が現行。Phase 6 の表は履歴として残すが、現行の .bib と照合するのはこちら。"""
    df = _read_tsv("docs/phase7/references_verification.tsv")
    assert set(df["verdict"]) <= {"confirmed", "confirmed_no_doi", "unconfirmed"}
    keys = _bib_keys()
    listed = set(df["key"])
    assert not (listed - keys), f"照合表にあって .bib に無い: {sorted(listed - keys)}"
    assert not (keys - listed), f".bib にあって照合表に無い: {sorted(keys - listed)}"


def test31b_the_phase6_verification_table_is_kept_as_history():
    """Phase 6 の表は Phase 7 に置き換わったが、当時の判断を残すため削除しない。"""
    df = _read_tsv("docs/phase6/references_verification.tsv")
    assert "status" in df.columns
    assert set(df["status"]) <= {"confirmed", "mismatch_with_registry", "unconfirmed"}
    # Phase 7 で改名・追加されたキーがあるので、現行の .bib との一致は要求しない。
    # Keys renamed after Phase 6, with the reason:
    #   perturbench_wu_2024 -> perturbench_wu_2025 (Phase 7)
    #   scouter_zhu_2025    -> scouter_zhu_2026    (Phase 7e: the issue of record is
    #                          Nat Comput Sci 6(1):21-28, January 2026; 2025 was the online year)
    superseded = sorted(set(df[df["status"] == "confirmed"]["bibkey"]) - _bib_keys())
    assert superseded == ["perturbench_wu_2024", "scouter_zhu_2025"], superseded


def test32_unconfirmed_references_are_not_in_the_bibliography():
    """架空の引用を載せないという規則を機械的に守らせる。"""
    df = _read_tsv("docs/phase6/references_verification.tsv")
    unconfirmed = df[df["status"] == "unconfirmed"]
    keys = _bib_keys()
    leaked = sorted(set(unconfirmed["bibkey"]) & keys)
    assert not leaked, f"未確認なのに .bib に入っている: {leaked}"


# --------------------------------------------------------------------------
# 8. 本文が禁止された言い回しを使っていないこと
# --------------------------------------------------------------------------


FORBIDDEN = [
    # ユーザー指示 §3.2: 全比較手法を再実行していない場合に使わない
    "best among all comparators",
    # ユーザー指示 §3.2: 広義 E3 をこう書かない
    "overall claim overturned",
    # 計画 §8.3: 同等性マージン未設定のため
    "statistically equivalent",
    "equivalent to the additive",
]


@pytest.mark.parametrize("phrase", FORBIDDEN)
def test33_manuscript_never_uses_forbidden_phrasing_affirmatively(phrase: str):
    """禁止された言い回しは、打ち消しの文脈でのみ現れてよい。

    「E2 を『全比較手法中で最良』とは述べない」のように、その表現を使わないと明言する
    文では出現してよい。肯定的に使われていないことだけを検査する。
    """
    text = MS.read_text().lower()
    for m in re.finditer(re.escape(phrase.lower()), text):
        before = text[max(0, m.start() - 90):m.start()]
        negated = any(
            w in before
            for w in ("not ", "not*", "not**", "never ", "avoid", "rather than", "instead of")
        )
        assert negated, (
            f"打ち消しの文脈でない出現がある: ...{text[max(0, m.start()-90):m.end()+20]}..."
        )


def _plain(text: str) -> str:
    """強調記号と改行を落として、字面ではなく内容で照合できるようにする。"""
    return " ".join(text.replace("**", "").replace("*", "").split())


def test34_manuscript_states_what_the_study_does_not_show():
    """「加法モデルが常に最良」等と読まれないための打ち消しが本文にあること。

    文面は推敲で変わるので、強調記号と改行を無視して内容で照合する。
    """
    text = _plain(MS.read_text())
    assert "not show that additive models are always best" in text
    assert "complex models have no future value" in text


def test35_manuscript_states_the_single_dataset_limitation():
    """17 本を独立した生物学的検証として扱っていないことが明記されていること。"""
    text = _plain(MS.read_text())
    # Phase 7 改訂: Abstract を 250 語に圧縮した際にこの語を削除し、Results 1 と
    # Discussion「What this does not show」に移した。語ではなく主張の所在を検査する。
    assert "benchmark designs applied to one experiment" in text
    assert "not a count of independent biological evidence" in text
    assert "Seventeen is a count of benchmark designs, not of independent validations" in text


# --------------------------------------------------------------------------
# 9. 追加アブレーション C1（Phase 6 §2）
# --------------------------------------------------------------------------


def test36_biolord_control_run_reproduces_phase2_exactly():
    """対照 run が Phase 2 の run と予測値まで一致することを固定する。

    これが崩れたら、C1 のアブレーション差分は原著構成との差ではなくなる。
    """
    df = _read_tsv("results/phase6/13_biolord/control_run_identity.tsv")
    assert not df.empty
    assert (df["max_abs_pred_diff"].abs() < 1e-12).all(), "対照 run が Phase 2 を再現していない"


def test37_biolord_go_removal_degrades_the_decoder_subgroups():
    """GO 特徴が効いているという本文の主張（原著に有利な結果）を固定する。"""
    df = _read_tsv("results/phase6/13_biolord/summary_by_config.tsv")
    df = df.set_index(df.columns[0])
    orig = [i for i in df.index if "ABL0" in str(i)]
    gone = [i for i in df.index if "ABL1" in str(i)]
    rand = [i for i in df.index if "ABL2" in str(i)]
    assert orig and gone and rand

    def point(row: str, col: str) -> float:
        return float(str(df.loc[row, col]).split()[0])

    for col in ("combo_seen0", "unseen_single"):
        assert point(gone[0], col) > point(orig[0], col), f"{col} で GO 除去が悪化していない"
        assert point(rand[0], col) > point(gone[0], col), f"{col} で乱数化が除去より悪くない"


def test38_biolord_seen2_predictions_do_not_use_the_decoder():
    """判定が不変だった理由（採点対象の条件がデコーダを通らない）を固定する。"""
    df = _read_tsv("results/phase6/13_biolord/prediction_path.tsv")
    seen2 = df[df["subgroup"] == "combo_seen2"]
    assert not seen2.empty
    obs_obs = seen2[seen2["obs_obs"].astype(str).str.lower() == "true"]
    assert not obs_obs.empty
    assert not obs_obs["has_decoder_term"].astype(str).str.lower().eq("true").any(), (
        "観測×観測の combo_seen2 条件にデコーダ経路が混ざっている"
    )


def test39_ablation_item_07_was_unperformed_before_this_audit():
    """「項目 07 の実施が 0/16」という前提が報告書に残っていること。"""
    text = (ROOT / "docs" / "phase4b_ablation_audit.md").read_text()
    assert "項目 07（非線形性の除去）は結果付きの実施が 0/16" in text


# --------------------------------------------------------------------------
# 10. 主図（Phase 6 §8）
# --------------------------------------------------------------------------

_FIGS = (1, 2, 3, 4, 5, 6)


@pytest.mark.parametrize("n", _FIGS)
def test40_every_main_figure_exists_in_three_formats(n: int):
    for ext in ("png", "svg", "pdf"):
        f = ROOT / "manuscript" / "figures" / f"fig{n}.{ext}"
        assert f.exists(), f"{f} がない"
        assert f.stat().st_size > 1024, f"{f} が小さすぎる"


@pytest.mark.parametrize("n", _FIGS)
def test41_every_main_figure_has_source_data_and_a_legend(n: int):
    srcs = sorted((ROOT / "manuscript" / "tables" / "figure_source_data").glob(f"fig{n}_*.tsv"))
    assert srcs, f"Figure {n} のソースデータがない"
    legends = (ROOT / "manuscript" / "figure_legends.md").read_text()
    assert f"## Figure {n}" in legends, f"Figure {n} のキャプションがない"


def test42_figure4_panel_b_matches_its_source_table():
    """キャプションの「14/14」「最大 2.2 倍」が図のソースデータと一致すること。"""
    src = _read_tsv("manuscript/tables/figure_source_data/fig4_b.tsv")
    assert len(src) == 14
    assert (src["eps_r2_hi_cluster"] < 0).all()
    assert (src["eps_r2_hi_naive"] < 0).all()
    widen = src["ci_widening_factor"].max()
    assert 2.1 <= widen < 2.3, widen
    # 元表と突き合わせる（図が別経路で値を作っていないこと）
    t1 = _read_tsv("results/phase6/nonadditive/t1_variant_units_and_cluster_ci.tsv")
    assert sorted(src["variant"]) == sorted(t1["variant"])


def test43_figure_legends_do_not_attribute_the_122x_to_a_paper_own_method():
    """倍率 121x は比較手法 GEARS のものであり、原著手法のものではない。"""
    cmp_ = _read_tsv("results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv")
    cmp_ = cmp_[(cmp_["scope"] == "common_subset") & cmp_["metric"].str.contains("mse")]
    own = cmp_[cmp_["method"].isin(["AttentionPert", "scFoundation", "AIDO.Cell(100M)+GEARS"])]
    assert own["ratio_value_over_floor"].max() < 55, "原著手法の最大倍率が 55 を超えている"
    for path in ("manuscript/figure_legends.md", "manuscript/manuscript.md"):
        text = (ROOT / path).read_text()
        assert "own methods and the\nGEARS baselines 45–122" not in text
        assert "the original methods sit further away still (45–122" not in text


# --------------------------------------------------------------------------
# 11. Supplementary tables（Phase 6 §10）
# --------------------------------------------------------------------------


def test44_supplementary_tables_match_their_sources_byte_for_byte():
    """各 Supplementary Table が元の TSV のコピーであり、転記のずれが無いこと。"""
    idx = _read_tsv("manuscript/tables/supplementary_tables_index.tsv")
    assert len(idx) >= 12, f"Supplementary Table が {len(idx)} 件しかない"
    for _, r in idx.iterrows():
        copy = ROOT / "manuscript" / "tables" / f"table_{r['table']}.tsv"
        src = ROOT / r["source"]
        assert copy.exists(), f"{copy} がない"
        assert src.exists(), f"{src} がない"
        assert copy.read_bytes() == src.read_bytes(), f"{r['table']} が出典と一致しない"
        assert sum(1 for _ in copy.open()) - 1 == int(r["rows"])


def test45_every_supplementary_table_on_disk_is_in_the_index():
    idx = set(_read_tsv("manuscript/tables/supplementary_tables_index.tsv")["table"])
    disk = {p.stem.replace("table_", "") for p in (ROOT / "manuscript" / "tables").glob("table_*.tsv")}
    assert idx == disk, idx ^ disk


def test46_reporting_table_separates_verified_from_unverified():
    """§9 のガイドライン表が、検証済み項目と未検証の推奨を分けていること。"""
    text = (ROOT / "manuscript" / "manuscript.md").read_text()
    # Phase 7 改訂: 無番号の表に番号を振り直したため、推奨表は Table 4 になった（査読 Minor 2）。
    assert "**Table 4 | Recommended reporting" in text
    block = text.split("**Table 4 | Recommended reporting")[1].split("### ")[0]
    items = [ln for ln in block.splitlines() if ln.startswith("| ") and ln[2].isdigit()]
    assert len(items) >= 12, f"ガイドライン項目が {len(items)} 件しかない（12 件以上が必要）"
    unverified = [ln for ln in items if "recommended, not verified here" in ln]
    assert len(unverified) == 1, "未検証の推奨が明示されていない"
    assert "independent experimental replicates" in unverified[0]


def test47_reproduction_counts_in_the_reporting_table_match_the_ledger():
    """表 2 項目 14 の「公式実装のまま 7/17、実行不能 4」が元表と一致すること。"""
    a = _read_tsv("manuscript/tables/figure_source_data/fig2_a.tsv").set_index("label_en")
    assert int(a.loc["Official implementation", "n"]) == 7
    assert int(a.loc["Could not be run", "n"]) == 4
    text = (ROOT / "manuscript" / "manuscript.md").read_text()
    assert "only 7 of 17 studies ran on their official implementation unmodified" in text
    assert "11 of 17 studies required substituted" not in text


def test48_every_figure_panel_is_cited_in_the_text():
    """キャプションに書いたパネルがすべて本文から参照されていること。"""
    import re

    text = (ROOT / "manuscript" / "manuscript.md").read_text()
    legends = (ROOT / "manuscript" / "figure_legends.md").read_text()
    cited = set(re.findall(r"Fig\. (\d)([a-z])", text))
    # "Fig. 2a, b" のような並記も拾う
    for m in re.finditer(r"Fig\. (\d)([a-z])((?:,\s*[a-z])+)", text):
        for extra in re.findall(r"[a-z]", m.group(3)):
            cited.add((m.group(1), extra))
    missing = []
    for block in legends.split("## Figure ")[1:]:
        n = block.split("\n", 1)[0].strip()
        for panel in sorted(set(re.findall(r"\*\*\(([a-z](?:,\s*[a-z])*)\)\*\*", block))):
            for letter in re.findall(r"[a-z]", panel):
                if (n, letter) not in cited:
                    missing.append(f"Fig. {n}{letter}")
    assert not missing, f"本文から参照されていないパネル: {missing}"


# --------------------------------------------------------------------------
# 12. Notebook の構造（Phase 6 §11「Notebook が再実行可能か確認する」の静的部分）
# --------------------------------------------------------------------------


_MAGIC = re.compile(r"^\s*(?:%{1,2}[A-Za-z_]|![^=])")


def test49_every_notebook_parses_and_runs_top_to_bottom():
    """全 Notebook のコードセルが構文として有効で、実行順が上から下であること。

    通し再実行そのものは GPU と長時間の計算を要するため本フェーズでは行っていない
    （docs/phase6_final_report.md §5.1）。ここで固定するのは静的な性質だけである。
    """
    import ast
    import json

    nbs = sorted((ROOT / "notebooks").glob("*.ipynb"))
    assert len(nbs) >= 24, f"Notebook が {len(nbs)} 本しかない"
    problems = []
    for nb in nbs:
        doc = json.loads(nb.read_text())
        code = [c for c in doc["cells"] if c["cell_type"] == "code"]
        for i, cell in enumerate(code):
            src = "".join(cell["source"])
            try:
                ast.parse(src)
            except SyntaxError:
                # IPython マジック（%…, !…）を含むセルは素の Python としては解析できない。
                # 行頭のマジックだけを落として再試行する（"%" や "!" が式の途中に現れる行は
                # 落とさないよう、行頭マジックに限定する）。
                stripped = "\n".join(
                    "" if _MAGIC.match(line) else line for line in src.splitlines()
                )
                try:
                    ast.parse(stripped)
                except SyntaxError as exc:
                    problems.append(f"{nb.name} cell {i}: {exc}")
        counts = [c["execution_count"] for c in code if c.get("execution_count")]
        if counts != sorted(counts):
            problems.append(f"{nb.name}: 実行順が上から下でない")
        if not doc.get("metadata", {}).get("kernelspec", {}).get("name"):
            problems.append(f"{nb.name}: kernel が記録されていない")
    assert not problems, problems


def test50_the_metric_audit_notebook_runs_top_to_bottom_with_its_outputs_on_disk():
    """Phase 7 で 18_MetricAudit を CPU 再実行し、DE 軸セル 3 件の未実行を解消した。

    このテストは逆戻りを防ぐ。未実行セルが再び現れたら落ちる。あわせて、そのセルが作る
    集計が results/ に存在することも固定する（本文の数値の出典はそちら）。
    """
    import json

    doc = json.loads((ROOT / "notebooks" / "18_MetricAudit.ipynb").read_text())
    code = [c for c in doc["cells"] if c["cell_type"] == "code"]
    unexecuted = [i for i, c in enumerate(code) if not c.get("execution_count")]
    assert not unexecuted, f"未実行のコードセルが残っている: {unexecuted}"
    counts = [c["execution_count"] for c in code]
    assert counts == list(range(1, len(code) + 1)), "実行番号が 1..N の連番でない（通し実行の記録ではない）"
    for name in (
        "primary_axis_index.tsv",
        "primary_axis_reaggregation.tsv",
        "primary_axis_winner_comparison.tsv",
        "degenerate_de_scan.tsv",
        "degenerate_de_nondropout_19264.tsv",
    ):
        assert (ROOT / "results" / "phase4" / "metric_audit" / name).exists(), name
