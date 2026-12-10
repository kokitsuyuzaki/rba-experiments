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
