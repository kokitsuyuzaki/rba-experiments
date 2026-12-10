"""Minimal additive baselines for the Retrospective Benchmark Audit (RBA).

Functions only (no classes / framework). Called directly from notebooks.

Condition representation (``mode``)
-----------------------------------
* ``mode="set"`` (default): a condition is the *set* of perturbed genes. ``A+B`` == ``B+A`` and
  ``A+ctrl`` == ``ctrl+A`` == ``("A",)``. Canonical key: sorted tuple of genes; control = ``()``.
  Additive "features" are genes.
* ``mode="positional"``: guide position / slot order is preserved. ``A+ctrl`` -> ``("A", "ctrl")``,
  ``ctrl+A`` -> ``("ctrl", "A")``, ``B+A`` -> ``("B", "A")``; control (all slots ctrl) -> ``()``.
  Additive "features" are (gene, slot) pairs, so the effect of A in slot 0 and A in slot 1 are
  different parameters; ``A+B`` is predicted from ``A+ctrl`` and ``ctrl+B``.
  Use it only when the original paper treats position/order as distinct conditions *for the model*.
  ``ordered=True`` is accepted as an alias of ``mode="positional"``.
The mode is stored in fitted models and used consistently by predict / applicability / leakage checks.
Conditions that are distinct under the chosen mode are never merged.

Control
-------
Additive-Single needs a control mean from the *training information scope*. If none is available
(e.g. the control condition was assigned to a test fold), every prediction is "not applicable"
(reason ``no_control_in_training``) unless the caller passes ``ctrl_reference`` explicitly, which
must only be done when the original benchmark provides control cells as a shared reference
outside the train/test split (document this in the notebook).
Additive-Regression has an unpenalised intercept; whether ``mu + sum beta`` of a query is
identifiable (estimable) is decided from the training design matrix, so a missing control is
handled automatically.

Expression values are used as given (no normalisation / filtering). Test expression is never an
argument of any fit function.
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np
import pandas as pd

CTRL_TOKENS = ("ctrl", "control", "")
_MODES = ("set", "positional")


def _resolve_mode(mode: str, ordered: bool | None) -> str:
    if ordered:
        mode = "positional"
    if mode not in _MODES:
        raise ValueError(f"mode must be one of {_MODES}")
    return mode


# ---------------------------------------------------------------------------
# Condition labels and features
# ---------------------------------------------------------------------------
def canonical_condition(label, sep: str = "+", ctrl_tokens: Sequence[str] = CTRL_TOKENS,
                        mode: str = "set", ordered: bool | None = None) -> tuple:
    """Canonical key of a condition label (str like 'A+B', 'ctrl+A', 'ctrl', or a tuple/list)."""
    mode = _resolve_mode(mode, ordered)
    if isinstance(label, (tuple, list)):
        slots = [str(g) for g in label]
    elif isinstance(label, (set, frozenset)):
        if mode == "positional":
            raise ValueError("an unordered set cannot be used in positional mode")
        slots = [str(g) for g in label]
    else:
        slots = str(label).split(sep)
    ctrl_l = {t.lower() for t in ctrl_tokens}
    slots = ["ctrl" if s.strip().lower() in ctrl_l else s.strip() for s in slots]
    genes = [s for s in slots if s != "ctrl"]
    if len(set(genes)) != len(genes):
        raise ValueError(f"duplicated gene in condition {label!r}")
    if not genes:
        return ()
    if mode == "set":
        return tuple(sorted(genes))
    return tuple(slots)


def condition_features(key: tuple, mode: str = "set") -> frozenset:
    """Additive features of a canonical key: genes (set mode) or (gene, slot) pairs (positional)."""
    if mode == "set":
        return frozenset(key)
    return frozenset((g, i) for i, g in enumerate(key) if g != "ctrl")


def _keys(conditions, mode):
    return [canonical_condition(c, mode=mode) for c in conditions]


def canonicalize_index(df: pd.DataFrame, mode: str = "set", ordered: bool | None = None, **kw) -> pd.DataFrame:
    """Copy of a (conditions x genes) table with canonical index; raises if two labels collide."""
    mode = _resolve_mode(mode, ordered)
    out = df.copy()
    out.index = pd.Index([canonical_condition(i, mode=mode, **kw) for i in df.index], tupleize_cols=False)
    if out.index.has_duplicates:
        dup = out.index[out.index.duplicated()].tolist()
        raise ValueError(f"conditions collide after canonicalisation in mode={mode!r}: {dup[:5]}")
    out.attrs["mode"] = mode
    return out


def pseudobulk(X, conditions: Sequence, genes: Sequence[str] | None = None, mode: str = "set",
               ordered: bool | None = None) -> pd.DataFrame:
    """Mean expression per canonical condition from a cells x genes matrix (dense or scipy sparse).

    In set mode, cells labelled 'A+ctrl' and 'ctrl+A' are pooled (same condition); in positional
    mode they stay separate.
    """
    import scipy.sparse as sp
    mode = _resolve_mode(mode, ordered)
    conds = _keys(conditions, mode)
    codes, uniq = pd.factorize(pd.Series(conds, dtype=object))
    n = len(uniq)
    ind = sp.csr_matrix((np.ones(len(codes)), (codes, np.arange(len(codes)))), shape=(n, len(codes)))
    counts = np.asarray(ind.sum(axis=1)).ravel()
    sums = ind @ X
    sums = sums.toarray() if sp.issparse(sums) else np.asarray(sums)
    idx = pd.Index(list(uniq), tupleize_cols=False)
    out = pd.DataFrame(sums / counts[:, None], index=idx, columns=genes)
    out.attrs["n_cells"] = pd.Series(counts, index=idx)
    out.attrs["mode"] = mode
    return out


def _table_mode(df: pd.DataFrame, mode: str | None) -> str:
    m = mode or df.attrs.get("mode", "set")
    return _resolve_mode(m, None)


# ---------------------------------------------------------------------------
# Leakage guard
# ---------------------------------------------------------------------------
def assert_disjoint(train_conditions: Iterable, test_conditions: Iterable, allow_control: bool = False,
                    mode: str = "set", ordered: bool | None = None):
    """Raise if any test condition is also a training condition.

    By default the control condition counts too: if control is a *test* condition (e.g. a CV fold),
    it must not be in the training data. Set allow_control=True only when the original benchmark
    provides control as a shared reference outside the split.
    """
    mode = _resolve_mode(mode, ordered)
    tr, te = set(_keys(train_conditions, mode)), set(_keys(test_conditions, mode))
    both = tr & te
    if allow_control:
        both.discard(())
    if both:
        raise AssertionError(f"{len(both)} test condition(s) present in training data: {sorted(both)[:5]}")
    return True


# ---------------------------------------------------------------------------
# Additive-Single
# ---------------------------------------------------------------------------
def fit_additive_single(train_means: pd.DataFrame, mode: str | None = None,
                        ctrl_reference: np.ndarray | None = None) -> dict:
    """Control mean + single-feature effects from TRAINING condition means (canonical index).

    ctrl_reference: externally provided control mean (only when the original benchmark supplies
    control as a shared reference); otherwise the control row of train_means is used, and if it
    is absent the model predicts nothing (not applicable).
    """
    mode = _table_mode(train_means, mode)
    genes = list(train_means.columns)
    ctrl, ctrl_src = None, None
    if ctrl_reference is not None:
        ctrl, ctrl_src = np.asarray(ctrl_reference, dtype=float), "external_reference"
    elif () in train_means.index:
        ctrl, ctrl_src = train_means.loc[[()]].iloc[0].to_numpy(dtype=float), "training_control"
    effects = {}
    if ctrl is not None:
        for c in train_means.index:
            f = condition_features(c, mode)
            if len(f) == 1:
                effects[next(iter(f))] = train_means.loc[[c]].iloc[0].to_numpy(dtype=float) - ctrl
    return {"mode": mode, "ctrl": ctrl, "ctrl_source": ctrl_src, "effects": effects, "genes": genes}


def predict_additive_single(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """Predict; rows whose control or constituent single effects are unavailable are NaN."""
    mode = model["mode"]
    conds = _keys(conditions, mode)
    G = len(model["genes"])
    pred = np.full((len(conds), G), np.nan)
    ok = np.zeros(len(conds), dtype=bool)
    if model["ctrl"] is not None:
        for i, c in enumerate(conds):
            f = condition_features(c, mode)
            if all(x in model["effects"] for x in f):
                pred[i] = model["ctrl"] + sum((model["effects"][x] for x in f), np.zeros(G))
                ok[i] = True
    idx = pd.Index(conds, tupleize_cols=False)
    return pd.DataFrame(pred, index=idx, columns=model["genes"]), pd.Series(ok, index=idx, name="applicable")


# ---------------------------------------------------------------------------
# Additive-Regression
# ---------------------------------------------------------------------------
def _vocab(conds, mode):
    return sorted({x for c in conds for x in condition_features(c, mode)}, key=str)


def design_matrix(conditions: Sequence, vocab: Sequence, mode: str = "set") -> np.ndarray:
    """Rows = canonical conditions; columns = [intercept, one indicator per feature in vocab]."""
    pos = {g: j + 1 for j, g in enumerate(vocab)}
    D = np.zeros((len(conditions), len(vocab) + 1))
    D[:, 0] = 1.0
    for i, c in enumerate(conditions):
        for x in condition_features(c, mode):
            if x in pos:
                D[i, pos[x]] = 1.0
    return D


def estimable(train_conditions: Sequence, query_conditions: Sequence, mode: str = "set",
              ordered: bool | None = None, tol: float = 1e-8) -> pd.Series:
    """Is mu + sum_{x in P} beta_x an estimable linear function of the training design?

    True iff every feature of P occurs in training AND the query row (intercept included) lies in
    the row space of the training design matrix. Examples: training {ctrl, A+B} identifies the A+B
    combination but not A+C; training {A, B} without control does not identify A+B (intercept and
    main effects are confounded).
    """
    mode = _resolve_mode(mode, ordered)
    tr, q = _keys(train_conditions, mode), _keys(query_conditions, mode)
    vocab = _vocab(tr, mode)
    D = design_matrix(tr, vocab, mode)
    _, s, Vt = np.linalg.svd(D, full_matrices=False)
    rank = int((s > tol * max(D.shape) * (s[0] if len(s) else 1)).sum())
    V = Vt[:rank].T
    vset, out = set(vocab), []
    for c in q:
        if not condition_features(c, mode) <= vset:
            out.append(False)
            continue
        x = design_matrix([c], vocab, mode)[0]
        resid = x - V @ (V.T @ x)
        out.append(bool(np.linalg.norm(resid) <= 1e-6 * max(1.0, np.linalg.norm(x))))
    return pd.Series(out, index=pd.Index(q, tupleize_cols=False), name="estimable")


def _ridge_solve(D, Y, lam, w):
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


def _cv_folds(conds, n_folds, seed, mode):
    """Folds over MULTI-feature training conditions; control and singles always stay in the fit set."""
    multi = np.array([i for i, c in enumerate(conds) if len(condition_features(c, mode)) >= 2])
    if len(multi) < 2:
        return []
    multi = np.random.default_rng(seed).permutation(multi)
    return [f for f in np.array_split(multi, min(n_folds, len(multi))) if len(f)]


def fit_additive_regression(train_means: pd.DataFrame, lambdas=(0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0),
                            n_folds: int = 5, seed: int = 0, weights: pd.Series | None = None,
                            lam: float | None = None, mode: str | None = None) -> dict:
    """Fit mu and beta from TRAINING condition means (canonical index).

    lambda (if lam is None): K-fold CV inside the training set, folds over multi-feature conditions,
    loss = MSE over all output genes of held-out conditions that are estimable from the fold's fit
    set (the number skipped is recorded). If CV is impossible, lam = min(lambdas) (recorded).
    """
    mode = _table_mode(train_means, mode)
    conds = list(train_means.index)
    vocab = _vocab(conds, mode)
    D = design_matrix(conds, vocab, mode)
    Y = train_means.to_numpy(dtype=float)
    w = None if weights is None else weights.reindex(train_means.index).to_numpy(dtype=float)
    cv, skipped, sel = {}, {}, "fixed"
    if lam is None:
        folds = _cv_folds(conds, n_folds, seed, mode)
        for l in (lambdas if folds else []):
            errs, n_skip = [], 0
            for f in folds:
                fit_idx = np.setdiff1d(np.arange(len(conds)), f)
                est = estimable([conds[i] for i in fit_idx], [conds[i] for i in f], mode=mode).to_numpy()
                n_skip += int((~est).sum())
                if not est.any():
                    continue
                B = _ridge_solve(D[fit_idx], Y[fit_idx], l, None if w is None else w[fit_idx])
                errs.append(((D[f][est] @ B - Y[f][est]) ** 2).mean(axis=1))
            cv[l] = float(np.concatenate(errs).mean()) if errs else np.nan
            skipped[l] = n_skip
        finite = {l: e for l, e in cv.items() if np.isfinite(e)}
        if finite:
            lam, sel = min(finite, key=lambda l: (finite[l], l)), "train_cv"
        else:
            lam, sel = float(min(lambdas)), "no_cv_possible_min_lambda"
    B = _ridge_solve(D, Y, float(lam), w)
    return {"mode": mode, "vocab": vocab, "coef": B, "genes": list(train_means.columns), "lambda": float(lam),
            "lambda_selection": sel, "cv_loss": cv, "cv_skipped_not_estimable": skipped,
            "train_conditions": conds, "rank": int(np.linalg.matrix_rank(D)), "n_params": D.shape[1]}


def predict_additive_regression(model: dict, conditions: Sequence) -> tuple[pd.DataFrame, pd.Series]:
    """Predict; rows that are not estimable from the training design are NaN (not applicable)."""
    mode = model["mode"]
    conds = _keys(conditions, mode)
    est = estimable(model["train_conditions"], conds, mode=mode)
    pred = design_matrix(conds, model["vocab"], mode) @ model["coef"]
    pred[~est.to_numpy()] = np.nan
    idx = pd.Index(conds, tupleize_cols=False)
    return pd.DataFrame(pred, index=idx, columns=model["genes"]), est.rename("applicable")


# ---------------------------------------------------------------------------
# Applicability report
# ---------------------------------------------------------------------------
def applicability_table(train_conditions: Sequence, test_conditions: Sequence, mode: str = "set",
                        ordered: bool | None = None, ctrl_reference_available: bool = False) -> pd.DataFrame:
    """Per test condition (column names say "genes"; in positional mode they count (gene, slot) features): features unseen / singles missing / control availability / applicability.

    ctrl_reference_available: True only if the original benchmark supplies control outside the split.
    """
    mode = _resolve_mode(mode, ordered)
    tr, te = _keys(train_conditions, mode), _keys(test_conditions, mode)
    seen = {x for c in tr for x in condition_features(c, mode)}
    singles = {next(iter(condition_features(c, mode))) for c in tr if len(condition_features(c, mode)) == 1}
    has_ctrl = (() in set(tr)) or ctrl_reference_available
    est = estimable(tr, te, mode=mode)
    rows = []
    for c, e in zip(te, est.to_numpy()):
        f = condition_features(c, mode)
        single_ok = has_ctrl and all(x in singles for x in f)
        reason = "" if single_ok else ("no_control_in_training" if not has_ctrl else "single_missing")
        rows.append({"condition": "+".join(c) if c else "ctrl", "n_genes": len(f),
                     "n_genes_unseen_in_train": sum(x not in seen for x in f),
                     "n_singles_missing_in_train": sum(x not in singles for x in f),
                     "control_in_training_scope": has_ctrl,
                     "additive_single_applicable": single_ok, "single_reason": reason,
                     "additive_regression_estimable": bool(e)})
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
