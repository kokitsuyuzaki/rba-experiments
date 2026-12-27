"""Phase 6 §3.3 (4): 17 論文の保存済み予測に「単独摂動条件の予測」があるかを網羅的に調べる。

`/data/rba/runs/<NN>_<Method>/` と `results/<NN>_<Method>/` を探索し、条件×遺伝子の予測行列
（または条件ごとの予測ベクトル）を持つファイルについて、条件ラベルを読んで
単独摂動・二重摂動の件数を数える。推測はしない（読めなかったものは理由を書く）。

出力: results/phase6/nonadditive/o5_single_pred_inventory.tsv
"""
from __future__ import annotations

import glob
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

ROOT = "/home/ubuntu/rba-experiments"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rba_effects as RE  # noqa: E402

OUT = os.path.join(ROOT, "results/phase6/nonadditive")
os.makedirs(OUT, exist_ok=True)


def canon(labs):
    return [str(x) for x in RE.canonical_labels([str(l) for l in labs])]


def count(labs):
    c = canon(labs)
    s = sorted({x for x in c if "+" not in x and x != "ctrl"})
    d = sorted({x for x in c if "+" in x})
    return len(set(c)), len(s), len(d), s


def dec(singles, doubles):
    """両単独が同じ予測ファイルに存在する二重摂動の数（= (b) を計算できる組合せ数）。"""
    S = set(singles)
    return sum(1 for x in doubles if all(g in S for g in x.split("+")))


ROWS = []


def add(paper, method, path, labs, n_genes, note):
    n, ns, nd, s = count(labs)
    dbl = sorted({x for x in canon(labs) if "+" in x})
    ROWS.append(dict(paper=paper, method_or_run=method, file=path, n_conditions=n,
                     n_singles=ns, n_doubles=nd, n_genes=n_genes,
                     n_doubles_with_both_singles=dec(s, dbl),
                     b_computable="yes" if dec(s, dbl) > 0 else "no", note=note))


def add_none(paper, method, path, note):
    ROWS.append(dict(paper=paper, method_or_run=method, file=path, n_conditions=np.nan,
                     n_singles=np.nan, n_doubles=np.nan, n_genes=np.nan,
                     n_doubles_with_both_singles=0, b_computable="no", note=note))


def main():
    # 01 CPA
    add_none("01", "CPA", "/data/rba/runs/01_CPA/eval/*.tsv",
             "条件×遺伝子の予測行列が保存されていない（指標 TSV のみ）。再生成には CPA の再推論(GPU)が必要")
    # 02 GEARS
    for s in range(1, 6):
        p = f"/data/rba/runs/02_GEARS/gears_seed{s}/test_means.npz"
        if os.path.exists(p):
            z = np.load(p, allow_pickle=True)
            add("02", "GEARS", p, z["perts"], len(z["genes"]),
                "test 条件のみ。train の単独摂動の予測は保存されていない（再推論=GPU が必要）")
    # 03 AttentionPert
    for p in sorted(glob.glob("/data/rba/runs/03_AttentionPert/preds/split*_rep0.npz")):
        z = np.load(p, allow_pickle=True)
        add("03", "AttentionPert", p, z["conditions"], z["pred_mean"].shape[1], "test 条件のみ")
    # 04 scGPT / GEARS
    for nm in ("scgpt", "gears"):
        p = f"/data/rba/runs/04_scGPT/{nm}_seed0/test_condition_means.npz"
        if os.path.exists(p):
            z = np.load(p, allow_pickle=True)
            add("04", f"04 {nm}", p, z["conditions"], z["pred_mean"].shape[1], "test 条件のみ")
    # 05 scFoundation
    for d in sorted(glob.glob("/data/rba/runs/05_scFoundation/*/test_res_best")):
        labs = np.load(d + "/pred_mean_perts.npy", allow_pickle=True)
        pm = np.load(d + "/pred_mean_by_pert.npy", mmap_mode="r")
        add("05", os.path.basename(os.path.dirname(d)), d + "/pred_mean_by_pert.npy", labs, pm.shape[1],
            "test 条件のみだが unseen_single 25 条件を含む → combo_seen0 で (b) 計算可")
    # 06 GeneCompass
    add_none("06", "GeneCompass", "/data/rba/runs/06_GeneCompass/",
             "GeneCompass 本体の予測行列は保存されていない（Phase 2 で再現不成立）")
    p = "/data/rba/runs/06_GeneCompass/gears003_seed1/pred_all_perts.pkl"
    if os.path.exists(p):
        g = pickle.load(open(p, "rb"))
        add("06", "GEARS 0.0.3 比較手法（06 環境、GeneCompass 本体ではない）", p,
            list(g), np.asarray(next(iter(g.values()))).shape[-1],
            "model.predict() を全ラベルに適用。全条件の予測あり。ただし 06 の原著手法ではなく、"
            "3,040 遺伝子空間の pseudobulk を新規に作る必要があるため本作業では計算していない")
    # 07 AIDO.Cell
    for f in sorted(glob.glob("/data/rba/runs/07_AIDO.Cell/*/rba_test_results.pkl")):
        r = pickle.load(open(f, "rb"))
        mp = r["mean_pred"]
        add("07", os.path.basename(os.path.dirname(f)), f, list(mp),
            np.asarray(next(iter(mp.values()))).shape[-1],
            "test 条件のみだが unseen_single 25 条件を含む → combo_seen0 で (b) 計算可")
    # 08 Scouter
    for emb in ("genept_v1", "scelmo"):
        p = f"/data/rba/runs/08_Scouter/scouter_{emb}/pred_means_1.pkl"
        if os.path.exists(p):
            df = pickle.load(open(p, "rb"))
            add("08", f"Scouter ({emb})", p, list(df.index), df.shape[1], "test 条件のみ")
    # 09 / 10 / 11
    add_none("09", "scLong", "/data/rba/runs/09_scLong/", "学習未実施（ユーザー判断）。予測値が存在しない")
    add_none("10", "PertAdapt", "/data/rba/runs/10_PertAdapt/", "学習未実施。予測値が存在しない")
    add_none("11", "TxPert", "/data/rba/runs/11_TxPert/", "コード非公開で再現不能。予測値が存在しない")
    # 12 scLAMBDA
    for sd in range(10):
        p = f"/data/rba/runs/12_scLAMBDA/main/seed{sd}/conditions.txt"
        if os.path.exists(p):
            labs = [l.strip() for l in open(p) if l.strip()]
            m = json.load(open(os.path.dirname(p) + "/meta.json"))
            add("12", f"scLAMBDA seed{sd}", os.path.dirname(p) + "/pred_{generate,predict}_mean.npy",
                labs, len(m["genes"]),
                "**全 234 条件（train/val/test の別を問わず）の予測を保存**。(b) を全 130 組合せで計算可")
    # 13 biolord
    for sd in (0, 1, 2):
        fs = sorted(glob.glob(f"/data/rba/runs/13_biolord/biolord/cpu_lr0.1_seed{sd}/pred_split1_*.pkl"))
        if not fs:
            continue
        labs = []
        for f in fs:
            labs += [str(k).split("_")[1] for k in pickle.load(open(f, "rb"))]
        add("13", f"biolord seed{sd}", os.path.dirname(fs[0]) + "/pred_split1_*.pkl", labs, 5045,
            "test 条件のみ（unseen_single を含む）→ combo_seen0 で (b) 計算可")
    # 14 GenePert
    for fi in range(5):
        p = f"/data/rba/runs/14_GenePert/norman/_fold{fi}_keys.json"
        if os.path.exists(p):
            labs = json.load(open(p))
            yp = np.load(f"/data/rba/runs/14_GenePert/norman/_pred_GPT-3.5_fold{fi}_ridge_alpha_1.0_.npy",
                         mmap_mode="r")
            add("14", f"GenePert norman fold{fi}", p, labs, yp.shape[1],
                "5-fold CV。各 fold の test に単独摂動も含まれる → 同一 fold に両単独が揃う組合せで (b) 計算可")
    # 15 scGenePT
    for v in sorted(glob.glob("/data/rba/runs/15_scGenePT/published_seed42/*/rba_published_condmeans.npz")):
        z = np.load(v, allow_pickle=True)
        add("15", os.path.basename(os.path.dirname(v)), v, z["conditions"], len(z["genes"]),
            "test 条件のみ")
    # 16 SC-MAMBA2
    p = "/data/rba/runs/16_SC-MAMBA2/full_ps_seed0/test_res.npz"
    if os.path.exists(p):
        z = np.load(p, allow_pickle=True)
        pc = [str(x) for x in z["pert_cat"]]
        add("16", "SC-MAMBA2 seed0", p, pc, int(z["pred"].shape[1]) if "pred" in z.files else 5045,
            "test 条件のみ（細胞単位の予測を条件平均に集約）")
    # 17 SAMS-VAE
    p = "/data/rba/runs/17_SAMS-VAE/ate"
    if os.path.isdir(p):
        fs = sorted(glob.glob(p + "/*.h5ad"))
        ROWS.append(dict(paper="17", method_or_run="SAMS-VAE (ATE)", file=p, n_conditions=236,
                         n_singles=np.nan, n_doubles=131, n_genes=np.nan,
                         n_doubles_with_both_singles=131, b_computable="yes（Phase 4C §6.4 で実施済み）",
                         note="全 236 摂動の average treatment effect が保存されており (a)/(b) とも計算可。"
                              f"本作業では再計算せず Phase 4C §6.4 の結果を引用する（{len(fs)} 個の h5ad）"))

    df = pd.DataFrame(ROWS)
    df.to_csv(f"{OUT}/o5_single_pred_inventory.tsv", sep="\t", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
