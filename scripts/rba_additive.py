"""Minimal additive baselines for the Retrospective Benchmark Audit (RBA).

Functions only (no classes / framework). Called directly from notebooks.

Conventions
-----------
* A *condition* is a perturbation set. It is represented canonically as a tuple of gene names:
  ``()`` = control, ``("A",)`` = single, ``("A", "B")`` = double, ...
  By default gene order is ignored (``A+B`` == ``B+A``). Pass ``ordered=True`` only if the
  original paper treats order / guide position as distinct conditions.
* Expression values are used exactly as given (the scale / preprocessing of each original paper);
  nothing here normalises, log-transforms or filters genes.
* Models are fitted from *training* condition means only. Test expression values are never
  an argument of any fit function.

Models (docs/experiment_plan.md §5)
-----------------------------------
Additive-Single:      y(P) = ctrl + sum_{g in P} (y({g}) - ctrl), singles observed in training.
Additive-Regression:  y_p = mu + sum_{g in p} beta_g + e_p, fitted on all training conditions
                      (control, singles, multi-gene); ridge penalty on beta only (not mu).
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np
import pandas as pd

CTRL_TOKENS = ("ctrl", "control", "")


# ---------------------------------------------------------------------------
# Condition labels
# ---------------------------------------------------------------------------
def canonical_condition(label, sep: str = "+", ctrl_tokens: Sequence[str] = CTRL_TOKENS,
                        ordered: bool = False) -> tuple:
    """Convert a label such as 'A+B', 'B+A', 'A+ctrl', 'ctrl' or a tuple into a canonical tuple."""
    if isinstance(label, (tuple, list, frozenset, set)):
        genes = [str(g) for g in label]
    else:
        genes = str(label).split(sep)
    genes = [g.strip() for g in genes]
    genes = [g for g in genes if g.lower() not in {t.lower() for t in ctrl_tokens}]
    if len(set(genes)) != len(genes):
        raise ValueError(f"duplicated gene in condition {label!r}")
    return tuple(genes) if ordered else tuple(sorted(genes))


def canonicalize_index(df: pd.DataFrame, **kw) -> pd.DataFrame:
    """Return a copy of a (conditions x genes) table with canonical tuple index; rejects duplicates."""
    out = df.copy()
    out.index = pd.Index([canonical_condition(i, **kw) for i in df.index], tupleize_cols=False)
    if out.index.has_duplicates:
        dup = out.index[out.index.duplicated()].tolist()
        raise ValueError(f"conditions collide after canonicalisation (e.g. A+B and B+A): {dup[:5]}")
    return out


def pseudobulk(X, conditions: Sequence, genes: Sequence[str] | None = None, **kw) -> pd.DataFrame:
    """Mean expression per condition from a cells x genes matrix (dense or scipy sparse)."""
    conds = [canonical_condition(c, **kw) for c in conditions]
    codes, uniq = pd.factorize(pd.Series(conds, dtype=object))
    n = len(uniq)
    import scipy.sparse as sp
    ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(n, len(codes)))
    counts = np.asarray(ind.sum(axis=1)).ravel()
    sums = ind @ X
    sums = sums.toarray() if sp.issparse(sums) else np.asarray(sums)
    means = sums / counts[:, None]
    idx = pd.Index(list(uniq), tupleize_cols=False)
    out = pd.DataFrame(means, index=idx, columns=genes)
    out.attrs["n_cells"] = pd.Series(counts, index=idx)
    return out


# ---------------------------------------------------------------------------
# Leakage guard
# ---------------------------------------------------------------------------
def assert_disjoint(train_conditions: Iterable, test_conditions: Iterable, allow_control: bool = True, **kw):
    """Raise if any test condition also appears among training conditions (control may be shared)."""
    tr = {canonical_condition(c, **kw) for c in train_conditions}
    te = {canonical_condition(c, **kw) for c in test_conditions}
    both = tr & te
    if allow_control:
        both.discard(())
    if both:
        raise AssertionError(f"{len(both)} test condition(s) present in training data: {sorted(both)[:5]}")
    return True


# ---------------------------------------------------------------------------
# Additive-Single
# ---------------------------------------------------------------------------
def fit_additive_single(train_means: pd.DataFrame) -> dict:
    """Store control mean and single-gene effects from TRAINING condition means (canonical index)."""
    if () not in train_means.index:
        raise ValueError("training means must contain the control condition ()")
    ctrl = train_means.loc[[()]].iloc[0].to_numpy(dtype=float)
    singles = {c[0]: train_means.loc[[c]].iloc[0].to_numpy(dtype=float) - ctrl
               for c in train_means.index if len(c) == 1}
    return {"ctrl": ctrl, "effects": singles, "genes": list(train_means.columns)}


def predict_additive_single(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """Predict conditions; rows whose constituent singles are missing are NaN (not applicable)."""
    conds = [canonical_condition(c) for c in conditions]
    G = len(model["genes"])
    pred = np.full((len(conds), G), np.nan)
    ok = np.zeros(len(conds), dtype=bool)
    for i, c in enumerate(conds):
        if all(g in model["effects"] for g in c):
            pred[i] = model["ctrl"] + sum((model["effects"][g] for g in c), np.zeros(G))
            ok[i] = True
    idx = pd.Index(conds, tupleize_cols=False)
    return pd.DataFrame(pred, index=idx, columns=model["genes"]), pd.Series(ok, index=idx, name="applicable")


# ---------------------------------------------------------------------------
# Additive-Regression
# ---------------------------------------------------------------------------
def design_matrix(conditions: Sequence, gene_vocab: Sequence[str]) -> np.ndarray:
    """Rows = conditions; columns = [intercept, one indicator per perturbed gene in gene_vocab]."""
    pos = {g: j + 1 for j, g in enumerate(gene_vocab)}
    D = np.zeros((len(conditions), len(gene_vocab) + 1))
    D[:, 0] = 1.0
    for i, c in enumerate(conditions):
        for g in c:
            if g in pos:
                D[i, pos[g]] = 1.0
    return D


def estimable(train_conditions: Sequence, query_conditions: Sequence, tol: float = 1e-8) -> pd.Series:
    """Is mu + sum_{g in P} beta_g identifiable (an estimable linear function) from the training design?

    True iff every gene of P occurs in training AND the query row lies in the row space of the
    training design matrix. This is stricter than 'each gene appears somewhere in training':
    e.g. training {ctrl, A+B} identifies beta_A + beta_B but neither beta_A nor beta_B alone.
    """
    tr = [canonical_condition(c) for c in train_conditions]
    q = [canonical_condition(c) for c in query_conditions]
    vocab = sorted({g for c in tr for g in c})
    D = design_matrix(tr, vocab)
    # orthonormal basis of the row space via SVD
    _, s, Vt = np.linalg.svd(D, full_matrices=False)
    rank = int((s > tol * max(D.shape) * (s[0] if len(s) else 1)).sum())
    V = Vt[:rank].T
    out = []
    vset = set(vocab)
    for c in q:
        if not set(c) <= vset:
            out.append(False)
            continue
        x = design_matrix([c], vocab)[0]
        resid = x - V @ (V.T @ x)
        out.append(bool(np.linalg.norm(resid) <= 1e-6 * max(1.0, np.linalg.norm(x))))
    return pd.Series(out, index=pd.Index(q, tupleize_cols=False), name="estimable")


def _ridge_solve(D: np.ndarray, Y: np.ndarray, lam: float, w: np.ndarray | None) -> np.ndarray:
    """Weighted ridge with unpenalised intercept. lam == 0 -> minimum-norm least squares."""
    if w is not None:
        sw = np.sqrt(w)[:, None]
        D, Y = D * sw, Y * sw
    if lam == 0:
        B, *_ = np.linalg.lstsq(D, Y, rcond=None)
        return B
    P = np.eye(D.shape[1]) * lam
    P[0, 0] = 0.0
    return np.linalg.solve(D.T @ D + P, D.T @ Y)


def _cv_folds(conds: list, n_folds: int, seed: int) -> list[np.ndarray]:
    """Fold assignment over MULTI-GENE training conditions only; control and singles always stay in fit set."""
    multi = np.array([i for i, c in enumerate(conds) if len(c) >= 2])
    if len(multi) < 2:
        return []
    rng = np.random.default_rng(seed)
    multi = rng.permutation(multi)
    k = min(n_folds, len(multi))
    return [f for f in np.array_split(multi, k) if len(f)]


def fit_additive_regression(train_means: pd.DataFrame, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0),
                            n_folds: int = 5, seed: int = 0, weights: pd.Series | None = None,
                            lam: float | None = None) -> dict:
    """Fit mu and beta_g from TRAINING condition means (canonical index).

    lambda selection (if lam is None): K-fold CV within the training set, folds over multi-gene
    conditions, loss = mean squared error over all output genes of the held-out conditions
    (held-out conditions not estimable from the fold's fit set are skipped).
    If CV is impossible (<2 multi-gene training conditions), lam = min(lambdas) and this is recorded.
    """
    conds = list(train_means.index)
    vocab = sorted({g for c in conds for g in c})
    D = design_matrix(conds, vocab)
    Y = train_means.to_numpy(dtype=float)
    w = None if weights is None else weights.reindex(train_means.index).to_numpy(dtype=float)
    cv = {}
    sel = "fixed"
    if lam is None:
        folds = _cv_folds(conds, n_folds, seed)
        if not folds:
            lam, sel = float(min(lambdas)), "no_cv_possible_min_lambda"
        else:
            for l in lambdas:
                errs = []
                for f in folds:
                    fit_idx = np.setdiff1d(np.arange(len(conds)), f)
                    est = estimable([conds[i] for i in fit_idx], [conds[i] for i in f]).to_numpy()
                    if not est.any():
                        continue
                    B = _ridge_solve(D[fit_idx], Y[fit_idx], l, None if w is None else w[fit_idx])
                    err = (D[f][est] @ B - Y[f][est]) ** 2
                    errs.append(err.mean(axis=1))
                cv[l] = float(np.concatenate(errs).mean()) if errs else np.nan
            finite = {l: e for l, e in cv.items() if np.isfinite(e)}
            if finite:
                lam, sel = min(finite, key=lambda l: (finite[l], l)), "train_cv"
            else:
                lam, sel = float(min(lambdas)), "no_cv_possible_min_lambda"
    B = _ridge_solve(D, Y, float(lam), w)
    return {"vocab": vocab, "coef": B, "genes": list(train_means.columns), "lambda": float(lam),
            "lambda_selection": sel, "cv_loss": cv, "train_conditions": conds,
            "rank": int(np.linalg.matrix_rank(D)), "n_params": D.shape[1]}


def predict_additive_regression(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """Predict; rows that are not estimable from the training design are NaN (not applicable)."""
    conds = [canonical_condition(c) for c in conditions]
    est = estimable(model["train_conditions"], conds)
    D = design_matrix(conds, model["vocab"])
    pred = D @ model["coef"]
    pred[~est.to_numpy()] = np.nan
    idx = pd.Index(conds, tupleize_cols=False)
    return pd.DataFrame(pred, index=idx, columns=model["genes"]), est.rename("applicable")


# ---------------------------------------------------------------------------
# Applicability report
# ---------------------------------------------------------------------------
def applicability_table(train_conditions: Sequence, test_conditions: Sequence) -> pd.DataFrame:
    """Per test condition: size, genes unseen in training, missing singles, Single/Regression applicability."""
    tr = [canonical_condition(c) for c in train_conditions]
    te = [canonical_condition(c) for c in test_conditions]
    seen_genes = {g for c in tr for g in c}
    singles = {c[0] for c in tr if len(c) == 1}
    est = estimable(tr, te)
    rows = []
    for c, e in zip(te, est.to_numpy()):
        rows.append({
            "condition": "+".join(c) if c else "ctrl",
            "n_genes": len(c),
            "n_genes_unseen_in_train": sum(g not in seen_genes for g in c),
            "n_singles_missing_in_train": sum(g not in singles for g in c),
            "additive_single_applicable": all(g in singles for g in c),
            "additive_regression_estimable": bool(e),
        })
    return pd.DataFrame(rows)


def applicability_summary(table: pd.DataFrame, group: pd.Series | None = None) -> pd.DataFrame:
    """Counts and rates (overall or per subgroup, e.g. combo_seen0/1/2)."""
    t = table.copy()
    t["group"] = "all" if group is None else np.asarray(group)
    g = t.groupby("group")
    return pd.DataFrame({
        "n_test_conditions": g.size(),
        "n_single_applicable": g["additive_single_applicable"].sum(),
        "single_rate": g["additive_single_applicable"].mean(),
        "n_regression_estimable": g["additive_regression_estimable"].sum(),
        "regression_rate": g["additive_regression_estimable"].mean(),
    })
