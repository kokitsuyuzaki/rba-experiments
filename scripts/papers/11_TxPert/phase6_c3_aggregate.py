"""Phase 6 C3 (11 TxPert) — aggregate the Additive-Baseline definition ablation.

Inputs
  /data/rba/runs/11_TxPert/phase6_c3/norman_gem_s{1..5}/per_condition_variants.tsv   (this phase)
  results/11_TxPert/per_condition_all.tsv (variant=gem)                              (Phase 2/3, read-only)
Outputs (results/phase6/11_TxPert/)
  per_condition_c3.tsv          merged per-condition table
  subgroup_summary.tsv          variant x subgroup condition means, per split and pooled
  substituted_conditions.tsv    every condition where a single was substituted, with its leverage
  paired_differences.tsv        V1-V2, V1-V3 with split t-intervals and within-split bootstrap
  txpert_bound.tsv              J4 necessary-condition / logical-bound analysis (no claim)
  consistency_check.tsv         V1 vs the Phase 2/3 'General' column
CPU only.
"""
import os, sys, json

os.environ.setdefault("OMP_NUM_THREADS", "4")
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path("/home/ubuntu/rba-experiments")
RUNS = Path("/data/rba/runs/11_TxPert/phase6_c3")
OUT = ROOT / "results/phase6/11_TxPert"
OUT.mkdir(parents=True, exist_ok=True)
SEEDS = [1, 2, 3, 4, 5]
RNG = np.random.default_rng(20261227)
NBOOT = 10000

# ---- load ------------------------------------------------------------------------------------
parts = []
for s in SEEDS:
    f = RUNS / f"norman_gem_s{s}/per_condition_variants.tsv"
    d = pd.read_csv(f, sep="\t")
    d["seed"] = s
    parts.append(d)
new = pd.concat(parts, ignore_index=True)

old = pd.read_csv(ROOT / "results/11_TxPert/per_condition_all.tsv", sep="\t")
old = old[old.variant == "gem"].copy()
keep = ["condition", "seed", "subgroup_gears", "n_cells", "general_mode", "General",
        "AS_applicable_train", "AR_estimable_train", "AS_train", "AR_train",
        "AS_trainval", "AR_trainval", "ExpRepro_mean"]
m = new.merge(old[keep], on=["condition", "seed"], suffixes=("", "_p23"), how="outer", indicator=True)
assert (m._merge == "both").all(), m[m._merge != "both"][["condition", "seed", "_merge"]]
m = m.drop(columns=["_merge"])

# ---- consistency: V1 (this phase) vs General (Phase 2/3) ----------------------------------------
m["V1_minus_General_p23"] = m.V1_global - m.General
chk = m.groupby("seed").agg(n=("condition", "size"),
                            max_abs_diff=("V1_minus_General_p23", lambda x: float(np.abs(x).max())),
                            mode_mismatch=("general_mode", lambda x: 0)).reset_index()
mm = (m.general_mode != m.general_mode_p23).groupby(m.seed).sum()
chk["mode_mismatch"] = chk.seed.map(mm).values
chk.to_csv(OUT / "consistency_check.tsv", sep="\t", index=False)
m.to_csv(OUT / "per_condition_c3.tsv", sep="\t", index=False)

m["has_sub"] = m.n_substituted_singles > 0
SUBGROUPS = ["combo_seen2", "combo_seen1", "combo_seen0", "unseen_single"]


def mean_or_nan(x):
    x = pd.Series(x).dropna()
    return float(x.mean()) if len(x) else np.nan


# ---- subgroup summary ----------------------------------------------------------------------
rows = []
for sg in SUBGROUPS + ["all_test", "all_doubles"]:
    for s in SEEDS:
        d = m[m.seed == s]
        if sg == "all_test":
            d = d
        elif sg == "all_doubles":
            d = d[d.n_genes == 2]
        else:
            d = d[d.subgroup_gears == sg]
        if len(d) == 0:
            continue
        loc = d[~d.has_sub]
        sub = d[d.has_sub]
        rows.append({
            "subgroup": sg, "seed": s,
            "n_all": len(d), "n_no_substitution": len(loc), "n_with_substitution": len(sub),
            "V1_all": mean_or_nan(d.V1_global),
            "V2_no_sub_only": mean_or_nan(loc.V1_global),
            "V3_all": mean_or_nan(d.V3_zero),
            "V1_sub_only": mean_or_nan(sub.V1_global),
            "V3_sub_only": mean_or_nan(sub.V3_zero),
            # partial substitution: at least one local single AND at least one substituted single.
            # Only here does V3 still contain a real additive component, so only here does V1-V3
            # measure the substitution itself rather than reproducing V1 (see report section 4.4).
            "n_partial_substitution": int(((d.n_local_singles > 0) & d.has_sub).sum()),
            "V1_partial_sub": mean_or_nan(d[(d.n_local_singles > 0) & d.has_sub].V1_global),
            "V3_partial_sub": mean_or_nan(d[(d.n_local_singles > 0) & d.has_sub].V3_zero),
            "n_full_substitution": int((d.n_local_singles == 0).sum()),
            "V1_full_sub": mean_or_nan(d[d.n_local_singles == 0].V1_global),
            "V3_full_sub_DEGENERATE": mean_or_nan(d[d.n_local_singles == 0].V3_zero),
            "AS_train_no_sub": mean_or_nan(loc.AS_train),
            "AR_train_no_sub": mean_or_nan(loc.AR_train),
            "n_AS_trainval_defined": int(d.AS_trainval.notna().sum()),
            "AS_trainval_all": mean_or_nan(d.AS_trainval),
            "AR_trainval_all": mean_or_nan(d.AR_trainval),
            "ExpRepro_all": mean_or_nan(d.ExpRepro_mean),
            "ExpRepro_no_sub": mean_or_nan(loc.ExpRepro_mean),
        })
sg_tab = pd.DataFrame(rows)
num = [c for c in sg_tab.columns if c not in ("subgroup", "seed")]
pooled = sg_tab.groupby("subgroup")[num].agg(["mean", "std"])
pooled.columns = [f"{a}_{b}" for a, b in pooled.columns]
pooled = pooled.reset_index()
pooled.insert(1, "seed", "mean_sd_over_5_splits")
sg_out = pd.concat([sg_tab, pooled], ignore_index=True)
sg_out.to_csv(OUT / "subgroup_summary.tsv", sep="\t", index=False)

# ---- substituted conditions + leverage -----------------------------------------------------
lev = []
for s in SEEDS:
    for sg in SUBGROUPS:
        d = m[(m.seed == s) & (m.subgroup_gears == sg)]
        if len(d) == 0:
            continue
        full = d.V1_global.mean()
        for _, r in d[d.has_sub].iterrows():
            drop = d[d.condition != r.condition].V1_global.mean()
            lev.append({
                "seed": s, "subgroup": sg, "condition": r.condition, "n_cells": int(r.n_cells),
                "n_substituted_singles": int(r.n_substituted_singles),
                "substituted_genes": r.substituted_genes,
                "substituted_in_val_as_single": r.substituted_in_val_as_single,
                "substituted_absent_everywhere": r.substituted_absent_everywhere,
                "V1_global": r.V1_global, "V3_zero": r.V3_zero,
                "ExpRepro_mean": r.ExpRepro_mean,
                "AS_trainval": r.AS_trainval, "AR_trainval": r.AR_trainval,
                "subgroup_mean_V1_all": full, "subgroup_mean_V1_without_this": drop,
                "leverage_on_subgroup_mean": full - drop,
            })
lev_tab = pd.DataFrame(lev)
lev_tab.to_csv(OUT / "substituted_conditions.tsv", sep="\t", index=False)


# ---- paired differences --------------------------------------------------------------------
def boot_ci(vals, n=NBOOT):
    vals = np.asarray(vals, dtype=float)
    vals = vals[~np.isnan(vals)]
    if len(vals) < 2:
        return (np.nan, np.nan)
    idx = RNG.integers(0, len(vals), size=(n, len(vals)))
    bs = vals[idx].mean(1)
    return (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))


def t_ci(vals):
    vals = np.asarray([v for v in vals if not np.isnan(v)], dtype=float)
    if len(vals) < 2:
        return (np.nan, np.nan)
    from scipy import stats
    se = vals.std(ddof=1) / np.sqrt(len(vals))
    h = stats.t.ppf(0.975, len(vals) - 1) * se
    return (float(vals.mean() - h), float(vals.mean() + h))


pd_rows = []
comparisons = [
    # name, subset selector, column a, column b  (a - b, paired by condition)
    ("V1_all_minus_V2_nosub", "unpaired_means", "V1_global", "V1_global"),
    ("V1_minus_V3__substituted_conditions_only", "sub", "V1_global", "V3_zero"),
    ("V1_minus_V3__partially_substituted_only", "partial", "V1_global", "V3_zero"),
    ("V1_minus_V3__all_conditions", "all", "V1_global", "V3_zero"),
    ("AS_trainval_minus_V1__all_conditions", "all", "AS_trainval", "V1_global"),
    ("AR_trainval_minus_V1__all_conditions", "all", "AR_trainval", "V1_global"),
    ("AS_train_minus_V1__no_substitution", "nosub", "AS_train", "V1_global"),
    ("AR_train_minus_V1__no_substitution", "nosub", "AR_train", "V1_global"),
]
for sg in SUBGROUPS + ["all_test", "all_doubles"]:
    for name, which, ca, cb in comparisons:
        per_split, lo_hi = [], []
        for s in SEEDS:
            d = m[m.seed == s]
            d = d if sg == "all_test" else (d[d.n_genes == 2] if sg == "all_doubles" else d[d.subgroup_gears == sg])
            if len(d) == 0:
                per_split.append(np.nan); lo_hi.append((np.nan, np.nan)); continue
            if which == "unpaired_means":
                v = d.V1_global.mean() - d[~d.has_sub].V1_global.mean() if (~d.has_sub).any() else np.nan
                per_split.append(float(v)); lo_hi.append((np.nan, np.nan)); continue
            if which == "sub":
                dd = d[d.has_sub]
            elif which == "nosub":
                dd = d[~d.has_sub]
            elif which == "partial":
                dd = d[(d.n_local_singles > 0) & d.has_sub]
            else:
                dd = d
            diff = (dd[ca] - dd[cb]).dropna()
            per_split.append(float(diff.mean()) if len(diff) else np.nan)
            lo_hi.append(boot_ci(diff.values) if len(diff) else (np.nan, np.nan))
        tl, th = t_ci(per_split)
        pd_rows.append({"subgroup": sg, "comparison": name,
                        "mean_over_splits": float(np.nanmean(per_split)) if np.any(~np.isnan(per_split)) else np.nan,
                        "t_ci_lo": tl, "t_ci_hi": th,
                        **{f"s{s}": per_split[i] for i, s in enumerate(SEEDS)},
                        **{f"s{s}_boot_lo": lo_hi[i][0] for i, s in enumerate(SEEDS)},
                        **{f"s{s}_boot_hi": lo_hi[i][1] for i, s in enumerate(SEEDS)}})
pd.DataFrame(pd_rows).to_csv(OUT / "paired_differences.tsv", sep="\t", index=False)

# ---- J4: logical bound / necessary condition for the reported TxPert value ------------------
d1 = m[(m.seed == 1) & (m.subgroup_gears == "combo_seen2")]
n_all = len(d1)
n_loc = int((~d1.has_sub).sum())
n_sub = n_all - n_loc
bnd = []
for fig, r in [("Fig11_Both", 0.843), ("Fig3B_both_singles_seen", 0.829)]:
    tot = r * n_all
    lo = (tot - 1.0 * n_sub) / n_loc
    hi = min(1.0, (tot + 1.0 * n_sub) / n_loc)
    row = {"figure": fig, "reported_TxPert_all_conditions": r, "n_all": n_all,
           "n_no_substitution": n_loc, "n_with_substitution": n_sub,
           "logical_lower_bound_on_no_sub_mean": lo, "logical_upper_bound_on_no_sub_mean": hi}
    for label, X in [("General_V2", float(d1[~d1.has_sub].V1_global.mean())),
                     ("AS_train", float(d1[~d1.has_sub].AS_train.mean())),
                     ("AR_train", float(d1[~d1.has_sub].AR_train.mean()))]:
        row[f"required_mean_on_substituted_to_reach_{label}"] = (tot - n_loc * X) / n_sub
        row[f"value_{label}"] = X
    # Scenarios: ASSUMED values for TxPert on the 4 substituted conditions. These are assumptions,
    # not measurements -- TxPert's per-condition values are not published. Reported so that the
    # possibility "TxPert would still be ahead on the substitution-free subset" is not hidden.
    for label, assumed in [("as_the_official_baseline", float(d1[d1.has_sub].V1_global.mean())),
                           ("as_exp_reproducibility", float(d1[d1.has_sub].ExpRepro_mean.mean())),
                           ("at_0.00", 0.0), ("at_0.50", 0.5), ("at_0.90", 0.9)]:
        row[f"assumed_substituted_mean__{label}"] = assumed
        row[f"implied_TxPert_no_sub_mean__{label}"] = (tot - n_sub * assumed) / n_loc
    bnd.append(row)
pd.DataFrame(bnd).to_csv(OUT / "txpert_bound.tsv", sep="\t", index=False)

print(json.dumps({"n_rows_merged": len(m), "consistency_max_abs_diff":
                  float(np.abs(m.V1_minus_General_p23).max()),
                  "mode_mismatch_total": int((m.general_mode != m.general_mode_p23).sum()),
                  "outputs": sorted(p.name for p in OUT.glob("*.tsv"))}, indent=1))
