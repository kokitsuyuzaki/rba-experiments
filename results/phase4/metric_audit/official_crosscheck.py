"""公式評価関数を各論文の環境で呼び、条件ごとの値を TSV に書き出す（Phase 4A §3 の照合用）。
使い方: <paper-env-python> -I official_crosscheck.py <pack.npz> <impl> <method> <out.tsv> [extra_sys_path]
impl: gears_compute_metrics | scgpt_compute_perturbation_metrics
公式コードは一切変更しない（import して呼ぶだけ）。
"""
import sys, json
import numpy as np

pack_path, impl, method, out_path = sys.argv[1:5]
for extra in sys.argv[5:]:
    sys.path.insert(0, extra)

d = np.load(pack_path, allow_pickle=True)
y = np.asarray(d["y_true"], dtype=np.float32)
P = np.asarray(d[f"pred__{method}"], dtype=np.float32)
ctrl = np.asarray(d["ctrl_eval"], dtype=np.float32)
conds = [str(c) for c in d["conditions"].tolist()]
de = np.asarray(d["de20_idx"], dtype=int) if "de20_idx" in d.files else None
ok = np.isfinite(P).all(axis=1)

rows = []
if impl == "gears_compute_metrics":
    from gears.inference import compute_metrics
    for i, c in enumerate(conds):
        if not ok[i]:
            continue
        idx = de[i][de[i] >= 0]
        res = {"pert_cat": np.array([c, c]),
               "pred": np.vstack([P[i], P[i]]), "truth": np.vstack([y[i], y[i]]),
               "pred_de": np.vstack([P[i][idx], P[i][idx]]),
               "truth_de": np.vstack([y[i][idx], y[i][idx]])}
        m, mp = compute_metrics(res)
        r = {"condition": c}
        r.update({k: float(v) for k, v in mp[c].items()})
        rows.append(r)
elif impl == "scgpt_compute_perturbation_metrics":
    from scgpt.utils import compute_perturbation_metrics
    import anndata as ad, pandas as pd
    genes = [str(g) for g in np.asarray(d["genes"]).tolist()]
    sel = [i for i in range(len(conds)) if ok[i]]
    cl = [conds[i] for i in sel]
    ctrl_ad = ad.AnnData(X=np.vstack([ctrl, ctrl]),
                         obs=pd.DataFrame(index=["c0", "c1"]),
                         var=pd.DataFrame(index=genes))
    # 公式関数は ctrl_adata.uns['rank_genes_groups_cov_all'] の 3 要素キーから DE 遺伝子を引く
    uns = {}
    for i in sel:
        idx = de[i][de[i] >= 0]
        uns[f"K562_{conds[i]}_1+1"] = np.array([genes[j] for j in idx])
    ctrl_ad.uns["rank_genes_groups_cov_all"] = uns
    res = {"pert_cat": np.array(cl), "pred": P[sel], "truth": y[sel]}
    m = compute_perturbation_metrics(res, ctrl_ad, return_raw=True)
    for j, c in enumerate(cl):
        r = {"condition": c}
        for k, v in m.items():
            v = np.asarray(v).ravel()
            if v.size == len(cl):
                r[k] = float(v[j])
        rows.append(r)
elif impl in ("gears_reduce_compute_metrics", "attnpert_compute_metrics"):
    if impl == "gears_reduce_compute_metrics":
        from gears_reduce.inference import compute_metrics
    else:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "attnpert_inference",
            "/data/rba/models/03_AttentionPert/src/AttentionPert/attnpert/inference.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        compute_metrics = mod.compute_metrics
    for i, c in enumerate(conds):
        if not ok[i]:
            continue
        idx = de[i][de[i] >= 0]
        res = {"pert_cat": np.array([c, c]),
               "pred": np.vstack([P[i], P[i]]), "truth": np.vstack([y[i], y[i]]),
               "pred_de": np.vstack([P[i][idx], P[i][idx]]),
               "truth_de": np.vstack([y[i][idx], y[i][idx]])}
        m, mp = compute_metrics(res)
        r = {"condition": c}
        r.update({k: float(v) for k, v in mp[c].items()})
        rows.append(r)
elif impl == "sams_vae_ate_metrics":
    # 公式 eval.get_ate_metrics: 摂動 x 遺伝子を平坦化した 1 本の Pearson（split ごと）
    sys.path.insert(0, "/data/rba/raw/sams_vae_repo/sams-vae")
    from eval import get_ate_metrics
    import torch
    ce = ctrl
    ss = np.asarray(d["split_seed"]); fr = np.asarray(d["frac"])
    for key in sorted({(int(a), str(b)) for a, b in zip(ss, fr)}):
        sel = [i for i in range(len(conds)) if ok[i] and int(ss[i]) == key[0] and str(fr[i]) == key[1]]
        if not sel:
            continue
        t = torch.tensor(y[sel] - ce, dtype=torch.float64)
        q = torch.tensor(P[sel] - ce, dtype=torch.float64)
        m = get_ate_metrics(t, q)
        r = {"condition": f"split{key[0]}_f{key[1]}"}
        r.update({k: float(v) for k, v in m.items() if np.ndim(v) == 0})
        rows.append(r)
elif impl == "txpert_pearson_delta":
    sys.path.insert(0, "/data/rba/raw/txpert_repo/TxPert")
    from gspp.metrics import pearson_delta
    import torch
    ce = np.asarray(d["ctrl_eval_matched"], dtype=np.float32) if "ctrl_eval_matched" in d.files \
        else np.tile(ctrl, (len(conds), 1))
    for i, c in enumerate(conds):
        if not ok[i]:
            continue
        v = pearson_delta(torch.tensor(P[i][None, :], dtype=torch.float64),
                          torch.tensor(y[i][None, :], dtype=torch.float64),
                          torch.tensor(ce[i][None, :], dtype=torch.float64))
        rows.append({"condition": c, "pearson_delta": float(np.asarray(v).ravel()[0])})
else:
    raise SystemExit(f"unknown impl {impl}")

import csv
keys = sorted({k for r in rows for k in r})
keys = ["condition"] + [k for k in keys if k != "condition"]
with open(out_path, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys, delimiter="\t")
    w.writeheader()
    for r in rows:
        w.writerow(r)
print(json.dumps({"impl": impl, "method": method, "n_conditions": len(rows), "out": out_path}))
