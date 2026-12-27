"""Phase 6 §3.3 の図（PNG と SVG）。図中の文字列はすべて ASCII（CJK フォントが無いため）。"""
from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = "/home/ubuntu/rba-experiments/results/phase6/nonadditive"
FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)
CB = {"naive": "#4C72B0", "cluster": "#C44E52", "ref": "#8C8C8C", "pos": "#55A868"}


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def short(v):
    return (v.replace("15 scgenept_", "scGenePT ").replace("_gpt_concat", "")
            .replace("GEARS (retrained in 04 env)", "GEARS (04 env)")
            .replace("15 scgpt", "scGPT (15 ckpt)").replace("_gpt", ""))


# ---------- fig01: 単位の分離 ----------
t3 = pd.read_csv(f"{OUT}/t3_unit_hierarchy.tsv", sep="\t")
EN = {"手法・モデル変種 (variant)": "method/model variants", "背後のアルゴリズム (algorithm)": "distinct algorithms",
      "独立した論文 (paper)": "independent papers", "独立したデータセット (experiment)": "independent datasets",
      "前処理版": "preprocessing versions", "ユニークな摂動組合せ (condition)": "unique perturbation combos",
      "組合せに現れる遺伝子": "genes in those combos", "手法×条件の行数 (rows)": "method x condition rows",
      "実行 (run = 分割 × 学習 seed / ckpt)": "runs (split x seed/ckpt)", "分割 (split_id)": "data splits"}
lab = [EN.get(u, u) for u in t3.unit]
fig, ax = plt.subplots(figsize=(7.2, 4.0))
y = np.arange(len(lab))[::-1]
ax.barh(y, t3["count"], color=CB["naive"], alpha=.85)
for yi, c in zip(y, t3["count"]):
    ax.text(c * 1.08, yi, str(int(c)), va="center", fontsize=9)
ax.set_yticks(y)
ax.set_yticklabels(lab, fontsize=9)
ax.set_xscale("log")
ax.set_xlim(0.8, t3["count"].max() * 3)
ax.set_xlabel("count (log scale)")
ax.set_title("Units behind the Phase 4C finding '14/14 methods have eps R2 CI < 0'\n"
             "these are DIFFERENT denominators - do not combine into one ratio", fontsize=10)
ax.grid(axis="x", alpha=.3)
save(fig, "p6c3_fig01_unit_breakdown")

# ---------- fig02: 素朴な CI と組合せクラスタ CI ----------
t1 = pd.read_csv(f"{OUT}/t1_variant_units_and_cluster_ci.tsv", sep="\t").sort_values("eps_r2_mean")
fig, ax = plt.subplots(figsize=(7.6, 4.6))
y = np.arange(len(t1))
for off, key, col, nm in ((+0.18, "naive", CB["naive"], "row bootstrap (Phase 4C)"),
                          (-0.18, "cluster", CB["cluster"], "condition-cluster bootstrap")):
    lo, hi = t1[f"eps_r2_lo_{key}"], t1[f"eps_r2_hi_{key}"]
    ax.hlines(y + off, lo, hi, color=col, lw=2.4, label=nm)
    ax.plot(t1.eps_r2_mean, y + off, "o", ms=3.5, color=col)
ax.axvline(0, color="k", lw=1)
ax.set_yticks(y)
ax.set_yticklabels([f"{short(v)}  [{p}]  n={n}/{u}c"
                    for v, p, n, u in zip(t1.variant, t1.paper, t1.n_rows, t1.n_unique_conditions)],
                   fontsize=8)
ax.set_xlabel("eps R2 vs Additive-Single (reference (a) = observed single effects)")
ax.set_title("95% CI of eps R2 per method variant: rows vs condition clusters\n"
             "n = method x condition rows / unique combinations", fontsize=10)
ax.legend(fontsize=8, loc="center left")
ax.grid(axis="x", alpha=.3)
save(fig, "p6c3_fig02_naive_vs_cluster_ci")

# ---------- fig03: 組合せ単位 ----------
t4 = pd.read_csv(f"{OUT}/t4_per_condition_summary.tsv", sep="\t")
fig, ax = plt.subplots(1, 3, figsize=(14.4, 3.8), gridspec_kw={"wspace": 0.38})
ax[0].hist(t4.eps_r2_mean_over_variants, bins=35, color=CB["naive"], alpha=.85)
ax[0].axvline(0, color="k", lw=1)
ax[0].set_xlabel("mean eps R2 over the variants evaluating it")
ax[0].set_ylabel("number of combinations")
ax[0].set_title(f"combination unit (n={len(t4)} unique combos)", fontsize=10)
sc = ax[1].scatter(t4.n_variants, t4.frac_variants_eps_r2_gt0, s=16, c=t4.eps_obs_l2,
                   cmap="viridis", alpha=.85)
plt.colorbar(sc, ax=ax[1], label="observed |eps|_2")
ax[1].set_xlabel("number of method variants evaluating this combination")
ax[1].set_ylabel("fraction of variants with eps R2 > 0")
ax[1].set_title("same combination is re-used across variants/splits", fontsize=10)
t7 = pd.read_csv(f"{OUT}/t7_drop_influential_conditions.tsv", sep="\t")
for v, g in t7.groupby("variant"):
    g = g.sort_values("n_dropped")
    ax[2].plot(g.n_dropped, g.hi, "-o", ms=3, lw=1, alpha=.8)
ax[2].axhline(0, color="k", lw=1)
ax[2].set_xlabel("number of most influential combinations dropped")
ax[2].set_ylabel("upper bound of 95% CI (cluster bootstrap)")
ax[2].set_title("all 14 variants stay below 0", fontsize=10)
for a in ax:
    a.grid(alpha=.3)
save(fig, "p6c3_fig03_condition_unit")

# ---------- fig04: 遺伝子単位 ----------
g2 = pd.read_csv(f"{OUT}/g2_gene_level_pooled.tsv.gz", sep="\t")
g4 = pd.read_csv(f"{OUT}/g4_gene_strata.tsv", sep="\t")
fig, ax = plt.subplots(1, 3, figsize=(14.0, 3.8), gridspec_kw={"wspace": 0.42})
v = np.sort(g2.gene_r2_pooled.to_numpy())
ax[0].plot(v, np.arange(1, len(v) + 1) / len(v), color=CB["naive"])
ax[0].set_xscale("symlog", linthresh=1)
ax[0].axvline(0, color="k", lw=1)
ax[0].set_xlabel("per-gene pooled eps R2 (symlog)")
ax[0].set_ylabel("empirical CDF over genes")
npos = int((g2.gene_r2_pooled > 0).sum())
ax[0].set_title(f"gene unit: {npos}/{len(g2)} genes have R2 > 0\n"
                f"(they carry {g2.loc[g2.gene_r2_pooled > 0, 'sst_share'].sum() * 100:.1f}% of sum of eps^2)",
                fontsize=10)
o = np.argsort(-g2.sst_share.to_numpy())
ax[1].plot(np.arange(1, len(o) + 1), np.cumsum(g2.sst_share.to_numpy()[o]), color=CB["cluster"])
ax[1].set_xscale("log")
ax[1].set_xlabel("genes ranked by contribution to sum of eps^2")
ax[1].set_ylabel("cumulative share")
ax[1].set_title("eps is concentrated in few genes", fontsize=10)
EN4 = {"全遺伝子": "all genes", "対照発現 下位1/3": "ctrl expr low 1/3", "対照発現 中位1/3": "ctrl expr mid 1/3",
       "対照発現 上位1/3": "ctrl expr high 1/3", "条件間分散 下位1/3": "variance low 1/3",
       "条件間分散 中位1/3": "variance mid 1/3", "条件間分散 上位1/3": "variance high 1/3",
       "いずれかの条件の top20DE に入る": "in some top20 DE list",
       "どの条件の top20DE にも入らない": "in no top20 DE list"}
sel = g4[g4.stratum.isin(EN4) | g4.stratum.str.contains("のみ")].copy()
sel["lab"] = [EN4.get(s, s.replace("|ε| 寄与 上位 ", "top-").replace(" 遺伝子のみ", " eps genes only"))
              for s in sel.stratum]
yy = np.arange(len(sel))[::-1]
ax[2].hlines(yy, sel.lo, sel.hi, color=CB["cluster"], lw=2.4)
ax[2].plot(sel.pooled_r2, yy, "o", ms=4, color=CB["cluster"])
ax[2].axvline(0, color="k", lw=1)
ax[2].set_yticks(yy)
ax[2].set_yticklabels(sel.lab, fontsize=8)
ax[2].set_xscale("symlog", linthresh=1)
ax[2].set_xlabel("pooled eps R2 (gene bootstrap 95% CI, symlog)")
ax[2].set_title("gene strata", fontsize=10)
for a in ax:
    a.grid(alpha=.3)
save(fig, "p6c3_fig04_gene_unit")

# ---------- fig05: (a) と (b) の基準の違い ----------
o4 = pd.read_csv(f"{OUT}/o4_sclambda_a_vs_b.tsv", sep="\t")
o4 = o4[(o4.method == "scLAMBDA (generate)") & (o4.n_unique_conditions > 5)]
o3 = pd.read_csv(f"{OUT}/o3_ownsingle_phase4c_recomputed_ci.tsv", sep="\t")
o3 = o3[~o3.method.isin(["Additive-Regression"])]
fig, ax = plt.subplots(1, 2, figsize=(13.6, 4.2), gridspec_kw={"wspace": 0.52})
groups = (o4[["condition_role", "n_singles_in_train", "n_unique_conditions"]]
          .drop_duplicates().sort_values(["condition_role", "n_singles_in_train"]).reset_index(drop=True))
gy = {(r.condition_role, r.n_singles_in_train): len(groups) - 1 - i for i, r in groups.iterrows()}
for ref, col, dy, nm in (("(a) 実測単独基準", CB["naive"], +0.17, "(a) observed singles"),
                         ("(b) モデル自身の単独基準", CB["cluster"], -0.17, "(b) model's own singles")):
    s = o4[o4.reference == ref]
    yy = np.array([gy[(r.condition_role, r.n_singles_in_train)] for r in s.itertuples()], float)
    ax[0].hlines(yy + dy, s.lo_cluster, s.hi_cluster, color=col, lw=2.4, label=nm)
    ax[0].plot(s.eps_r2_mean, yy + dy, "o", ms=4, color=col)
ax[0].set_yticks([gy[(r.condition_role, r.n_singles_in_train)] for _, r in groups.iterrows()])
ax[0].set_yticklabels([f"{r.condition_role}, singles in train={r.n_singles_in_train}"
                       f"\n(n={r.n_unique_conditions} combos)" for _, r in groups.iterrows()], fontsize=8)
ax[0].axvline(0, color="k", lw=1)
ax[0].legend(fontsize=8)
ax[0].set_xlabel("eps R2 (condition-cluster bootstrap 95% CI)")
ax[0].set_title("12 scLAMBDA: the two references give very different answers\n"
                "(the only audited method with predictions for every condition)", fontsize=10)
y2 = np.arange(len(o3))[::-1]
ax[1].hlines(y2, o3.lo_cluster, o3.hi_cluster, color=CB["cluster"], lw=2.4)
ax[1].plot(o3.eps_r2_own_mean, y2, "o", ms=4, color=CB["cluster"])
ax[1].axvline(0, color="k", lw=1)
ax[1].set_yticks(y2)
ax[1].set_yticklabels([f"{short(m)} (n={n}c)" for m, n in zip(o3.method, o3.n_unique_conditions)], fontsize=8)
ax[1].set_xlabel("eps R2 with reference (b), cluster bootstrap 95% CI")
ax[1].set_title("reference (b) on combo_seen0 only (Phase 4C data, re-aggregated)", fontsize=10)
for a in ax:
    a.grid(axis="x", alpha=.3)
save(fig, "p6c3_fig05_reference_a_vs_b")

print("figures written to", FIG)
print(sorted(os.listdir(FIG)))
