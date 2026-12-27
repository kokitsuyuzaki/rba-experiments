"""Phase 7 M-4 / M-5(b): 全 17 本の主要判定を、クラスタ化ブートストラップで再推定する。

査読指摘（`docs/phase7/referee_review.md` §1 M-4, M-5(b), §6 B カテゴリ）への対応。

読み取り専用。Phase 2/3/4/5/6 の出力は一切書き換えない。新規学習・GPU 推論は行わない。
出力は `results/phase7/verdict_robustness.tsv` と `results/phase7/verdict_robustness_estimators.tsv` のみ。

推定量（§方法。詳細は docs/phase7/verdict_robustness.md）:

  Δ̂ = s · T(観測された条件集合)      s = +1（大きいほど良い尺度） / −1（小さいほど良い尺度）
  → Δ̂ < 0 ⟺ 加法モデルのほうが良い（本研究の既存の符号規約と同じ）

  T は各論文の主要比較の集計関数そのもの（mean_cond / splitmean / splitmedian / splitratio）。

  (a) 条件ブートストラップ: 条件 c を復元抽出し、選ばれた条件の全行で T を再計算する。
  (b) 遺伝子クラスターブートストラップ: 摂動遺伝子 g を復元抽出し、条件 c の多重度を
      w_c = Π_{g∈c} (g の抽出回数) として T を再計算する（experiment_plan v0.3 §7.2(3)）。
      これは `scripts/papers/04_scGPT/rba04.py::gene_cluster_bootstrap` および
      `scripts/papers/07_AIDO.Cell/baseline_audit.py::gene_cluster_bootstrap` の重み付き平均と
      平均集計の場合は数学的に同一で、中央値・比の集計にも拡張できるよう多重度展開で実装した。

使い方: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
        /data/conda/envs/rba-additive/bin/python -I scripts/phase7/verdict_robustness.py
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
RUNS = "/data/rba/runs"
OUT = os.path.join(ROOT, "results/phase7")
os.makedirs(OUT, exist_ok=True)

NBOOT = 10_000
SEED = 20261227          # 本スクリプトの固定 seed（記録のため）
SEED_XCHECK = 0          # 既存実装（04/07/15/16）の再現確認に使う seed

# --------------------------------------------------------------------------------------
# 共通ユーティリティ
# --------------------------------------------------------------------------------------


def genes_of(cond: str) -> list[str]:
    """条件ラベルから摂動遺伝子を取り出す（`A+B` / `A+ctrl` / `A`）。"""
    return [g for g in str(cond).split("+") if g and g != "ctrl"]


class Statistic:
    """各論文の主要比較の集計関数 T を、条件の多重度ベクトルから計算できる形で保持する。"""

    def __init__(self, df: pd.DataFrame, agg: str, sign: int):
        df = df.reset_index(drop=True)
        self.agg = agg
        self.sign = sign
        self.conds = list(pd.unique(df["condition"]))
        cond_arr = df["condition"].to_numpy()
        self.idx = [np.flatnonzero(cond_arr == c) for c in self.conds]
        self.a = df["a"].to_numpy(float)
        self.d = df["d"].to_numpy(float)
        self.run = pd.factorize(df["run"].astype(str))[0]
        self.nrm = df["nrm"].to_numpy(float) if "nrm" in df.columns else None
        self.n_rows = len(df)
        self.n_runs = int(pd.Series(self.run).nunique())

    # -- T の本体 ---------------------------------------------------------------------
    def _T(self, rows: np.ndarray) -> float:
        a, d = self.a[rows], self.d[rows]
        if self.agg == "mean_cond":
            return float(a.mean() - d.mean())
        r = self.run[rows]
        vals = []
        for u in np.unique(r):
            m = r == u
            if self.agg == "splitmean":
                vals.append(a[m].mean() - d[m].mean())
            elif self.agg == "splitmedian":
                vals.append(np.median(a[m]) - np.median(d[m]))
            elif self.agg == "splitratio":
                nm = self.nrm[rows][m].mean()
                if nm == 0:
                    return np.nan
                vals.append((a[m].mean() - d[m].mean()) / nm)
            else:  # pragma: no cover
                raise ValueError(self.agg)
        return float(np.mean(vals))

    def value(self, counts: np.ndarray | None = None) -> float:
        if counts is None:
            counts = np.ones(len(self.conds), dtype=int)
        rows = np.concatenate([np.repeat(i, k) for i, k in zip(self.idx, counts) if k > 0])
        if rows.size == 0:
            return np.nan
        return self.sign * self._T(rows)

    # -- ブートストラップ ----------------------------------------------------------------
    def boot_condition(self, n: int = NBOOT, seed: int = SEED) -> tuple[float, float, int]:
        """(a) 条件を単位とする対応付きブートストラップ。"""
        rng = np.random.default_rng(seed)
        k = len(self.conds)
        out = np.empty(n)
        for i in range(n):
            counts = np.bincount(rng.integers(0, k, k), minlength=k)
            out[i] = self.value(counts)
        out = out[np.isfinite(out)]
        if len(out) < 100:
            return np.nan, np.nan, len(out)
        return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5)), len(out)

    def boot_gene_cluster(self, n: int = NBOOT, seed: int = SEED) -> tuple[float, float, int, int]:
        """(b) 遺伝子を単位とするクラスターブートストラップ（多重度 = 構成遺伝子の抽出回数の積）。"""
        gl = [genes_of(c) for c in self.conds]
        genes = sorted({g for gs in gl for g in gs})
        gi = {g: i for i, g in enumerate(genes)}
        gidx = [np.array([gi[g] for g in gs], dtype=int) for gs in gl]
        rng = np.random.default_rng(seed)
        ng = len(genes)
        out = []
        for _ in range(n):
            cnt = np.bincount(rng.integers(0, ng, ng), minlength=ng)
            counts = np.array([int(np.prod(cnt[ix])) if len(ix) else 0 for ix in gidx])
            if counts.sum() == 0:
                continue
            v = self.value(counts)
            if np.isfinite(v):
                out.append(v)
        if len(out) < 100:
            return np.nan, np.nan, len(out), ng
        o = np.asarray(out)
        return float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5)), len(o), ng


def sig_direction(lo: float, hi: float) -> str:
    """区間から有意性の向きを決める（本研究の既存の規約: Δ<0 ⟺ 加法モデルが良い）。"""
    if not np.isfinite(lo) or not np.isfinite(hi):
        return "not_computable"
    if hi < 0:
        return "additive_better"
    if lo > 0:
        return "original_better"
    return "no_clear_difference"


# --------------------------------------------------------------------------------------
# 論文ごとのデータ読み込み（主要比較の条件別対応データ）
# --------------------------------------------------------------------------------------


def long(cond, run, a, d, nrm=None) -> pd.DataFrame:
    out = pd.DataFrame({"condition": list(cond), "run": list(run), "a": list(a), "d": list(d)})
    if nrm is not None:
        out["nrm"] = list(nrm)
    return out.dropna(subset=["a", "d"]).reset_index(drop=True)


def load_01(metric: str, add: str):
    """01 CPA: Fig.5D。split ごとの条件別 R² の中央値差 → 13 split 平均。"""
    cpa = pd.read_csv(f"{RUNS}/01_CPA/eval/cpa_eval.tsv", sep="\t")
    cpa = cpa[cpa.model == "cpa"][["condition", "model_split", metric]].rename(
        columns={"model_split": "split", metric: "a"})
    key = "additive_single_train" if add == "Additive-Single" else "additive_regression_train"
    base = pd.read_csv(f"{ROOT}/results/01_CPA/baselines.tsv", sep="\t")
    base = base[(base.model == key) & (base.applicable)][["split", "condition", metric]].rename(
        columns={metric: "d"})
    m = cpa.merge(base, on=["condition", "split"], how="inner")
    return long(m.condition, m.split, m.a, m.d)


def load_02(metric: str, add: str):
    """02 GEARS: Fig.2f。combo_seen2 の加法適用可能条件、5 split、train スコープ。"""
    rows = []
    for seed in range(1, 6):
        g = pd.read_csv(f"{RUNS}/02_GEARS/gears_seed{seed}/test_metrics_per_condition.tsv", sep="\t")
        npb = pd.read_csv(f"{RUNS}/02_GEARS/no_perturb_seed{seed}/test_metrics_per_condition.tsv", sep="\t")
        ad = pd.read_csv(f"{ROOT}/results/02_GEARS/additive/seed{seed}_train_metrics.tsv", sep="\t")
        ad = ad[(ad.method == add) & (ad.subgroup == "combo_seen2")][["condition", metric]].rename(
            columns={metric: "d"})
        g = g[g.subgroup == "combo_seen2"][["condition", metric]].rename(columns={metric: "a"})
        npb = npb[npb.subgroup == "combo_seen2"][["condition", metric]].rename(columns={metric: "nrm"})
        m = g.merge(ad, on="condition").merge(npb, on="condition")
        m["run"] = seed
        rows.append(m)
    m = pd.concat(rows, ignore_index=True)
    return long(m.condition, m.run, m.a, m.d, m.nrm)


def load_03(metric: str, add: str):
    """03 AttentionPert: combo_seen2 / train。A は 5 学習 seed の条件別平均。"""
    ap = pd.read_csv(f"{ROOT}/results/03_AttentionPert/per_condition_ctrl_attnpert.tsv", sep="\t")
    ap = ap[(ap.method == "AttentionPert") & (ap.subgroup == "combo_seen2")]
    ap = ap.groupby(["condition", "split"], as_index=False)[metric].mean().rename(columns={metric: "a"})
    ad = pd.read_csv(f"{ROOT}/results/03_AttentionPert/per_condition_additive.tsv", sep="\t")
    ad = ad[(ad.method == add) & (ad.scope == "train") & (ad.subgroup == "combo_seen2")]
    ad = ad[["condition", "split", metric]].rename(columns={metric: "d"})
    m = ap.merge(ad, on=["condition", "split"], how="inner")
    return long(m.condition, m.split, m.a, m.d)


def load_04(metric: str, add: str):
    """04 scGPT: combo_seen2 ∩ 適用可能、train。A は 3 学習 seed の条件別平均。"""
    d = pd.read_csv(f"{ROOT}/results/04_scGPT/per_condition_metrics.tsv", sep="\t", index_col=0)
    d["key"] = d.index.astype(str)
    d["method"] = d.key.str.split("|").str[0]
    a = d[d.method == "scGPT"].groupby("condition", as_index=False)[metric].mean().rename(columns={metric: "a"})
    dd = d[d.method == f"{add}[train]"][["condition", metric]].rename(columns={metric: "d"})
    m = a.merge(dd, on="condition", how="inner")
    return long(m.condition, ["s1"] * len(m), m.a, m.d)


def load_05(metric: str, add: str):
    d = pd.read_csv(f"{ROOT}/results/05_scFoundation/per_condition_metrics.tsv", sep="\t")
    d = d[d.subgroup == "combo_seen2"]
    a = d[d.method_scope == "scFoundation|model"][["condition", metric]].rename(columns={metric: "a"})
    dd = d[d.method_scope == f"{add}|train"][["condition", metric]].rename(columns={metric: "d"})
    m = a.merge(dd, on="condition", how="inner")
    return long(m.condition, ["s1"] * len(m), m.a, m.d)


def load_07(metric: str, add: str):
    d = pd.read_csv(f"{ROOT}/results/07_AIDO.Cell/per_condition_all.tsv", sep="\t")
    d = d[d.subgroup == "combo_seen2"]
    a = d[d.method == "AIDO.Cell(100M)+GEARS"][["condition", metric]].rename(columns={metric: "a"})
    dd = d[(d.method == add) & (d.scope == "train")][["condition", metric]].rename(columns={metric: "d"})
    m = a.merge(dd, on="condition", how="inner")
    return long(m.condition, ["s1"] * len(m), m.a, m.d)


def load_08(metric: str, add: str):
    """08 Scouter: scouter_split / seen2 / train。split ごとの中央値差 → 5 split 平均。"""
    d = pd.read_csv(f"{ROOT}/results/08_Scouter/per_condition_metrics.tsv.gz", sep="\t")
    d = d[(d.subgroup == "seen2") & (d.scheme == "scouter_split")]
    a = d[d.Method == "Scouter (RBA re-run)"][["cond", "split", metric]].rename(columns={metric: "a"})
    dd = d[(d.Method == add) & (d.scope == "train")][["cond", "split", metric]].rename(columns={metric: "d"})
    m = a.merge(dd, on=["cond", "split"], how="inner")
    return long(m["cond"], m.split, m.a, m.d)


def load_12(metric: str, add: str):
    """12 scLAMBDA: combo_seen2 の Additive-Single 適用可能部分集合、train、10 split。"""
    rows = []
    for seed in range(10):
        d = pd.read_csv(f"{RUNS}/12_scLAMBDA/eval_main/metrics_seed{seed}.tsv", sep="\t")
        d = d[d.subgroup == "combo_seen2"]
        a = d[d.method == "scLAMBDA"][["condition", metric]].rename(columns={metric: "a"})
        dd = d[d.method == f"{add}|train"][["condition", metric]].rename(columns={metric: "d"})
        m = a.merge(dd, on="condition", how="inner")
        m["run"] = seed
        rows.append(m)
    m = pd.concat(rows, ignore_index=True)
    return long(m.condition, m.run, m.a, m.d)


def load_13(metric: str, add: str):
    """13 biolord: 正規化 MSE（平均の比）。combo_seen2 / train 適用可能、5 split。"""
    d = pd.read_csv(f"{ROOT}/results/13_biolord/per_condition_mse_de.tsv", sep="\t")
    flag = "AS_applicable[train]" if add == "Additive-Single" else "AR_applicable[train]"
    d = d[(d.subgroup == "combo_seen2") & (d[flag])]
    return long(d.condition, d.seed, d["biolord"], d[f"{add}[train]"], d["NoPerturb(rerun)"])


def load_15(metric: str, add: str, model: str = "scgenept_go_all_gpt_concat"):
    """15 scGenePT: 公開 checkpoint (seed42)、seen 2/2 の適用可能 14 条件、train。"""
    a = pd.read_csv(f"{RUNS}/15_scGenePT/published_seed42/{model}/rba_published_percondition.tsv", sep="\t")
    suffix = "single" if add == "Additive-Single" else "regression"
    dd = pd.read_csv(f"{ROOT}/results/15_scGenePT/additive_{suffix}_train_percondition.tsv", sep="\t")
    dd = dd[["condition", metric]].rename(columns={metric: "d"})
    a = a[["condition", metric]].rename(columns={metric: "a"})
    m = a.merge(dd, on="condition", how="inner")
    return long(m.condition, ["s1"] * len(m), m.a, m.d)


def load_16(metric: str, add: str):
    """16 SC-MAMBA2: Seen2 / train 適用可能 14 条件。A は 3 seed の条件別平均。"""
    seeds = []
    for s in range(3):
        x = pd.read_csv(f"{ROOT}/results/16_SC-MAMBA2/reproduced_per_condition_full_ps_seed{s}.tsv", sep="\t")
        seeds.append(x[x.subgroup == "Seen2"][["condition", metric]])
    a = pd.concat(seeds).groupby("condition", as_index=False)[metric].mean().rename(columns={metric: "a"})
    ad = pd.read_csv(f"{ROOT}/results/16_SC-MAMBA2/additive/additive_per_condition.tsv", sep="\t")
    ad = ad[(ad.method == add) & (ad.info_scope == "train") & (ad.subgroup == "Seen2")]
    ad = ad[["condition", metric]].rename(columns={metric: "d"})
    m = a.merge(ad, on="condition", how="inner")
    return long(m.condition, ["s1"] * len(m), m.a, m.d)


# --------------------------------------------------------------------------------------
# 主要比較の定義（どの行が主要かの根拠は docs/phase7/verdict_robustness.md §2 に記録）
# --------------------------------------------------------------------------------------

# sign: +1 = 大きいほど良い尺度, -1 = 小さいほど良い尺度
SPECS = [
    # paper_id, method, headline(主要行か), metric_label, metric_col, subgroup, info_scope,
    # sign, agg, loader, 原著側の手法名, 原著の判定の出所
    dict(paper_id="01", method="CPA", headline=True, metric="R2_mean", col="R2_mean",
         subgroup="OOD doubles (131)", scope="train", sign=+1, agg="splitmedian", load=load_01,
         A="CPA (RBA 再現)", source="results/01_CPA/claims.tsv (analysis=primary)"),
    dict(paper_id="01", method="CPA", headline=False, metric="R2_mean_DE", col="R2_mean_DE",
         subgroup="OOD doubles (131)", scope="train", sign=+1, agg="splitmedian", load=load_01,
         A="CPA (RBA 再現)", source="results/01_CPA/claims.tsv (analysis=primary)"),
    dict(paper_id="02", method="GEARS", headline=True, metric="mse_top20_de_non_dropout",
         col="mse_top20_de_non_dropout", subgroup="combo_seen2", scope="train", sign=-1,
         agg="splitmean", load=load_02, A="GEARS (RBA 再現)",
         source="results/02_GEARS/primary_comparisons.json (P1) / claim_audit_provisional.tsv"),
    dict(paper_id="02", method="GEARS", headline=False, metric="pearson_delta", col="pearson_delta",
         subgroup="combo_seen2", scope="train", sign=+1, agg="splitmean", load=load_02,
         A="GEARS (RBA 再現)", source="results/02_GEARS/claim_audit_provisional.tsv (secondary)"),
    dict(paper_id="03", method="AttentionPert", headline=True, metric="mse_de", col="mse_de",
         subgroup="combo_seen2", scope="train", sign=-1, agg="splitmean", load=load_03,
         A="AttentionPert (RBA 再現, 5 seed 平均)", source="results/03_AttentionPert/claims.tsv (C1/C3)"),
    dict(paper_id="03", method="AttentionPert", headline=False, metric="pearson_delta_all",
         col="pearson_delta_all", subgroup="combo_seen2", scope="train", sign=+1, agg="splitmean",
         load=load_03, A="AttentionPert (RBA 再現, 5 seed 平均)",
         source="results/03_AttentionPert/claims.tsv (C1/C3)"),
    dict(paper_id="04", method="scGPT", headline=True, metric="pearson_delta", col="pearson_delta",
         subgroup="combo_seen2 ∩ applicable", scope="train", sign=+1, agg="mean_cond", load=load_04,
         A="scGPT (RBA 再現, 3 seed 平均)", source="results/04_scGPT/claims.tsv (C1)"),
    dict(paper_id="04", method="scGPT", headline=False, metric="pearson_de_delta", col="pearson_de_delta",
         subgroup="combo_seen2 ∩ applicable", scope="train", sign=+1, agg="mean_cond", load=load_04,
         A="scGPT (RBA 再現, 3 seed 平均)", source="results/04_scGPT/claims.tsv (C2)"),
    dict(paper_id="05", method="scFoundation", headline=True, metric="mse_de", col="mse_de",
         subgroup="combo_seen2", scope="train", sign=-1, agg="mean_cond", load=load_05,
         A="scFoundation (RBA 再現)", source="results/05_scFoundation/claims.tsv (C1)"),
    dict(paper_id="07", method="AIDO.Cell", headline=True, metric="mse_de", col="mse_de",
         subgroup="combo_seen2 (0/2 Unseen 列)", scope="train", sign=-1, agg="mean_cond", load=load_07,
         A="AIDO.Cell(100M)+GEARS (RBA 再実装)", source="results/07_AIDO.Cell/claims.tsv (C1)"),
    dict(paper_id="08", method="Scouter", headline=True, metric="NormMSE", col="NormMSE",
         subgroup="seen2 (scouter_split)", scope="train", sign=-1, agg="splitmedian", load=load_08,
         A="Scouter (RBA 再現, scELMo)", source="results/08_Scouter/claims.tsv (C1, analysis=main)"),
    dict(paper_id="08", method="Scouter", headline=False, metric="1-PCC", col="1-PCC",
         subgroup="seen2 (scouter_split)", scope="train", sign=-1, agg="splitmedian", load=load_08,
         A="Scouter (RBA 再現, scELMo)", source="results/08_Scouter/claims.tsv (C1, analysis=main)"),
    dict(paper_id="12", method="scLAMBDA", headline=True, metric="pcc_hvg", col="pcc_hvg",
         subgroup="combo_seen2 ∩ applicable", scope="train", sign=+1, agg="splitmean", load=load_12,
         A="scLAMBDA (RBA 再現)", source="results/12_scLAMBDA/claims.tsv (C1/C2)"),
    dict(paper_id="12", method="scLAMBDA", headline=False, metric="w2_hvg", col="w2_hvg",
         subgroup="combo_seen2 ∩ applicable", scope="train", sign=-1, agg="splitmean", load=load_12,
         A="scLAMBDA (RBA 再現)", source="results/12_scLAMBDA/claims.tsv (C1/C2)"),
    dict(paper_id="13", method="biolord", headline=True, metric="normalized MSE top-20 DE",
         col="-", subgroup="combo_seen2 ∩ applicable", scope="train", sign=-1, agg="splitratio",
         load=load_13, A="biolord (RBA 再現)", source="results/13_biolord/claims.tsv (C1)"),
    dict(paper_id="15", method="scGenePT", headline=True, metric="Pearson ΔTop20",
         col="pearson_delta_de", subgroup="seen 2/2 ∩ applicable", scope="train", sign=+1,
         agg="mean_cond", load=load_15, A="scGenePT GO-all (公開 ckpt seed42)",
         source="results/15_scGenePT/claims.tsv (primary=True, source=published)"),
    dict(paper_id="16", method="SC-MAMBA2", headline=True, metric="pearson_delta", col="pearson_delta",
         subgroup="Seen2 ∩ applicable", scope="train", sign=+1, agg="mean_cond", load=load_16,
         A="SC-MAMBA2 (RBA 再現, 3 seed 平均)", source="results/16_SC-MAMBA2/claims.tsv (C1)"),
    dict(paper_id="16", method="SC-MAMBA2", headline=False, metric="pearson_delta_de",
         col="pearson_delta_de", subgroup="Seen2 ∩ applicable", scope="train", sign=+1,
         agg="mean_cond", load=load_16, A="SC-MAMBA2 (RBA 再現, 3 seed 平均)",
         source="results/16_SC-MAMBA2/claims.tsv (C1)"),
]

ADDITIVE_MODELS = ["Additive-Single", "Additive-Regression"]

# 再計算できない論文（理由は docs/phase7/verdict_robustness.md §5）
NOT_COMPUTABLE = {
    "06": dict(method="GeneCompass", reason_ja="提案手法の予測値が存在しない（原著実装が実行不能）。"
               "条件別データは比較手法 GEARS の分しかなく、主要判定は 判定不能（再現不能）のまま。"
               "GEARS 対加法モデルの条件／遺伝子クラスター区間は "
               "results/06_GeneCompass/paired_bootstrap_gears_vs_additive.tsv に既計算。",
               reason_en="No stored predictions for the proposed method."),
    "09": dict(method="scLong", reason_ja="提案手法の再現値が存在しない（本学習を実施しない判断）。"
               "保存されているのは原著の報告値（集計値）のみで、条件別の対応データがない。",
               reason_en="No reproduced predictions; only published aggregates."),
    "10": dict(method="PertAdapt", reason_ja="提案手法の予測値が存在しない（実行不能）。条件別ファイルは "
               "加法モデルと No-Change のみ。",
               reason_en="No stored predictions for the proposed method."),
    "11": dict(method="TxPert", reason_ja="提案手法の予測値が存在しない（実行不能）。per_condition_all.tsv の "
               "General 列は原著の比較手法（General baseline）であって TxPert 本体ではない。",
               reason_en="No stored predictions for the proposed method."),
    "17": dict(method="SAMS-VAE", reason_ja="主要尺度 ATE-Pearson は (33 条件 × 5,000 遺伝子) を平坦化した "
               "1 本の相関であり、条件単位に分解できない。条件別に再定義するには保存されていない "
               "ATE 予測（2,500 粒子サンプリング）の GPU 再推論が必要。",
               reason_en="Primary metric is a single correlation over a flattened matrix; "
                         "condition-level decomposition needs GPU re-inference."),
}

# 論文単位の判定（results/phase5/paper_ledger.tsv より。再集計はしない）
LEDGER_COLS = ["paper_id", "label", "method", "verdict_single", "verdict_regression",
               "claim_overturned_single", "claim_overturned_regression", "undecidable_reason"]


# --------------------------------------------------------------------------------------
# 既存の claims.tsv から「元の区間」を引く
# --------------------------------------------------------------------------------------

def original_interval(paper_id: str, metric: str, add: str) -> dict:
    """元の主要比較の Δ・区間・推定量名・既計算のクラスター区間を claims.tsv 等から読む。"""
    R = f"{ROOT}/results"
    get = lambda df, c: df.iloc[0][c] if len(df) and c in df.columns else np.nan
    if paper_id == "01":
        d = pd.read_csv(f"{R}/01_CPA/claims.tsv", sep="\t")
        key = "additive_single_train" if add == "Additive-Single" else "additive_regression_train"
        d = d[(d.analysis == "primary") & (d.metric == metric) & (d.D == key)]
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method="t over 13 per-split median differences",
                    n_applicable=get(d, "n_conditions"), n_total=get(d, "n_conditions"),
                    n_splits=get(d, "n_splits"), verdict=get(d, "verdict"), cluster_ci="")
    if paper_id == "02":
        d = pd.read_csv(f"{R}/02_GEARS/claim_audit_provisional.tsv", sep="\t")
        d = d[(d.scope == "train") & (d.additive_model == add) & (d.subgroup == "combo_seen2")
              & (d.metric == metric)]
        return dict(delta=get(d, "delta_mean"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method="t over 5 per-split mean differences",
                    n_applicable=get(d, "n_applicable_per_seed"), n_total="15,15,9,12,13 of 19,16,19,18,18",
                    n_splits=5, verdict="逆転 (paper_ledger)", cluster_ci="")
    if paper_id == "03":
        d = pd.read_csv(f"{R}/03_AttentionPert/claims.tsv", sep="\t")
        d = d[(d.metric == metric) & (d.subgroup == "combo_seen2") & (d.additive_model == add)
              & (d.info_scope == "train")]
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total"), n_splits=get(d, "n_splits"),
                    verdict=get(d, "verdict"), cluster_ci="")
    if paper_id == "04":
        d = pd.read_csv(f"{R}/04_scGPT/claims.tsv", sep="\t")
        d = d[(d.metric == metric) & (d.additive_model == add) & (d.info_scope == "train")]
        return dict(delta=get(d, "delta (M(A)-M(D))"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total_subgroup"), n_splits=1, verdict=get(d, "verdict"),
                    cluster_ci=f"gene_cluster {get(d, 'gene_cluster_ci')}")
    if paper_id == "05":
        d = pd.read_csv(f"{R}/05_scFoundation/claims.tsv", sep="\t")
        d = d[(d.metric == metric) & (d.subgroup == "combo_seen2") & (d.additive_model == add)
              & (d.info_scope == "train")]
        p = pd.read_csv(f"{R}/05_scFoundation/paired_differences.tsv", sep="\t")
        p = p[(p.info_scope == "train") & (p.metric == metric) & (p.subgroup == "combo_seen2")
              & (p.additive == add)]
        cc = ("gene_cluster [%.4f, %.4f]" % (p.iloc[0].gene_cluster_ci_low, p.iloc[0].gene_cluster_ci_high)
              ) if len(p) else ""
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total"), n_splits=1, verdict=get(d, "verdict"), cluster_ci=cc)
    if paper_id == "07":
        d = pd.read_csv(f"{R}/07_AIDO.Cell/claims.tsv", sep="\t")
        d = d[(d.subgroup == "combo_seen2") & (d.additive_model == add) & (d.scope == "train")]
        cc = ("gene_cluster [%.4f, %.4f]" % (d.iloc[0]["gene_cluster_ci_low"], d.iloc[0]["gene_cluster_ci_high"])
              ) if len(d) else ""
        return dict(delta=get(d, "delta_M(A)-M(D)"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total"), n_splits=1, verdict=get(d, "verdict"), cluster_ci=cc)
    if paper_id == "08":
        d = pd.read_csv(f"{R}/08_Scouter/claims.tsv", sep="\t")
        d = d[(d.analysis == "main") & (d.metric == metric) & (d.subgroup == "seen2")
              & (d.additive_model == add) & (d.info_scope == "train")]
        return dict(delta=get(d, "delta (M(A)-M(D)) = mean_s[med_s(D)-med_s(A)]"),
                    lo=get(d, "ci_low"), hi=get(d, "ci_high"), ci_method=get(d, "ci_method"),
                    n_applicable=get(d, "n_applicable"), n_total=get(d, "n_total"),
                    n_splits=get(d, "n_splits_with_applicable"), verdict=get(d, "verdict"), cluster_ci="")
    if paper_id == "12":
        d = pd.read_csv(f"{R}/12_scLAMBDA/claims.tsv", sep="\t")
        d = d[(d.metric == metric) & (d.additive_model == f"{add} [train]")]
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable_mean_per_split"),
                    n_total=get(d, "n_total_mean_per_split"), n_splits=10, verdict=get(d, "verdict"),
                    cluster_ci="")
    if paper_id == "13":
        d = pd.read_csv(f"{R}/13_biolord/claims.tsv", sep="\t")
        d = d[(d.subgroup == "combo_seen2") & (d.additive_model == add) & (d.scope == "train")]
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total"), n_splits=get(d, "n_splits"), verdict=get(d, "verdict"),
                    cluster_ci="")
    if paper_id == "15":
        d = pd.read_csv(f"{R}/15_scGenePT/claims.tsv", sep="\t")
        d = d[(d.primary == True) & (d.source == "published") & (d.original_method == "scGenePT_GO-all")
              & (d.additive_model == add) & (d.info_scope == "train")]
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method=get(d, "ci_method"), n_applicable=get(d, "n_applicable"),
                    n_total=get(d, "n_total"), n_splits=1, verdict=get(d, "verdict"),
                    cluster_ci=f"gene_cluster {get(d, 'gene_cluster_ci')}")
    if paper_id == "16":
        d = pd.read_csv(f"{R}/16_SC-MAMBA2/paired_comparison_3seeds.tsv", sep="\t")
        d = d[(d.info_scope == "train") & (d.additive_model == add) & (d.metric == metric)
              & (d.subgroup == "Seen2")]
        cc = ("gene_cluster [%.4f, %.4f]" % (d.iloc[0].gc_ci_low, d.iloc[0].gc_ci_high)) if len(d) else ""
        return dict(delta=get(d, "delta"), lo=get(d, "ci_low"), hi=get(d, "ci_high"),
                    ci_method="condition paired bootstrap 10,000 (3-seed condition means)",
                    n_applicable=get(d, "n_applicable"), n_total=18, n_splits=1,
                    verdict="判定不能（再現不能）", cluster_ci=cc)
    raise KeyError(paper_id)


def genepert_rows() -> list[dict]:
    """14 GenePert: 既計算の条件／遺伝子クラスター区間をそのまま引く（再計算しない）。

    選択パイプライン（fold × family × hyperparameter の入れ子選択）を再実装せずに済ませるため、
    `scripts/papers/14_GenePert/analyze.py::gene_cluster_idx` で計算済みの値を使う。
    """
    p = pd.read_csv(f"{ROOT}/results/14_GenePert/norman/paired_differences.tsv", sep="\t")
    cl = pd.read_csv(f"{ROOT}/results/14_GenePert/claims.tsv", sep="\t")
    out = []
    for add in ADDITIVE_MODELS:
        for metric, sign in (("rmse", -1), ("corr", +1)):
            r = p[(p.dataset == "Norman") & (p.A == "GenePert (GPT-4)") & (p.D == add)
                  & (p.metric == metric)]
            c = cl[(cl.dataset == "Norman") & (cl.metric == metric) & (cl.additive_model == add)]
            if not len(r):
                continue
            r = r.iloc[0]
            out.append(dict(
                paper_id="14", method="GenePert", metric=metric,
                subgroup="double (Norman)", info_scope="published procedure", additive_model=add,
                headline=(metric == "rmse"), sign=sign,
                A="GenePert (GPT-4, RBA 再実装)", source="results/14_GenePert/claims.tsv (C1/C2)",
                n_applicable=int(r.n), n_total=131, n_splits=5, n_runs=5,
                orig_delta=r.delta_A_minus_D_oriented, orig_lo=r.ci_cond_lo, orig_hi=r.ci_cond_hi,
                orig_ci_method="paired condition bootstrap 10k",
                orig_cluster_ci="gene_cluster [%.4f, %.4f]" % (r.ci_genecluster_lo, r.ci_genecluster_hi),
                orig_verdict=(c.iloc[0].verdict if len(c) else ""),
                orig_sig=r.sig_cond_bootstrap,
                a_delta=r.delta_A_minus_D_oriented, a_lo=r.ci_cond_lo, a_hi=r.ci_cond_hi,
                a_sig=r.sig_cond_bootstrap, a_nboot=np.nan,
                b_lo=r.ci_genecluster_lo, b_hi=r.ci_genecluster_hi,
                b_sig=r.sig_genecluster_bootstrap, b_nboot=np.nan, b_ngenes=np.nan,
                recomputed="no (既計算値を転記)",
                a_same_estimand_as_original="yes (定義上同一の推定量)",
                condition_clustering_inert="yes (各条件が 1 行のみ)",
                note=("既計算。scripts/papers/14_GenePert/analyze.py の gene_cluster_idx による。"
                      "本スクリプトでは再計算していない（fold×family×hyperparameter の入れ子選択を"
                      "再実装しないため）。"),
            ))
    return out


# --------------------------------------------------------------------------------------
# 実行
# --------------------------------------------------------------------------------------

def main() -> None:
    est_rows: list[dict] = []

    for spec in SPECS:
        for add in ADDITIVE_MODELS:
            pid = spec["paper_id"]
            if pid == "05" and add == "Additive-Regression":
                pass  # 05 は両方とも読める
            df = spec["load"](spec["col"], add)
            if len(df) == 0:
                continue
            st = Statistic(df, spec["agg"], spec["sign"])
            point = st.value()
            a_lo, a_hi, a_nb = st.boot_condition()
            b_lo, b_hi, b_nb, ngenes = st.boot_gene_cluster()
            orig = original_interval(pid, spec["metric"], add)
            # (a) が「元の推定量そのもの」なのか、推定量の取り替えを伴うのかを明記する。
            same = ("yes (定義上同一の推定量。差は seed 由来の Monte-Carlo 誤差のみ)"
                    if "bootstrap" in str(orig["ci_method"]).lower()
                    else f"no (元は split 単位の {orig['ci_method']}。(a) は条件単位の推定量への取り替えを含む)")
            # 条件クラスター化が定義上作用しないケース（1 条件 = 1 行）を明示する（referee M-9 と同じ論点）。
            inert = ("yes (各条件が 1 行のみ。クラスター = 条件 = 標本単位)"
                     if st.n_rows == len(st.conds) else "no")
            est_rows.append(dict(
                paper_id=pid, method=spec["method"], metric=spec["metric"],
                subgroup=spec["subgroup"], info_scope=spec["scope"], additive_model=add,
                headline=spec["headline"], sign=spec["sign"], A=spec["A"], source=spec["source"],
                n_applicable=orig["n_applicable"], n_total=orig["n_total"],
                n_unique_conditions=len(st.conds), n_rows=st.n_rows, n_runs=st.n_runs,
                n_splits=orig["n_splits"],
                orig_delta=orig["delta"], orig_lo=orig["lo"], orig_hi=orig["hi"],
                orig_ci_method=orig["ci_method"], orig_cluster_ci=orig["cluster_ci"],
                orig_verdict=orig["verdict"],
                orig_sig=sig_direction(orig["lo"], orig["hi"]),
                a_delta=point, a_lo=a_lo, a_hi=a_hi, a_sig=sig_direction(a_lo, a_hi), a_nboot=a_nb,
                b_lo=b_lo, b_hi=b_hi, b_sig=sig_direction(b_lo, b_hi), b_nboot=b_nb, b_ngenes=ngenes,
                recomputed="yes", agg=spec["agg"],
                a_same_estimand_as_original=same, condition_clustering_inert=inert, note="",
            ))

    est_rows += genepert_rows()
    est = pd.DataFrame(est_rows)

    # 再計算できない論文を行として残す
    nc = []
    for pid, info in NOT_COMPUTABLE.items():
        nc.append(dict(paper_id=pid, method=info["method"], metric="(主要尺度)", subgroup="-",
                       info_scope="-", additive_model="both", headline=True,
                       recomputed="no", note=info["reason_ja"]))
    est = pd.concat([est, pd.DataFrame(nc)], ignore_index=True)
    est["paper_id"] = est["paper_id"].astype(str).str.zfill(2)
    est = est.sort_values(["paper_id", "additive_model", "metric"]).reset_index(drop=True)
    est.to_csv(f"{OUT}/verdict_robustness_estimators.tsv", sep="\t", index=False)

    # ---------------- 論文単位の統合表 ----------------
    led = pd.read_csv(f"{ROOT}/results/phase5/paper_ledger.tsv", sep="\t")
    led["paper_id"] = led["paper_id"].astype(str).str.zfill(2)
    rows = []
    for _, L in led.iterrows():
        pid = L.paper_id
        for add in ADDITIVE_MODELS:
            v = L.verdict_single if add == "Additive-Single" else L.verdict_regression
            ov = (L.claim_overturned_single if add == "Additive-Single"
                  else L.claim_overturned_regression)
            sub = est[(est.paper_id == pid) & (est.headline == True)
                      & (est.additive_model == add)]
            if len(sub) == 0:
                info = NOT_COMPUTABLE.get(pid, {})
                rows.append(dict(
                    paper_id=pid, label=L.label, method=L.method, additive_model=add,
                    metric="(主要尺度)", subgroup="-", info_scope="-",
                    n_applicable="-", n_total="-", n_unique_conditions="-", n_splits="-", n_runs="-",
                    orig_delta="", orig_ci="", orig_ci_method="", orig_sig="",
                    a_delta="", a_ci="", a_sig="",
                    b_ci="", b_sig="",
                    cluster_already_computed="no",
                    a_same_estimand_as_original="-", condition_clustering_inert="-",
                    original_verdict=v, verdict_under_a="not_computable",
                    verdict_under_b="not_computable", verdict_changes="not_computable",
                    claim_overturned_strict=ov,
                    reason=info.get("reason_ja", "主要比較の条件別対応データが保存されていない。"),
                ))
                continue
            r = sub.iloc[0]
            # 判定（有意性の向き）の比較。論文単位の verdict は phase5 の定義のままで、
            # ここでは「主要比較の有意性の向きが区間の取り替えで変わるか」を記録する。
            def _verdict(sig):
                if sig == "additive_better":
                    return "逆転（加法モデルが有意に良い）"
                if sig == "original_better":
                    return "原著手法が有意に良い"
                if sig == "no_clear_difference":
                    return "明確な差なし"
                return "not_computable"
            va, vb = _verdict(r.a_sig), _verdict(r.b_sig)
            vo = _verdict(r.orig_sig)
            changes = []
            if va != vo:
                changes.append("(a)")
            if vb != vo:
                changes.append("(b)")
            rows.append(dict(
                paper_id=pid, label=L.label, method=L.method, additive_model=add,
                metric=r.metric, subgroup=r.subgroup, info_scope=r.info_scope,
                n_applicable=r.n_applicable, n_total=r.n_total,
                n_unique_conditions=r.get("n_unique_conditions", ""),
                n_splits=r.n_splits, n_runs=r.get("n_runs", ""),
                orig_delta=r.orig_delta, orig_ci=f"[{r.orig_lo:.6g}, {r.orig_hi:.6g}]",
                orig_ci_method=r.orig_ci_method, orig_sig=vo,
                a_delta=r.a_delta,
                a_ci=(f"[{r.a_lo:.6g}, {r.a_hi:.6g}]" if np.isfinite(r.a_lo) else "not_computable"),
                a_sig=va,
                b_ci=(f"[{r.b_lo:.6g}, {r.b_hi:.6g}]" if np.isfinite(r.b_lo) else "not_computable"),
                b_sig=vb,
                cluster_already_computed=("yes" if str(r.orig_cluster_ci) not in ("", "nan") else "no"),
                a_same_estimand_as_original=r.get("a_same_estimand_as_original", ""),
                condition_clustering_inert=r.get("condition_clustering_inert", ""),
                original_verdict=v,
                verdict_under_a=va, verdict_under_b=vb,
                verdict_changes=("no" if not changes else "yes: " + ",".join(changes)),
                claim_overturned_strict=ov,
                reason=str(r.get("note", "")),
            ))
    out = pd.DataFrame(rows)
    out["paper_id"] = out["paper_id"].astype(str).str.zfill(2)
    out = out.sort_values(["paper_id", "additive_model"]).reset_index(drop=True)
    out.to_csv(f"{OUT}/verdict_robustness.tsv", sep="\t", index=False)

    print("wrote", f"{OUT}/verdict_robustness.tsv", out.shape)
    print("wrote", f"{OUT}/verdict_robustness_estimators.tsv", est.shape)
    print("seed", SEED, "nboot", NBOOT)


if __name__ == "__main__":
    main()
