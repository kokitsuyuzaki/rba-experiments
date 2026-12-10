"""Known-input check of the original evaluation function (cell-gears 0.0.2 gears.inference.deeper_analysis, identical to the
copy bundled in SC-MAMBA2): (a) prediction = observed cells -> pearson_delta = pearson_delta_de = 1;
(b) prediction = control mean -> correlation undefined (NaN) -> set to 0 by the code; (c) prediction = -(observed delta) -> -1."""
import pickle, numpy as np, scanpy as sc
from gears.inference import deeper_analysis
D = "/data/rba/processed/16_SC-MAMBA2/data/norman"
ad = sc.read_h5ad(f"{D}/perturb_processed.h5ad")
s2c = pickle.load(open(f"{D}/splits/norman_simulation_1_0.75.pkl", "rb"))
conds = s2c["test"][:5]
ctrl = np.asarray(ad[ad.obs.condition == "ctrl"].X.mean(0)).ravel()
p2n = dict(ad.obs[["condition", "condition_name"]].values); g2i = {g: i for i, g in enumerate(ad.var.index)}
for name, f in (("pred=truth", lambda t: t), ("pred=ctrl", lambda t: np.repeat(ctrl[None], len(t), 0)),
                ("pred=ctrl-delta", lambda t: np.repeat((2 * ctrl - t.mean(0))[None], len(t), 0))):
    P, T, pc, pde, tde = [], [], [], [], []
    for c in conds:
        t = ad[ad.obs.condition == c].X.toarray(); p = f(t); de = [g2i[g] for g in ad.uns["rank_genes_groups_cov_all"][p2n[c]][:20]]
        P.append(p); T.append(t); pc += [c] * len(t); pde.append(p[:, de]); tde.append(t[:, de])
    r = deeper_analysis(ad, {"pert_cat": np.array(pc), "pred": np.vstack(P), "truth": np.vstack(T), "pred_de": np.vstack(pde), "truth_de": np.vstack(tde)})
    print(name, [(round(r[c]["pearson_delta"], 4), round(r[c]["pearson_delta_de"], 4)) for c in conds])
