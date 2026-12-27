#!/usr/bin/env python
"""Phase 7 T6 / T7 / T8 — 原稿の数値と推定量の定義を、保存済みファイルと実装から確定する。

読み取りのみ。新規計算は行列積を伴わない算術（比・積・標準偏差の引用）だけ。

  T6 (M-6b,c) : 低ランク解析の未記載数値の確認
                -> results/phase7/lowrank_reported_values_check.tsv
  T7 (Mo-6)   : バッチ・構築物変動「<= 0.006」の定義
                -> results/phase7/batch_construct_variation_definition.tsv
  T8 (Mo-5)   : ノイズ天井の estimand
                -> results/phase7/noise_ceiling_estimand.tsv

実行: /data/conda/envs/rba-additive/bin/python -I scripts/phase7/reported_values_check.py
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
LR = os.path.join(ROOT, "results/phase6/lowrank")
NC = os.path.join(ROOT, "results/phase4/noise_ceiling")
LC = os.path.join(ROOT, "results/phase4/learning_curve")
OUT = os.path.join(ROOT, "results/phase7")
os.makedirs(OUT, exist_ok=True)


# --------------------------------------------------------------------------------------
# T6
# --------------------------------------------------------------------------------------
def t6():
    rec = pd.read_csv(os.path.join(LR, "lowrank_component_recovery.tsv"), sep="\t")
    spec = pd.read_csv(os.path.join(LR, "lowrank_component_spectra.tsv"), sep="\t")
    ins = pd.read_csv(os.path.join(LR, "lowrank_insample_spectrum.tsv"), sep="\t")
    od = pd.read_csv(os.path.join(LR, "lowrank_orthogonal_decomposition.tsv"), sep="\t")
    cf = pd.read_csv(os.path.join(LR, "lowrank_crossfit_scorediff.tsv"), sep="\t")
    sim = pd.read_csv(os.path.join(LC, "eps_structure_vs_simulation.tsv"), sep="\t")
    with open(os.path.join(LR, "lowrank_verification.json")) as fh:
        ver = json.load(fh)

    k10 = rec[rec.k == 10].iloc[0]
    cf10 = cf[cf.k == 10].iloc[0]
    ncorr = od[od.matrix == "eps_true_noise_corrected"].iloc[0]
    obs = od[od.matrix == "eps_observed_pseudobulk"].iloc[0]
    sp_true = spec[spec.matrix == "eps_true(noise corrected)"].iloc[0]
    sp_obs = spec[spec.matrix == "eps_observed(splithalf mean)"].iloc[0]
    sur = sim[sim.structure.isin(["sparse", "random"])]

    R = []

    def add(item, reported, measured, source_files, code, note, status):
        R.append(dict(item=item, reported_in_manuscript=reported, measured_value=measured,
                      source_files=source_files, source_code=code, note=note, status=status))

    # (1) 負固有値の寄与と 0 への切り詰め
    add("negative-eigenvalue contribution of the noise-corrected spectrum",
        "3.2% (docs/phase6/lowrank_interpretation.md §4.1 footnote only; absent from the "
        "manuscript and Methods)",
        f"neg_frac = {sp_true['neg_frac']:.7f} (= 3.16%), defined as "
        "-sum(negative eigenvalues) / sum(positive eigenvalues), NOT a count ratio",
        "results/phase6/lowrank/lowrank_component_spectra.tsv (row 'eps_true(noise corrected)'); "
        "results/phase4/learning_curve/eps_structure_vs_simulation.tsv (neg_frac 0.0315507)",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L62-78 `spectrum_stats` "
        "(definition at L65, clipping at L67 `pos = np.clip(ev, 0, None)`, neg_frac at L78); "
        "identical definition in notebooks/22_LearningCurve.ipynb cell 75 L25-42",
        "PR / erank / n90 / n50 are all computed on the clipped spectrum. The in-sample "
        "cumulative-variance table normalises by sum of POSITIVE eigenvalues only "
        "(lowrank_orthogonal_decomposition.py L227 `ev_true[ev_true > 0].sum()`), which is why "
        "lowrank_insample_spectrum.tsv shows 0.968449 (not 1.0) at rank 131.",
        "confirmed")

    # (2) 77.70% +- 0.15 の +- は何か
    add("the +- of '77.70% +- 0.15'",
        "77.70% +- 0.15 (the manuscript does not say what the +- is)",
        f"proj_frac = {ncorr['proj_frac']:.6f}, sd = {ncorr['sd_proj_frac']:.6f} "
        "(0.15 percentage points)",
        "results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv "
        "(matrix = eps_true_noise_corrected, column sd_proj_frac)",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L117-132: "
        "frac_r = <Pi EA_r, EB_r> / <EA_r, EB_r> for r = 1..n_rep; "
        "proj_frac = mean(frac), sd_proj_frac = frac.std(ddof=1)",
        "n_rep = 20 = the number of random cell split-half repetitions stored in "
        "/data/rba/processed/phase4c/eps_splithalf_lognorm.npz (EA, EB shape (20, 131, 5045)). "
        "So the +- is the SD over 20 split-half repetitions of the SAME cells, i.e. it reflects "
        "cell-sampling variability only, not combination or gene sampling.",
        "confirmed")

    # (3) 観測値との取り違え（Fig 4d 凡例）
    add("gene-additive share: noise-corrected vs observed",
        "Fig 4d legend: '77.70% of eps lies in the gene-additive space' and 'a decomposition of "
        "the observed matrix'",
        f"noise-corrected = {ncorr['proj_frac']:.6f} (77.70%); observed pseudobulk = "
        f"{obs['proj_frac']:.6f} (76.62%); split-half mean observed = "
        f"{od[od.matrix == 'eps_observed_splithalf_mean'].iloc[0]['proj_frac']:.6f}",
        "results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L108-132",
        "77.70% is the noise-corrected quantity, 76.62% is the observed one. The legend attaches "
        "the noise-corrected number to the word 'observed'.",
        "discrepancy confirmed (M-6d)")

    # (4) R2_parallel / R2_perp と恒等式の照合
    prod_par = ncorr["proj_frac"] * k10["r2_parallel_mean"]
    prod_perp = ncorr["perp_frac"] * k10["r2_perp_mean"]
    add("R2_parallel and R2_perp (rank-10 estimator) and the identity check",
        "'0.2230 x 0.5995 = 0.1337'; R2_par = 0.638 and R2_perp = 0.600 +- 0.046 are NOT in the "
        "manuscript",
        f"k=10: R2_parallel = {k10['r2_parallel_mean']:.6f} +- {k10['r2_parallel_std']:.6f}, "
        f"R2_perp = {k10['r2_perp_mean']:.6f} +- {k10['r2_perp_std']:.6f}, "
        f"perp_share = {k10['perp_share_of_eps_true_mean']:.6f} +- "
        f"{k10['perp_share_of_eps_true_std']:.6f}",
        "results/phase6/lowrank/lowrank_component_recovery.tsv; "
        "results/phase6/lowrank/lowrank_crossfit_scorediff.tsv",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L164-186 (component recovery, "
        "R2 computed separately inside each subspace with its own unbiased denominator "
        "den_par = <Pi EA, Pi EB>, den_perp = <EA_perp, EB_perp>); L144-162 (cross-fit scores)",
        f"Parallel-side cross-check: proj_frac x R2_parallel = {prod_par:.6f} vs stored "
        f"r2_svd_then_gene_additive(k=10) = {cf10['r2_svd_then_gene_additive_mean']:.6f} "
        f"(absolute difference {abs(prod_par - cf10['r2_svd_then_gene_additive_mean']):.2e}). "
        f"Orthogonal-side: perp_frac x R2_perp = {prod_perp:.6f} vs stored diff(k=10) = "
        f"{cf10['diff_mean']:.6f} (difference "
        f"{abs(prod_perp - cf10['diff_mean']):.2e}). Both match. The +- are SDs over "
        "20 split-half repetitions x 2 fit/evaluate directions = 40 values per k.",
        "confirmed; the identity is NOT circular")

    # (5) 参加比とサロゲート
    add("participation ratio: real vs surrogates",
        "'participation ratios of 124-128, about 24 times higher than the corrected value' "
        "(manuscript L536-540, already corrected from 'two orders of magnitude')",
        f"real noise-corrected PR = {sp_true['PR']:.5f}, real observed PR = {sp_obs['PR']:.5f}; "
        "surrogates (observed, i.e. signal + the same amount of noise): sparse 0.5 = 127.594, "
        "sparse 0.9 = 127.298, sparse 0.99 = 123.819, random = 127.656; "
        "surrogates (true component only): 127.568 / 127.034 / 121.117 / 127.668",
        "results/phase6/lowrank/lowrank_component_spectra.tsv; "
        "results/phase4/learning_curve/eps_structure_vs_simulation.tsv",
        "notebooks/22_LearningCurve.ipynb cell 75 `main()` (5 repetitions per configuration: "
        "`for rep in range(5)`), `make_eps` for the generative processes",
        "Surrogate PR range as published (123.8-127.7, rounded to '124-128') is the OBSERVED "
        f"(noise-included) PR, whereas 5.24 is the NOISE-CORRECTED real value. Ratio against the "
        f"corrected real value: {123.819 / sp_true['PR']:.2f}-{127.656 / sp_true['PR']:.2f}x. "
        "Like-for-like (corrected real vs surrogate true-component-only): "
        f"{121.117 / sp_true['PR']:.2f}-{127.668 / sp_true['PR']:.2f}x. Against the uncorrected "
        f"real 8.11: {123.819 / sp_obs['PR']:.2f}-{127.656 / sp_obs['PR']:.2f}x. "
        "Repetitions: 5 for the surrogates, 20 for the real split-half.",
        "confirmed (about 24x, not two orders of magnitude)")

    # (6) 部分空間の次元
    add("gene-additive subspace dimension",
        "'a rank-71 subspace of the 131-dimensional combination space (54.20%)'",
        f"rank_of_design_M = {ver['rank_of_design_M']} (numpy matrix_rank "
        f"{ver['rank_of_design_M_numpy']}), trace(Pi) = {ver['trace_Pi']}, "
        f"fraction = {ver['subspace_dim_fraction']:.6f}; isotropic null reference "
        f"proj_frac = {od[od.matrix == 'isotropic_null_reference'].iloc[0]['proj_frac']:.6f}",
        "results/phase6/lowrank/lowrank_verification.json; "
        "results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L84-105",
        "The isotropic null reference (0.541989, 5 draws) equals rank(M)/n_combo, as expected.",
        "confirmed")

    # (7) in-sample 曲線の正規化
    add("in-sample cumulative variance of the noise-corrected spectrum",
        "not stated in the manuscript",
        "rank 131 row = "
        f"{float(ins.loc[ins['rank'] == 131, 'insample_frac_var_noise_corrected'].iloc[0]):.6f} "
        "(< 1 because the negative eigenvalues are excluded from the numerator but the "
        "normaliser is the positive-eigenvalue sum)",
        "results/phase6/lowrank/lowrank_insample_spectrum.tsv",
        "scripts/phase6/lowrank_orthogonal_decomposition.py L220-229",
        "A reader who adds up the column will find it does not reach 1; this needs the "
        "one-sentence note on negative eigenvalues that M-6b asks for.",
        "confirmed")

    T = pd.DataFrame(R)
    T.to_csv(os.path.join(OUT, "lowrank_reported_values_check.tsv"), sep="\t", index=False)
    return T


# --------------------------------------------------------------------------------------
# T7
# --------------------------------------------------------------------------------------
def t7():
    bp = pd.read_csv(os.path.join(NC, "batch_vs_random.tsv"), sep="\t")
    op = pd.read_csv(os.path.join(NC, "construct_vs_random.tsv"), sep="\t")
    cs = pd.read_csv(os.path.join(NC, "control_sharing.tsv"), sep="\t")

    db = bp["delta_pearson_batch_minus_random_matched"].abs()
    do = op["delta_pearson_construct_minus_random_matched"].abs()
    doc_rows = bp[(bp.gene_set == "all")]
    dd = doc_rows["delta_pearson_batch_minus_random_matched"].abs()

    R = []

    def add(**kw):
        R.append(kw)

    add(item="operational definition of the batch/construct comparison",
        definition_one_sentence=(
            "Delta_r = (median over conditions x partitions of the Pearson correlation between "
            "two condition-mean estimates built from DISJOINT 10x gemgroup sets) minus (the same "
            "median when the two halves are random cell subsets of the SAME conditions and the "
            "SAME per-side cell counts); the unit is a Pearson correlation coefficient "
            "(dimensionless, -1..1), so it is a CORRELATION DIFFERENCE, not a variance ratio and "
            "not an L2 ratio."),
        value="-", source_files="results/phase4/noise_ceiling/batch_vs_random.tsv, "
                                "construct_vs_random.tsv",
        source_code=("notebooks/21_NoiseCeiling.ipynb cell 24 `paired_group_rep` / `run_batch` "
                     "(35 balanced 4-vs-4 gemgroup partitions + all 28 1-vs-1 pairs, cells "
                     "matched per condition), cell 5 `summarize_paired` "
                     "(delta_pearson_<a>_minus_<b> and ratio_rel_l2_<a>_over_<b>)"),
        note=("The same tables also carry an L2-based statistic, "
              "ratio_rel_l2_batch_over_random_matched (a RATIO, not a difference), on which the "
              "control mean expression reaches 1.97 - i.e. the two statistics disagree about "
              "whether a batch component is visible."),
        status="confirmed")

    add(item="max |Delta_r| over all slices in batch_vs_random.tsv (22 rows)",
        definition_one_sentence="-",
        value=f"{db.max():.6f} (epsilon, de20, combo, 1-vs-1); range of Delta_r "
              f"{bp['delta_pearson_batch_minus_random_matched'].min():.6f} to "
              f"{bp['delta_pearson_batch_minus_random_matched'].max():.6f}",
        source_files="results/phase4/noise_ceiling/batch_vs_random.tsv",
        source_code="-",
        note="So '<= 0.006' is NOT the bound over all slices.",
        status="does not reproduce 0.006")

    add(item="max |Delta_r| over the slices shown in docs/phase4d_noise_ceiling.md §3.2 "
             "(gene_set = all, 7 batch rows)",
        definition_one_sentence="-",
        value=f"{dd.max():.6f} (epsilon, all genes, 4-vs-4); the report's own wording is "
              "'all comparisons lie between -0.0097 and +0.0026'",
        source_files="results/phase4/noise_ceiling/batch_vs_random.tsv; "
                     "docs/phase4d_noise_ceiling.md L174-182, L194",
        source_code="-",
        note="The Phase 4D report states the bound as 0.0097, not 0.006.",
        status="does not reproduce 0.006")

    add(item="max |Delta_r| for the construct comparison (4 rows)",
        definition_one_sentence="-",
        value=f"{do.max():.6f} (main_effect, de20)",
        source_files="results/phase4/noise_ceiling/construct_vs_random.tsv",
        source_code="notebooks/21_NoiseCeiling.ipynb cell 24 `run_orientation`",
        note="<= 0.006 holds for the construct comparison alone.",
        status="consistent with 0.006 for construct only")

    add(item="candidate A for the origin of 0.006",
        definition_one_sentence="-",
        value=f"|Delta_r| = "
              f"{abs(bp.loc[(bp.quantity == 'epsilon') & (bp.gene_set == 'all') & (bp.partition_size == 1), 'delta_pearson_batch_minus_random_matched'].iloc[0]):.6f} "
              "for epsilon, all genes, 1-vs-1 gemgroups",
        source_files="results/phase4/noise_ceiling/batch_vs_random.tsv",
        source_code="-",
        note="Rounds to 0.006, but it is one slice, not a bound: the 4-vs-4 epsilon slice is "
             "0.0097 and the de20 epsilon slice is 0.0114.",
        status="candidate, unverified")

    eps_share = cs[(cs.quantity == "epsilon") & (cs.gene_set == "all")]
    add(item="candidate B for the origin of 0.006",
        definition_one_sentence="-",
        value=("the control-sharing inflation of epsilon reliability, +0.006 (0.544 -> 0.550), "
               "reported in docs/phase4d_noise_ceiling.md §3.1 L128; this is a DIFFERENT "
               "analysis (sharing the control estimate between the two halves), not batch or "
               "construct variation. Stored values: "
               + "; ".join(f"{r.setting}: {r.pearson_split:.4f} -> {r.pearson_shared:.4f} "
                           f"(+{r.pearson_inflation:.4f})"
                           for r in eps_share.itertuples(index=False))),
        source_files="results/phase4/noise_ceiling/control_sharing.tsv; "
                     "docs/phase4d_noise_ceiling.md L128, L140",
        source_code="notebooks/21_NoiseCeiling.ipynb cell 5 `control_sharing_table`",
        note="If this is the source, the manuscript sentence attributes a control-sharing "
             "number to batch and construct variation.",
        status="candidate, unverified")

    T = pd.DataFrame(R)
    T.to_csv(os.path.join(OUT, "batch_construct_variation_definition.tsv"), sep="\t", index=False)
    return T


# --------------------------------------------------------------------------------------
# T8
# --------------------------------------------------------------------------------------
def t8():
    cs = pd.read_csv(os.path.join(NC, "ceiling_summary.tsv"), sep="\t")
    sb = pd.read_csv(os.path.join(NC, "spearman_brown.tsv"), sep="\t")
    sh = pd.read_csv(os.path.join(NC, "splithalf_summary.tsv"), sep="\t")
    cvs = pd.read_csv(os.path.join(NC, "ceiling_vs_methods_summary.tsv"), sep="\t")

    corr = cvs[cvs.metric.isin(["pearson_delta", "pearson_de_delta"])
               & (cvs.scope == "common_subset")]
    R = []

    def add(**kw):
        R.append(kw)

    add(item="what Fig 5c right plots",
        estimand=("100 x value_mean / floor_or_ceiling_mean, with floor_or_ceiling = "
                  "`pearson_ceiling_delta` of the matching (combination, gene set) row of "
                  "ceiling_per_combo.tsv, averaged over the common condition subset"),
        formula="-",
        value=(f"ceiling values actually used: {sorted(round(float(x), 6) for x in set(corr.floor_or_ceiling_mean))}"),
        source_files="results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv "
                     "(scope = common_subset)",
        source_code="scripts/phase6/make_figures.py L844-855 (panel c source) and L982-1010 "
                    "(ax_c2 plots 100 * ratio_value_over_floor); "
                    "notebooks/21_NoiseCeiling.ipynb cell 42 `ceiling_vs_methods` "
                    "(`cl = float(c['pearson_ceiling_delta'])`, ratio_to_floor = value / cl)",
        note="-",
        status="confirmed")

    add(item="estimand of the correlation ceiling",
        estimand="moment-based (variance-decomposition) attenuation ceiling",
        formula=("rho_max(c, S) = sqrt( max(0, (Var_{g in S}[d_c] - mean_{g in S}[sigma^2_c,g "
                 "+ sigma^2_ctrl,g]) / Var_{g in S}[d_c]) ), where d_c = mu_c - mu_0 is the "
                 "observed control-centred condition mean over the gene set S, Var_g is the "
                 "sample variance across genes (ddof = 1), and sigma^2_c,g is the sampling "
                 "variance of the full-cell condition mean, estimated as "
                 "sigma^2_c,g = E_reps[(a_c,g - b_c,g)^2] / 4 from the two split-half means "
                 "a, b (100 repetitions)"),
        value=(f"median over 131 combinations: pearson_ceiling_delta = "
               f"{float(cs.loc[cs.gene_set == 'all', 'pearson_ceiling_delta_median'].iloc[0]):.6f} "
               f"(all genes), "
               f"{float(cs.loc[cs.gene_set == 'de20', 'pearson_ceiling_delta_median'].iloc[0]):.6f} "
               "(top-20 DE)"),
        source_files="results/phase4/noise_ceiling/ceiling_summary.tsv, ceiling_per_combo.tsv",
        source_code="notebooks/21_NoiseCeiling.ipynb cell 31 `noise_variance` "
                    "(sigma^2_full = E[(a-b)^2]/4) and `ceiling_table` "
                    "(`rel_tot = max(0, (var_obs - v_tot.mean())/var_obs)`, "
                    "`pearson_ceiling_delta = sqrt(rel_tot)`)",
        note="It is NOT a split-half correlation and NOT a Spearman-Brown corrected split-half "
             "correlation. It is the classical attenuation bound sqrt(reliability) with the "
             "reliability obtained from a variance decomposition.",
        status="confirmed")

    add(item="is the plotted ceiling Spearman-Brown corrected?",
        estimand="no",
        formula=("The Spearman-Brown route is a separate estimator stored in spearman_brown.tsv: "
                 "r_half -> reliability_full_SB = 2 r_half / (1 + r_half) -> "
                 "pearson_ceiling_full = sqrt(reliability_full_SB). It is not used by "
                 "ceiling_vs_methods / Fig 5c."),
        value="; ".join(
            f"{r.quantity}/{r.gene_set}: r_half = {r.r_half:.4f}, SB reliability = "
            f"{r.reliability_full_SB:.4f}, SB ceiling = {r.pearson_ceiling_full:.4f}"
            for r in sb[sb.quantity.isin(["total_combo", "epsilon"])].itertuples(index=False)),
        source_files="results/phase4/noise_ceiling/spearman_brown.tsv",
        source_code="notebooks/21_NoiseCeiling.ipynb (spearman_brown table); "
                    "manuscript/supplementary_methods.md S10.2",
        note=("For the quantity Fig 5c uses (control-centred combination mean, all genes), the "
              "moment-based ceiling is "
              f"{float(cs.loc[cs.gene_set == 'all', 'pearson_ceiling_delta_median'].iloc[0]):.4f} "
              "while the SB route gives "
              f"{float(sb.loc[(sb.quantity == 'total_combo') & (sb.gene_set == 'all'), 'pearson_ceiling_full'].iloc[0]):.4f} "
              "- numerically close, but different estimators. The raw split-half r for the same "
              "quantity is "
              f"{float(sh.loc[(sh.quantity == 'total_combo') & (sh.ctrl_mode == 'split') & (sh.gene_set == 'all'), 'pearson_median'].iloc[0]):.4f}, "
              "which is what Fig 5a shows."),
        status="confirmed")

    add(item="estimand of the MSE floor in Fig 5c left",
        estimand="noise floor in EXPRESSION space (no control term)",
        formula=("floor(c, S) = mean_{g in S} sigma^2_c,g, i.e. only the sampling variance of "
                 "the double-perturbation condition mean, because the papers' mse_de compares "
                 "predicted and observed absolute means. The delta-space floor "
                 "sigma^2_c + sigma^2_ctrl is stored separately as `floor_delta_space`."),
        value=(f"median mse_floor_expr = "
               f"{float(cs.loc[cs.gene_set == 'de20', 'mse_floor_expr_median'].iloc[0]):.6g} "
               "(top-20 DE)"),
        source_files="results/phase4/noise_ceiling/ceiling_summary.tsv, "
                     "ceiling_vs_methods_summary.tsv",
        source_code="notebooks/21_NoiseCeiling.ipynb cell 42 `ceiling_vs_methods` "
                    "(`fl = float(c['mse_floor_expr'])`) and cell 31 `ceiling_table`",
        note="-",
        status="confirmed")

    add(item="denominator of the '91-97% of the ceiling' statement",
        estimand="-",
        formula="-",
        value=("the correlation panel covers "
               + ";".join(sorted(set(corr.paper))) + f" ({corr.paper.nunique()} papers)"),
        source_files="results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv",
        source_code="-",
        note="Same denominator problem as M-2; recorded here for completeness.",
        status="confirmed")

    T = pd.DataFrame(R)
    T.to_csv(os.path.join(OUT, "noise_ceiling_estimand.tsv"), sep="\t", index=False)
    return T


def main():
    pd.set_option("display.width", 200)
    for name, fn in (("T6 lowrank", t6), ("T7 batch/construct", t7), ("T8 noise ceiling", t8)):
        print(f"\n=== {name} ===")
        T = fn()
        cols = [c for c in T.columns if c in ("item", "measured_value", "value", "status")]
        print(T[cols].to_string(index=False)[:4000])


if __name__ == "__main__":
    main()
