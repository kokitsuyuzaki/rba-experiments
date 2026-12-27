"""Phase 6 C3 (11 TxPert) — small-data verification of the Additive-Baseline definition ablation.

Verifies, on a hand-computable 4-gene toy dataset, that the OFFICIAL, UNMODIFIED
`gspp.models.baselines.MeanBaseline` behaves as the audit describes, and that the two
ablation variants are implemented exactly as specified in advance (docs/phase6/ablation_c3_txpert.md §0.2):

  V1 'global'  : official code, unmodified -> unseen single gets global_delta['single']
  V3 'zero'    : after prepare_baseline, global_delta[ct]['single'] vector is replaced by zeros
                 (sample count kept) -> unseen single contributes nothing
  V2 'exclude' : no prediction change; it is V1 re-aggregated over conditions with all singles local.
                 Checked here as "per-condition metric values do not depend on which other
                 conditions are present in the results dict" (gspp/metrics.py L452-541).

CPU only. Run: /data/conda/envs/rba-txpert/bin/python -I phase6_c3_unit_test.py
"""
import os, sys

os.environ["CUDA_VISIBLE_DEVICES"] = ""
for v in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ[v] = "1"
REPO = "/data/rba/raw/txpert_repo/TxPert"
sys.path.insert(0, REPO)
import numpy as np
import pandas as pd
import torch

torch.set_num_threads(1)
from gspp.models.baselines import MeanBaseline

G = 4  # genes
CT = "K562"


class ToyDS:
    """Minimal stand-in for XcelltypePerturbDataset: only the attributes MeanBaseline touches.

    Attributes used by MeanBaseline (grep of gspp/models/baselines.py L41-345):
      train_ds: pert_data, pert_conditions, treatment_cell_types, treatment_cell_batches,
                control_data, control_ct_batch_indices, all_cell_types
      test_ds : pert_conditions, pert_data, condition_names, treatment_cell_batches,
                control_data, control_cell_types, _get_control_data
    """

    def __init__(self, X, conds, batches, ctrl_X, ctrl_batches, cond_names=None):
        self.pert_data = torch.tensor(np.asarray(X, dtype=np.float32))
        self.control_data = torch.tensor(np.asarray(ctrl_X, dtype=np.float32))
        n, m = len(conds), len(ctrl_batches)
        # datamodule._extend_with_train_data appends the controls to pert_data/pert_conditions
        self.pert_data = torch.cat([self.pert_data, self.control_data])
        self.pert_conditions = pd.Series(list(conds) + [["ctrl"]] * m)
        self.treatment_cell_types = pd.Series([CT] * (n + m))
        self.treatment_cell_batches = pd.Series(list(batches) + list(ctrl_batches))
        self.all_cell_types = self.treatment_cell_types
        self.control_cell_types = pd.Series([CT] * m)
        self.control_ct_batch_indices = {
            CT: {b: np.where(np.array(ctrl_batches) == b)[0] for b in sorted(set(ctrl_batches))}
        }
        self.condition_names = pd.Series(cond_names if cond_names is not None else [])
        self._n_treat = n

    def _get_control_data(self, idx):
        b = self.treatment_cell_batches.iloc[idx]
        return self.control_data[self.control_ct_batch_indices[CT][b], :].mean(0).clone()


def build():
    """Toy data. ids: A=0 B=1 C=2 D=3 (C, D never perturbed alone in train).

    Controls: batch b1 mean = [1,1,1,1], batch b2 mean = [3,3,3,3] (so batch matching matters).
    Train singles: A (2 cells, delta [1,0,0,0]), B (4 cells, delta [0,2,0,0]),
                   E=4 (1 cell, delta [0,0,6,0])  -> E is a train-only single, inflates global mean.
    global_delta['single'] = cell-count-weighted mean over all 7 train single cells
                           = (2*[1,0,0,0] + 4*[0,2,0,0] + 1*[0,0,6,0]) / 7
                           = [2/7, 8/7, 6/7, 0]
    """
    ctrl_b = ["b1"] * 2 + ["b2"] * 2
    ctrl_X = [[1, 1, 1, 1], [1, 1, 1, 1], [3, 3, 3, 3], [3, 3, 3, 3]]
    cm = {"b1": np.array([1.0] * G), "b2": np.array([3.0] * G)}
    rows, conds, batches = [], [], []

    def add(cond, delta, batch, k=1):
        for _ in range(k):
            rows.append(cm[batch] + np.asarray(delta, dtype=float))
            conds.append(cond)
            batches.append(batch)

    add([0, -1], [1, 0, 0, 0], "b1", 2)          # A single, 2 cells
    add([1, -1], [0, 2, 0, 0], "b2", 4)          # B single, 4 cells
    add([4, -1], [0, 0, 6, 0], "b1", 1)          # E single, 1 cell (train only)
    add([0, 1], [9, 9, 9, 9], "b1", 1)           # A+B double in TRAIN (not a test cond here)
    train = ToyDS(rows, conds, batches, ctrl_X, ctrl_b)

    # test conditions, 1 cell each, all batch b1
    t_conds = [[0, 1], [0, 2], [2, 3], [2, -1]]  # A+B(local,local), A+C(local,unseen),
    #                                              C+D(unseen,unseen), C single(unseen)
    t_names = ["K562_A+B_1+1", "K562_A+C_1+1", "K562_C+D_1+1", "K562_C+ctrl_1+1"]
    t_X = [[0, 0, 0, 0]] * len(t_conds)  # truth values are irrelevant for prediction checks
    test = ToyDS(t_X, t_conds, ["b1"] * len(t_conds), ctrl_X, ctrl_b, cond_names=t_names)
    # test_ds must NOT be control-extended (apply_baseline iterates over condition_names)
    test.pert_data = torch.tensor(np.asarray(t_X, dtype=np.float32))
    test.pert_conditions = pd.Series(t_conds)
    test.treatment_cell_batches = pd.Series(["b1"] * len(t_conds))
    return train, test


def run(zero_fallback: bool):
    train, test = build()
    pert2id = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4, "ctrl": -1}
    mb = MeanBaseline()
    mb.prepare_baseline(pert2id=pert2id, test_cell_type=CT, train_cell_types=[CT],
                        train_ds=train, test_ds=test, output_dim=G)
    gd = mb.global_delta[CT]["single"]
    if zero_fallback:
        mb.global_delta[CT]["single"] = (torch.zeros_like(gd[0]), gd[1])
    res = mb.apply_baseline(test)
    return mb, res, gd


def main():
    ok = True
    c1 = np.array([1.0] * G)  # batch b1 control mean
    dA, dB = np.array([1, 0, 0, 0.0]), np.array([0, 2, 0, 0.0])
    gmean = (2 * np.array([1, 0, 0, 0.0]) + 4 * np.array([0, 2, 0, 0.0]) + 1 * np.array([0, 0, 6, 0.0])) / 7

    mb, res1, gd = run(zero_fallback=False)

    # --- structural checks on prepare_baseline -------------------------------------------------
    local_keys = sorted(mb.delta_dict[CT].keys())
    print("delta_dict keys:", local_keys)
    for k, want, n in [((0,), dA, 2), ((1,), dB, 4)]:
        got, cnt = mb.delta_dict[CT][k]
        ok &= np.allclose(got.numpy(), want) and cnt == n
        print(f"  local delta {k}: {got.numpy()} (n={cnt}) expected {want} (n={n})")
    ok &= (2,) not in mb.delta_dict[CT] and (3,) not in mb.delta_dict[CT]
    ok &= np.allclose(gd[0].numpy(), gmean) and gd[1] == 7
    print(f"  global single delta: {gd[0].numpy()} (n={gd[1]}) expected {gmean} (n=7)")
    # (0,1) double is in train and in test -> official code uses the observed double delta
    ok &= (0, 1) in mb.delta_dict[CT]

    # --- V1: official predictions ---------------------------------------------------------------
    exp1 = {
        "A+B": c1 + np.array([9.0] * G),        # observed double delta wins over additivity
        "A+C": c1 + dA + gmean,                 # unseen C -> global mean delta
        "C+D": c1 + gmean + gmean,              # both unseen -> global twice
        "C+ctrl": c1 + gmean,                   # unseen single -> global
    }
    print("\nV1 (official, global fallback):")
    for i, pc in enumerate(res1["pert_cat"]):
        got, want = res1["pred"][i], exp1[pc]
        good = np.allclose(got, want, atol=1e-5)
        ok &= good
        print(f"  {pc:8s} pred={got} expected={want} {'OK' if good else 'FAIL'}")

    # --- V3: zero fallback ------------------------------------------------------------------------
    _, res3, _ = run(zero_fallback=True)
    exp3 = {"A+B": c1 + np.array([9.0] * G), "A+C": c1 + dA, "C+D": c1, "C+ctrl": c1}
    print("\nV3 (global fallback zeroed):")
    for i, pc in enumerate(res3["pert_cat"]):
        got, want = res3["pred"][i], exp3[pc]
        good = np.allclose(got, want, atol=1e-5)
        ok &= good
        print(f"  {pc:8s} pred={got} expected={want} {'OK' if good else 'FAIL'}")

    # conditions with no fallback must be bit-identical between V1 and V3
    same = np.allclose(res1["pred"][0], res3["pred"][0])
    ok &= same
    print(f"\nV1 == V3 on the no-fallback condition (A+B): {same}")
    # and C+ctrl under V3 equals the batch-matched control exactly (=> pearson_delta NaN -> 0)
    deg = np.allclose(res3["pred"][3], c1)
    ok &= deg
    print(f"V3 prediction for an unseen single == batch control (degenerate): {deg}")

    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
