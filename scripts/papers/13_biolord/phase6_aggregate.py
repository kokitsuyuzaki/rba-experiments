"""Phase 6 C1: aggregate the 13 biolord ablation runs under the ORIGINAL evaluation conditions.

Reuses scripts/papers/13_biolord/analysis.py (Phase 2/3 helpers) unchanged: the metric is the original
top-20 DE MSE per condition -> subgroup mean -> divided by the GEARS no-perturbation subgroup MSE.
Writes small TSVs to results/phase6/13_biolord/. Does not touch results/13_biolord/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "scripts/papers/13_biolord"))
import analysis as A  # noqa: E402

RUN = Path("/data/rba/runs/13_biolord")
ABL = RUN / "phase6_ablation"
OUT = REPO / "results/phase6/13_biolord"
OUT.mkdir(parents=True, exist_ok=True)
NOPERT_PKL = "/data/rba/cache/13_biolord/src/biolord_reproducibility/data/perturbations/norman/no_perturb_subgroup_analysis.pkl"

# label -> run dir.  ABL0 = the Phase 2 reproduction runs (paired control, same model seed).
RUNS = {
    "ABL0 original[seed42]": RUN / "biolord/cpu_lr0.1_seed42",
    "ABL0 original[seed0]": RUN / "biolord/cpu_lr0.1_seed0",
    "ABL0 original[seed1]": RUN / "biolord/cpu_lr0.1_seed1",
    "CTRL none[seed42]": ABL / "none_seed42",
    "ABL1 GO-zero[seed42]": ABL / "go_zero_seed42",
    "ABL1 GO-zero[seed0]": ABL / "go_zero_seed0",
    "ABL1 GO-zero[seed1]": ABL / "go_zero_seed1",
    "ABL2 GO-shuffle[perm1]": ABL / "go_shuffle_perm1",
    "ABL2 GO-shuffle[perm2]": ABL / "go_shuffle_perm2",
    "ABL2 GO-shuffle[perm3]": ABL / "go_shuffle_perm3",
    "ABL3 lin-decoder[seed42]": ABL / "lin_dec_seed42",
    "ABL3 lin-decoder[seed0]": ABL / "lin_dec_seed0",
    "ABL3 lin-decoder[seed1]": ABL / "lin_dec_seed1",
    "ABL3b lin-all[seed42]": ABL / "lin_all_seed42",
}
# ablation -> paired control (same model seed)
PAIRS = [
    ("ABL1 GO-zero[seed42]", "ABL0 original[seed42]"), ("ABL1 GO-zero[seed0]", "ABL0 original[seed0]"),
    ("ABL1 GO-zero[seed1]", "ABL0 original[seed1]"),
    ("ABL2 GO-shuffle[perm1]", "ABL0 original[seed42]"), ("ABL2 GO-shuffle[perm2]", "ABL0 original[seed42]"),
    ("ABL2 GO-shuffle[perm3]", "ABL0 original[seed42]"),
    ("ABL3 lin-decoder[seed42]", "ABL0 original[seed42]"), ("ABL3 lin-decoder[seed0]", "ABL0 original[seed0]"),
    ("ABL3 lin-decoder[seed1]", "ABL0 original[seed1]"),
    ("ABL3b lin-all[seed42]", "ABL0 original[seed42]"),
    ("CTRL none[seed42]", "ABL0 original[seed42]"),
]
SG = A.SUBGROUPS


def check_control():
    """The control run must reproduce the Phase 2 run bit-for-bit (same code path, ablation = none)."""
    rows = []
    for s in range(1, 6):
        for g in SG:
            a = A.safe_load(RUNS["CTRL none[seed42]"] / f"pred_split{s}_{g}.pkl")
            b = A.safe_load(RUNS["ABL0 original[seed42]"] / f"pred_split{s}_{g}.pkl")
            assert set(a) == set(b)
            md = max(float(np.abs(a[k][1] - b[k][1]).max()) for k in a)
            rows.append({"split": s, "subgroup": g, "n_cond": len(a), "max_abs_pred_diff": md})
    df = pd.DataFrame(rows)
    c1 = pd.read_csv(RUNS["CTRL none[seed42]"] / "biolord_normalized_mse_de_seeds.csv", index_col=0)
    c2 = pd.read_csv(RUNS["ABL0 original[seed42]"] / "biolord_normalized_mse_de_seeds.csv", index_col=0)
    return df, float((c1 - c2).abs().max().max())


def prediction_path(adata, seeds=range(1, 6)):
    """Per (split, ood 2-gene condition): how many of the two single terms biolord takes from OBSERVED
    train means vs from the decoder (base_experiment_norman.py L236-251)."""
    rows = []
    for s in seeds:
        sets, sub = A.split_sets(adata, s)
        tr = set(sets["train"])
        for g in ["combo_seen0", "combo_seen1", "combo_seen2"]:
            for c in sub[g]:
                parts = c.split("+")
                n_obs = sum((f"{p}+ctrl" in tr) or (f"ctrl+{p}" in tr) for p in parts)
                rows.append({"seed": s, "condition": c, "subgroup": g, "n_observed_terms": n_obs,
                             "obs_obs": n_obs == 2, "has_decoder_term": n_obs < 2})
        for c in sub["unseen_single"]:
            rows.append({"seed": s, "condition": c, "subgroup": "unseen_single", "n_observed_terms": 0,
                         "obs_obs": False, "has_decoder_term": True})
    return pd.DataFrame(rows)


def main():
    missing = [k for k, v in RUNS.items() if not (v / "biolord_normalized_mse_de_seeds.csv").exists()]
    if missing:
        raise SystemExit(f"missing runs: {missing}")
    manifests = {k: json.load(open(v / "ablation_manifest.json")) for k, v in RUNS.items()
                 if (v / "ablation_manifest.json").exists()}
    json.dump(manifests, open(OUT / "ablation_manifests.json", "w"), indent=1)

    ctrl_df, ctrl_csv_max = check_control()
    ctrl_df.to_csv(OUT / "control_run_identity.tsv", sep="\t", index=False)
    print("CONTROL max|pred diff| =", ctrl_df.max_abs_pred_diff.max(), " max|nMSE csv diff| =", ctrl_csv_max)

    adata, cond, name_map = A.load_data()
    nopert = A.safe_load(NOPERT_PKL)
    PATH = prediction_path(adata)
    PATH.to_csv(OUT / "prediction_path.tsv", sep="\t", index=False)
    print("seen2 obs+obs count (expect 64):", int(PATH[(PATH.subgroup == "combo_seen2")].obs_obs.sum()))

    PC, FITINFO, APPL = A.per_condition_table(adata, cond, name_map, RUNS, RUN / "gears")
    PC = PC.merge(PATH[["seed", "condition", "n_observed_terms", "obs_obs", "has_decoder_term"]],
                  on=["seed", "condition"], how="left")
    tcols = [c for c in PC.columns if c.endswith("__truth_maxdiff")]
    print("max |truth(biolord) - truth(RBA)|:", PC[tcols].max().max())
    PC = PC.drop(columns=tcols)
    PC.to_csv(OUT / "per_condition_mse_de.tsv", sep="\t", index=False)

    LABELS = list(RUNS)
    ADD = ["Additive-Single[train]", "Additive-Regression[train]",
           "Additive-Single[train+val]", "Additive-Regression[train+val]"]
    METHODS = LABELS + ["GEARS", "NoPerturb(rerun)"] + ADD

    # (1) full subgroups, original normaliser  (2) prediction-path subsets  (3) Additive-applicable subsets
    frames = [A.normalized(PC, METHODS, nopert, normaliser="original").assign(set="all [original normaliser]")]
    for name, col, norm in [("obs+obs only", "obs_obs", "rerun"),
                            (">=1 decoder term", "has_decoder_term", "rerun"),
                            ("Additive-Single applicable [train]", "AS_applicable[train]", "rerun"),
                            ("Additive-Regression applicable [train]", "AR_applicable[train]", "rerun"),
                            ("Additive-Single applicable [train+val]", "AS_applicable[train+val]", "rerun"),
                            ("Additive-Regression applicable [train+val]", "AR_applicable[train+val]", "rerun")]:
        frames.append(A.normalized(PC, METHODS, nopert, subset_col=col, normaliser=norm).assign(set=name))
    NM = pd.concat(frames, ignore_index=True)
    NM.to_csv(OUT / "normalized_mse.tsv", sep="\t", index=False)
    summ = (NM.groupby(["set", "subgroup", "method"])
              .agg(nmse_mean=("nmse", "mean"), nmse_sd=("nmse", "std"),
                   n_splits=("nmse", lambda x: int(x.notna().sum())),
                   n_conditions_total=("n", "sum"), n_set_total=("n_set", "sum")).reset_index())
    summ.to_csv(OUT / "normalized_mse_summary.tsv", sep="\t", index=False)

    # paired per-split deltas, ablation vs its control  (M = -nMSE; delta<0 means the ablation is worse)
    rows = []
    for setname, d in NM.groupby("set"):
        piv = d.pivot_table(index=["subgroup", "seed"], columns="method", values="nmse")
        for a, b in PAIRS:
            if a not in piv.columns or b not in piv.columns:
                continue
            for g, dd in piv.groupby("subgroup"):
                x, y = dd[a].to_numpy(float), dd[b].to_numpy(float)
                ok = np.isfinite(x) & np.isfinite(y)
                if ok.sum() < 2:
                    continue
                delta = -(x[ok] - y[ok])  # M(abl) - M(orig)
                lo, hi, n = A.t_interval(delta)
                rel = (x[ok].mean() - y[ok].mean()) / y[ok].mean() if y[ok].mean() != 0 else np.nan
                ci_excl = bool(np.isfinite(lo) and np.isfinite(hi) and (lo > 0 or hi < 0))
                big = bool(abs(rel) >= 0.10)
                if delta.mean() < 0 and ci_excl and big:
                    verdict = "element contributes"
                elif delta.mean() < 0 and (ci_excl or big):
                    verdict = "weak evidence of contribution"
                elif delta.mean() > 0 and ci_excl:
                    verdict = "ablation improves"
                else:
                    verdict = "no clear difference"
                rows.append({"set": setname, "subgroup": g, "ablation": a, "control": b, "n_splits": n,
                             "nmse_ablation": x[ok].mean(), "nmse_control": y[ok].mean(),
                             "relative_change": rel, "delta_M": delta.mean(), "ci_low": lo, "ci_high": hi,
                             "ci_excludes_zero": ci_excl, "rel_ge_10pct": big, "verdict": verdict})
    DELTA = pd.DataFrame(rows)
    DELTA.to_csv(OUT / "ablation_delta_by_split.tsv", sep="\t", index=False)

    # condition-level paired differences of the unnormalised top-20 DE MSE
    crows = []
    for a, b in PAIRS:
        for g, d in PC.groupby("subgroup"):
            for subset_name, mask in [("all", np.ones(len(d), bool)),
                                      ("obs+obs", d.obs_obs.fillna(False).to_numpy(bool)),
                                      (">=1 decoder", d.has_decoder_term.fillna(False).to_numpy(bool))]:
                dd = d[mask]
                if len(dd) == 0:
                    continue
                diff = (dd[a] - dd[b]).to_numpy(float)
                diff = diff[np.isfinite(diff)]
                if len(diff) < 2:
                    continue
                lo, hi, n = A.t_interval(diff)
                crows.append({"subgroup": g, "subset": subset_name, "ablation": a, "control": b,
                              "n_conditions": n, "mean_mse_de_diff": diff.mean(), "ci_low": lo, "ci_high": hi,
                              "n_worse": int((diff > 0).sum()), "n_better": int((diff < 0).sum()),
                              "n_identical": int((diff == 0).sum()), "max_abs_diff": float(np.abs(diff).max())})
    pd.DataFrame(crows).to_csv(OUT / "ablation_delta_by_condition.tsv", sep="\t", index=False)

    FITINFO.astype(str).to_csv(OUT / "additive_fit.tsv", sep="\t", index=False)
    print("written to", OUT)
    return PC, NM, summ, DELTA


if __name__ == "__main__":
    main()
