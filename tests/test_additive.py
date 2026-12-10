"""Synthetic-data validation of scripts/rba_additive.py (Phase 1, docs/experiment_plan.md §5.5).

Small, fully known data: 6 perturbed genes x 12 response genes, singles / doubles / triples,
known main effects and known non-additive (interaction) terms, with and without noise.
Each test compares against a reference computed directly with NumPy (positive control).

Run:  /data/conda/envs/rba-additive/bin/python -m pytest -q tests/
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rba_additive as ra  # noqa: E402

PERT = list("ABCDEF")
G_OUT = [f"g{i}" for i in range(12)]
RNG = np.random.default_rng(20261210)
CTRL = RNG.normal(5.0, 1.0, size=len(G_OUT))
BETA = {g: RNG.normal(0.0, 1.0, size=len(G_OUT)) for g in PERT}
# known non-additive terms for a few pairs (zero for all others)
INTER = {("A", "B"): RNG.normal(0, 2, len(G_OUT)), ("C", "D"): RNG.normal(0, 2, len(G_OUT))}


def truth(cond, interactions=False):
    y = CTRL.copy()
    for g in cond:
        y = y + BETA[g]
    if interactions:
        y = y + INTER.get(tuple(sorted(cond)), 0.0)
    return y


def table(conds, interactions=False):
    return pd.DataFrame([truth(c, interactions) for c in conds],
                        index=pd.Index([tuple(sorted(c)) for c in conds], tupleize_cols=False), columns=G_OUT)


SINGLES = [(g,) for g in PERT]
DOUBLES = [tuple(p) for p in itertools.combinations(PERT, 2)]
TRAIN = [()] + SINGLES + [("A", "C"), ("B", "D"), ("C", "E"), ("D", "F"), ("A", "E")]
TEST = [d for d in DOUBLES if d not in TRAIN]


# ---------------------------------------------------------------- Test 1
def test1_perfectly_additive_recovered():
    tr = table(TRAIN)
    m1 = ra.fit_additive_single(tr)
    p1, ok1 = ra.predict_additive_single(m1, TEST)
    ref = np.stack([CTRL + sum(BETA[g] for g in c) for c in TEST])  # direct NumPy reference
    assert ok1.all()
    np.testing.assert_allclose(p1.to_numpy(), ref, atol=1e-10)

    m2 = ra.fit_additive_regression(tr)               # lambda chosen by train-internal CV
    assert m2["lambda"] == 0.0                        # noiseless additive data -> no shrinkage preferred
    p2, ok2 = ra.predict_additive_regression(m2, TEST)
    assert ok2.all()
    np.testing.assert_allclose(p2.to_numpy(), ref, atol=1e-8)


def test1b_noisy_cells_recovered_within_se():
    # cell-level noise; pseudobulk -> Additive-Single error should be within ~4 SE
    n_cells, sd = 400, 1.0
    X, labels = [], []
    for c in TRAIN:
        X.append(truth(c) + RNG.normal(0, sd, size=(n_cells, len(G_OUT))))
        labels += ["+".join(c) if c else "ctrl"] * n_cells
    pb = ra.pseudobulk(np.vstack(X), labels, genes=G_OUT)
    p, ok = ra.predict_additive_single(ra.fit_additive_single(pb), TEST)
    ref = np.stack([truth(c) for c in TEST])
    se = sd * np.sqrt(3 / n_cells)  # var of ctrl + (A-ctrl) + (B-ctrl) estimate = 3 sd^2/n
    assert np.abs(p.to_numpy() - ref).max() < 5 * se
    m2 = ra.fit_additive_regression(pb)
    p2, _ = ra.predict_additive_regression(m2, TEST)
    assert np.abs(p2.to_numpy() - ref).max() < 5 * se


# ---------------------------------------------------------------- Test 2
def test2_nonadditive_residual_matches_interaction():
    test = [("A", "B"), ("C", "D"), ("A", "D")]
    tr = table(TRAIN, interactions=True)   # training combos carry no interaction (INTER only on A+B, C+D)
    obs = table(test, interactions=True)
    p, _ = ra.predict_additive_single(ra.fit_additive_single(tr), test)
    resid = obs.to_numpy() - p.to_numpy()
    np.testing.assert_allclose(resid[0], INTER[("A", "B")], atol=1e-10)
    np.testing.assert_allclose(resid[1], INTER[("C", "D")], atol=1e-10)
    np.testing.assert_allclose(resid[2], 0.0, atol=1e-10)

    # interaction placed in a TRAINING combo biases regression main effects: compare to NumPy lstsq reference
    tr2_conds = TRAIN + [("A", "B")]
    tr2 = table(tr2_conds, interactions=True)
    m = ra.fit_additive_regression(tr2, lam=0.0)
    vocab = sorted(PERT)
    D = np.array([[1.0] + [1.0 if g in c else 0.0 for g in vocab] for c in tr2.index])
    B, *_ = np.linalg.lstsq(D, tr2.to_numpy(), rcond=None)
    q = np.array([[1.0] + [1.0 if g in c else 0.0 for g in vocab] for c in test])
    p2, _ = ra.predict_additive_regression(m, test)
    np.testing.assert_allclose(p2.to_numpy(), q @ B, atol=1e-8)


# ---------------------------------------------------------------- Test 3
def test3_unknown_gene_not_applicable():
    tr_conds = [()] + [(g,) for g in "ABCD"] + [("A", "B")]
    tr = table(tr_conds)
    test = [("A", "C"), ("A", "E"), ("E", "F")]
    _, ok1 = ra.predict_additive_single(ra.fit_additive_single(tr), test)
    p2, ok2 = ra.predict_additive_regression(ra.fit_additive_regression(tr), test)
    assert ok1.tolist() == [True, False, False]
    assert ok2.tolist() == [True, False, False]
    assert p2.iloc[1:].isna().all().all()
    t = ra.applicability_table(tr_conds, test)
    assert t["n_genes_unseen_in_train"].tolist() == [0, 1, 2]


# ---------------------------------------------------------------- Test 4
def test4_missing_single_identifiable_vs_not():
    # Single A absent, but beta_A is identifiable from A+B and B.
    tr_conds = [(), ("B",), ("C",), ("A", "B")]
    tr = table(tr_conds)
    test = [("A", "C")]
    _, ok1 = ra.predict_additive_single(ra.fit_additive_single(tr), test)
    p2, ok2 = ra.predict_additive_regression(ra.fit_additive_regression(tr, lam=0.0), test)
    assert not ok1.iloc[0] and ok2.iloc[0]
    np.testing.assert_allclose(p2.to_numpy()[0], truth(("A", "C")), atol=1e-8)

    # Non-identifiable: A and D only ever appear together (A+D), so beta_A, beta_D are confounded.
    tr_conds = [(), ("B",), ("A", "D")]
    test = [("A", "B"), ("A", "D")]
    est = ra.estimable(tr_conds, test)
    assert est.tolist() == [False, True]   # A+B not estimable; A+D itself is (trivially)


# ---------------------------------------------------------------- Test 5
def test5_no_leakage_test_values_irrelevant():
    full_conds = TRAIN + TEST
    full = table(full_conds, interactions=True)
    is_test = pd.Series([c in TEST for c in full.index], index=full.index)
    corrupted = full.copy()
    corrupted.loc[is_test.to_numpy()] = RNG.normal(100, 50, size=(int(is_test.sum()), len(G_OUT)))

    def run(df):
        tr = df.loc[~is_test.to_numpy()]
        ra.assert_disjoint(tr.index, TEST)
        m1 = ra.fit_additive_single(tr)
        m2 = ra.fit_additive_regression(tr)
        return ra.predict_additive_single(m1, TEST)[0], m2, ra.predict_additive_regression(m2, TEST)[0]

    a1, am, a2 = run(full)
    b1, bm, b2 = run(corrupted)
    pd.testing.assert_frame_equal(a1, b1)
    pd.testing.assert_frame_equal(a2, b2)
    assert am["lambda"] == bm["lambda"] and am["cv_loss"] == bm["cv_loss"]
    np.testing.assert_array_equal(am["coef"], bm["coef"])
    with pytest.raises(AssertionError):
        ra.assert_disjoint(full.index, TEST)


# ---------------------------------------------------------------- Test 6
def test6_gene_order():
    assert ra.canonical_condition("B+A") == ra.canonical_condition("A+B") == ("A", "B")
    assert ra.canonical_condition("A+ctrl") == ra.canonical_condition("ctrl+A") == ("A",)
    assert ra.canonical_condition("ctrl") == ()
    assert ra.canonical_condition("B+A", ordered=True) != ra.canonical_condition("A+B", ordered=True)
    tr = table(TRAIN)
    p_ab, _ = ra.predict_additive_single(ra.fit_additive_single(tr), ["B+D"])
    p_ba, _ = ra.predict_additive_single(ra.fit_additive_single(tr), ["D+B"])
    np.testing.assert_array_equal(p_ab.to_numpy(), p_ba.to_numpy())
    raw = pd.DataFrame([truth(("A", "B"))] * 2, index=["A+B", "B+A"], columns=G_OUT)
    with pytest.raises(ValueError):
        ra.canonicalize_index(raw)   # A+B and B+A must not silently coexist as two conditions


# ---------------------------------------------------------------- Test 7
def test7_higher_order():
    test = [("A", "B", "C"), ("B", "D", "E", "F")]
    tr = table(TRAIN)
    p1, ok1 = ra.predict_additive_single(ra.fit_additive_single(tr), test)
    p2, ok2 = ra.predict_additive_regression(ra.fit_additive_regression(tr), test)
    ref = np.stack([truth(c) for c in test])
    assert ok1.all() and ok2.all()
    np.testing.assert_allclose(p1.to_numpy(), ref, atol=1e-10)
    np.testing.assert_allclose(p2.to_numpy(), ref, atol=1e-8)


def test_applicability_summary_groups():
    tr_conds = [()] + [(g,) for g in "ABCD"]
    test = [("A", "B"), ("A", "E"), ("E", "F")]
    t = ra.applicability_table(tr_conds, test)
    s = ra.applicability_summary(t, group=pd.Series(["seen2", "seen1", "seen0"]))
    assert s.loc["seen2", "n_single_applicable"] == 1 and s.loc["seen0", "n_single_applicable"] == 0


# ================================================================ Phase 2 additions (positional mode, control)
def _pos_truth(cond_slots):
    """Ground truth where a gene's effect depends on its guide slot: slot-1 effect = 0.5 * slot-0 effect."""
    y = CTRL.copy()
    for i, g in enumerate(cond_slots):
        if g != "ctrl":
            y = y + BETA[g] * (1.0 if i == 0 else 0.5)
    return y


def _pos_table(labels):
    return ra.canonicalize_index(pd.DataFrame([_pos_truth(lab.split("+")) if lab != "ctrl" else CTRL for lab in labels],
                                              index=labels, columns=G_OUT), mode="positional")


def test8_positional_keys_and_no_merge():
    assert ra.canonical_condition("A+ctrl", mode="positional") == ("A", "ctrl")
    assert ra.canonical_condition("ctrl+A", mode="positional") == ("ctrl", "A")
    assert ra.canonical_condition("ctrl+ctrl", mode="positional") == ra.canonical_condition("ctrl", mode="positional") == ()
    assert ra.canonical_condition("B+A", ordered=True) == ("B", "A")
    # positional mode keeps A+ctrl and ctrl+A as two conditions; set mode must refuse to silently merge them
    labels = ["ctrl", "A+ctrl", "ctrl+A"]
    tab = _pos_table(labels)
    assert len(tab) == 3
    raw = pd.DataFrame(np.zeros((3, len(G_OUT))), index=labels, columns=G_OUT)
    with pytest.raises(ValueError):
        ra.canonicalize_index(raw, mode="set")
    # pseudobulk: set mode pools the two orientations, positional keeps them apart
    X = np.vstack([np.full((2, len(G_OUT)), 1.0), np.full((2, len(G_OUT)), 3.0)])
    labs = ["A+ctrl"] * 2 + ["ctrl+A"] * 2
    assert len(ra.pseudobulk(X, labs, genes=G_OUT, mode="set")) == 1
    assert len(ra.pseudobulk(X, labs, genes=G_OUT, mode="positional")) == 2


def test9_positional_fit_predict_applicability_leakage():
    train = ["ctrl", "A+ctrl", "ctrl+B", "C+ctrl", "ctrl+A"]
    tab = _pos_table(train)
    m1 = ra.fit_additive_single(tab)                       # mode taken from the table
    assert m1["mode"] == "positional"
    test = ["A+B", "B+A", "C+A", "A+C"]
    p, ok = ra.predict_additive_single(m1, test)
    # A+B uses (A,slot0) and (B,slot1): both available. B+A needs (B,slot0): missing. C+A: (C,0),(A,1) ok. A+C needs (C,1): missing
    assert ok.tolist() == [True, False, True, False]
    np.testing.assert_allclose(p.iloc[0].to_numpy(), _pos_truth(["A", "B"]), atol=1e-10)
    np.testing.assert_allclose(p.iloc[2].to_numpy(), _pos_truth(["C", "A"]), atol=1e-10)
    m2 = ra.fit_additive_regression(tab, lam=0.0)
    p2, ok2 = ra.predict_additive_regression(m2, test)
    assert ok2.tolist() == [True, False, True, False]
    np.testing.assert_allclose(p2.iloc[0].to_numpy(), _pos_truth(["A", "B"]), atol=1e-8)
    t = ra.applicability_table(train, test, mode="positional")
    assert t.additive_single_applicable.tolist() == [True, False, True, False]
    # leakage check respects positional identity: ctrl+A in train does not collide with A+ctrl in test
    ra.assert_disjoint(["ctrl", "ctrl+A"], ["A+ctrl"], mode="positional")
    with pytest.raises(AssertionError):
        ra.assert_disjoint(["ctrl", "ctrl+A"], ["A+ctrl"], mode="set")
    # set-mode result on the same data is unchanged by the new code path (A+ctrl, ctrl+A pooled)
    s_tab = ra.pseudobulk(np.vstack([_pos_truth(l.split("+")) if l != "ctrl" else CTRL for l in train]), train, genes=G_OUT)
    assert len(s_tab) == 4


def test10_no_control_in_training():
    # control assigned to a test fold (GenePert-like): Additive-Single must be not applicable
    tr = table([("A",), ("B",), ("A", "C"), ("C",)])     # no () row
    test = [("A", "B")]
    m = ra.fit_additive_single(tr)
    assert m["ctrl"] is None
    p, ok = ra.predict_additive_single(m, test)
    assert not ok.iloc[0] and p.isna().all().all()
    t = ra.applicability_table(list(tr.index), test)
    assert t.single_reason.iloc[0] == "no_control_in_training"
    # Regression on {A, B, A+C, C} (no control) is full rank (4 rows, 4 params), so control and A+B
    # ARE identifiable from the combination: mu = A + C - (A+C). Regression handles this via the design.
    assert ra.estimable(list(tr.index), test).iloc[0]
    # With only {A, B} (no control), intercept and main effects are confounded: A+B is not estimable.
    tr2 = table([("A",), ("B",)])
    assert not ra.estimable(list(tr2.index), test).iloc[0]
    p2, ok2 = ra.predict_additive_regression(ra.fit_additive_regression(tr2), test)
    assert not ok2.iloc[0] and p2.isna().all().all()
    assert ra.estimable(list(tr2.index), [("A",)]).iloc[0]
    # with an explicit external control reference the Single model works
    m_ref = ra.fit_additive_single(tr, ctrl_reference=CTRL)
    assert m_ref["ctrl_source"] == "external_reference"
    p3, ok3 = ra.predict_additive_single(m_ref, test)
    np.testing.assert_allclose(p3.iloc[0].to_numpy(), truth(("A", "B")), atol=1e-10)
    # control present in BOTH train and test is a leak by default
    with pytest.raises(AssertionError):
        ra.assert_disjoint([(), ("A",)], [(), ("A", "B")])
    assert ra.assert_disjoint([(), ("A",)], [(), ("A", "B")], allow_control=True)


def test11_regression_identifiable_without_control():
    # {A, B, A+B} without control: mu, beta_A, beta_B are identifiable (3 rows, rank 3)
    tr = table([("A",), ("B",), ("A", "B")])
    assert ra.estimable(list(tr.index), [()]).iloc[0]          # control itself estimable
    m = ra.fit_additive_regression(tr, lam=0.0)
    p, ok = ra.predict_additive_regression(m, [()])
    assert ok.iloc[0]
    np.testing.assert_allclose(p.iloc[0].to_numpy(), CTRL, atol=1e-8)
